"""Metrics aggregation for Claude Usage: context windows, rolling windows, cache TTLs, tools & costs."""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timedelta, timezone

from .config import DashboardConfig
from .pricing import (
    MODEL_SPECS,
    ModelSpec,
    calculate_cost,
    context_limit_for_model,
    prettify_model_name,
)
from .scan import ScanResult, SessionRecord, TokenStep, start_kind

VALID_RANGES = ("5h", "24h", "7d", "30d", "all")

# Harmonious semantic token colors (editorial terracotta / seafoam / slate-indigo / warm gold)
COLOR_CACHE_READ = "#2EB8A6"
COLOR_CACHE_WRITE = "#DF7A57"
COLOR_INPUT = "#7B89E6"
COLOR_OUTPUT = "#E8B04A"


def _range_cutoff(range_key: str, now: datetime) -> datetime | None:
    if range_key == "5h":
        return now - timedelta(hours=5)
    if range_key == "24h":
        return now - timedelta(hours=24)
    if range_key == "7d":
        return now - timedelta(days=7)
    if range_key == "30d":
        return now - timedelta(days=30)
    return None


def _iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _tool_category(name: str) -> str:
    low = name.lower()
    if low.startswith("mcp__"):
        return "mcp"
    if low in ("bash", "powershell", "terminal"):
        return "shell"
    if low in ("read", "edit", "write", "multiedit", "notebookedit"):
        return "files"
    if low in ("grep", "glob", "ls", "find"):
        return "search"
    if low in ("agent", "task", "subagent"):
        return "agent"
    if low in ("websearch", "webfetch"):
        return "web"
    return "other"


def _pretty_tool_name(name: str) -> str:
    if name.startswith("mcp__"):
        parts = name.split("__")
        if len(parts) >= 3:
            return f"MCP · {parts[1]}:{parts[2]}"
        return f"MCP · {parts[-1]}"
    return name


