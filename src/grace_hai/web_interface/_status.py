"""What the window derives from the trail — pure functions over the read
surface, no Dash, so the derivations are testable without a browser.

The window is a pure file consumer: everything it shows comes from rows
(`status`, `guard`, `observations`, `reasoning_*` lanes) plus the store's
optional `alive` probe. Every read is duck-typed and takes an optional
`run` (a pinned run_id; None = the store's own selection): a store offering
only `snapshot` still drives the reasoning panel, and these derivations
degrade to "unknown"/empty instead of failing.
"""

from __future__ import annotations

from typing import Any

from grace_hai._capabilities import supports
from grace.symbolic_reasoning.display_record import REASONING_STEPS, REASONING_THEORY

STATUS_LANE = "status"
GUARD_LANE = "guard"
OBSERVATIONS_LANE = "observations"

_NOTICE_KINDS = ("violation", "outcome")
_MAX_NOTICES = 50


# ── duck-typed reads with an optional pinned run ────────────────────────


def _call(store: Any, method: str, *args: Any, run: str | None = None) -> Any:
    if not supports(store, method):  # an optional read this store lacks
        raise AttributeError(method)
    fn = getattr(store, method)
    if run is None:
        return fn(*args)
    try:
        return fn(*args, run=run)
    except TypeError:  # a custom store without run selection
        return fn(*args)


def snapshot(store: Any, channel: str, run: str | None = None) -> tuple[int, Any]:
    try:
        version, payload = _call(store, "snapshot", channel, run=run)
        return int(version), payload
    except Exception:
        return 0, None


def _history(store: Any, channel: str, run: str | None = None) -> list[dict[str, Any]]:
    try:
        return list(_call(store, "history", channel, run=run))
    except Exception:
        return []


def _events(store: Any, run: str | None) -> list[dict[str, Any]]:
    try:
        return list(_call(store, "events", run=run))
    except Exception:
        return []


def _runs(store: Any) -> list[dict[str, Any]]:
    try:
        return list(_call(store, "runs"))
    except Exception:
        return []


def _alive(store: Any, run: str | None) -> bool | None:
    if not supports(store, "alive"):
        return None  # no liveness probe: the chip falls back to freshness
    try:
        return bool(store.alive(run) if run is not None else store.alive())
    except Exception:
        return None


def resolve_run(store: Any, selected: str | None) -> str | None:
    """The run a panel shows: the selection, else the store's own."""
    return selected or getattr(store, "run_id", None)


# ── status + steering ───────────────────────────────────────────────────


def derive_status(store: Any, run: str | None = None) -> dict[str, Any]:
    """The run summary the controls render from:

        {"run": run_id | None, "state": str, "alive": bool | None,
         "commands": [...], "feedback_fields": [...] | None,
         "feedback_allowed": bool, "error": str | None}

    `state` is the newest gate status row ("running" | "paused" |
    "finished"), corrected by liveness: a dead writer whose trail ends in
    "finished" ended cleanly; one whose trail ends anywhere else "crashed".
    A run without gate rows (headless) is "running" while its writer lives
    and "ended" afterwards.
    `commands` is the steering descriptor's list — empty when the run has
    no poller (no descriptor) or its writer is dead (nothing can serve).
    `error` is the newest `command_failed` row's message, if any.
    `feedback_allowed` is False once this park's feedback is spent (a gate
    row `via: "feedback"` since the run last advanced — one feedback per
    park).
    """
    run = resolve_run(store, run)
    rows = [e.get("payload") or {} for e in _history(store, STATUS_LANE, run)]
    state = "unknown"
    descriptor: dict[str, Any] | None = None
    error: str | None = None
    spent = False
    for payload in rows:
        kind = payload.get("kind")
        if kind == "status":
            state = str(payload.get("state", state))
            if payload.get("via") == "feedback":
                spent = True
            elif state in ("running", "finished"):
                spent = False  # the run advanced (or ended): fresh feedback
        elif kind == "steering":
            descriptor = payload
        elif kind == "command_failed":
            error = f"{payload.get('command')}: {payload.get('error')}"

    alive = _alive(store, run)
    gated = any(p.get("kind") == "status" for p in rows)
    if alive is False:
        if gated:
            state = "finished" if state == "finished" else "crashed"
        elif run is not None:
            state = "ended"  # no gate (headless): clean end and crash look alike
    elif alive is True and not gated:
        state = "running"  # no gate: a live writer free-runs

    commands: list[str] = []
    fields = None
    if descriptor is not None and alive is not False:
        commands = [str(c) for c in descriptor.get("commands") or ()]
        fields = descriptor.get("feedback_fields")
    return {
        "run": run,
        "state": state,
        "alive": alive,
        "commands": commands,
        "feedback_fields": fields,
        "feedback_allowed": not spent,
        "error": error,
    }


