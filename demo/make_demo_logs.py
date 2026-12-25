"""Generate realistic, 100% synthetic Claude Code transcripts for demos and screenshots.

Usage:
    python demo/make_demo_logs.py /path/to/demo_claude_dir
"""

from __future__ import annotations

import argparse
import json
import random
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

PROJECTS = [
    ("atlas-engine", "/Users/dev/projects/atlas-engine", "feat/streaming-cache"),
    ("studio-ui", "/Users/dev/projects/studio-ui", "redesign/editorial-tokens"),
    ("vector-sync", "/Users/dev/projects/vector-sync", "main"),
    ("billing-api", "/Users/dev/projects/billing-api", "fix/idempotency-keys"),
    ("docs-kit", "/Users/dev/projects/docs-kit", "chore/mdx-v3"),
]

MODELS = [
    ("claude-opus-5-5", 0.44),
    ("claude-sonnet-4-6", 0.24),
    ("claude-opus-5", 0.14),
    ("claude-fable-5-2", 0.10),
    ("claude-haiku-5-5", 0.08),
]

TOOLS = [
    ("Read", 0.24),
    ("Edit", 0.20),
    ("Bash", 0.19),
    ("Grep", 0.12),
    ("Write", 0.08),
    ("Glob", 0.07),
    ("Agent", 0.04),
    ("WebSearch", 0.03),
    ("mcp__github__list_pull_requests", 0.03),
]

SESSION_TITLES = [
    "Refactor streaming SSE pipeline & backpressure",
    "Implement 1h/5m prompt cache telemetry breakdown",
    "Migrate auth middleware to Ed25519 tokens",
    "Optimize SQLite WAL checkpoint contention",
    "Design warm editorial SVG chart tooltips",
    "Add graceful worker pool drain on SIGTERM",
    "Debug WebSocket reconnect storm under load",
    "Build automated snapshot regression suite",
    "Profile memory pressure in HNSW indexer",
    "Add Obsidian & Parchment theme tokens",
    "Fix race condition in incremental log watcher",
    "Audit subagent token accounting and isolation",
]


# Run by a script with `claude -p`, in the same projects as the interactive ones
AUTOMATED_TITLES = [
    "Nightly dependency audit",
    "Triage new error reports",
    "Summarize yesterday's merged changes",
    "Check docs for broken links",
]


