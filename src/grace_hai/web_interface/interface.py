"""WebInterface: the GRACE viewer's window — a pure consumer of the store file.

The window reads EVERYTHING it shows through one read surface (`store=`,
typically `grace.storage.SqliteReader(path)`) and steers ONLY by writing
command rows (`writer=`, a `grace.steering.commands.CommandWriter` over the
viewer's own session). It never holds a reference to anything in the agent
process — which is why it runs in its own process (`python -m
grace_hai.viewer run.db`, or `grace_hai.launch_viewer(...)` from an agent
script), observes live files and dead ones alike, and survives the agent.

Panels, each rows of the observed run:

  - Reasoning graph: the SR's `reasoning_theory` / `reasoning_steps`
    records, interpreted by the constructor-selected `reasoning_view`
    (default priority graph; `grace_hai.views.InferenceGraphView`).
  - Guard notices: violations and outcomes from the `guard` lane, as a
    passive list (the run is never halted for them).
  - Environment (below the graph): the newest row of the `observations`
    lane — what the agent saw, rendered schema-on-read. With `env_url=`
    the panel embeds that page instead: an environment that is itself a
    page (a live call with the agent, a simulator's own view).
  - Status + steering: the gate's status rows and the poller's steering
    descriptor (both on the `status` lane) plus the writer's liveness
    probe. Steering buttons appear only for runs whose descriptor lists
    their command — a run without a poller is shown, never steered.

Requires dash, dash-cytoscape and dash-ag-grid (grace-hai's dependencies).
The Dash server runs in a daemon thread and dies with the process
(Dash has no clean shutdown API — known limitation).
"""

from __future__ import annotations

import logging
import socket
import threading
import time
import webbrowser
from typing import Any, Callable

from grace_hai._capabilities import require
from grace_hai._capabilities import check_component
from grace_hai.component_protocols import ReasoningView
from grace_hai.web_interface._const import _HOST, _INSTALL_MSG
from grace_hai.web_interface._callbacks import (
    register_monitoring,
    register_reasoning,
    register_shell,
    register_steering,
)
from grace_hai.web_interface._pages import register_analysis, register_review
from grace_hai.web_interface._layout import build_layout
from grace_hai.web_interface._styles import _FAVICON_LINK, _INDEX_STRING
from grace_hai.views import InferenceGraphView, PriorityGraphView
from grace.symbolic_reasoning.display_record import REASONING_THEORY

logger = logging.getLogger(__name__)


class DisplayStartupError(RuntimeError):
    """The display frontend cannot start at all (e.g. its port is already in use).

    Propagates instead of being logged: a window that silently failed to
    start would leave the operator watching nothing — or some other
    process's page on the same port.

    Carries ``halts_run = True`` — the duck-typed marker by which logic
    backends recognize it without importing hai.
    """

    halts_run = True


