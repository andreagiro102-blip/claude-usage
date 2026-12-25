"""The dashboard page: one HTML file with its CSS, script, charts and font inside.

The live server and `--snapshot` render the same page. Nothing is loaded from
the network, so the Inter font (SIL OFL 1.1) is embedded as a data URI.
"""

from __future__ import annotations

import base64
import json
from functools import lru_cache
from pathlib import Path

from . import __version__

_FONT_DIR = Path(__file__).resolve().parent / "fonts"
_FONTS = (
    ("Inter", "Inter.woff2", "400 700"),
)


@lru_cache(maxsize=1)
def _embedded_font_css() -> str:
    rules: list[str] = []
    for family, filename, weight in _FONTS:
        fpath = _FONT_DIR / filename
        if not fpath.exists():
            continue
        try:
            b64 = base64.b64encode(fpath.read_bytes()).decode("ascii")
        except OSError:
            continue
        rules.append(
            f"@font-face{{font-family:'{family}';font-weight:{weight};font-style:normal;"
            f"font-display:swap;src:url(data:font/woff2;base64,{b64}) format('woff2');}}"
        )
    return "\n".join(rules)


def render_dashboard_html(
    initial_data: dict | None = None,
    default_range: str = "7d",
    live_mode: bool = True,
) -> str:
    """Render the complete zero-dependency dashboard HTML."""
    embedded_json = "null"
    if initial_data is not None:
        embedded_json = json.dumps(initial_data, ensure_ascii=False).replace("</", "<\\/")

    html = _HTML_TEMPLATE
    html = html.replace("__FONT_FACES__", _embedded_font_css())
    html = html.replace("__VERSION__", __version__)
    html = html.replace("__DEFAULT_RANGE__", default_range)
    html = html.replace("__LIVE_MODE__", "true" if live_mode else "false")
    html = html.replace("__EMBEDDED_DATA__", embedded_json)
    return html


_HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Claude Usage</title>
<style>
__FONT_FACES__

/* Colour is kept for two jobs: the four token types, and the warning and
   critical states of the context gauge. Everything else is ink on paper. */
:root {
  color-scheme: light;
  --bg: #FFFFFF;
  --text: #15191C;
  --text-2: #505A62;
  --text-3: #69737B;
  --rule: #DDE1E4;
  --rule-strong: #15191C;
  --track: #E8EBED;
  --hover: #F3F5F6;
  --focus: #1467B3;
  --read: #A3BFD6;
  --write: #1F6CAD;
  --input: #15191C;
  --output: #2B8A5F;
  --warn: #A86200;
  --warn-zone: #F6DFB8;
  --crit: #C4281C;
  --crit-zone: #F5C9C4;
}
html[data-theme="dark"] {
  color-scheme: dark;
  --bg: #14171A;
  --text: #ECEFF1;
  --text-2: #AAB3BA;
  --text-3: #8A949C;
  --rule: #2C3237;
  --rule-strong: #ECEFF1;
  --track: #272D32;
  --hover: #1D2226;
  --focus: #7DBDF5;
  --read: #48677F;
  --write: #6DB3EE;
  --input: #ECEFF1;
  --output: #5DC093;
  --warn: #F0AE45;
  --warn-zone: #4A3A1C;
  --crit: #FF7B6E;
  --crit-zone: #552723;
}

*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
body {
  font: 14px/1.5 "Inter", -apple-system, "Segoe UI", Roboto, sans-serif;
  background: var(--bg);
  color: var(--text);
  -webkit-font-smoothing: antialiased;
}
.page { max-width: 1280px; margin: 0 auto; padding: 0 32px 48px; }
h1 { font-size: 15px; font-weight: 650; }
h2 { font-size: 20px; font-weight: 650; letter-spacing: -0.015em; line-height: 1.25; }
h3 { font-size: 15px; font-weight: 650; }
p, .quiet { color: var(--text-2); }
code { font: 0.92em ui-monospace, "Cascadia Code", Consolas, Menlo, monospace; color: var(--text); }
button, select, input { font: inherit; color: inherit; }
button { background: none; border: 0; cursor: pointer; }
:focus-visible { outline: 2px solid var(--focus); outline-offset: 2px; }

/* Header */
.top { display: flex; align-items: center; gap: 6px 24px; padding: 14px 0; flex-wrap: wrap; }
.top .state { color: var(--text-2); flex: 1; min-width: 0; }
.top .state button { text-decoration: underline; text-underline-offset: 3px; }
.top .state.lost { color: var(--crit); }
.actions { display: flex; gap: 18px; }
.actions button, .link { color: var(--text-2); padding: 4px 0; }
.actions button:hover, .link:hover { color: var(--text); text-decoration: underline; text-underline-offset: 3px; }

/* Cost comes first, with the rolling windows beside it */
.spend { display: grid; grid-template-columns: minmax(0, 1fr) 268px; gap: 48px; padding: 24px 0 40px; }
.context { border-top: 2px solid var(--rule-strong); padding: 22px 0 40px; }
.session-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px 24px; }
.session-head > div { min-width: 0; }
.session-head h2, .session-head p { overflow-wrap: anywhere; }
select, input {
  background: var(--bg);
  border: 1px solid var(--text-3);
  border-radius: 3px;
  padding: 6px 8px;
}
#convSelect { width: 250px; flex: none; }
.reading { display: flex; align-items: flex-end; gap: 24px; margin: 18px 0 14px; }
.reading .pct, .reading .amount { font-size: 104px; font-weight: 600; letter-spacing: -0.055em; line-height: 0.82; margin-left: -0.05em; }
.reading .left { font-size: 20px; font-weight: 600; line-height: 1.2; }
.warn { color: var(--warn); }
.crit { color: var(--crit); }

.gauge { position: relative; padding-top: 20px; }
.gauge-track { position: relative; height: 22px; background: var(--track); overflow: hidden; }
.gauge-track i { position: absolute; top: 0; bottom: 0; }
.gauge-fill { left: 0; background: var(--text); }
.gauge-fill.warn { background: var(--warn); }
.gauge-fill.crit { background: var(--crit); }
.gauge-mark { position: absolute; top: 0; height: 42px; font-size: 12px; line-height: 16px; color: var(--text-2); }
.gauge-mark.w { border-right: 1px solid var(--warn); padding-right: 5px; }
.gauge-mark.c { border-left: 1px solid var(--crit); padding-left: 5px; }
.gauge-scale { position: relative; height: 22px; font-size: 12px; color: var(--text-3); }
.gauge-scale span { position: absolute; top: 4px; transform: translateX(-50%); }
.gauge-scale span:first-child { transform: none; }
.gauge-scale span:last-child { transform: translateX(-100%); }