def button_enabled(command: str, status: dict[str, Any]) -> bool:
    """Per-state availability of one steering control: Replay while parked
    or finished (a finished run's only way forward); everything else only
    while parked."""
    if command not in status.get("commands", ()):
        return False
    state = status.get("state")
    if command == "replay":
        return state in ("paused", "finished")
    if command == "feedback" and not status.get("feedback_allowed", True):
        return False  # spent for this park: Step first
    return state == "paused"


def notices(store: Any, run: str | None = None) -> list[dict[str, Any]]:
    """The run's guard notices, newest first: violations and outcomes from
    the guard lane (the passive replacement of the former blocking modal)."""
    found = [
        e.get("payload") or {}
        for e in _history(store, GUARD_LANE, run)
        if (e.get("payload") or {}).get("kind") in _NOTICE_KINDS
    ]
    return list(reversed(found))[:_MAX_NOTICES]


def latest_observation(store: Any, run: str | None = None) -> tuple[int, Any]:
    """(version, observation) of the newest state row on the observations
    lane — the env's current state (0 = none yet; None = a row whose state
    could not be recorded)."""
    version, payload = latest_observation_row(store, run)
    return version, (payload or {}).get("observation")


def latest_observation_row(store: Any, run: str | None = None) -> tuple[int, Any]:
    """(version, payload) of the newest observations-lane row: kind
    "reset" (an episode's first state) or "transition" (the action
    committed and the state it produced, with the env's info). Any row on
    the lane counts — older files' rows included (schema-on-read)."""
    version, payload = snapshot(store, OBSERVATIONS_LANE, run)
    return version, payload or None


# Lanes whose rows belong to a decision: one of them newer than the newest
# state row means a decision on that state exists.
_DECISION_LANES = (REASONING_STEPS, "sr", "dmm", GUARD_LANE)


def decided_on_latest_state(store: Any, run: str | None = None) -> bool:
    """Whether a decision exists on the newest recorded state — by ORDER
    (snapshot versions are file-global rowids): a decision row newer than
    the newest state row. True while paused = an action is pending; False
    after a transition = the last action is committed and nothing new is
    decided yet."""
    state_version, _ = snapshot(store, OBSERVATIONS_LANE, run)
    return any(
        snapshot(store, lane, run)[0] > state_version for lane in _DECISION_LANES
    )


# Where a decision's final action is recorded: the guard's verdict, the
# DMM's decision, or — for a primitive-action bypass — the SR's infer event.
_ACTION_SOURCES = (
    (GUARD_LANE, ("confirmed", "outcome")),
    ("dmm", ("decision",)),
    ("sr", ("infer",)),
)


def pending_action(store: Any, run: str | None = None) -> Any:
    """The action of the newest decision — what a Step would commit while
    the run is parked: the newest action-carrying row among the guard's
    verdicts, the DMM's decisions and the SR's primitive-action mandates
    (the DMM and the Guard are bypassed there); None if there is none."""
    newest: tuple[int, Any] | None = None
    for lane, kinds in _ACTION_SOURCES:
        for e in reversed(_history(store, lane, run)):
            payload = e.get("payload") or {}
            if payload.get("kind") in kinds and "action" in payload:
                seq = int(e.get("seq") or 0)
                if newest is None or seq > newest[0]:
                    newest = (seq, payload["action"])
                break  # the newest of this lane
    return newest[1] if newest else None


# ── run discovery (picker) and the runs table ───────────────────────────


def _short(run_id: str | None) -> str:
    return (run_id or "")[:8]


def pick_run(
    store: Any, selected: str | None
) -> tuple[list[dict[str, Any]], str | None]:
    """(picker options, effective selection).

    Lists LIVE agent runs only (manifest-carrying, lock held) — plus the
    selected run while it is selected, even after it died (sticky, so a
    crash is witnessed). A selection whose writer died FOLLOWS the same
    agent into its newer live run (a Replay mints a fresh run). With no
    selection: the newest live agent run, else the newest agent run."""
    runs = [r for r in _runs(store) if r.get("manifest")]
    live = [r for r in runs if _alive(store, r["run_id"])]
    by_id = {r["run_id"]: r for r in runs}

    value = selected if selected in by_id else None
    if value is not None and value not in {r["run_id"] for r in live}:
        # Same instance label — unnamed agents (None) included: a replay
        # mints a fresh run of the SAME agent, and the operator watching it
        # must land there, not on the run the replay just closed.
        instance = by_id[value].get("instance")
        newer = [
            r
            for r in live
            if r.get("instance") == instance
            and runs.index(r) > runs.index(by_id[value])
        ]
        if newer:
            value = newer[-1]["run_id"]
    if value is None:
        value = (live or runs or [{"run_id": None}])[-1]["run_id"]

    shown = list(live)
    if value is not None and value not in {r["run_id"] for r in live}:
        shown.append(by_id[value])
    options = [
        {
            "label": f"{r.get('instance') or 'unnamed'} · run {_short(r['run_id'])}",
            "value": r["run_id"],
        }
        for r in reversed(shown)
    ]
    return options, value


