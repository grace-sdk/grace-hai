"""Styling for the web interface: the favicon and the page CSS/HTML shell.

Graph stylesheets and layout configs are VIEW-owned (`grace_hai.views`) —
the window applies whatever the selected view's `scaffold()` declares. Note
the page CSS below pins the horty status names for chips/swatches (a known
limitation for custom views with other vocabularies)."""

from __future__ import annotations

import base64

# ── graph canvas: structural styling (colors come from the static payload) ──

_SANS = "'Avenir Next', 'Segoe UI', system-ui, sans-serif"

# Tab favicon: an "R" monogram on the brand blue, embedded as a self-contained
# SVG data URI (no asset file to ship) — replaces Dash's default Plotly icon.
_FAVICON_SVG = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'>"
    "<rect width='32' height='32' rx='7' fill='#2A7F84'/>"
    "<text x='16' y='23' font-family='system-ui,sans-serif' font-size='21' "
    "font-weight='700' fill='#ffffff' text-anchor='middle'>G</text></svg>"
)
_FAVICON_LINK = (
    '<link rel="icon" type="image/svg+xml" href="data:image/svg+xml;base64,'
    + base64.b64encode(_FAVICON_SVG.encode()).decode()
    + '">'
)

# Page chrome (header, panels, legend) is themed via CSS custom properties;
# follows the OS light/dark preference. The graph pane deliberately keeps its
# light paper ground in both themes (canvas colors are static).
_INDEX_STRING = """<!DOCTYPE html>
<html>
  <head>
    {%metas%}
    <title>GRACE Viewer</title>
    {%favicon%}
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500;600&display=swap">
    {%css%}
    <style>
:root { --ground: #EEF1F4; --chrome: #FFFFFF; --chrome-2: #F5F7F9; --ink: #1D242D; --ink-soft: #5A6673; --line: #D8DEE4; --accent: #2A7F84; --run: #2E7D4F; --run-wash: #E4F1E9; --paused: #23282E; --binding: #C43E3E; --defeated-ink: #CF8079; --defeated-tint: #FAF0EF; --defeated-border: #DBA59F; --inactive-ink: #97A1AF; --inactive-tint: #EEF1F5; --inactive-border: #CCD4DD; --edge: #6E7A89; --tie: #B0890A; --danger: #C43E3E; }
@media (prefers-color-scheme: dark) { :root { --ground: #12161B; --chrome: #1C2128; --chrome-2: #232A32; --ink: #E3E8EE; --ink-soft: #9AA7B4; --line: #353E48; --accent: #5FB3B8; --run: #58A87C; --run-wash: #1B2A21; --paused: #C7D1DA; --binding: #C9575B; --defeated-ink: #D4848A; --defeated-tint: #2A1D1E; --defeated-border: #7A4A4E; --inactive-ink: #8B98A5; --inactive-tint: #232A32; --inactive-border: #404A55; --edge: #7E8A99; --tie: #E6BB42; --danger: #E0605A; } }
.app.theme-light { --ground: #EEF1F4; --chrome: #FFFFFF; --chrome-2: #F5F7F9; --ink: #1D242D; --ink-soft: #5A6673; --line: #D8DEE4; --accent: #2A7F84; --run: #2E7D4F; --run-wash: #E4F1E9; --paused: #23282E; --binding: #C43E3E; --defeated-ink: #CF8079; --defeated-tint: #FAF0EF; --defeated-border: #DBA59F; --inactive-ink: #97A1AF; --inactive-tint: #EEF1F5; --inactive-border: #CCD4DD; --edge: #6E7A89; --tie: #B0890A; --danger: #C43E3E; }
.app.theme-dark { --ground: #12161B; --chrome: #1C2128; --chrome-2: #232A32; --ink: #E3E8EE; --ink-soft: #9AA7B4; --line: #353E48; --accent: #5FB3B8; --run: #58A87C; --run-wash: #1B2A21; --paused: #C7D1DA; --binding: #C9575B; --defeated-ink: #D4848A; --defeated-tint: #2A1D1E; --defeated-border: #7A4A4E; --inactive-ink: #8B98A5; --inactive-tint: #232A32; --inactive-border: #404A55; --edge: #7E8A99; --tie: #E6BB42; --danger: #E0605A; }

/* Dash 4 colors its own components (options, checklists) through these
   variables — map them onto the page tokens so every theme stays readable
   (its defaults are black text and a purple accent). */
.app {
  --Dash-Text-Primary: var(--ink); --Dash-Text-Strong: var(--ink);
  --Dash-Text-Weak: var(--ink-soft); --Dash-Text-Disabled: var(--inactive-ink);
  --Dash-Fill-Interactive-Strong: var(--accent);
  --Dash-Fill-Interactive-Weak: color-mix(in srgb, var(--accent) 14%, transparent);
  --Dash-Fill-Inverse-Strong: var(--chrome); --Dash-Fill-Inverse-strong: var(--chrome);
  --Dash-Fill-Primary-Hover: var(--chrome-2); --Dash-Fill-Primary-Active: var(--chrome-2);
  --Dash-Fill-Disabled: var(--chrome-2);
  --Dash-Stroke-Strong: var(--line); --Dash-Stroke-Weak: var(--line);
  --Dash-Shading-Weak: transparent; --Dash-Shading-Strong: rgba(0,0,0,0.12);
  --Dash-Tooltip-Background-Color: var(--chrome); --Dash-Tooltip-Border-Color: var(--line);
}

* { box-sizing: border-box; }
body { margin: 0; background: var(--ground); color: var(--ink);
  font-family: "IBM Plex Sans", "Segoe UI", system-ui, sans-serif; font-size: 14px; line-height: 1.5; }
.mono { font-family: "IBM Plex Mono", ui-monospace, monospace; }
.app { min-height: 100vh; background: var(--chrome); color: var(--ink);
  font-family: "IBM Plex Sans", "Segoe UI", system-ui, sans-serif; font-size: 14px; line-height: 1.5;
  display: flex; flex-direction: column; }

/* top bar */
.topbar { display: flex; align-items: center; gap: 14px; padding: 10px 16px;
  border-bottom: 1px solid var(--line); background: var(--chrome-2); height: 53px; flex: none; }
.brand { font-family: "IBM Plex Mono", monospace; font-size: 11px; letter-spacing: 0.14em;
  text-transform: uppercase; color: var(--accent); font-weight: 600; }
.procwrap { position: relative; }
.procwrap > summary { list-style: none; }
.procwrap > summary::-webkit-details-marker { display: none; }
.procselect { display: flex; align-items: center; gap: 8px; cursor: pointer;
  border: 1px solid var(--line); border-radius: 7px; background: var(--chrome);
  padding: 5px 12px; font-size: 13px; }
.procselect .caret { color: var(--ink-soft); font-size: 11px; }
.procselect .soft { color: var(--ink-soft); }
.dot { width: 8px; height: 8px; border-radius: 50%; background: var(--inactive-border); flex: none; }
.dot.running { background: var(--run); }
.dot.paused { background: var(--paused); }
.dot.crashed { background: var(--danger); }
.procmenu { position: absolute; top: calc(100% + 6px); left: 0; min-width: 320px; z-index: 50;
  background: var(--chrome); border: 1px solid var(--line); border-radius: 8px;
  box-shadow: 0 8px 24px rgba(15,23,32,0.14); padding: 5px; }
.menuhead { font-family: "IBM Plex Mono", monospace; font-size: 10px; letter-spacing: 0.08em;
  text-transform: uppercase; color: var(--ink-soft); padding: 4px 9px 5px; }
.menuitem { display: block; width: 100%; text-align: left; font: inherit; font-size: 12.5px;
  background: none; border: none; color: var(--ink); padding: 5px 9px; border-radius: 5px; cursor: pointer; }
.menuitem:hover { background: var(--chrome-2); }
.menuitem.cur { color: var(--accent); font-weight: 600; }
.menuitem.cur::after { content: " \\2713"; }
.menuitem:disabled { color: var(--inactive-ink); cursor: not-allowed; background: none; }
.spacer { flex: 1; }
.chip { display: inline-flex; align-items: center; gap: 8px; border-radius: 999px; padding: 5px 14px;
  font-size: 12.5px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.02em;
  background: var(--chrome); color: var(--ink-soft); border: 1px solid var(--line); }
.chip .pulse { width: 9px; height: 9px; border-radius: 50%; background: currentColor; }
.chip.running { background: var(--run-wash); color: var(--run);
  border-color: color-mix(in srgb, var(--run) 45%, transparent); }
.chip.paused { background: var(--paused); color: var(--chrome); border-color: var(--paused); }
.chip.crashed { background: var(--defeated-tint); color: var(--danger); border-color: var(--danger); }
@media (prefers-reduced-motion: no-preference) {
  .chip.running .pulse { animation: pulse 2s ease-in-out infinite; }
  @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.35; } } }

/* body: rail + pages */
.appbody { display: flex; flex: 1; min-height: 0; }
.rail { width: 52px; border-right: 1px solid var(--line); background: var(--chrome-2);
  display: flex; flex-direction: column; align-items: center; gap: 6px; padding: 12px 0; flex: none; }
.rail button { width: 36px; height: 36px; border-radius: 9px; display: flex; border: none;
  align-items: center; justify-content: center; background: transparent; cursor: pointer; padding: 0; }
.rail button.active { background: color-mix(in srgb, var(--accent) 14%, transparent); }
.rail button:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.pages { flex: 1; min-width: 0; display: flex; flex-direction: column; position: relative; }
.page { flex: 1; display: flex; flex-direction: column; min-width: 0; }
.pagehead { padding: 13px 18px 0; font-size: 15px; font-weight: 600; margin: 0; }
.pagehead small { color: var(--ink-soft); font-weight: 400; font-size: 12.5px; }
.paneltitle { font-family: "IBM Plex Mono", monospace; font-size: 11px; letter-spacing: 0.1em;
  text-transform: uppercase; color: var(--ink-soft); margin: 0 0 6px; }

.ico { width: 19px; height: 19px; display: block; background: var(--ink-soft);
  mask-size: contain; -webkit-mask-size: contain; mask-repeat: no-repeat; -webkit-mask-repeat: no-repeat; }
.rail button.active .ico { background: var(--accent); }
/* canvas "fit to view": a quiet corner icon, stronger on hover/focus */
.fitbtn { position: absolute; right: 8px; bottom: 8px; z-index: 5; width: 28px; height: 28px;
  display: flex; align-items: center; justify-content: center; padding: 0; cursor: pointer;
  background: var(--chrome); border: 1px solid var(--line); border-radius: 6px; opacity: 0.55; }
.fitbtn .ico { width: 15px; height: 15px; background: var(--ink-soft); }
.fitbtn:hover, .fitbtn:focus-visible { opacity: 1; }
.fitbtn:hover .ico { background: var(--accent); }
.revgraph { position: relative; }
/* ── monitoring ── */
.monitor { height: calc(100vh - 53px); display: flex; flex-direction: column; }
.monitor .scroll { flex: 1; min-height: 0; overflow-y: auto; display: flex; flex-direction: column; }
/* The graph area takes the window's height minus what the environment
   panel needs (so a large monitor is filled, not left blank below); the
   canvas follows its box (ResizeObserver in the page script). A height the
   operator DRAGGED pins the graph area instead (.sized) — then the
   environment panel takes the rest. The minimums follow the viewport
   on short windows, so the environment panel keeps a share of it. */
.panels { display: grid; grid-template-columns: 1fr 6px 330px; flex: 1 1 0; min-height: min(380px, 45vh); }
.panels.sized { flex: none; }
.monitor .panels.sized ~ .envpanel { flex: 1 1 auto; }
/* draggable dividers: graph | side panel, and graph area | environment */
.vsplit { cursor: col-resize; background: var(--line); width: 1px; justify-self: center;
  position: relative; }
.vsplit::after { content: ""; position: absolute; inset: 0 -4px; }
.hsplit { cursor: row-resize; height: 1px; background: var(--line); position: relative; flex: none; }
.hsplit::after { content: ""; position: absolute; inset: -4px 0; }
.vsplit:hover, .vsplit.dragging, .hsplit:hover, .hsplit.dragging { background: var(--accent); }
.vsplit:hover, .vsplit.dragging { width: 3px; }
.hsplit:hover, .hsplit.dragging { height: 3px; }
body.resizing, body.resizing * { user-select: none !important; }
/* collapse / expand (besides dragging): a handle on the graph | side divider,
   the clickable Environment title; state per browser (page script) */
.splitbtn { position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%);
  z-index: 3; width: 16px; height: 34px; padding: 0; border: 1px solid var(--line);
  border-radius: 8px; background: var(--chrome); color: var(--ink-soft); cursor: pointer;
  display: flex; align-items: center; justify-content: center; }
.splitbtn::before { content: ""; width: 6px; height: 6px; border: solid currentColor;
  border-width: 0 1.5px 1.5px 0; transform: translateX(-1px) rotate(-45deg); }
.splitbtn:hover { color: var(--accent); border-color: var(--accent); }
.monitor.side-collapsed .splitbtn::before { transform: translateX(1px) rotate(135deg); }
.monitor.side-collapsed .panels .splitbtn { left: auto; right: 2px; transform: translateY(-50%); }
.monitor.side-collapsed .panels { grid-template-columns: 1fr 6px 0px !important; }
.monitor.side-collapsed .panels > .sidepanel { display: none; }
.envtoggle { display: inline-flex; align-items: center; gap: 8px; background: none; border: 0;
  padding: 0; cursor: pointer; color: inherit; }
.envtoggle:hover { color: var(--accent); }
.envtoggle .chev { width: 6px; height: 6px; border: solid currentColor; border-width: 0 1.5px 1.5px 0;
  transform: translateY(-2px) rotate(45deg); }
.monitor.env-collapsed .envtoggle .chev { transform: rotate(-45deg); }
.monitor.env-collapsed .envpanel > :not(.envtoggle) { display: none; }
.monitor.env-collapsed .panels { height: auto !important; flex: 1 1 auto; min-height: min(380px, 45vh); }
.monitor.env-collapsed .hsplit { pointer-events: none; }
@media (max-width: 880px) { .panels { grid-template-columns: 1fr; } }
.graphpanel { padding: 14px 10px 8px 18px; display: flex; flex-direction: column; min-height: 0;
  position: relative; }
.graphhead { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 6px; }
.graphhead .right { display: flex; align-items: center; gap: 8px; }
.graphbox { flex: 1; min-height: min(260px, 25vh); position: relative; }
.sidepanel { padding: 16px; overflow-y: auto; min-height: 0; }
@media (max-width: 880px) { .sidepanel { border-left: none; border-top: 1px solid var(--line); } }
.stepbadge { font-size: 13px; font-weight: 600; margin-bottom: 10px; }
.stepbadge small { color: var(--ink-soft); font-weight: 400; }
.irow { border: 1px solid var(--line); border-radius: 7px; padding: 7px 10px; margin-bottom: 7px; font-size: 12.5px; }
.irow .rname { font-weight: 600; }
.irow .rtext { color: var(--ink-soft); font-size: 12px; }
.irow .sep, .detail-rule .sep { padding: 0 2px; }
.badge { font-family: "IBM Plex Mono", monospace; font-size: 10px; letter-spacing: 0.06em;
  border-radius: 4px; padding: 1px 6px; float: right; text-transform: uppercase; margin-left: 8px; }
.badge.binding, .badge.mixed { background: var(--binding); color: #fff; }
.badge.defeated { background: var(--defeated-tint); color: var(--defeated-ink); border: 1px solid var(--defeated-border); }
.badge.tie { background: color-mix(in srgb, var(--tie) 15%, transparent); color: var(--tie); border: 1px solid var(--tie); }
.chiprow { margin-top: 3px; font-size: 11.5px; color: var(--defeated-ink); }
.chiprow.tie { color: var(--tie); }
.prios { margin-top: 14px; }
.prow { font-family: "IBM Plex Mono", monospace; font-size: 12px; padding: 2.5px 0; color: var(--ink-soft); }
.prow.op { color: var(--binding); font-weight: 600; }
.legend-empty { color: var(--ink-soft); font-size: 12.5px; }
.reason-empty { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center;
  color: var(--inactive-ink); font-size: 13px; pointer-events: none; }
.envpanel { padding: 12px 18px; flex: none; }
/* an embedded page as the panel's body (env_url): it takes the panel's
   height, which follows the divider above it */
.envpanel.embed { display: flex; flex-direction: column; }
.envframe { flex: 1 1 min(380px, 45vh); min-height: min(240px, 30vh); width: 100%; margin-top: 6px;
  border: 0; background: var(--chrome); }
/* a frame would swallow the pointer of a divider being dragged across it */
body.resizing iframe { pointer-events: none; }
/* With an embedded page the environment is shown whole by default and the
   graph area takes what is left; dragged, the graph area shrinks down to its
   header and a strip of canvas (the drag stops at the panels' min-height). */
.monitor.envembed .panels { min-height: 140px; }
.monitor.envembed .graphbox { min-height: 70px; }
.envgrid { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 12px; margin-top: 6px; }
.gcard { border: 1px solid var(--line); border-radius: 8px; padding: 10px 14px; background: var(--chrome); }
.gcard h4 { margin: 0 0 7px; font-size: 13px; font-weight: 600; }
.gattr { display: flex; align-items: center; gap: 9px; font-size: 12.5px; padding: 3px 0; color: var(--ink); }
.gattr .k { color: var(--ink-soft); }
.env-text { margin: 6px 0 0; font-family: "IBM Plex Mono", monospace; font-size: 12px;
  white-space: pre-wrap; word-break: break-word; color: var(--ink); }
.env-empty { color: var(--inactive-ink); font-size: 12.5px; }
.pending { display: flex; align-items: center; gap: 10px; margin-top: 10px; border: 1px dashed var(--line);
  border-radius: 7px; padding: 7px 12px; font-size: 12.5px; color: var(--ink-soft); }
.pending b { color: var(--ink); font-family: "IBM Plex Mono", monospace; font-weight: 600; }
.controls { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; flex: none;
  border-top: 1px solid var(--line); padding: 12px 18px; background: var(--chrome-2); }
.btn { border: 1px solid var(--line); border-radius: 7px; background: var(--chrome); padding: 7px 16px;
  font: inherit; font-size: 13px; font-weight: 600; color: var(--ink); cursor: pointer; }
.btn:hover:not(:disabled) { border-color: var(--ink-soft); }
.btn:disabled { color: var(--inactive-ink); cursor: not-allowed; }
.btn.primary { background: var(--accent); border-color: var(--accent); color: #fff; }
.btn.primary:disabled { opacity: 0.45; color: #fff; }
.btn:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.guardslot { margin-left: auto; }
.guardquiet { font-size: 12px; color: var(--ink-soft); }
.guard-notices { position: relative; }
.guard-notices summary { cursor: pointer; font-size: 12px; color: var(--danger); list-style: none; }
.guard-notices .rows { position: absolute; bottom: calc(100% + 8px); right: 0; width: 380px;
  max-height: 320px; overflow-y: auto; background: var(--chrome); border: 1px solid var(--line);
  border-radius: 8px; box-shadow: 0 8px 24px rgba(15,23,32,0.14); padding: 8px;
  display: flex; flex-direction: column; gap: 6px; z-index: 50; }
.notif-row { border: 1px solid var(--line); border-left: 3px solid var(--danger); border-radius: 7px;
  padding: 7px 10px; font-size: 12.5px; }
.notif-row ul { margin: 4px 0 0; padding-left: 16px; }
.notif-row.plain { border-left-color: var(--line); }
.notif-action { font-family: "IBM Plex Mono", monospace; font-weight: 600; }
.command-error { color: var(--danger); font-size: 12px; max-width: 40ch; }
.menuwrap { position: relative; display: inline-block; }
.menuwrap > summary { list-style: none; }
.menuwrap > summary::-webkit-details-marker { display: none; }
.runmenu { position: absolute; bottom: calc(100% + 6px); left: 0; min-width: 360px;
  background: var(--chrome); border: 1px solid var(--line); border-radius: 8px;
  box-shadow: 0 8px 24px rgba(15,23,32,0.14); padding: 5px; z-index: 50; }

/* Load theory ▾: list left, preview right */
.runmenu.theorypick { display: grid; grid-template-columns: 300px minmax(0, 1fr);
  width: min(820px, 88vw); height: min(440px, 70vh); padding: 0; }
.tpickleft { display: flex; flex-direction: column; min-height: 0; padding: 6px 0 0;
  border-right: 1px solid var(--line); }
.tpicklist { overflow-y: auto; min-height: 0; flex: 1; padding: 0 5px 5px; }
.tpickright { display: flex; flex-direction: column; min-width: 0; min-height: 0; }
.tpreview { flex: 1; overflow-y: auto; min-height: 0; padding: 10px 12px; }
.tpreview .histhead { gap: 6px; }
.tpickfoot { display: flex; align-items: center; justify-content: space-between; gap: 10px;
  border-top: 1px solid var(--line); padding: 8px 12px; }
.tpickfoot .menuhead { padding: 0; }
.menuitem.titem { padding: 7px 9px; border-radius: 6px; }
.menuitem.titem small { display: block; color: var(--ink-soft); font-size: 11.5px; margin-top: 2px; }
.menuitem.titem small.tchange { color: var(--accent); }
.tpickfoot .btn { white-space: nowrap; flex: none; }
.menuitem.titem .mono { font-family: "IBM Plex Mono", monospace; font-weight: 600; }
.menuitem.titem.cur { background: var(--chrome-2); box-shadow: inset 3px 0 0 var(--accent); color: var(--ink); font-weight: 400; }
.menuitem.titem.cur::after { content: none; }
.tbadge { font-family: "IBM Plex Mono", monospace; font-size: 10.5px; color: var(--run);
  border: 1px solid var(--run); border-radius: 5px; padding: 0 6px; margin-left: 6px; }
.trulesbox { font-size: 12px; margin-top: 4px; }
.trulesbox summary { cursor: pointer; color: var(--ink-soft); }
.trules { margin: 6px 0 4px; padding-left: 18px; line-height: 1.5; }

/* segmented control (Dash RadioItems with className="seg") */
.seg { display: inline-flex; border: 1px solid var(--line); border-radius: 6px; overflow: hidden; }
.seg label { padding: 4px 10px; font-size: 12px; cursor: pointer; margin: 0; display: inline-flex;
  align-items: center; color: var(--ink); background: var(--chrome); }
.seg label + label { border-left: 1px solid var(--line); }
.seg input, .seg .dash-options-list-option-wrapper { display: none !important; }
.seg .dash-options-list-option { margin: 0 !important; gap: 0 !important; }
.seg label:has(input:checked), .seg label.selected { background: var(--accent); color: #fff; font-weight: 600; }
/* Dash 4 paints its own (purple) option hover — keep the page's colors. */
.seg label:hover, .seg label:hover * { color: var(--ink) !important; background: var(--chrome-2); }
.seg label.selected:hover, .seg label.selected:hover *,
.seg label:has(input:checked):hover, .seg label:has(input:checked):hover * {
  color: #fff !important; background: var(--accent); }
.seg label *, .toggle-check label * { background: transparent; }
.toggle-check label:hover, .toggle-check label:hover * { color: var(--ink) !important; background: transparent !important; }

/* legend key (the view-owned how-to-read) */
.legend-slot { position: relative; }
.priority-note { position: relative; font-size: 12px; line-height: 1.55; color: var(--ink-soft); }
.key-bar { cursor: pointer; user-select: none; list-style: none; display: inline-flex; align-items: center;
  gap: 6px; font-size: 12px; font-weight: 600; color: var(--ink); background: var(--chrome);
  border: 1px solid var(--line); border-radius: 6px; padding: 4px 10px; }
.key-bar::-webkit-details-marker { display: none; }
.key-bar::after { content: "\\25BE"; font-size: 10px; color: var(--ink-soft); }
.legend-popover { position: absolute; top: calc(100% + 8px); right: 0; z-index: 900;
  width: min(360px, 80vw); max-height: 70vh; overflow-y: auto; background: var(--chrome); color: var(--ink);
  border: 1px solid var(--line); border-radius: 10px; padding: 14px 16px;
  box-shadow: 0 10px 30px rgba(15, 20, 28, 0.18); }
.priority-note p { margin: 0; }
.note-group + .note-group { margin-top: 12px; }
.note-group-title { font-family: "IBM Plex Mono", monospace; font-size: 10px; letter-spacing: 0.1em;
  text-transform: uppercase; color: var(--ink-soft); margin: 0 0 5px; }
.note-lead { margin: 0 0 5px; }
.priority-note ul { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 4px; }
.priority-note .note-sub { margin: 6px 0 0; padding-left: 14px; border-left: 2px solid var(--line); }
.note-em { color: var(--ink); font-weight: 600; }
.note-swatches li { display: flex; align-items: baseline; gap: 8px; }
.swatch { flex: none; width: 11px; height: 11px; border-radius: 3px; position: relative; top: 2px; }
.swatch.binding { background: var(--binding); }
.swatch.mixed { background: var(--binding); border: 2px solid var(--defeated-ink); }
.swatch.defeated { background: var(--defeated-tint); border: 1.5px dashed var(--defeated-ink); }
.swatch.tie { background: color-mix(in srgb, var(--tie) 16%, transparent); border: 1.5px dashed var(--tie); }
.swatch.inactive { background: var(--inactive-tint); border: 1px dashed var(--inactive-border); }

/* rule detail card (click a reason) */
.detail-hint { font-size: 12px; color: var(--ink-soft); margin: 0 0 12px; padding: 6px 10px;
  border: 1px dashed var(--line); border-radius: 7px; }
.detail-card { border: 1px solid var(--accent); border-radius: 7px; padding: 9px 11px; margin: 0 0 12px;
  font-size: 12.5px; cursor: pointer; display: flex; flex-direction: column; gap: 5px; }
.detail-topline { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.detail-head { display: flex; align-items: center; gap: 8px; font-weight: 600; }
.detail-close { color: var(--ink-soft); font-size: 16px; line-height: 1; }
.detail-rule { color: var(--ink-soft); }
.detail-instances { font-size: 11.5px; color: var(--ink-soft); margin: 0; }
.detail-instance-row { font-size: 12px; padding: 3px 0; }
.detail-instance-row .badge { float: none; }
.name-pill { font-weight: 600; }
.override-chip, .tie-chip { font-size: 11px; color: var(--defeated-ink); margin-left: 6px; }

/* modal (feedback form) */
.modal-overlay { position: fixed; inset: 0; z-index: 1000; background: rgba(15, 20, 28, 0.45);
  display: flex; align-items: center; justify-content: center; }
.modal-card { background: var(--chrome); color: var(--ink); border: 1px solid var(--line); border-radius: 10px;
  padding: 18px 20px; width: min(520px, 92vw); display: flex; flex-direction: column; gap: 10px;
  box-shadow: 0 16px 40px rgba(15,23,32,0.25); }
.modal-card h2 { margin: 0; font-size: 16px; }
.fb-label { font-size: 12px; font-weight: 600; color: var(--ink-soft); margin-top: 4px; }
.fb-field { width: 100%; font: inherit; font-size: 13px; padding: 7px 9px; border: 1px solid var(--line);
  border-radius: 6px; background: var(--chrome); color: var(--ink); }
textarea.fb-field { min-height: 64px; resize: vertical; }
/* a choice field: the dropdown's trigger IS the framed control */
.fb-field.fb-select { text-align: left; cursor: pointer; }
.modal-actions { display: flex; justify-content: flex-end; gap: 10px; margin-top: 4px; }

/* ── runs & review ── */
/* Runs & Review fills exactly the viewport: the runs table and the facet
   area have FIXED shares and scroll internally — growing data never grows
   the page. */
#page-runs > div { height: calc(100vh - 53px); display: flex; flex-direction: column; }
.runswrap { padding: 12px 18px 14px; display: flex; flex-direction: column; gap: 14px;
  flex: 1; min-height: 0; }
.runsbox { flex: none; height: 30%; min-height: 120px; }
.runshead { display: flex; align-items: center; justify-content: space-between;
  padding-right: 18px; }
.runshead .pagehead { padding-bottom: 0; }
/* expanded: the runs table takes most of the page; Review keeps a strip */
.runswrap.expanded .runsbox { height: 80%; }
.btn.small { padding: 4px 12px; font-size: 12px; margin-top: 13px; }
.reviewbox { flex: 1; min-height: 0; display: flex; flex-direction: column; }
.facetbox { flex: 1; min-height: 0; overflow-y: auto; position: relative; }
#facet-events { height: 100%; box-sizing: border-box; }
/* the decision graph fills the facet's height (min. 320px) */
#facet-steps { height: 100%; box-sizing: border-box; display: flex; flex-direction: column; }
.facettabs { display: flex; gap: 2px; border-bottom: 1px solid var(--line); align-items: flex-end; }
.ftab { padding: 7px 14px 6px; font: inherit; font-size: 13px; color: var(--ink-soft); background: none;
  border: none; border-bottom: 2.5px solid transparent; cursor: pointer; }
.ftab.active { color: var(--ink); font-weight: 600; border-bottom-color: var(--accent); }
.facetrun { margin-left: auto; align-self: center; font-size: 12px; color: var(--ink-soft); padding-right: 4px; }
.facetseg { align-self: center; margin: 0 0 4px 12px; }
.facetrun b { font-family: "IBM Plex Mono", monospace; font-weight: 600; color: var(--ink); }
.stepnav { display: flex; align-items: center; gap: 8px; font-size: 12.5px; color: var(--ink-soft); margin-bottom: 8px; }
.stepnav .btn { padding: 3px 10px; font-size: 12px; }
.stepnav b { color: var(--ink); }
.revwrap { display: flex; gap: 20px; align-items: stretch; flex-wrap: wrap; flex: 1; min-height: 360px; }
/* The decision graph gets the larger share (inference graphs are wide);
   the observation cards stack in a narrow column beside it. */
.revgraph { flex: 3 1 560px; min-width: 360px; border: 1px solid var(--line); border-radius: 8px; padding: 6px;
  display: flex; flex-direction: column; }
.revcanvas { flex: 1; min-height: 320px; position: relative; }
.revobs { flex: 1 1 240px; min-width: 220px; display: grid; grid-template-columns: 1fr; gap: 10px; align-content: start; }
.verdict { font-size: 11.5px; color: var(--ink-soft); padding: 4px 6px 2px; }
.histitem { padding: 8px 2px 4px; }
.histitem + .histitem { border-top: 1px dashed color-mix(in srgb, var(--line) 70%, transparent); }
.histhead { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; font-size: 12.5px; }
.histhead b { font-weight: 600; }
.histhead small { color: var(--ink-soft); }
.dc { font-family: "IBM Plex Mono", monospace; font-size: 11px; border-radius: 5px; padding: 1px 7px; }
.dc.add { color: var(--run); border: 1px solid var(--run); }
.dc.rem { color: var(--danger); border: 1px solid var(--danger); }
.histstate { display: flex; align-items: center; gap: 7px; flex-wrap: wrap; margin: 3px 0 2px;
  font-size: 11.5px; color: var(--ink-soft); }
.hsg { font-family: "IBM Plex Mono", monospace; font-size: 11px; border: 1px solid var(--line);
  border-radius: 999px; padding: 1px 8px; color: var(--ink); }
/* full width of the tab: theory graphs (inference especially) are wide */
.histgraph { margin: 6px 0 8px; border: 1px solid var(--line); border-radius: 8px; }
.histtoggle { font-size: 12px; color: var(--ink-soft); }

.ag-center-cols-viewport { min-height: 0 !important; }
.st-running { color: var(--run) !important; }
.st-paused { color: var(--ink) !important; font-weight: 600; }
.st-finished, .st-ended, .st-commands { color: var(--inactive-ink) !important; }
.st-crashed { color: var(--danger) !important; font-weight: 600; }
/* Settings + Analysis: a centered column of cards on the ground (the
   mock's frame idea) — not a small card pinned to a white page. */
#page-settings, #page-stats { background: var(--ground); }
#page-settings > div, #page-stats > div { width: 100%; max-width: 720px; margin: 32px auto; padding: 0 18px; }
#page-settings .pagehead, #page-stats .pagehead { padding: 0 0 16px; font-size: 18px; }
#page-settings .setwrap, #page-stats .statswrap { padding: 0; max-width: none; }
#page-settings .setgroup, #page-stats .statcard { background: var(--chrome); max-width: none; }
#page-settings .setrow { padding: 13px 16px; }
/* ── analysis ── */
.statswrap { padding: 12px 18px 18px; display: grid; gap: 18px; }
.statcard { border: 1px solid var(--line); border-radius: 8px; padding: 12px 14px; max-width: 560px; }
.bar-row { display: grid; grid-template-columns: 130px 1fr 40px; align-items: center; gap: 10px;
  font-size: 11.5px; margin: 7px 0; color: var(--ink-soft); }
.bar { height: 16px; border-radius: 3px; background: var(--edge); }
.bar.confirmed { background: var(--run); }
.bar.retrigger { background: #8A6D3B; }
.bar.default { background: var(--binding); }

/* ── settings ── */
.setwrap { padding: 12px 18px 18px; max-width: 560px; }
.setgroup { border: 1px solid var(--line); border-radius: 8px; margin-bottom: 14px; overflow: hidden; }
.setgroup h3 { margin: 0; padding: 8px 14px; font-size: 11px; letter-spacing: 0.1em; text-transform: uppercase;
  color: var(--ink-soft); background: var(--chrome-2); border-bottom: 1px solid var(--line);
  font-family: "IBM Plex Mono", monospace; font-weight: 400; }
.setrow { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 9px 14px;
  border-bottom: 1px solid color-mix(in srgb, var(--line) 55%, transparent); font-size: 13px; }
.setrow:last-child { border-bottom: none; }
.setrow .lab b { display: block; font-weight: 600; }
.setrow .lab small { color: var(--ink-soft); }
.toggle-check, .toggle-check * { font-size: 12.5px !important; }
.toggle-check label { display: inline-flex; align-items: center; gap: 6px; cursor: pointer; }
.toggle-check input { accent-color: var(--accent); width: 14px !important; height: 14px !important; margin: 0; }
    </style>
  </head>
  <body>
    {%app_entry%}
    <footer>{%config%}{%scripts%}{%renderer%}</footer>
    <script>
    /* Draggable dividers (graph | side panel, graph area | environment):
       plain DOM, no server round trip; sizes persist per browser; the graph
       refits after a drag (its fit button is clicked). */
    (function () {
      var KEY_W = "grace.sideWidth", KEY_H = "grace.panelsHeight";
      function panels() { return document.querySelector(".monitor .panels"); }
      // A pinned graph-area height, kept inside the window it is shown in:
      // the environment panel keeps room for its header and a row of cards
      // (ENV_ROOM); never below the panels' min-height. The stored value
      // stays as dragged, so a larger window later gets it back in full.
      var ENV_ROOM = 160;
      function fit(p, h) {
        var box = p.parentElement;
        var room = (box && box.clientHeight ? box.clientHeight : window.innerHeight) - ENV_ROOM;
        var least = parseFloat(getComputedStyle(p).minHeight) || 0;
        return Math.round(Math.max(Math.min(h, room), least));
      }
      function apply() {
        var p = panels(); if (!p) return false;
        try {
          var w = localStorage.getItem(KEY_W), h = localStorage.getItem(KEY_H);
          if (w) p.style.gridTemplateColumns = "1fr 6px " + w + "px";
          if (h) { p.style.height = fit(p, +h) + "px"; p.classList.add("sized"); }
        } catch (e) {}
        return true;
      }
      window.addEventListener("resize", function () {
        var p = panels(); if (!p || !p.classList.contains("sized")) return;
        try {
          var h = localStorage.getItem(KEY_H);
          if (h) p.style.height = fit(p, +h) + "px";
        } catch (e) {}
      });
      var KEY_SIDE = "grace.sideCollapsed", KEY_ENV = "grace.envCollapsed";
      function flag(key) { try { return localStorage.getItem(key) === "1"; } catch (e) { return false; } }
      function setFlag(key, on) { try { on ? localStorage.setItem(key, "1") : localStorage.removeItem(key); } catch (e) {} }
      function collapse(cls, key, on) {
        var m = document.querySelector(".monitor"); if (!m) return;
        m.classList.toggle(cls, on); setFlag(key, on);
      }
      var tries = 0;
      (function wait() {
        if (!apply() && tries++ < 200) { setTimeout(wait, 50); return; }
        var m = document.querySelector(".monitor");
        if (m) { m.classList.toggle("side-collapsed", flag(KEY_SIDE));
                 m.classList.toggle("env-collapsed", flag(KEY_ENV)); }
      })();
      document.addEventListener("click", function (e) {
        var m = document.querySelector(".monitor"); if (!m) return;
        if (e.target.closest(".splitbtn")) {
          collapse("side-collapsed", KEY_SIDE, !m.classList.contains("side-collapsed"));
        } else if (e.target.closest(".envtoggle")) {
          collapse("env-collapsed", KEY_ENV, !m.classList.contains("env-collapsed"));
        }
      });
      document.addEventListener("pointerdown", function (e) {
        if (e.target.closest && e.target.closest(".splitbtn")) return;
        var s = e.target.closest && e.target.closest(".vsplit, .hsplit");
        if (!s) return;
        var p = panels(); if (!p) return;
        var vertical = s.classList.contains("vsplit");
        // dragging a collapsed panel's divider opens it again
        if (vertical) collapse("side-collapsed", KEY_SIDE, false);
        else if (document.querySelector(".monitor.env-collapsed")) return;
        e.preventDefault();
        s.classList.add("dragging"); document.body.classList.add("resizing");
        function move(ev) {
          var r = p.getBoundingClientRect();
          if (vertical) {
            var w = Math.round(Math.min(Math.max(r.right - ev.clientX, 220), r.width * 0.7));
            p.style.gridTemplateColumns = "1fr 6px " + w + "px";
            try { localStorage.setItem(KEY_W, w); } catch (err) {}
          } else {
            var h = fit(p, ev.clientY - r.top);
            p.style.height = h + "px"; p.classList.add("sized");
            try { localStorage.setItem(KEY_H, h); } catch (err) {}
          }
        }
        function up() {
          document.removeEventListener("pointermove", move);
          document.removeEventListener("pointerup", up);
          s.classList.remove("dragging"); document.body.classList.remove("resizing");
          // the graphs follow by themselves: each canvas observes its box
        }
        document.addEventListener("pointermove", move);
        document.addEventListener("pointerup", up);
      });
    })();
    </script>
    <script>
    /* Clickable graph elements (those carrying a rule: reason nodes in the
       priority view, reason arrows in the inference view — data.premise)
       show a pointer cursor and a soft accent halo on hover. Hooks the
       cytoscape instances directly: no server round trip, no lag. */
    (function () {
      var HALO = {"overlay-color": "#2A7F84", "overlay-opacity": 0.14, "overlay-padding": 7};
      /* Default split, sized to the graph: after each layout of the live
         graph, give it the width it needs at natural size (the side panel
         keeps the rest, 280px .. 45% of the row). A width the operator
         dragged wins; double-clicking a divider returns to automatic. */
      /* Fitting never magnifies past natural reading size: on a big
         screen a small graph stays readable, centred, not blown up.
         (Manual zoom is unaffected.) */
      var FIT_MAX_ZOOM = 1.3;
      function capZoom(cy) {
        if (cy.elements().length && cy.zoom() > FIT_MAX_ZOOM) {
          cy.zoom(FIT_MAX_ZOOM); cy.center();
        }
      }
      function autoSize(cy) {
        var p = document.querySelector(".monitor .panels");
        if (!p || cy.elements().length === 0) return;
        try { if (localStorage.getItem("grace.sideWidth")) return; } catch (e) {}
        var bb = cy.elements().boundingBox();
        var avail = p.getBoundingClientRect().width;
        var need = bb.w + 96;  // natural size + breathing room
        var side = Math.round(Math.min(Math.max(avail - need - 6, 280), avail * 0.45));
        p.style.gridTemplateColumns = "1fr 6px " + side + "px";
      }
      document.addEventListener("click", function (e) {
        var b = e.target.closest && e.target.closest("#runs-expand");
        if (!b) return;
        var wrap = document.querySelector(".runswrap"); if (!wrap) return;
        var on = wrap.classList.toggle("expanded");
        b.textContent = on ? "Collapse table" : "Expand table";
      });
      document.addEventListener("dblclick", function (e) {
        if (e.target.closest && e.target.closest(".splitbtn")) return;
        var s = e.target.closest && e.target.closest(".vsplit, .hsplit");
        if (!s) return;
        var p = document.querySelector(".monitor .panels");
        try {
          localStorage.removeItem(s.classList.contains("vsplit") ? "grace.sideWidth" : "grace.panelsHeight");
        } catch (err) {}
        if (p && s.classList.contains("hsplit")) { p.style.height = ""; p.classList.remove("sized"); }
        var el = document.getElementById("graph");
        var cy = el && el._cyreg && el._cyreg.cy;
        if (cy) autoSize(cy);
      });
      function hook(id) {
        var el = document.getElementById(id);
        var cy = el && el._cyreg && el._cyreg.cy;
        if (!cy || cy.__graceHover) return;
        cy.__graceHover = true;
        // The canvas follows its box: whenever the box changes size (divider
        // drag, window resize, page switch), resize the canvas and refit the
        // graph — otherwise cytoscape keeps drawing on the old canvas size.
        if (window.ResizeObserver) {
          var pending = null;
          new ResizeObserver(function () {
            if (pending) cancelAnimationFrame(pending);
            pending = requestAnimationFrame(function () {
              pending = null;
              var box = cy.container().getBoundingClientRect();
              if (box.width > 0 && box.height > 0) { cy.resize(); cy.fit(undefined, 36); capZoom(cy); }
            });
          }).observe(cy.container());
        }
        cy.on("layoutstop", function () { capZoom(cy); });
        if (id === "graph") {
          cy.on("layoutstop", function () { autoSize(cy); });
          autoSize(cy);
        }
        cy.on("mouseover", "node[premise], edge[premise]", function (e) {
          e.target.style(HALO); cy.container().style.cursor = "pointer";
        });
        cy.on("mouseout", "node[premise], edge[premise]", function (e) {
          e.target.removeStyle("overlay-color overlay-opacity overlay-padding");
          cy.container().style.cursor = "";
        });
      }
      setInterval(function () { hook("graph"); hook("rev-graph"); }, 1000);
    })();
    </script>
  </body>
</html>"""