.chart-head { display: flex; justify-content: space-between; align-items: baseline; gap: 6px 20px; flex-wrap: wrap; margin-top: 26px; }
.chart { position: relative; margin-top: 8px; }
.chart svg { display: block; width: 100%; touch-action: pan-y; }
.chart text { font-size: 12px; fill: var(--text-3); }
.facts { display: flex; flex-wrap: wrap; gap: 4px 28px; margin-top: 12px; color: var(--text-2); }
.facts b { color: var(--text); font-weight: 600; }

.windows { border-left: 1px solid var(--rule); padding-left: 28px; }
.windows section + section { margin-top: 24px; }
.windows .big { font-size: 30px; font-weight: 600; letter-spacing: -0.03em; line-height: 1.25; }
.windows .big small { font-size: 14px; font-weight: 400; letter-spacing: 0; color: var(--text-2); }
.windows dl { display: grid; grid-template-columns: 1fr auto; gap: 2px 12px; margin-top: 6px; }
.windows dt { color: var(--text-2); }
.windows dd { text-align: right; }
.windows > p { margin-top: 24px; font-size: 13px; }
.windows .link { padding: 0; margin-top: 4px; text-decoration: underline; text-underline-offset: 3px; }

/* Switches: plain words, the current one underlined */
.switch { display: inline-flex; gap: 16px; }
.switch button { color: var(--text-2); padding: 3px 0; border-bottom: 2px solid transparent; }
.switch button:hover { color: var(--text); }
.switch button[aria-pressed="true"] { color: var(--text); font-weight: 600; border-color: var(--text); }

/* Everything below the range bar is scoped by it, so it stays in view */
.range-bar {
  position: sticky; top: 0; z-index: 5;
  background: var(--bg);
  border-top: 2px solid var(--rule-strong);
  border-bottom: 1px solid var(--rule);
  display: flex; align-items: center; justify-content: space-between; gap: 6px 24px; flex-wrap: wrap;
  padding: 10px 0;
}
.block { border-top: 1px solid var(--rule); padding: 22px 0 36px; }
.block > h3 { margin-bottom: 12px; }

.split { display: grid; grid-template-columns: 56px minmax(0, 1fr); gap: 6px 14px; align-items: center; margin-bottom: 16px; }
.stack { display: flex; height: 18px; background: var(--track); }
.stack i { height: 100%; }
.key { display: inline-block; width: 10px; height: 10px; margin-right: 9px; }
.legend { display: flex; flex-wrap: wrap; gap: 2px 20px; margin-top: 6px; font-size: 13px; color: var(--text-2); }
.legend .key { margin-right: 7px; }
.k-cache_read { background: var(--read); }
.k-cache_write { background: var(--write); }
.k-input { background: var(--input); }
.k-output { background: var(--output); }

td, dd { font-variant-numeric: tabular-nums; }
td:first-child { font-variant-numeric: normal; }
table { width: 100%; border-collapse: collapse; }
th { text-align: right; font-weight: 400; color: var(--text-3); font-size: 13px; padding: 4px 0 6px 18px; white-space: nowrap; }
td { text-align: right; padding: 7px 0 7px 18px; border-top: 1px solid var(--rule); white-space: nowrap; }
th:first-child, td:first-child { text-align: left; padding-left: 0; white-space: normal; overflow-wrap: anywhere; }
td.main { font-weight: 600; }
th.name, td.name { text-align: left; }
td.bar { width: 26%; }
td.bar i { display: block; height: 10px; min-width: 1px; background: var(--text-2); }
.cols { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0 44px; }
.cols td { border-top: 0; padding-top: 4px; padding-bottom: 4px; }
.hours { display: grid; grid-template-columns: repeat(24, 1fr); gap: 2px; align-items: end; height: 118px; border-bottom: 1px solid var(--text-3); }
.hours i { background: var(--text-2); }
.hours-scale { display: grid; grid-template-columns: repeat(4, 1fr); font-size: 12px; color: var(--text-3); margin: 4px 0 8px; }

.sessions { border-top: 2px solid var(--rule-strong); padding-top: 20px; }
.sessions-head { display: flex; justify-content: space-between; align-items: center; gap: 10px 24px; flex-wrap: wrap; margin-bottom: 10px; }
.sessions-head > div { display: flex; gap: 10px 24px; flex-wrap: wrap; align-items: center; }
#sessionSearch { width: 230px; }
#convTable tr[data-cid] { cursor: pointer; }
#convTable tr[data-cid]:hover { background: var(--hover); }
#convTable tr.selected td:first-child { box-shadow: -10px 0 0 var(--bg), -13px 0 0 var(--text); }
#convTable td button { font-weight: 600; text-align: left; overflow-wrap: anywhere; }
#convTable small { display: block; font-size: 13px; color: var(--text-2); }
.mini { display: inline-block; vertical-align: middle; width: 90px; height: 8px; margin-right: 10px; background: var(--track); text-align: left; }
.mini i { display: block; height: 100%; background: var(--text-2); }
.mini i.warn { background: var(--warn); }
.mini i.crit { background: var(--crit); }
.num { display: inline-block; min-width: 48px; }
#moreBtn { margin-top: 12px; }

footer { margin-top: 44px; border-top: 1px solid var(--rule); padding-top: 14px; color: var(--text-3); font-size: 13px; display: flex; justify-content: space-between; gap: 6px 24px; flex-wrap: wrap; }

#tooltip {
  position: fixed; z-index: 20; pointer-events: none; visibility: hidden;
  background: var(--text); color: var(--bg);
  padding: 9px 12px; font-size: 13px; min-width: 190px;
}
#tooltip b { display: block; font-weight: 600; margin-bottom: 3px; }
#tooltip div { display: flex; justify-content: space-between; gap: 20px; }

