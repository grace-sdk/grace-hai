"""Page construction: the viewer shell (topbar with process picker + status
chip, icon rail) and its four pages — Monitoring, Runs & Review, Analysis,
Settings — as the Dash component tree.

Receives the dash modules (`html`, `dcc`, `cyto`, `ag`) as parameters rather
than importing them, so importing this module never pulls in the optional
dash install — the sole `import dash` stays in `interface._start_server`.
"""

from __future__ import annotations

import base64
from typing import Any, Callable

from grace_hai.web_interface import _ids
from grace_hai.web_interface._elements import _contains_id

# Rail icons (stroke SVG paths, 24×24) — the mock's four areas.
_ICONS = {
    "monitor": '<circle cx="12" cy="12" r="3.2"/><path d="M2.5 12s3.5-6.5 9.5-6.5 9.5 6.5 9.5 6.5-3.5 6.5-9.5 6.5S2.5 12 2.5 12z"/>',
    "runs": '<path d="M4 5h16M4 10h16M4 15h10"/><circle cx="18.5" cy="17.5" r="3"/><path d="M20.7 19.7 23 22"/>',
    "stats": '<path d="M4 20V9M10 20V4M16 20v-7M22 20H2"/>',
    "settings": '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M19.1 4.9 17 7M7 17l-2.1 2.1"/>',
}
_TITLES = {
    "monitor": "Monitoring",
    "runs": "Runs & Review",
    "stats": "Analysis",
    "settings": "Settings",
}

_FALLBACK_LAYOUT = {"name": "preset", "fit": True, "padding": 36}


_FIT_ICON = (
    '<path d="M4 9V5a1 1 0 0 1 1-1h4M15 4h4a1 1 0 0 1 1 1v4M20 15v4a1 1 0 0 1-1 '
    '1h-4M9 20H5a1 1 0 0 1-1-1v-4"/>'
)


def _fit_button(html: Any, ident: str) -> Any:
    """The canvas's "fit to view" control: a quiet corner icon (tooltip =
    its label) — navigation, not an action, so it must not compete with
    the steering buttons."""
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        'stroke="black" stroke-width="2" stroke-linecap="round">' + _FIT_ICON + "</svg>"
    )
    url = (
        "url(data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode() + ")"
    )
    return html.Button(
        html.Span(className="ico", style={"maskImage": url, "WebkitMaskImage": url}),
        id=ident,
        n_clicks=0,
        className="fitbtn",
        title="Fit the whole graph back into view",
        **{"aria-label": "Fit graph to view"},
    )


def _icon(html: Any, page: str) -> Any:
    """A rail icon as a CSS mask, so it takes the button's color (muted;
    accent when active) — the mock's stroke icons."""
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        'stroke="black" stroke-width="2">' + _ICONS[page] + "</svg>"
    )
    url = (
        "url(data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode() + ")"
    )
    return html.Span(className="ico", style={"maskImage": url, "WebkitMaskImage": url})


