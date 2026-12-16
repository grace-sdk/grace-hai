"""`launch_viewer`: start the viewer process from an agent script.

Kept apart from `grace_hai.viewer` (the module `python -m grace_hai` runs)
so importing `grace_hai` never imports what executes as `__main__`.
"""

from __future__ import annotations

import atexit
import os
import subprocess
import sys
from pathlib import Path


def launch_viewer(
    db_path: str | Path,
    *,
    port: int = 8050,
    open_browser: bool = True,
    stop_with_parent: bool = True,
    env_url: str | None = None,
) -> subprocess.Popen[bytes]:
    """Start the viewer as a separate process on `db_path` (which must
    already exist — compose the agent's `SqliteSession` first). By default
    the viewer ends with the calling process — however it ends: a clean exit
    terminates it here, and the viewer itself watches this process, so a
    killed or crashed agent leaves no orphan holding the port. Pass
    `stop_with_parent=False` to keep it serving the file for review.
    `env_url` is a page the viewer shows as its environment panel, in place
    of the recorded observation — e.g. one the calling process serves."""
    cmd = [sys.executable, "-m", "grace_hai.viewer", str(db_path), "--port", str(port)]
    if not open_browser:
        cmd.append("--no-browser")
    if env_url:
        cmd += ["--env-url", env_url]
    if stop_with_parent:
        cmd += ["--exit-with", str(os.getpid())]
    proc = subprocess.Popen(cmd)
    if stop_with_parent:
        atexit.register(_stop, proc)
    return proc


def _stop(proc: subprocess.Popen[bytes]) -> None:
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:  # pragma: no cover
            proc.kill()
