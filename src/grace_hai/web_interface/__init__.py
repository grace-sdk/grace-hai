"""The window: the GRACE viewer's Dash frontend.

Split into focused modules — `interface` (the `WebInterface` class + server
orchestration), `_layout` (the Dash component tree), `_callbacks` (the reactive
behavior), `_status` (the Dash-free derivations from the trail), `_styles`
(page shell CSS), `_elements`/`_ids`/`_const` (helpers and constants). Nothing
here is logic- or notation-specific: the reasoning panel renders whatever the
configured `ReasoningView` produces, and even the feedback form is the
observed run's DECLARED fields (its steering descriptor), rendered
generically.
"""

from __future__ import annotations

from grace_hai.web_interface.interface import (
    DisplayStartupError,
    WebInterface,
)

__all__ = [
    "WebInterface",
    "DisplayStartupError",
]
