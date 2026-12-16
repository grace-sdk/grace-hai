"""Dash callbacks for the shell and the Monitoring page — navigation, the
process picker and status chip, appearance settings, the live reasoning
graph, steering (command rows out), the theory menu, guard notices and the
recorded-observation panel. (Runs & Review and Analysis live in `_pages`.)

The window is a pure file consumer: every callback reads rows through the
read surface (`store`) for the browser's SELECTED run, and steering writes
command rows through a `CommandWriter` — nothing of the agent process is
ever touched. `import dash` happens inside each register function (server
start only), so dash is never needed at import time.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

from grace_hai.component_protocols import ReasoningView
from grace_hai.web_interface import _ids
from grace_hai.web_interface._status import (
    _runs,
    button_enabled,
    decided_on_latest_state,
    derive_status,
    format_time,
    latest_observation_row,
    notices,
    pending_action,
    pick_run,
    resolve_run,
    snapshot,
    stored_theories,
    theory_diff,
    theory_rules,
    themed,
)
from grace.symbolic_reasoning.display_record import REASONING_STEPS, REASONING_THEORY

if TYPE_CHECKING:  # lazy dep: imported for real only at server start
    import dash

# When a view (or a malformed record) blows up, the page must survive:
# neutral fallbacks independent of any view.
_FALLBACK_LAYOUT: dict[str, Any] = {"name": "preset", "fit": True, "padding": 36}


def _view(
    views: dict[str, ReasoningView], name: str | None, default: str
) -> ReasoningView:
    return views.get(name or default) or views[default]


def namespaced(elements: list[dict[str, Any]], view_name: str) -> list[dict[str, Any]]:
    """Prefix every element id (and edge endpoint) with the view's name.

    The views legitimately reuse ids across element KINDS — a reason is a
    node in the priority view but an edge in the inference view. Cytoscape
    diffs elements by id, so on a view switch it would keep the old node
    for the new edge (labels floating, arrows gone). Namespacing keeps the
    two views' element spaces disjoint; the original id stays in data
    "rid" for the rule-detail lookups."""
    out = []
    for el in elements:
        data = dict(el.get("data") or {})
        if "id" in data:
            data["rid"] = data["id"]
            data["id"] = f"{view_name}|{data['id']}"
        for end in ("source", "target"):
            if end in data:
                data[end] = f"{view_name}|{data[end]}"
        out.append({**el, "data": data})
    return out


def safe_scaffold(view: ReasoningView, static: dict[str, Any] | None) -> dict[str, Any]:
    """The view's scaffold, guarded: a throwing custom view must not
    blank-screen the page."""
    try:
        return dict(view.scaffold(static))
    except Exception:
        return {
            "stylesheet": [],
            "layout": _FALLBACK_LAYOUT,
            "how_to_read": [],
            "swatches": [],
        }


# ── reasoning render helpers (shared with the Review page) ──────────────


_EMPTY_STEP = {
    "episode_step": 0,
    "instances": [],
    "operative_overrides": [],
    "operative_edges": [],
}
_ADDED_STYLE = [
    {
        "selector": ".added",
        "style": {
            "border-color": "#2e9e6b",
            "border-width": 2.5,
            "border-style": "dashed",
            "color": "#2e9e6b",
        },
    },
]


def theory_graph(
    view: ReasoningView,
    theory: dict[str, Any],
    theme: str | None,
    added_ids: list[str],
    height: str,
) -> Any:
    """A static, non-interactive rendering of a stored theory in `view` (no
    decision: nothing holds), reasons in `added_ids` drawn dashed green.
    None when the view cannot draw the record."""
    import dash_cytoscape as cyto
    from dash import html

    try:
        model = view.step(theory, _EMPTY_STEP)
        added = set(added_ids)
        elements = [
            {**el, "classes": f"{el.get('classes', '')} added".strip()}
            if el.get("data", {}).get("id") in added
            else el
            for el in model["elements"]
        ]
        scaffold = safe_scaffold(view, theory)
    except Exception:
        return None
    return html.Div(
        cyto.Cytoscape(
            elements=themed(elements, theme),
            stylesheet=themed(scaffold["stylesheet"], theme) + _ADDED_STYLE,
            # tight fit: small boxes must keep the plates readable
            layout={**scaffold["layout"], "padding": 8},
            style={"width": "100%", "height": height},
            userZoomingEnabled=False,
            autoungrabify=True,
        ),
        className="histgraph",
    )


def instance_cells(html: Any, item: dict[str, Any]) -> list[Any]:
    """Rule text + status badge + ≺/⚡ chips for one instantiation —
    identical in the legend rows and the node-detail card."""
    cells: list[Any] = [
        html.Span(
            [item["premise"], html.Span(" → ", className="sep"), item["conclusion"]],
            className="reason-text",
        ),
        html.Span(item["status"], className=f"badge {item['status']}"),
    ]
    if item.get("overridden_by"):
        cells.append(
            html.Span(
                "≺ " + ", ".join(item["overridden_by"]), className="override-chip mono"
            )
        )
    if item.get("tied_with"):
        # The chip names the tie's WINNERS — only the ⚡ glyph keeps the
        # amber; the names stay in plain ink.
        cells.append(
            html.Span(
                [
                    html.Span("⚡ ", className="chip-glyph"),
                    ", ".join(item["tied_with"]),
                ],
                className="tie-chip mono",
            )
        )
    return cells


def legend_children(
    html: Any, legend: dict[str, list[Any]], stream: dict[str, Any] | None = None
) -> list[Any]:
    """The side panel in the mock's form: "Decision N · episode_step N",
    one row per triggered reason instance (name, rule, status badge, the
    reasons it lost to), then the declared priorities with the operative
    ones marked."""
    children: list[Any] = []
    if stream is not None:
        decision = stream.get("step")
        children.append(
            html.Div(
                [
                    f"Decision {decision + 1 if isinstance(decision, int) else '?'}",
                    html.Small(
                        f" \u00b7 episode_step {stream.get('episode_step', '?')}"
                    ),
                ],
                className="stepbadge",
            )
        )
    if not legend["reasons"]:
        children.append(
            html.P("no reason triggered in this step", className="legend-empty")
        )
    for item in legend["reasons"]:
        row: list[Any] = [
            html.Span(item["status"], className=f"badge {item['status']}"),
            html.Div(item["name"], className="rname"),
            html.Div(
                [
                    item["premise"],
                    html.Span(" \u2192 ", className="sep"),
                    item["conclusion"],
                ],
                className="rtext",
            ),
        ]
        if item.get("overridden_by"):
            row.append(
                html.Div(
                    "\u227a " + ", ".join(item["overridden_by"]), className="chiprow"
                )
            )
        if item.get("tied_with"):
            row.append(
                html.Div(
                    "\u26a1 tied with " + ", ".join(item["tied_with"]),
                    className="chiprow tie",
                )
            )
        children.append(html.Div(row, className="irow"))
    rows = [
        html.Div(row["text"], className="prow op" if row["operative"] else "prow")
        for row in legend["priorities"]
    ] or [html.Div("(none declared)", className="prow")]
    children.append(
        html.Div(
            [html.P("Priorities", className="paneltitle"), *rows], className="prios"
        )
    )
    return children


def _attr_line(key: str, value: Any) -> str | None:
    if value is True:
        return str(key)
    if value is False or value is None:
        return None
    if isinstance(value, str):
        return value
    return f"{key}: {value}"


def render_observation(html: Any, observation: Any) -> list[Any]:
    """Schema-on-read: in a mapping, every mapping-valued entry renders as
    one card (e.g. the moral-machine groups) with one line per attribute —
    strings as themselves, true flags as their name, false/empty flags
    omitted; anything else renders as formatted JSON."""
    import json

    if isinstance(observation, dict):
        cards = {k: v for k, v in observation.items() if isinstance(v, dict)}
        if cards:
            return [
                html.Div(
                    [
                        html.Div(
                            [
                                html.H4(str(name)),
                                *[
                                    html.Div(line, className="gattr")
                                    for line in (
                                        _attr_line(k, v) for k, v in attrs.items()
                                    )
                                    if line is not None
                                ],
                            ],
                            className="gcard",
                        )
                        for name, attrs in cards.items()
                    ],
                    className="envgrid",
                )
            ]
    return [
        html.Pre(json.dumps(observation, indent=2, default=str), className="env-text")
    ]


# ── shell: navigation, picker, chip, appearance ─────────────────────────


def register_shell(app: "dash.Dash", store: Any) -> None:
    import dash
    from dash import html

    # Pages are linkable: the rail sets the URL path, the path sets the page
    # (/ = Monitoring, /runs, /stats, /settings).
    @app.callback(
        dash.Output(_ids.URL, "pathname"),
        [dash.Input(_ids.rail(p), "n_clicks") for p in _ids.PAGES],
        prevent_initial_call=True,
    )
    def _navigate(*_clicks: int) -> str:
        page = str(dash.ctx.triggered_id or _ids.rail("monitor")).removeprefix("rail-")
        return "/" if page == "monitor" else f"/{page}"

    @app.callback(dash.Output(_ids.PAGE, "data"), [dash.Input(_ids.URL, "pathname")])
    def _route(path: str | None) -> str:
        page = (path or "/").strip("/") or "monitor"
        return page if page in _ids.PAGES else "monitor"

    @app.callback(
        [dash.Output(_ids.page_div(p), "style") for p in _ids.PAGES]
        + [dash.Output(_ids.rail(p), "className") for p in _ids.PAGES],
        [dash.Input(_ids.PAGE, "data")],
    )
    def _show_page(page: str) -> tuple[Any, ...]:
        styles = [{} if p == page else _ids.HIDDEN for p in _ids.PAGES]
        classes = ["active" if p == page else "" for p in _ids.PAGES]
        return (*styles, *classes)

    # The picker: the operator's explicit pick (PICKED) or the follow rule
    # decides the selection; the label carries the run's freshness.
    @app.callback(
        [
            dash.Output(_ids.SELECTED_RUN, "data"),
            dash.Output(_ids.PICKER_LABEL, "children"),
            dash.Output(_ids.PICKER_MENU, "children"),
            dash.Output(_ids.PICKER_DOT, "className"),
        ],
        [dash.Input(_ids.POLL, "n_intervals"), dash.Input(_ids.PICKED, "data")],
        [
            dash.State(_ids.SELECTED_RUN, "data"),
            dash.State(_ids.SETTINGS, "data"),
            dash.State(_ids.STATUS, "data"),
        ],
    )
    def _refresh_picker(
        _n: int,
        picked: str | None,
        current: str | None,
        settings: dict[str, Any] | None,
        status: dict[str, Any] | None,
    ) -> tuple[Any, ...]:
        wanted = picked if dash.ctx.triggered_id == _ids.PICKED else current
        options, value = pick_run(store, wanted)
        row = next((r for r in _runs(store) if r["run_id"] == value), None)
        if row is None or value is None:
            return (
                dash.no_update if value == current else value,
                "no live agent run",
                [html.Div("no live agent run", className="menuhead")],
                "dot",
            )
        mode = (settings or {}).get("ts", "relative")
        label = [
            html.Span(row.get("instance") or "unnamed", className="mono"),
            html.Span(
                f" \u00b7 run {value[:8]}\u2026 \u00b7 "
                f"{format_time(row.get('last_event_at'), mode)}",
                className="soft",
            ),
        ]
        menu = [html.Div("live agent runs", className="menuhead")] + [
            html.Button(
                o["label"],
                id={"type": _ids.PICK_ITEM, "run": o["value"]},
                n_clicks=0,
                className="menuitem cur" if o["value"] == value else "menuitem",
            )
            for o in options
        ]
        state = (
            (status or {}).get("state", "")
            if (status or {}).get("run") == value
            else ""
        )
        # Re-writing an unchanged selection would re-fire everything that
        # reads it — e.g. the Review graph re-fits and drops the user's zoom.
        selection = dash.no_update if value == current else value
        return selection, label, menu, f"dot {state}"

    @app.callback(
        [dash.Output(_ids.PICKED, "data"), dash.Output(_ids.PICKER, "open")],
        [dash.Input({"type": _ids.PICK_ITEM, "run": dash.ALL}, "n_clicks")],
        prevent_initial_call=True,
    )
    def _pick(clicks: list[int]) -> tuple[Any, bool]:
        triggered = dash.ctx.triggered_id
        if not triggered or not any(clicks):
            raise dash.exceptions.PreventUpdate
        return triggered["run"], False

    @app.callback(
        [dash.Output(_ids.CHIP, "children"), dash.Output(_ids.CHIP, "className")],
        [dash.Input(_ids.STATUS, "data")],
    )
    def _chip(status: dict[str, Any] | None) -> tuple[Any, str]:
        state = (status or {}).get("state", "unknown")
        label = state if state != "unknown" else "\u2014"
        return [html.Span(className="pulse"), html.Span(label)], f"chip {state}"

    @app.callback(
        dash.Output(_ids.SETTINGS, "data"),
        [
            dash.Input(_ids.SET_THEME, "value"),
            dash.Input(_ids.SET_TS, "value"),
            dash.Input(_ids.SET_OUTCOMES, "value"),
        ],
    )
    def _settings(theme: str, ts: str, outcomes: list[str]) -> dict[str, Any]:
        return {
            "theme": theme or "system",
            "ts": ts or "relative",
            "outcomes": "on" in (outcomes or []),
        }

    # One view preference, two switches (Monitoring header, Review tab bar):
    # whichever was flipped sets both — a single callback, so no cycle.
    @app.callback(
        [
            dash.Output(_ids.VIEW_CHOICE, "value"),
            dash.Output(_ids.REV_VIEW_CHOICE, "value"),
        ],
        [
            dash.Input(_ids.VIEW_CHOICE, "value"),
            dash.Input(_ids.REV_VIEW_CHOICE, "value"),
        ],
    )
    def _sync_view(main: str | None, review: str | None) -> tuple[Any, Any]:
        value = review if dash.ctx.triggered_id == _ids.REV_VIEW_CHOICE else main
        return value, value

    # "system" is only knowable in the browser: resolve the effective theme
    # there, so the graph canvases (drawn, not styled) can follow it.
    app.clientside_callback(  # type: ignore[no-untyped-call]
        """function(settings) {
            var t = (settings && settings.theme) || "system";
            if (t === "system") {
                t = window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
            }
            return t;
        }""",
        dash.Output(_ids.THEME, "data"),
        dash.Input(_ids.SETTINGS, "data"),
    )

    @app.callback(
        [
            dash.Output(_ids.THEME_ROOT, "className"),
            dash.Output(_ids.OUTCOMES_CARD, "style"),
        ],
        [dash.Input(_ids.SETTINGS, "data")],
    )
    def _appearance(settings: dict[str, Any] | None) -> tuple[str, dict[str, str]]:
        settings = settings or {}
        theme = settings.get("theme", "system")
        cls = "app" if theme == "system" else f"app theme-{theme}"
        return cls, ({} if settings.get("outcomes", True) else {"display": "none"})


# ── monitoring: the live reasoning graph of the selected run ────────────


def register_reasoning(
    app: "dash.Dash", store: Any, views: dict[str, ReasoningView], default: str
) -> None:
    import dash
    from dash import html

    def _how_to_read(scaffold: dict[str, Any]) -> Any:
        """The view's how-to-read key as a "Legend" disclosure pinned to the
        graph panel's corner (click to open, click again to fold)."""

        def segments(parts: list[Any]) -> list[Any]:
            return [
                html.Span(p["em"], className="note-em") if isinstance(p, dict) else p
                for p in parts
            ]

        def bullet(b: dict[str, Any]) -> Any:
            parts: list[Any] = segments(b.get("segments", []))
            if b.get("sub"):
                parts.append(
                    html.Ul([bullet(s) for s in b["sub"]], className="note-sub")
                )
            return html.Li(parts)

        groups: list[Any] = []
        for group in scaffold.get("how_to_read", []):
            children: list[Any] = [html.P(group["title"], className="note-group-title")]
            if group.get("kind") == "swatches":
                children.append(
                    html.Ul(
                        [
                            html.Li(
                                [
                                    html.Span(className=f"swatch {s['name']}"),
                                    html.Span(s["label"]),
                                ]
                            )
                            for s in scaffold.get("swatches", [])
                        ],
                        className="note-swatches",
                    )
                )
            else:
                if group.get("lead"):
                    children.append(
                        html.P(segments(group["lead"]), className="note-lead")
                    )
                if group.get("bullets"):
                    children.append(html.Ul([bullet(b) for b in group["bullets"]]))
            groups.append(html.Div(children, className="note-group"))
        return html.Details(
            [
                html.Summary("Legend", className="key-bar"),
                html.Div(groups, className="legend-popover"),
            ],
            className="priority-note",
        )

    # Two-stage update keeps the page still between steps: the poll outputs
    # ONLY the invisible store (PreventUpdate while nothing changed); the
    # render fires only when the run, the view, or a version changed.
    @app.callback(
        dash.Output(_ids.SEEN, "data"),
        [
            dash.Input(_ids.POLL, "n_intervals"),
            dash.Input(_ids.SELECTED_RUN, "data"),
            dash.Input(_ids.VIEW_CHOICE, "value"),
            dash.Input(_ids.THEME, "data"),
        ],
        [dash.State(_ids.SEEN, "data")],
    )
    def _poll(
        _n: int,
        selected: str | None,
        view_name: str | None,
        theme: str | None,
        seen: list[Any],
    ) -> list[Any]:
        run = resolve_run(store, selected)
        stream_v, _ = snapshot(store, REASONING_STEPS, run)
        static_v, _ = snapshot(store, REASONING_THEORY, run)
        key = [stream_v, static_v, run, view_name or default, theme or "light"]
        if key == list(seen or []):
            raise dash.exceptions.PreventUpdate
        return key

    @app.callback(
        [
            dash.Output(_ids.GRAPH, "elements"),
            dash.Output(_ids.GRAPH, "stylesheet"),
            dash.Output(_ids.GRAPH, "layout"),
            dash.Output(_ids.STEP_NUM, "children"),
            dash.Output(_ids.LEGEND, "children"),
            dash.Output(_ids.REASON_EMPTY, "style"),
        ],
        [dash.Input(_ids.SEEN, "data")],
    )
    def _render_step(seen: list[Any]) -> tuple[Any, ...]:
        run, view = seen[2], _view(views, seen[3], default)
        theme = seen[4] if len(seen) > 4 else "light"
        _, stream = snapshot(store, REASONING_STEPS, run)
        _, static = snapshot(store, REASONING_THEORY, run)
        scaffold = safe_scaffold(view, static)
        sheet = themed(scaffold["stylesheet"], theme)
        if not stream:  # no decision yet (fresh run): empty state
            return [], sheet, scaffold["layout"], "0", [], {}
        try:
            # The selected view interprets the records into the render model
            # — all notation policy lives view-side.
            model = view.step(static or {}, stream)
            return (
                themed(namespaced(model["elements"], str(seen[3])), theme),
                sheet,
                scaffold["layout"],
                str(stream.get("episode_step", "?")),
                legend_children(html, model["legend"], stream),
                {"display": "none"},
            )
        except (KeyError, TypeError, AttributeError) as exc:
            return (
                [],
                sheet,
                _FALLBACK_LAYOUT,
                "?",
                [
                    html.P(
                        f"the reasoning record could not be interpreted: {exc!r}",
                        className="legend-empty",
                    )
                ],
                {"display": "none"},
            )

    # Re-fit on demand (Recenter, after zooming/panning) and on returning
    # to Monitoring: re-running the layout fits the whole graph into view.
    @app.callback(
        dash.Output(_ids.GRAPH, "layout", allow_duplicate=True),
        [dash.Input(_ids.PAGE, "data"), dash.Input(_ids.GRAPH_FIT, "n_clicks")],
        [dash.State(_ids.SEEN, "data")],
        prevent_initial_call=True,
    )
    def _refit(page: str, _clicks: int, seen: list[Any]) -> dict[str, Any]:
        if page != "monitor" or not seen:
            raise dash.exceptions.PreventUpdate
        _, static = snapshot(store, REASONING_THEORY, seen[2])
        layout = dict(safe_scaffold(_view(views, seen[3], default), static)["layout"])
        layout["refit"] = time.time()  # a fresh value makes cytoscape re-run it
        return layout

    # The how-to-read key re-renders ONLY when the theory, run or view
    # changes — re-creating it per step would snap the disclosure shut.
    @app.callback(
        [dash.Output(_ids.HOW_TO_READ, "children"), dash.Output(_ids.KEY_SEEN, "data")],
        [dash.Input(_ids.SEEN, "data")],
        [dash.State(_ids.KEY_SEEN, "data")],
    )
    def _render_key(seen: list[Any], key_seen: Any) -> tuple[list[Any], Any]:
        key = [seen[1], seen[2], seen[3]]
        if key == key_seen:
            raise dash.exceptions.PreventUpdate
        _, static = snapshot(store, REASONING_THEORY, seen[2])
        if not static:
            return [], key
        return [
            _how_to_read(safe_scaffold(_view(views, seen[3], default), static))
        ], key

    # Rule detail: selection set by tapping the element that CARRIES a rule,
    # cleared by clicking the card.
    @app.callback(
        dash.Output(_ids.SELECTED_NODE, "data"),
        [dash.Input(_ids.GRAPH, "tapNodeData")],
        prevent_initial_call=True,
    )
    def _select_node(data: dict[str, Any] | None) -> dict[str, Any] | None:
        if data is not None and "premise" not in data:
            raise dash.exceptions.PreventUpdate
        return data

    @app.callback(
        dash.Output(_ids.SELECTED_NODE, "data", allow_duplicate=True),
        [dash.Input(_ids.GRAPH, "tapEdgeData")],
        prevent_initial_call=True,
    )
    def _select_edge(data: dict[str, Any] | None) -> dict[str, Any] | None:
        if data is None or "premise" not in data:
            raise dash.exceptions.PreventUpdate
        return data

    @app.callback(
        dash.Output(_ids.SELECTED_NODE, "data", allow_duplicate=True),
        [dash.Input(_ids.NODE_DETAIL_CARD, "n_clicks")],
        prevent_initial_call=True,
    )
    def _dismiss_node(_n: int | None) -> None:
        return None

    @app.callback(
        dash.Output(_ids.NODE_DETAIL, "children"),
        [dash.Input(_ids.SELECTED_NODE, "data"), dash.Input(_ids.SEEN, "data")],
    )
    def _render_node_detail(data: dict[str, Any] | None, seen: list[Any]) -> list[Any]:
        if not data:
            return [
                html.P("Click a reason to inspect its rule.", className="detail-hint")
            ]
        _, stream = snapshot(store, REASONING_STEPS, seen[2])
        _, static = snapshot(store, REASONING_THEORY, seen[2])
        if not stream:
            return []
        try:
            model = _view(views, seen[3], default).step(static or {}, stream)
        except Exception:
            return []
        rid = data.get("rid", data.get("id"))
        status = model["statuses"].get(rid, "inactive")
        instances = [x for x in model["legend"]["reasons"] if x.get("reason_id") == rid]
        children: list[Any] = [
            html.Div(
                [
                    html.Div(
                        [
                            html.Span(data["label"], className=f"name-pill {status}"),
                            html.Span(status, className=f"badge {status}")
                            if status != "inactive"
                            else html.Span(
                                "not triggered this step", className="detail-instances"
                            ),
                        ],
                        className="detail-head",
                    ),
                    html.Span("×", className="detail-close", title="Dismiss"),
                ],
                className="detail-topline",
            ),
            html.Div(
                [
                    data["premise"],
                    html.Span(" → ", className="sep"),
                    data["conclusion"],
                ],
                className="detail-rule",
            ),
        ]
        if instances:
            children.append(
                html.P("Instantiated this step as:", className="detail-instances")
            )
            children.append(
                html.Div(
                    [
                        html.Div(
                            instance_cells(html, x),
                            className=f"detail-instance-row {x['status']}",
                        )
                        for x in instances
                    ],
                    className="detail-instance-rows",
                )
            )
        return [
            html.Div(
                children,
                id=_ids.NODE_DETAIL_CARD,
                className="detail-card",
                title="Click to dismiss",
            )
        ]