dialog { margin: auto; width: min(400px, calc(100vw - 32px)); background: var(--bg); color: var(--text); border: 1px solid var(--text-3); padding: 24px; }
dialog::backdrop { background: rgb(0 0 0 / 0.5); }
dialog label { display: flex; justify-content: space-between; align-items: center; gap: 16px; margin-top: 12px; }
dialog input { width: 90px; text-align: right; }
dialog .end { display: flex; justify-content: flex-end; gap: 20px; margin-top: 22px; }
dialog .save { background: var(--text); color: var(--bg); padding: 7px 14px; border-radius: 3px; }

@media (max-width: 1040px) {
  .spend { grid-template-columns: minmax(0, 1fr); gap: 28px; }
  .windows { border-left: 0; border-top: 1px solid var(--rule); padding: 20px 0 0; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0 32px; }
  .windows section + section { margin-top: 0; }
  .windows > p { grid-column: 1 / -1; margin-top: 16px; }
  .cols { grid-template-columns: minmax(0, 1fr); gap: 32px; }
}
@media (max-width: 680px) {
  .page { padding: 0 16px 32px; }
  .opt { display: none; }
  .top .state { order: 3; flex-basis: 100%; }
  .actions { margin-left: auto; }
  .session-head { flex-direction: column; }
  #convSelect, #sessionSearch { width: 100%; }
  .reading { gap: 14px; }
  .spend .reading { flex-direction: column; align-items: flex-start; }
  .reading .pct, .reading .amount { font-size: 68px; }
  .reading .left { font-size: 16px; }
  .windows { grid-template-columns: 1fr 1fr; gap: 20px; }
  .windows .big { font-size: 25px; }
  .windows dl { font-size: 13px; }
  .mini { display: none; }
  th, td { padding-left: 12px; }
  #convTable tr.selected td:first-child { box-shadow: -6px 0 0 var(--bg), -9px 0 0 var(--text); }
}
</style>
<script>
  // Set before first paint so the page does not flash the other theme.
  (() => {
    let t = null;
    try { t = localStorage.getItem("claude_usage_theme"); } catch (e) {}
    if (t !== "light" && t !== "dark") t = matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
    document.documentElement.dataset.theme = t;
  })();
</script>
</head>
<body>
<div class="page">
  <header class="top">
    <h1>Claude Usage</h1>
    <div class="state" id="state"><span id="stateText">Reading logs</span> <button id="pauseBtn" hidden>Pause</button></div>
    <div class="actions">
      <button id="refreshBtn" title="Shortcut: R">Refresh</button>
      <button id="themeBtn" title="Shortcut: T">Light</button>
      <button id="exportJsonBtn" title="Download the numbers on this page">JSON</button>
      <button id="openSettingsBtn">Settings</button>
    </div>
  </header>

  <main>
    <div class="scoped">
      <div class="range-bar">
        <h2>Cost</h2>
        <div class="switch" id="rangeBar" aria-label="Time range">
          <button data-v="5h">5 h</button>
          <button data-v="24h">24 h</button>
          <button data-v="7d">7 days</button>
          <button data-v="30d">30 days</button>
          <button data-v="all">All</button>
        </div>
      </div>

      <div class="spend">
        <section aria-label="Cost">
          <div class="reading">
            <div class="amount" id="costTotal"></div>
            <div><div class="left" id="costRange"></div><p id="costNote"></p></div>
          </div>
          <div class="chart-head">
            <h3 id="timelineTitle">Per day</h3>
            <div class="switch" id="timelineModeBar">
              <button data-v="cost">Cost</button>
              <button data-v="tokens">Tokens</button>
            </div>
          </div>
          <div class="legend"><span><i class="key k-output"></i>Output</span><span><i class="key k-input"></i>Input, not cached</span><span><i class="key k-cache_write"></i>Cache write</span><span><i class="key k-cache_read"></i>Cache read</span></div>
          <div class="chart" id="timelineChart"></div>
          <div class="facts" id="costFacts"></div>
          <p class="warn" id="unpriced" hidden></p>
        </section>
        <aside class="windows" id="windows" aria-label="Rolling usage and context"></aside>
      </div>

      <section class="block">
        <h3>What the tokens were, and what they cost</h3>
        <div id="typeSplit"></div>
        <table id="typeTable"></table>
      </section>

      <section class="block">
        <h3>Interactive and automated sessions</h3>
        <table id="startTable"></table>
      </section>

      <section class="block">
        <h3>Models</h3>
        <table id="modelTable"></table>
      </section>

      <div class="cols">
        <section class="block"><h3>Projects by cost</h3><table id="wsTable"></table></section>
        <section class="block"><h3>Tool calls</h3><table id="toolTable"></table></section>
        <section class="block"><h3>Time of day</h3><div id="hours"></div></section>
      </div>
    </div>

    <section class="context" id="context" aria-label="Context window">
      <div class="session-head">
        <div>
          <h2 id="ctxTitle">No sessions yet</h2>
          <p id="ctxMeta"></p>
        </div>
        <select id="convSelect" aria-label="Session shown"></select>
      </div>
      <div id="ctxBody">
        <div class="reading">
          <div class="pct" id="ctxPct"></div>
          <div><div class="left" id="ctxLeft"></div><p id="ctxUsed"></p></div>
        </div>
        <div class="gauge" id="gauge"></div>
        <div class="chart-head">
          <h3>Context at each step</h3>
          <div class="switch" id="ctxScaleBar">
            <button data-v="auto">Fit to data</button>
            <button data-v="full">Full window</button>
          </div>
        </div>
        <div class="chart" id="ctxChart"></div>
        <div class="facts" id="ctxFacts"></div>
      </div>
    </section>

    <section class="sessions">
      <div class="sessions-head">
        <h2>Recent sessions</h2>
        <div>
          <div class="switch" id="sessionFilterBar">
            <button data-v="all">All</button>
            <button data-v="live">Live</button>
            <button data-v="automated">Automated</button>
            <button data-v="compacted">Compacted</button>
          </div>
          <input type="search" id="sessionSearch" placeholder="Search sessions" aria-label="Search sessions">
        </div>
      </div>
      <table id="convTable"></table>
      <button class="link" id="moreBtn" hidden></button>
    </section>
  </main>

  <footer>
    <span>Version __VERSION__. Costs are estimates at API list prices, not your subscription bill.</span>
    <span>Keys: 1 to 5 range, T theme, R refresh, / search</span>
  </footer>
</div>

<div id="tooltip" role="presentation"></div>

