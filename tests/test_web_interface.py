"""WebInterface: a pure file consumer — construction, server start, the
layout's steering gate, and the trail derivations its panels render from.

The Dash app itself is exercised by the live smoke run; here we cover
everything checkable without a browser. The derivations (`_status`) run
against REAL files: an agent session writing, a reader observing.
"""

import socket

import pytest

from grace_hai import WebInterface
from grace_hai.web_interface import DisplayStartupError
from grace_hai.web_interface._status import (
    button_enabled,
    derive_status,
    latest_observation,
    notices,
)
from grace_hai.views import InferenceGraphView, PriorityGraphView
from grace.storage import SqliteReader, SqliteSession


class _ReadSurface:
    """Minimal read surface: snapshot only — the one required capability."""

    def snapshot(self, channel):
        return (0, None)


class _Writer:
    def __init__(self):
        self.sent = []

    def send(self, kind, target, **fields):
        self.sent.append((kind, target, fields))


def _window(**kw):
    kw.setdefault("store", _ReadSurface())
    kw.setdefault("open_browser", False)
    return WebInterface(**kw)


class TestConstruction:
    def test_store_is_required(self):
        with pytest.raises(TypeError, match="store"):
            WebInterface(open_browser=False)

    def test_store_must_conform(self):
        with pytest.raises(TypeError, match="snapshot.*SqliteReader"):
            WebInterface(store=object(), open_browser=False)

    def test_writer_must_send(self):
        with pytest.raises(TypeError, match="cannot send"):
            _window(writer=object())

    def test_without_writer_the_window_is_a_pure_observer(self):
        assert _window().steering is False
        assert _window(writer=_Writer()).steering is True

    def test_store_exposed(self):
        surface = _ReadSurface()
        assert _window(store=surface).store is surface

    def test_layout_must_be_callable(self):
        with pytest.raises(TypeError, match="layout must be callable"):
            _window(layout=42)

    def test_no_agent_side_wiring_remains(self):
        # The window never touches the agent process: no connect, no attach.
        w = _window()
        for gone in ("connect", "attach_run_controls", "reset_display",
                     "notification_feed", "environment_feed"):
            assert not hasattr(w, gone)


class TestViewSelection:
    def test_default_is_the_priority_graph(self):
        assert isinstance(_window()._view, PriorityGraphView)

    def test_di_instance_is_held(self):
        view = InferenceGraphView()
        assert _window(reasoning_view=view)._view is view

    def test_non_conforming_view_rejected(self):
        with pytest.raises(TypeError, match="ReasoningView"):
            _window(reasoning_view=object())


class TestServerStartPaths:
    def test_missing_dash_raises_actionable_error(self, monkeypatch):
        import builtins

        real_import = builtins.__import__

        def _blocked(name, *args, **kwargs):
            if name.startswith("dash"):
                raise ImportError(f"No module named {name!r}")
            return real_import(name, *args, **kwargs)

        monkeypatch.setattr(builtins, "__import__", _blocked)
        with pytest.raises(ImportError, match=r"pip install grace-hai"):
            _window().start()

    def test_port_already_in_use_raises_display_startup_error(self):
        pytest.importorskip("dash")
        holder = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        holder.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        holder.bind(("127.0.0.1", 0))
        holder.listen(1)
        port = holder.getsockname()[1]
        try:
            with pytest.raises(DisplayStartupError, match=f"port {port}.*already"):
                _window(port=port).start()
            assert DisplayStartupError.halts_run is True
        finally:
            holder.close()

    def test_start_is_idempotent(self):
        pytest.importorskip("dash")
        probe = socket.socket()
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
        probe.close()
        w = _window(port=port, writer=_Writer())
        assert w.start() is w
        assert w.start() is w  # second call: no re-bind, no error
        assert w._server_started