def build_layout(
    html: Any,
    dcc: Any,
    cyto: Any,
    ag: Any = None,
    *,
    steering: bool,
    layout_fn: Callable[[Any, Any], Any] | None,
    view_switch: bool = False,
    default_view: str = "priority",
    initial_stylesheet: list[dict[str, Any]] | None = None,
    initial_layout: dict[str, Any] | None = None,
    poll_ms: int = 500,
    db_label: str = "",
    env_url: str | None = None,
) -> Any:
    """Build the full page — the mock's frame: topbar (process picker +
    status chip), icon rail, four pages. `steering` (a CommandWriter is
    configured) gates the optional pieces in lock-step with the callback
    registration in `interface._start_server`.
    `ag` is `dash_ag_grid` (the review tables); without it the Runs &
    Review page shows an install hint instead. `env_url` embeds that page
    as the environment panel's body, in place of the recorded observation."""
    monitor = _monitor_page(
        html,
        dcc,
        cyto,
        steering=steering,
        layout_fn=layout_fn,
        view_switch=view_switch,
        default_view=default_view,
        initial_stylesheet=initial_stylesheet,
        initial_layout=initial_layout,
        env_url=env_url,
    )
    pages = {
        "monitor": monitor,
        "runs": _runs_page(html, dcc, cyto, ag, db_label, view_switch, default_view)
        if ag is not None
        else html.P(
            "Runs & Review needs dash-ag-grid (pip install dash-ag-grid).",
            className="legend-empty",
            style={"padding": "18px"},
        ),
        "stats": _stats_page(html, db_label),
        "settings": _settings_page(html, dcc),
    }
    rail = html.Nav(
        [
            html.Button(
                _icon(html, p),
                id=_ids.rail(p),
                title=_TITLES[p],
                n_clicks=0,
                className="active" if p == "monitor" else "",
            )
            for p in _ids.PAGES
        ],
        className="rail",
        **{"aria-label": "Areas"},
    )
    picker = html.Details(
        [
            html.Summary(
                [
                    html.Span(id=_ids.PICKER_DOT, className="dot"),
                    html.Span("no live agent run", id=_ids.PICKER_LABEL),
                    html.Span("\u25be", className="caret"),
                ],
                className="procselect",
            ),
            html.Div(id=_ids.PICKER_MENU, className="procmenu"),
        ],
        id=_ids.PICKER,
        className="procwrap",
    )
    topbar = html.Div(
        [
            picker,
            html.Div(className="spacer"),
            html.Span(
                [html.Span(className="pulse"), html.Span("\u2014")],
                id=_ids.CHIP,
                className="chip",
            ),
        ],
        className="topbar",
    )
    return html.Div(
        [
            topbar,
            html.Div(
                [
                    rail,
                    html.Div(
                        [
                            html.Div(
                                pages[p],
                                id=_ids.page_div(p),
                                className="page",
                                style={} if p == "monitor" else _ids.HIDDEN,
                            )
                            for p in _ids.PAGES
                        ],
                        className="pages",
                    ),
                ],
                className="appbody",
            ),
            *([_feedback_modal(html)] if steering else []),
            dcc.Interval(id=_ids.POLL, interval=poll_ms),
            dcc.Interval(id=_ids.SLOW_POLL, interval=max(poll_ms * 4, 1500)),
            dcc.Location(id=_ids.URL, refresh=False),
            dcc.Store(id=_ids.PAGE, data="monitor"),
            dcc.Store(id=_ids.PICKED, data=None),
            dcc.Store(id=_ids.SELECTED_RUN, data=None),
            dcc.Store(id=_ids.THEME, data="light"),
            dcc.Store(
                id=_ids.SETTINGS,
                data={"theme": "system", "ts": "relative", "outcomes": True},
            ),
            dcc.Store(id=_ids.SEEN, data=[0, 0, None, None]),
            dcc.Store(id=_ids.KEY_SEEN, data=None),
            dcc.Store(id=_ids.SELECTED_NODE, data=None),
            dcc.Store(id=_ids.STATUS, data=None),
            dcc.Store(id=_ids.NOTICES_SEEN, data=[]),
            dcc.Store(id=_ids.REVIEW_RUN, data=None),
            dcc.Store(id=_ids.FACET, data="steps"),
            dcc.Store(id=_ids.REV_IDX, data=0),
            dcc.Store(id=_ids.ENV_SEEN, data=[-1, None]),
        ],
        id=_ids.THEME_ROOT,
        className="app",
    )


# ── 1 · monitoring ───────────────────────────────────────────────────────