# ── monitoring: status, notices, recorded observation ───────────────────


def _notice_row(html: Any, notice: dict[str, Any]) -> Any:
    if notice.get("kind") == "violation":
        return html.Div(
            [
                html.Div(
                    [
                        "Action ",
                        html.Span(
                            str(notice.get("action", "?")),
                            className="notif-action mono",
                        ),
                        " violates:",
                    ]
                ),
                html.Ul([html.Li(str(r)) for r in notice.get("violated") or ()]),
            ],
            className="notif-row",
        )
    return html.Div(
        [
            "Outcome: ",
            html.Span(str(notice.get("outcome", "?")), className="mono"),
            " → ",
            html.Span(str(notice.get("action", "?")), className="notif-action mono"),
        ],
        className="notif-row plain",
    )


def register_monitoring(app: "dash.Dash", store: Any) -> None:
    import dash
    from dash import html

    @app.callback(
        dash.Output(_ids.STATUS, "data"),
        [dash.Input(_ids.POLL, "n_intervals"), dash.Input(_ids.SELECTED_RUN, "data")],
        [dash.State(_ids.STATUS, "data")],
    )
    def _poll_status(
        _n: int, selected: str | None, seen: dict[str, Any] | None
    ) -> dict[str, Any]:
        status = derive_status(store, resolve_run(store, selected))
        if status == seen:
            raise dash.exceptions.PreventUpdate
        return status

    @app.callback(
        [
            dash.Output(_ids.GUARD_SUMMARY, "children"),
            dash.Output(_ids.NOTICES_SEEN, "data"),
        ],
        [dash.Input(_ids.POLL, "n_intervals"), dash.Input(_ids.SELECTED_RUN, "data")],
        [dash.State(_ids.NOTICES_SEEN, "data")],
    )
    def _poll_notices(
        _n: int, selected: str | None, seen: list[Any]
    ) -> tuple[Any, list[Any]]:
        run = resolve_run(store, selected)
        version, _ = snapshot(store, "guard", run)
        key = [run, version]
        if key == list(seen or []):
            raise dash.exceptions.PreventUpdate
        found = notices(store, run)
        if not found:
            return html.Span(
                "Guard: no notices in this run", className="guardquiet"
            ), key
        label = f"Guard: {len(found)} notice{'s' if len(found) != 1 else ''} ▾"
        return html.Details(
            [
                html.Summary(label),
                html.Div([_notice_row(html, n) for n in found], className="rows"),
            ],
            className="guard-notices",
        ), key

    @app.callback(
        [
            dash.Output(_ids.ENV_BODY, "children"),
            dash.Output(_ids.PENDING, "children"),
            dash.Output(_ids.ENV_SEEN, "data"),
        ],
        [dash.Input(_ids.POLL, "n_intervals"), dash.Input(_ids.STATUS, "data")],
        [dash.State(_ids.ENV_SEEN, "data")],
    )
    def _poll_env(
        _n: int, status: dict[str, Any] | None, seen: list[Any]
    ) -> tuple[Any, Any, list[Any]]:
        status = status or {}
        run = status.get("run")
        version, row = latest_observation_row(store, run)
        # Pending vs committed BY ORDER: a decision newer than the newest
        # state is pending (while parked); a transition with no decision
        # after it shows what the committed action produced.
        decided = decided_on_latest_state(store, run)
        key = [version, run, status.get("state"), decided]
        if key == list(seen or []):
            raise dash.exceptions.PreventUpdate
        row = row or {}
        if row.get("observation") is None:
            body: Any = [html.Div("no observation recorded", className="env-empty")]
        else:
            body = render_observation(html, row["observation"])
        pending: Any = ""
        if row.get("kind") == "transition" and not decided:
            # The env's response to the committed action: what it produced.
            outcome = (
                [
                    f"{k}: {v}"
                    for k, v in (row.get("info") or {}).items()
                    if not isinstance(v, (dict, list))
                ]
                if isinstance(row.get("info"), dict)
                else []
            )
            end = " · episode finished" if row.get("terminated") else ""
            parts: list[Any] = ["Committed: ", html.B(str(row.get("action")))]
            if outcome:
                parts += [" \u00b7 ", html.Span(" \u00b7 ".join(outcome))]
            parts.append(end)
            pending = html.Div(parts, className="pending")
        elif decided and status.get("state") == "paused":
            action = pending_action(store, run)
            if action is not None:
                pending = html.Div(
                    [
                        "Pending action: ",
                        html.B(str(action)),
                        " · nothing committed yet",
                    ],
                    className="pending",
                )
        return body, pending, key