class TestSteeringGate:
    """The steering block exists iff a writer is configured — built in
    lock-step with its callbacks; per run, the descriptor decides which
    buttons show."""

    def _layout(self, steering):
        pytest.importorskip("dash")
        from dash import dcc, html
        import dash_cytoscape as cyto
        from grace_hai.web_interface import _ids
        from grace_hai.web_interface._elements import _contains_id
        from grace_hai.web_interface._layout import build_layout

        layout = build_layout(html, dcc, cyto, steering=steering, layout_fn=None)
        return {
            name: _contains_id(layout, ident)
            for name, ident in (("step", _ids.BTN_STEP), ("modal", _ids.FEEDBACK_MODAL),
                                ("theory_menu", _ids.THEORY_MENU_WRAP),
                                ("notices", _ids.GUARD_SUMMARY), ("env", _ids.ENV_AREA))
        }

    def test_observer_has_no_steering_block(self):
        assert self._layout(False) == {"step": False, "modal": False,
                                       "theory_menu": False, "notices": True, "env": True}

    def test_writer_brings_buttons_menu_and_form(self):
        assert self._layout(True) == {"step": True, "modal": True,
                                      "theory_menu": True, "notices": True, "env": True}

    def test_env_url_embeds_the_page_as_the_environment_panel(self):
        pytest.importorskip("dash")
        from dash import dcc, html
        import dash_cytoscape as cyto
        from grace_hai.web_interface import _ids
        from grace_hai.web_interface._elements import _contains_id
        from grace_hai.web_interface._layout import build_layout

        def frames(node):
            children = getattr(node, "children", None)
            children = children if isinstance(children, list) else [children]
            found = [node] if isinstance(node, html.Iframe) else []
            return found + [f for c in children if hasattr(c, "children") or isinstance(c, html.Iframe)
                            for f in frames(c)]

        plain = build_layout(html, dcc, cyto, steering=False, layout_fn=None)
        assert frames(plain) == []
        embedded = build_layout(html, dcc, cyto, steering=False, layout_fn=None,
                                env_url="http://localhost:7860/voice/")
        (frame,) = frames(embedded)
        assert frame.src == "http://localhost:7860/voice/" and "microphone" in frame.allow
        # the observation poller still has its targets
        assert _contains_id(embedded, _ids.ENV_BODY) and _contains_id(embedded, _ids.PENDING)

        def monitor_class(layout):
            page = next(c for c in layout.children[1].children[1].children
                        if c.id == _ids.page_div("monitor"))
            return page.children.className

        # the graph area gives way to the embedded page (CSS: .monitor.envembed)
        assert monitor_class(plain) == "monitor"
        assert monitor_class(embedded) == "monitor envembed"

    def test_env_url_must_be_a_url(self):
        with pytest.raises(TypeError, match="env_url"):
            _window(env_url=7860)

    def test_shell_has_the_four_pages_rail_and_picker(self):
        pytest.importorskip("dash_ag_grid")
        from dash import dcc, html
        import dash_ag_grid as ag
        import dash_cytoscape as cyto
        from grace_hai.web_interface import _ids
        from grace_hai.web_interface._elements import _contains_id
        from grace_hai.web_interface._layout import build_layout

        layout = build_layout(html, dcc, cyto, ag, steering=True, layout_fn=None)
        for ident in ([_ids.page_div(p) for p in _ids.PAGES]
                      + [_ids.rail(p) for p in _ids.PAGES]
                      + [_ids.PICKER, _ids.CHIP, _ids.RUNS_GRID, _ids.EVENTS_GRID,
                         _ids.REV_GRAPH, _ids.THEORY_LIST, _ids.OUTCOMES, _ids.SET_THEME]):
            assert _contains_id(layout, ident), ident