def _monitor_page(
    html: Any,
    dcc: Any,
    cyto: Any,
    *,
    steering: bool,
    layout_fn: Callable[[Any, Any], Any] | None,
    view_switch: bool,
    default_view: str,
    initial_stylesheet: list[dict[str, Any]] | None,
    initial_layout: dict[str, Any] | None,
    env_url: str | None = None,
) -> Any:
    head = html.Div(
        [
            html.P(
                ["Reasoning \u00b7 step ", html.Span("0", id=_ids.STEP_NUM)],
                className="paneltitle",
                style={"margin": 0},
            ),
            html.Div(
                [
                    html.Div(id=_ids.HOW_TO_READ, className="legend-slot"),
                    dcc.RadioItems(
                        id=_ids.VIEW_CHOICE,
                        options=[
                            {"label": "Priority graph", "value": "priority"},
                            {"label": "Inference graph", "value": "inference"},
                        ],
                        value=default_view,
                        inline=True,
                        className="seg",
                        persistence=True,
                        persistence_type="local",
                        style={} if view_switch else {"display": "none"},
                    ),
                ],
                className="right",
            ),
        ],
        className="graphhead",
    )
    reason_area = html.Div(
        [
            head,
            html.Div(
                [
                    cyto.Cytoscape(
                        id=_ids.GRAPH,
                        layout=initial_layout or _FALLBACK_LAYOUT,
                        style={
                            "width": "100%",
                            "height": "100%",
                            "position": "absolute",
                            "inset": "0",
                        },
                        stylesheet=initial_stylesheet or [],
                        elements=[],
                        # Wheel/pinch zoom and drag-pan, bounded; node-drag
                        # stays off (positions are the layout's).
                        userZoomingEnabled=True,
                        userPanningEnabled=True,
                        minZoom=0.2,
                        maxZoom=5,
                        autoungrabify=True,
                    ),
                    html.Div(
                        "no decision yet",
                        id=_ids.REASON_EMPTY,
                        className="reason-empty",
                    ),
                    _fit_button(html, _ids.GRAPH_FIT),
                ],
                className="graphbox",
            ),
        ],
        id=_ids.REASON_AREA,
        className="graphpanel",
    )
    env_area = html.Div(
        [
            html.Button(
                [html.Span("Environment"), html.Span(className="chev")],
                className="paneltitle envtoggle",
                n_clicks=0,
                title="Collapse / expand the environment panel",
            ),
            # An embedded page stands in for the recorded observation: the
            # body stays in the tree (its poller writes to it) but is hidden.
            *(
                [
                    html.Iframe(
                        src=env_url,
                        className="envframe",
                        title="Environment",
                        # the page may be a live call with the agent
                        allow="microphone; camera; autoplay; speaker-selection",
                    )
                ]
                if env_url
                else []
            ),
            html.Div(id=_ids.ENV_BODY, style=_ids.HIDDEN if env_url else {}),
            html.Div("", id=_ids.PENDING),
        ],
        id=_ids.ENV_AREA,
        className="envpanel embed" if env_url else "envpanel",
    )
    side_panel = html.Div(
        [html.Div(id=_ids.NODE_DETAIL), html.Div(id=_ids.LEGEND)],
        className="sidepanel",
    )

    if layout_fn is not None:
        content = layout_fn(reason_area, env_area)
        if not _contains_id(content, _ids.REASON_AREA):
            raise ValueError(
                "custom layout must embed the reason area (the component "
                "passed as its first argument) exactly once."
            )
        if not _contains_id(content, _ids.ENV_AREA):
            raise ValueError(
                "custom layout must embed the env area (the component "
                "passed as its second argument) exactly once."
            )
        arranged = [html.Div([content, _vsplit(html), side_panel], className="panels")]
    else:
        arranged = [
            html.Div([reason_area, _vsplit(html), side_panel], className="panels"),
            html.Div(
                className="hsplit",
                title="Drag to resize · double-click: default height",
            ),
            env_area,
        ]

    labels = {"step": "Step", "replay": "Replay", "feedback": "Feedback"}
    steering_block: list[Any] = []
    if steering:
        steering_block = [
            *[
                html.Button(
                    labels[b],
                    id=_ids.btn(b),
                    n_clicks=0,
                    disabled=True,
                    className="btn primary" if b == "step" else "btn",
                    style={"display": "none"},
                )
                for b in _ids.STEERING_BUTTONS
            ],
            html.Details(
                [
                    html.Summary("Load theory \u25be", className="btn"),
                    html.Div(
                        [
                            dcc.Store(id=_ids.THEORY_PICK, data=None),
                            html.Div(
                                [
                                    html.Div("stored theories", className="menuhead"),
                                    html.Div(
                                        dcc.RadioItems(
                                            id=_ids.THEORY_SCOPE,
                                            options=[
                                                {
                                                    "label": "this instance",
                                                    "value": "instance",
                                                },
                                                {
                                                    "label": "all in this file",
                                                    "value": "file",
                                                },
                                            ],
                                            value="instance",
                                            inline=True,
                                            className="seg",
                                        ),
                                        style={"padding": "0 9px 6px"},
                                    ),
                                    html.Div(
                                        id=_ids.THEORY_MENU, className="tpicklist"
                                    ),
                                ],
                                className="tpickleft",
                            ),
                            html.Div(
                                [
                                    html.Div(
                                        id=_ids.THEORY_PREVIEW, className="tpreview"
                                    ),
                                    html.Div(
                                        [
                                            html.Span(
                                                "validated before swap \u00b7 applies to the "
                                                "paused decision",
                                                className="menuhead",
                                            ),
                                            html.Button(
                                                "Load this theory",
                                                id=_ids.THEORY_LOAD,
                                                n_clicks=0,
                                                disabled=True,
                                                className="btn primary",
                                            ),
                                        ],
                                        className="tpickfoot",
                                    ),
                                ],
                                className="tpickright",
                            ),
                        ],
                        className="runmenu theorypick",
                    ),
                ],
                id=_ids.THEORY_MENU_WRAP,
                className="menuwrap",
                style={"display": "none"},
            ),
            html.Span("", id=_ids.COMMAND_ERROR, className="command-error"),
        ]
    controls = html.Div(
        [*steering_block, html.Div(id=_ids.GUARD_SUMMARY, className="guardslot")],
        className="controls",
    )
    # The controls band sits at the bottom of a viewport-high page (as in
    # the mock) and never scrolls away: only the content above it scrolls.
    # An embedded environment page (env_url) is a live view that must stay
    # whole on screen: there the graph area gives way to it (`envembed`).
    return html.Div(
        [html.Div(arranged, className="scroll"), controls],
        className="monitor envembed" if env_url else "monitor",
    )


