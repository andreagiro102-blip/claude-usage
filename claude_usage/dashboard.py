"""Self-contained interactive HTML/CSS/JS/SVG dashboard for Claude Usage.

Zero external network requests: embeds SIL OFL 1.1 subsetted WOFF2 fonts
(Fraunces, Inter, JetBrains Mono) directly via data URIs so both live server
and offline `--snapshot` exports render identically everywhere.
"""

from __future__ import annotations

import base64
import json
from functools import lru_cache
from pathlib import Path

from . import __version__

_FONT_DIR = Path(__file__).resolve().parent / "fonts"
_FONTS = (
    ("Fraunces", "Fraunces-600.woff2", "600"),
    ("Inter", "Inter.woff2", "400 700"),
    ("JetBrains Mono", "JetBrainsMono-500.woff2", "400 700"),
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
<html lang="en" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Claude Usage — Context Window, Rolling Activity &amp; API Cost Telemetry</title>
<style>
__FONT_FACES__

:root {
  /* Obsidian Studio (Warm Editorial Dark Theme) */
  --bg: #11100E;
  --bg-glow-1: rgba(223, 122, 87, 0.10);
  --bg-glow-2: rgba(46, 184, 166, 0.06);
  --bg-elev: #1B1916;
  --card: #191714;
  --card-2: #211E1A;
  --card-hover: #24211C;
  --well: #141210;
  --border: rgba(245, 236, 224, 0.085);
  --border-strong: rgba(245, 236, 224, 0.16);
  --inner-sheen: rgba(255, 248, 236, 0.045);

  --text: #F5F1EB;
  --text-2: #ABA296;
  --text-3: #756D63;

  /* Brand & Semantic Telemetry Palette */
  --accent: #DF7A57;
  --accent-strong: #E98B6A;
  --accent-soft: rgba(223, 122, 87, 0.15);
  --accent-border: rgba(223, 122, 87, 0.32);

  --teal: #2EB8A6;
  --teal-soft: rgba(46, 184, 166, 0.14);
  --terra: #DF7A57;
  --terra-soft: rgba(223, 122, 87, 0.15);
  --indigo: #7B89E6;
  --indigo-soft: rgba(123, 137, 230, 0.15);
  --gold: #E8B04A;
  --gold-soft: rgba(232, 176, 74, 0.15);

  --emerald: #34D399;
  --emerald-soft: rgba(52, 211, 153, 0.14);
  --amber: #F59E0B;
  --amber-soft: rgba(245, 158, 11, 0.15);
  --rose: #F4646A;
  --rose-soft: rgba(244, 100, 106, 0.15);
  --plum: #B794F4;
  --plum-soft: rgba(183, 148, 244, 0.15);

  --shadow-card: 0 1px 0 var(--inner-sheen) inset, 0 14px 36px rgba(0, 0, 0, 0.38);
  --shadow-hover: 0 1px 0 rgba(255, 248, 236, 0.07) inset, 0 18px 42px rgba(0, 0, 0, 0.48);
  --shadow-tip: 0 18px 44px rgba(0, 0, 0, 0.56);
  --radius: 16px;
  --radius-sm: 10px;
  --font-serif: "Fraunces", Georgia, "Times New Roman", serif;
  --font-sans: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  --font-mono: "JetBrains Mono", "Cascadia Code", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}

html[data-theme="light"] {
  /* Warm Parchment (Anthropic Editorial Light Theme) */
  --bg: #F7F4EE;
  --bg-glow-1: rgba(201, 95, 59, 0.075);
  --bg-glow-2: rgba(13, 148, 136, 0.05);
  --bg-elev: #FFFFFF;
  --card: #FFFFFF;
  --card-2: #FBF9F5;
  --card-hover: #F5F1E9;
  --well: #F4F0E8;
  --border: rgba(38, 31, 22, 0.09);
  --border-strong: rgba(38, 31, 22, 0.18);
  --inner-sheen: rgba(255, 255, 255, 0.8);

  --text: #1B1814;
  --text-2: #5D544A;
  --text-3: #8A7F73;

  --accent: #C75D3A;
  --accent-strong: #B14D2C;
  --accent-soft: rgba(199, 93, 58, 0.11);
  --accent-border: rgba(199, 93, 58, 0.28);

  --teal: #0D9488;
  --teal-soft: rgba(13, 148, 136, 0.11);
  --terra: #C75D3A;
  --terra-soft: rgba(199, 93, 58, 0.11);
  --indigo: #5563C8;
  --indigo-soft: rgba(85, 99, 200, 0.11);
  --gold: #C2820A;
  --gold-soft: rgba(194, 130, 10, 0.12);

  --emerald: #059669;
  --emerald-soft: rgba(5, 150, 105, 0.11);
  --amber: #D97706;
  --amber-soft: rgba(217, 119, 6, 0.12);
  --rose: #DC2626;
  --rose-soft: rgba(220, 38, 38, 0.10);
  --plum: #7C3AED;
  --plum-soft: rgba(124, 58, 237, 0.10);

  --shadow-card: 0 1px 2px rgba(28, 22, 16, 0.04), 0 10px 28px rgba(28, 22, 16, 0.045);
  --shadow-hover: 0 2px 6px rgba(28, 22, 16, 0.06), 0 14px 32px rgba(28, 22, 16, 0.075);
  --shadow-tip: 0 16px 38px rgba(28, 22, 16, 0.16);
}

*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

html { scroll-behavior: smooth; }

body {
  font-family: var(--font-sans);
  background-color: var(--bg);
  background-image:
    radial-gradient(900px 460px at 8% -6%, var(--bg-glow-1), transparent 65%),
    radial-gradient(760px 420px at 92% -8%, var(--bg-glow-2), transparent 65%);
  background-attachment: fixed;
  color: var(--text);
  line-height: 1.48;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  min-height: 100vh;
}

.serif { font-family: var(--font-serif); font-weight: 600; letter-spacing: -0.025em; }
.mono { font-family: var(--font-mono); font-variant-numeric: tabular-nums; }
.num { font-variant-numeric: tabular-nums; }
code {
  font-family: var(--font-mono);
  font-size: 0.9em;
  padding: 1px 5px;
  border-radius: 5px;
  background: var(--well);
  border: 1px solid var(--border);
  color: var(--text);
}

/* Sticky Command Bar */
.topbar {
  position: sticky;
  top: 0;
  z-index: 40;
  backdrop-filter: blur(18px) saturate(140%);
  -webkit-backdrop-filter: blur(18px) saturate(140%);
  background: color-mix(in srgb, var(--bg) 80%, transparent);
  border-bottom: 1px solid var(--border);
}
.topbar-inner {
  max-width: 1400px;
  margin: 0 auto;
  padding: 12px 28px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}
.brand {
  display: flex;
  align-items: center;
  gap: 12px;
}
.brand-mark {
  width: 36px;
  height: 36px;
  border-radius: 11px;
  background: linear-gradient(140deg, #E48562 0%, #C65B38 100%);
  display: grid;
  place-items: center;
  box-shadow: 0 6px 18px rgba(223, 122, 87, 0.34), inset 0 1px 0 rgba(255, 255, 255, 0.28);
  flex-shrink: 0;
}
.brand-title-row {
  display: flex;
  align-items: baseline;
  gap: 8px;
}
.brand-title {
  font-family: var(--font-serif);
  font-size: 18px;
  font-weight: 600;
  letter-spacing: -0.02em;
  line-height: 1.1;
}
.brand-tag {
  font-family: var(--font-mono);
  font-size: 10px;
  color: var(--text-3);
  letter-spacing: 0.04em;
}
.brand-sub {
  font-size: 11.5px;
  color: var(--text-3);
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 2px;
}

.live-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 2px 8px;
  border-radius: 999px;
  font-family: var(--font-mono);
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0.04em;
  background: var(--emerald-soft);
  color: var(--emerald);
  border: 1px solid color-mix(in srgb, var(--emerald) 30%, transparent);
  cursor: pointer;
  user-select: none;
  transition: transform 0.12s ease, opacity 0.15s ease;
}
.live-pill:hover { opacity: 0.9; }
.live-pill:active { transform: scale(0.97); }
.live-pill.paused {
  background: var(--amber-soft);
  color: var(--amber);
  border-color: color-mix(in srgb, var(--amber) 32%, transparent);
}
.live-dot {
  width: 6.5px;
  height: 6.5px;
  border-radius: 50%;
  background: currentColor;
  box-shadow: 0 0 8px currentColor;
  animation: pulse 2s ease-in-out infinite;
}
.live-pill.paused .live-dot { animation: none; box-shadow: none; opacity: 0.7; }
@keyframes pulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.35; transform: scale(0.75); }
}

.segmented {
  display: inline-flex;
  background: var(--well);
  border: 1px solid var(--border);
  border-radius: 11px;
  padding: 3px;
  gap: 2px;
}
.seg-btn {
  border: none;
  background: transparent;
  color: var(--text-2);
  font-family: var(--font-mono);
  font-size: 11.5px;
  font-weight: 600;
  padding: 6px 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.16s ease;
  white-space: nowrap;
}
.seg-btn:hover { color: var(--text); }
.seg-btn.active {
  background: var(--accent);
  color: #FFFBF7;
  box-shadow: 0 2px 10px rgba(223, 122, 87, 0.34);
}
.segmented.subtle .seg-btn {
  font-family: var(--font-sans);
  font-size: 12px;
  font-weight: 500;
  padding: 5px 11px;
}
.segmented.subtle .seg-btn.active {
  background: var(--card-hover);
  color: var(--text);
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.22);
  border: 1px solid var(--border-strong);
}

.actions {
  display: flex;
  align-items: center;
  gap: 7px;
}
.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 7px 12px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: var(--card);
  color: var(--text);
  font-family: var(--font-sans);
  font-size: 12.5px;
  font-weight: 500;
  cursor: pointer;
  transition: border-color 0.15s ease, background 0.15s ease, transform 0.1s ease;
}
.btn:hover { background: var(--card-hover); border-color: var(--border-strong); }
.btn:active { transform: translateY(1px); }
.btn-icon { padding: 7px 10px; }
.btn-primary {
  background: var(--accent);
  border-color: var(--accent);
  color: #FFFBF7;
}
.btn-primary:hover { background: var(--accent-strong); border-color: var(--accent-strong); }

/* Container & Responsive Grids */
.container {
  max-width: 1400px;
  margin: 0 auto;
  padding: 24px 28px 64px;
  display: flex;
  flex-direction: column;
  gap: 20px;
}
.hero-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
}
.mid-grid {
  display: grid;
  grid-template-columns: minmax(0, 5fr) minmax(0, 7fr);
  gap: 18px;
}
.two-col {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 18px;
}

@media (max-width: 1180px) {
  .hero-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .mid-grid, .two-col { grid-template-columns: 1fr; }
}
@media (max-width: 680px) {
  .hero-grid { grid-template-columns: 1fr; }
  .topbar-inner { padding: 10px 16px; }
  .container { padding: 16px 16px 48px; }
}

/* Cards */
.card {
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 20px 22px;
  box-shadow: var(--shadow-card);
  position: relative;
  transition: border-color 0.18s ease, box-shadow 0.18s ease;
}
.card:hover {
  border-color: color-mix(in srgb, var(--border-strong) 80%, transparent);
}
.card-accent {
  background:
    radial-gradient(360px 180px at 100% 0%, var(--accent-soft), transparent 72%),
    var(--card);
  border-color: var(--accent-border);
}
.card-accent:hover {
  border-color: color-mix(in srgb, var(--accent) 48%, transparent);
}

.card-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 14px;
  margin-bottom: 16px;
  flex-wrap: wrap;
}
.card-kicker {
  font-family: var(--font-mono);
  font-size: 10.5px;
  text-transform: uppercase;
  letter-spacing: 0.10em;
  color: var(--text-3);
  font-weight: 600;
}
.card-title {
  font-family: var(--font-serif);
  font-size: 17px;
  font-weight: 600;
  letter-spacing: -0.02em;
  color: var(--text);
  margin-top: 2px;
}
.card-subtitle {
  font-size: 12px;
  color: var(--text-2);
  margin-top: 2px;
}

