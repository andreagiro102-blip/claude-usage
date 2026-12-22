<div align="center">

# Claude Usage

**Real-time local telemetry dashboard for Claude Code — live context window, compactions, 5H & 7D rolling activity, 1h/5m cache TTL billing, thinking tokens, tool analytics, and API-equivalent costs.**

Zero external dependencies · 100% local · Reads `~/.claude/projects` directly · Never sends a byte off your machine.

[![Live Demo](https://img.shields.io/badge/Live_Demo-Interactive_Dashboard-d97757?style=for-the-badge)](https://andreagiro102-blip.github.io/claude-usage/)
[![CI](https://img.shields.io/github/actions/workflow/status/andreagiro102-blip/claude-usage/ci.yml?style=for-the-badge&label=tests&color=2d9f83)](https://github.com/andreagiro102-blip/claude-usage/actions)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-d97757?style=for-the-badge)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-zero-2f4858?style=for-the-badge)](#development)
[![MIT License](https://img.shields.io/badge/license-MIT-8aa39b?style=for-the-badge)](LICENSE)

<br>

<img src="assets/demo.gif" alt="Claude Usage animated presentation preview" width="760">

<sub>Built from <a href="demo/make_demo_logs.py">synthetic demo logs</a>. ▶ <a href="assets/demo.mp4">Full-quality 720p video</a> · 🌐 <a href="https://andreagiro102-blip.github.io/claude-usage/">Try the interactive live demo</a></sub>

</div>

---

## Quick Start

One command, zero third-party packages — only Python 3.10+ standard library:

```bash
# uvx (recommended: runs instantly without installing)
uvx --from git+https://github.com/andreagiro102-blip/claude-usage claude-usage

# pipx
pipx run --spec git+https://github.com/andreagiro102-blip/claude-usage claude-usage

# or clone and run directly
git clone https://github.com/andreagiro102-blip/claude-usage.git
cd claude-usage
python -m claude_usage
```

This starts a local server at **`http://127.0.0.1:8766`** (intentionally separate from `antigravity-usage` on `8765` so both can run side by side) and opens the live dashboard in your browser. Transcript changes are scanned incrementally every 5 seconds via `(mtime_ns, size)` caching.

---

## Dual Editorial Themes: Obsidian Studio & Warm Parchment

Crafted with embedded SIL OFL typography (`Fraunces`, `Inter`, `JetBrains Mono`) and crisp 1:1 responsive SVG charts. Toggle themes anytime from the topbar or by pressing **`T`**:

<table>
  <tr>
    <td align="center" width="50%">
      <strong>Obsidian Studio (Dark)</strong><br><br>
      <a href="assets/dashboard-dark.png">
        <img src="assets/dashboard-dark.png" alt="Claude Usage Obsidian Studio dark dashboard" width="420">
      </a>
    </td>
    <td align="center" width="50%">
      <strong>Warm Parchment (Light)</strong><br><br>
      <a href="assets/dashboard-light.png">
        <img src="assets/dashboard-light.png" alt="Claude Usage Warm Parchment light dashboard" width="420">
      </a>
    </td>
  </tr>
</table>

<sub>Click either screenshot to inspect the full-resolution dashboard, or explore the <a href="https://andreagiro102-blip.github.io/claude-usage/">interactive live demo</a>.</sub>

---

## What It Tracks

| Metric | What You See |
| --- | --- |
| **Context Window Inspector** | Live main-thread prompt fill (`input + cache_read + cache_write` vs model limit), headroom remaining, warn/critical threshold bands, interactive hover crosshair, and exact **`AUTO`** / **`MANUAL`** compaction drop markers (`preTokens → postTokens`). Subagent sidechains are tracked separately so they never distort the main curve. |
| **Rolling Usage Windows (5H & 7D)** | 100% exact local token volumes, API-equivalent spend, Cache Read / Write / Input / Output splits, burn rates (`tok/min` and `tok/day`), age-out countdowns, plus a **24-hour coding rhythm** sparkline. |
| **1h vs 5m Cache TTL & Thinking Tokens** | Exact Anthropic prompt cache write pricing (`2.0×` input for 1-hour ephemeral TTL, `1.25×` for 5-minute TTL), **Prompt Cache Savings**, and `output_tokens_details.thinking_tokens` share. |
| **Model Breakdown** | Stacked cost/token bars & table across Claude Opus (`5.6`, `5.5`, `5`, `4.8`–`4`), Fable (`5.2`, `5.1`, `5`), Sonnet (`5.6`, `5.5`, `5`, `4.6`, `4.5`, `4`, `3.7`, `3.5`), and Haiku (`5.5`, `4.5`, `3.5`), including long-context rate tiers. |
| **Tool Telemetry & Projects** | Horizontal breakdown of every tool Claude reached for (`Read`, `Bash`, `Edit`, `Grep`, `Write`, `Glob`, `Agent`, `WebSearch`, MCP tools) alongside per-repository spend and cache hit rates. |
| **Interactive Sessions Explorer** | Searchable, filterable (`All` / `Live` / `Compacted`) session table with git branch pills, inline context fill gauges, compaction counts, tool totals, and click-to-inspect loading. |

---

## CLI Modes & Flags

### 1. Live Web Dashboard *(default)*

```bash
claude-usage                              # Starts on http://127.0.0.1:8766 and opens browser
claude-usage --port 9090 --range 24h --no-open
```

### 2. Instant Terminal Summary (`--status`)

```bash
claude-usage --status
```

```text
Claude Usage v0.1.0  |  Range: 7D
==========================================================================
Context Window : [####--------------------]  16.0%  (160.0K / 1.00M)
  Session      : Refactor streaming SSE pipeline & backpres  (Claude Opus 5.5, 2 compactions)
--------------------------------------------------------------------------
5H Window      :    10.47M tokens  (120 steps · 95.1K tok/min · $18.24)
7D Window      :    61.82M tokens  (574 steps · 10.20M/day · $91.31)
Official Quota : Run /usage in Claude Code for Pro/Max % remaining
--------------------------------------------------------------------------
API-Equiv Cost : $91.31  (Cache saved $197.79 | 89.8% cache hit)
Total Tokens   : 61.82M  (574 steps · 25 sessions · 786 tools · 359.4K thinking)

Tokens by Type:
  Cache Read            54.46M ( 88.1%)   $   14.21 ( 15.6%)
  Cache Write            6.14M (  9.9%)   $   51.59 ( 56.5%)  [1h TTL 91% · 5m 9%]
  Input (Uncached)       79.7K (  0.1%)   $    0.33 (  0.4%)
  Output                 1.15M (  1.9%)   $   25.18 ( 27.6%)  [31% thinking]

Top Models:
  Claude Opus 5.5           32.36M   In: 35.6K  CR:  28.77M  CW:  2.98M  Out: 570.6K   $  40.45
  Claude Opus 5              8.74M   In: 14.7K  CR:   7.44M  CW:  1.08M  Out: 203.3K   $  19.34
  Claude Fable 5.2           7.01M   In:  8.1K  CR:   6.23M  CW: 641.8K  Out: 127.2K   $  16.37
  Claude Sonnet 4.6         13.24M   In: 17.5K  CR:  11.61M  CW:  1.37M  Out: 239.3K   $  15.12
  Claude Haiku 5.5          476.3K   In:  3.8K  CR: 396.0K  CW:  67.2K  Out:   9.3K   $   0.02

Top Tools      : Read (171), Bash (158), Edit (144), Grep (123), Write (74)
```

### 3. Self-Contained Offline HTML Snapshot (`--snapshot`)

Precomputes all 5 time ranges (`5H`, `24H`, `7D`, `30D`, `ALL`) into a single portable HTML file with embedded fonts and zero external requests:

```bash
claude-usage --snapshot claude-report.html
```

### 4. JSON Export (`--json`)

```bash
claude-usage --json --range 30d > claude-usage.json
```

### All Options

| Flag | Description |
| --- | --- |
| `--range {5h,24h,7d,30d,all}` | Initial time range (default: `7d`) |
| `--port PORT` | Local HTTP server port (default: `8766`) |
| `--host HOST` | Bind address (default: `127.0.0.1`) |
| `--no-open` | Start server without opening the browser |
| `--status` | Print a concise terminal summary and exit |
| `--json` | Output full metrics JSON to stdout and exit |
| `--snapshot PATH` | Export a self-contained offline HTML dashboard |
| `--prices PATH` | JSON file with custom per-1M model prices & context limits |
| `--hide-projects` | Anonymize project names, git branches, and session titles |
| `--claude-dir PATH` | Override Claude Code config dir (default: `CLAUDE_CONFIG_DIR` or `~/.claude`) |

### Keyboard Shortcuts *(Web Dashboard)*

- `1`–`5` — Switch time range (`5H`, `24H`, `7D`, `30D`, `ALL`)
- `T` — Toggle **Obsidian Studio** / **Warm Parchment** theme
- `R` — Refresh immediately
- `/` — Focus session search box
- `Esc` — Close modal / clear search

---

## Why the Numbers Are Accurate

Claude Code logs are rich — and full of traps for naive log parsers. `claude-usage` handles every detail properly:

1. **Deduplicates streaming chunks by `message.id`**: Claude Code emits multiple JSONL lines per assistant turn (thinking, text, `tool_use` blocks), repeating the same `usage` object on each line. Summing raw lines inflates tokens and cost by **2–3×**. `claude-usage` deduplicates across files and resumed sessions, keeping the highest `output_tokens` and merging tool calls.
2. **Prices 1-hour vs 5-minute prompt cache writes accurately**: Reads `usage.cache_creation.ephemeral_1h_input_tokens` (`2.0×` input rate) separately from `ephemeral_5m_input_tokens` (`1.25×` input rate), plus long-context rate tiers (such as `claude-haiku-5-5` over 100K input tokens).
3. **Isolates subagent sidechains**: `isSidechain: true` and `subagents/agent-*.jsonl` turns stay in total token, cost, and tool accounting, while being isolated from the main-thread **Context Window Inspector** curve so subagent calls never look like phantom context drops.
4. **Honest local 5H & 7D rolling windows (no guessed quota %)**: Anthropic's server-side Pro/Max subscription quota percentages are not stored in any documented local file. Instead of guessing, `claude-usage` reports exact local 5-hour and 7-day rolling token volumes, burn rates, and age-out timers — and points you to `/usage` in Claude Code for official server-side %.

---

## Try With Synthetic Demo Data

Want to test locally without touching your own `~/.claude` logs?

```bash
python demo/make_demo_logs.py ./demo-data
python -m claude_usage --claude-dir ./demo-data
```

---

## Sister Projects

- **[Antigravity Usage](https://github.com/andreagiro102-blip/antigravity-usage)** — Real-time local telemetry dashboard for Google Antigravity (`~/.gemini/antigravity`).
- **[Claude Code Wrapped](https://github.com/andreagiro102-blip/claude-wrapped)** ([live demo](https://andreagiro102-blip.github.io/claude-wrapped/demo.html)) — Year-in-review editorial recap & privacy-safe share card for Claude Code.

---

## Development

Zero external dependencies — Python 3.10+ stdlib only.

```bash
git clone https://github.com/andreagiro102-blip/claude-usage.git
cd claude-usage
python -m unittest discover -s tests -t . -v     # unit & integration tests
python -m claude_usage                           # run live from source
```

```text
claude_usage/
  scan.py        incremental (mtime_ns, size) scanner & cross-file deduplicator
  pricing.py     Claude API list prices, 1h/5m cache TTL rates & context limits
  metrics.py     5H/7D rolling windows, context curves, tools, models & projects
  dashboard.py   self-contained HTML/CSS/JS/SVG UI with dual themes & embedded fonts
  server.py      zero-dependency local ThreadingHTTPServer + JSON API
  config.py      persisted user thresholds & refresh settings (~/.claude-usage/config.json)
  cli.py         CLI entry point (live server, --status, --json, --snapshot)
  fonts/         Fraunces, Inter, JetBrains Mono (SIL OFL 1.1, embedded offline)
```

---

## Privacy

- **100% local**: binds to `127.0.0.1` by default, makes zero outbound requests, and bundles all typography locally (SIL OFL 1.1, see [`claude_usage/fonts/OFL.txt`](claude_usage/fonts/OFL.txt)).
- **No prompt or message text stored**: only numeric token counts, timestamps, model IDs, tool names, session titles, git branch names, and project folder names (all anonymizable via `--hide-projects`).

## License

[MIT](LICENSE). Unofficial project, not affiliated with or endorsed by Anthropic.