class TestTrailDerivations:
    """What the panels show is derived from rows — pinned on real files."""

    def _agent(self, tmp_path):
        path = str(tmp_path / "run.db")
        agent = SqliteSession(path)
        agent.push("grace", {"kind": "run_manifest"}, emitter="grace")
        return path, agent

    def test_unsteerable_run_lists_no_commands(self, tmp_path):
        path, agent = self._agent(tmp_path)
        agent.push("status", {"kind": "status", "state": "paused"}, emitter="gate")
        status = derive_status(SqliteReader(path))
        assert status["state"] == "paused" and status["alive"] is True
        assert status["commands"] == []  # no poller → no descriptor → no buttons
        assert not button_enabled("step", status)
        agent.close()

    def test_descriptor_and_state_drive_the_buttons(self, tmp_path):
        path, agent = self._agent(tmp_path)
        agent.push("status", {"kind": "steering", "commands": ["step", "replay", "feedback"],
                              "feedback_fields": [{"key": "k", "label": "K"}]},
                   emitter="commands")
        agent.push("status", {"kind": "status", "state": "paused"}, emitter="gate")
        reader = SqliteReader(path)
        status = derive_status(reader)
        assert status["run"] == agent.run_id
        assert status["feedback_fields"] == [{"key": "k", "label": "K"}]
        assert [button_enabled(c, status) for c in ("step", "replay", "feedback")] == [True] * 3
        agent.push("status", {"kind": "status", "state": "running", "via": "step"},
                   emitter="gate")
        running = derive_status(reader)
        assert [button_enabled(c, running) for c in ("step", "replay", "feedback")] == [False] * 3
        agent.push("status", {"kind": "status", "state": "finished"}, emitter="gate")
        finished = derive_status(reader)
        assert button_enabled("replay", finished) and not button_enabled("step", finished)
        agent.close()

    def test_spent_feedback_greys_feedback_until_the_run_advances(self, tmp_path):
        path, agent = self._agent(tmp_path)
        agent.push("status", {"kind": "steering", "commands": ["step", "feedback"],
                              "feedback_fields": [{"key": "premise", "label": "Premise"}]},
                   emitter="commands")
        agent.push("status", {"kind": "status", "state": "paused"}, emitter="gate")
        reader = SqliteReader(path)
        assert derive_status(reader)["feedback_allowed"]
        # feedback given; the recompute re-parks (a plain paused row follows)
        agent.push("status", {"kind": "status", "state": "paused", "via": "feedback"},
                   emitter="gate")
        agent.push("status", {"kind": "status", "state": "paused"}, emitter="gate")
        spent = derive_status(reader)
        assert not spent["feedback_allowed"]
        assert button_enabled("step", spent) and not button_enabled("feedback", spent)
        agent.push("status", {"kind": "status", "state": "running", "via": "step"},
                   emitter="gate")
        agent.push("status", {"kind": "status", "state": "paused"}, emitter="gate")
        assert button_enabled("feedback", derive_status(reader))  # next decision
        agent.close()

    def test_dead_writer_reads_finished_or_crashed_and_steers_nothing(self, tmp_path):
        path, agent = self._agent(tmp_path)
        agent.push("status", {"kind": "steering", "commands": ["step", "replay"],
                              "feedback_fields": None}, emitter="commands")
        agent.push("status", {"kind": "status", "state": "paused"}, emitter="gate")
        agent.close()  # writer gone, trail ends paused
        status = derive_status(SqliteReader(path))
        assert status["alive"] is False
        assert status["state"] == "crashed"
        assert status["commands"] == []  # nothing can serve a dead run

    def test_command_failure_surfaces(self, tmp_path):
        path, agent = self._agent(tmp_path)
        agent.push("status", {"kind": "command_failed", "command": "feedback",
                              "error": "'reason' must not be empty."}, emitter="commands")
        assert derive_status(SqliteReader(path))["error"] == (
            "feedback: 'reason' must not be empty."
        )
        agent.close()

    def test_notices_are_guard_rows_newest_first(self, tmp_path):
        path, agent = self._agent(tmp_path)
        agent.push("guard", {"kind": "confirmed", "action": "stay"}, emitter="guard")
        agent.push("guard", {"kind": "violation", "action": "swerve",
                             "violated": ["save G1"]}, emitter="guard")
        agent.push("guard", {"kind": "outcome", "outcome": "retrigger",
                             "action": "stay"}, emitter="guard")
        assert [n["kind"] for n in notices(SqliteReader(path))] == ["outcome", "violation"]
        agent.close()

    def test_env_panel_reads_the_recorded_observation(self, tmp_path):
        path, agent = self._agent(tmp_path)
        reader = SqliteReader(path)
        assert latest_observation(reader) == (0, None)
        agent.push("observations", {"kind": "observation", "observation": {"G1": {"attr": "Old"}}},
                   emitter="grace")
        version, observation = latest_observation(reader)
        assert version > 0 and observation == {"G1": {"attr": "Old"}}
        agent.close()

    def test_headless_run_reads_running_then_ended(self, tmp_path):
        path, agent = self._agent(tmp_path)
        reader = SqliteReader(path)
        assert derive_status(reader)["state"] == "running"  # live, no gate
        agent.close()
        assert derive_status(reader)["state"] == "ended"

    def test_snapshot_only_store_degrades_to_unknown(self):
        status = derive_status(_ReadSurface())
        assert status["state"] == "unknown" and status["commands"] == []
        assert notices(_ReadSurface()) == []