/* Hero KPI Cards */
.kpi-card {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  min-height: 174px;
  padding: 19px 20px;
}
.kpi-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}
.kpi-val {
  font-size: 31px;
  font-weight: 700;
  letter-spacing: -0.035em;
  line-height: 1.08;
  margin-top: 7px;
}
.kpi-val-denom {
  font-size: 14.5px;
  font-weight: 500;
  color: var(--text-3);
  margin-left: 5px;
}
.kpi-sub {
  font-size: 12px;
  color: var(--text-2);
  margin-top: 6px;
  line-height: 1.4;
}
.kpi-foot {
  margin-top: 14px;
  padding-top: 10px;
  border-top: 1px solid var(--border);
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  font-size: 11.5px;
  color: var(--text-2);
  flex-wrap: wrap;
}

/* Badges & Pills */
.badge {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 3px 9px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 600;
  white-space: nowrap;
}
.badge-emerald { background: var(--emerald-soft); color: var(--emerald); }
.badge-amber { background: var(--amber-soft); color: var(--amber); }
.badge-rose { background: var(--rose-soft); color: var(--rose); }
.badge-teal { background: var(--teal-soft); color: var(--teal); }
.badge-terra { background: var(--terra-soft); color: var(--terra); }
.badge-indigo { background: var(--indigo-soft); color: var(--indigo); }
.badge-gold { background: var(--gold-soft); color: var(--gold); }
.badge-plum { background: var(--plum-soft); color: var(--plum); }
.badge-neutral { background: var(--well); color: var(--text-2); border: 1px solid var(--border); }

/* Progress / Composition Bars */
.bar-track {
  width: 100%;
  height: 7px;
  border-radius: 999px;
  background: color-mix(in srgb, var(--text) 8%, transparent);
  overflow: hidden;
  display: flex;
}
.bar-track.lg { height: 9px; }
.bar-seg {
  height: 100%;
  transition: width 0.4s cubic-bezier(0.22, 1, 0.36, 1);
}
.bar-seg + .bar-seg { box-shadow: -1px 0 0 var(--card); }

/* Radial Context Ring */
.ring-wrap {
  position: relative;
  width: 72px;
  height: 72px;
  flex-shrink: 0;
}
.ring-label {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  font-family: var(--font-mono);
  font-size: 13px;
  font-weight: 700;
}

/* Form Controls */
.select, .search-input {
  background: var(--well);
  color: var(--text);
  border: 1px solid var(--border-strong);
  border-radius: 9px;
  padding: 7px 11px;
  font-size: 12.5px;
  font-family: var(--font-sans);
  transition: border-color 0.15s ease, box-shadow 0.15s ease;
}
.select { max-width: 420px; cursor: pointer; }
.search-input { width: 240px; }
.select:focus, .search-input:focus {
  outline: none;
  border-color: var(--accent);
  box-shadow: 0 0 0 3px var(--accent-soft);
}

/* Context Inspector Strip */
.stat-strip {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 12px;
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--border);
}
@media (max-width: 960px) { .stat-strip { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
@media (max-width: 560px) { .stat-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.mini-stat {
  background: var(--well);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 10px 12px;
}
.mini-stat-label {
  font-size: 10.5px;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--text-3);
  font-weight: 600;
}
.mini-stat-val {
  font-size: 15px;
  font-weight: 700;
  margin-top: 4px;
  color: var(--text);
}
.mini-stat-hint {
  font-size: 11px;
  color: var(--text-3);
  margin-top: 2px;
}

/* Rolling Window Wells */
.window-well {
  padding: 14px 16px;
  border-radius: 12px;
  background: var(--well);
  border: 1px solid var(--border);
  margin-bottom: 12px;
}
.window-well:last-of-type { margin-bottom: 0; }
.window-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 8px;
  gap: 8px;
}
.window-name { font-size: 13px; font-weight: 600; color: var(--text); }
.window-val { font-size: 14px; font-weight: 700; }
.window-meta {
  display: flex;
  justify-content: space-between;
  font-size: 11.5px;
  color: var(--text-2);
  margin-top: 8px;
  flex-wrap: wrap;
  gap: 6px;
}

/* 24-Hour Rhythm Sparkline */
.rhythm-box {
  margin-top: 14px;
  padding: 13px 15px;
  border-radius: 12px;
  background: var(--well);
  border: 1px solid var(--border);
}
.rhythm-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
  font-size: 11.5px;
  color: var(--text-2);
}
.rhythm-bars {
  display: grid;
  grid-template-columns: repeat(24, minmax(0, 1fr));
  gap: 3px;
  align-items: end;
  height: 44px;
}
.rhythm-bar {
  background: color-mix(in srgb, var(--text) 18%, transparent);
  border-radius: 3px 3px 1px 1px;
  min-height: 3px;
  transition: background 0.15s ease, transform 0.15s ease;
  cursor: pointer;
}
.rhythm-bar.peak { background: var(--accent); }
.rhythm-bar:hover { background: var(--accent-strong); transform: scaleY(1.06); transform-origin: bottom; }
.rhythm-axis {
  display: flex;
  justify-content: space-between;
  font-size: 10px;
  color: var(--text-3);
  margin-top: 5px;
}

/* Token Type Donut + Table */
.type-layout {
  display: grid;
  grid-template-columns: 196px minmax(0, 1fr);
  gap: 20px;
  align-items: center;
}
@media (max-width: 740px) { .type-layout { grid-template-columns: 1fr; justify-items: center; } }

.swatch {
  display: inline-block;
  width: 9px;
  height: 9px;
  border-radius: 3px;
  margin-right: 8px;
  flex-shrink: 0;
  vertical-align: middle;
}
.type-sub {
  display: block;
  font-size: 10.5px;
  color: var(--text-3);
  margin-left: 17px;
  margin-top: 1px;
  font-family: var(--font-mono);
}

/* Insight Callout */
.insight-strip {
  margin-top: 16px;
  padding: 12px 14px;
  border-radius: 11px;
  background: var(--accent-soft);
  border: 1px solid var(--accent-border);
  font-size: 12.5px;
  color: var(--text);
  display: flex;
  align-items: flex-start;
  gap: 10px;
  line-height: 1.5;
}
.insight-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--accent);
  margin-top: 6px;
  flex-shrink: 0;
}

/* Tables */
.table-wrap { width: 100%; overflow-x: auto; }
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
}
th {
  text-align: left;
  font-family: var(--font-mono);
  font-size: 10.5px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.07em;
  color: var(--text-3);
  padding: 9px 10px;
  border-bottom: 1px solid var(--border);
  white-space: nowrap;
}
td {
  padding: 10px 10px;
  border-bottom: 1px solid var(--border);
  white-space: nowrap;
  vertical-align: middle;
}
tr:last-child td { border-bottom: none; }
.right { text-align: right; }
.clickable-row { cursor: pointer; transition: background 0.14s ease; }
.clickable-row:hover { background: var(--card-hover); }
.clickable-row.selected {
  background: var(--accent-soft);
  box-shadow: inset 3px 0 0 var(--accent);
}
.type-row { transition: background 0.14s ease, opacity 0.14s ease; cursor: default; }
.type-row:hover { background: var(--card-hover); }

/* Model & Tool Horizontal Bars */
.model-bars {
  display: flex;
  flex-direction: column;
  gap: 11px;
  margin-bottom: 18px;
}
.model-bar-row {
  display: grid;
  grid-template-columns: 180px minmax(0, 1fr) 92px;
  align-items: center;
  gap: 14px;
  font-size: 12.5px;
}
@media (max-width: 640px) { .model-bar-row { grid-template-columns: 126px minmax(0, 1fr) 74px; } }
.model-bar-name {
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.tool-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.tool-row {
  display: grid;
  grid-template-columns: minmax(120px, 195px) minmax(0, 1fr) 92px;
  align-items: center;
  gap: 12px;
  font-size: 12.5px;
}
.tool-name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-weight: 500;
}
.tool-bar-bg {
  height: 8px;
  border-radius: 999px;
  background: color-mix(in srgb, var(--text) 8%, transparent);
  overflow: hidden;
}
.tool-bar-fill {
  height: 100%;
  border-radius: 999px;
  transition: width 0.4s cubic-bezier(0.22, 1, 0.36, 1);
}

.ws-bar-wrap {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.ws-mini-bar {
  width: 110px;
  height: 4px;
  border-radius: 999px;
  background: color-mix(in srgb, var(--text) 9%, transparent);
  overflow: hidden;
}
.ws-mini-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--accent), var(--gold));
  border-radius: 999px;
}

.ctx-mini-wrap {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  justify-content: flex-end;
}
.ctx-mini-bar {
  width: 58px;
  height: 6px;
  border-radius: 999px;
  background: color-mix(in srgb, var(--text) 10%, transparent);
  overflow: hidden;
}
.ctx-mini-fill {
  height: 100%;
  border-radius: 999px;
}

.legend-row {
  display: flex;
  align-items: center;
  gap: 14px;
  font-size: 11.5px;
  color: var(--text-2);
  flex-wrap: wrap;
}
.legend-item { display: inline-flex; align-items: center; }

/* Charts & Floating Tooltip */
.chart-box { position: relative; width: 100%; min-height: 180px; }
.chart-svg { width: 100%; display: block; overflow: visible; }
.tooltip {
  position: fixed;
  pointer-events: none;
  z-index: 120;
  background: var(--bg-elev);
  border: 1px solid var(--border-strong);
  border-radius: 12px;
  padding: 11px 14px;
  font-size: 12px;
  color: var(--text);
  box-shadow: var(--shadow-tip);
  min-width: 210px;
  opacity: 0;
  transform: translateY(3px);
  transition: opacity 0.12s ease, transform 0.12s ease;
}
.tooltip.show { opacity: 1; transform: translateY(0); }
.tt-title { font-weight: 700; margin-bottom: 4px; font-size: 12.5px; }
.tt-sub { font-size: 11px; color: var(--text-3); margin-bottom: 6px; font-family: var(--font-mono); }
.tt-row { display: flex; justify-content: space-between; gap: 16px; margin-top: 3px; color: var(--text-2); }
.tt-row strong { color: var(--text); font-family: var(--font-mono); font-weight: 600; }
.tt-div { height: 1px; background: var(--border); margin: 6px 0; }

/* Modal */
.modal-backdrop {
  position: fixed;
  inset: 0;
  z-index: 90;
  background: rgba(10, 9, 8, 0.72);
  backdrop-filter: blur(8px);
  display: none;
  place-items: center;
  padding: 20px;
}
.modal-backdrop.open { display: grid; }
.modal {
  width: 100%;
  max-width: 500px;
  background: var(--card);
  border: 1px solid var(--border-strong);
  border-radius: 18px;
  padding: 24px;
  box-shadow: 0 28px 64px rgba(0, 0, 0, 0.55);
}
.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}
.field label {
  display: block;
  font-size: 11.5px;
  color: var(--text-2);
  margin-bottom: 6px;
  font-weight: 500;
}
.field input {
  width: 100%;
  padding: 9px 11px;
  border-radius: 9px;
  border: 1px solid var(--border-strong);
  background: var(--well);
  color: var(--text);
  font-family: var(--font-mono);
  font-size: 13px;
}
.field input:focus {
  outline: none;
  border-color: var(--accent);
  box-shadow: 0 0 0 3px var(--accent-soft);
}
.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 20px;
}