<dialog id="settings" aria-labelledby="settingsTitle">
  <form method="dialog" id="settingsForm">
    <h2 id="settingsTitle">Settings</h2>
    <label>Warn when context reaches (%) <input id="inpWarn" type="number" min="1" max="100" step="any" required></label>
    <label>Critical when it reaches (%) <input id="inpCrit" type="number" min="1" max="100" step="any" required></label>
    <label>Refresh every (seconds) <input id="inpRefresh" type="number" min="2" max="3600" step="1" required></label>
    <div class="end">
      <button type="button" class="link" id="cancelBtn">Cancel</button>
      <button class="save">Save</button>
    </div>
  </form>
</dialog>

<script>
(() => {
  const LIVE_MODE = __LIVE_MODE__;
  const EMBEDDED_DATA = __EMBEDDED_DATA__;
  const RANGES = ["5h", "24h", "7d", "30d", "all"];
  const RANGE_WORDS = { "5h": "in the last 5 hours", "24h": "in the last 24 hours", "7d": "in the last 7 days", "30d": "in the last 30 days", all: "in all logs on this computer" };
  const SESSION_ROWS = 10;

  let currentRange = "__DEFAULT_RANGE__";
  let data = null;
  let pinnedId = null;          // null follows whichever session was active last
  let ctxScale = "auto";
  let timelineMode = "cost";
  let sessionFilter = "all";
  let sessionQuery = "";
  let showAllSessions = false;
  let autoRefresh = LIVE_MODE;
  let refreshTimer = null;
  let lost = false;

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const plural = (n, word) => `${Number(n).toLocaleString("en-US")} ${word}${n === 1 ? "" : "s"}`;
  const pct = (v) => `${Number(v).toFixed(1)}%`;

  function tok(n) {
    n = Number(n || 0);
    if (n >= 1e9) return (n / 1e9).toFixed(2) + "B";
    if (n >= 1e6) return (n / 1e6).toFixed(2) + "M";
    if (n >= 1e3) return (n / 1e3).toFixed(1) + "K";
    return String(Math.round(n));
  }
  function usd(v) {
    v = Number(v || 0);
    if (v > 0 && v < 0.01) return "<$0.01";
    const d = v >= 1000 ? 0 : 2;
    return "$" + v.toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
  }
  function dur(sec) {
    const d = Math.floor(sec / 86400), h = Math.floor((sec % 86400) / 3600), m = Math.floor((sec % 3600) / 60);
    if (d) return `${d}d ${h}h`;
    if (h) return `${h}h ${m}m`;
    return m ? `${m}m` : "under 1m";
  }
  function ago(iso) {
    if (!iso) return "";
    // A snapshot keeps the ages it had when it was written.
    const ref = LIVE_MODE ? Date.now() : new Date(data.meta.now).getTime();
    const s = Math.max(0, (ref - new Date(iso).getTime()) / 1000);
    return s < 60 ? "just now" : dur(s >= 86400 ? s - (s % 86400) : s).replace(" 0h", "") + " ago";
  }
  function level(p) {
    if (p >= data.config.context_critical_pct) return "crit";
    if (p >= data.config.context_warn_pct) return "warn";
    return "";
  }

  // Tooltip shared by the charts
  const tip = $("tooltip");
  function showTip(evt, title, rows) {
    tip.innerHTML = `<b>${esc(title)}</b>` + rows.map(([k, v]) => `<div><span>${esc(k)}</span><span>${esc(v)}</span></div>`).join("");
    const w = tip.offsetWidth, h = tip.offsetHeight, gap = 14;
    let x = evt.clientX + gap, y = evt.clientY + gap;
    if (x + w > innerWidth - 8) x = evt.clientX - w - gap;
    if (y + h > innerHeight - 8) y = evt.clientY - h - gap;
    tip.style.left = Math.max(8, x) + "px";
    tip.style.top = Math.max(8, y) + "px";
    tip.style.visibility = "visible";
  }
  const hideTip = () => { tip.style.visibility = "hidden"; };

  // A switch is a row of buttons with one pressed
  function bindSwitch(id, get, set) {
    const el = $(id);
    const sync = () => el.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.v === get())));
    el.addEventListener("click", (e) => {
      const b = e.target.closest("button");
      if (b) { set(b.dataset.v); sync(); }
    });
    sync();
    return sync;
  }
  const syncRange = bindSwitch("rangeBar", () => currentRange, (v) => { currentRange = v; load(); });
  bindSwitch("ctxScaleBar", () => ctxScale, (v) => { ctxScale = v; if (data) renderContext(); });
  bindSwitch("timelineModeBar", () => timelineMode, (v) => { timelineMode = v; if (data) renderTimeline(); });
  bindSwitch("sessionFilterBar", () => sessionFilter, (v) => { sessionFilter = v; if (data) renderSessions(); });

  // Theme
  function syncTheme() { $("themeBtn").textContent = document.documentElement.dataset.theme === "light" ? "Dark" : "Light"; }
  function toggleTheme() {
    const next = document.documentElement.dataset.theme === "light" ? "dark" : "light";
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem("claude_usage_theme", next); } catch (e) {}
    syncTheme();
  }
  syncTheme();
  $("themeBtn").addEventListener("click", toggleTheme);

  // Header state
  function renderState() {
    const at = new Date(data.meta.scanned_at);
    $("state").classList.toggle("lost", lost);
    $("stateText").textContent = !LIVE_MODE
      ? `Snapshot from ${at.toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short" })}`
      : lost ? `Server not answering. Last update ${at.toLocaleTimeString()}`
      : autoRefresh ? `Updated ${at.toLocaleTimeString()}, every ${data.config.refresh_seconds}s`
      : `Paused at ${at.toLocaleTimeString()}`;
    $("pauseBtn").hidden = !LIVE_MODE;
    $("pauseBtn").textContent = autoRefresh ? "Pause" : "Resume";
  }
  $("pauseBtn").addEventListener("click", () => {
    autoRefresh = !autoRefresh;
    if (autoRefresh) load();
    renderState();
    schedule();
  });
  $("refreshBtn").addEventListener("click", () => load());
  $("exportJsonBtn").addEventListener("click", () => {
    if (!data) return;
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
    a.download = `claude-usage-${currentRange}.json`;
    a.click();
    URL.revokeObjectURL(a.href);
  });

  // Context window
  function shownSession() {
    const list = data.conversations || [];
    if (pinnedId && !list.some((c) => c.id === pinnedId)) pinnedId = null;
    return list.find((c) => c.id === pinnedId) || list[0] || null;
  }
  function pin(id) {
    pinnedId = id || null;
    renderContext();
    renderWindows();
    renderSessions();
  }
  $("convSelect").addEventListener("change", (e) => { const id = e.target.value; e.target.blur(); pin(id); });

  function renderContext() {
    const c = shownSession();
    const sel = $("convSelect");
    $("ctxBody").hidden = sel.hidden = !c;
    if (!c) {
      document.title = "Claude Usage";
      $("ctxTitle").textContent = "No sessions yet";
      $("ctxMeta").textContent = "Start Claude Code and this page will pick up its logs.";
      return;
    }
    // Rebuilding the list would close it under the reader's cursor.
    if (document.activeElement !== sel) {
      sel.innerHTML = `<option value="">Follow the latest session</option>` + data.conversations.map((s) =>
        `<option value="${esc(s.id)}">${pct(s.current_pct)}  ${esc(s.title.slice(0, 48))}</option>`).join("");
      sel.value = pinnedId || "";
    }

    const lv = level(c.current_pct);
    document.title = `${Math.floor(c.current_pct)}% context - Claude Usage`;
    $("ctxTitle").textContent = c.title;
    $("ctxMeta").textContent = [c.workspace, c.git_branch, c.model_label, c.is_live ? "live, " + ago(c.last_activity) : ago(c.last_activity)].filter(Boolean).join(" · ");
    $("ctxPct").textContent = pct(c.current_pct);
    $("ctxPct").className = "pct " + lv;
    $("ctxLeft").textContent = `${tok(c.headroom_tokens)} tokens left`;
    $("ctxUsed").textContent = `${tok(c.current_context)} of ${tok(c.context_limit)} in use`;

    const w = Math.min(100, data.config.context_warn_pct), k = Math.min(100, data.config.context_critical_pct);
    $("gauge").innerHTML = `
      <div class="gauge-track">
        <i style="left:${w}%;right:0;background:var(--warn-zone)"></i>
        <i style="left:${k}%;right:0;background:var(--crit-zone)"></i>
        <i class="gauge-fill ${lv}" style="width:${c.current_pct}%"></i>
      </div>
      <span class="gauge-mark w" style="right:${100 - w}%" title="Warning level">${w}%</span>
      <span class="gauge-mark c" style="left:${k}%" title="Critical level">${k < 94 ? k + "%" : ""}</span>
      <div class="gauge-scale">${[0, 0.25, 0.5, 0.75, 1].map((f) => `<span style="left:${f * 100}%">${axisTok(c.context_limit * f)}</span>`).join("")}</div>`;

    drawContextChart(c);

    const fact = (b, rest) => `<span><b>${esc(b)}</b> ${esc(rest)}</span>`;
    $("ctxFacts").innerHTML = [
      fact(usd(c.cost), "so far"),
      fact(tok(c.peak_context), "at its fullest"),
      fact(c.compactions, c.compactions === 1 ? "compaction" : "compactions"),
      fact(pct(c.cache_hit_rate), "of input from cache"),
      fact(c.tool_calls.toLocaleString("en-US"), "tool calls"),
      c.subagent_steps ? fact(c.subagent_steps, `subagent steps (${usd(c.subagent_cost)}), not in the chart`) : "",
    ].join("");
  }

  function gridLines(max, n, W, L, R, T, H, fmt) {
    let out = "";
    for (let g = 0; g <= n; g++) {
      const y = T + H - (g / n) * H;
      out += `<line x1="${L}" x2="${W - R}" y1="${y}" y2="${y}" stroke="var(${g ? "--rule" : "--text-3"})"/>`;
      out += `<text x="${L - 8}" y="${y + 4}" text-anchor="end">${fmt(max * g / n)}</text>`;
    }
    return out;
  }
  // Round an axis up so its labels are numbers a person would pick.
  function niceMax(v, n) {
    const raw = v / n, mag = 10 ** Math.floor(Math.log10(raw));
    return n * mag * [1, 1.5, 2, 2.5, 3, 4, 5, 7.5, 10].find((m) => m * mag >= raw - 1e-9);
  }
  const axisTok = (v) => v >= 1e6 ? +(v / 1e6).toFixed(2) + "M" : v >= 1e3 ? +(v / 1e3).toFixed(1) + "K" : String(Math.round(v));
  const axisUsd = (v) => "$" + +v.toFixed(2);

  function drawContextChart(c) {
    const box = $("ctxChart"), pts = c.series || [];
    const W = Math.max(260, box.clientWidth), H = 210, L = 50, R = 8, T = 24, B = 24;
    const pw = W - L - R, ph = H - T - B;
    const max = ctxScale === "full" ? c.context_limit : Math.min(c.context_limit, niceMax(Math.max(20000, c.peak_context), 4));
    const first = pts[0].step, span = Math.max(1, pts[pts.length - 1].step - first);
    const X = (p) => L + ((p.step - first) / span) * pw;
    const Y = (v) => T + ph - Math.min(1, v / max) * ph;
    const line = pts.map((p, i) => `${i ? "L" : "M"}${X(p).toFixed(1)},${Y(p.context_tokens).toFixed(1)}`).join("");

    let marks = "", lastLabel = -1e9;
    pts.filter((p) => p.is_checkpoint).forEach((p) => {
      const x = X(p);
      marks += `<line x1="${x}" x2="${x}" y1="${T - 6}" y2="${T + ph}" stroke="var(--text-3)" stroke-dasharray="2 3"/>`;
      if (x - lastLabel > 122) {
        marks += `<text x="${Math.min(W - 56, Math.max(L + 48, x))}" y="${T - 11}" text-anchor="middle">${p.compact_trigger === "manual" ? "compacted by you" : "auto-compacted"}</text>`;
        lastLabel = x;
      }
    });
    [["warn", data.config.context_warn_pct], ["crit", data.config.context_critical_pct]].forEach(([name, v]) => {
      const at = c.context_limit * v / 100;
      if (at <= max) marks += `<line x1="${L}" x2="${W - R}" y1="${Y(at)}" y2="${Y(at)}" stroke="var(--${name})"/>`;
    });
    const last = pts[pts.length - 1];
    box.innerHTML = `<svg height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="Context size over ${plural(c.main_steps, "step")}">
      ${gridLines(max, 4, W, L, R, T, ph, axisTok)}
      ${marks}
      <path d="${line}L${X(last).toFixed(1)},${T + ph}L${X(pts[0]).toFixed(1)},${T + ph}Z" fill="var(--text)" fill-opacity="0.07"/>
      <path d="${line}" fill="none" stroke="var(--text)" stroke-width="2" stroke-linejoin="round"/>
      <circle cx="${X(last)}" cy="${Y(last.context_tokens)}" r="4" fill="var(--text)"/>
      <line class="guide" y1="${T}" y2="${T + ph}" stroke="var(--text-2)" visibility="hidden"/>
      <text x="${L}" y="${H - 6}">step ${first}</text>
      ${pts.length > 1 ? `<text x="${W - R}" y="${H - 6}" text-anchor="end">step ${last.step}</text>` : ""}
    </svg>`;
    const svg = box.firstElementChild, guide = svg.querySelector(".guide");
    svg.addEventListener("pointermove", (e) => {
      const mx = e.clientX - svg.getBoundingClientRect().left;
      const p = pts.reduce((a, b) => Math.abs(X(b) - mx) < Math.abs(X(a) - mx) ? b : a);
      guide.setAttribute("x1", X(p)); guide.setAttribute("x2", X(p)); guide.setAttribute("visibility", "visible");
      const rows = [["Context", `${tok(p.context_tokens)} (${pct(p.pct)})`], ["Cache read", tok(p.cache_read_tokens)], ["Cache write", tok(p.cache_write_tokens)], ["Input", tok(p.input_tokens)], ["Output", tok(p.output_tokens)]];
      if (p.thinking_tokens) rows.push(["of it thinking", tok(p.thinking_tokens)]);
      if (p.is_checkpoint) rows.push(["Compacted", tok(p.compact_pre) + (p.compact_post ? " to " + tok(p.compact_post) : "")]);
      if (p.model !== c.model) rows.push(["Model", p.model]);
      showTip(e, `Step ${p.step}, ${new Date(p.ts).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}`, rows);
    });
    svg.addEventListener("pointerleave", () => { guide.setAttribute("visibility", "hidden"); hideTip(); });
  }

  // Rolling windows
  function renderWindows() {
    const f = data.windows.five_hour, w = data.windows.weekly;
    const block = (name, x, rate) => `<section>
      <h3>${name}</h3>
      <div class="big">${usd(x.cost)}</div>
      <dl>
        <dt>Tokens</dt><dd>${tok(x.tokens_used)}</dd>
        <dt>${rate[0]}</dt><dd>${rate[1]}</dd>
        <dt>Sessions</dt><dd>${x.sessions}</dd>
        ${x.steps ? `<dt>Oldest drops out in</dt><dd>${dur(x.oldest_drops_in_seconds)}</dd>` : ""}
      </dl></section>`;
    const c = shownSession();
    const focused = document.activeElement?.id === "toContext";
    $("windows").innerHTML =
      block("Last 5 hours", f, ["Tokens a minute", tok(f.burn_tok_per_min)]) +
      block("Last 7 days", w, ["Tokens a day", tok(w.avg_tok_per_day)]) +
      (c ? `<section>
        <h3>Context now</h3>
        <div class="big ${level(c.current_pct)}">${pct(c.current_pct)} <small>${tok(c.headroom_tokens)} left</small></div>
        <button class="link" id="toContext">See the session</button></section>` : "") +
      `<p>Your plan's remaining quota is not in the logs. Run <code>/usage</code> in Claude Code to see it.</p>`;
    if (focused) $("toContext")?.focus({ preventScroll: true });
  }
  const showContext = () => $("context").scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  $("windows").addEventListener("click", (e) => { if (e.target.id === "toContext") showContext(); });

  // Range totals
  function renderSpend() {
    const s = data.summary;
    const fact = (b, rest) => `<span><b>${esc(b)}</b> ${esc(rest)}</span>`;
    $("costTotal").textContent = usd(s.total_cost);
    $("costRange").textContent = RANGE_WORDS[data.meta.range];
    $("costNote").textContent = `at API list prices, ${usd(s.uncached_equivalent_cost)} without prompt caching`;
    $("costFacts").innerHTML = [
      fact(usd(s.cache_savings), "saved by caching"),
      fact(tok(s.total_tokens), "tokens"),
      fact(s.range_steps.toLocaleString("en-US"), s.range_steps === 1 ? "step" : "steps"),
      fact(s.range_sessions.toLocaleString("en-US"), s.range_sessions === 1 ? "session" : "sessions"),
    ].join("");
    const odd = data.meta.unpriced_models;
    $("unpriced").hidden = !odd.length;
    $("unpriced").textContent = `No price known for ${odd.join(", ")}, so its cost is missing here.`;
  }

  function renderTimeline() {
    const rows = data.timeline || [], box = $("timelineChart"), cost = timelineMode === "cost";
    $("timelineTitle").textContent = ["5h", "24h"].includes(data.meta.range) ? "Per hour" : "Per day";
    if (!rows.length) { box.innerHTML = `<p>Nothing in this range.</p>`; return; }
    const W = Math.max(260, box.clientWidth), H = 290, L = 50, R = 0, T = 10, B = 24;
    const pw = W - L - R, ph = H - T - B, slot = pw / rows.length, bw = Math.max(1, Math.min(54, slot * 0.72));
    const max = niceMax(Math.max(cost ? 0.04 : 1000, ...rows.map((r) => cost ? r.cost : r.total_tokens)), 4);
    const every = Math.ceil(rows.length / Math.max(2, Math.floor(pw / 62)));
    let bars = "";
    rows.forEach((r, i) => {
      const cx = L + slot * (i + 0.5);
      let y = T + ph;
      const parts = ["cache_read", "cache_write", "input", "output"].map((k) => [r[k + (cost ? "_cost" : "_tokens")], k.replace("cache_", "")]);
      parts.forEach(([v, col]) => {
        const h = v / max * ph;
        y -= h;
        if (h > 0.2) bars += `<rect x="${(cx - bw / 2).toFixed(1)}" y="${y.toFixed(1)}" width="${bw.toFixed(1)}" height="${h.toFixed(1)}" fill="var(--${col})"/>`;
      });
      if ((rows.length - 1 - i) % every === 0) bars += `<text x="${Math.min(cx, W - 20)}" y="${H - 6}" text-anchor="middle">${esc(r.label)}</text>`;
    });
    box.innerHTML = `<svg height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="${cost ? "Cost" : "Tokens"} over time">
      <rect class="band" y="${T}" height="${ph}" width="${slot}" fill="var(--hover)" visibility="hidden"/>
      ${gridLines(max, 4, W, L, R, T, ph, cost ? axisUsd : axisTok)}${bars}</svg>`;
    const svg = box.firstElementChild, band = svg.querySelector(".band");
    svg.addEventListener("pointermove", (e) => {
      const i = Math.max(0, Math.min(rows.length - 1, Math.floor((e.clientX - svg.getBoundingClientRect().left - L) / slot)));
      const r = rows[i];
      band.setAttribute("x", L + i * slot); band.setAttribute("visibility", "visible");
      showTip(e, r.label, [["Cost", usd(r.cost)], ["Tokens", tok(r.total_tokens)], ["Cache read", tok(r.cache_read_tokens)], ["Cache write", tok(r.cache_write_tokens)], ["Input", tok(r.input_tokens)], ["Output", tok(r.output_tokens)], ["Steps", r.steps.toLocaleString("en-US")]]);
    });
    svg.addEventListener("pointerleave", () => { band.setAttribute("visibility", "hidden"); hideTip(); });
  }

  // Tokens and cost on two bars of the same length: the mismatch is the point
  function renderTypes() {
    const types = data.token_types || [], s = data.summary;
    const stack = (key) => `<div class="stack">${types.map((t) => `<i class="k-${t.type}" style="width:${t[key]}%"></i>`).join("")}</div>`;
    $("typeSplit").innerHTML = `<div class="split"><span>Tokens</span>${stack("token_share")}<span>Cost</span>${stack("cost_share")}</div>`;
    const names = { cache_read: "Cache read", cache_write: "Cache write", input: "Input, not cached", output: "Output" };
    const share = (part, whole) => whole ? Math.round(part / whole * 100) : 0;
    const notes = {
      cache_write: s.cache_write_tokens ? `${share(s.cache_write_1h_tokens, s.cache_write_tokens)}% kept for 1 hour, the rest for 5 minutes` : "",
      output: s.thinking_tokens ? `${share(s.thinking_tokens, s.output_tokens)}% was thinking` : "",
    };
    $("typeTable").innerHTML = `<thead><tr><th>Type</th><th class="opt">Tokens</th><th>Share of tokens</th><th class="opt">Cost</th><th>Share of cost</th><th class="opt">Per million</th></tr></thead><tbody>` +
      types.map((t) => `<tr><td><span class="key k-${t.type}"></span>${names[t.type]}${notes[t.type] ? ` <span class="quiet opt">${notes[t.type]}</span>` : ""}</td>
        <td class="opt">${tok(t.tokens)}</td><td>${pct(t.token_share)}</td><td class="opt">${usd(t.cost)}</td><td class="main">${pct(t.cost_share)}</td><td class="opt">${usd(t.effective_per_1m)}</td></tr>`).join("") + `</tbody>`;
  }

  function renderStarts() {
    const rows = data.session_starts || [];
    const top = Math.max(1e-9, ...rows.map((r) => r.cost));
    const names = {
      interactive: ["Interactive", "terminal, editor or desktop app"],
      automated: ["Automated", "claude -p, Agent SDK or GitHub Action"],
      unknown: ["Not recorded", "logs without this field"],
    };
    $("startTable").innerHTML = `<thead><tr><th>Started as</th><th>Cost</th><th></th><th>Share of cost</th><th class="opt">Tokens</th><th class="opt">Sessions</th><th class="opt">Steps</th></tr></thead><tbody>` +
      rows.map((r) => `<tr><td>${names[r.kind][0]} <span class="quiet opt">${names[r.kind][1]}</span></td><td class="main">${usd(r.cost)}</td>
        <td class="bar"><i style="width:${r.cost / top * 100}%"></i></td><td>${pct(r.cost_share)}</td>
        <td class="opt">${tok(r.total_tokens)}</td><td class="opt">${r.sessions.toLocaleString("en-US")}</td><td class="opt">${r.steps.toLocaleString("en-US")}</td></tr>`).join("") + `</tbody>`;
  }

  function renderModels() {
    const rows = data.models || [];
    const top = Math.max(1e-9, ...rows.map((m) => m.total_cost));
    $("modelTable").innerHTML = !rows.length ? `<tbody><tr><td class="quiet">Nothing in this range.</td></tr></tbody>` :
      `<thead><tr><th>Model</th><th>Cost</th><th></th><th>Tokens</th><th class="opt">Cache read</th><th class="opt">Cache write</th><th class="opt">Input</th><th class="opt">Output</th><th class="opt">From cache</th><th class="opt">Steps</th></tr></thead><tbody>` +
      rows.map((m) => `<tr><td title="${esc(m.id)}">${esc(m.label)}</td><td class="main">${m.priced ? usd(m.total_cost) : "no price"}</td>
        <td class="bar"><i style="width:${m.total_cost / top * 100}%"></i></td><td>${tok(m.total_tokens)}</td>
        <td class="opt">${tok(m.cache_read_tokens)}</td><td class="opt">${tok(m.cache_write_tokens)}</td><td class="opt">${tok(m.input_tokens)}</td><td class="opt">${tok(m.output_tokens)}</td>
        <td class="opt">${pct(m.cache_hit_rate)}</td><td class="opt">${m.steps.toLocaleString("en-US")}</td></tr>`).join("") + `</tbody>`;
  }

  function renderLists() {
    const list = (id, rows, val, text) => {
      const top = Math.max(1e-9, ...rows.map(val));
      $(id).innerHTML = `<tbody>` + (rows.map((r) => `<tr><td title="${esc(r.raw_name || r.name)}">${esc(r.name)}</td><td class="bar"><i style="width:${val(r) / top * 100}%"></i></td><td>${text(r)}</td></tr>`).join("")
        || `<tr><td class="quiet">Nothing in this range.</td></tr>`) + `</tbody>`;
    };
    list("wsTable", (data.workspaces || []).slice(0, 10), (w) => w.cost, (w) => usd(w.cost));
    list("toolTable", (data.tools || []).slice(0, 10), (t) => t.calls, (t) => t.calls.toLocaleString("en-US"));

    const hrs = data.hourly_rhythm || [];
    const top = Math.max(1, ...hrs.map((h) => h.steps));
    const peak = hrs.reduce((a, b) => b.steps > a.steps ? b : a, { hour: 0, steps: 0 });
    const hh = (h) => String(h).padStart(2, "0") + ":00";
    $("hours").innerHTML = `<div class="hours">${hrs.map((h) => `<i style="height:${h.steps / top * 100}%" title="${hh(h.hour)}, ${plural(h.steps, "step")}, ${usd(h.cost)}"></i>`).join("")}</div>
      <div class="hours-scale"><span>00</span><span>06</span><span>12</span><span>18</span></div>
      <p>${peak.steps ? `Busiest hour starts at ${hh(peak.hour)}, with ${plural(peak.steps, "step")}.` : "Nothing in this range."}</p>`;
  }

  function renderSessions() {
    const shown = shownSession();
    const rows = (data.conversations || []).filter((c) =>
      (sessionFilter !== "live" || c.is_live) && (sessionFilter !== "automated" || c.started === "automated") && (sessionFilter !== "compacted" || c.compactions > 0) &&
      (!sessionQuery || [c.title, c.workspace, c.model_label, c.git_branch].some((v) => (v || "").toLowerCase().includes(sessionQuery))));
    const visible = showAllSessions ? rows : rows.slice(0, SESSION_ROWS);
    const focused = document.activeElement?.closest?.("#convTable tr")?.dataset.cid;
    $("convTable").innerHTML = !rows.length ? `<tbody><tr><td class="quiet">No sessions match.</td></tr></tbody>` :
      `<thead><tr><th>Session</th><th class="opt name">Model</th><th>Context</th><th class="opt">Compactions</th><th class="opt">Tool calls</th><th>Cost</th></tr></thead><tbody>` +
      visible.map((c) => {
        const lv = level(c.current_pct);
        return `<tr data-cid="${esc(c.id)}" class="${c === shown ? "selected" : ""}">
          <td><button>${esc(c.title)}</button><small>${esc(c.workspace)}${c.git_branch ? `<span class="opt"> · ${esc(c.git_branch)}</span>` : ""} · ${c.started === "automated" ? "automated · " : ""}${c.is_live ? "live, " : ""}${ago(c.last_activity)}</small></td>
          <td class="opt name">${esc(c.model_label)}</td>
          <td><span class="mini"><i class="${lv}" style="width:${c.current_pct}%"></i></span><span class="num ${lv}">${pct(c.current_pct)}</span></td>
          <td class="opt">${c.compactions}</td><td class="opt">${c.tool_calls.toLocaleString("en-US")}</td><td class="main">${usd(c.cost)}</td></tr>`;
      }).join("") + `</tbody>`;
    if (focused) $("convTable").querySelector(`tr[data-cid="${CSS.escape(focused)}"] button`)?.focus({ preventScroll: true });
    $("moreBtn").hidden = rows.length <= SESSION_ROWS;
    $("moreBtn").textContent = showAllSessions ? "Show fewer" : `Show all ${rows.length}`;
  }
  $("convTable").addEventListener("click", (e) => {
    const row = e.target.closest("tr[data-cid]");
    if (!row) return;
    pin(row.dataset.cid);
    showContext();
  });
  $("moreBtn").addEventListener("click", () => { showAllSessions = !showAllSessions; renderSessions(); });
  $("sessionSearch").addEventListener("input", (e) => { sessionQuery = e.target.value.trim().toLowerCase(); if (data) renderSessions(); });

  // Settings
  $("openSettingsBtn").addEventListener("click", () => {
    if (!data) return;
    $("inpWarn").value = data.config.context_warn_pct;
    $("inpCrit").value = data.config.context_critical_pct;
    $("inpRefresh").value = data.config.refresh_seconds;
    $("settings").showModal();
  });
  $("cancelBtn").addEventListener("click", () => $("settings").close());
  $("settingsForm").addEventListener("submit", async () => {
    const cfg = { context_warn_pct: Number($("inpWarn").value), context_critical_pct: Number($("inpCrit").value), refresh_seconds: Number($("inpRefresh").value) };
    if (LIVE_MODE) {
      try {
        await fetch("/api/config", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(cfg) });
      } catch (e) { /* load() below reports a server that is gone */ }
      await load();
      schedule();
    } else {
      Object.values(EMBEDDED_DATA).forEach((d) => Object.assign(d.config, cfg));
      renderAll();
    }
  });

  document.addEventListener("keydown", (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey || $("settings").open) return;
    const search = $("sessionSearch");
    if (e.key === "Escape" && document.activeElement === search) {
      search.value = sessionQuery = "";
      search.blur();
      if (data) renderSessions();
    }
    if (["INPUT", "SELECT"].includes(e.target.tagName)) return;
    if (e.key >= "1" && e.key <= "5") { currentRange = RANGES[e.key - 1]; syncRange(); load(); }
    else if (e.key.toLowerCase() === "t") toggleTheme();
    else if (e.key.toLowerCase() === "r") load();
    else if (e.key === "/") { e.preventDefault(); search.focus(); }
  });

  function renderAll() {
    renderState();
    renderSpend();
    renderTimeline();
    renderWindows();
    renderTypes();
    renderStarts();
    renderModels();
    renderLists();
    renderContext();
    renderSessions();
  }

  async function load() {
    if (!LIVE_MODE) {
      data = EMBEDDED_DATA[currentRange] || Object.values(EMBEDDED_DATA)[0];
      renderAll();
      return;
    }
    const asked = currentRange;
    try {
      const res = await fetch(`/api/data?range=${asked}`, { cache: "no-store" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const next = await res.json();
      if (asked !== currentRange) return;   // a newer request is on its way
      data = next;
      lost = false;
      renderAll();
    } catch (err) {
      console.error("Claude Usage:", err);
      lost = true;
      if (data) renderState();
      else { $("state").classList.add("lost"); $("stateText").textContent = "Server not answering"; }
    }
  }
  function schedule() {
    clearInterval(refreshTimer);
    if (autoRefresh) refreshTimer = setInterval(load, Math.max(2, data?.config.refresh_seconds || 5) * 1000);
  }

  let raf = null;
  addEventListener("resize", () => {
    if (!data) return;
    cancelAnimationFrame(raf);
    raf = requestAnimationFrame(() => { renderTimeline(); renderContext(); });
  });

  load().then(schedule);
})();
</script>
</body>
</html>
"""