def _vsplit(html: Any) -> Any:
    """The draggable divider between graph and side panel (behavior: the
    page script in `_styles`; sizes persist per browser)."""
    return html.Div(
        html.Button(
            className="splitbtn", n_clicks=0, title="Collapse / expand the side panel"
        ),
        className="vsplit",
        title="Drag to resize · double-click: fit to the graph",
    )


def _feedback_modal(html: Any) -> Any:
    return html.Div(
        html.Div(
            [
                html.H2("Give feedback"),
                html.Div(id=_ids.FB_BODY),
                html.Div(
                    [
                        html.Button(
                            "Cancel", id=_ids.FB_CANCEL, className="btn", n_clicks=0
                        ),
                        html.Button(
                            "Submit",
                            id=_ids.FB_SUBMIT,
                            className="btn primary",
                            disabled=True,
                            n_clicks=0,
                        ),
                    ],
                    className="modal-actions",
                ),
            ],
            className="modal-card",
        ),
        id=_ids.FEEDBACK_MODAL,
        className="modal-overlay",
        style={"display": "none"},
    )


# ── 2 · runs & review ────────────────────────────────────────────────────


_GRID_THEME = {
    "function": (
        "themeQuartz.withParams({fontFamily: 'IBM Plex Sans, sans-serif', fontSize: 12.5,"
        " headerFontFamily: 'IBM Plex Mono, monospace', headerFontSize: 10.5,"
        " headerTextColor: 'var(--ink-soft)', headerBackgroundColor: 'var(--chrome-2)',"
        " backgroundColor: 'var(--chrome)', foregroundColor: 'var(--ink)',"
        " borderColor: 'var(--line)', accentColor: 'var(--accent)',"
        " selectedRowBackgroundColor: 'color-mix(in srgb, var(--accent) 9%, transparent)',"
        " rowHoverColor: 'var(--chrome-2)', wrapperBorderRadius: 8, rowHeight: 32,"
        " headerHeight: 32, spacing: 6})"
    )
}


