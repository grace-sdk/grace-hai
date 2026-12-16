"""grace_hai.views — the built-in reasoning views.

A view interprets the SR's reasoning dict records (theory + step summaries,
shapes in `grace.symbolic_reasoning.display_record`) into the window's
render model — all presentation policy (labels, aggregation, palette,
layout, key text) lives view-side. Select one by DI:
``WebInterface(reasoning_view=InferenceGraphView())``; the default is the
priority graph. Write your own against
`grace_hai.component_protocols.ReasoningView` — touching only viewer-side code.

No logic-package imports anywhere in this package, and no dash imports at
module scope.
"""

from grace_hai.views.inference_graph import (
    InferenceGraphView as InferenceGraphView,
)
from grace_hai.views.priority_graph import PriorityGraphView as PriorityGraphView

__all__ = ["InferenceGraphView", "PriorityGraphView"]
