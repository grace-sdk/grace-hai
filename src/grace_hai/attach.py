"""`python -m grace_hai.attach <db> -- <agent command>` — an agent process and the viewer on its file, together.

Two processes, as the store protocol has it: the agent command writes the
store file and, if it is steerable, waits for commands in it; the viewer
reads the file and writes them. This module only starts the command you
give, waits for the file to appear, attaches the viewer to it, and ends both
together (Ctrl-C, or the agent finishing). It knows nothing about the agent
beyond the file path: any script that writes a store file works, the SDK's
moral machine demos included.

    python -m grace_hai.attach db/getting_started_run.db -- python -m moral_machine.demos.getting_started --paused
    python -m grace_hai.attach db/tie_break_run.db --port 8060 -- python -m moral_machine.demos.tie_break --paused
    python -m grace_hai.attach run.db -- python my_agent.py

Options go before the `--`; everything after it is the agent command, verbatim.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

from grace_hai.launch import launch_viewer


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m grace_hai.attach",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("db", type=Path, help="the store file the agent command writes")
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
        help="seconds to wait for the agent to create the file (default 60)",
    )
    parser.usage = "%(prog)s [options] db -- command [arg ...]"
    parser.epilog = "command: the agent command, after `--`"
    # Split at the first `--` ourselves: argparse's REMAINDER would also
    # swallow options that follow the positional `db`.
    argv = sys.argv[1:] if argv is None else list(argv)
    if "--" in argv:
        at = argv.index("--")
        own, command = argv[:at], argv[at + 1 :]
    else:
        own, command = argv, []
    args = parser.parse_args(own)
    if not command:
        parser.error("no agent command given — put it after `--`")

    db = args.db.expanduser().resolve()
    agent = subprocess.Popen(command)
    try:
        _wait_for_file(
            db, agent, args.timeout
        )  # the viewer opens the file, so it has to exist first
        launch_viewer(
            db, port=args.port, open_browser=not args.no_browser
        )  # ends with this process
        agent.wait()
    except KeyboardInterrupt:
        return 0  # Ctrl-C ends the session; the agent's exit code is not a failure
    finally:
        if agent.poll() is None:
            agent.terminate()
            try:
                agent.wait(timeout=5)
            except subprocess.TimeoutExpired:
                agent.kill()
    return agent.returncode or 0


def _wait_for_file(db: Path, agent: subprocess.Popen[bytes], timeout: float) -> None:
    deadline = time.monotonic() + timeout
    while not db.exists():
        if agent.poll() is not None:
            sys.exit(
                f"the agent command ended (exit {agent.returncode}) before writing {db}; "
                "see its output above"
            )
        if time.monotonic() > deadline:
            agent.terminate()
            sys.exit(f"the agent command did not create {db} within {timeout:.0f}s")
        time.sleep(0.2)


if __name__ == "__main__":
    sys.exit(main())
