"""`python -m grace_hai.demo`: the SDK's moral machine demo with the viewer
attached, in one command. The launcher only assembles the demo's command line
and hands it to attach; these tests check that assembly and the one real run."""

from __future__ import annotations

import os
import signal
import socket
import subprocess
import sys
import time
import urllib.request

import pytest

from grace_hai import demo

pytest.importorskip("dash")  # the viewer's dependencies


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


def test_demo_runs_getting_started_paused_with_the_viewer_attached(tmp_path):
    pytest.importorskip("moral_machine")  # the SDK's example
    port = _free_port()
    launcher = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "grace_hai.demo",
            "getting_started",
            "3",
            "7",  # demo args, passed through: 3 dilemmas, seeded
            "--port",
            str(port),
            "--no-browser",
        ],
        cwd=tmp_path,  # the store file lands under the working directory
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        start_new_session=True,  # its own process group, so SIGINT reaches all three
    )
    db = tmp_path / "db" / "getting_started_run.db"
    try:
        assert _serving(port, timeout=60), "the viewer never answered"
        assert db.exists(), "the demo did not write its store file where announced"
        os.killpg(os.getpgid(launcher.pid), signal.SIGINT)  # Ctrl-C in that terminal
        out, _ = launcher.communicate(timeout=20)
    finally:
        if launcher.poll() is None:
            os.killpg(os.getpgid(launcher.pid), signal.SIGKILL)
    assert launcher.returncode == 0, out
    assert f"Store file: {db}" in out
    assert "random series: 3 dilemmas, seed 7" in out, out  # the args reached the demo
    assert not _serving(port, timeout=1), "the viewer outlived the launcher"


def test_demo_rejects_an_unknown_name(capsys):
    with pytest.raises(SystemExit) as exc:
        demo.main(["no_such_demo", "--no-browser"])
    assert exc.value.code != 0
    err = capsys.readouterr().err
    assert "unknown demo 'no_such_demo'" in err
    assert "getting_started" in err  # the valid names are listed


def test_demo_names_the_fix_when_the_example_is_missing(monkeypatch, capsys):
    monkeypatch.setattr(demo, "_example_installed", lambda: False)
    with pytest.raises(SystemExit) as exc:
        demo.main(["--no-browser"])
    assert exc.value.code != 0
    err = capsys.readouterr().err
    assert "moral machine example is not installed" in err
    assert "pip install" in err


def test_every_listed_demo_exists_in_the_sdk():
    pytest.importorskip("moral_machine")
    import importlib.util

    for name in demo.DEMOS:
        assert importlib.util.find_spec(f"moral_machine.demos.{name}"), name
