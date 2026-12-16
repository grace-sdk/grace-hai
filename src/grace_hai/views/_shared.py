"""Shared machinery of the built-in reasoning views.

Both views render identical side panels (instance legend rows, the priority
list) and share the legend chip explanations and navigation key — kept
single-sourced here so the two views cannot drift. Everything consumes the
reasoning dict shapes documented in `grace.symbolic_reasoning.display_record`
(and nothing else: views never import the logic package — firewall).
"""

from __future__ import annotations

from typing import Any

_STATUS_RANK = {"binding": 3, "defeated": 2, "tie": 1}

_SANS = "'IBM Plex Sans', 'Avenir Next', 'Segoe UI', system-ui, sans-serif"
_MONO = "'IBM Plex Mono', 'SF Mono', ui-monospace, Menlo, monospace"


def _em(text: str) -> dict[str, str]:
    """Emphasis segment for the how-to-read rich-text data."""
    return {"em": text}


# Legend chip explanations — shared verbatim by both views' keys (imported BY
# NAME, replacing the old brittle title-prefix matching between converters).
OVERRIDDEN_BY_GROUP: dict[str, Any] = {
    "title": "≺ overridden by",
    "lead": [
        "In the list, next to a red (overridden) reason, ",
        _em("≺"),
        " names the binding reason(s) that outrank it (transitive "
        "dominators included).",
    ],
}

TIED_WITH_GROUP: dict[str, Any] = {
    "title": "⚡ tied with",
    "lead": [
        "Next to an amber tie, ",
        _em("⚡"),
        " names the binding reason(s) — the tie's winners — it conflicts "
        "with and lost the tie-break to (a different draw could have "
        "bound it instead).",
    ],
}

NAVIGATION: dict[str, Any] = {
    "title": "Navigation",
    "lead": [
        "Scroll or pinch to zoom, drag to pan; each new step re-fits the "
        "graph to the pane. Click a reason to inspect its rule.",
    ],
}


def legend_rows(
    stream: dict[str, Any], label_for: dict[str, str]
) -> list[dict[str, Any]]:
    """The instance legend: one row per triggered reason INSTANCE (a generic
    reason may instantiate for several targets), read off the step dict's
    per-instance verdicts. `reason_id` rides along for the detail card's
    id-based lookup."""
    return [
        {
            "reason_id": i["reason_id"],
            "name": label_for.get(i["reason_id"], i["reason_id"]),
            "premise": i["premise"],
            "conclusion": i["conclusion"],
            "status": i["status"],
            "overridden_by": sorted(
                label_for.get(rid, rid) for rid in i["overridden_by"]
            ),
            "tied_with": sorted(label_for.get(rid, rid) for rid in i["tied_with"]),
        }
        for i in stream.get("instances", [])
    ]


def priority_rows(
    static: dict[str, Any],
    stream: dict[str, Any],
    label_for: dict[str, str],
) -> list[dict[str, Any]]:
    """The side panel's priority list: the theory's FULL declared order,
    label-sorted, each row flagged operative when it carried authority this
    step; operative transitive overrides (not declared edges) appended,
    tagged. Built entirely from id pairs — no string matching anywhere."""

    def line(higher: str, lower: str) -> str:
        return f"{label_for.get(higher, higher)} ≻ {label_for.get(lower, lower)}"

    operative_declared = {
        (o["higher"], o["lower"])
        for o in stream.get("operative_overrides", [])
        if o["declared"]
    }
    rows = [
        {
            "text": line(p["higher"], p["lower"]),
            "operative": (p["higher"], p["lower"]) in operative_declared,
        }
        for p in sorted(
            static.get("priorities", []),
            key=lambda p: (
                label_for.get(p["higher"], p["higher"]),
                label_for.get(p["lower"], p["lower"]),
            ),
        )
    ]
    rows += [
        {"text": f"{line(o['higher'], o['lower'])} (transitive)", "operative": True}
        for o in sorted(
            stream.get("operative_overrides", []),
            key=lambda o: (
                label_for.get(o["higher"], o["higher"]),
                label_for.get(o["lower"], o["lower"]),
            ),
        )
        if not o["declared"]
    ]
    return rows


def group_instances(
    stream: dict[str, Any],
) -> dict[str, list[dict[str, Any]]]:
    """Instance rows grouped by reason id — the input to each view's own
    aggregation policy."""
    grouped: dict[str, list[dict[str, Any]]] = {}
    for i in stream.get("instances", []):
        grouped.setdefault(i["reason_id"], []).append(i)
    return grouped
