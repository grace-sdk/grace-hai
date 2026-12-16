"""InferenceGraphView — Horty's inference-graph notation: propositions as
nodes, one δ-tagged arrow per reason.

The dual of `PriorityGraphView` (whose nodes are reasons and edges are
priorities). The graph sits on two fixed levels — premises on the bottom
row, conclusion-only propositions on top; priorities are not drawn (they
stay in the side panel's list). Reasons are tagged δ1…δn everywhere —
declared names are not used in this notation, and the numbering is
arbitrary, not a ranking.

Per-step statuses follow the window's colour language on the arrows (red =
binding, as in the priority graph): solid red = in force,
✕-marked and dashed = defeated (rose ✕: overridden; amber ✕: lost a
tie-break), thin grey = not triggered. A reason with several instantiations counts as active as
soon as ONE of them binds — no "mixed" status in this notation; the
per-instance split stays in the legend rows and the click-to-inspect card.
Propositions that hold this step (premise of a triggered reason, conclusion
of a binding one) render as red-framed bold plates, the rest as muted ones.

An independent class (composition via `_shared`, not inheritance) —
interprets the reasoning dict records only; never imports the logic package.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from grace_hai.views._shared import (
    _MONO,
    _SANS,
    _STATUS_RANK,
    NAVIGATION,
    OVERRIDDEN_BY_GROUP,
    TIED_WITH_GROUP,
    _em,
    group_instances,
    legend_rows,
    priority_rows,
)

# The pinned notation palette (view-owned) in the window's design language.
# `line` colors the arrow, `color` the δ tag (and its ✕ mark when `mark` is
# set), `style` the line pattern; `width` its weight.
_STATUSES: list[dict[str, Any]] = [
    {
        "name": "binding",
        "line": "#c43e3e",
        "color": "#c43e3e",
        "style": "solid",
        "width": 2.2,
        "label": "solid red — in force: triggered and nothing outranks it",
    },
    {
        "name": "defeated",
        "line": "#cf8079",
        "color": "#c43e3e",
        "style": "dashed",
        "width": 1.6,
        "mark": "✕",
        "label": "rose, dashed ✕ — overridden by a higher-priority reason",
    },
    {
        "name": "tie",
        "line": "#b0890a",
        "color": "#b0890a",
        "style": "dashed",
        "width": 1.6,
        "mark": "✕",
        "label": "amber, dashed ✕ — lost a tie-break (another draw could have bound it)",
    },
    {
        "name": "inactive",
        "line": "#ccd4dd",
        "color": "#97a1af",
        "style": "solid",
        "width": 1.2,
        "label": "grey — not triggered this step",
    },
]

# Proposition plates: a proposition that HOLDS this step is a white plate
# with a red frame and bold red text (red = active, as everywhere); the rest are muted, dashed plates (the
# window's inactive look).
_PROPOSITION_STYLES = {
    "holds": {
        "color": "#c43e3e",
        "background-color": "#ffffff",
        "border-color": "#c43e3e",
        "border-width": 1.6,
        "border-style": "solid",
        "font-weight": 600,
    },
    "muted": {
        "color": "#97a1af",
        "background-color": "#eef1f5",
        "border-color": "#ccd4dd",
        "border-width": 1,
        "border-style": "dashed",
        "font-weight": 500,
    },
}

_TEXT_MAX_W = 170  # wrap width of a proposition's text

BASE_STYLESHEET: list[dict[str, Any]] = [
    # Propositions: plates sized to their text, as the priority view's name
    # plates.
    {
        "selector": "node",
        "style": {
            "label": "data(label)",
            "shape": "round-rectangle",
            "width": "label",
            "height": "label",
            "padding": "11px",
            "font-size": "13px",
            # long formulas wrap inside a bounded plate: a narrower graph is
            # fitted at a larger, readable scale
            "text-wrap": "wrap",
            "text-max-width": f"{_TEXT_MAX_W}px",
            "font-family": _SANS,
            "text-valign": "center",
            "text-halign": "center",
        },
    },
    {
        "selector": "edge",
        "style": {
            "curve-style": "bezier",
            "target-arrow-shape": "triangle",
            "arrow-scale": 0.9,
            # The δ tag (+ ✕ mark when the status carries one) rides the
            # edge midpoint as a small mono pill.
            "label": "data(display)",
            "font-size": "11.5px",
            "font-weight": 600,
            "font-family": _MONO,
            "text-background-color": "#ffffff",
            "text-background-opacity": 1,
            "text-background-padding": "4px",
            "text-background-shape": "roundrectangle",
            "text-border-width": 1,
            "text-border-opacity": 1,
            "source-distance-from-node": 3,
            "target-distance-from-node": 4,
        },
    },
]


def _build_stylesheet() -> list[dict[str, Any]]:
    sheet = [dict(rule) for rule in BASE_STYLESHEET]
    sheet.append({"selector": "node.prop", "style": _PROPOSITION_STYLES["muted"]})
    sheet.append({"selector": "node.holds", "style": _PROPOSITION_STYLES["holds"]})
    for spec in _STATUSES:
        sheet.append(
            {
                "selector": f"edge.{spec['name']}",
                "style": {
                    "line-color": spec["line"],
                    "target-arrow-color": spec["line"],
                    "line-style": spec["style"],
                    "width": spec["width"],
                    "color": spec["color"],
                    "text-border-color": spec["line"],
                },
            }
        )
    return sheet


_STYLESHEET = _build_stylesheet()

# The element builder computes the two fixed levels itself; the graph just
# fits the preset positions to the pane.
_LAYOUT = {"name": "preset", "fit": True, "padding": 36}

_HOW_TO_READ: list[dict[str, Any]] = [
    {
        "title": "Arrows",
        "lead": [
            "One arrow per reason, pointing from its premise (bottom row) up "
            "to its conclusion; ",
            _em("δ"),
            " tags name the reasons (the numbering is arbitrary, not a "
            "ranking — click an arrow to see its rule).",
        ],
        "bullets": [
            {
                "segments": [
                    _em("solid red"),
                    " — in force this step (red = binding, as in the priority graph).",
                ]
            },
            {
                "segments": [
                    _em("rose, dashed ✕"),
                    " — overridden by a higher-priority reason.",
                ]
            },
            {"segments": [_em("amber, dashed ✕"), " — lost a tie-break."]},
            {"segments": [_em("thin grey"), " — not triggered."]},
            {
                "segments": [
                    _em("instantiations"),
                    " — a generic reason keeps ONE arrow: it shows black as "
                    "soon as any instantiation binds; the per-instantiation "
                    "verdicts live in the side list and the arrow's detail "
                    "card.",
                ]
            },
        ],
    },
    {
        "title": "Propositions",
        "lead": [
            _em("red-framed, bold"),
            " — holds this step (premise of a triggered reason, or "
            "conclusion of a binding one); muted dashed plates otherwise.",
        ],
    },
    {
        "title": "Priorities",
        "lead": [
            "The side panel lists the theory's full declared order under ",
            _em("Priorities"),
            " (",
            _em("a ≻ b"),
            " reads “a takes priority over b”); the ones carrying authority "
            "this step are highlighted red, transitive overrides appended "
            "tagged.",
        ],
    },
    OVERRIDDEN_BY_GROUP,
    TIED_WITH_GROUP,
    NAVIGATION,
]

# Two-level placement geometry (pixels are pre-`fit`, so only the ratios
# matter).
_ROW_GAP = 220
_NODE_GAP = 56
_CHAR_W = 7.6  # 13px Plex Sans, average glyph
_PLATE_PAD = 24  # the plate's horizontal padding (both sides)
_MIN_NODE_W = 60


def _two_level_positions(
    nodes: list[dict[str, Any]], edges: list[dict[str, Any]]
) -> dict[str, dict[str, float]]:
    """Preset positions for the notation's two fixed levels: every premise on
    the bottom row, conclusion-only propositions on the top row (a
    proposition that is both — chained reasons — stays at the bottom). Rows
    keep node order and are centered on a common axis; x-spacing is estimated
    from label length so wide formulas don't overlap."""
    premises = {e["source"] for e in edges}
    rows: dict[float, list[dict[str, Any]]] = {0.0: [], float(_ROW_GAP): []}
    for n in nodes:
        rows[float(_ROW_GAP) if n["id"] in premises else 0.0].append(n)

    positions: dict[str, dict[str, float]] = {}
    for y, row in rows.items():
        widths = [
            max(
                _MIN_NODE_W,
                min(_TEXT_MAX_W, _CHAR_W * len(str(n.get("label", "")))) + _PLATE_PAD,
            )
            for n in row
        ]
        total = sum(widths) + _NODE_GAP * max(0, len(row) - 1)
        x = -total / 2
        for n, w in zip(row, widths):
            positions[n["id"]] = {"x": x + w / 2, "y": y}
            x += w + _NODE_GAP
    return positions