def compute_dashboard_data(
    scan: ScanResult,
    config: DashboardConfig,
    range_key: str = "7d",
    specs: dict[str, ModelSpec] | None = None,
    hide_projects: bool = False,
    now: datetime | None = None,
) -> dict:
    """Compute the full JSON-serializable telemetry payload for the dashboard and CLI."""
    catalog = specs if specs is not None else MODEL_SPECS
    rk = range_key if range_key in VALID_RANGES else "7d"
    ref_now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    local_tz = datetime.now().astimezone().tzinfo or timezone.utc
    local_now = ref_now.astimezone(local_tz)
    cutoff = _range_cutoff(rk, ref_now)

    # Flatten all steps across all sessions
    all_steps: list[tuple[SessionRecord, TokenStep]] = []
    for sess in scan.sessions.values():
        for st in sess.steps:
            all_steps.append((sess, st))
    all_steps.sort(key=lambda pair: (pair[1].timestamp, pair[1].step_index))

    # --- 1. Exact Rolling Usage Windows (5H & 7D, evaluated against ref_now) ---
    five_h_cutoff = ref_now - timedelta(hours=5)
    one_h_cutoff = ref_now - timedelta(hours=1)
    weekly_cutoff = ref_now - timedelta(days=7)

    five_h_input = five_h_cache = five_h_cw = five_h_output = five_h_tokens = five_h_steps = 0
    five_h_cost = 0.0
    five_h_sessions: set[str] = set()
    oldest_5h_ts: datetime | None = None

    one_h_tokens = 0
    oldest_1h_ts: datetime | None = None

    weekly_input = weekly_cache = weekly_cw = weekly_output = weekly_tokens = weekly_steps = 0
    weekly_cost = 0.0
    weekly_sessions: set[str] = set()
    oldest_weekly_ts: datetime | None = None

    for sess, st in all_steps:
        tot_tok = st.input_tokens + st.cache_read_tokens + st.cache_write_tokens + st.output_tokens
        in_5h = st.timestamp >= five_h_cutoff
        in_7d = st.timestamp >= weekly_cutoff
        if not in_5h and not in_7d:
            continue

        cb_w = calculate_cost(
            st.raw_model,
            st.input_tokens,
            st.cache_read_tokens,
            st.output_tokens,
            catalog,
            cache_write_tokens=st.cache_write_tokens,
            cache_write_5m_tokens=st.cache_write_5m_tokens,
            cache_write_1h_tokens=st.cache_write_1h_tokens,
        )

        if in_5h:
            five_h_input += st.input_tokens
            five_h_cache += st.cache_read_tokens
            five_h_cw += st.cache_write_tokens
            five_h_output += st.output_tokens
            five_h_tokens += tot_tok
            five_h_cost += cb_w.total_cost
            five_h_steps += 1
            five_h_sessions.add(sess.session_id)
            if oldest_5h_ts is None or st.timestamp < oldest_5h_ts:
                oldest_5h_ts = st.timestamp

        if st.timestamp >= one_h_cutoff:
            one_h_tokens += tot_tok
            if oldest_1h_ts is None or st.timestamp < oldest_1h_ts:
                oldest_1h_ts = st.timestamp

        if in_7d:
            weekly_input += st.input_tokens
            weekly_cache += st.cache_read_tokens
            weekly_cw += st.cache_write_tokens
            weekly_output += st.output_tokens
            weekly_tokens += tot_tok
            weekly_cost += cb_w.total_cost
            weekly_steps += 1
            weekly_sessions.add(sess.session_id)
            if oldest_weekly_ts is None or st.timestamp < oldest_weekly_ts:
                oldest_weekly_ts = st.timestamp

    if one_h_tokens > 0 and oldest_1h_ts is not None:
        elapsed_min = max(5.0, (ref_now - oldest_1h_ts).total_seconds() / 60.0)
        burn_tok_per_min = one_h_tokens / elapsed_min
    elif five_h_tokens > 0 and oldest_5h_ts is not None:
        elapsed_min = max(15.0, (ref_now - oldest_5h_ts).total_seconds() / 60.0)
        burn_tok_per_min = five_h_tokens / elapsed_min
    else:
        burn_tok_per_min = 0.0

    oldest_5h_drops_sec = (
        max(0, int((oldest_5h_ts + timedelta(hours=5) - ref_now).total_seconds()))
        if oldest_5h_ts is not None
        else 0
    )
    oldest_weekly_drops_sec = (
        max(0, int((oldest_weekly_ts + timedelta(days=7) - ref_now).total_seconds()))
        if oldest_weekly_ts is not None
        else 0
    )
    weekly_elapsed_days = (
        max(1.0, (ref_now - oldest_weekly_ts).total_seconds() / 86400.0)
        if oldest_weekly_ts is not None
        else 1.0
    )
    avg_tok_per_day = weekly_tokens / weekly_elapsed_days if weekly_tokens > 0 else 0.0

    # --- 2. Range-Filtered Totals, Models, Tools, Hourly Rhythm, Timeline, Workspaces ---
    tot_input = tot_cache = tot_cw = tot_cw5 = tot_cw1h = tot_output = tot_thinking = 0
    tot_input_cost = tot_cache_cost = tot_cw_cost = tot_cw5_cost = tot_cw1h_cost = tot_output_cost = 0.0
    tot_cost = tot_uncached_equiv = 0.0
    subagent_steps = subagent_tokens = 0
    subagent_cost = 0.0
    range_steps = range_tool_calls = range_prompts = 0
    unpriced_models: set[str] = set()
    active_session_ids: set[str] = set()

    model_agg: dict[str, dict] = {}
    ws_agg: dict[str, dict] = {}
    start_agg = {k: {"sessions": set(), "steps": 0, "tokens": 0, "cost": 0.0} for k in ("interactive", "automated", "unknown")}
    tool_counts: dict[str, int] = {}
    hourly_rhythm = [0] * 24
    hourly_cost = [0.0] * 24
    timeline_buckets: dict[str, dict] = {}

    use_hourly = rk in ("5h", "24h")
    if rk == "5h":
        for h in range(5, -1, -1):
            bdt = (local_now - timedelta(hours=h)).replace(minute=0, second=0, microsecond=0)
            key = bdt.strftime("%Y-%m-%d %H:00")
            timeline_buckets[key] = _empty_bucket(key, bdt.strftime("%H:00"))
    elif rk == "24h":
        for h in range(23, -1, -1):
            bdt = (local_now - timedelta(hours=h)).replace(minute=0, second=0, microsecond=0)
            key = bdt.strftime("%Y-%m-%d %H:00")
            timeline_buckets[key] = _empty_bucket(key, bdt.strftime("%H:00"))
    elif rk in ("7d", "30d"):
        days = 7 if rk == "7d" else 30
        for d in range(days - 1, -1, -1):
            bdt = (local_now - timedelta(days=d)).date()
            key = bdt.isoformat()
            timeline_buckets[key] = _empty_bucket(key, bdt.strftime("%b %d"))

    for sess, st in all_steps:
        if cutoff is not None and st.timestamp < cutoff:
            continue
        range_steps += 1
        active_session_ids.add(sess.session_id)

        cb = calculate_cost(
            st.raw_model,
            st.input_tokens,
            st.cache_read_tokens,
            st.output_tokens,
            catalog,
            cache_write_tokens=st.cache_write_tokens,
            cache_write_5m_tokens=st.cache_write_5m_tokens,
            cache_write_1h_tokens=st.cache_write_1h_tokens,
        )
        if not cb.priced and st.model != "unknown":
            unpriced_models.add(st.model)

        step_total_tokens = st.input_tokens + st.cache_read_tokens + st.cache_write_tokens + st.output_tokens

        tot_input += st.input_tokens
        tot_cache += st.cache_read_tokens
        tot_cw += st.cache_write_tokens
        tot_cw5 += st.cache_write_5m_tokens
        tot_cw1h += st.cache_write_1h_tokens
        tot_output += st.output_tokens
        tot_thinking += st.thinking_tokens
        tot_input_cost += cb.input_cost
        tot_cache_cost += cb.cache_read_cost
        tot_cw_cost += cb.cache_write_cost
        tot_cw5_cost += cb.cache_write_5m_cost
        tot_cw1h_cost += cb.cache_write_1h_cost
        tot_output_cost += cb.output_cost
        tot_cost += cb.total_cost
        tot_uncached_equiv += cb.uncached_equivalent_cost

        sa = start_agg[start_kind(sess.entrypoint)]
        sa["sessions"].add(sess.session_id)
        sa["steps"] += 1
        sa["tokens"] += step_total_tokens
        sa["cost"] += cb.total_cost

        if st.is_sidechain:
            subagent_steps += 1
            subagent_tokens += step_total_tokens
            subagent_cost += cb.total_cost

        # Tool calls
        step_tools = len(st.tools)
        range_tool_calls += step_tools
        for tname in st.tools.values():
            tool_counts[tname] = tool_counts.get(tname, 0) + 1

        # Per-model
        m = st.model
        if m not in model_agg:
            spec = catalog.get(m)
            model_agg[m] = {
                "id": m,
                "label": spec.label if spec else prettify_model_name(m),
                "tier": spec.tier if spec else ("opus" if "opus" in m else "fable" if "fable" in m else "sonnet" if "sonnet" in m else "haiku" if "haiku" in m else "other"),
                "context_limit": context_limit_for_model(st.raw_model, catalog),
                "steps": 0,
                "input_tokens": 0,
                "cache_read_tokens": 0,
                "cache_write_tokens": 0,
                "cache_write_5m_tokens": 0,
                "cache_write_1h_tokens": 0,
                "output_tokens": 0,
                "thinking_tokens": 0,
                "total_tokens": 0,
                "input_cost": 0.0,
                "cache_read_cost": 0.0,
                "cache_write_cost": 0.0,
                "output_cost": 0.0,
                "total_cost": 0.0,
                "_uncached_equiv": 0.0,
                "cache_savings": 0.0,
                "priced": cb.priced,
            }
        ma = model_agg[m]
        ma["steps"] += 1
        ma["input_tokens"] += st.input_tokens
        ma["cache_read_tokens"] += st.cache_read_tokens
        ma["cache_write_tokens"] += st.cache_write_tokens
        ma["cache_write_5m_tokens"] += st.cache_write_5m_tokens
        ma["cache_write_1h_tokens"] += st.cache_write_1h_tokens
        ma["output_tokens"] += st.output_tokens
        ma["thinking_tokens"] += st.thinking_tokens
        ma["total_tokens"] += step_total_tokens
        ma["input_cost"] += cb.input_cost
        ma["cache_read_cost"] += cb.cache_read_cost
        ma["cache_write_cost"] += cb.cache_write_cost
        ma["output_cost"] += cb.output_cost
        ma["total_cost"] += cb.total_cost
        ma["_uncached_equiv"] += cb.uncached_equivalent_cost

        # Per-workspace
        ws_name = "Hidden project" if hide_projects else sess.workspace
        if ws_name not in ws_agg:
            ws_agg[ws_name] = {
                "name": ws_name,
                "sessions": set(),
                "steps": 0,
                "tool_calls": 0,
                "input_tokens": 0,
                "cache_read_tokens": 0,
                "cache_write_tokens": 0,
                "output_tokens": 0,
                "total_tokens": 0,
                "cost": 0.0,
            }
        wa = ws_agg[ws_name]
        wa["sessions"].add(sess.session_id)
        wa["steps"] += 1
        wa["tool_calls"] += step_tools
        wa["input_tokens"] += st.input_tokens
        wa["cache_read_tokens"] += st.cache_read_tokens
        wa["cache_write_tokens"] += st.cache_write_tokens
        wa["output_tokens"] += st.output_tokens
        wa["total_tokens"] += step_total_tokens
        wa["cost"] += cb.total_cost

        # Local time buckets & hourly rhythm
        st_local = st.timestamp.astimezone(local_tz)
        hourly_rhythm[st_local.hour] += 1
        hourly_cost[st_local.hour] += cb.total_cost

        if use_hourly:
            bkey = st_local.strftime("%Y-%m-%d %H:00")
            blabel = st_local.strftime("%H:00")
        else:
            bkey = st_local.date().isoformat()
            blabel = st_local.strftime("%b %d")
        if bkey not in timeline_buckets:
            timeline_buckets[bkey] = _empty_bucket(bkey, blabel)
        tb = timeline_buckets[bkey]
        tb["input_tokens"] += st.input_tokens
        tb["cache_read_tokens"] += st.cache_read_tokens
        tb["cache_write_tokens"] += st.cache_write_tokens
        tb["output_tokens"] += st.output_tokens
        tb["total_tokens"] += step_total_tokens
        tb["input_cost"] += cb.input_cost
        tb["cache_read_cost"] += cb.cache_read_cost
        tb["cache_write_cost"] += cb.cache_write_cost
        tb["output_cost"] += cb.output_cost
        tb["cost"] += cb.total_cost
        tb["steps"] += 1

    for sid in active_session_ids:
        range_prompts += scan.sessions[sid].prompt_count

    tot_cache_savings = max(0.0, tot_uncached_equiv - tot_cost)
    tot_tokens = tot_input + tot_cache + tot_cw + tot_output
    tot_prompt_tokens = tot_input + tot_cache + tot_cw
    cache_hit_rate = (tot_cache / tot_prompt_tokens * 100.0) if tot_prompt_tokens > 0 else 0.0

    def _type_row(key: str, label: str, tokens: int, cost: float, color: str, detail: str = "") -> dict:
        return {
            "type": key,
            "label": label,
            "color": color,
            "detail": detail,
            "tokens": tokens,
            "token_share": round((tokens / tot_tokens * 100.0) if tot_tokens > 0 else 0.0, 2),
            "cost": round(cost, 4),
            "cost_share": round((cost / tot_cost * 100.0) if tot_cost > 0 else 0.0, 2),
            "effective_per_1m": round((cost / (tokens / 1_000_000.0)) if tokens > 0 else 0.0, 3),
        }

    cw_detail = ""
    if tot_cw > 0:
        pct_1h = tot_cw1h / tot_cw * 100.0
        pct_5m = tot_cw5 / tot_cw * 100.0
        cw_detail = f"1h TTL {pct_1h:.0f}% · 5m {pct_5m:.0f}%"

    out_detail = ""
    if tot_thinking > 0 and tot_output > 0:
        pct_think = min(100.0, tot_thinking / tot_output * 100.0)
        out_detail = f"{pct_think:.0f}% thinking"

    token_types = [
        _type_row("cache_read", "Cache Read", tot_cache, tot_cache_cost, COLOR_CACHE_READ),
        _type_row("cache_write", "Cache Write", tot_cw, tot_cw_cost, COLOR_CACHE_WRITE, cw_detail),
        _type_row("input", "Input (Uncached)", tot_input, tot_input_cost, COLOR_INPUT),
        _type_row("output", "Output", tot_output, tot_output_cost, COLOR_OUTPUT, out_detail),
    ]

    # Finalize models
    models_list = []
    for ma in model_agg.values():
        p_tok = ma["input_tokens"] + ma["cache_read_tokens"] + ma["cache_write_tokens"]
        uncached_eq = ma.pop("_uncached_equiv")
        ma["cache_hit_rate"] = round((ma["cache_read_tokens"] / p_tok * 100.0) if p_tok > 0 else 0.0, 1)
        ma["cost_share"] = round((ma["total_cost"] / tot_cost * 100.0) if tot_cost > 0 else 0.0, 2)
        ma["token_share"] = round((ma["total_tokens"] / tot_tokens * 100.0) if tot_tokens > 0 else 0.0, 2)
        ma["cache_savings"] = round(max(0.0, uncached_eq - ma["total_cost"]), 4)
        ma["input_cost"] = round(ma["input_cost"], 4)
        ma["cache_read_cost"] = round(ma["cache_read_cost"], 4)
        ma["cache_write_cost"] = round(ma["cache_write_cost"], 4)
        ma["output_cost"] = round(ma["output_cost"], 4)
        ma["total_cost"] = round(ma["total_cost"], 4)
        models_list.append(ma)
    models_list.sort(key=lambda m: (m["total_cost"], m["total_tokens"]), reverse=True)

    # Finalize tools
    tools_list = [
        {
            "raw_name": raw_name,
            "name": _pretty_tool_name(raw_name),
            "category": _tool_category(raw_name),
            "calls": count,
            "share": round((count / range_tool_calls * 100.0) if range_tool_calls > 0 else 0.0, 1),
        }
        for raw_name, count in sorted(tool_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:14]
    ]

    # Finalize workspaces
    workspaces_list = []
    for wa in ws_agg.values():
        p_tok = wa["input_tokens"] + wa["cache_read_tokens"] + wa["cache_write_tokens"]
        workspaces_list.append(
            {
                "name": wa["name"],
                "sessions": len(wa["sessions"]),
                "steps": wa["steps"],
                "tool_calls": wa["tool_calls"],
                "cache_write_tokens": wa["cache_write_tokens"],
                "total_tokens": wa["total_tokens"],
                "cost": round(wa["cost"], 4),
                "cost_share": round((wa["cost"] / tot_cost * 100.0) if tot_cost > 0 else 0.0, 1),
                "cache_hit_rate": round((wa["cache_read_tokens"] / p_tok * 100.0) if p_tok > 0 else 0.0, 1),
            }
        )
    workspaces_list.sort(key=lambda w: (w["cost"], w["total_tokens"]), reverse=True)

    # Finalize how sessions were started; "unknown" (older logs) only when there is any
    session_starts = [
        {
            "kind": kind,
            "sessions": len(sa["sessions"]),
            "steps": sa["steps"],
            "total_tokens": sa["tokens"],
            "cost": round(sa["cost"], 4),
            "cost_share": round((sa["cost"] / tot_cost * 100.0) if tot_cost > 0 else 0.0, 1),
        }
        for kind, sa in start_agg.items()
        if kind != "unknown" or sa["steps"]
    ]

    # Finalize timeline
    timeline = [timeline_buckets[k] for k in sorted(timeline_buckets.keys())]
    for tb in timeline:
        for k in ("input_cost", "cache_read_cost", "cache_write_cost", "output_cost", "cost"):
            tb[k] = round(tb[k], 4)

    # --- 3. Conversations & Context Window Inspector (top 40 most recent with steps) ---
    sess_with_steps = [s for s in scan.sessions.values() if s.steps]
    sess_with_steps.sort(
        key=lambda s: s.last_activity or s.steps[-1].timestamp,
        reverse=True,
    )

    conversations_payload = []
    for idx, sess in enumerate(sess_with_steps[:40]):
        main_steps = [s for s in sess.steps if not s.is_sidechain]
        ctx_steps = main_steps if main_steps else sess.steps
        last_st = ctx_steps[-1]

        active_model = last_st.model
        ctx_limit = context_limit_for_model(last_st.raw_model, catalog)
        current_ctx = last_st.context_tokens
        peak_ctx = max(s.context_tokens for s in ctx_steps)
        current_pct = round(min(100.0, (current_ctx / ctx_limit * 100.0) if ctx_limit > 0 else 0.0), 2)
        peak_pct = round(min(100.0, (peak_ctx / ctx_limit * 100.0) if ctx_limit > 0 else 0.0), 2)

        c_inp = sum(s.input_tokens for s in sess.steps)
        c_cache = sum(s.cache_read_tokens for s in sess.steps)
        c_cw = sum(s.cache_write_tokens for s in sess.steps)
        c_out = sum(s.output_tokens for s in sess.steps)
        c_think = sum(s.thinking_tokens for s in sess.steps)
        c_tools = sum(len(s.tools) for s in sess.steps)
        c_sub_steps = sum(1 for s in sess.steps if s.is_sidechain)
        c_cost = 0.0
        c_sub_cost = 0.0
        for s in sess.steps:
            scb = calculate_cost(
                s.raw_model,
                s.input_tokens,
                s.cache_read_tokens,
                s.output_tokens,
                catalog,
                cache_write_tokens=s.cache_write_tokens,
                cache_write_5m_tokens=s.cache_write_5m_tokens,
                cache_write_1h_tokens=s.cache_write_1h_tokens,
            )
            c_cost += scb.total_cost
            if s.is_sidechain:
                c_sub_cost += scb.total_cost

        c_prompt = c_inp + c_cache + c_cw
        c_hit = round((c_cache / c_prompt * 100.0) if c_prompt > 0 else 0.0, 1)

        # Downsample main context series only if > 180 points, preserving compactions & endpoints
        if len(ctx_steps) > 180:
            stride = max(1, len(ctx_steps) // 160)
            sampled = [
                (i, s)
                for i, s in enumerate(ctx_steps)
                if i == 0 or i == len(ctx_steps) - 1 or s.is_checkpoint or i % stride == 0
            ]
        else:
            sampled = list(enumerate(ctx_steps))

        series = [
            {
                "step": idx_s + 1,
                "ts": _iso(s.timestamp),
                "model": s.model,
                "context_tokens": s.context_tokens,
                "input_tokens": s.input_tokens,
                "cache_read_tokens": s.cache_read_tokens,
                "cache_write_tokens": s.cache_write_tokens,
                "output_tokens": s.output_tokens,
                "thinking_tokens": s.thinking_tokens,
                "is_checkpoint": s.is_checkpoint,
                "compact_trigger": s.compact_trigger,
                "compact_pre": s.compact_pre_tokens,
                "compact_post": s.compact_post_tokens,
                "pct": round(min(100.0, (s.context_tokens / ctx_limit * 100.0) if ctx_limit > 0 else 0.0), 2),
            }
            for idx_s, s in sampled
        ]

        last_ts = sess.last_activity or last_st.timestamp
        is_live = (ref_now - last_ts).total_seconds() < 600
        status = (
            "critical"
            if current_pct >= config.context_critical_pct
            else "warn"
            if current_pct >= config.context_warn_pct
            else "ok"
        )

        title = f"Session #{idx + 1}" if hide_projects else (sess.title or f"Session {sess.session_id[:8]}")
        workspace = "Hidden project" if hide_projects else sess.workspace
        branch = "" if hide_projects else sess.git_branch
        spec = catalog.get(active_model)

        conversations_payload.append(
            {
                "id": sess.session_id,
                "short_id": sess.session_id[:8],
                "title": title,
                "workspace": workspace,
                "git_branch": branch,
                "claude_version": sess.claude_version,
                "started": start_kind(sess.entrypoint),
                "is_live": is_live,
                "model": active_model,
                "model_label": spec.label if spec else prettify_model_name(active_model),
                "model_tier": spec.tier if spec else "other",
                "context_limit": ctx_limit,
                "current_context": current_ctx,
                "peak_context": peak_ctx,
                "headroom_tokens": max(0, ctx_limit - current_ctx),
                "current_pct": current_pct,
                "peak_pct": peak_pct,
                "status": status,
                "compactions": sess.compaction_count,
                "steps": len(sess.steps),
                "main_steps": len(main_steps),
                "subagent_steps": c_sub_steps,
                "subagent_cost": round(c_sub_cost, 4),
                "prompts": sess.prompt_count,
                "tool_calls": c_tools,
                "input_tokens": c_inp,
                "cache_read_tokens": c_cache,
                "cache_write_tokens": c_cw,
                "output_tokens": c_out,
                "thinking_tokens": c_think,
                "total_tokens": c_inp + c_cache + c_cw + c_out,
                "cache_hit_rate": c_hit,
                "cost": round(c_cost, 4),
                "last_activity": _iso(last_ts),
                "series": series,
            }
        )

    primary_conv = conversations_payload[0] if conversations_payload else None

    return {
        "meta": {
            "range": rk,
            "scanned_at": _iso(scan.scanned_at),
            "now": _iso(ref_now),
            "transcript_count": scan.transcript_count,
            "session_count": len(scan.sessions),
            "total_steps_all_time": scan.step_count,
            "parse_errors": scan.parse_errors,
            "unpriced_models": sorted(unpriced_models),
            "hide_projects": hide_projects,
            "retention_days": scan.retention_days,
        },
        "config": asdict(config),
        "summary": {
            "range_steps": range_steps,
            "range_sessions": len(active_session_ids),
            "range_prompts": range_prompts,
            "range_tool_calls": range_tool_calls,
            "subagent_steps": subagent_steps,
            "subagent_tokens": subagent_tokens,
            "subagent_cost": round(subagent_cost, 4),
            "total_tokens": tot_tokens,
            "input_tokens": tot_input,
            "cache_read_tokens": tot_cache,
            "cache_write_tokens": tot_cw,
            "cache_write_5m_tokens": tot_cw5,
            "cache_write_1h_tokens": tot_cw1h,
            "output_tokens": tot_output,
            "thinking_tokens": tot_thinking,
            "total_cost": round(tot_cost, 4),
            "input_cost": round(tot_input_cost, 4),
            "cache_read_cost": round(tot_cache_cost, 4),
            "cache_write_cost": round(tot_cw_cost, 4),
            "cache_write_5m_cost": round(tot_cw5_cost, 4),
            "cache_write_1h_cost": round(tot_cw1h_cost, 4),
            "output_cost": round(tot_output_cost, 4),
            "uncached_equivalent_cost": round(tot_uncached_equiv, 4),
            "cache_savings": round(tot_cache_savings, 4),
            "cache_hit_rate": round(cache_hit_rate, 1),
        },
        "active_context": primary_conv,
        "windows": {
            "five_hour": {
                "tokens_used": five_h_tokens,
                "input_tokens": five_h_input,
                "cache_read_tokens": five_h_cache,
                "cache_write_tokens": five_h_cw,
                "output_tokens": five_h_output,
                "cost": round(five_h_cost, 4),
                "steps": five_h_steps,
                "sessions": len(five_h_sessions),
                "burn_tok_per_min": round(burn_tok_per_min, 1),
                "oldest_drops_in_seconds": oldest_5h_drops_sec,
            },
            "weekly": {
                "tokens_used": weekly_tokens,
                "input_tokens": weekly_input,
                "cache_read_tokens": weekly_cache,
                "cache_write_tokens": weekly_cw,
                "output_tokens": weekly_output,
                "cost": round(weekly_cost, 4),
                "steps": weekly_steps,
                "sessions": len(weekly_sessions),
                "avg_tok_per_day": round(avg_tok_per_day, 1),
                "oldest_drops_in_seconds": oldest_weekly_drops_sec,
            },
        },
        "token_types": token_types,
        "models": models_list,
        "tools": tools_list,
        "hourly_rhythm": [
            {"hour": h, "steps": hourly_rhythm[h], "cost": round(hourly_cost[h], 4)}
            for h in range(24)
        ],
        "timeline": timeline,
        "workspaces": workspaces_list,
        "session_starts": session_starts,
        "conversations": conversations_payload,
    }


def _empty_bucket(key: str, label: str) -> dict:
    return {
        "key": key,
        "label": label,
        "input_tokens": 0,
        "cache_read_tokens": 0,
        "cache_write_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0,
        "input_cost": 0.0,
        "cache_read_cost": 0.0,
        "cache_write_cost": 0.0,
        "output_cost": 0.0,
        "cost": 0.0,
        "steps": 0,
    }