class WebInterface:
    """The viewer's web frontend. See the module docstring for the overall picture.

    Requires: `store` — the read surface the window polls (duck-typed).
    REQUIRED capability: `snapshot(channel) -> (version, payload)`.
    Used when present: `history(channel)` (status, notices), `alive()`
    (liveness), `run_id` (the observed run — the command target). The
    shipped implementation is `grace.storage.SqliteReader`.

    Args:
        store: the read surface (see above).
        writer: optional `CommandWriter` over the viewer's OWN session on
            the same file. Without it the window is a pure observer (no
            steering block at all); with it, steering buttons appear per
            run as its steering descriptor allows.
        reasoning_view: the `ReasoningView` interpreting the records
            (default: `grace_hai.views.PriorityGraphView()`).
        layout: optional callable ``layout(reason_area, env_area) ->
            component`` replacing the default arrangement of the two
            content areas (must embed each exactly once).
        env_url: optional URL of a page shown as the environment panel's
            body, in place of the recorded observation. The page is served
            by someone else (typically the agent process); it may use the
            microphone, camera and speakers.
        port: local port for the Dash server (default 8050).
        open_browser: open the page via `webbrowser.open` at start.
        quiet_server: silence the dev server's per-request access log.
        poll_ms: page poll interval in milliseconds.
    """

    def __init__(
        self,
        *,
        store: Any,
        writer: Any = None,
        reasoning_view: ReasoningView | None = None,
        layout: Callable[[Any, Any], Any] | None = None,
        env_url: str | None = None,
        port: int = 8050,
        open_browser: bool = True,
        quiet_server: bool = True,
        poll_ms: int = 500,
    ) -> None:
        require(
            store,
            "snapshot",
            f"{type(store).__name__} has no snapshot — pass a read "
            "surface over the store file: grace.storage.SqliteReader(path).",
        )
        if writer is not None:
            require(
                writer,
                "send",
                f"{type(writer).__name__} cannot send commands — pass a "
                "grace.steering.CommandWriter over your own SqliteSession.",
            )
        if layout is not None and not callable(layout):
            raise TypeError("layout must be callable: layout(reason_area, env_area)")
        if env_url is not None and not (isinstance(env_url, str) and env_url):
            raise TypeError("env_url must be the URL of the page to embed (a str)")
        self._store = store
        self._writer = writer
        self._view: ReasoningView = reasoning_view or PriorityGraphView()
        if reasoning_view is not None:
            check_component(
                reasoning_view,
                ReasoningView,
                "step",
                hint="implement scaffold(static)/step(static, stream) — see "
                "grace_hai.component_protocols.ReasoningView.",
            )
        # The Priority|Inference switch offers both built-ins, starting at
        # the configured one; a custom view is shown alone (no switch).
        if isinstance(self._view, (PriorityGraphView, InferenceGraphView)):
            self._default_view = (
                "inference"
                if isinstance(self._view, InferenceGraphView)
                else "priority"
            )
            self._views: dict[str, ReasoningView] = {
                "priority": PriorityGraphView(),
                "inference": InferenceGraphView(),
                self._default_view: self._view,
            }
            self._view_switch = True
        else:
            self._default_view = "custom"
            self._views = {"custom": self._view}
            self._view_switch = False
        self._layout_fn = layout
        self._env_url = env_url
        self._port = port
        self._open_browser = open_browser
        self._quiet_server = quiet_server
        self._poll_ms = poll_ms
        self._start_lock = threading.Lock()
        self._server_started = False

    # ── properties ──────────────────────────────────────────────────────

    @property
    def url(self) -> str:
        """Local URL the view is served at (loopback host + configured port)."""
        return f"http://{_HOST}:{self._port}"

    @property
    def store(self) -> Any:
        return self._store

    @property
    def steering(self) -> bool:
        """Whether this window can steer at all (a writer is configured)."""
        return self._writer is not None

    # ── server ──────────────────────────────────────────────────────────

    def start(self) -> "WebInterface":
        """Start serving from a daemon thread (idempotent); opens the browser
        if configured. Raises `DisplayStartupError` if the port is taken."""
        with self._start_lock:
            if self._server_started:
                return self
            self._start_server()
            self._server_started = True
        if self._open_browser:
            webbrowser.open(self.url)
        return self

    def serve(self) -> None:
        """Start and block until Ctrl-C — the viewer process's main loop."""
        self.start()
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass

    def _start_server(self) -> None:
        """Build the Dash app (layout + callbacks) and serve it from a daemon
        thread. The sole `import dash` — layout/callback modules receive their
        dash symbols from here, keeping the extra optional."""
        try:
            import dash
            import dash_cytoscape as cyto
            from dash import dcc, html
        except ImportError as exc:
            raise ImportError(_INSTALL_MSG) from exc
        try:
            import dash_ag_grid as ag  # review tables
        except ImportError:
            ag = None

        # Probe-bind the port from THIS thread before spawning the server
        # thread: `app.run` binds inside the daemon thread, where an
        # "Address already in use" error would die silently while the browser
        # opens on whatever old process is still serving the port.
        probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            probe.bind((_HOST, self._port))
        except OSError as exc:
            raise DisplayStartupError(
                f"WebInterface: port {self._port} on {_HOST} is already"
                " in use — most likely a leftover viewer is still serving"
                " there. Stop it with:\n"
                f"    kill $(lsof -tiTCP:{self._port} -sTCP:LISTEN)\n"
                "or pass a different `port=`."
            ) from exc
        finally:
            probe.close()

        cyto.load_extra_layouts()  # provides the "dagre" hierarchical layout
        if self._quiet_server:
            logging.getLogger("werkzeug").setLevel(logging.ERROR)
        app = dash.Dash(
            __name__,
            update_title=None,  # type: ignore[arg-type]
            suppress_callback_exceptions=True,
        )
        app.index_string = _INDEX_STRING.replace("{%favicon%}", _FAVICON_LINK)

        _, static = self._store.snapshot(REASONING_THEORY)
        scaffold = self._view.scaffold(static)
        path = getattr(self._store, "path", None)
        app.layout = build_layout(
            html,
            dcc,
            cyto,
            ag,
            steering=self.steering,
            layout_fn=self._layout_fn,
            view_switch=self._view_switch,
            default_view=self._default_view,
            initial_stylesheet=scaffold.get("stylesheet"),
            initial_layout=scaffold.get("layout"),
            poll_ms=self._poll_ms,
            db_label=getattr(path, "name", "") or "",
            env_url=self._env_url,
        )

        register_shell(app, self._store)
        register_reasoning(app, self._store, self._views, self._default_view)
        register_monitoring(app, self._store)
        if ag is not None:
            register_review(app, self._store, self._views, self._default_view)
        register_analysis(app, self._store)
        if self._writer is not None:
            register_steering(
                app, self._store, self._writer, self._views, self._default_view
            )

        thread = threading.Thread(
            target=lambda: app.run(port=self._port, debug=False, use_reloader=False),
            daemon=True,  # dies with the process; Dash has no clean shutdown API
            name="grace-web-interface",
        )
        thread.start()
        logger.info("WebInterface serving at %s", self.url)