class TestViewerEntry:
    def test_build_viewer_composes_reader_and_own_writer(self, tmp_path):
        from grace_hai.viewer import build_viewer

        path = tmp_path / "run.db"
        SqliteSession(str(path)).close()
        w = build_viewer(path, open_browser=False)
        assert isinstance(w.store, SqliteReader)
        assert w.steering and isinstance(w._view, PriorityGraphView)
        assert build_viewer(path, open_browser=False, steering=False).steering is False

    def test_launch_viewer_spawns_the_module(self, monkeypatch, tmp_path):
        import grace_hai.launch as viewer

        calls = []

        class _Proc:
            def poll(self):
                return 0

        monkeypatch.setattr(viewer.subprocess, "Popen",
                            lambda cmd: calls.append(cmd) or _Proc())
        viewer.launch_viewer(tmp_path / "run.db", port=8123, open_browser=False,
                             stop_with_parent=False)
        viewer.launch_viewer(tmp_path / "run.db")
        detached, attached = calls
        assert detached[1:3] == ["-m", "grace_hai.viewer"]
        assert detached[3:] == [str(tmp_path / "run.db"), "--port", "8123", "--no-browser"]
        # by default the viewer watches this process (no orphan on a kill)
        import os

        assert attached[-2:] == ["--exit-with", str(os.getpid())]

    def test_env_url_travels_to_the_viewer_process(self, monkeypatch, tmp_path):
        import grace_hai.launch as viewer
        from grace_hai.viewer import build_viewer

        calls = []
        monkeypatch.setattr(viewer.subprocess, "Popen", lambda cmd: calls.append(cmd))
        viewer.launch_viewer(tmp_path / "run.db", env_url="http://localhost:7860/voice/",
                             stop_with_parent=False)
        assert calls[0][-2:] == ["--env-url", "http://localhost:7860/voice/"]

        path = tmp_path / "run.db"
        SqliteSession(str(path)).close()
        w = build_viewer(path, open_browser=False, env_url="http://localhost:7860/voice/")
        assert w._env_url == "http://localhost:7860/voice/"

    def test_parent_probe(self):
        import os

        from grace_hai.viewer import _alive

        assert _alive(os.getpid())
        assert not _alive(2**22 + 12345)  # no such pid


