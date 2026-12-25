"""Command-line interface for Claude Usage."""

from __future__ import annotations

import argparse
import json
import threading
import webbrowser
from pathlib import Path

from . import __version__
from .config import load_config
from .dashboard import render_dashboard_html
from .metrics import VALID_RANGES, compute_dashboard_data
from .pricing import load_custom_prices
from .scan import ClaudeScanner, default_claude_dir
from .server import DashboardState, create_server, host_name


def _fmt_tokens(n: int) -> str:
    if n >= 1_000_000_000:
        return f"{n / 1_000_000_000:.2f}B"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.2f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return str(n)


def _bar(pct: float, width: int = 24) -> str:
    clamped = max(0.0, min(100.0, pct))
    filled = int(round((clamped / 100.0) * width))
    return "#" * filled + "-" * (width - filled)


def print_terminal_status(data: dict) -> None:
    s = data["summary"]
    w = data["windows"]
    fh = w["five_hour"]
    wk = w["weekly"]
    ctx = data["active_context"]
    rk = data["meta"]["range"].upper()

    print(f"\nClaude Usage v{__version__}  |  Range: {rk}")
    print("=" * 74)

    print(
        f"API-Equiv Cost : ${s['total_cost']:.2f}  "
        f"(Cache saved ${s['cache_savings']:.2f} | {s['cache_hit_rate']:.1f}% cache hit)"
    )
    think_str = f" · {_fmt_tokens(s['thinking_tokens'])} thinking" if s.get("thinking_tokens") else ""
    print(
        f"Total Tokens   : {_fmt_tokens(s['total_tokens'])}  "
        f"({s['range_steps']:,} steps · {s['range_sessions']} sessions · {s['range_tool_calls']:,} tools{think_str})"
    )

    print("-" * 74)
    print(
        f"5H Window      : {_fmt_tokens(fh['tokens_used']):>9} tokens  "
        f"({fh['steps']:,} steps · {_fmt_tokens(int(fh['burn_tok_per_min']))} tok/min · ${fh['cost']:.2f})"
    )
    print(
        f"7D Window      : {_fmt_tokens(wk['tokens_used']):>9} tokens  "
        f"({wk['steps']:,} steps · {_fmt_tokens(int(wk['avg_tok_per_day']))}/day · ${wk['cost']:.2f})"
    )
    print("Official Quota : Run /usage in Claude Code for Pro/Max % remaining")

    print("-" * 74)
    if ctx:
        print(
            f"Context Window : [{_bar(ctx['current_pct'])}] {ctx['current_pct']:5.1f}%  "
            f"({_fmt_tokens(ctx['current_context'])} / {_fmt_tokens(ctx['context_limit'])})"
        )
        print(
            f"  Session      : {ctx['title'][:42]}  ({ctx['model_label']}, {ctx['compactions']} compactions)"
        )
    else:
        print("Context Window : No Claude sessions with token telemetry found")

    print("\nSessions Started:")
    for r in data["session_starts"]:
        print(
            f"  {r['kind'].capitalize():<18} {_fmt_tokens(r['total_tokens']):>9} tokens     "
            f"${r['cost']:>8.2f} ({r['cost_share']:5.1f}%)  [{r['sessions']} sessions]"
        )

    print("\nTokens by Type:")
    for t in data["token_types"]:
        extra = f"  [{t['detail']}]" if t.get("detail") else ""
        print(
            f"  {t['label']:<18} {_fmt_tokens(t['tokens']):>9} ({t['token_share']:5.1f}%)   "
            f"${t['cost']:>8.2f} ({t['cost_share']:5.1f}%){extra}"
        )

    if data["models"]:
        print("\nTop Models:")
        for m in data["models"][:6]:
            print(
                f"  {m['label']:<22} {_fmt_tokens(m['total_tokens']):>9}   "
                f"In:{_fmt_tokens(m['input_tokens']):>6}  CR:{_fmt_tokens(m['cache_read_tokens']):>8}  "
                f"CW:{_fmt_tokens(m['cache_write_tokens']):>7}  Out:{_fmt_tokens(m['output_tokens']):>7}   ${m['total_cost']:>7.2f}"
            )

    if data.get("tools"):
        top_tools = ", ".join(f"{t['name']} ({t['calls']})" for t in data["tools"][:5])
        print(f"\nTop Tools      : {top_tools}")
    print()


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="claude-usage",
        description="Local dashboard for Claude Code: what your usage would cost at API prices, where the tokens go, and how full the context window is.",
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    p.add_argument(
        "--claude-dir",
        type=Path,
        default=None,
        help=f"Path to Claude Code config directory (default: {default_claude_dir()})",
    )
    p.add_argument(
        "--range",
        dest="range_key",
        choices=VALID_RANGES,
        default="7d",
        help="Initial time range for metrics (default: 7d)",
    )
    p.add_argument("--port", type=int, default=8766, help="Local HTTP server port (default: 8766)")
    p.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    p.add_argument(
        "--allow-host",
        action="append",
        default=[],
        metavar="NAME",
        help="Also answer to this host name, for example behind a proxy (repeatable)",
    )
    p.add_argument("--no-open", action="store_true", help="Do not automatically open the browser")
    p.add_argument("--status", action="store_true", help="Print a terminal usage summary and exit")
    p.add_argument("--json", action="store_true", help="Print the full usage metrics as JSON and exit")
    p.add_argument(
        "--snapshot",
        type=Path,
        default=None,
        help="Write a self-contained static HTML dashboard snapshot to this path and exit",
    )
    p.add_argument("--hide-projects", action="store_true", help="Anonymize project names, branches, and session titles")
    p.add_argument("--prices", type=Path, default=None, help="Path to custom JSON model pricing overrides")
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    for name in args.allow_host:
        if not host_name(name):
            parser.error(f"--allow-host expects a plain name such as usage.example.com, not {name!r}")

    specs = load_custom_prices(args.prices)
    cfg = load_config()

    scanner = ClaudeScanner(args.claude_dir)

    if args.status or args.json or args.snapshot is not None:
        scan = scanner.scan()
        data = compute_dashboard_data(
            scan=scan,
            config=cfg,
            range_key=args.range_key,
            specs=specs,
            hide_projects=args.hide_projects,
        )
        if args.json:
            print(json.dumps(data, indent=2, ensure_ascii=False))
            return 0
        if args.snapshot is not None:
            all_ranges = {
                rk: compute_dashboard_data(
                    scan=scan,
                    config=cfg,
                    range_key=rk,
                    specs=specs,
                    hide_projects=args.hide_projects,
                )
                for rk in VALID_RANGES
            }
            html = render_dashboard_html(
                initial_data=all_ranges,
                default_range=args.range_key,
                live_mode=False,
            )
            args.snapshot.parent.mkdir(parents=True, exist_ok=True)
            args.snapshot.write_text(html, encoding="utf-8")
            print(f"Wrote static dashboard snapshot to {args.snapshot.resolve()}")
            return 0
        print_terminal_status(data)
        return 0

    state = DashboardState(
        scanner=scanner,
        config=cfg,
        specs=specs,
        hide_projects=args.hide_projects,
    )
    server = create_server(args.host, args.port, state, default_range=args.range_key, allow_hosts=args.allow_host)
    actual_port = server.server_address[1]
    url = f"http://{args.host}:{actual_port}/"

    print(f"Claude Usage v{__version__}")
    print(f"  Dashboard : {url}")
    print(f"  Data dir  : {scanner.claude_dir}")
    print("  Press Ctrl+C to stop.\n")

    if not args.no_open:
        threading.Timer(0.35, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
    return 0