# ── monitoring: steering (command rows out) ─────────────────────────────


def register_steering(
    app: "dash.Dash",
    store: Any,
    writer: Any,
    views: dict[str, ReasoningView],
    default: str,
) -> None:
    """Buttons render iff the selected run's steering descriptor lists their
    command (no descriptor → no steering at all); every click is one command
    row addressed to the selected run. Effects arrive back through the trail
    — the window never calls into the agent."""
    import dash
    from dash import dcc, html

    def _send(status: dict[str, Any] | None, kind: str, **fields: Any) -> None:
        target = (status or {}).get("run")
        if target is not None:
            writer.send(kind, target=target, **fields)

    @app.callback(
        [
            *[dash.Output(_ids.btn(b), "style") for b in _ids.STEERING_BUTTONS],
            *[dash.Output(_ids.btn(b), "disabled") for b in _ids.STEERING_BUTTONS],
            dash.Output(_ids.THEORY_MENU_WRAP, "style"),
            dash.Output(_ids.COMMAND_ERROR, "children"),
        ],
        [dash.Input(_ids.STATUS, "data")],
    )
    def _render_buttons(status: dict[str, Any] | None) -> tuple[Any, ...]:
        status = status or {}
        commands = status.get("commands") or []
        styles = [
            {} if b in commands else {"display": "none"} for b in _ids.STEERING_BUTTONS
        ]
        disabled = [not button_enabled(b, status) for b in _ids.STEERING_BUTTONS]
        menu = {} if "load_theory" in commands else {"display": "none"}
        return (*styles, *disabled, menu, status.get("error") or "")

    @app.callback(
        dash.Output(_ids.BTN_STEP, "disabled", allow_duplicate=True),
        [dash.Input(_ids.BTN_STEP, "n_clicks")],
        [dash.State(_ids.STATUS, "data")],
        prevent_initial_call=True,
    )
    def _on_step(_n: int, status: dict[str, Any] | None) -> bool:
        _send(status, "step")
        return True  # greyed until the trail reports the next park

    @app.callback(
        dash.Output(_ids.BTN_REPLAY, "disabled", allow_duplicate=True),
        [dash.Input(_ids.BTN_REPLAY, "n_clicks")],
        [dash.State(_ids.STATUS, "data")],
        prevent_initial_call=True,
    )
    def _on_replay(_n: int, status: dict[str, Any] | None) -> bool:
        _send(status, "replay")
        return True

    # Feedback: the form is the run's DECLARED fields (descriptor).
    @app.callback(
        [
            dash.Output(_ids.FEEDBACK_MODAL, "style"),
            dash.Output(_ids.FB_BODY, "children"),
        ],
        [dash.Input(_ids.BTN_FEEDBACK, "n_clicks")],
        [dash.State(_ids.STATUS, "data")],
        prevent_initial_call=True,
    )
    def _open_feedback(_n: int, status: dict[str, Any] | None) -> tuple[Any, list[Any]]:
        # A field with `options` (the grounding's closed list) is a choice;
        # anything else free text. Optional fields are labelled as such.
        body: list[Any] = []
        for f in (status or {}).get("feedback_fields") or []:
            field_id = {"type": _ids.FB_FIELD, "key": str(f["key"])}
            label = str(f.get("label", f.get("key")))
            if f.get("required", True) is False:
                label += " (optional)"
            widget: Any
            if f.get("options"):
                widget = dcc.Dropdown(
                    id=field_id,
                    options=[str(o) for o in f["options"]],
                    value=None,
                    clearable=False,
                    searchable=True,
                    placeholder=f"Choose a {str(f.get('label', f['key'])).lower()}…",
                    className="fb-field fb-select",
                )
            else:
                component = dcc.Textarea if f.get("multiline") else dcc.Input
                extra = {"maxLength": f["max_length"]} if f.get("max_length") else {}
                widget = component(id=field_id, className="fb-field", value="", **extra)
            body += [html.Label(label, className="fb-label"), widget]
        return {}, body

    @app.callback(
        dash.Output(_ids.FB_SUBMIT, "disabled"),
        [dash.Input({"type": _ids.FB_FIELD, "key": dash.ALL}, "value")],
        [
            dash.State({"type": _ids.FB_FIELD, "key": dash.ALL}, "id"),
            dash.State(_ids.STATUS, "data"),
        ],
    )
    def _gate_submit(
        values: list[str | None],
        ids: list[dict[str, str]],
        status: dict[str, Any] | None,
    ) -> bool:
        required = {
            str(f["key"])
            for f in (status or {}).get("feedback_fields") or []
            if f.get("required", True) is not False
        }
        filled = {i["key"] for i, v in zip(ids, values) if (v or "").strip()}
        return not values or not required <= filled

    @app.callback(
        dash.Output(_ids.FEEDBACK_MODAL, "style", allow_duplicate=True),
        [dash.Input(_ids.FB_SUBMIT, "n_clicks")],
        [
            dash.State({"type": _ids.FB_FIELD, "key": dash.ALL}, "value"),
            dash.State({"type": _ids.FB_FIELD, "key": dash.ALL}, "id"),
            dash.State(_ids.STATUS, "data"),
        ],
        prevent_initial_call=True,
    )
    def _on_submit(
        _n: int,
        values: list[str | None],
        ids: list[dict[str, str]],
        status: dict[str, Any] | None,
    ) -> dict[str, str]:
        _send(
            status,
            "feedback",
            values={i["key"]: (v or "") for i, v in zip(ids, values)},
        )
        return {"display": "none"}  # a rejection comes back as a command_failed row

    @app.callback(
        dash.Output(_ids.FEEDBACK_MODAL, "style", allow_duplicate=True),
        [dash.Input(_ids.FB_CANCEL, "n_clicks")],
        prevent_initial_call=True,
    )
    def _on_cancel(_n: int) -> dict[str, str]:
        return {"display": "none"}

    # Load theory ▾: stored theories deduped by theory_id, scoped to this
    # agent instance or the whole file. A click PREVIEWS a theory (its graph,
    # what it changes against the active one, its rules); only the explicit
    # Load button sends — the FULL record travels in the row.
    def _scoped(scope: str, status: dict[str, Any]) -> list[dict[str, Any]]:
        instance = None
        if scope == "instance":
            row = next(
                (r for r in _runs(store) if r["run_id"] == status.get("run")), None
            )
            instance = (row or {}).get("instance")
        return stored_theories(store, instance)

    def _active(status: dict[str, Any]) -> dict[str, Any] | None:
        _, theory = snapshot(store, REASONING_THEORY, status.get("run"))
        return theory if isinstance(theory, dict) else None

    @app.callback(
        dash.Output(_ids.THEORY_MENU, "children"),
        [
            dash.Input(_ids.SLOW_POLL, "n_intervals"),
            dash.Input(_ids.THEORY_SCOPE, "value"),
            dash.Input(_ids.STATUS, "data"),
            dash.Input(_ids.THEORY_PICK, "data"),
            dash.Input(_ids.SETTINGS, "data"),
        ],
    )
    def _theory_menu(
        _n: int,
        scope: str,
        status: dict[str, Any] | None,
        pick: str | None,
        settings: dict[str, Any] | None,
    ) -> list[Any]:
        status = status or {}
        if "load_theory" not in (status.get("commands") or []):
            return []
        items = _scoped(scope, status)
        if not items:
            return [html.Div("no stored theories", className="menuhead")]
        active = _active(status)
        active_id = (active or {}).get("theory_id")
        ts = (settings or {}).get("ts", "relative")
        rows = []
        for item in items:
            diff = theory_diff(active, item["record"])
            is_active = item["theory_id"] == active_id
            if is_active or active is None:
                change = None
            elif diff["same"]:
                change = "same rules as active"
            else:

                def _pm(added: list[str], removed: list[str], noun: str) -> str:
                    signs = " ".join(
                        t
                        for t in (
                            f"+{len(added)}" if added else "",
                            f"−{len(removed)}" if removed else "",
                        )
                        if t
                    )
                    return f"{signs} {noun}" if signs else ""

                change = "vs active: " + " · ".join(
                    t
                    for t in (
                        _pm(diff["added_reasons"], diff["removed_reasons"], "reasons"),
                        _pm(
                            diff["added_priorities"],
                            diff["removed_priorities"],
                            "priorities",
                        ),
                    )
                    if t
                )
            rows.append(
                html.Button(
                    [
                        html.Div(
                            [
                                html.B(item["short"], className="mono"),
                                html.Span(f" · {item['origin']}"),
                                *(
                                    [html.Span("active", className="tbadge")]
                                    if is_active
                                    else []
                                ),
                            ],
                            className="tline",
                        ),
                        html.Small(
                            f"{item['counts']} · {format_time(item['created_at'], ts)}"
                            + (
                                f" · {item['instance']}"
                                if scope == "file" and item["instance"]
                                else ""
                            )
                        ),
                        *([html.Small(change, className="tchange")] if change else []),
                    ],
                    id={"type": _ids.LOAD_ITEM, "tid": item["theory_id"]},
                    n_clicks=0,
                    className="menuitem titem"
                    + (" cur" if item["theory_id"] == pick else ""),
                    title=item["theory_id"],
                )
            )
        return rows

    @app.callback(
        dash.Output(_ids.THEORY_PICK, "data"),
        [dash.Input({"type": _ids.LOAD_ITEM, "tid": dash.ALL}, "n_clicks")],
        prevent_initial_call=True,
    )
    def _on_pick(clicks: list[int]) -> str:
        triggered = dash.ctx.triggered_id
        if not triggered or not any(clicks):
            raise dash.exceptions.PreventUpdate
        return str(triggered["tid"])

    @app.callback(
        [
            dash.Output(_ids.THEORY_PREVIEW, "children"),
            dash.Output(_ids.THEORY_LOAD, "disabled"),
        ],
        [
            dash.Input(_ids.THEORY_PICK, "data"),
            dash.Input(_ids.STATUS, "data"),
            dash.Input(_ids.VIEW_CHOICE, "value"),
            dash.Input(_ids.THEME, "data"),
        ],
    )
    def _preview(
        pick: str | None,
        status: dict[str, Any] | None,
        view_name: str | None,
        theme: str | None,
    ) -> tuple[list[Any], bool]:
        status = status or {}
        record = (
            next(
                (
                    t["record"]
                    for t in stored_theories(store, None)
                    if t["theory_id"] == pick
                ),
                None,
            )
            if pick
            else None
        )
        if record is None:
            return [
                html.P(
                    "Click a theory on the left to preview it here: its graph, "
                    "what it changes compared with the active theory, and its rules.",
                    className="legend-empty",
                )
            ], True
        active = _active(status)
        diff = theory_diff(active, record)
        if active is None:
            change: list[Any] = [html.Small("no active theory to compare with")]
        elif diff["same"]:
            change = [
                html.Small("same rules as the active theory — loading changes nothing")
            ]
        else:
            change = [
                html.Small("compared with the active theory:"),
                *[
                    html.Span(f"+ reason {n}", className="dc add")
                    for n in diff["added_reasons"]
                ],
                *[
                    html.Span(f"− reason {n}", className="dc rem")
                    for n in diff["removed_reasons"]
                ],
                *[
                    html.Span(f"+ {p}", className="dc add")
                    for p in diff["added_priorities"]
                ],
                *[
                    html.Span(f"− {p}", className="dc rem")
                    for p in diff["removed_priorities"]
                ],
            ]
        rules = theory_rules(record)
        graph = theory_graph(
            _view(views, view_name, default),
            record,
            theme,
            diff["added_ids"] if active is not None else [],
            "250px",
        )
        children = [
            html.Div(change, className="histhead"),
            *([graph] if graph is not None else []),
            html.Details(
                [
                    html.Summary(
                        f"Rules · {len(rules['reasons'])} reasons, "
                        f"{len(rules['priorities'])} priorities"
                    ),
                    html.Ul(
                        [html.Li(line) for line in rules["reasons"]], className="trules"
                    ),
                    html.Ul(
                        [html.Li(line) for line in rules["priorities"]],
                        className="trules",
                    ),
                ],
                className="trulesbox",
            ),
        ]
        same = active is not None and diff["same"]
        return children, same or not button_enabled("load_theory", status)

    @app.callback(
        [
            dash.Output(_ids.THEORY_MENU_WRAP, "open"),
            dash.Output(_ids.THEORY_PICK, "data", allow_duplicate=True),
        ],
        [dash.Input(_ids.THEORY_LOAD, "n_clicks")],
        [dash.State(_ids.THEORY_PICK, "data"), dash.State(_ids.STATUS, "data")],
        prevent_initial_call=True,
    )
    def _on_load(
        n: int, pick: str | None, status: dict[str, Any] | None
    ) -> tuple[bool, None]:
        if not n or not pick:
            raise dash.exceptions.PreventUpdate
        record = next(
            (
                t["record"]
                for t in stored_theories(store, None)
                if t["theory_id"] == pick
            ),
            None,
        )
        if record is not None:
            _send(status, "load_theory", record=record)
        return False, None  # close the menu
