"""Dash callbacks for the Runs & Review and Analysis pages.

Review = ONE run, step by step: the runs table IS the selector (a row click
reviews that run; with nothing clicked, the run Monitoring shows), and three
facets read that run's rows — Reasoning history (each stored verdict under
the theory valid at its moment, beside the observation it decided on),
Events (every row, all lanes) and Theory history (the versions with their
diff and the state at each update). Analysis = ALL runs, aggregated.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

from grace_hai.component_protocols import ReasoningView
from grace_hai.web_interface import _ids
from grace_hai.web_interface._callbacks import (
    _view,
    namespaced,
    render_observation,
    safe_scaffold,
    theory_graph,
)
from grace_hai.web_interface._status import (
    _runs,
    derive_status,
    describe_observation,
    event_rows,
    format_time,
    guard_outcomes,
    resolve_run,
    review_decisions,
    runs_table,
    theory_versions,
    themed,
)

if TYPE_CHECKING:
    import dash

_VISIBLE_VERSIONS = 2


def _ts(settings: dict[str, Any] | None) -> str:
    return str((settings or {}).get("ts", "relative"))


def register_review(
    app: "dash.Dash", store: Any, views: dict[str, ReasoningView], default: str
) -> None:
    import dash
    from dash import html

    def _review_run(review: str | None, selected: str | None) -> str | None:
        return review or resolve_run(store, selected)

    # ── the runs table (the selector) ────────────────────────────────────
    @app.callback(
        dash.Output(_ids.RUNS_GRID, "rowData"),
        [
            dash.Input(_ids.SLOW_POLL, "n_intervals"),
            dash.Input(_ids.PAGE, "data"),
            dash.Input(_ids.REVIEW_RUN, "data"),
            dash.Input(_ids.SETTINGS, "data"),
        ],
        [dash.State(_ids.SELECTED_RUN, "data"), dash.State(_ids.RUNS_GRID, "rowData")],
    )
    def _runs_rows(
        _n: int,
        page: str,
        review: str | None,
        settings: dict[str, Any] | None,
        selected: str | None,
        shown: list[dict[str, Any]] | None,
    ) -> list[dict[str, Any]]:
        if page != "runs":
            raise dash.exceptions.PreventUpdate
        current = _review_run(review, selected)
        rows = runs_table(store)
        for row in rows:
            row["started"] = format_time(row["started"], _ts(settings))
            row["action"] = "Reviewing" if row["run_id"] == current else "Review"
        if rows == shown:  # nothing new: leave the grid (and its scroll) alone
            raise dash.exceptions.PreventUpdate
        return rows

    @app.callback(
        [dash.Output(_ids.REVIEW_RUN, "data"), dash.Output(_ids.REV_IDX, "data")],
        [dash.Input(_ids.RUNS_GRID, "cellClicked")],
        [dash.State(_ids.RUNS_GRID, "rowData")],
        prevent_initial_call=True,
    )
    def _pick(
        cell: dict[str, Any] | None, rows: list[dict[str, Any]]
    ) -> tuple[Any, int]:
        if not cell:
            raise dash.exceptions.PreventUpdate
        row = next((r for r in rows or [] if r["run_id"] == cell.get("rowId")), None)
        if row is None:
            raise dash.exceptions.PreventUpdate
        return row["run_id"], 0

    # ── facets ───────────────────────────────────────────────────────────
    @app.callback(
        dash.Output(_ids.FACET, "data"),
        [dash.Input(_ids.ftab(f), "n_clicks") for f in _ids.FACETS],
        prevent_initial_call=True,
    )
    def _facet(*_clicks: int) -> str:
        return str(dash.ctx.triggered_id or _ids.ftab("steps")).removeprefix("ftab-")

    @app.callback(
        [dash.Output(_ids.ftab(f), "className") for f in _ids.FACETS]
        + [dash.Output(_ids.facet_div(f), "style") for f in _ids.FACETS],
        [dash.Input(_ids.FACET, "data")],
    )
    def _show_facet(facet: str) -> tuple[Any, ...]:
        classes = ["ftab active" if f == facet else "ftab" for f in _ids.FACETS]
        styles = [
            {"paddingTop": "10px"} if f == facet else _ids.HIDDEN for f in _ids.FACETS
        ]
        return (*classes, *styles)

    @app.callback(
        dash.Output(_ids.FACET_CAPTION, "children"),
        [
            dash.Input(_ids.REVIEW_RUN, "data"),
            dash.Input(_ids.SELECTED_RUN, "data"),
            dash.Input(_ids.SLOW_POLL, "n_intervals"),
        ],
    )
    def _caption(review: str | None, selected: str | None, _n: int) -> Any:
        run = _review_run(review, selected)
        if run is None:
            return "select a run above"
        return [
            "reviewing ",
            html.B((run or "")[:8]),
            f" · {derive_status(store, run)['state']}",
        ]

    # ── reasoning history: one decision at a time ────────────────────────
    @app.callback(
        dash.Output(_ids.REV_IDX, "data", allow_duplicate=True),
        [dash.Input(_ids.REV_PREV, "n_clicks"), dash.Input(_ids.REV_NEXT, "n_clicks")],
        [dash.State(_ids.REV_IDX, "data")],
        prevent_initial_call=True,
    )
    def _navigate(_p: int, _n: int, idx: int) -> int:
        return max(
            0, (idx or 0) + (1 if dash.ctx.triggered_id == _ids.REV_NEXT else -1)
        )

    @app.callback(
        [
            dash.Output(_ids.REV_GRAPH, "elements"),
            dash.Output(_ids.REV_GRAPH, "stylesheet"),
            dash.Output(_ids.REV_GRAPH, "layout"),
            dash.Output(_ids.REV_LABEL, "children"),
            dash.Output(_ids.REV_VERDICT, "children"),
            dash.Output(_ids.REV_OBS, "children"),
            dash.Output(_ids.REV_PREV, "disabled"),
            dash.Output(_ids.REV_NEXT, "disabled"),
        ],
        [
            dash.Input(_ids.REVIEW_RUN, "data"),
            dash.Input(_ids.SELECTED_RUN, "data"),
            dash.Input(_ids.REV_IDX, "data"),
            dash.Input(_ids.VIEW_CHOICE, "value"),
            dash.Input(_ids.FACET, "data"),
            dash.Input(_ids.PAGE, "data"),
            dash.Input(_ids.THEME, "data"),
        ],
    )
    def _render_decision(
        review: str | None,
        selected: str | None,
        idx: int,
        view_name: str | None,
        facet: str,
        page: str,
        theme: str | None,
    ) -> tuple[Any, ...]:
        if page != "runs" or facet != "steps":
            raise dash.exceptions.PreventUpdate
        decisions = review_decisions(store, _review_run(review, selected))
        if not decisions:
            return (
                [],
                [],
                {"name": "preset"},
                "no decisions in this run",
                "",
                [],
                True,
                True,
            )
        i = min(max(idx or 0, 0), len(decisions) - 1)
        d = decisions[i]
        view = _view(views, view_name, default)
        scaffold = safe_scaffold(view, d["theory"])
        try:
            model = view.step(d["theory"] or {}, d["step"])
            elements = namespaced(model["elements"], str(view_name or default))
            binding = sorted(
                {
                    x["conclusion"]
                    for x in model["legend"]["reasons"]
                    if x.get("status") == "binding"
                }
            )
            operative = [
                r["text"] for r in model["legend"]["priorities"] if r.get("operative")
            ]
            verdict = f"binding: {', '.join(binding) or '—'}" + (
                f" · operative: {'; '.join(operative)}" if operative else ""
            )
        except (KeyError, TypeError, AttributeError) as exc:
            elements, verdict = [], f"the record could not be interpreted: {exc!r}"
        obs = (
            render_observation(html, d["observation"])
            if d["observation"] is not None
            else [
                html.P(
                    "no observation recorded for this decision",
                    className="legend-empty",
                )
            ]
        )
        label = ["Decision ", html.B(str(i + 1)), f" / {len(decisions)}"]
        # A fresh layout value per render: cytoscape re-runs it and fits the
        # graph to the canvas as it is NOW (after tab/view/page switches).
        layout = {**scaffold["layout"], "fit": True, "refit": time.time()}
        return (
            themed(elements, theme),
            themed(scaffold["stylesheet"], theme),
            layout,
            label,
            verdict,
            obs,
            i == 0,
            i == len(decisions) - 1,
        )

    @app.callback(
        dash.Output(_ids.REV_GRAPH, "layout", allow_duplicate=True),
        [dash.Input(_ids.REV_FIT, "n_clicks")],
        [dash.State(_ids.REV_GRAPH, "layout")],
        prevent_initial_call=True,
    )
    def _recenter(_n: int, layout: dict[str, Any] | None) -> dict[str, Any]:
        return {**(layout or {"name": "preset"}), "fit": True, "refit": time.time()}

    # ── events: every row of the run ─────────────────────────────────────
    @app.callback(
        dash.Output(_ids.EVENTS_GRID, "rowData"),
        [
            dash.Input(_ids.REVIEW_RUN, "data"),
            dash.Input(_ids.SELECTED_RUN, "data"),
            dash.Input(_ids.FACET, "data"),
            dash.Input(_ids.SLOW_POLL, "n_intervals"),
            dash.Input(_ids.SETTINGS, "data"),
        ],
        [dash.State(_ids.PAGE, "data"), dash.State(_ids.EVENTS_GRID, "rowData")],
    )
    def _events(
        review: str | None,
        selected: str | None,
        facet: str,
        _n: int,
        settings: dict[str, Any] | None,
        page: str,
        shown: list[dict[str, Any]] | None,
    ) -> list[dict[str, Any]]:
        if page != "runs" or facet != "events":
            raise dash.exceptions.PreventUpdate
        rows = event_rows(store, _review_run(review, selected))
        for row in rows:
            row["created_at"] = format_time(row["created_at"], _ts(settings))
        if rows == shown:  # nothing new: leave the grid (and its scroll) alone
            raise dash.exceptions.PreventUpdate
        return rows

    # ── theory history: versions, diffs, state at each update ────────────
    @app.callback(
        dash.Output(_ids.THEORY_LIST, "children"),
        [
            dash.Input(_ids.REVIEW_RUN, "data"),
            dash.Input(_ids.SELECTED_RUN, "data"),
            dash.Input(_ids.FACET, "data"),
            dash.Input(_ids.THEORY_SHOW_ALL, "value"),
            dash.Input(_ids.VIEW_CHOICE, "value"),
            dash.Input(_ids.SLOW_POLL, "n_intervals"),
            dash.Input(_ids.SETTINGS, "data"),
            dash.Input(_ids.THEME, "data"),
        ],
        [dash.State(_ids.PAGE, "data")],
    )
    def _theory(
        review: str | None,
        selected: str | None,
        facet: str,
        show_all: list[str],
        view_name: str | None,
        _n: int,
        settings: dict[str, Any] | None,
        theme: str | None,
        page: str,
    ) -> list[Any]:
        if page != "runs" or facet != "theory":
            raise dash.exceptions.PreventUpdate
        versions = theory_versions(store, _review_run(review, selected))
        if not versions:
            return [html.P("no theory records in this run", className="legend-empty")]
        shown = versions if "all" in (show_all or []) else versions[:_VISIBLE_VERSIONS]
        view = _view(views, view_name, default)
        cards: list[Any] = []
        for v in shown:
            chips = (
                [
                    html.Span(f"+ reason {n}", className="dc add")
                    for n in v["added_reasons"]
                ]
                + [
                    html.Span(f"− reason {n}", className="dc rem")
                    for n in v["removed_reasons"]
                ]
                + [
                    html.Span(f"+ {p}", className="dc add")
                    for p in v["added_priorities"]
                ]
                + [
                    html.Span(f"− {p}", className="dc rem")
                    for p in v["removed_priorities"]
                ]
            )
            head = html.Div(
                [
                    html.B(f"Version {v['n']}"),
                    html.Small(
                        f"{format_time(v['created_at'], _ts(settings))} · {v['source']}"
                    ),
                    *chips,
                    html.Small(
                        f"· {v['reasons']} reasons, {v['priorities']} priorities"
                    ),
                ],
                className="histhead",
            )
            parts: list[Any] = [head]
            if v["state"] is not None:
                parts.append(
                    html.Div(
                        [
                            html.Span("state at update"),
                            *[
                                html.Span(line, className="hsg")
                                for line in describe_observation(v["state"])
                            ],
                            html.Small(f"· from decision {v['decision']}"),
                        ],
                        className="histstate",
                    )
                )
            graph = theory_graph(view, v["theory"], theme, v["added_ids"], "340px")
            if graph is not None:
                parts.append(graph)
            cards.append(html.Div(parts, className="histitem"))
        if len(versions) > len(shown):
            cards.append(
                html.P(
                    f"{len(versions) - len(shown)} older version(s) hidden",
                    className="legend-empty",
                )
            )
        return cards


def register_analysis(app: "dash.Dash", store: Any) -> None:
    import dash
    from dash import html

    @app.callback(
        dash.Output(_ids.OUTCOMES, "children"),
        [dash.Input(_ids.SLOW_POLL, "n_intervals"), dash.Input(_ids.PAGE, "data")],
    )
    def _outcomes(_n: int, page: str) -> list[Any]:
        if page != "stats":
            raise dash.exceptions.PreventUpdate
        result = guard_outcomes(store)
        counts = result["outcomes"]
        if not counts:
            runs = sum(1 for r in _runs(store) if r.get("manifest"))
            return [
                html.P(
                    f"no guard verdicts in this file ({runs} agent runs)",
                    className="legend-empty",
                )
            ]
        top = max(counts.values())
        bars = [
            html.Div(
                [
                    html.Span(name, className="mono"),
                    html.Div(
                        className=f"bar {name}",
                        style={"width": f"{max(4, int(100 * n / top))}%"},
                    ),
                    html.Span(str(n), className="mono"),
                ],
                className="bar-row",
            )
            for name, n in sorted(counts.items(), key=lambda kv: -kv[1])
        ]
        attempts = " · ".join(f"{k}× … {v}" for k, v in result["attempts"].items())
        n = result["decisions"]
        return [
            *bars,
            html.P(
                f"{n} decision{'s' if n != 1 else ''} · attempt distribution: "
                f"{attempts}",
                className="verdict",
            ),
        ]