def _weighted_choice(rng: random.Random, items: list[tuple[str, float]]) -> str:
    r = rng.random()
    acc = 0.0
    for val, w in items:
        acc += w
        if r <= acc:
            return val
    return items[0][0]


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _write_session(
    proj_dir: Path,
    session_id: str,
    title: str,
    cwd: str,
    branch: str,
    model: str,
    start_ts: datetime,
    num_turns: int,
    rng: random.Random,
    compactions: int = 0,
    with_subagent: bool = False,
    entrypoint: str = "cli",
) -> datetime:
    proj_dir.mkdir(parents=True, exist_ok=True)
    t_path = proj_dir / f"{session_id}.jsonl"

    cur_ts = start_ts
    ctx = rng.randint(24_000, 48_000)
    compact_at: set[int] = set()
    if compactions > 0 and num_turns >= 12:
        interval = num_turns // (compactions + 1)
        for c in range(1, compactions + 1):
            compact_at.add(interval * c)

    lines: list[str] = [
        json.dumps({"type": "ai-title", "aiTitle": title, "sessionId": session_id})
    ]

    for i in range(num_turns):
        if i == 0 or (i % 6 == 0):
            lines.append(
                json.dumps(
                    {
                        "type": "user",
                        "uuid": str(uuid.UUID(int=rng.getrandbits(128), version=4)),
                        "sessionId": session_id,
                        "cwd": cwd,
                        "gitBranch": branch,
                        "version": "2.1.332",
                        "entrypoint": entrypoint,
                        "timestamp": _iso(cur_ts),
                        "origin": {"kind": "human"},
                        "message": {"role": "user", "content": "Synthetic demo prompt"},
                    }
                )
            )
            cur_ts += timedelta(seconds=rng.randint(3, 14))

        if i == 0 or (i - 1) in compact_at:
            inp_tok = rng.randint(120, 680)
            cr_tok = 0
            cw_tok = ctx
            cw1h = int(cw_tok * 0.94)
            cw5m = cw_tok - cw1h
        else:
            delta = rng.randint(4_200, 14_500)
            inp_tok = rng.randint(15, 220)
            cr_tok = ctx
            cw_tok = delta
            cw1h = int(cw_tok * 0.92)
            cw5m = cw_tok - cw1h
            ctx += delta

        out_tok = rng.randint(420, 3_600)
        think_tok = int(out_tok * rng.uniform(0.18, 0.45)) if "haiku" not in model else 0
        msg_id = f"msg_{uuid.UUID(int=rng.getrandbits(128), version=4).hex[:20]}"

        # Pick 1–3 realistic tool calls for this assistant turn
        n_tools = rng.choices([0, 1, 2, 3], weights=[0.18, 0.42, 0.28, 0.12])[0]
        content_blocks = [{"type": "thinking", "thinking": "..."}]
        for _ in range(n_tools):
            tname = _weighted_choice(rng, TOOLS)
            content_blocks.append(
                {"type": "tool_use", "id": f"toolu_{uuid.UUID(int=rng.getrandbits(128), version=4).hex[:14]}", "name": tname, "input": {}}
            )

        # Simulate Claude Code emitting two lines for the same message.id (streaming dedup test)
        for chunk_idx, out_val in enumerate((max(10, out_tok // 3), out_tok)):
            lines.append(
                json.dumps(
                    {
                        "type": "assistant",
                        "uuid": str(uuid.UUID(int=rng.getrandbits(128), version=4)),
                        "sessionId": session_id,
                        "cwd": cwd,
                        "gitBranch": branch,
                        "version": "2.1.332",
                        "entrypoint": entrypoint,
                        "isSidechain": False,
                        "timestamp": _iso(cur_ts + timedelta(seconds=chunk_idx * 2)),
                        "message": {
                            "id": msg_id,
                            "model": model,
                            "role": "assistant",
                            "content": content_blocks if chunk_idx == 1 else [{"type": "thinking", "thinking": "..."}],
                            "usage": {
                                "input_tokens": inp_tok,
                                "output_tokens": out_val,
                                "cache_read_input_tokens": cr_tok,
                                "cache_creation_input_tokens": cw_tok,
                                "cache_creation": {
                                    "ephemeral_5m_input_tokens": cw5m,
                                    "ephemeral_1h_input_tokens": cw1h,
                                },
                                "output_tokens_details": {"thinking_tokens": think_tok},
                            },
                        },
                    }
                )
            )

        cur_ts += timedelta(seconds=rng.randint(18, 65))

        if i in compact_at:
            post_ctx = rng.randint(18_000, 29_000)
            trigger = "auto" if (sorted(compact_at).index(i) % 2 == 0) else "manual"
            lines.append(
                json.dumps(
                    {
                        "type": "system",
                        "subtype": "compact_boundary",
                        "uuid": str(uuid.UUID(int=rng.getrandbits(128), version=4)),
                        "sessionId": session_id,
                        "cwd": cwd,
                        "gitBranch": branch,
                        "timestamp": _iso(cur_ts),
                        "compactMetadata": {
                            "trigger": trigger,
                            "preTokens": ctx,
                            "postTokens": post_ctx,
                            "cumulativeDroppedTokens": max(0, ctx - post_ctx),
                        },
                    }
                )
            )
            ctx = post_ctx
            cur_ts += timedelta(seconds=rng.randint(12, 30))

    t_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    if with_subagent:
        sub_dir = proj_dir / session_id / "subagents"
        sub_dir.mkdir(parents=True, exist_ok=True)
        sub_lines = []
        sub_ts = start_ts + timedelta(minutes=6)
        for s_i in range(4):
            sub_lines.append(
                json.dumps(
                    {
                        "type": "assistant",
                        "uuid": str(uuid.UUID(int=rng.getrandbits(128), version=4)),
                        "sessionId": session_id,
                        "cwd": cwd,
                        "isSidechain": True,
                        "entrypoint": entrypoint,
                        "timestamp": _iso(sub_ts),
                        "message": {
                            "id": f"msg_sub_{session_id[:6]}_{s_i}",
                            "model": "claude-haiku-5-5",
                            "content": [{"type": "tool_use", "id": f"tu_sub_{session_id[:6]}_{s_i}", "name": "Grep", "input": {}}],
                            "usage": {
                                "input_tokens": 240,
                                "output_tokens": 580,
                                "cache_read_input_tokens": 18_000 + s_i * 4_500,
                                "cache_creation_input_tokens": 4_200,
                                "cache_creation": {"ephemeral_5m_input_tokens": 4_200, "ephemeral_1h_input_tokens": 0},
                            },
                        },
                    }
                )
            )
            sub_ts += timedelta(seconds=15)
        (sub_dir / f"agent-{session_id[:8]}.jsonl").write_text("\n".join(sub_lines) + "\n", encoding="utf-8")

    return cur_ts


def generate_demo_data(out_dir: Path, seed: int = 42, now: datetime | None = None) -> dict:
    rng = random.Random(seed)
    auto_rng = random.Random(seed + 1)  # separate, so token counts stay as they were
    ref_now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    projects_dir = out_dir / "projects"
    projects_dir.mkdir(parents=True, exist_ok=True)

    total_sessions = 0

    def add_session(
        title: str,
        proj_idx: int,
        model: str,
        start_ts: datetime,
        turns: int,
        compactions: int = 0,
        with_subagent: bool = False,
        entrypoint: str = "cli",
    ) -> None:
        nonlocal total_sessions
        slug, cwd, branch = PROJECTS[proj_idx]
        sid = str(uuid.UUID(int=rng.getrandbits(128), version=4))
        _write_session(
            projects_dir / f"Users-dev-projects-{slug}",
            sid,
            title,
            cwd,
            branch,
            model,
            start_ts,
            turns,
            rng,
            compactions=compactions,
            with_subagent=with_subagent,
            entrypoint=entrypoint,
        )
        total_sessions += 1

    # 1. Flagship live active session right now with 2 compactions (1 manual, 1 auto) + subagent
    add_session(
        title="Refactor streaming SSE pipeline & backpressure",
        proj_idx=0,
        model="claude-opus-5-5",
        start_ts=ref_now - timedelta(minutes=42),
        turns=44,
        compactions=2,
        with_subagent=True,
    )

    # 2. Recent active sessions in the last 4 hours (populates 5H rolling window nicely)
    recent_specs = [
        ("Design warm editorial SVG chart tooltips", 1, "claude-sonnet-4-6", 130, 28, 1, True),
        ("Implement 1h/5m prompt cache telemetry breakdown", 0, "claude-opus-5", 205, 22, 1, False),
        ("Debug WebSocket reconnect storm under load", 2, "claude-fable-5-2", 260, 18, 0, False),
    ]
    for title, pidx, model, mins_ago, turns, comps, sub in recent_specs:
        add_session(title, pidx, model, ref_now - timedelta(minutes=mins_ago), turns, compactions=comps, with_subagent=sub)

    # 3. Historical sessions over the last 30 days
    for day_ago in range(1, 30):
        sessions_today = rng.randint(2, 4)
        for _ in range(sessions_today):
            hour = rng.choice([9, 10, 11, 14, 15, 16, 17, 19, 21, 22, 23])
            start = (ref_now - timedelta(days=day_ago)).replace(
                hour=hour, minute=rng.randint(0, 50), second=0, microsecond=0
            )
            pidx = rng.randrange(len(PROJECTS))
            model = _weighted_choice(rng, MODELS)
            turns = rng.randint(10, 32)
            comps = 1 if turns >= 22 and rng.random() < 0.55 else 0
            title = rng.choice(SESSION_TITLES)
            sub = rng.random() < 0.18
            automated = auto_rng.random() < 0.4
            if automated:
                title = auto_rng.choice(AUTOMATED_TITLES)
            add_session(title, pidx, model, start, turns, compactions=comps, with_subagent=sub, entrypoint="sdk-cli" if automated else "cli")

    (out_dir / "settings.json").write_text(json.dumps({"cleanupPeriodDays": 30}, indent=2), encoding="utf-8")
    return {"output_dir": str(out_dir), "sessions": total_sessions}


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate synthetic Claude Code logs for demo/testing.")
    parser.add_argument("output_dir", type=Path, help="Target directory for synthetic Claude data")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    args = parser.parse_args()
    info = generate_demo_data(args.output_dir, seed=args.seed)
    print(f"Generated {info['sessions']} synthetic Claude sessions in {info['output_dir']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
