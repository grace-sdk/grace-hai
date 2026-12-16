"""Dash component ids — the shared contract between the layout (`_layout.py`)
and the callbacks (`_callbacks.py`, `_pages.py`).

Centralised here so the modules reference one set of literals and can't
drift into Dash "nonexistent id" errors.
"""

from __future__ import annotations

# ── shell: rail navigation, topbar, per-browser state ───────────────────
PAGES = ("monitor", "runs", "stats", "settings")
PAGE = "page"  # store: the active page
URL = "url"  # dcc.Location: /, /runs, /stats, /settings (linkable pages)


def rail(page: str) -> str:
    return f"rail-{page}"


def page_div(page: str) -> str:
    return f"page-{page}"


THEME_ROOT = "theme-root"
PICKER = "picker"  # the process picker: a details menu (live agent runs)
PICKER_LABEL = "picker-label"
PICKER_DOT = "picker-dot"
PICKER_MENU = "picker-menu"
PICKED = "picked"  # store: the operator's explicit pick
PICK_ITEM = "pick-run"  # pattern-matching type: {"type": PICK_ITEM, "run": ...}
SELECTED_RUN = "selected-run"  # store: the run Monitoring shows / steers
CHIP = "chip"
THEME = (
    "theme"  # store: the EFFECTIVE theme ("light" | "dark"), resolved in the browser
)
SETTINGS = "settings"  # store (localStorage): {"theme", "ts", "outcomes"}
VIEW_CHOICE = "view-choice"  # the Priority|Inference switch (localStorage)
REV_VIEW_CHOICE = "rev-view-choice"  # the same switch on the Review page (kept in sync)

# ── monitoring: reasoning graph ─────────────────────────────────────────
GRAPH = "graph"
GRAPH_FIT = "graph-fit"  # recenter button
REASON_AREA = "reason-area"
REASON_EMPTY = "reason-empty"
STEP_NUM = "step-num"
LEGEND = "legend"
HOW_TO_READ = "how-to-read"
KEY_SEEN = "key-seen"
NODE_DETAIL = "node-detail"
NODE_DETAIL_CARD = "node-detail-card"
SELECTED_NODE = "selected-node"

# ── monitoring: environment panel (recorded observation) ────────────────
ENV_AREA = "env-area"
ENV_BODY = "env-body"
ENV_SEEN = "env-seen"
PENDING = "pending"

# ── monitoring: guard notices (passive, guard lane) ─────────────────────
GUARD_SUMMARY = "guard-summary"
NOTICES = "notices"
NOTICES_SEEN = "notices-seen"

# ── polling ─────────────────────────────────────────────────────────────
POLL = "poll"
SLOW_POLL = "slow-poll"  # tables + picker: cheaper cadence
SEEN = "seen"

# ── status + steering (status lane in, command rows out) ────────────────
STATUS = "status"  # store: the derived status of the selected run
COMMAND_ERROR = "command-error"


def btn(name: str) -> str:
    """Element id of a steering button (`btn-<command kind>`)."""
    return f"btn-{name}"


STEERING_BUTTONS = ("step", "replay", "feedback")
BTN_STEP = btn("step")
BTN_REPLAY = btn("replay")
BTN_FEEDBACK = btn("feedback")

FEEDBACK_MODAL = "feedback-modal"
FB_BODY = "fb-body"
FB_SUBMIT = "fb-submit"
FB_CANCEL = "fb-cancel"
FB_FIELD = "fb-field"  # pattern-matching type: {"type": FB_FIELD, "key": ...}

# ── load theory ▾ (stored theories → load_theory command) ───────────────
THEORY_MENU_WRAP = "theory-menu-wrap"
THEORY_MENU = "theory-menu"
THEORY_SCOPE = "theory-scope"
LOAD_ITEM = "load-theory"  # pattern-matching type: {"type": LOAD_ITEM, "tid": ...}
THEORY_PICK = "theory-pick"  # store: the theory_id being previewed
THEORY_PREVIEW = "theory-preview"
THEORY_LOAD = "theory-load"  # loads the previewed theory

# ── runs & review ───────────────────────────────────────────────────────
RUNS_GRID = "runs-grid"
REVIEW_RUN = "review-run"  # store: the run under review
FACET = "facet"  # store: active facet
FACETS = ("steps", "events", "theory")


def ftab(facet: str) -> str:
    return f"ftab-{facet}"


def facet_div(facet: str) -> str:
    return f"facet-{facet}"


FACET_CAPTION = "facet-caption"
REV_IDX = "rev-idx"
REV_PREV = "rev-prev"
REV_NEXT = "rev-next"
REV_LABEL = "rev-label"
REV_GRAPH = "rev-graph"
REV_FIT = "rev-fit"
REV_VERDICT = "rev-verdict"
REV_OBS = "rev-obs"
EVENTS_GRID = "events-grid"
THEORY_LIST = "theory-list"
THEORY_SHOW_ALL = "theory-show-all"

# ── analysis + settings ─────────────────────────────────────────────────
OUTCOMES_CARD = "outcomes-card"
OUTCOMES = "outcomes"
SET_THEME = "set-theme"
SET_TS = "set-ts"
SET_OUTCOMES = "set-outcomes"


# Hidden pages/facets stay LAID OUT at full size (invisible, click-through)
# instead of display:none — a graph canvas inside must always know its true
# size, or it fits its graph to a 0×0 box and stays wrong when shown.
HIDDEN = {
    "visibility": "hidden",
    "position": "absolute",
    "inset": "0",
    "pointerEvents": "none",
    "overflow": "hidden",
}