def runs_table(store: Any) -> list[dict[str, Any]]:
    """One row per run in the file (newest first) for the Review table —
    agent runs with their derived status, steering processes' command-runs
    marked as such (they are evidence of operator actions, not agents)."""
    rows = []
    for r in reversed(_runs(store)):
        if r.get("manifest"):
            status = derive_status(store, r["run_id"])["state"]
            agent = r.get("instance") or "unnamed"
        else:
            status = "commands"
            agent = "(steering)"
        rows.append(
            {
                "run_id": r["run_id"],
                "run": _short(r["run_id"]),
                "agent": agent,
                "started": r.get("started_at"),
                "events": r.get("events"),
                "status": status,
            }
        )
    return rows


# ── review: decisions, events, theory history ───────────────────────────


def review_decisions(store: Any, run: str | None) -> list[dict[str, Any]]:
    """Every decision of a run, in order: {"seq", "step" (the stored step
    dict), "theory" (the theory valid at that point — the newest theory row
    before it), "observation" (the state the decision saw — the newest state
    row before it; None if none was recorded)}. Both joins are BY ORDER."""
    theory: Any = None
    state: Any = None
    out: list[dict[str, Any]] = []
    for e in _events(store, run):
        payload = e.get("payload") or {}
        if e["channel"] == REASONING_THEORY:
            theory = payload
        elif e["channel"] == OBSERVATIONS_LANE:
            state = payload.get("observation")
        elif e["channel"] == REASONING_STEPS:
            out.append(
                {
                    "seq": e["seq"],
                    "step": payload,
                    "theory": theory,
                    "observation": state,
                }
            )
    return out


def event_rows(store: Any, run: str | None) -> list[dict[str, Any]]:
    """The Events table: one row per entry of the run, all lanes."""
    rows = []
    for e in _events(store, run):
        payload = e.get("payload") or {}
        kind = payload.get("kind")
        if kind is None:
            kind = {
                REASONING_THEORY: "(theory dict)",
                REASONING_STEPS: "(step dict)",
            }.get(e["channel"], "–")
        step = payload.get("step")
        rows.append(
            {
                "seq": e["seq"],
                "channel": e["channel"],
                "kind": str(kind),
                "emitter": e.get("emitter") or "–",
                "step": "–" if step is None else step,
                "created_at": e.get("created_at"),
            }
        )
    return rows


def _reason_names(theory: dict[str, Any]) -> dict[str, str]:
    return {
        str(r.get("id")): str(r.get("name") or r.get("id"))
        for r in theory.get("reasons") or ()
    }


def _priority_texts(theory: dict[str, Any]) -> set[str]:
    names = _reason_names(theory)
    return {
        f"{names.get(str(p.get('higher')), p.get('higher'))} ≻ "
        f"{names.get(str(p.get('lower')), p.get('lower'))}"
        for p in theory.get("priorities") or ()
    }


_SOURCE_LABELS = {"update": "operator feedback (update)", "restore": "restored"}


def theory_diff(base: dict[str, Any] | None, theory: dict[str, Any]) -> dict[str, Any]:
    """What `theory` changes relative to `base`, by reason id: {"added_reasons",
    "removed_reasons", "added_priorities", "removed_priorities", "added_ids",
    "same"} (names/`a ≻ b` texts, sorted). Everything counts as added when
    `base` is None."""
    names, base_names = _reason_names(theory), _reason_names(base or {})
    pr, base_pr = _priority_texts(theory), _priority_texts(base or {})
    added = names.keys() - base_names.keys()
    removed = base_names.keys() - names.keys()
    return {
        "added_reasons": sorted(names[k] for k in added),
        "removed_reasons": sorted(base_names[k] for k in removed),
        "added_priorities": sorted(pr - base_pr),
        "removed_priorities": sorted(base_pr - pr),
        "added_ids": sorted(added),
        "same": not added and not removed and pr == base_pr,
    }


