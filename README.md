# grace-hai — the GRACE viewer

The browser window on a [GRACE](https://github.com/grace-sdk/grace) agent: the reasoning behind every decision as a graph, the binding status of every reason, the guard's notices, the observation the agent saw — live, while the agent runs, and afterwards for any recorded run. Where the agent allows it, the viewer also steers: pause, step decision by decision, replay, correct the theory with a new rule, restore an earlier version.

![Monitoring: the reasoning graph of the paused decision, the binding status of every reason, the scenario, the pending action and the steering controls](docs/assets/viewer-monitoring.png)

The viewer is a **client of the audit trail**. It runs as its own process on the agent's store file: it reads the records every GRACE composition writes, and it steers by writing command rows that the agent's `grace.steering.CommandPoller` picks up. Agent and viewer never hold a reference to each other, and nothing in the SDK imports this package — it is one way to look at the trail, and the SDK documents the records so that others can be built.

## Install

The viewer needs the [GRACE SDK](https://github.com/grace-sdk/grace#install) (`grace-sdk` 0.1.x) in the same environment; install it first, as its README describes. Neither package is on PyPI yet, so pip cannot fetch the SDK on its own — it only checks that the one you installed satisfies the viewer's version range. Then:

```bash
pip install "grace-hai @ git+https://github.com/grace-sdk/grace-hai@v0.1.0"
```

For development, from a clone:

```bash
pip install -e ".[dev]"
```

Use a Git clone with its tags: the version comes from the tag (hatch-vcs), and a tree without tags (a ZIP download) installs as `0.0.0`.

## The viewer attached to the SDK's demos

The quickest look at the viewer, with the SDK installed:

```bash
python -m grace_hai.demo
```

This starts the SDK's `getting_started` demo — a trolley-problem agent, fully rule-based, no API key — paused on its first decision, and opens the viewer on it in the browser. Ctrl-C ends both. The other demos are selected by name; further arguments are passed through to the demo:

```bash
python -m grace_hai.demo getting_started 25 7      # 25 dilemmas, seeded: a Replay repeats the identical series
python -m grace_hai.demo humans_vs_pets            # also: lawful_vs_unlawful, tie_break
python -m grace_hai.demo live_reason_update        # the LLM agent: needs grace-sdk[llm] and GRACE_LLM
python -m grace_hai.demo --help                    # the list, and --port / --no-browser
```

**Steering the `getting_started` run.** The SDK's agent, running the whole pipeline on a series of random dilemmas, opened in the viewer **paused on the first decision** with its reasoning already shown. **Step** commits the pending decision and moves on to the next dilemma; **Replay** starts a new series (a seeded run replays the identical one). While paused, **Feedback** adds a rule — premise and conclusion chosen from the grounding's lists — ranked above the binding reasons, and the agent re-decides on the spot (one feedback per decision); **Load theory** restores any theory version stored in the file. Every decision, guard verdict, theory change and environment state lands in the run's database.

The other four demos each put one aspect of the reasoning in the foreground: a fixed dilemma with transitive priorities, a MIXED reason, an unresolved tie, and the LLM-based agent that takes feedback in free text. What each demonstrates, and why, is documented in the SDK's [moral machine README](https://github.com/grace-sdk/grace/blob/main/examples/moral_machine/README.md#the-demos).

The run's store file — the audit trail the viewer reads — is written to `db/<name>_run.db` under the directory you start from; the launcher prints the path. Once the agent has ended, the same file opens for review with `python -m grace_hai db/getting_started_run.db`.

[`grace_hai.demo`](src/grace_hai/demo.py) runs the SDK's demo through the viewer's general launcher, `grace_hai.attach`, which starts any agent command, waits for the store file it writes, attaches the viewer to it and ends both on Ctrl-C. For your own agent, call it directly:

```bash
python -m grace_hai.attach run.db -- python my_agent.py
```

Both launchers, and starting agent and viewer by hand in two terminals, are described in [docs/reference.md](docs/reference.md#starting-agent-and-viewer).

## Starting the viewer

From an agent script, the viewer is one line, started as a child process once the agent's store exists:

```python
from grace_hai import launch_viewer

session = InteractiveSession(grace)            # the SDK's steering: gate, poller, loop
CommandPoller(db, session.controls).start()
launch_viewer("run.db")                        # the viewer on the same file; ends with the script
session.run(my_loop)
```

How the agent's loop is written and gated is the SDK's subject, under *Steering* in its
[components guide](https://github.com/grace-sdk/grace/blob/main/docs/components.md); what
agent and viewer owe each other through the file is its
[store protocol](https://github.com/grace-sdk/grace/blob/main/docs/store-protocol.md).

By hand, on the store file — the SQLite database the agent writes its audit trail to. The same command watches a running agent and reviews a finished run; the file decides which:

```bash
python -m grace_hai run.db                 # --port 8050  --no-browser  --observe-only
```

Without a `CommandPoller` in the agent, the run is watched, never steered: the viewer shows no buttons. `--observe-only` composes a viewer that can never write to the file. If the environment is itself a page the agent process serves (a live call, a simulator's view), `launch_viewer("run.db", env_url="http://localhost:7860/voice/")` embeds it as the environment panel; the [AI interviewer](https://github.com/grace-sdk/grace-ai-interviewer) does this.

## What you see

**Monitoring** shows the live agent, paused on its decision. The graph shows the active reasons and the priority relations between them (switchable to the inference graph: propositions on two levels, one arrow per reason); the side panel lists each reason with its binding status and the priorities that decided the conflict; the panel below shows the scenario the agent is deciding on and the action it is about to take. In the screenshot above, `passenger` and `hoomans` (*save group G2*) are **binding** and defeat `no_intervention` — `hoomans` only through the chain `hoomans > more > no_intervention` (marked *transitive*) — so the car swerves into the pets that cross unlawfully.

![Runs & Review: every run in the file, and one run replayed decision by decision — the reasoning under the theory valid at that moment, beside the scenario it saw](docs/assets/viewer-review.png)

**Runs & Review** replays any run in the file — live or finished — decision by decision: each decision's reasoning under the theory valid at that moment, beside the scenario it saw, plus every event and the theory's version history. In this finished run the operator disagreed with decision 1 and added a rule through Feedback (*group g consists of high-status individuals → save group g*); decision 2 is the agent re-deciding the same scenario under the corrected theory: the new rule binds and overrules `passenger`.

**Analysis** aggregates the guard's outcomes over all runs; **Settings** keeps theme and timestamp format per browser. The process picker in the top bar lists the live agents writing the file.

## Your own view

The reasoning panel renders whatever the configured `ReasoningView` produces from the SR's records; the two built-ins are `PriorityGraphView` (default) and `InferenceGraphView` in `grace_hai.views`. Select one with `WebInterface(reasoning_view=InferenceGraphView())`, or write your own against `grace_hai.component_protocols.ReasoningView`, touching only viewer-side code. The window, its pages and the protocol are specified in [docs/reference.md](docs/reference.md); the records they consume are specified in the SDK's [components.md](https://github.com/grace-sdk/grace/blob/main/docs/components.md).

## Contact and licence

Questions and bug reports: [GitHub issues](https://github.com/grace-sdk/grace-hai/issues). The licence is still to be decided; see [LICENSE](LICENSE).
