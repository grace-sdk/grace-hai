# grace-hai — reference

What the viewer is made of, and what it consumes from the SDK. Two SDK documents
define that: the reasoning dicts and the subsystem lanes the viewer renders are in
[components.md](https://github.com/grace-sdk/grace/blob/main/docs/components.md); the store
protocol — the store as transport, the audit-trail lanes, the `status` / `commands` /
`observations` rows, and the obligations of a steering client — is
[store-protocol.md](https://github.com/grace-sdk/grace/blob/main/docs/store-protocol.md). The
viewer is the reference implementation of that protocol's **client role** (§5.2):
`web_interface/_status.py::derive_status` is the fold it specifies. The agent-side
Python pieces (`InteractiveSession`, `CommandPoller`, `RunControls`) are in components.md,
under *Steering*.

## The viewer process

`python -m grace_hai run.db [options]`, where `run.db` is the store file the agent
writes (the viewer waits up to 10 s for it to appear, so it can be started while the
agent is still composing), or `grace_hai.launch_viewer(db_path, ...)` from an agent
script (spawns it as a child process, stopped when the script ends by default;
`stop_with_parent=False` keeps it serving the file for review).

| Option | Effect |
|---|---|
| `--port PORT` | serve on this port; default 8050, on 127.0.0.1 only |
| `--no-browser` | do not open a browser tab; the URL is printed |
| `--observe-only` | compose a pure observer that can never write to the file: no steering, whatever the run offers |
| `--env-url URL` | show that page as the environment panel in place of the recorded observation, e.g. a page the agent process serves (`launch_viewer(..., env_url=)` is the same from a script) |
| `--exit-with PID` | stop when process `PID` ends; set by `launch_viewer`, so a crashed agent leaves no orphan holding the port |

Composition (`grace_hai.viewer.build_viewer`): a `SqliteReader` on the file (watching) +
the viewer's own `SqliteSession` on the same file (its command-run, minted only at the
first click) + a `grace.steering.CommandWriter` over that session + the window reading
through the one and steering through the other. Works on live and dead files alike;
steering appears only for runs whose poller announced itself. `--observe-only` composes
a pure observer that can never write to the file.

## Starting agent and viewer

Agent and viewer are two processes, and the store file is the only channel between
them: the agent writes its records into it and polls it for commands, the viewer reads
the records and writes the commands. Neither needs anything from the other but the
file's path, which is handed to the viewer explicitly — on its command line, or by the
script that starts it. An agent that has ended leaves a file the viewer opens the same
way, for review.

**By hand**, in two terminals. The SDK's demos run as
`python -m moral_machine.demos.<name>`; with `--paused`, each opens on its first
decision and waits for a client of its store file (`./db/<name>_run.db` under the
agent's working directory, or `--db PATH`):

```bash
python -m moral_machine.demos.getting_started --paused     # terminal 1: 10 random dilemmas, parked on the first
python -m grace_hai db/getting_started_run.db              # terminal 2: the viewer on its file
```

**`grace_hai.attach`** — one command for any agent that writes a store file. Options
go before the `--`; everything after it is the agent command, run verbatim as a
subprocess. Attach waits for the file (`--timeout`, default 60 s), starts the viewer on
it (`--port`, `--no-browser`) and ends both on Ctrl-C or when the agent finishes. It
knows nothing about the agent beyond the path, so launcher and agent must agree on it:
both default to the working directory, or pass the agent its own `--db`.

```bash
python -m grace_hai.attach db/getting_started_run.db -- python -m moral_machine.demos.getting_started --paused 25 7
python -m grace_hai.attach run.db -- python my_agent.py
```

**`grace_hai.demo`** — the SDK's moral machine demos by name, for a first look. It is
the one module in the viewer that knows the example: it checks that `moral_machine` is
installed, prints the store path, assembles the demo's command line
(`python -m moral_machine.demos.<name> --paused --db <path>`, plus anything it did not
recognise itself) and hands it to attach. `python -m grace_hai.demo --help` lists the
names.

**`launch_viewer`** — from inside an agent script, after the agent's `SqliteSession`
exists on the file: starts the viewer as a child process on that path. See *The viewer
process* above.

## `WebInterface`

`WebInterface(store=, writer=, reasoning_view=, layout=, env_url=, port=, poll_ms=, open_browser=, ...)`;
`start()` / `serve()`. `store=` is REQUIRED.

The window is a **pure file consumer**: everything it shows is rows of the observed run,
read through `store` (duck-typed: `snapshot` required; `history`, `alive`, `run_id` used
when present — `SqliteReader` has all of them).

Panels: the reasoning graph (the SR's records, interpreted by `reasoning_view`; default
`PriorityGraphView()`), guard notices (violations/outcomes from the `guard` lane, a passive
list — the run is never halted for them), the environment panel below the graph (the newest
`observations` row: what the agent saw, rendered schema-on-read — a mapping of mappings as
one card per entry, anything else as JSON; or, with `env_url=`, a page the agent process
serves, embedded in its place), and the status chip (gate `status` rows corrected by
liveness: a dead writer whose trail ends in `finished` ended cleanly, otherwise it
`crashed`).

Steering: with `writer=` (a `CommandWriter`), the controls follow the client rules of
store-protocol.md §5.2 — buttons appear **per run as its steering descriptor allows** (no
descriptor, no steering), are enabled by the newest gate `status` row (Step and Feedback
while paused, Replay while paused or finished), Feedback is withheld once spent in this
park, nothing is offered for a dead writer, and each click is one command row in the
viewer's own run addressed to the observed run. The feedback form is the run's DECLARED
fields (from the descriptor). A rejected command comes back as a `command_failed` row,
shown beside the controls. Without `writer=` the window is a pure observer.

Pages (icon rail):

- **Monitoring** — the selected run live: graph with a Priority|Inference switch, legend,
  recorded observation with the pending action, steering + `Load theory ▾` (the file's
  stored theories deduped by `theory_id`, scoped to this agent instance or the whole file;
  each click one `load_theory` row carrying the full record).
- **Runs & Review** — one run, step by step: every run in a table (the selector; steering
  processes' command-runs marked), and three tabs — Reasoning history (each stored verdict
  under the theory valid at its moment, beside its observation), Events (every row, all
  lanes, filterable) and Theory history (versions newest first, with their diff and the
  state at each update).
- **Analysis** — guard outcomes over all runs.
- **Settings** — theme and timestamp format plus the Analysis visibility toggle, kept per
  browser (localStorage, never in the DB).

The topbar's **process picker** lists live agent runs only (lock held, manifest-carrying)
plus the selected run while it is selected (sticky, so a crash is witnessed); a selected
run whose agent replayed follows it into its new run. Runs without gate rows (headless)
read "running" while their writer lives and "ended" after.

## `ReasoningView` (`grace_hai.component_protocols`)

The view seam: `scaffold(static)` returns the view constants
(`{"stylesheet", "layout", "how_to_read", "swatches"}`; `static` may be None before the
first theory record) and `step(static, stream)` interprets one decision
(`{"elements", "legend": {"reasons", "priorities": [{"text", "operative"}]}, "statuses": {reason_id: status}}`).
Both consume the SDK's reasoning dict schemas; ALL presentation policy (what is a node,
how instance verdicts aggregate, labels, colors, layout, key text) lives in the view — the
records carry the engine's verdicts and a view never recomputes logic.

Element contract: the element carrying a rule (a reason node in the priority view, a reason
arrow in the inference view) puts `id` (= reason id), `label`, `premise`, `conclusion` in
its Cytoscape `data`; elements without `"premise"` are uninspectable; the detail card looks
up statuses and legend rows by reason id.

Built-ins in `grace_hai.views`: `PriorityGraphView` (reasons as nodes, priorities as
arrows, mixed-capable aggregation, ρ-fallback labels) and `InferenceGraphView`
(propositions on two levels, one δ-tagged arrow per reason, no "mixed" — active as soon as
one instantiation binds). Select one by DI: `WebInterface(reasoning_view=InferenceGraphView())`.
Write your own against the protocol, touching only viewer-side code.

## Guard notices

The viewer reads notices from the `guard` lane — the `violation` rows
(`{"kind": "violation", "action", "violated": [...]}`) and `outcome` rows the Guard records
anyway — so nothing is pushed to the frontend and a notifier needs nothing extra to appear
here.

## The feedback form

The form is the SR's own declaration of what `update()` accepts from an operator
(`sr.update_fields`), shipped through the trail in the run's steering descriptor; the
viewer renders it generically — a field with `options` as a dropdown. The field shape
on the wire is store-protocol.md §4.2; which SR declares what is in the SDK's components.md,
*Feedback form spec*.