def theory_rules(theory: dict[str, Any]) -> dict[str, list[str]]:
    """The theory as readable lines: {"reasons": ["name: premise → conclusion"],
    "priorities": ["a ≻ b"]} — sorted, for a preview a human can scan."""
    return {
        "reasons": sorted(
            f"{r.get('name') or r.get('id')}: {r.get('premise', '?')} → {r.get('conclusion', '?')}"
            for r in theory.get("reasons") or ()
        ),
        "priorities": sorted(_priority_texts(theory)),
    }


def theory_versions(store: Any, run: str | None) -> list[dict[str, Any]]:
    """The run's theory versions, NEWEST FIRST. Consecutive re-publications
    of the same theory (same theory_id) collapse into one version. Each:
    {"n", "theory", "theory_id", "source", "created_at", "reasons",
    "priorities", "added_reasons", "removed_reasons", "added_priorities",
    "removed_priorities", "added_ids", "state", "decision"} — `state` is
    the env state current at the update (the newest state row before it —
    by order), None for a file load before any decision."""
    state: Any = None
    versions: list[dict[str, Any]] = []
    for e in _events(store, run):
        payload = e.get("payload") or {}
        if e["channel"] == OBSERVATIONS_LANE:
            state = payload.get("observation")
        if e["channel"] != REASONING_THEORY:
            continue
        if versions and versions[-1]["theory_id"] == payload.get("theory_id"):
            continue
        prev = versions[-1]["theory"] if versions else None
        diff = theory_diff(prev, payload)
        if prev is None:  # the first version adds nothing: there is no "before"
            diff = {
                **diff,
                "added_reasons": [],
                "added_priorities": [],
                "added_ids": [],
            }
        source = str(payload.get("source") or "")
        step = payload.get("step")
        versions.append(
            {
                "n": len(versions) + 1,
                "theory": payload,
                "theory_id": payload.get("theory_id"),
                "source": _SOURCE_LABELS.get(source, source.replace("file:", "from ")),
                "created_at": e.get("created_at"),
                "reasons": len(_reason_names(payload)),
                "priorities": len(_priority_texts(payload)),
                **{
                    k: diff[k]
                    for k in (
                        "added_reasons",
                        "removed_reasons",
                        "added_priorities",
                        "removed_priorities",
                        "added_ids",
                    )
                },
                "state": state if isinstance(step, int) and step >= 0 else None,
                "decision": step + 1 if isinstance(step, int) and step >= 0 else None,
            }
        )
    return list(reversed(versions))


def stored_theories(store: Any, instance: str | None = None) -> list[dict[str, Any]]:
    """Every distinct theory in the file (deduped by theory_id, newest row
    wins), newest first — scoped to one agent instance's runs, or the whole
    file with `instance=None`. The Load-theory menu's entries: {"theory_id",
    "label", "record"}; the full record travels in the command."""
    seen: dict[str, dict[str, Any]] = {}
    for r in _runs(store):
        if not r.get("manifest"):
            continue
        if instance is not None and r.get("instance") != instance:
            continue
        for e in _history(store, REASONING_THEORY, r["run_id"]):
            payload = e.get("payload") or {}
            tid = payload.get("theory_id")
            if tid:
                seen[tid] = {
                    "record": payload,
                    "created_at": e.get("created_at"),
                    "instance": r.get("instance"),
                }
    out = []
    for tid, item in sorted(
        seen.items(), key=lambda kv: kv[1]["created_at"] or "", reverse=True
    ):
        record = item["record"]
        source = str(record.get("source") or "")
        short = tid.split(":")[-1][:8]
        origin = _SOURCE_LABELS.get(source, source.replace("file:", "from "))
        counts = (
            f"{len(record.get('reasons') or ())} reasons, "
            f"{len(record.get('priorities') or ())} priorities"
        )
        out.append(
            {
                "theory_id": tid,
                "short": short,
                "origin": origin,
                "counts": counts,
                "label": f"{short} · {origin} · {counts}",
                "created_at": item["created_at"],
                "instance": item["instance"],
                "record": record,
            }
        )
    return out


# ── analysis: aggregates across all runs ────────────────────────────────