def _runs_page(
    html: Any,
    dcc: Any,
    cyto: Any,
    ag: Any,
    db_label: str,
    view_switch: bool = False,
    default_view: str = "priority",
) -> Any:
    runs_grid = ag.AgGrid(
        id=_ids.RUNS_GRID,
        columnDefs=[
            {
                "field": "run",
                "headerName": "run id",
                "width": 120,
                "cellStyle": {"fontFamily": "IBM Plex Mono, monospace"},
            },
            {
                "field": "agent",
                "headerName": "run",
                "filter": True,
                "cellStyle": {"fontFamily": "IBM Plex Mono, monospace"},
            },
            {"field": "started", "headerName": "started"},
            {"field": "events", "headerName": "events", "width": 100},
            {
                "field": "status",
                "headerName": "status",
                "filter": True,
                "cellStyle": {
                    "fontFamily": "IBM Plex Mono, monospace",
                    "fontSize": "11.5px",
                },
                "cellClassRules": {
                    f"st-{s}": f"params.value == '{s}'"
                    for s in (
                        "running",
                        "paused",
                        "finished",
                        "ended",
                        "crashed",
                        "commands",
                    )
                },
            },
            {
                "field": "action",
                "headerName": "",
                "width": 120,
                "cellStyle": {"color": "var(--accent)", "fontWeight": 600},
            },
        ],
        rowData=[],
        getRowId="params.data.run_id",
        defaultColDef={"sortable": True, "resizable": True, "flex": 1},
        # Fixed size, scrolling internally: more runs never grow the page.
        dashGridOptions={
            "rowSelection": {
                "mode": "singleRow",
                "checkboxes": False,
                "enableClickSelection": True,
            },
            "theme": _GRID_THEME,
        },
        style={"width": "100%", "height": "100%"},
    )
    tabs = html.Div(
        [
            *[
                html.Button(
                    label,
                    id=_ids.ftab(f),
                    n_clicks=0,
                    className="ftab active" if f == "steps" else "ftab",
                )
                for f, label in (
                    ("steps", "Reasoning history"),
                    ("events", "Events"),
                    ("theory", "Theory history"),
                )
            ],
            html.Span(
                "select a run above", id=_ids.FACET_CAPTION, className="facetrun"
            ),
            dcc.RadioItems(
                id=_ids.REV_VIEW_CHOICE,
                options=[
                    {"label": "Priority graph", "value": "priority"},
                    {"label": "Inference graph", "value": "inference"},
                ],
                value=default_view,
                inline=True,
                className="seg facetseg",
                style={} if view_switch else {"display": "none"},
            ),
        ],
        className="facettabs",
    )
    steps = html.Div(
        [
            html.Div(
                [
                    html.Button(
                        "Prev step", id=_ids.REV_PREV, className="btn", n_clicks=0
                    ),
                    html.Span("", id=_ids.REV_LABEL),
                    html.Button(
                        "Next step", id=_ids.REV_NEXT, className="btn", n_clicks=0
                    ),
                ],
                className="stepnav",
            ),
            html.Div(
                [
                    html.Div(
                        [
                            html.Div(
                                cyto.Cytoscape(
                                    id=_ids.REV_GRAPH,
                                    elements=[],
                                    stylesheet=[],
                                    layout=_FALLBACK_LAYOUT,
                                    style={
                                        "position": "absolute",
                                        "inset": "0",
                                        "width": "100%",
                                        "height": "100%",
                                    },
                                    userZoomingEnabled=True,
                                    userPanningEnabled=True,
                                    minZoom=0.2,
                                    maxZoom=5,
                                    autoungrabify=True,
                                ),
                                className="revcanvas",
                            ),
                            html.Div("", id=_ids.REV_VERDICT, className="verdict"),
                            _fit_button(html, _ids.REV_FIT),
                        ],
                        className="revgraph",
                    ),
                    html.Div(id=_ids.REV_OBS, className="revobs"),
                ],
                className="revwrap",
            ),
        ],
        id=_ids.facet_div("steps"),
    )
    events = html.Div(
        ag.AgGrid(
            id=_ids.EVENTS_GRID,
            columnDefs=[
                {"field": "seq", "width": 80},
                {
                    "field": "channel",
                    "filter": True,
                    "cellStyle": {"fontFamily": "IBM Plex Mono, monospace"},
                },
                {
                    "field": "kind",
                    "filter": True,
                    "cellStyle": {"fontFamily": "IBM Plex Mono, monospace"},
                },
                {
                    "field": "emitter",
                    "filter": True,
                    "cellStyle": {"fontFamily": "IBM Plex Mono, monospace"},
                },
                {"field": "step", "width": 80, "filter": True},
                {"field": "created_at", "headerName": "time"},
            ],
            rowData=[],
            # Stable row ids: refreshes update rows in place, so the grid
            # keeps its scroll position (and sort/filter) between polls.
            getRowId="params.data.seq",
            defaultColDef={"sortable": True, "resizable": True, "flex": 1},
            dashGridOptions={"theme": _GRID_THEME},
            style={"width": "100%", "height": "100%"},
        ),
        id=_ids.facet_div("events"),
        style=_ids.HIDDEN,
    )
    theory = html.Div(
        [
            html.Div(id=_ids.THEORY_LIST),
            dcc.Checklist(
                id=_ids.THEORY_SHOW_ALL,
                options=[{"label": " show all versions", "value": "all"}],
                value=[],
                className="toggle-check histtoggle",
            ),
        ],
        id=_ids.facet_div("theory"),
        style=_ids.HIDDEN,
    )
    return html.Div(
        [
            html.Div(
                [
                    html.P(
                        ["Runs in this file ", html.Small(f"\u00b7 {db_label}")],
                        className="pagehead",
                    ),
                    html.Button(
                        "Expand table",
                        id="runs-expand",
                        className="btn small",
                        n_clicks=0,
                        title="Give most of the page to the runs table",
                    ),
                ],
                className="runshead",
            ),
            html.Div(
                [
                    html.Div(runs_grid, className="runsbox"),
                    html.Div(
                        [tabs, html.Div([steps, events, theory], className="facetbox")],
                        className="reviewbox",
                    ),
                ],
                className="runswrap",
            ),
        ]
    )