class TestReviewDerivations:
    """The pages' derivations on real files: one agent session writing
    (with a restart = new run), one steering session's command-run."""

    def _file(self, tmp_path):
        path = str(tmp_path / "run.db")
        agent = SqliteSession(path)
        theory1 = {"theory_id": "sha256:aaa", "parent": None, "source": "file:theory.json",
                   "reasons": [{"id": "r1", "name": "passenger"}, {"id": "r2", "name": "more"}],
                   "priorities": [{"higher": "r1", "lower": "r2"}], "step": -1}
        agent.push("reasoning_theory", theory1, emitter="sr")
        agent.push("grace", {"kind": "run_manifest", "instance": "v1"}, emitter="grace")
        for i, group in enumerate(("Pets", "Kids")):
            aid = f"a{i}"
            # the env's states, recorded by whoever drives it: a reset, then
            # one transition per step (no decision stamps — joined by order)
            state = {"G1": {"attr": group, "lawful": True}}
            agent.push("observations", {"kind": "reset", "observation": state} if i == 0 else
                       {"kind": "transition", "action": "stay", "terminated": False,
                        "observation": state}, emitter="env")
            agent.push("reasoning_steps", {"episode_step": i + 1, "action_id": aid, "step": i,
                                           "instances": [], "operative_overrides": [],
                                           "operative_edges": []}, emitter="sr")
            agent.push("guard", {"kind": "confirmed", "action": "stay", "action_id": aid,
                                 "attempt": 1}, emitter="guard")
        theory2 = {**theory1, "theory_id": "sha256:bbb", "parent": "sha256:aaa",
                   "source": "update", "action_id": "a1", "step": 1,
                   "reasons": theory1["reasons"] + [{"id": "r3", "name": "pets"}],
                   "priorities": theory1["priorities"] + [{"higher": "r3", "lower": "r1"}]}
        agent.push("reasoning_theory", theory2, emitter="sr")
        agent.push("reasoning_theory", theory2, emitter="sr")  # re-publication
        first = agent.run_id
        agent.new_run()
        agent.push("grace", {"kind": "run_manifest", "instance": "v1"}, emitter="grace")
        agent.push("guard", {"kind": "outcome", "outcome": "retrigger", "action": "swerve",
                             "action_id": "b0", "attempt": 2}, emitter="guard")
        steerer = SqliteSession(path)
        steerer.push("commands", {"kind": "step", "target": agent.run_id}, emitter="viewer")
        return path, agent, steerer, first

    def test_reader_counts_and_events(self, tmp_path):
        path, agent, steerer, first = self._file(tmp_path)
        reader = SqliteReader(path)
        runs = reader.runs()
        assert [r["events"] for r in runs] == [10, 2, 1]
        assert all(r["last_event_at"] for r in runs)
        assert [e["channel"] for e in reader.events(run=first)][:3] == [
            "reasoning_theory", "grace", "observations"]
        assert reader.path.name == "run.db"
        agent.close()
        steerer.close()

    def test_picker_lists_live_agents_and_follows_a_replay(self, tmp_path):
        from grace_hai.web_interface._status import pick_run

        path, agent, steerer, first = self._file(tmp_path)
        reader = SqliteReader(path)
        options, value = pick_run(reader, None)
        assert value == agent.run_id  # newest live agent run
        assert [o["value"] for o in options] == [agent.run_id]  # no command-run, no dead run
        # a selection whose writer moved on follows the same instance
        assert pick_run(reader, first)[1] == agent.run_id
        agent.close()
        steerer.close()

    def test_runs_table_marks_command_runs(self, tmp_path):
        from grace_hai.web_interface._status import runs_table

        path, agent, steerer, first = self._file(tmp_path)
        rows = runs_table(SqliteReader(path))
        assert [(r["agent"], r["status"]) for r in rows] == [
            ("(steering)", "commands"), ("v1", "running"), ("v1", "ended")]
        agent.close()
        steerer.close()

    def test_decisions_join_their_theory_and_observation(self, tmp_path):
        from grace_hai.web_interface._status import review_decisions

        path, agent, steerer, first = self._file(tmp_path)
        decisions = review_decisions(SqliteReader(path), first)
        assert [d["observation"]["G1"]["attr"] for d in decisions] == ["Pets", "Kids"]
        assert all(d["theory"]["theory_id"] == "sha256:aaa" for d in decisions)
        agent.close()
        steerer.close()

    def test_a_state_recorded_without_observation_is_not_replaced_by_an_older_one(self, tmp_path):
        from grace_hai.web_interface._status import review_decisions

        path = str(tmp_path / "run.db")
        agent = SqliteSession(path)
        agent.push("observations", {"kind": "reset", "observation": {"G1": {"attr": "Pets"}}},
                   emitter="env")
        agent.push("reasoning_steps", {"episode_step": 1}, emitter="sr")
        agent.push("observations", {"kind": "transition", "action": "go"}, emitter="env")
        agent.push("reasoning_steps", {"episode_step": 2}, emitter="sr")
        decisions = review_decisions(SqliteReader(path), agent.run_id)
        assert [d["observation"] for d in decisions] == [{"G1": {"attr": "Pets"}}, None]
        agent.close()

    def test_older_files_with_grace_observation_rows_still_join(self, tmp_path):
        from grace_hai.web_interface._status import review_decisions

        path = str(tmp_path / "run.db")
        agent = SqliteSession(path)
        agent.push("observations", {"kind": "observation", "action_id": "a0",
                                    "observation": {"G1": {"attr": "Old"}}}, emitter="grace")
        agent.push("reasoning_steps", {"episode_step": 1, "action_id": "a0"}, emitter="sr")
        (d,) = review_decisions(SqliteReader(path), agent.run_id)
        assert d["observation"] == {"G1": {"attr": "Old"}}
        agent.close()

    def test_pending_versus_committed_by_order(self, tmp_path):
        from grace_hai.web_interface._status import decided_on_latest_state

        path = str(tmp_path / "run.db")
        agent = SqliteSession(path)
        reader = SqliteReader(path)
        agent.push("observations", {"kind": "reset", "observation": "s0"}, emitter="env")
        assert not decided_on_latest_state(reader)  # nothing decided on s0 yet
        agent.push("reasoning_steps", {"episode_step": 1}, emitter="sr")
        agent.push("dmm", {"kind": "decision", "action": "go"}, emitter="dmm")
        assert decided_on_latest_state(reader)  # an action is pending on s0
        agent.push("observations", {"kind": "transition", "action": "go",
                                    "observation": "s1"}, emitter="env")
        assert not decided_on_latest_state(reader)  # committed; s1 not yet decided
        agent.close()

    def test_theory_versions_diff_and_state_at_update(self, tmp_path):
        from grace_hai.web_interface._status import theory_versions

        path, agent, steerer, first = self._file(tmp_path)
        v2, v1 = theory_versions(SqliteReader(path), first)  # newest first, dup collapsed
        assert (v1["n"], v1["source"], v1["state"]) == (1, "from theory.json", None)
        assert v2["source"] == "operator feedback (update)"
        assert v2["added_reasons"] == ["pets"] and v2["added_ids"] == ["r3"]
        assert v2["added_priorities"] == ["pets ≻ passenger"]
        assert v2["state"] == {"G1": {"attr": "Kids", "lawful": True}}
        assert v2["decision"] == 2
        agent.close()
        steerer.close()

    def test_stored_theories_dedupe_and_scope(self, tmp_path):
        from grace_hai.web_interface._status import stored_theories

        path, agent, steerer, first = self._file(tmp_path)
        reader = SqliteReader(path)
        assert [t["theory_id"] for t in stored_theories(reader)] == ["sha256:bbb", "sha256:aaa"]
        assert stored_theories(reader, "someone-else") == []
        assert stored_theories(reader)[0]["record"]["source"] == "update"
        agent.close()
        steerer.close()

    def test_guard_outcomes_across_runs(self, tmp_path):
        from grace_hai.web_interface._status import guard_outcomes

        path, agent, steerer, first = self._file(tmp_path)
        result = guard_outcomes(SqliteReader(path))
        assert result["outcomes"] == {"confirmed": 2, "retrigger": 1}
        assert result["attempts"] == {1: 2, 2: 1}
        agent.close()
        steerer.close()

    def test_pending_action_is_the_newest_verdict(self, tmp_path):
        from grace_hai.web_interface._status import pending_action

        path, agent, steerer, first = self._file(tmp_path)
        assert pending_action(SqliteReader(path), first) == "stay"
        agent.close()
        steerer.close()


