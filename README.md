# Claude Usage

A local web page that shows how full your Claude Code context window is, how many tokens you used in the last 5 hours and 7 days, and what that would cost at API prices. It reads the logs Claude Code already keeps in `~/.claude/projects` and updates while you work.

[Live demo](https://andreagiro102-blip.github.io/claude-usage/) · [Video](assets/demo.mp4) · [![CI](https://github.com/andreagiro102-blip/claude-usage/actions/workflows/ci.yml/badge.svg)](https://github.com/andreagiro102-blip/claude-usage/actions)

<img src="assets/demo.gif" alt="The context gauge filling up during a session and turning amber past 70%, then the usage section below it" width="760">

<sub>All pictures use <a href="demo/make_demo_logs.py">synthetic logs</a>.</sub>

## Quick Start

You need Python 3.10 or newer and nothing else.

```bash
# uvx (runs without installing)
uvx --from git+https://github.com/andreagiro102-blip/claude-usage claude-usage

# pipx
pipx run --spec git+https://github.com/andreagiro102-blip/claude-usage claude-usage

# or clone and run directly
git clone https://github.com/andreagiro102-blip/claude-usage.git
cd claude-usage
python -m claude_usage
```

This starts a server at `http://127.0.0.1:8766` and opens the page in your browser. Logs are checked every 5 seconds, and only files that changed are read again.

## Reading the page

<table>
  <tr>
    <td width="50%"><a href="assets/dashboard-light.png"><img src="assets/dashboard-light.png" alt="Dashboard in the light theme"></a></td>
    <td width="50%"><a href="assets/dashboard-dark.png"><img src="assets/dashboard-dark.png" alt="Dashboard in the dark theme"></a></td>
  </tr>
</table>

- **Context.** The large number is how full the context window is. It turns amber at 70% and red at 85%; you can change both in Settings. The browser tab shows it too. The page follows whichever session was active last, until you pick one from the menu or the session list.
- **Context at each step.** One point per reply from Claude, with a dotted line where the conversation was compacted. Subagents have their own context, so they are counted in the cost but left out of this chart.
- **Last 5 hours and 7 days.** Tokens, cost and pace, and when the oldest activity drops out of the window.
- **Usage.** Cost and tokens for the range you choose, by day, token type, model, project, tool and hour. The two bars under the daily chart compare each token type's share of tokens with its share of cost.
- **Recent sessions.** Search, or filter to live or compacted ones. Click a session to see its context at the top.

The page follows your system's light or dark setting until you press `T`. Other keys: `1` to `5` for the range, `R` to refresh, `/` to search sessions.

## Command line

```bash
claude-usage                              # Starts on http://127.0.0.1:8766 and opens browser
claude-usage --port 9090 --range 24h --no-open
```

### Terminal summary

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

### Snapshot

Writes the page with all five ranges into one HTML file that opens offline:

```bash
claude-usage --snapshot claude-report.html
```

### JSON

```bash
claude-usage --json --range 30d > claude-usage.json
```

### All options

| Flag | Description |
| --- | --- |
| `--range {5h,24h,7d,30d,all}` | Initial time range (default: `7d`) |
| `--port PORT` | Local HTTP server port (default: `8766`) |
| `--host HOST` | Bind address (default: `127.0.0.1`) |
| `--allow-host NAME` | Also answer to this host name, for example behind a proxy (repeatable) |
| `--no-open` | Start server without opening the browser |
| `--status` | Print a concise terminal summary and exit |
| `--json` | Output full metrics JSON to stdout and exit |
| `--snapshot PATH` | Export a self-contained offline HTML dashboard |
| `--prices PATH` | JSON file with custom per-1M model prices & context limits |
| `--hide-projects` | Anonymize project names, git branches, and session titles |
| `--claude-dir PATH` | Override Claude Code config dir (default: `CLAUDE_CONFIG_DIR` or `~/.claude`) |

## How the numbers are counted

1. Claude Code writes several log lines for one reply and repeats the same token counts on each. They are merged by `message.id`, also across files and resumed sessions, so a reply is counted once.
2. Cache writes kept for 1 hour cost 2x the input price and those kept for 5 minutes cost 1.25x. The logs record which is which, and each is priced separately. Long-context rates are applied where a model has them.
3. Subagent replies count towards tokens, cost and tool calls, but not towards the context reading of the main conversation.
4. The logs do not say how much of your Pro or Max quota is left, so this page does not guess. Run `/usage` in Claude Code for that.

## Try it with made-up data

```bash
python demo/make_demo_logs.py ./demo-data
python -m claude_usage --claude-dir ./demo-data
```

## Related projects

- [Antigravity Usage](https://github.com/andreagiro102-blip/antigravity-usage): a similar dashboard for Google Antigravity.
- [Claude Code Wrapped](https://github.com/andreagiro102-blip/claude-wrapped): a year in review for Claude Code ([demo](https://andreagiro102-blip.github.io/claude-wrapped/demo.html)).

## Development

```bash
python -m unittest discover -s tests -t . -v
```

```text
claude_usage/
  scan.py        incremental (mtime_ns, size) scanner & cross-file deduplicator
  pricing.py     Claude API list prices, 1h/5m cache TTL rates & context limits
  metrics.py     5H/7D rolling windows, context curves, tools, models & projects
  dashboard.py   the page: HTML, CSS and JavaScript in one template
  server.py      local HTTP server and JSON API
  config.py      persisted user thresholds & refresh settings (~/.claude-usage/config.json)
  cli.py         CLI entry point (live server, --status, --json, --snapshot)
  fonts/         Inter (SIL OFL 1.1), embedded in the page
```

## Privacy and security

The program makes no outbound requests. Its server listens on `127.0.0.1` unless you pass `--host`. There is no password, so with `--host 0.0.0.0` anyone on your network can open the page.

Websites open in your browser cannot read the dashboard or change its settings. The server answers only to IP addresses, `localhost`, the `--host` name and, when it is open to the network, your computer's name. If you reach it by another name, add that name with `--allow-host`.

A snapshot or JSON export contains session titles, project names and git branches, but no prompts or replies. Use `--hide-projects` before sharing one.

## License

[MIT](LICENSE). Unofficial project, not affiliated with or endorsed by Anthropic.
