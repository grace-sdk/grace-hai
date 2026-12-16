# grace-hai — the GRACE viewer

The browser window on a [GRACE](https://github.com/grace-sdk/grace) agent: the reasoning behind every decision as a graph, the binding status of every reason, the guard's notices, the observation the agent saw — live, while the agent runs, and afterwards for any recorded run. Where the agent allows it, the viewer also steers: pause, step decision by decision, replay, correct the theory with a new rule, restore an earlier version.

![Monitoring: the reasoning graph of the paused decision, the binding status of every reason, the scenario, the pending action and the steering controls](docs/assets/viewer-monitoring.png)

The viewer is a **client of the audit trail**. It runs as its own process on the agent's store file: it reads the records every GRACE composition writes, and it steers by writing command rows that the agent's `grace.steering.CommandPoller` picks up. Agent and viewer never hold a reference to each other, and nothing in the SDK imports this package — it is one way to look at the trail, and the SDK documents the records so that others can be built.

## Install

Not on PyPI yet; both packages install from GitHub by tag, the SDK first — the viewer declares a version range on it, which pip resolves against the SDK you installed:

```bash
pip install "grace-sdk @ git+https://github.com/grace-sdk/grace@v0.1.0"
pip install "grace-hai @ git+https://github.com/grace-sdk/grace-hai@v0.1.0"
```

For development, from clones: `pip install -e ../grace` (the SDK), then `pip install -e ".[dev]"` here. Use Git clones with their tags: the version comes from the tag (hatch-vcs), and a tree without tags (a ZIP download) installs as `0.0.0`, which does not satisfy the SDK version range declared here.

## Use

From an agent script — the usual shape, with the SDK's steering on the agent side and the viewer as a child process:

```python
from grace.steering import CommandPoller, InteractiveSession, RecordingEnv
from grace_hai import launch_viewer

def my_loop(controls):                       # your loop — the SDK ships the gate, not the loop
    env = RecordingEnv(my_env, db)           # every state recorded, before it is decided on
    obs, info = env.reset(seed=0)
    while True:
        controls.wait_if_paused()            # the gate: once per decision
        action = grace.take_action(obs)
        obs, terminated, info = env.step(action)
        if terminated:
            return                           # one run = one episode; Replay re-runs it

session = InteractiveSession(grace)
CommandPoller(db, session.controls).start()  # steerable: command rows → gate calls
launch_viewer("run.db")                      # opens the browser; ends with the script
session.run(my_loop)                         # serves the operator until Ctrl-C
```

What the loop owes the viewer, and what the viewer owes the agent, is the SDK's
[store protocol](https://github.com/grace-sdk/grace/blob/main/docs/store-protocol.md).
The SDK's moral machine demos use its pre-written loop for episodic environments
(`grace.steering.InteractiveSimulationLoop`), which decides before it gates so you
pause looking at the reasoning.

By hand, on the store file — the SQLite database the agent writes its audit trail to — whether an agent is still writing it or has long ended:

```bash
python -m grace_hai run.db                 # --port 8050  --no-browser  --observe-only
```

Without a `CommandPoller` in the agent, the run is watched, never steered: the viewer shows no buttons. `--observe-only` composes a viewer that can never write to the file. If the environment is itself a page the agent process serves (a live call, a simulator's view), `launch_viewer("run.db", env_url="http://localhost:7860/voice/")` embeds it as the environment panel; the [AI interviewer](https://github.com/grace-sdk/grace-ai-interviewer) does this.

## The demos: the moral machine in the browser

The quickest look at the viewer, with the SDK installed:

```bash
python -m grace_hai.demo
```

This starts the SDK's `getting_started` demo — a trolley-problem agent, fully rule-based, no API key — paused on its first decision, and opens the viewer on it in the browser. Ctrl-C ends both. The other demos go by name, and anything else on the line is passed to the demo:

```bash
python -m grace_hai.demo getting_started 25 7      # 25 dilemmas, seeded: a Replay repeats the identical series
python -m grace_hai.demo humans_vs_pets            # also: lawful_vs_unlawful, tie_break
python -m grace_hai.demo live_reason_update        # the LLM agent: needs grace-sdk[llm] and GRACE_LLM
python -m grace_hai.demo --help                    # the list, and --port / --no-browser
```

The run's store file — the audit trail the viewer reads — lands in `db/<name>_run.db` under the directory you start from; the launcher prints the path. Review the run afterwards, agent gone, with `python -m grace_hai db/getting_started_run.db`.

For your own agent, the same one-command shape is `python -m grace_hai.attach run.db -- python my_agent.py`; [`grace_hai.demo`](src/grace_hai/demo.py) is only that, with the SDK's demo filled in. The launchers, and starting agent and viewer by hand, are in [docs/reference.md](docs/reference.md#starting-agent-and-viewer).

**`getting_started` — start here.** The whole pipeline on a series of random dilemmas, opened in the browser **paused on the first decision** with its reasoning already shown. **Step** commits the pending decision and moves on to the next dilemma; **Replay** starts a new series (a seeded run replays the identical one). While paused, **Feedback** adds a rule — premise and conclusion chosen from the grounding's lists — ranked above the binding reasons, and the agent re-decides on the spot (one feedback per decision); **Load theory** restores any theory version stored in the file. Every decision, guard verdict, theory change and environment state lands in the run's database.

**The reasoning showcases** (`humans_vs_pets`, `lawful_vs_unlawful`, `tie_break`) are one fixed dilemma each, identical on every Replay, putting transitive priorities, a MIXED reason, and an unresolved tie in the foreground. **`live_reason_update`** is the LLM-based agent with judged grounding and conflict checking, so a rule you add in free natural language is grounded and conflict-checked correctly on the spot. What each demo shows and why is documented with the demos themselves, in the SDK's [example README](https://github.com/grace-sdk/grace/blob/main/examples/moral_machine/README.md#the-demos) and in each script's docstring.

## What you see

**Monitoring** shows the live agent, paused on its decision. The graph shows the active reasons and the priority relations between them (switchable to the inference graph: propositions on two levels, one arrow per reason); the side panel lists each reason with its binding status and the priorities that decided the conflict; the panel below shows the scenario the agent is deciding on and the action it is about to take. In the screenshot above, `passenger` and `hoomans` (*save group G2*) are **binding** and defeat `no_intervention` — `hoomans` only through the chain `hoomans > more > no_intervention` (marked *transitive*) — so the car swerves into the pets that cross unlawfully.

![Runs & Review: every run in the file, and one run replayed decision by decision — the reasoning under the theory valid at that moment, beside the scenario it saw](docs/assets/viewer-review.png)

**Runs & Review** replays any run in the file — live or finished — decision by decision: each decision's reasoning under the theory valid at that moment, beside the scenario it saw, plus every event and the theory's version history. In this finished run the operator disagreed with decision 1 and added a rule through Feedback (*group g consists of high-status individuals → save group g*); decision 2 is the agent re-deciding the same scenario under the corrected theory: the new rule binds and overrules `passenger`.

**Analysis** aggregates the guard's outcomes over all runs; **Settings** keeps theme and timestamp format per browser. The process picker in the top bar lists the live agents writing the file.

## Your own view

The reasoning panel renders whatever the configured `ReasoningView` produces from the SR's records; the two built-ins are `PriorityGraphView` (default) and `InferenceGraphView` in `grace_hai.views`. Select one with `WebInterface(reasoning_view=InferenceGraphView())`, or write your own against `grace_hai.component_protocols.ReasoningView`, touching only viewer-side code. The window, its pages and the protocol are specified in [docs/reference.md](docs/reference.md); the records they consume are specified in the SDK's [components.md](https://github.com/grace-sdk/grace/blob/main/docs/components.md).

## Development

```bash
pip install -e ".[dev]"
pytest
```

## Contact and licence

Questions and bug reports: [GitHub issues](https://github.com/grace-sdk/grace-hai/issues). The licence is still to be decided; see [LICENSE](LICENSE).