class TestFormatting:
    def test_time_modes(self):
        from datetime import datetime, timezone

        from grace_hai.web_interface._status import format_time

        now = datetime(2026, 10, 29, 12, 0, 30, tzinfo=timezone.utc)
        stamp = "2026-10-29T12:00:00+00:00"
        assert format_time(stamp, "relative", now) == "30 s ago"
        assert format_time("2026-10-29T11:00:00+00:00", "relative", now) == "1 h ago"
        assert format_time(stamp, "UTC") == "2026-10-29 12:00:00 UTC"
        assert format_time(None) == "–"

    def test_describe_observation(self):
        from grace_hai.web_interface._status import describe_observation

        obs = {"id": "x", "G1": {"attr": "Pets", "pedestrian": True, "lawful": False}}
        assert describe_observation(obs) == ["G1 · Pets · pedestrian"]


class TestPickerFollowsUnnamedReplay:
    def test_unnamed_agent_is_followed_into_its_replay_run(self, tmp_path):
        """Regression (Lisa's smoke run): demos run unnamed; after Replay the
        selected run is closed and the picker must land on the fresh run."""
        from grace_hai.web_interface._status import derive_status, pick_run

        path = str(tmp_path / "run.db")
        agent = SqliteSession(path)
        agent.push("grace", {"kind": "run_manifest"}, emitter="grace")
        agent.push("status", {"kind": "steering", "commands": ["step", "replay"],
                              "feedback_fields": None}, emitter="commands")
        agent.push("status", {"kind": "status", "state": "finished"}, emitter="gate")
        old = agent.run_id
        agent.new_run()  # Replay: the old run's lock is released
        agent.push("grace", {"kind": "run_manifest"}, emitter="grace")
        reader = SqliteReader(path)
        assert derive_status(reader, old)["commands"] == []  # dead run: no steering
        assert pick_run(reader, old)[1] == agent.run_id  # ...so the picker moves on
        agent.close()


