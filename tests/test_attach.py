"""`python -m grace_hai.attach`: starts the agent command, attaches the viewer to
the file it writes, ends both on Ctrl-C. The agent here is a stand-in that only
opens a store file and waits — the launcher must not care what the agent is."""

from __future__ import annotations

import os
import signal
import socket
import subprocess
import sys
import time
import urllib.request

import pytest

pytest.importorskip("dash")  # the viewer's dependencies

_AGENT = (
    "import sys, time\n"
    "from grace.storage import SqliteSession\n"
    "db = SqliteSession(sys.argv[1])\n"
    "time.sleep(60)\n"
)


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _serving(port: int, timeout: float) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=1).read()
            return True
        except OSError:  # connection refused, URLError, timeouts — not up yet
            time.sleep(0.25)
    return False


def _alive(pattern: str) -> list[str]:
    out = subprocess.run(
        ["pgrep", "-f", pattern], check=False, capture_output=True, text=True
    ).stdout
    return out.split()


def test_attach_starts_viewer_and_ends_everything_on_interrupt(tmp_path):
    db = tmp_path / "run.db"
    port = _free_port()
    marker = f"attach-test-{os.getpid()}"
    launcher = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "grace_hai.attach",
            str(db),
            "--port",
            str(port),
            "--no-browser",
            "--",
            sys.executable,
            "-c",
            _AGENT + f"# {marker}\n",
            str(db),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        start_new_session=True,  # its own process group, so SIGINT reaches all three
    )
    try:
        assert _serving(port, timeout=30), "the viewer never answered"
        assert db.exists()
        assert _alive(marker), "the agent command is not running"
        os.killpg(os.getpgid(launcher.pid), signal.SIGINT)  # Ctrl-C in that terminal
        out, _ = launcher.communicate(timeout=20)
    finally:
        if launcher.poll() is None:
            os.killpg(os.getpgid(launcher.pid), signal.SIGKILL)
    assert launcher.returncode == 0, out
    time.sleep(0.5)
    assert not _alive(marker), "the agent command outlived the launcher"
    assert not _serving(port, timeout=1), "the viewer outlived the launcher"


def test_attach_fails_fast_when_the_agent_never_writes_the_file(tmp_path):
    db = tmp_path / "never.db"
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "grace_hai.attach",
            str(db),
            "--no-browser",
            "--",
            sys.executable,
            "-c",
            "pass",
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode != 0
    assert "before writing" in proc.stderr


def test_attach_requires_a_command(tmp_path):
    proc = subprocess.run(
        [sys.executable, "-m", "grace_hai.attach", str(tmp_path / "x.db")],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode != 0
    assert "no agent command" in proc.stderr