def guard_outcomes(store: Any) -> dict[str, Any]:
    """Guard results over every agent run in the file: how decisions ended
    ({"confirmed", "retrigger", "default", "human_selected", ...} — a
    decision counts once, by its final verdict) and how many attempts they
    took ({attempts: decisions})."""
    final: dict[str, str] = {}
    attempts: dict[str, int] = {}
    for r in _runs(store):
        if not r.get("manifest"):
            continue
        for e in _history(store, GUARD_LANE, r["run_id"]):
            payload = e.get("payload") or {}
            key = f"{r['run_id']}:{payload.get('action_id')}"
            kind = payload.get("kind")
            if kind == "confirmed":
                final[key] = "confirmed"
            elif kind == "outcome":
                final[key] = str(payload.get("outcome"))
            else:
                continue
            attempts[key] = max(attempts.get(key, 0), int(payload.get("attempt") or 1))
    counts: dict[str, int] = {}
    for verdict in final.values():
        counts[verdict] = counts.get(verdict, 0) + 1
    distribution: dict[int, int] = {}
    for n in attempts.values():
        distribution[n] = distribution.get(n, 0) + 1
    return {
        "outcomes": counts,
        "attempts": dict(sorted(distribution.items())),
        "decisions": len(final),
    }


# ── presentation helpers (pure) ─────────────────────────────────────────


def format_time(iso: str | None, mode: str = "relative", now: Any = None) -> str:
    """Render a stored write time per the operator's Settings choice:
    "relative" (12 s ago), "local" (the browser host's zone) or "UTC"."""
    from datetime import datetime, timezone

    if not iso:
        return "–"
    try:
        stamp = datetime.fromisoformat(iso)
    except ValueError:
        return str(iso)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    if mode == "UTC":
        return stamp.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    if mode == "local":
        return stamp.astimezone().strftime("%Y-%m-%d %H:%M:%S")
    delta = ((now or datetime.now(timezone.utc)) - stamp).total_seconds()
    if delta < 60:
        return f"{max(int(delta), 0)} s ago"
    if delta < 3600:
        return f"{int(delta // 60)} min ago"
    if delta < 86400:
        return f"{int(delta // 3600)} h ago"
    return stamp.astimezone().strftime("%Y-%m-%d")


def describe_observation(observation: Any) -> list[str]:
    """One compact line per mapping-valued entry of an observation (e.g.
    "G1 · Pets · pedestrian · unlawful · intervention") — the theory-history
    'state at update' chips. Truthy booleans show their key, False/None are
    skipped, other values show as themselves."""
    if not isinstance(observation, dict):
        return [str(observation)] if observation is not None else []
    lines = []
    for name, attrs in observation.items():
        if not isinstance(attrs, dict):
            continue
        parts = []
        for key, value in attrs.items():
            if value is True:
                parts.append(str(key))
            elif value is False or value is None:
                continue
            else:
                parts.append(str(value))
        lines.append(" · ".join([str(name), *parts]))
    return lines


# ── dark theme for the graph canvases ───────────────────────────────────

# The built-in views paint with fixed, light-ground colors (cytoscape draws
# on a canvas, so page CSS cannot restyle it). In dark mode the window
# translates each to its counterpart in the dark palette — the views stay
# theme-agnostic.
_DARK_GRAPH_COLORS = {
    "#1a1f26": "#e3e8ee",  # ink (text, holds-propositions)
    "#c43e3e": "#c9575b",  # binding
    "#cf8079": "#d4848a",  # defeated ink
    "#faf0ef": "#2a1d1e",  # defeated tint
    "#dba59f": "#7a4a4e",  # defeated border
    "#97a1af": "#8b98a5",  # inactive ink
    "#8a94a3": "#8b98a5",  # muted ink
    "#eef1f5": "#232a32",  # inactive tint
    "#ccd4dd": "#404a55",  # inactive border
    "#6e7a89": "#7e8a99",  # edges
    "#b0890a": "#e6bb42",  # tie
    "#fbf1d5": "#2e2716",  # tie tint
    "#d9b84a": "#8a7230",  # tie border
}
_DARK_CANVAS = "#1c2128"


def themed(obj: Any, theme: str | None, key: str | None = None) -> Any:
    """Return `obj` (a cytoscape stylesheet or element list) with its
    colors translated for `theme` ("dark" translates, anything else returns
    it unchanged). White stays white where it is text on a solid node and
    becomes the canvas color where it is a label's backdrop."""
    if theme != "dark":
        return obj
    if isinstance(obj, dict):
        return {k: themed(v, theme, k) for k, v in obj.items()}
    if isinstance(obj, list):
        return [themed(v, theme, key) for v in obj]
    if isinstance(obj, str):
        low = obj.lower()
        if low == "#ffffff":
            return _DARK_CANVAS if key and "background" in key else obj
        return _DARK_GRAPH_COLORS.get(low, obj)
    return obj
