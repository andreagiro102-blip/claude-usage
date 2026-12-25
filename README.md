# Claude Usage

A local web page that shows what your Claude Code usage would cost at API prices, which tokens, models and projects that cost comes from, and how full your context window is. It reads the logs Claude Code already keeps in `~/.claude/projects` and updates while you work.

[Live demo](https://andreagiro102-blip.github.io/claude-usage/) · [Video](assets/demo.mp4) · [![CI](https://github.com/andreagiro102-blip/claude-usage/actions/workflows/ci.yml/badge.svg)](https://github.com/andreagiro102-blip/claude-usage/actions)

<img src="assets/demo.gif" alt="The week's cost counting up, the cost per day, each token type's share of tokens and cost, then the context gauge filling up" width="760">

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

- **Cost.** The large number is what the range you choose would cost at API list prices, next to what it would have been without prompt caching. The chart splits each day by token type; switch it to tokens if you prefer.
- **Last 5 hours, 7 days and context now.** Cost, tokens and pace for the two rolling windows, when the oldest activity drops out of each, and how full the current session is.
- **What the tokens were, and what they cost.** Two bars compare each token type's share of tokens with its share of cost. Below them, cost by model and project, tool calls, and time of day.
- **Interactive and automated sessions.** Cost and tokens of sessions you opened yourself, next to those started by `claude -p`, the Agent SDK or the GitHub Action. The same project can have both.
- **Context.** How full the context window is. It turns amber at 70% and red at 85%; you can change both in Settings. The browser tab shows it too. The page follows whichever session was active last, until you pick one from the menu or the session list.
- **Context at each step.** One point per reply from Claude, with a dotted line where the conversation was compacted. Subagents have their own context, so they are counted in the cost but left out of this chart.
- **Recent sessions.** Search, or filter to live, automated or compacted ones. Click a session to see its context.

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
API-Equiv Cost : $96.02  (Cache saved $206.84 | 89.7% cache hit)
Total Tokens   : 65.00M  (607 steps · 27 sessions · 827 tools · 380.4K thinking)
--------------------------------------------------------------------------
5H Window      :    10.47M tokens  (120 steps · 95.2K tok/min · $18.24)
7D Window      :    65.00M tokens  (607 steps · 9.29M/day · $96.02)
Official Quota : Run /usage in Claude Code for Pro/Max % remaining
--------------------------------------------------------------------------
Context Window : [####--------------------]  16.0%  (160.0K / 1.00M)
  Session      : Refactor streaming SSE pipeline & backpres  (Claude Opus 5.5, 2 compactions)

Sessions Started:
  Interactive           47.54M tokens     $   70.06 ( 73.0%)  [18 sessions]
  Automated             17.47M tokens     $   25.96 ( 27.0%)  [9 sessions]

Tokens by Type:
  Cache Read            57.20M ( 88.0%)   $   14.76 ( 15.4%)
  Cache Write            6.50M ( 10.0%)   $   54.45 ( 56.7%)  [1h TTL 91% · 5m 9%]
  Input (Uncached)       84.0K (  0.1%)   $    0.35 (  0.4%)
  Output                 1.21M (  1.9%)   $   26.47 ( 27.6%)  [31% thinking]

Top Models:
  Claude Opus 5.5           35.54M   In: 39.9K  CR:  31.52M  CW:  3.35M  Out: 635.0K   $  45.17
  Claude Opus 5              8.74M   In: 14.7K  CR:   7.44M  CW:  1.08M  Out: 203.3K   $  19.34
  Claude Fable 5.2           7.01M   In:  8.1K  CR:   6.23M  CW: 641.8K  Out: 127.2K   $  16.37
  Claude Sonnet 4.6         13.24M   In: 17.5K  CR:  11.61M  CW:  1.37M  Out: 239.3K   $  15.12
  Claude Haiku 5.5          476.3K   In:  3.8K  CR:  396.0K  CW:  67.2K  Out:   9.3K   $   0.02

Top Tools      : Read (179), Bash (166), Edit (154), Grep (129), Write (77)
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
4. A session counts as automated by how it was first started, even if you resume it by hand later. The logs do not say whether a timer or a person ran `claude -p`. Sessions from logs without this field are listed as not recorded.
5. The logs do not say how much of your Pro or Max quota is left, so this page does not guess. Run `/usage` in Claude Code for that.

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
