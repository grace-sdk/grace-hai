"""The viewer process: watch (and, where the run allows, steer) a store file.

    python -m grace_hai path/to/run.db [--port 8050] [--no-browser] [--env-url URL]

Composition (the viewer's whole object graph — nothing of the agent):
a `SqliteReader` on the file (watching), the viewer's OWN `SqliteSession`
on the same file (its command-run, minted only at the first click), a
`CommandWriter` over that session, and the `WebInterface` reading through
the one and steering through the other. Works on a live file and on a dead
one alike; steering appears only for runs whose poller announced itself.

From an agent script, `grace_hai.launch_viewer(db_path, ...)` starts this
module as a child process — the one-command demo shape: the agent and the
viewer stay two processes that meet only in the file.
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from grace_hai.web_interface import WebInterface


def build_viewer(
    db_path: str | Path,
    *,
    port: int = 8050,
    open_browser: bool = True,
    steering: bool = True,
    env_url: str | None = None,
) -> "WebInterface":
    """Compose the viewer's object graph (reader, own session, writer,
    window) without starting it. `steering=False` composes a pure observer
    (no session, no writer — it can never write to the file). `env_url`
    embeds that page as the environment panel."""
    from grace.steering.commands import CommandWriter
    from grace_hai.web_interface import WebInterface
    from grace.storage import SqliteReader, SqliteSession

    path = str(db_path)
    writer = CommandWriter(SqliteSession(path), emitter="viewer") if steering else None
    return WebInterface(
        store=SqliteReader(path),
        writer=writer,
        env_url=env_url,
        port=port,
        open_browser=open_browser,
    )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="python -m grace_hai",
        description="Watch (and steer, where allowed) a GRACE store file.",
    )
    parser.add_argument("db", help="path to the store file the agent writes")
    parser.add_argument(
        "--port", type=int, default=8050, help="serve on this port (default 8050)"
    )
    parser.add_argument(
        "--no-browser", action="store_true", help="do not open a browser tab"
    )
    parser.add_argument(
        "--observe-only",
        action="store_true",
        help="never write to the file (no steering)",
    )
    parser.add_argument(
        "--env-url",
        default=None,
        metavar="URL",
        help="show this page as the environment panel",
    )
    parser.add_argument(
        "--exit-with",
        type=int,
        default=None,
        metavar="PID",
        help="stop when process PID ends (set by launch_viewer)",
    )
    args = parser.parse_args(argv)

    # The agent may still be composing: wait briefly for its file to appear.
    deadline = time.monotonic() + 10
    while not Path(args.db).expanduser().is_file() and time.monotonic() < deadline:
        time.sleep(0.1)

    window = build_viewer(
        args.db,
        port=args.port,
        open_browser=not args.no_browser,
        steering=not args.observe_only,
        env_url=args.env_url,
    )
    print(f"GRACE viewer on {args.db} — {window.url}  (Ctrl-C to stop)")
    if args.exit_with is None:
        window.serve()
        return
    window.start()
    try:
        while _alive(args.exit_with):
            time.sleep(1)
    except KeyboardInterrupt:
        pass


def _alive(pid: int) -> bool:
    """Whether process `pid` still exists (signal 0 probes without sending)."""
    import os

    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:  # exists, owned by someone else
        return True
    return True


if __name__ == "__main__":
    main()
