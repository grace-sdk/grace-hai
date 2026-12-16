"""Dash component-tree helpers (no dash import).

The per-view element builders moved into `grace_hai.views` — a view's
`step()` produces the Cytoscape elements itself; this module keeps only the
layout-contract check."""

from __future__ import annotations

from typing import Any


def _contains_id(component: Any, target: str) -> bool:
    """Walk a Dash component tree for an id (layout-contract check)."""
    if component is None:
        return False
    if getattr(component, "id", None) == target:
        return True
    children = getattr(component, "children", None)
    if children is None:
        return False
    if not isinstance(children, (list, tuple)):
        children = [children]
    return any(_contains_id(c, target) for c in children)