/* Session Controls & Utilities */
.session-controls {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.status-dot {
  display: inline-block;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  margin-right: 7px;
  vertical-align: middle;
}
.status-dot.live {
  background: var(--emerald);
  box-shadow: 0 0 8px var(--emerald);
}
.status-dot.idle { background: var(--text-3); opacity: 0.55; }
.truncate {
  max-width: 260px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  display: inline-block;
  vertical-align: bottom;
}
.session-title-trunc {
  max-width: 440px;
}
.branch-pill {
  display: inline-flex;
  align-items: center;
  padding: 1px 6px;
  border-radius: 5px;
  background: var(--well);
  border: 1px solid var(--border);
  font-family: var(--font-mono);
  font-size: 10px;
  color: var(--text-2);
  margin-left: 5px;
}
.empty-state {
  padding: 34px 20px;
  text-align: center;
  color: var(--text-3);
  font-size: 13px;
}
.kbd {
  display: inline-block;
  padding: 1px 5px;
  border-radius: 4px;
  border: 1px solid var(--border-strong);
  background: var(--well);
  font-family: var(--font-mono);
  font-size: 10px;
  color: var(--text-2);
}

.footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  font-size: 11.5px;
  color: var(--text-3);
  padding-top: 12px;
  border-top: 1px solid var(--border);
}
</style>
</head>
<body>

<header class="topbar">
  <div class="topbar-inner">
    <div class="brand">
      <div class="brand-mark" aria-hidden="true">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#FFFBF7" stroke-width="2.1" stroke-linecap="round">
          <line x1="12" y1="2.5" x2="12" y2="21.5"/>
          <line x1="2.5" y1="12" x2="21.5" y2="12"/>
          <line x1="5.2" y1="5.2" x2="18.8" y2="18.8"/>
          <line x1="18.8" y1="5.2" x2="5.2" y2="18.8"/>
        </svg>
      </div>
      <div>
        <div class="brand-title-row">
          <span class="brand-title">Claude Usage</span>
          <span class="brand-tag">v__VERSION__</span>
        </div>
        <div class="brand-sub">
          <span id="livePill" class="live-pill" title="Click to pause or resume auto-refresh">
            <span class="live-dot"></span><span id="liveText">LIVE · 5s</span>
          </span>
          <span id="lastUpdated" class="mono">Scanning local logs…</span>
        </div>
      </div>
    </div>

    <div class="segmented" id="rangeBar" role="tablist" aria-label="Time Range">
      <button class="seg-btn" data-range="5h">5H</button>
      <button class="seg-btn" data-range="24h">24H</button>
      <button class="seg-btn" data-range="7d">7D</button>
      <button class="seg-btn" data-range="30d">30D</button>
      <button class="seg-btn" data-range="all">ALL</button>
    </div>

    <div class="actions">
      <button class="btn" id="openSettingsBtn" title="Configure warning thresholds and refresh interval">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>
        <span>Settings</span>
      </button>
      <button class="btn" id="exportJsonBtn" title="Download current telemetry payload as JSON">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
        <span>JSON</span>
      </button>
      <button class="btn" id="themeBtn" title="Toggle Obsidian Dark / Warm Parchment theme (T)">☀ Parchment</button>
      <button class="btn btn-icon" id="refreshBtn" title="Refresh now (R)" aria-label="Refresh">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/></svg>
      </button>
    </div>
  </div>
</header>

<main class="container">
  <!-- HERO BENTO KPI STRIP -->
  <section class="hero-grid">
    <!-- 1. Active Context Window -->
    <div class="card kpi-card">
      <div class="kpi-top">
        <div style="min-width:0;">
          <div class="card-kicker">Active Context Window</div>
          <div class="kpi-val mono" id="heroCtxVal">—</div>
          <div class="kpi-sub" id="heroCtxSub">No active session</div>
        </div>
        <div class="ring-wrap">
          <svg width="72" height="72" viewBox="0 0 72 72">
            <circle cx="36" cy="36" r="29" fill="none" stroke="color-mix(in srgb, var(--text) 10%, transparent)" stroke-width="6"/>
            <circle id="heroCtxRing" cx="36" cy="36" r="29" fill="none" stroke="var(--emerald)" stroke-width="6"
              stroke-linecap="round" stroke-dasharray="182.21" stroke-dashoffset="182.21"
              transform="rotate(-90 36 36)" style="transition:stroke-dashoffset 0.45s cubic-bezier(0.22,1,0.36,1),stroke 0.3s ease"/>
          </svg>
          <div class="ring-label" id="heroCtxPct">0%</div>
        </div>
      </div>
      <div class="kpi-foot">
        <span class="badge badge-terra" id="heroCtxModel">—</span>
        <span class="mono" id="heroCtxHeadroom">—</span>
      </div>
    </div>

    <!-- 2. 5-Hour Rolling Usage -->
    <div class="card kpi-card">
      <div>
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
          <div class="card-kicker">5-Hour Rolling Window</div>
          <span class="badge badge-teal" id="hero5hBadge">Idle</span>
        </div>
        <div class="kpi-val mono" id="hero5hVal">0</div>
        <div class="kpi-sub" id="hero5hSub">—</div>
      </div>
      <div style="margin-top:14px;">
        <div class="bar-track lg" id="hero5hBar">
          <div class="bar-seg" style="width:0%;background:var(--teal)" title="Cache Read"></div>
          <div class="bar-seg" style="width:0%;background:var(--terra)" title="Cache Write"></div>
          <div class="bar-seg" style="width:0%;background:var(--indigo)" title="Input"></div>
          <div class="bar-seg" style="width:0%;background:var(--gold)" title="Output"></div>
        </div>
        <div class="kpi-foot" style="margin-top:10px;padding-top:8px;">
          <span id="heroBurnRate" class="mono">0 tok/min</span>
          <span id="hero7dSummary" class="mono">7D: 0</span>
        </div>
      </div>
    </div>

    <!-- 3. API-Equivalent Cost (Featured Warm Accent Card) -->
    <div class="card kpi-card card-accent">
      <div>
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
          <div class="card-kicker">API-Equivalent Cost</div>
          <span class="badge badge-emerald" id="heroCacheSaved">Saved $0.00</span>
        </div>
        <div class="kpi-val mono" id="heroCostVal">$0.00</div>
        <div class="kpi-sub" id="heroCostSub">—</div>
      </div>
      <div class="kpi-foot mono" id="heroCostSplit">
        <span>In $0</span><span>CR $0</span><span>CW $0</span><span>Out $0</span>
      </div>
    </div>

    <!-- 4. Total Tokens & Efficiency -->
    <div class="card kpi-card">
      <div>
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
          <div class="card-kicker">Total Tokens</div>
          <span class="badge badge-gold" id="heroCacheHit">0% cache hit</span>
        </div>
        <div class="kpi-val mono" id="heroTokVal">0</div>
        <div class="kpi-sub" id="heroTokSub">—</div>
      </div>
      <div style="margin-top:14px;">
        <div class="bar-track lg" id="heroTokBar">
          <div class="bar-seg" style="width:0%;background:var(--teal)" title="Cache Read"></div>
          <div class="bar-seg" style="width:0%;background:var(--terra)" title="Cache Write"></div>
          <div class="bar-seg" style="width:0%;background:var(--indigo)" title="Input"></div>
          <div class="bar-seg" style="width:0%;background:var(--gold)" title="Output"></div>
        </div>
        <div class="legend-row" style="margin-top:9px;gap:10px;font-size:11px;">
          <span class="legend-item"><span class="swatch" style="background:var(--teal)"></span>Read</span>
          <span class="legend-item"><span class="swatch" style="background:var(--terra)"></span>Write</span>
          <span class="legend-item"><span class="swatch" style="background:var(--indigo)"></span>Input</span>
          <span class="legend-item"><span class="swatch" style="background:var(--gold)"></span>Output</span>
        </div>
      </div>
    </div>
  </section>

  <!-- FLAGSHIP: CONTEXT WINDOW INSPECTOR -->
  <section class="card" id="contextSection">
    <div class="card-header">
      <div>
        <div class="card-kicker">Context Window Inspector</div>
        <div class="card-title">Live Prompt Context Growth &amp; Compaction Timeline</div>
        <div class="card-subtitle" id="ctxSubtitle">Main conversation thread (subagent sidechains isolated from prompt fill)</div>
      </div>
      <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
        <select id="convSelect" class="select" aria-label="Select session"></select>
        <div class="segmented subtle" id="ctxScaleBar">
          <button class="seg-btn active" data-scale="auto">Auto Zoom</button>
          <button class="seg-btn" data-scale="full">Full Window</button>
        </div>
      </div>
    </div>
    <div class="chart-box" id="ctxChartBox"></div>
    <div class="stat-strip" id="ctxStatStrip"></div>
  </section>

  <!-- MIDDLE ROW: ROLLING WINDOWS + TOKEN BREAKDOWN -->
  <section class="mid-grid">
    <!-- Left: Rolling Windows + 24H Coding Rhythm -->
    <div class="card">
      <div class="card-header">
        <div>
          <div class="card-kicker">Rolling Usage Windows</div>
          <div class="card-title">5-Hour &amp; 7-Day Local Activity</div>
        </div>
        <span class="badge badge-emerald">Exact Local Logs</span>
      </div>
      <div id="windowMeters"></div>
      <div class="rhythm-box" id="rhythmBox"></div>
      <div style="font-size:11.5px;color:var(--text-3);margin-top:12px;line-height:1.5;">
        100% exact token counts from local transcripts. For official Pro / Max subscription quota % and reset timers, run <code>/usage</code> inside Claude Code.
      </div>
    </div>

    <!-- Right: Token Breakdown by Type -->
    <div class="card">
      <div class="card-header">
        <div>
          <div class="card-kicker">Token Breakdown by Type</div>
          <div class="card-title">Cache Read, Cache Write (1h / 5m TTL), Input &amp; Output</div>
        </div>
        <div class="segmented subtle" id="typeModeBar">
          <button class="seg-btn active" data-mode="tokens">By Tokens</button>
          <button class="seg-btn" data-mode="cost">By Cost ($)</button>
        </div>
      </div>
      <div class="type-layout">
        <div id="typeDonutBox" style="width:196px;height:196px;position:relative;"></div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Type</th>
                <th class="right">Tokens</th>
                <th class="right">Tok %</th>
                <th class="right">API Cost</th>
                <th class="right">Cost %</th>
                <th class="right">$/1M</th>
              </tr>
            </thead>
            <tbody id="typeTableBody"></tbody>
          </table>
        </div>
      </div>
      <div class="insight-strip" id="typeInsight"></div>
    </div>
  </section>

  <!-- MODEL BREAKDOWN -->
  <section class="card">
    <div class="card-header">
      <div>
        <div class="card-kicker">Model Breakdown</div>
        <div class="card-title">Tokens, Cache Efficiency &amp; API-Equivalent Spend per Claude Model</div>
      </div>
      <div style="display:flex;align-items:center;gap:14px;flex-wrap:wrap;">
        <div class="legend-row">
          <span class="legend-item"><span class="swatch" style="background:var(--teal)"></span>Cache Read</span>
          <span class="legend-item"><span class="swatch" style="background:var(--terra)"></span>Cache Write</span>
          <span class="legend-item"><span class="swatch" style="background:var(--indigo)"></span>Input</span>
          <span class="legend-item"><span class="swatch" style="background:var(--gold)"></span>Output</span>
        </div>
        <div class="segmented subtle" id="modelModeBar">
          <button class="seg-btn active" data-mode="cost">By Cost ($)</button>
          <button class="seg-btn" data-mode="tokens">By Tokens</button>
        </div>
      </div>
    </div>
    <div class="model-bars" id="modelBars"></div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Model</th>
            <th class="right">Context</th>
            <th class="right">Steps</th>
            <th class="right">Input</th>
            <th class="right">Cache Read</th>
            <th class="right">Cache Write</th>
            <th class="right">Output</th>
            <th class="right">Cache Hit</th>
            <th class="right">API Cost</th>
            <th class="right">Share</th>
          </tr>
        </thead>
        <tbody id="modelTableBody"></tbody>
      </table>
    </div>
  </section>

  <!-- USAGE TIMELINE -->
  <section class="card">
    <div class="card-header">
      <div>
        <div class="card-kicker">Usage Over Time</div>
        <div class="card-title" id="timelineTitle">Daily Token &amp; API-Equivalent Cost Trend</div>
      </div>
      <div class="segmented subtle" id="timelineModeBar">
        <button class="seg-btn active" data-mode="tokens">Tokens by Type</button>
        <button class="seg-btn" data-mode="cost">API Cost ($)</button>
      </div>
    </div>
    <div class="chart-box" id="timelineChartBox"></div>
  </section>

  <!-- PROJECTS + TOOLS REACHED FOR -->
  <section class="two-col">
    <div class="card">
      <div class="card-header">
        <div>
          <div class="card-kicker">Projects &amp; Workspaces</div>
          <div class="card-title">Spend &amp; Volume by Repository</div>
        </div>
        <span class="badge badge-neutral mono" id="wsCountBadge">0 projects</span>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Project</th>
              <th class="right">Sessions</th>
              <th class="right">Tokens</th>
              <th class="right">Cache Hit</th>
              <th class="right">API Cost</th>
            </tr>
          </thead>
          <tbody id="wsTableBody"></tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <div>
          <div class="card-kicker">Tool Telemetry</div>
          <div class="card-title">What Claude Reached For</div>
        </div>
        <span class="badge badge-terra mono" id="toolsCountBadge">0 calls</span>
      </div>
      <div class="tool-list" id="toolsList"></div>
    </div>
  </section>

  <!-- RECENT SESSIONS EXPLORER -->
  <section class="card">
    <div class="card-header">
      <div>
        <div class="card-kicker">Recent Sessions</div>
        <div class="card-title">Click Any Session to Inspect Its Context Curve</div>
      </div>
      <div class="session-controls">
        <input type="search" id="sessionSearch" class="search-input" placeholder="Filter sessions, projects, models… (/)">
        <div class="segmented subtle" id="sessionFilterBar">
          <button class="seg-btn active" data-filter="all">All</button>
          <button class="seg-btn" data-filter="live">Live</button>
          <button class="seg-btn" data-filter="compacted">Compacted</button>
        </div>
      </div>
    </div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Session</th>
            <th>Model</th>
            <th class="right">Context Fill</th>
            <th class="right">Compacts</th>
            <th class="right">Tools</th>
            <th class="right">API Cost</th>
          </tr>
        </thead>
        <tbody id="convTableBody"></tbody>
      </table>
    </div>
  </section>

  <footer class="footer">
    <div>
      Claude Usage v__VERSION__ · 100% local telemetry from <code>~/.claude/projects</code> · Zero cloud uploads · API-equivalent rates are list-price estimates.
    </div>
    <div>
      Shortcuts: <span class="kbd">1</span>–<span class="kbd">5</span> Range · <span class="kbd">T</span> Theme · <span class="kbd">R</span> Refresh · <span class="kbd">/</span> Search
    </div>
  </footer>