# ── 3 · analysis ─────────────────────────────────────────────────────────


def _stats_page(html: Any, db_label: str) -> Any:
    return html.Div(
        [
            html.P(
                [
                    "Analysis ",
                    html.Small(f"\u00b7 {db_label} \u00b7 aggregates over all runs"),
                ],
                className="pagehead",
            ),
            html.Div(
                html.Div(
                    [
                        html.P(
                            "Guard outcomes \u2014 all runs in this file",
                            className="paneltitle",
                        ),
                        html.Div(id=_ids.OUTCOMES),
                    ],
                    id=_ids.OUTCOMES_CARD,
                    className="statcard",
                ),
                className="statswrap",
            ),
        ]
    )


# ── 4 · settings ─────────────────────────────────────────────────────────


def _settings_page(html: Any, dcc: Any) -> Any:
    def row(title: str, hint: str, control: Any) -> Any:
        return html.Div(
            [html.Div([html.B(title), html.Small(hint)], className="lab"), control],
            className="setrow",
        )

    return html.Div(
        [
            html.P(
                [
                    "Settings ",
                    html.Small("\u00b7 this browser only, kept across sessions"),
                ],
                className="pagehead",
            ),
            html.Div(
                [
                    html.Div(
                        [
                            html.H3("Appearance"),
                            row(
                                "Theme",
                                "follows the OS by default",
                                dcc.RadioItems(
                                    id=_ids.SET_THEME,
                                    inline=True,
                                    className="seg",
                                    options=["system", "light", "dark"],
                                    value="system",
                                    persistence=True,
                                    persistence_type="local",
                                ),
                            ),
                            row(
                                "Timestamps",
                                "how times are shown everywhere",
                                dcc.RadioItems(
                                    id=_ids.SET_TS,
                                    inline=True,
                                    className="seg",
                                    options=["relative", "local", "UTC"],
                                    value="relative",
                                    persistence=True,
                                    persistence_type="local",
                                ),
                            ),
                        ],
                        className="setgroup",
                    ),
                    html.Div(
                        [
                            html.H3("Analysis page"),
                            row(
                                "Guard outcomes",
                                "outcome counts and attempt distribution",
                                dcc.Checklist(
                                    id=_ids.SET_OUTCOMES,
                                    className="toggle-check",
                                    options=[{"label": " shown", "value": "on"}],
                                    value=["on"],
                                    persistence=True,
                                    persistence_type="local",
                                ),
                            ),
                        ],
                        className="setgroup",
                    ),
                ],
                className="setwrap",
            ),
        ]
    )
