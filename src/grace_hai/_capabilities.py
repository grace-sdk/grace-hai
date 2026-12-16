"""The viewer's own duck-typing helpers.

The viewer consumes the agent's store and components structurally — "does
it have `snapshot`?", "is this a `ReasoningView`?" — and must not import the
SDK's private helpers for that: it is a client of the trail, not part of the
SDK. These three functions mirror `grace._capabilities.supports` / `require`
and `grace._validation.check_component`.
"""

from __future__ import annotations


def supports(component: object, name: str) -> bool:
    """Whether `component` can do `<name>`: the method exists and the
    component does not veto it through a ``supports_<name>`` attribute."""
    if not callable(getattr(component, name, None)):
        return False
    return bool(getattr(component, f"supports_{name}", True))


def require(component: object, name: str, message: str) -> None:
    """Raise ``TypeError(message)`` unless `supports` says yes. `message`
    names the fix, not just the failure."""
    if not supports(component, name):
        raise TypeError(message)


def check_component(obj: object, protocol: type, method: str, *, hint: str) -> None:
    """Raise TypeError unless `obj` structurally provides `protocol`
    (`runtime_checkable`) and `supports(obj, method)`."""
    if isinstance(obj, protocol) and supports(obj, method):
        return
    raise TypeError(
        f"{type(obj).__name__} does not implement {protocol.__name__} "
        f"(expected method {method!r}) — {hint}"
    )
