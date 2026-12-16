"""`python -m grace_hai.demo [name] [demo args]` — the viewer on one of the SDK's moral machine demos, in one command.

The quickest look at what the viewer shows: the SDK's trolley-problem agent,
paused on its first decision with the reasoning already recorded, and the
viewer attached to it in the browser. Step commits the decision and moves on,
Replay starts a new series, Feedback adds a rule and the agent re-decides, Load
theory restores an earlier version. Ctrl-C ends both processes.

    python -m grace_hai.demo                              # getting_started: 10 random dilemmas
    python -m grace_hai.demo getting_started 25 7         # 25 of them, seeded (repeatable)
    python -m grace_hai.demo tie_break --port 8060        # one fixed dilemma, the reasoner's tie
    python -m grace_hai.demo live_reason_update           # the LLM agent: needs grace-sdk[llm] and GRACE_LLM

Anything the launcher does not recognise is passed on to the demo. This module
is the one place in the viewer that knows the SDK's example by name: it only
assembles the demo's documented command line (`python -m
moral_machine.demos.<name> --paused --db <file>`) and hands it, with the file,
to `grace_hai.attach`, which does the work. For your own agent, use attach
directly.

The run's store file — the audit trail the viewer reads — is written to
`db/<name>_run.db` under the current working directory; the launcher prints
the path. Review it later, agent gone, with `python -m grace_hai <path>`.
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

from grace_hai import attach

DEMOS: dict[str, str] = {
    "getting_started": "the whole pipeline on a series of random dilemmas — start here",
    "humans_vs_pets": "one fixed dilemma: transitive priorities",
    "lawful_vs_unlawful": "one fixed dilemma: a MIXED reason",
    "tie_break": "one fixed dilemma: an unresolved tie, settled by a coin",
    "live_reason_update": "the LLM-based agent, correctable in free text (needs grace-sdk[llm] and GRACE_LLM)",
}
DEFAULT = "getting_started"

_INSTALL_HINT = (
    "the moral machine example is not installed. It ships with the GRACE SDK:\n"
    '    pip install "grace-sdk @ git+https://github.com/grace-sdk/grace@v0.1.0"'
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m grace_hai.demo",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="demos:\n"
        + "\n".join(f"  {name:<20} {what}" for name, what in DEMOS.items()),
    )
    parser.add_argument(
        "name",
        nargs="?",
        default=DEFAULT,
        help=f"which demo (default {DEFAULT}); see the list below",
    )
    parser.add_argument(
        "--port", type=int, default=8050, help="the viewer's port (default 8050)"
    )
    parser.add_argument(
        "--no-browser", action="store_true", help="do not open a browser tab"
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=60.0,
        help="seconds to wait for the demo to create its file (default 60)",
    )
    args, demo_args = parser.parse_known_args(argv)
    if args.name not in DEMOS:
        parser.error(
            f"unknown demo {args.name!r}; one of: {', '.join(DEMOS)}"
        )
    if not _example_installed():
        parser.exit(2, f"{parser.prog}: error: {_INSTALL_HINT}\n")

    db = (Path("db") / f"{args.name}_run.db").resolve()
    print(
        f"Store file: {db}\n"
        f"  (the run's audit trail, which the viewer reads; review it later with: "
        f"python -m grace_hai {db})",
        flush=True,
    )
    # The demo takes the file explicitly, so launcher and demo can never
    # disagree on where it is.
    command = [
        sys.executable,
        "-m",
        f"moral_machine.demos.{args.name}",
        "--paused",
        "--db",
        str(db),
        *demo_args,
    ]
    own = [str(db), "--port", str(args.port), "--timeout", str(args.timeout)]
    if args.no_browser:
        own.append("--no-browser")
    return attach.main([*own, "--", *command])


def _example_installed() -> bool:
    return importlib.util.find_spec("moral_machine") is not None


if __name__ == "__main__":
    sys.exit(main())
