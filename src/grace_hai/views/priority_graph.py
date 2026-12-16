"""PriorityGraphView — the default reasoning view: reasons as nodes,
declared priorities as arrows.

Interprets the reasoning dict records (see
`grace.symbolic_reasoning.display_record`) into the window's render model.
Everything notation-specific lives here: ρ-preferring labels, the
mixed-capable aggregation of instance verdicts onto one node, the pinned
palette, the dagre layout, the key text. Presentation policy only — the
records carry the engine's verdicts; this view never recomputes logic.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from grace_hai.views._shared import (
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

# The pinned status palette (view-owned: colors are presentation). `fill`
# names the structural treatment: solid = colored body, white label;
# framed = binding body with a frame; outlined = tinted body, colored text.
_STATUSES: list[dict[str, Any]] = [
    {"name": "binding", "fill": "solid", "color": "#c43e3e", "label": "binding now"},
    {
        "name": "mixed",
        "fill": "framed",
        "color": "#c43e3e",
        "frame": "#cf8079",
        "label": "at least one instantiation binds, at least one other does not",
    },
    {
        "name": "defeated",
        "fill": "outlined",
        "color": "#cf8079",
        "tint": "#faf0ef",
        "border": "#dba59f",
        "label": "overridden by a higher-priority reason",
    },
    {
        "name": "tie",
        "fill": "outlined",
        "color": "#b0890a",
        "tint": "#fbf1d5",
        "border": "#d9b84a",
        "label": "lost a tie-break — could have won on another draw",
    },
    {
        "name": "inactive",
        "fill": "outlined",
        "color": "#97a1af",
        "tint": "#eef1f5",
        "border": "#ccd4dd",
        "label": "not triggered",
    },
]

_DECLARED_EDGE = "#6e7a89"
_RELEVANT_EDGE = "#c43e3e"

BASE_STYLESHEET: list[dict[str, Any]] = [
    # Reason-nodes: name pills sized to their label.
    {
        "selector": "node",
        "style": {
            "label": "data(label)",
            "shape": "round-rectangle",
            # Wide, short name plates (cytoscape pads all four sides, so a
            # fixed width gives the plate shape; long names ellipsize).
            "width": 168,
            "height": 38,
            "text-wrap": "ellipsis",
            "text-max-width": "150px",
            "font-size": "13.5px",
            "font-weight": 600,
            "font-family": _SANS,
            "text-valign": "center",
            "text-halign": "center",
        },
    },
    # Priority arrows: higher → lower (same direction as ≻). Bezier, not
    # taxi: a curve per edge keeps each arrow visually attributable.
    {
        "selector": "edge",
        "style": {
            "curve-style": "bezier",
            "target-arrow-shape": "vee",
            "arrow-scale": 1.0,
            "width": 1.4,
            "source-distance-from-node": 3,
            "target-distance-from-node": 5,
            "line-color": _DECLARED_EDGE,
            "target-arrow-color": _DECLARED_EDGE,
        },
    },
]


def _build_stylesheet() -> list[dict[str, Any]]:
    sheet = [dict(rule) for rule in BASE_STYLESHEET]
    for spec in _STATUSES:
        style: dict[str, Any]
        if spec["fill"] == "solid":
            style = {
                "background-color": spec["color"],
                "color": "#ffffff",
                "border-width": 0,
            }
        elif spec["fill"] == "framed":
            style = {
                "background-color": spec["color"],
                "color": "#ffffff",
                "border-width": 3.5,
                "border-color": spec["frame"],
                "border-style": "solid",
            }
        else:  # outlined
            style = {
                "background-color": spec["tint"],
                "color": spec["color"],
                "border-width": 1.2,
                "border-color": spec["border"],
                "border-style": "dotted",
            }
        sheet.append({"selector": f"node.{spec['name']}", "style": style})
    sheet.append(
        {
            "selector": "edge.relevant",
            "style": {
                "line-color": _RELEVANT_EDGE,
                "target-arrow-color": _RELEVANT_EDGE,
                "width": 2.5,
            },
        }
    )
    return sheet


_STYLESHEET = _build_stylesheet()

# Dominant reasons on top, dominated below (arrows flow downward).
_LAYOUT = {
    "name": "dagre",
    "rankDir": "TB",
    "rankSep": 90,
    "nodeSep": 60,
    "padding": 36,
    "nodeDimensionsIncludeLabels": True,
}

_HOW_TO_READ: list[dict[str, Any]] = [
    {
        "title": "Arrows",
        "lead": [
            "Point from higher to lower priority — ",
            _em("A → B"),
            " reads “A takes priority over B”.",
        ],
        "bullets": [
            {"segments": [_em("grey"), " — declared, not doing work this step."]},
            {
                "segments": [
                    _em("red"),
                    " — carrying authority that defeats a conflicting reason "
                    "this step:",
                ],
                "sub": [
                    {
                        "segments": [
                            _em("direct"),
                            " — the single edge between the two conflicting reasons.",
                        ]
                    },
                    {
                        "segments": [
                            _em("transitive"),
                            " — the whole declared chain reddens, so a red "
                            "arrow may pass through a grey (non-triggered) "
                            "intermediate; the authority is inherited down "
                            "the order, not a conflict at that node.",
                        ]
                    },
                ],
            },
        ],
    },
    {"title": "Node color", "kind": "swatches"},
    {
        "title": "Priorities",
        "lead": [
            "Each declared priority is an arrow in the graph; the side panel "
            "lists the full order under ",
            _em("Priorities"),
            " (",
            _em("a ≻ b"),
            " reads “a takes priority over b”), highlighting the ones "
            "carrying authority this step in red — transitive overrides "
            "appended tagged.",
        ],
    },
    OVERRIDDEN_BY_GROUP,
    TIED_WITH_GROUP,
    NAVIGATION,
]


def _aggregate(statuses: list[str]) -> str:
    """One node-level status from the per-instance verdicts: the strongest
    instance wins (binding > defeated > tie) — except a reason that binds
    through one instantiation while another does not is "mixed" (a uniform
    binding pill would contradict the red operative edge that may point into
    it). "inactive" with no instances. Presentation policy, owned here."""
    unique = set(statuses)
    if not unique:
        return "inactive"
    if "binding" in unique and len(unique) > 1:
        return "mixed"
    return max(unique, key=lambda s: _STATUS_RANK[s])


class PriorityGraphView:
    """The priority-graph `ReasoningView` (see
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
        label_for = self._label_for(static)
        grouped = group_instances(stream)
        statuses = {
            r["id"]: _aggregate([i["status"] for i in grouped.get(r["id"], [])])
            for r in static.get("reasons", [])
        }
        relevant = {tuple(e) for e in stream.get("operative_edges", [])}
        nodes = [
            {
                "data": {
                    "id": r["id"],
                    "label": label_for[r["id"]],
                    # Generic rule text — shown by the click-to-inspect card.
                    "premise": r["premise"],
                    "conclusion": r["conclusion"],
                },
                "classes": statuses.get(r["id"], "inactive"),
            }
            for r in static.get("reasons", [])
        ]
        edges = [
            {
                "data": {"source": p["higher"], "target": p["lower"]},
                "classes": (
                    "relevant" if (p["higher"], p["lower"]) in relevant else "declared"
                ),
            }
            for p in static.get("priorities", [])
        ]
        return {
            "elements": nodes + edges,
            "legend": {
                "reasons": legend_rows(stream, label_for),
                "priorities": priority_rows(static, stream, label_for),
            },
            "statuses": statuses,
        }

    @staticmethod
    def _label_for(static: Mapping[str, Any]) -> dict[str, str]:
        """Declared name where there is one, ρi fallback — enumerating the
        record's canonical reason order."""
        return {
            r["id"]: (r.get("name") or f"ρ{i}")
            for i, r in enumerate(static.get("reasons", []), start=1)
        }