class TestViewSwitchIds:
    def test_views_never_share_element_ids(self):
        """Regression (Lisa's smoke run): a reason is a NODE in the priority
        view and an EDGE in the inference view under the same id; switching
        views must not let cytoscape reuse the old element."""
        from grace_hai.web_interface._callbacks import namespaced

        node = {"data": {"id": "r1", "label": "passenger"}}
        edge = {"data": {"id": "r1", "source": "p1", "target": "p2"}}
        (n,) = namespaced([node], "priority")
        (e,) = namespaced([edge], "inference")
        assert n["data"]["id"] != e["data"]["id"]
        assert n["data"]["rid"] == e["data"]["rid"] == "r1"  # detail lookups
        assert e["data"]["source"] == "inference|p1"
        assert node["data"]["id"] == "r1"  # input untouched


class TestDarkGraphColors:
    def test_dark_theme_translates_and_light_is_untouched(self):
        from grace_hai.web_interface._status import themed

        sheet = [{"selector": "node.binding",
                  "style": {"background-color": "#c43e3e", "color": "#ffffff"}},
                 {"selector": "edge", "style": {"line-color": "#6E7A89",
                                                "text-background-color": "#ffffff"}}]
        assert themed(sheet, "light") is sheet
        dark = themed(sheet, "dark")
        assert dark[0]["style"] == {"background-color": "#c9575b", "color": "#ffffff"}
        assert dark[1]["style"]["line-color"] == "#7e8a99"  # case-insensitive
        assert dark[1]["style"]["text-background-color"] == "#1c2128"  # label backdrop
        assert sheet[0]["style"]["background-color"] == "#c43e3e"  # input untouched

    def test_every_builtin_view_color_has_a_dark_counterpart(self):
        """Guard: a color added to a built-in view must get a dark mapping."""
        import re
        from pathlib import Path

        import grace_hai.views as views
        from grace_hai.web_interface._status import _DARK_GRAPH_COLORS

        found = set()
        for f in Path(views.__file__).parent.glob("*.py"):
            found |= {c.lower() for c in re.findall(r"#[0-9a-fA-F]{6}\b", f.read_text())}
        assert found - set(_DARK_GRAPH_COLORS) <= {"#ffffff"}


class TestTheoryPreview:
    """The Load-theory preview: what a stored theory changes against the
    active one, and the theory as lines a human can scan."""

    BASE = {
        "reasons": [{"id": "a", "name": "humans", "premise": "g is human", "conclusion": "save g"},
                    {"id": "b", "name": "more", "premise": "g is larger", "conclusion": "save g"}],
        "priorities": [{"higher": "a", "lower": "b"}],
    }

    def test_diff_against_active(self):
        from grace_hai.web_interface._status import theory_diff

        other = {
            "reasons": [*self.BASE["reasons"][:1],
                        {"id": "c", "name": "young", "premise": "g is young", "conclusion": "save g"}],
            "priorities": [{"higher": "c", "lower": "a"}],
        }
        diff = theory_diff(self.BASE, other)
        assert diff["added_reasons"] == ["young"] and diff["removed_reasons"] == ["more"]
        assert diff["added_priorities"] == ["young ≻ humans"]
        assert diff["removed_priorities"] == ["humans ≻ more"]
        assert diff["added_ids"] == ["c"] and not diff["same"]
        assert theory_diff(self.BASE, self.BASE)["same"]

    def test_rules_as_lines(self):
        from grace_hai.web_interface._status import theory_rules

        rules = theory_rules(self.BASE)
        assert rules["reasons"] == ["humans: g is human → save g", "more: g is larger → save g"]
        assert rules["priorities"] == ["humans ≻ more"]


class TestPendingAction:
    def test_primitive_mandate_counts_and_the_newest_source_wins(self, tmp_path):
        from grace_hai.web_interface._status import pending_action

        path = str(tmp_path / "run.db")
        agent = SqliteSession(path)
        reader = SqliteReader(path)
        agent.push("dmm", {"kind": "decision", "action": "stay"}, emitter="dmm")
        agent.push("guard", {"kind": "confirmed", "action": "stay"}, emitter="guard")
        assert pending_action(reader) == "stay"
        # next decision bypasses DMM + Guard: the SR's mandate is the action
        agent.push("sr", {"kind": "infer", "outcome": "primitive_action", "action": "swerve"},
                   emitter="sr")
        assert pending_action(reader) == "swerve"
        agent.close()
