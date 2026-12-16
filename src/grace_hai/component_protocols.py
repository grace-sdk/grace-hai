"""Component protocols of the viewer.

User-implemented components that hai composition points consume:
  - `ReasoningView`       — interprets the SR's reasoning records into the
    window's render model (passed as `WebInterface(reasoning_view=...)`).

(Operator feedback has no component of its own: the form's values are a
reason record and go straight to the SR's `update` — see
`InteractiveSession`.)
"""

from __future__ import annotations

from typing import Any, Mapping, Protocol, runtime_checkable


@runtime_checkable
class ReasoningView(Protocol):
    """Interprets the SR's reasoning dict records into the window's render
    model — ALL presentation policy (what is a node, how instance verdicts
    aggregate, labels, colors, layout, key text) lives in the view; the
    records carry the engine's verdicts and the view never recomputes logic.
    Built-ins: `grace_hai.views.PriorityGraphView` (default) and
    `InferenceGraphView`; write your own against this protocol, touching
    only viewer-side code.

    The record shapes consumed are documented in
    `grace.symbolic_reasoning.display_record` (the theory dict on the
    `reasoning_theory` lane, the step summary dict on `reasoning_steps`) —
    shapes are guaranteed by which implementations the composition chose,
    not by runtime checks.

    Element contract (what keeps the window's tap/detail machinery
    view-agnostic): the element that carries a rule — a reason node in the
    priority view, a reason arrow in the inference view — puts `id` (= the
    reason id), `label`, `premise` and `conclusion` into its Cytoscape
    `data`; elements without `"premise"` in their data are uninspectable.
    The detail card looks up `step()["statuses"][data["id"]]` and the legend
    rows by `reason_id == data["id"]`.

    Both methods are cheap, pure transforms — the window may call them on
    every poll tick that changed, from its callback threads.
    """

    def scaffold(self, static: Mapping[str, Any] | None) -> dict[str, Any]:
        """View constants + theory-level key content; `static` may be None
        (before the first theory record).

        Returns ``{"stylesheet": [...Cytoscape rules...], "layout": {...},
        "how_to_read": [...rich-text groups...], "swatches": [{"name",
        "label", ...colors}]}``.
        """
        ...

    def step(
        self, static: Mapping[str, Any], stream: Mapping[str, Any]
    ) -> dict[str, Any]:
        """Interpret one step: the theory record + the step summary record.

        Returns ``{"elements": [...Cytoscape elements...], "legend":
        {"reasons": [...instance rows...], "priorities": [{"text",
        "operative"}]}, "statuses": {reason_id: status_name}}``.
        """
        ...