def _aggregate(statuses: list[str]) -> str:
    """One arrow-level status from the per-instance verdicts: active as soon
    as one instantiation binds (no "mixed" in this notation); otherwise the
    strongest loss shows (defeated > tie); "inactive" with no instances."""
    unique = set(statuses)
    if not unique:
        return "inactive"
    if "binding" in unique:
        return "binding"
    return max(unique, key=lambda s: _STATUS_RANK[s])


class InferenceGraphView:
    """The inference-graph `ReasoningView` (see
    `grace_hai.component_protocols.ReasoningView` for the contract)."""

    def scaffold(self, static: Mapping[str, Any] | None) -> dict[str, Any]:
        return {
            "stylesheet": _STYLESHEET,
            "layout": _LAYOUT,
            "how_to_read": _HOW_TO_READ,
            "swatches": _STATUSES,
        }

    def step(
        self, static: Mapping[str, Any], stream: Mapping[str, Any]
    ) -> dict[str, Any]:
        static, stream = dict(static), dict(stream)
        reasons = static.get("reasons", [])
        label_for = {r["id"]: f"δ{i}" for i, r in enumerate(reasons, start=1)}
        grouped = group_instances(stream)
        statuses = {
            r["id"]: _aggregate([i["status"] for i in grouped.get(r["id"], [])])
            for r in reasons
        }
        marks = {s["name"]: s.get("mark") for s in _STATUSES}

        # Propositions in first-appearance order (premise before conclusion,
        # reason by reason over the record's canonical order).
        propositions: list[str] = []
        for r in reasons:
            for formula in (r["premise"], r["conclusion"]):
                if formula not in propositions:
                    propositions.append(formula)

        # A proposition holds when it is the premise of a triggered reason or
        # the conclusion of a (view-aggregated) binding one.
        holding: set[str] = set()
        for r in reasons:
            if grouped.get(r["id"]):
                holding.add(r["premise"])
            if statuses[r["id"]] == "binding":
                holding.add(r["conclusion"])

        static_nodes = [{"id": p, "label": p} for p in propositions]
        reason_edges = [
            {
                "id": r["id"],
                "source": r["premise"],
                "target": r["conclusion"],
                "label": label_for[r["id"]],
                "premise": r["premise"],
                "conclusion": r["conclusion"],
            }
            for r in reasons
        ]
        positions = _two_level_positions(static_nodes, reason_edges)
        nodes = [
            {
                "data": {"id": n["id"], "label": n["label"]},
                "position": positions[n["id"]],
                "classes": "prop holds" if n["id"] in holding else "prop",
            }
            for n in static_nodes
        ]
        edges = []
        for e in reason_edges:
            status = statuses.get(e["id"], "inactive")
            mark = marks.get(status)
            edges.append(
                {
                    "data": {
                        "id": e["id"],
                        "source": e["source"],
                        "target": e["target"],
                        "label": e["label"],
                        "display": f"{e['label']} {mark}" if mark else e["label"],
                        "premise": e["premise"],
                        "conclusion": e["conclusion"],
                    },
                    "classes": f"reason {status}",
                }
            )
        return {
            "elements": nodes + edges,
            "legend": {
                "reasons": legend_rows(stream, label_for),
                "priorities": priority_rows(static, stream, label_for),
            },
            "statuses": statuses,
        }