</main>

<!-- FLOATING TOOLTIP -->
<div id="tooltip" class="tooltip"></div>

<!-- SETTINGS MODAL -->
<div id="settingsModal" class="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="settingsModalTitle">
  <div class="modal">
    <div class="card-header" style="margin-bottom:8px;">
      <div>
        <div class="card-kicker">Preferences</div>
        <div class="card-title" id="settingsModalTitle">Dashboard Settings</div>
      </div>
      <button class="btn btn-icon" id="closeModalBtn" aria-label="Close">✕</button>
    </div>
    <p style="font-size:12.5px;color:var(--text-2);margin-bottom:16px;">Configure context window warning lines and live polling cadence.</p>
    <div class="form-grid">
      <div class="field">
        <label for="inpWarn">Context Warn (%)</label>
        <input id="inpWarn" type="number" min="10" max="95" step="5">
      </div>
      <div class="field">
        <label for="inpCrit">Context Critical (%)</label>
        <input id="inpCrit" type="number" min="20" max="99" step="5">
      </div>
      <div class="field">
        <label for="inpRefresh">Auto-Refresh (seconds)</label>
        <input id="inpRefresh" type="number" min="2" max="120" step="1">
      </div>
    </div>
    <div class="modal-footer">
      <button class="btn" id="cancelModalBtn">Cancel</button>
      <button class="btn btn-primary" id="saveSettingsBtn">Save Settings</button>
    </div>
  </div>
</div>

<script>
(() => {
  const LIVE_MODE = __LIVE_MODE__;
  const EMBEDDED_DATA = __EMBEDDED_DATA__;
  const RANGE_ORDER = ["5h", "24h", "7d", "30d", "all"];

  let currentRange = "__DEFAULT_RANGE__";
  let currentData = null;
  let selectedConvId = null;
  let ctxScale = "auto";
  let typeMode = "tokens";
  let modelMode = "cost";
  let timelineMode = "tokens";
  let sessionFilter = "all";
  let sessionQuery = "";
  let autoRefresh = LIVE_MODE;
  let refreshTimer = null;
  let activeDonutType = null;

  const $ = (id) => document.getElementById(id);
  const tooltip = $("tooltip");

  function fmtTokens(n) {
    n = Number(n || 0);
    if (n >= 1e9) return (n / 1e9).toFixed(2) + "B";
    if (n >= 1e6) return (n / 1e6).toFixed(2) + "M";
    if (n >= 1e3) return (n / 1e3).toFixed(1) + "K";
    return String(Math.round(n));
  }
  function fmtUsd(v) {
    v = Number(v || 0);
    if (v >= 1000) return "$" + v.toLocaleString("en-US", { minimumFractionDigits: 0, maximumFractionDigits: 0 });
    if (v >= 100) return "$" + v.toFixed(1);
    return "$" + v.toFixed(2);
  }
  function fmtDur(sec) {
    sec = Math.max(0, Math.floor(Number(sec || 0)));
    if (sec === 0) return "ready";
    const d = Math.floor(sec / 86400);
    const h = Math.floor((sec % 86400) / 3600);
    const m = Math.floor((sec % 3600) / 60);
    if (d > 0) return `${d}d ${h}h`;
    if (h > 0) return `${h}h ${String(m).padStart(2, "0")}m`;
    return `${m}m`;
  }
  function fmtRelTime(iso) {
    if (!iso) return "";
    const diff = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000);
    if (diff < 60) return "just now";
    if (diff < 3600) return Math.floor(diff / 60) + "m ago";
    if (diff < 86400) return Math.floor(diff / 3600) + "h ago";
    return Math.floor(diff / 86400) + "d ago";
  }
  function esc(s) {
    return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }
  function meterColor(usedPct, warn = 70, crit = 85) {
    if (usedPct >= crit) return "var(--rose)";
    if (usedPct >= warn) return "var(--amber)";
    return "var(--emerald)";
  }
  function tierBadge(tier, extraClass = "") {
    const map = {
      opus: ["Opus", "badge-terra"],
      fable: ["Fable", "badge-plum"],
      sonnet: ["Sonnet", "badge-indigo"],
      haiku: ["Haiku", "badge-teal"],
    };
    const hit = map[tier];
    if (!hit) return "";
    return `<span class="badge ${hit[1]} ${extraClass}" style="margin-left:6px;padding:2px 7px;font-size:10px">${hit[0]}</span>`;
  }
  function toolBarColor(cat) {
    const map = {
      shell: "var(--terra)",
      files: "var(--teal)",
      search: "var(--indigo)",
      agent: "var(--plum)",
      mcp: "var(--gold)",
      web: "var(--emerald)",
      other: "var(--text-3)",
    };
    return map[cat] || "var(--accent)";
  }
  function cssVar(name) {
    return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  }
  function typeColor(typeKey) {
    if (typeKey === "cache_read") return cssVar("--teal");
    if (typeKey === "cache_write") return cssVar("--terra");
    if (typeKey === "input") return cssVar("--indigo");
    return cssVar("--gold");
  }

  function showTip(evt, html) {
    tooltip.innerHTML = html;
    tooltip.classList.add("show");
    const pad = 16;
    const w = tooltip.offsetWidth || 220;
    const h = tooltip.offsetHeight || 110;
    let x = evt.clientX + pad;
    let y = evt.clientY + pad;
    if (x + w > window.innerWidth - 12) x = evt.clientX - w - pad;
    if (y + h > window.innerHeight - 12) y = evt.clientY - h - pad;
    tooltip.style.left = Math.max(8, x) + "px";
    tooltip.style.top = Math.max(8, y) + "px";
  }
  function hideTip() { tooltip.classList.remove("show"); }

  // Theme management
  const savedTheme = localStorage.getItem("claude_usage_theme");
  if (savedTheme === "light" || savedTheme === "dark") {
    document.documentElement.setAttribute("data-theme", savedTheme);
  }
  function syncThemeBtn() {
    const isLight = document.documentElement.getAttribute("data-theme") === "light";
    $("themeBtn").textContent = isLight ? "☾ Obsidian" : "☀ Parchment";
  }
  function toggleTheme() {
    const next = document.documentElement.getAttribute("data-theme") === "light" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", next);
    localStorage.setItem("claude_usage_theme", next);
    syncThemeBtn();
    if (currentData) {
      renderTokenTypes(currentData);
      renderContextInspector(currentData);
      renderTimeline(currentData);
    }
  }
  syncThemeBtn();
  $("themeBtn").addEventListener("click", toggleTheme);

  // Live pill
  function syncLivePill() {
    const pill = $("livePill");
    if (!LIVE_MODE) {
      pill.classList.add("paused");
      $("liveText").textContent = "SNAPSHOT";
      return;
    }
    pill.classList.toggle("paused", !autoRefresh);
    const sec = currentData?.config?.refresh_seconds || 5;
    $("liveText").textContent = autoRefresh ? `LIVE · ${sec}s` : "PAUSED";
  }
  $("livePill").addEventListener("click", () => {
    if (!LIVE_MODE) return;
    autoRefresh = !autoRefresh;
    syncLivePill();
    scheduleRefresh();
  });

  // Segmented controls
  function syncRangeButtons() {
    document.querySelectorAll("#rangeBar .seg-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.range === currentRange);
    });
  }
  $("rangeBar").addEventListener("click", (e) => {
    const btn = e.target.closest(".seg-btn");
    if (!btn) return;
    currentRange = btn.dataset.range;
    syncRangeButtons();
    loadData();
  });

  $("ctxScaleBar").addEventListener("click", (e) => {
    const btn = e.target.closest(".seg-btn");
    if (!btn) return;
    ctxScale = btn.dataset.scale;
    document.querySelectorAll("#ctxScaleBar .seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
    if (currentData) renderContextInspector(currentData);
  });
  $("typeModeBar").addEventListener("click", (e) => {
    const btn = e.target.closest(".seg-btn");
    if (!btn) return;
    typeMode = btn.dataset.mode;
    document.querySelectorAll("#typeModeBar .seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
    if (currentData) renderTokenTypes(currentData);
  });
  $("modelModeBar").addEventListener("click", (e) => {
    const btn = e.target.closest(".seg-btn");
    if (!btn) return;
    modelMode = btn.dataset.mode;
    document.querySelectorAll("#modelModeBar .seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
    if (currentData) renderModels(currentData);
  });
  $("timelineModeBar").addEventListener("click", (e) => {
    const btn = e.target.closest(".seg-btn");
    if (!btn) return;
    timelineMode = btn.dataset.mode;
    document.querySelectorAll("#timelineModeBar .seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
    if (currentData) renderTimeline(currentData);
  });
  $("sessionFilterBar").addEventListener("click", (e) => {
    const btn = e.target.closest(".seg-btn");
    if (!btn) return;
    sessionFilter = btn.dataset.filter;
    document.querySelectorAll("#sessionFilterBar .seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
    if (currentData) renderConversationsTable(currentData);
  });
  $("sessionSearch").addEventListener("input", (e) => {
    sessionQuery = e.target.value.trim().toLowerCase();
    if (currentData) renderConversationsTable(currentData);
  });

  $("convSelect").addEventListener("change", (e) => {
    selectedConvId = e.target.value;
    if (currentData) {
      renderContextInspector(currentData);
      renderConversationsTable(currentData);
    }
  });
  $("refreshBtn").addEventListener("click", () => loadData());
  $("exportJsonBtn").addEventListener("click", () => {
    if (!currentData) return;
    const blob = new Blob([JSON.stringify(currentData, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `claude-usage-${currentRange}.json`;
    a.click();
    URL.revokeObjectURL(a.href);
  });

  // Keyboard shortcuts
  document.addEventListener("keydown", (e) => {
    const tag = (e.target && e.target.tagName) || "";
    if (e.key === "Escape") {
      if ($("settingsModal").classList.contains("open")) closeModal();
      else if (document.activeElement === $("sessionSearch")) {
        $("sessionSearch").value = "";
        sessionQuery = "";
        $("sessionSearch").blur();
        if (currentData) renderConversationsTable(currentData);
      }
      return;
    }
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
    if (e.key >= "1" && e.key <= "5") {
      currentRange = RANGE_ORDER[Number(e.key) - 1];
      syncRangeButtons();
      loadData();
    } else if (e.key === "t" || e.key === "T") {
      toggleTheme();
    } else if (e.key === "r" || e.key === "R") {
      loadData();
    } else if (e.key === "/") {
      e.preventDefault();
      $("sessionSearch").focus();
    }
  });

  // Settings modal
  function openModal() {
    if (!currentData) return;
    const cfg = currentData.config;
    $("inpWarn").value = cfg.context_warn_pct;
    $("inpCrit").value = cfg.context_critical_pct;
    $("inpRefresh").value = cfg.refresh_seconds || 5;
    $("settingsModal").classList.add("open");
  }
  function closeModal() { $("settingsModal").classList.remove("open"); }
  $("openSettingsBtn").addEventListener("click", openModal);
  $("closeModalBtn").addEventListener("click", closeModal);
  $("cancelModalBtn").addEventListener("click", closeModal);
  $("settingsModal").addEventListener("click", (e) => { if (e.target === $("settingsModal")) closeModal(); });
  $("saveSettingsBtn").addEventListener("click", async () => {
    const payload = {
      context_warn_pct: Number($("inpWarn").value) || 70,
      context_critical_pct: Number($("inpCrit").value) || 85,
      refresh_seconds: Math.max(2, Number($("inpRefresh").value) || 5),
    };
    if (LIVE_MODE) {
      await fetch("/api/config", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      closeModal();
      loadData().then(() => scheduleRefresh());
    } else if (EMBEDDED_DATA) {
      Object.values(EMBEDDED_DATA).forEach((d) => Object.assign(d.config, payload));
      closeModal();
      renderAll(EMBEDDED_DATA[currentRange]);
    }
  });

  // Renderers
  function renderHero(data) {
    const ctx = data.active_context;
    const cfg = data.config;
    const ring = $("heroCtxRing");
    const circ = 2 * Math.PI * 29;
    if (ctx) {
      $("heroCtxVal").innerHTML = `${esc(fmtTokens(ctx.current_context))}<span class="kpi-val-denom">/ ${esc(fmtTokens(ctx.context_limit))}</span>`;
      const compactTxt = ctx.compactions > 0 ? ` · ${ctx.compactions} compact${ctx.compactions === 1 ? "" : "s"}` : "";
      $("heroCtxSub").textContent = `${ctx.title.slice(0, 34)}${ctx.title.length > 34 ? "…" : ""}${compactTxt}`;
      $("heroCtxPct").textContent = `${ctx.current_pct.toFixed(1)}%`;
      ring.style.strokeDashoffset = String(circ * (1 - Math.min(100, ctx.current_pct) / 100));
      ring.style.stroke = meterColor(ctx.current_pct, cfg.context_warn_pct, cfg.context_critical_pct);
      $("heroCtxModel").textContent = ctx.model_label;
      $("heroCtxHeadroom").textContent = `${fmtTokens(ctx.headroom_tokens)} free`;
    } else {
      $("heroCtxVal").textContent = "—";
      $("heroCtxSub").textContent = "No Claude sessions logged yet";
      $("heroCtxPct").textContent = "0%";
      ring.style.strokeDashoffset = String(circ);
      $("heroCtxModel").textContent = "Idle";
      $("heroCtxHeadroom").textContent = "";
    }

    const w = data.windows;
    const fh = w.five_hour;
    const wk = w.weekly;
    $("hero5hBadge").textContent = fh.steps > 0 ? `${fh.sessions} active · ${fmtUsd(fh.cost)}` : "Idle";
    $("hero5hVal").textContent = fmtTokens(fh.tokens_used);
    $("hero5hSub").textContent = `${fh.steps.toLocaleString()} steps · ${fh.sessions} session${fh.sessions === 1 ? "" : "s"} in last 5H`;
    const fhSegs = $("hero5hBar").children;
    const fhTot = Math.max(1, fh.tokens_used);
    fhSegs[0].style.width = (fh.cache_read_tokens / fhTot * 100) + "%";
    fhSegs[1].style.width = ((fh.cache_write_tokens || 0) / fhTot * 100) + "%";
    fhSegs[2].style.width = (fh.input_tokens / fhTot * 100) + "%";
    fhSegs[3].style.width = (fh.output_tokens / fhTot * 100) + "%";
    $("heroBurnRate").textContent = `${fmtTokens(fh.burn_tok_per_min)} tok/min`;
    $("hero7dSummary").textContent = `7D: ${fmtTokens(wk.tokens_used)}`;

    const s = data.summary;
    $("heroCostVal").textContent = fmtUsd(s.total_cost);
    $("heroCacheSaved").textContent = `Saved ${fmtUsd(s.cache_savings)}`;
    $("heroCostSub").textContent = `Without prompt cache: ${fmtUsd(s.uncached_equivalent_cost)}`;
    $("heroCostSplit").innerHTML = `<span>In ${fmtUsd(s.input_cost)}</span><span>CR ${fmtUsd(s.cache_read_cost)}</span><span>CW ${fmtUsd(s.cache_write_cost)}</span><span>Out ${fmtUsd(s.output_cost)}</span>`;

    $("heroTokVal").textContent = fmtTokens(s.total_tokens);
    $("heroCacheHit").textContent = `${s.cache_hit_rate.toFixed(1)}% cache hit`;
    const thinkNote = s.thinking_tokens > 0 ? ` · ${fmtTokens(s.thinking_tokens)} thinking` : "";
    $("heroTokSub").textContent = `${s.range_steps.toLocaleString()} steps · ${s.range_sessions} sessions · ${s.range_tool_calls.toLocaleString()} tools${thinkNote}`;
    const segs = $("heroTokBar").children;
    const tot = Math.max(1, s.total_tokens);
    segs[0].style.width = (s.cache_read_tokens / tot * 100) + "%";
    segs[1].style.width = ((s.cache_write_tokens || 0) / tot * 100) + "%";
    segs[2].style.width = (s.input_tokens / tot * 100) + "%";
    segs[3].style.width = (s.output_tokens / tot * 100) + "%";
  }

  function renderContextInspector(data) {
    const convs = data.conversations || [];
    const sel = $("convSelect");
    const box = $("ctxChartBox");
    if (!convs.length) {
      sel.innerHTML = `<option>No sessions found</option>`;
      box.innerHTML = `<div class="empty-state">No Claude Code transcripts found in <code>~/.claude/projects</code> yet.</div>`;
      $("ctxStatStrip").innerHTML = "";
      return;
    }

    if (!selectedConvId || !convs.some((c) => c.id === selectedConvId)) {
      selectedConvId = convs[0].id;
    }
    sel.innerHTML = convs.map((c) => {
      const dot = c.is_live ? "● " : "";
      return `<option value="${esc(c.id)}" ${c.id === selectedConvId ? "selected" : ""}>${dot}${esc(c.title.slice(0, 38))} (${esc(c.workspace)}) · ${c.current_pct.toFixed(1)}%</option>`;
    }).join("");

    const conv = convs.find((c) => c.id === selectedConvId) || convs[0];
    const subCostTxt = conv.subagent_cost >= 0.01 ? fmtUsd(conv.subagent_cost) : (conv.subagent_cost > 0 ? "<$0.01" : "$0.00");
    const subNote = conv.subagent_steps > 0
      ? `Main thread (${conv.main_steps} steps) · ${conv.subagent_steps} subagent steps (${subCostTxt}) isolated`
      : `Main conversation thread · ${conv.workspace}${conv.git_branch ? " · " + conv.git_branch : ""}`;
    $("ctxSubtitle").textContent = subNote;

    const pts = conv.series || [];
    const W = Math.max(480, Math.round(box.clientWidth || 960));
    const H = 252;
    const padL = 62, padR = 24, padT = 22, padB = 30;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;
    const cfg = data.config;

    const maxSeries = Math.max(1, ...pts.map((p) => p.context_tokens));
    const yMax = ctxScale === "full"
      ? conv.context_limit
      : Math.min(conv.context_limit, Math.max(maxSeries * 1.18, 25_000));

    const xOf = (i) => padL + (pts.length <= 1 ? plotW / 2 : (i / (pts.length - 1)) * plotW);
    const yOf = (v) => padT + plotH - Math.min(1, v / yMax) * plotH;

    let lineD = "";
    let areaD = "";
    pts.forEach((p, i) => {
      const x = xOf(i).toFixed(1);
      const y = yOf(p.context_tokens).toFixed(1);
      lineD += (i === 0 ? `M${x},${y}` : ` L${x},${y}`);
    });
    if (pts.length) {
      areaD = `${lineD} L${xOf(pts.length - 1).toFixed(1)},${(padT + plotH).toFixed(1)} L${xOf(0).toFixed(1)},${(padT + plotH).toFixed(1)} Z`;
    }

    // Grid lines
    let gridHtml = "";
    for (let g = 0; g <= 4; g++) {
      const frac = g / 4;
      const val = yMax * frac;
      const y = (padT + plotH - frac * plotH).toFixed(1);
      gridHtml += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="currentColor" stroke-opacity="${g === 0 ? 0.14 : 0.07}" stroke-dasharray="${g === 0 ? "" : "3 5"}"/>`;
      gridHtml += `<text x="${padL - 10}" y="${Number(y) + 4}" text-anchor="end" fill="var(--text-3)" font-size="10.5" font-family="var(--font-mono)">${fmtTokens(val)}</text>`;
    }

    // Threshold bands & lines
    let threshHtml = "";
    const warnVal = conv.context_limit * (cfg.context_warn_pct / 100);
    const critVal = conv.context_limit * (cfg.context_critical_pct / 100);
    if (warnVal <= yMax) {
      const wy = yOf(warnVal);
      threshHtml += `<line x1="${padL}" y1="${wy.toFixed(1)}" x2="${W - padR}" y2="${wy.toFixed(1)}" stroke="var(--amber)" stroke-opacity="0.55" stroke-dasharray="5 5"/>`;
      threshHtml += `<rect x="${W - padR - 68}" y="${(wy - 16).toFixed(1)}" width="68" height="14" rx="4" fill="var(--amber-soft)"/>`;
      threshHtml += `<text x="${W - padR - 34}" y="${(wy - 6).toFixed(1)}" text-anchor="middle" fill="var(--amber)" font-size="9.5" font-weight="600" font-family="var(--font-mono)">WARN ${cfg.context_warn_pct}%</text>`;
    }
    if (critVal <= yMax) {
      const cy = yOf(critVal);
      threshHtml += `<rect x="${padL}" y="${padT}" width="${plotW}" height="${Math.max(0, cy - padT).toFixed(1)}" fill="var(--rose)" fill-opacity="0.05"/>`;
      threshHtml += `<line x1="${padL}" y1="${cy.toFixed(1)}" x2="${W - padR}" y2="${cy.toFixed(1)}" stroke="var(--rose)" stroke-opacity="0.65" stroke-dasharray="5 5"/>`;
      threshHtml += `<rect x="${W - padR - 72}" y="${(cy - 16).toFixed(1)}" width="72" height="14" rx="4" fill="var(--rose-soft)"/>`;
      threshHtml += `<text x="${W - padR - 36}" y="${(cy - 6).toFixed(1)}" text-anchor="middle" fill="var(--rose)" font-size="9.5" font-weight="600" font-family="var(--font-mono)">CRIT ${cfg.context_critical_pct}%</text>`;
    }

    // Compaction markers
    let cpHtml = "";
    pts.forEach((p, i) => {
      if (p.is_checkpoint) {
        const x = xOf(i);
        const isManual = p.compact_trigger === "manual";
        const col = isManual ? "var(--terra)" : "var(--amber)";
        const soft = isManual ? "var(--terra-soft)" : "var(--amber-soft)";
        const tag = isManual ? "MANUAL" : "AUTO";
        const bx = Math.max(padL + 2, Math.min(W - padR - 58, x - 29));
        cpHtml += `<line x1="${x.toFixed(1)}" y1="${padT + 18}" x2="${x.toFixed(1)}" y2="${padT + plotH}" stroke="${col}" stroke-width="1.3" stroke-dasharray="3 3" stroke-opacity="0.85"/>`;
        cpHtml += `<rect x="${bx.toFixed(1)}" y="${padT}" width="58" height="16" rx="5" fill="${soft}" stroke="${col}" stroke-opacity="0.55"/>`;
        cpHtml += `<text x="${(bx + 29).toFixed(1)}" y="${padT + 11}" text-anchor="middle" fill="${col}" font-size="8.8" font-weight="700" font-family="var(--font-mono)">${tag}</text>`;
      }
    });

    // X-axis labels
    let xLblHtml = "";
    const stepTicks = Math.min(7, pts.length);
    for (let t = 0; t < stepTicks; t++) {
      const idx = stepTicks === 1 ? 0 : Math.round((t / (stepTicks - 1)) * (pts.length - 1));
      const x = xOf(idx).toFixed(1);
      xLblHtml += `<text x="${x}" y="${H - 8}" text-anchor="middle" fill="var(--text-3)" font-size="10.5" font-family="var(--font-mono)">Turn ${pts[idx].step}</text>`;
    }

    // Points + Hover Hit Columns
    let ptsHtml = "";
    let hitHtml = "";
    const slotW = Math.max(8, plotW / Math.max(1, pts.length));
    pts.forEach((p, i) => {
      const x = xOf(i);
      const y = yOf(p.context_tokens);
      const isLast = i === pts.length - 1;
      if (p.is_checkpoint) {
        ptsHtml += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="4.8" fill="var(--card)" stroke="${p.compact_trigger === "manual" ? "var(--terra)" : "var(--amber)"}" stroke-width="2.4"/>`;
      } else if (isLast) {
        ptsHtml += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="8" fill="var(--accent)" fill-opacity="0.22"/>`;
        ptsHtml += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="4" fill="var(--accent)" stroke="var(--card)" stroke-width="2"/>`;
      } else if (pts.length <= 55) {
        ptsHtml += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="2.6" fill="var(--teal)" fill-opacity="0.88"/>`;
      }
      hitHtml += `<rect class="ctx-hit" data-idx="${i}" x="${(x - slotW / 2).toFixed(1)}" y="${padT}" width="${slotW.toFixed(1)}" height="${plotH}" fill="transparent" style="cursor:crosshair"/>`;
    });

    const accentHex = cssVar("--accent");
    const tealHex = cssVar("--teal");

    box.innerHTML = `
      <svg class="chart-svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">
        <defs>
          <linearGradient id="ctxAreaGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="${accentHex}" stop-opacity="0.30"/>
            <stop offset="70%" stop-color="${tealHex}" stop-opacity="0.06"/>
            <stop offset="100%" stop-color="${tealHex}" stop-opacity="0.00"/>
          </linearGradient>
          <linearGradient id="ctxStrokeGrad" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stop-color="${tealHex}"/>
            <stop offset="100%" stop-color="${accentHex}"/>
          </linearGradient>
        </defs>
        ${gridHtml}
        ${threshHtml}
        <path d="${areaD}" fill="url(#ctxAreaGrad)"/>
        <path d="${lineD}" fill="none" stroke="url(#ctxStrokeGrad)" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>
        ${cpHtml}
        <line id="ctxGuide" x1="0" y1="${padT}" x2="0" y2="${padT + plotH}" stroke="var(--text-2)" stroke-opacity="0" stroke-width="1" stroke-dasharray="2 3"/>
        <circle id="ctxHoverDot" cx="0" cy="0" r="5" fill="var(--accent)" stroke="var(--card)" stroke-width="2" opacity="0"/>
        ${ptsHtml}
        ${xLblHtml}
        ${hitHtml}
      </svg>`;

    const guide = $("ctxGuide");
    const hoverDot = $("ctxHoverDot");
    box.querySelectorAll(".ctx-hit").forEach((el) => {
      el.addEventListener("mousemove", (evt) => {
        const i = Number(el.dataset.idx);
        const p = pts[i];
        const cx = xOf(i).toFixed(1);
        const cy = yOf(p.context_tokens).toFixed(1);
        guide.setAttribute("x1", cx);
        guide.setAttribute("x2", cx);
        guide.setAttribute("stroke-opacity", "0.45");
        hoverDot.setAttribute("cx", cx);
        hoverDot.setAttribute("cy", cy);
        hoverDot.setAttribute("opacity", "1");

        const timeStr = p.ts ? new Date(p.ts).toLocaleString() : "";
        const compactRow = p.is_checkpoint
          ? `<div class="tt-div"></div><div class="tt-row"><span>Compaction (${esc(p.compact_trigger || "auto")})</span><strong>${fmtTokens(p.compact_pre)} → ${p.compact_post ? fmtTokens(p.compact_post) : "compact"}</strong></div>`
          : "";
        const thinkRow = p.thinking_tokens > 0
          ? `<div class="tt-row"><span>Thinking</span><strong>${fmtTokens(p.thinking_tokens)}</strong></div>`
          : "";
        showTip(evt, `
          <div class="tt-title">Turn #${p.step}${p.is_checkpoint ? " · Compaction" : ""}</div>
          <div class="tt-sub">${esc(timeStr)}</div>
          <div class="tt-row"><span>Context Fill</span><strong>${fmtTokens(p.context_tokens)} (${p.pct.toFixed(1)}%)</strong></div>
          <div class="tt-row"><span>Cache Read</span><strong>${fmtTokens(p.cache_read_tokens)}</strong></div>
          <div class="tt-row"><span>Cache Write</span><strong>${fmtTokens(p.cache_write_tokens || 0)}</strong></div>
          <div class="tt-row"><span>New Input</span><strong>${fmtTokens(p.input_tokens)}</strong></div>
          <div class="tt-row"><span>Output</span><strong>${fmtTokens(p.output_tokens)}</strong></div>
          ${thinkRow}
          <div class="tt-row"><span>Model</span><strong>${esc(p.model)}</strong></div>
          ${compactRow}
        `);
      });
      el.addEventListener("mouseleave", () => {
        guide.setAttribute("stroke-opacity", "0");
        hoverDot.setAttribute("opacity", "0");
        hideTip();
      });
    });

    const cColor = meterColor(conv.current_pct, cfg.context_warn_pct, cfg.context_critical_pct);
    const thinkPct = conv.output_tokens > 0 ? (conv.thinking_tokens / conv.output_tokens * 100).toFixed(0) : "0";
    $("ctxStatStrip").innerHTML = `
      <div class="mini-stat"><div class="mini-stat-label">Current Context</div><div class="mini-stat-val mono" style="color:${cColor}">${fmtTokens(conv.current_context)} (${conv.current_pct.toFixed(1)}%)</div><div class="mini-stat-hint">${conv.model_label}</div></div>
      <div class="mini-stat"><div class="mini-stat-label">Peak Context</div><div class="mini-stat-val mono">${fmtTokens(conv.peak_context)} (${conv.peak_pct.toFixed(1)}%)</div><div class="mini-stat-hint">Across ${conv.main_steps || conv.steps} turns</div></div>
      <div class="mini-stat"><div class="mini-stat-label">Headroom Left</div><div class="mini-stat-val mono">${fmtTokens(conv.headroom_tokens)}</div><div class="mini-stat-hint">Limit ${fmtTokens(conv.context_limit)}</div></div>
      <div class="mini-stat"><div class="mini-stat-label">Compactions</div><div class="mini-stat-val mono">${conv.compactions}</div><div class="mini-stat-hint">${conv.tool_calls} tool calls</div></div>
      <div class="mini-stat"><div class="mini-stat-label">Session API Cost</div><div class="mini-stat-val mono">${fmtUsd(conv.cost)}</div><div class="mini-stat-hint">${conv.prompts} user prompts</div></div>
      <div class="mini-stat"><div class="mini-stat-label">Cache Hit</div><div class="mini-stat-val mono">${conv.cache_hit_rate.toFixed(1)}%</div><div class="mini-stat-hint">${conv.thinking_tokens > 0 ? thinkPct + "% thinking out" : "Output clean"}</div></div>
    `;
  }

  function renderWindowMeters(data) {
    const w = data.windows;
    const fh = w.five_hour;
    const wk = w.weekly;

    const compBar = (win) => {
      const tot = Math.max(1, win.tokens_used);
      return `
        <div class="bar-track lg">
          <div class="bar-seg" style="width:${(win.cache_read_tokens / tot * 100).toFixed(1)}%;background:var(--teal)" title="Cache Read"></div>
          <div class="bar-seg" style="width:${((win.cache_write_tokens || 0) / tot * 100).toFixed(1)}%;background:var(--terra)" title="Cache Write"></div>
          <div class="bar-seg" style="width:${(win.input_tokens / tot * 100).toFixed(1)}%;background:var(--indigo)" title="Input"></div>
          <div class="bar-seg" style="width:${(win.output_tokens / tot * 100).toFixed(1)}%;background:var(--gold)" title="Output"></div>
        </div>`;
    };

    const splitMeta = (win) => {
      const cw = win.cache_write_tokens || 0;
      return `CR ${fmtTokens(win.cache_read_tokens)} · CW ${fmtTokens(cw)} · In ${fmtTokens(win.input_tokens)} · Out ${fmtTokens(win.output_tokens)}`;
    };

    $("windowMeters").innerHTML = `
      <div class="window-well">
        <div class="window-head">
          <span class="window-name">5-Hour Rolling Window</span>
          <span class="window-val mono" style="color:var(--teal)">${fmtTokens(fh.tokens_used)} <span style="color:var(--text-3);font-weight:500">· ${fmtUsd(fh.cost)}</span></span>
        </div>
        ${compBar(fh)}
        <div class="window-meta mono">
          <span>${splitMeta(fh)}</span>
          <span>${fh.oldest_drops_in_seconds > 0 ? "Ages out in " + fmtDur(fh.oldest_drops_in_seconds) : "Window clear"}</span>
        </div>
        <div class="window-meta" style="margin-top:4px;color:var(--text-3)">
          <span>${fh.steps.toLocaleString()} steps · ${fh.sessions} session${fh.sessions === 1 ? "" : "s"}</span>
          <span class="mono">${fmtTokens(fh.burn_tok_per_min)} tok/min</span>
        </div>
      </div>

      <div class="window-well">
        <div class="window-head">
          <span class="window-name">7-Day Rolling Window</span>
          <span class="window-val mono" style="color:var(--terra)">${fmtTokens(wk.tokens_used)} <span style="color:var(--text-3);font-weight:500">· ${fmtUsd(wk.cost)}</span></span>
        </div>
        ${compBar(wk)}
        <div class="window-meta mono">
          <span>${splitMeta(wk)}</span>
          <span>${wk.oldest_drops_in_seconds > 0 ? "Ages out in " + fmtDur(wk.oldest_drops_in_seconds) : "Window clear"}</span>
        </div>
        <div class="window-meta" style="margin-top:4px;color:var(--text-3)">
          <span>${wk.steps.toLocaleString()} steps · ${wk.sessions} session${wk.sessions === 1 ? "" : "s"}</span>
          <span class="mono">${fmtTokens(wk.avg_tok_per_day)}/day avg</span>
        </div>
      </div>
    `;

    // 24-Hour Rhythm sparkline
    const rhythm = data.hourly_rhythm || [];
    const maxSteps = Math.max(1, ...rhythm.map((h) => h.steps));
    const peakHour = rhythm.reduce((best, cur) => (cur.steps > best.steps ? cur : best), { hour: 0, steps: 0 });
    const barsHtml = rhythm.map((h) => {
      const pct = h.steps > 0 ? Math.max(12, Math.round((h.steps / maxSteps) * 100)) : 7;
      const isPeak = peakHour.steps > 0 && h.hour === peakHour.hour;
      return `<div class="rhythm-bar ${isPeak ? "peak" : ""}" style="height:${pct}%" data-hour="${h.hour}" data-steps="${h.steps}" data-cost="${h.cost}"></div>`;
    }).join("");

    $("rhythmBox").innerHTML = `
      <div class="rhythm-head">
        <span style="font-weight:600;color:var(--text)">24-Hour Activity Rhythm</span>
        <span class="mono">${peakHour.steps > 0 ? `Peak ${String(peakHour.hour).padStart(2, "0")}:00 (${peakHour.steps} steps)` : "No activity"}</span>
      </div>
      <div class="rhythm-bars">${barsHtml}</div>
      <div class="rhythm-axis mono"><span>00:00</span><span>06:00</span><span>12:00</span><span>18:00</span><span>23:00</span></div>
    `;
    $("rhythmBox").querySelectorAll(".rhythm-bar").forEach((el) => {
      el.addEventListener("mousemove", (evt) => {
        const hh = String(el.dataset.hour).padStart(2, "0");
        showTip(evt, `
          <div class="tt-title">${hh}:00 – ${hh}:59</div>
          <div class="tt-row"><span>Steps</span><strong>${Number(el.dataset.steps).toLocaleString()}</strong></div>
          <div class="tt-row"><span>API Cost</span><strong>${fmtUsd(el.dataset.cost)}</strong></div>
        `);
      });
      el.addEventListener("mouseleave", hideTip);
    });
  }

  function renderTokenTypes(data) {
    const types = data.token_types || [];
    const s = data.summary;
    const isCost = typeMode === "cost";
    const total = isCost ? s.total_cost : s.total_tokens;

    const R = 74, C = 2 * Math.PI * R;
    let offset = 0;
    const slices = types.map((t) => {
      const val = isCost ? t.cost : t.tokens;
      const frac = total > 0 ? val / total : 0;
      const len = Math.max(0, frac * C - (frac > 0.015 ? 2.2 : 0));
      const col = typeColor(t.type);
      const isFocused = !activeDonutType || activeDonutType === t.type;
      const sw = activeDonutType === t.type ? 24 : 20;
      const seg = `<circle class="donut-slice" data-type="${t.type}" cx="98" cy="98" r="${R}" fill="none" stroke="${col}" stroke-width="${sw}"
        stroke-dasharray="${len.toFixed(2)} ${(C - len).toFixed(2)}" stroke-dashoffset="${(-offset).toFixed(2)}"
        transform="rotate(-90 98 98)" opacity="${isFocused ? 1 : 0.28}" style="transition:opacity 0.16s ease,stroke-width 0.16s ease;cursor:pointer"/>`;
      offset += frac * C;
      return seg;
    }).join("");

    const activeObj = activeDonutType ? types.find((t) => t.type === activeDonutType) : null;
    const centerLabel = activeObj ? activeObj.label : (isCost ? "API Cost" : "Total Tokens");
    const centerVal = activeObj
      ? (isCost ? fmtUsd(activeObj.cost) : fmtTokens(activeObj.tokens))
      : (isCost ? fmtUsd(total) : fmtTokens(total));
    const centerSub = activeObj
      ? `${(isCost ? activeObj.cost_share : activeObj.token_share).toFixed(1)}% share`
      : `${s.cache_hit_rate.toFixed(1)}% cache hit`;

    $("typeDonutBox").innerHTML = `
      <svg width="196" height="196" viewBox="0 0 196 196">
        <circle cx="98" cy="98" r="${R}" fill="none" stroke="color-mix(in srgb, var(--text) 9%, transparent)" stroke-width="20"/>
        ${slices}
      </svg>
      <div style="position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;pointer-events:none;padding:24px;">
        <div style="font-size:10px;text-transform:uppercase;letter-spacing:0.08em;color:var(--text-3);font-weight:600">${esc(centerLabel)}</div>
        <div class="mono" style="font-size:20px;font-weight:700;margin-top:2px;line-height:1.1">${esc(centerVal)}</div>
        <div class="mono" style="font-size:10.5px;color:var(--text-3);margin-top:3px">${esc(centerSub)}</div>
      </div>
    `;

    $("typeTableBody").innerHTML = types.map((t) => {
      const col = typeColor(t.type);
      const dimmed = activeDonutType && activeDonutType !== t.type ? "opacity:0.45;" : "";
      const sub = t.detail ? `<span class="type-sub">${esc(t.detail)}</span>` : "";
      return `
        <tr class="type-row" data-type="${t.type}" style="${dimmed}">
          <td><span class="swatch" style="background:${col}"></span><strong>${esc(t.label)}</strong>${sub}</td>
          <td class="right mono">${fmtTokens(t.tokens)}</td>
          <td class="right mono" style="color:var(--text-2)">${t.token_share.toFixed(1)}%</td>
          <td class="right mono"><strong>${fmtUsd(t.cost)}</strong></td>
          <td class="right mono" style="color:var(--text-2)">${t.cost_share.toFixed(1)}%</td>
          <td class="right mono" style="color:var(--text-3)">$${t.effective_per_1m.toFixed(2)}</td>
        </tr>
      `;
    }).join("");

    // Wire hover sync between donut slices and table rows
    const bindHover = (selector) => {
      document.querySelectorAll(selector).forEach((el) => {
        el.addEventListener("mouseenter", () => {
          if (activeDonutType !== el.dataset.type) {
            activeDonutType = el.dataset.type;
            renderTokenTypes(data);
          }
        });
        el.addEventListener("mouseleave", () => {
          if (activeDonutType !== null) {
            activeDonutType = null;
            renderTokenTypes(data);
          }
        });
      });
    };
    bindHover("#typeDonutBox .donut-slice");
    bindHover("#typeTableBody .type-row");

    const cacheRow = types.find((t) => t.type === "cache_read") || { token_share: 0, cost_share: 0 };
    const cwRow = types.find((t) => t.type === "cache_write") || { token_share: 0, cost_share: 0 };
    const outRow = types.find((t) => t.type === "output") || { token_share: 0, cost_share: 0 };
    const cw1hShare = s.total_cost > 0 ? (s.cache_write_1h_cost / s.total_cost * 100) : 0;
    const cw1hNote = s.cache_write_1h_cost > 0
      ? ` · <strong>1h TTL Cache Writes</strong> represent <strong class="mono">${fmtUsd(s.cache_write_1h_cost)}</strong> (${cw1hShare.toFixed(1)}% of spend).`
      : "";
    $("typeInsight").innerHTML = `
      <span class="insight-dot"></span>
      <span><strong>Cache Read</strong> carries <strong class="mono">${cacheRow.token_share.toFixed(1)}%</strong> of tokens at <strong class="mono">${cacheRow.cost_share.toFixed(1)}%</strong> of API cost — while <strong>Output</strong> is <strong class="mono">${outRow.token_share.toFixed(1)}%</strong> of volume and <strong class="mono">${outRow.cost_share.toFixed(1)}%</strong> of spend${cw1hNote}</span>
    `;
  }

  function renderModels(data) {
    const models = [...(data.models || [])];
    const isCost = modelMode === "cost";
    models.sort((a, b) => isCost ? (b.total_cost - a.total_cost) : (b.total_tokens - a.total_tokens));

    if (!models.length) {
      $("modelBars").innerHTML = `<div class="empty-state">No model usage in this time range.</div>`;
      $("modelTableBody").innerHTML = "";
      return;
    }

    const maxVal = Math.max(0.0001, ...models.map((m) => isCost ? m.total_cost : m.total_tokens));
    $("modelBars").innerHTML = models.slice(0, 6).map((m) => {
      const total = isCost ? m.total_cost : m.total_tokens;
      const widthPct = Math.max(2, (total / maxVal) * 100);
      const cachePart = isCost ? m.cache_read_cost : m.cache_read_tokens;
      const cwPart = isCost ? (m.cache_write_cost || 0) : (m.cache_write_tokens || 0);
      const inpPart = isCost ? m.input_cost : m.input_tokens;
      const outPart = isCost ? m.output_cost : m.output_tokens;
      const denom = Math.max(0.00001, cachePart + cwPart + inpPart + outPart);
      return `
        <div class="model-bar-row">
          <div class="model-bar-name" title="${esc(m.id)}">${esc(m.label)}</div>
          <div class="bar-track lg">
            <div style="display:flex;width:${widthPct.toFixed(1)}%;height:100%;border-radius:999px;overflow:hidden;">
              <div class="bar-seg" style="width:${(cachePart / denom * 100).toFixed(1)}%;background:var(--teal)"></div>
              <div class="bar-seg" style="width:${(cwPart / denom * 100).toFixed(1)}%;background:var(--terra)"></div>
              <div class="bar-seg" style="width:${(inpPart / denom * 100).toFixed(1)}%;background:var(--indigo)"></div>
              <div class="bar-seg" style="width:${(outPart / denom * 100).toFixed(1)}%;background:var(--gold)"></div>
            </div>
          </div>
          <div class="right mono" style="font-weight:700">${isCost ? fmtUsd(m.total_cost) : fmtTokens(m.total_tokens)}</div>
        </div>
      `;
    }).join("");

    $("modelTableBody").innerHTML = models.map((m) => `
      <tr>
        <td><strong>${esc(m.label)}</strong>${tierBadge(m.tier)}</td>
        <td class="right mono" style="color:var(--text-2)">${fmtTokens(m.context_limit)}</td>
        <td class="right mono">${m.steps.toLocaleString()}</td>
        <td class="right mono">${fmtTokens(m.input_tokens)}</td>
        <td class="right mono" style="color:var(--teal)">${fmtTokens(m.cache_read_tokens)}</td>
        <td class="right mono" style="color:var(--terra)">${fmtTokens(m.cache_write_tokens || 0)}</td>
        <td class="right mono" style="color:var(--gold)">${fmtTokens(m.output_tokens)}</td>
        <td class="right mono">${m.cache_hit_rate.toFixed(1)}%</td>
        <td class="right mono"><strong>${m.priced ? fmtUsd(m.total_cost) : "Unpriced"}</strong></td>
        <td class="right mono" style="color:var(--text-2)">${(isCost ? m.cost_share : m.token_share).toFixed(1)}%</td>
      </tr>
    `).join("");
  }

  function renderTimeline(data) {
    const rows = data.timeline || [];
    const box = $("timelineChartBox");
    const isHourly = currentRange === "5h" || currentRange === "24h";
    $("timelineTitle").textContent = isHourly
      ? "Hourly Token & API-Equivalent Cost Trend"
      : "Daily Token & API-Equivalent Cost Trend";

    if (!rows.length) {
      box.innerHTML = `<div class="empty-state">No activity in this time range.</div>`;
      return;
    }

    const isCost = timelineMode === "cost";
    const W = Math.max(480, Math.round(box.clientWidth || 960));
    const H = 212;
    const padL = 60, padR = 18, padT = 16, padB = 30;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;
    const maxV = Math.max(isCost ? 0.05 : 1000, ...rows.map((r) => isCost ? r.cost : r.total_tokens));

    let grid = "";
    for (let g = 0; g <= 3; g++) {
      const frac = g / 3;
      const val = maxV * frac;
      const y = (padT + plotH - frac * plotH).toFixed(1);
      grid += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="currentColor" stroke-opacity="${g === 0 ? 0.14 : 0.07}" stroke-dasharray="${g === 0 ? "" : "3 5"}"/>`;
      grid += `<text x="${padL - 10}" y="${Number(y) + 4}" text-anchor="end" fill="var(--text-3)" font-size="10.5" font-family="var(--font-mono)">${isCost ? fmtUsd(val) : fmtTokens(val)}</text>`;
    }

    const slot = plotW / rows.length;
    const barW = Math.max(5, Math.min(36, slot * 0.64));
    const labelEvery = Math.max(1, Math.ceil(rows.length / 11));
    const cTeal = cssVar("--teal");
    const cTerra = cssVar("--terra");
    const cIndigo = cssVar("--indigo");
    const cGold = cssVar("--gold");
    let bars = "";

    rows.forEach((r, i) => {
      const cx = padL + i * slot + slot / 2;
      const x = cx - barW / 2;
      bars += `<rect class="tl-band" data-idx="${i}" x="${(padL + i * slot).toFixed(1)}" y="${padT}" width="${slot.toFixed(1)}" height="${plotH}" fill="var(--text)" fill-opacity="0" rx="4"/>`;
      if (isCost) {
        const h = (r.cost / maxV) * plotH;
        const y = padT + plotH - h;
        bars += `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${barW.toFixed(1)}" height="${Math.max(1.5, h).toFixed(1)}" rx="4" fill="url(#costBarGrad)"/>`;
      } else {
        const hCache = (r.cache_read_tokens / maxV) * plotH;
        const hCW = ((r.cache_write_tokens || 0) / maxV) * plotH;
        const hIn = (r.input_tokens / maxV) * plotH;
        const hOut = (r.output_tokens / maxV) * plotH;
        let yCursor = padT + plotH;
        if (hCache > 0.3) {
          yCursor -= hCache;
          bars += `<rect x="${x.toFixed(1)}" y="${yCursor.toFixed(1)}" width="${barW.toFixed(1)}" height="${hCache.toFixed(1)}" fill="${cTeal}"/>`;
        }
        if (hCW > 0.3) {
          yCursor -= hCW;
          bars += `<rect x="${x.toFixed(1)}" y="${yCursor.toFixed(1)}" width="${barW.toFixed(1)}" height="${hCW.toFixed(1)}" fill="${cTerra}"/>`;
        }
        if (hIn > 0.3) {
          yCursor -= hIn;
          bars += `<rect x="${x.toFixed(1)}" y="${yCursor.toFixed(1)}" width="${barW.toFixed(1)}" height="${hIn.toFixed(1)}" fill="${cIndigo}"/>`;
        }
        if (hOut > 0.3) {
          yCursor -= hOut;
          bars += `<rect x="${x.toFixed(1)}" y="${yCursor.toFixed(1)}" width="${barW.toFixed(1)}" height="${hOut.toFixed(1)}" rx="2.5" fill="${cGold}"/>`;
        }
      }
      if (i % labelEvery === 0 || i === rows.length - 1) {
        bars += `<text x="${cx.toFixed(1)}" y="${H - 8}" text-anchor="middle" fill="var(--text-3)" font-size="10.5" font-family="var(--font-mono)">${esc(r.label)}</text>`;
      }
      bars += `<rect class="tl-hit" data-idx="${i}" x="${(padL + i * slot).toFixed(1)}" y="${padT}" width="${slot.toFixed(1)}" height="${plotH}" fill="transparent" style="cursor:pointer"/>`;
    });

    box.innerHTML = `
      <svg class="chart-svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">
        <defs>
          <linearGradient id="costBarGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="${cTerra}"/>
            <stop offset="100%" stop-color="${cTerra}" stop-opacity="0.65"/>
          </linearGradient>
        </defs>
        ${grid}
        ${bars}
      </svg>`;

    const bands = box.querySelectorAll(".tl-band");
    box.querySelectorAll(".tl-hit").forEach((el) => {
      el.addEventListener("mousemove", (evt) => {
        const idx = Number(el.dataset.idx);
        bands.forEach((b, bi) => b.setAttribute("fill-opacity", bi === idx ? "0.045" : "0"));
        const r = rows[idx];
        showTip(evt, `
          <div class="tt-title">${esc(r.key)}</div>
          <div class="tt-row"><span>API Cost</span><strong>${fmtUsd(r.cost)}</strong></div>
          <div class="tt-row"><span>Total Tokens</span><strong>${fmtTokens(r.total_tokens)}</strong></div>
          <div class="tt-div"></div>
          <div class="tt-row"><span>Cache Read</span><strong>${fmtTokens(r.cache_read_tokens)}</strong></div>
          <div class="tt-row"><span>Cache Write</span><strong>${fmtTokens(r.cache_write_tokens || 0)}</strong></div>
          <div class="tt-row"><span>Input</span><strong>${fmtTokens(r.input_tokens)}</strong></div>
          <div class="tt-row"><span>Output</span><strong>${fmtTokens(r.output_tokens)}</strong></div>
          <div class="tt-row"><span>Steps</span><strong>${r.steps.toLocaleString()}</strong></div>
        `);
      });
      el.addEventListener("mouseleave", () => {
        bands.forEach((b) => b.setAttribute("fill-opacity", "0"));
        hideTip();
      });
    });
  }

  function renderWorkspaces(data) {
    const ws = data.workspaces || [];
    $("wsCountBadge").textContent = `${ws.length} project${ws.length === 1 ? "" : "s"}`;
    if (!ws.length) {
      $("wsTableBody").innerHTML = `<tr><td colspan="5" class="empty-state">No project activity in this range.</td></tr>`;
      return;
    }
    const maxCost = Math.max(0.0001, ...ws.map((w) => w.cost));
    $("wsTableBody").innerHTML = ws.slice(0, 8).map((w) => {
      const barPct = Math.max(4, (w.cost / maxCost) * 100);
      return `
        <tr>
          <td>
            <div class="ws-bar-wrap">
              <strong class="truncate" style="max-width:190px" title="${esc(w.name)}">${esc(w.name)}</strong>
              <div class="ws-mini-bar"><div class="ws-mini-fill" style="width:${barPct.toFixed(1)}%"></div></div>
            </div>
          </td>
          <td class="right mono">${w.sessions}</td>
          <td class="right mono">${fmtTokens(w.total_tokens)}</td>
          <td class="right mono" style="color:var(--text-2)">${w.cache_hit_rate.toFixed(1)}%</td>
          <td class="right mono"><strong>${fmtUsd(w.cost)}</strong></td>
        </tr>
      `;
    }).join("");
  }

  function renderTools(data) {
    const tools = data.tools || [];
    const totalCalls = data.summary.range_tool_calls || 0;
    $("toolsCountBadge").textContent = `${totalCalls.toLocaleString()} calls`;
    if (!tools.length) {
      $("toolsList").innerHTML = `<div class="empty-state">No tool calls recorded in this time range.</div>`;
      return;
    }
    const maxCalls = Math.max(1, tools[0].calls);
    $("toolsList").innerHTML = tools.slice(0, 10).map((t) => {
      const pct = Math.max(3, (t.calls / maxCalls) * 100);
      return `
        <div class="tool-row">
          <div class="tool-name" title="${esc(t.raw_name)}">${esc(t.name)}</div>
          <div class="tool-bar-bg">
            <div class="tool-bar-fill" style="width:${pct.toFixed(1)}%;background:${toolBarColor(t.category)}"></div>
          </div>
          <div class="right mono" style="font-size:12px;">
            <strong>${t.calls.toLocaleString()}</strong>
            <span style="color:var(--text-3);font-size:10.5px"> ${t.share.toFixed(0)}%</span>
          </div>
        </div>
      `;
    }).join("");
  }

  function renderConversationsTable(data) {
    let convs = data.conversations || [];
    const cfg = data.config;

    if (sessionFilter === "live") convs = convs.filter((c) => c.is_live);
    else if (sessionFilter === "compacted") convs = convs.filter((c) => c.compactions > 0);

    if (sessionQuery) {
      convs = convs.filter((c) =>
        (c.title || "").toLowerCase().includes(sessionQuery) ||
        (c.workspace || "").toLowerCase().includes(sessionQuery) ||
        (c.model_label || "").toLowerCase().includes(sessionQuery) ||
        (c.git_branch || "").toLowerCase().includes(sessionQuery)
      );
    }

    if (!convs.length) {
      $("convTableBody").innerHTML = `<tr><td colspan="6" class="empty-state">No sessions match the current filter.</td></tr>`;
      return;
    }

    $("convTableBody").innerHTML = convs.slice(0, 14).map((c) => {
      const col = meterColor(c.current_pct, cfg.context_warn_pct, cfg.context_critical_pct);
      const isSel = c.id === selectedConvId;
      const branchHtml = c.git_branch ? `<span class="branch-pill">${esc(c.git_branch.slice(0, 22))}</span>` : "";
      const compactBadge = c.compactions > 0
        ? `<span class="badge badge-amber mono">${c.compactions}</span>`
        : `<span class="mono" style="color:var(--text-3)">0</span>`;
      return `
        <tr class="clickable-row ${isSel ? "selected" : ""}" data-cid="${esc(c.id)}">
          <td>
            <span class="status-dot ${c.is_live ? "live" : "idle"}"></span>
            <strong class="truncate session-title-trunc" title="${esc(c.title)}">${esc(c.title)}</strong>
            <div style="font-size:11px;color:var(--text-3);margin-left:14px;margin-top:2px;">
              ${esc(c.workspace)}${branchHtml} · ${fmtRelTime(c.last_activity)}
            </div>
          </td>
          <td style="font-size:12px;color:var(--text-2)">${esc(c.model_label)}${tierBadge(c.model_tier)}</td>
          <td class="right mono">
            <div class="ctx-mini-wrap">
              <div class="ctx-mini-bar"><div class="ctx-mini-fill" style="width:${Math.min(100, c.current_pct).toFixed(1)}%;background:${col}"></div></div>
              <div>
                <div style="color:${col};font-weight:700">${c.current_pct.toFixed(1)}%</div>
                <div style="font-size:10.5px;color:var(--text-3)">${fmtTokens(c.current_context)}</div>
              </div>
            </div>
          </td>
          <td class="right">${compactBadge}</td>
          <td class="right mono" style="color:var(--text-2)">${c.tool_calls.toLocaleString()}</td>
          <td class="right mono"><strong>${fmtUsd(c.cost)}</strong></td>
        </tr>
      `;
    }).join("");

    $("convTableBody").querySelectorAll("tr[data-cid]").forEach((row) => {
      row.addEventListener("click", () => {
        selectedConvId = row.dataset.cid;
        renderContextInspector(data);
        renderConversationsTable(data);
        $("contextSection").scrollIntoView({ behavior: "smooth", block: "nearest" });
      });
    });
  }

  function renderAll(data) {
    currentData = data;
    syncLivePill();
    const updated = new Date(data.meta.scanned_at).toLocaleTimeString();
    $("lastUpdated").textContent = `Updated ${updated} · ${data.meta.session_count} sessions · ${data.meta.transcript_count} logs`;
    renderHero(data);
    renderContextInspector(data);
    renderWindowMeters(data);
    renderTokenTypes(data);
    renderModels(data);
    renderTimeline(data);
    renderWorkspaces(data);
    renderTools(data);
    renderConversationsTable(data);
  }

  async function loadData() {
    if (!LIVE_MODE && EMBEDDED_DATA) {
      renderAll(EMBEDDED_DATA[currentRange] || Object.values(EMBEDDED_DATA)[0]);
      return;
    }
    try {
      const res = await fetch(`/api/data?range=${encodeURIComponent(currentRange)}`, { cache: "no-store" });
      if (!res.ok) return;
      const data = await res.json();
      renderAll(data);
    } catch (err) {
      console.error("Failed to fetch Claude usage data:", err);
    }
  }

  function scheduleRefresh() {
    if (refreshTimer) clearInterval(refreshTimer);
    if (!LIVE_MODE || !autoRefresh) return;
    const ms = Math.max(2000, (currentData?.config?.refresh_seconds || 5) * 1000);
    refreshTimer = setInterval(loadData, ms);
  }

  // Re-render responsive SVG charts on resize without stretching text or circles
  let resizeRaf = null;
  window.addEventListener("resize", () => {
    if (!currentData) return;
    if (resizeRaf) cancelAnimationFrame(resizeRaf);
    resizeRaf = requestAnimationFrame(() => {
      renderContextInspector(currentData);
      renderTimeline(currentData);
    });
  });

  syncRangeButtons();
  loadData().then(() => scheduleRefresh());
})();
</script>
</body>
</html>
"""
