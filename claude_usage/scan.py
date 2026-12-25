"""Incremental scanner for local Claude Code transcripts (~/.claude/projects/**/*.jsonl).

Handles Claude Code's transcript format cleanly:
1. Streaming content blocks repeat the same `message.id` with identical or growing
   `usage` — deduplicated by `message.id` keeping the highest `output_tokens` and
   earliest timestamp, while merging all `tool_use` blocks.
2. Resumed sessions may duplicate lines across files — deduplicated globally by
   `message.id`, prompt `uuid`, and compaction `uuid`.
3. `system` / `compact_boundary` records capture exact compaction events (`auto` vs
   `manual`, `preTokens` -> `postTokens`) for the Context Window Inspector.
4. `isSidechain` / `subagents/` transcripts are preserved for total token/cost/tool
   accounting while kept separate from the main conversation thread's context curve.
5. Zero prompt text is ever stored or exported — only titles (`ai-title` / `custom-title`
   / `summary`), project folder names, tool names, model IDs, timestamps, and numeric counts.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from .pricing import normalize_model


def default_claude_dir() -> Path:
    env = os.environ.get("CLAUDE_CONFIG_DIR")
    if env:
        return Path(env).expanduser()
    return Path.home() / ".claude"


def _parse_iso(ts: str | None) -> datetime | None:
    if not ts or not isinstance(ts, str):
        return None
    try:
        s = ts.strip()
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None


def _project_name(cwd: str | None, folder: str) -> str:
    if isinstance(cwd, str) and cwd.strip():
        cleaned = cwd.strip().replace("\\", "/").rstrip("/")
        base = cleaned.split("/")[-1]
        if base:
            return base
    # Claude encodes project paths like C--Users-dev-my-repo; turn trailing segment readable if needed
    return folder or "No project"


def start_kind(entrypoint: str) -> str:
    """How a session was started: "interactive", "automated" or "unknown".

    `claude -p` logs "sdk-cli" and the Agent SDK "sdk-py" or "sdk-ts". The logs
    do not say whether a timer or a person ran the command.
    """
    if not entrypoint:
        return "unknown"
    if entrypoint.startswith("sdk-") or entrypoint == "claude-code-github-action":
        return "automated"
    return "interactive"


def _is_typed_prompt(d: dict) -> bool:
    """True for a prompt actually typed by the user (not tool_result, hook, or meta)."""
    if d.get("type") != "user" or d.get("isMeta") or "toolUseResult" in d:
        return False
    origin = d.get("origin")
    if isinstance(origin, dict) and origin.get("kind"):
        return origin["kind"] == "human"
    content = (d.get("message") or {}).get("content")
    if isinstance(content, list):
        kinds = {b.get("type") for b in content if isinstance(b, dict)}
        if "tool_result" in kinds or "text" not in kinds:
            return False
        content = next(
            (b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text"),
            "",
        )
    if not isinstance(content, str):
        return False
    text = content.lstrip()
    return bool(text) and not text.startswith("<") and not text.startswith("[Request interrupted")


def retention_days(claude_dir: Path) -> int | None:
    try:
        data = json.loads((claude_dir / "settings.json").read_text(encoding="utf-8"))
        val = data.get("cleanupPeriodDays")
        return int(val) if val is not None else None
    except Exception:
        return None


@dataclass(slots=True)
class CompactionEvent:
    event_id: str
    session_id: str
    timestamp: datetime
    trigger: str  # "auto" | "manual"
    pre_tokens: int
    post_tokens: int
    dropped_tokens: int


@dataclass(slots=True)
class TokenStep:
    message_id: str
    session_id: str
    step_index: int
    timestamp: datetime
    raw_model: str
    model: str
    input_tokens: int
    cache_read_tokens: int
    cache_write_tokens: int
    cache_write_5m_tokens: int
    cache_write_1h_tokens: int
    output_tokens: int
    thinking_tokens: int
    context_tokens: int
    is_sidechain: bool
    tools: dict[str, str] = field(default_factory=dict)
    is_checkpoint: bool = False
    compact_trigger: str = ""
    compact_pre_tokens: int = 0
    compact_post_tokens: int = 0


@dataclass
class SessionRecord:
    session_id: str
    title: str = ""
    workspace: str = "No project"
    git_branch: str = ""
    claude_version: str = ""
    entrypoint: str = ""  # as logged when the session began
    started_at: datetime | None = None
    last_activity: datetime | None = None
    prompt_count: int = 0
    compaction_count: int = 0
    last_model: str = "unknown"
    last_raw_model: str = ""
    steps: list[TokenStep] = field(default_factory=list)
    compactions: list[CompactionEvent] = field(default_factory=list)


@dataclass
class _FileParse:
    messages: dict[str, TokenStep]
    compactions: dict[str, CompactionEvent]
    prompts: dict[str, tuple[str, datetime]]
    session_meta: dict[str, dict]
    parse_errors: int


@dataclass
class ScanResult:
    claude_dir: Path
    scanned_at: datetime
    sessions: dict[str, SessionRecord]
    transcript_count: int
    step_count: int
    parse_errors: int
    retention_days: int | None


class ClaudeScanner:
    """Incremental JSONL scanner caching parsed files by (mtime_ns, size)."""

    def __init__(self, claude_dir: Path | None = None) -> None:
        self.claude_dir = (claude_dir or default_claude_dir()).expanduser()
        self._file_cache: dict[Path, tuple[int, int, _FileParse]] = {}

    def _parse_file(self, path: Path, projects_root: Path) -> _FileParse:
        try:
            rel_parts = path.relative_to(projects_root).parts
        except ValueError:
            rel_parts = path.parts
        folder = rel_parts[0] if rel_parts else "No project"
        file_is_subagent = any(p.lower() == "subagents" for p in rel_parts)
        fallback_sid = path.stem

        messages: dict[str, TokenStep] = {}
        compactions: dict[str, CompactionEvent] = {}
        prompts: dict[str, tuple[str, datetime]] = {}
        session_meta: dict[str, dict] = {}
        errors = 0

        def _touch_meta(sid: str, obj: dict, ts: datetime | None) -> dict:
            meta = session_meta.get(sid)
            if meta is None:
                meta = {
                    "workspace": _project_name(obj.get("cwd"), folder),
                    "has_cwd": bool(obj.get("cwd")),
                    "git_branch": "",
                    "version": "",
                    "entrypoint": "",
                    "entrypoint_at": None,
                    "custom_title": "",
                    "ai_title": "",
                    "summary": "",
                    "started_at": ts,
                    "last_activity": ts,
                }
                session_meta[sid] = meta
            else:
                if obj.get("cwd") and not meta["has_cwd"]:
                    meta["workspace"] = _project_name(obj.get("cwd"), folder)
                    meta["has_cwd"] = True
                if ts is not None:
                    if meta["started_at"] is None or ts < meta["started_at"]:
                        meta["started_at"] = ts
                    if meta["last_activity"] is None or ts > meta["last_activity"]:
                        meta["last_activity"] = ts

            branch = obj.get("gitBranch")
            if isinstance(branch, str) and branch.strip() and branch.strip() != "HEAD":
                meta["git_branch"] = branch.strip()
            ver = obj.get("version")
            if isinstance(ver, str) and ver.strip():
                meta["version"] = ver.strip()
            # A session can be resumed another way; how it began is what counts.
            entry = obj.get("entrypoint")
            if isinstance(entry, str) and entry.strip() and ts is not None:
                if meta["entrypoint_at"] is None or ts < meta["entrypoint_at"]:
                    meta["entrypoint"], meta["entrypoint_at"] = entry.strip(), ts
            return meta

        try:
            with path.open("r", encoding="utf-8", errors="replace") as fh:
                for line_no, raw_line in enumerate(fh):
                    line = raw_line.strip()
                    if not line:
                        continue
                    try:
                        d = json.loads(line)
                    except Exception:
                        errors += 1
                        continue
                    if not isinstance(d, dict):
                        continue

                    kind = d.get("type")
                    sid = str(d.get("sessionId") or fallback_sid)
                    ts = _parse_iso(d.get("timestamp"))

                    # Session title metadata (never stores raw user prompt text)
                    if kind == "custom-title":
                        title = str(d.get("customTitle") or "").strip()
                        if title:
                            _touch_meta(sid, d, ts)["custom_title"] = title
                        continue
                    if kind == "ai-title":
                        title = str(d.get("aiTitle") or "").strip()
                        if title:
                            _touch_meta(sid, d, ts)["ai_title"] = title
                        continue
                    if kind == "summary":
                        title = str(d.get("summary") or "").strip()
                        if title:
                            _touch_meta(sid, d, ts)["summary"] = title
                        continue

                    if kind == "system" and d.get("subtype") == "compact_boundary":
                        _touch_meta(sid, d, ts)
                        if ts is not None:
                            cm = d.get("compactMetadata") if isinstance(d.get("compactMetadata"), dict) else {}
                            ev_id = str(d.get("uuid") or f"{sid}:compact:{ts.isoformat()}")
                            compactions[ev_id] = CompactionEvent(
                                event_id=ev_id,
                                session_id=sid,
                                timestamp=ts,
                                trigger=str(cm.get("trigger") or "auto"),
                                pre_tokens=max(0, int(cm.get("preTokens") or 0)),
                                post_tokens=max(0, int(cm.get("postTokens") or 0)),
                                dropped_tokens=max(0, int(cm.get("cumulativeDroppedTokens") or 0)),
                            )
                        continue

                    if kind == "user":
                        _touch_meta(sid, d, ts)
                        if ts is not None and _is_typed_prompt(d):
                            p_id = str(d.get("uuid") or f"{sid}:{d.get('timestamp')}:{line_no}")
                            prompts[p_id] = (sid, ts)
                        continue

                    if kind != "assistant":
                        continue

                    _touch_meta(sid, d, ts)
                    m = d.get("message")
                    if not isinstance(m, dict):
                        continue
                    u = m.get("usage")
                    if not isinstance(u, dict) or ts is None:
                        continue

                    raw_model = str(m.get("model") or "").strip()
                    if not raw_model or raw_model.startswith("<"):
                        continue

                    inp = max(0, int(u.get("input_tokens") or 0))
                    out = max(0, int(u.get("output_tokens") or 0))
                    cr = max(0, int(u.get("cache_read_input_tokens") or 0))
                    cw = max(0, int(u.get("cache_creation_input_tokens") or 0))

                    if inp == 0 and out == 0 and cr == 0 and cw == 0:
                        continue

                    cc = u.get("cache_creation")
                    if isinstance(cc, dict) and (
                        "ephemeral_5m_input_tokens" in cc or "ephemeral_1h_input_tokens" in cc
                    ):
                        cw5 = max(0, int(cc.get("ephemeral_5m_input_tokens") or 0))
                        cw1h = max(0, int(cc.get("ephemeral_1h_input_tokens") or 0))
                        if cw5 + cw1h < cw:
                            cw1h += cw - (cw5 + cw1h)
                        elif cw5 + cw1h > cw:
                            cw5 = min(cw5, cw)
                            cw1h = max(0, cw - cw5)
                    else:
                        # Older logs without explicit TTL breakdown default to 5m (1.25x)
                        cw5 = cw
                        cw1h = 0

                    od = u.get("output_tokens_details")
                    thinking = max(0, int(od.get("thinking_tokens") or 0)) if isinstance(od, dict) else 0

                    blocks = m.get("content") if isinstance(m.get("content"), list) else []
                    tools: dict[str, str] = {}
                    for bi, b in enumerate(blocks):
                        if isinstance(b, dict) and b.get("type") == "tool_use":
                            tid = str(b.get("id") or f"{d.get('uuid') or line_no}:{bi}")
                            tools[tid] = str(b.get("name") or "Unknown")

                    msg_id = str(m.get("id") or d.get("requestId") or d.get("uuid") or f"{path.name}:{line_no}")
                    is_side = bool(d.get("isSidechain")) or file_is_subagent
                    norm_model = normalize_model(raw_model)
                    ctx_tokens = inp + cr + cw

                    prev = messages.get(msg_id)
                    if prev is None:
                        messages[msg_id] = TokenStep(
                            message_id=msg_id,
                            session_id=sid,
                            step_index=0,
                            timestamp=ts,
                            raw_model=raw_model,
                            model=norm_model,
                            input_tokens=inp,
                            cache_read_tokens=cr,
                            cache_write_tokens=cw,
                            cache_write_5m_tokens=cw5,
                            cache_write_1h_tokens=cw1h,
                            output_tokens=out,
                            thinking_tokens=thinking,
                            context_tokens=ctx_tokens,
                            is_sidechain=is_side,
                            tools=tools,
                        )
                    else:
                        if out >= prev.output_tokens:
                            prev.input_tokens = inp
                            prev.cache_read_tokens = cr
                            prev.cache_write_tokens = cw
                            prev.cache_write_5m_tokens = cw5
                            prev.cache_write_1h_tokens = cw1h
                            prev.output_tokens = out
                            prev.thinking_tokens = max(prev.thinking_tokens, thinking)
                            prev.context_tokens = ctx_tokens
                            prev.raw_model = raw_model
                            prev.model = norm_model
                        if ts < prev.timestamp:
                            prev.timestamp = ts
                        if tools:
                            prev.tools.update(tools)
        except OSError:
            errors += 1

        return _FileParse(
            messages=messages,
            compactions=compactions,
            prompts=prompts,
            session_meta=session_meta,
            parse_errors=errors,
        )

    def scan(self) -> ScanResult:
        projects_root = self.claude_dir / "projects"
        transcript_count = 0
        total_errors = 0
        parsed_files: list[_FileParse] = []

        if projects_root.exists() and projects_root.is_dir():
            active_paths: set[Path] = set()
            for t_path in projects_root.rglob("*.jsonl"):
                if not t_path.is_file():
                    continue
                active_paths.add(t_path)
                transcript_count += 1
                try:
                    st = t_path.stat()
                    sig = (st.st_mtime_ns, st.st_size)
                except OSError:
                    continue

                cached = self._file_cache.get(t_path)
                if cached is not None and cached[0] == sig[0] and cached[1] == sig[1]:
                    fp = cached[2]
                else:
                    fp = self._parse_file(t_path, projects_root)
                    self._file_cache[t_path] = (sig[0], sig[1], fp)
                parsed_files.append(fp)
                total_errors += fp.parse_errors

            stale = [p for p in self._file_cache if p not in active_paths]
            for p in stale:
                self._file_cache.pop(p, None)

        # Cross-file global merge & deduplication (never mutates cached _FileParse objects)
        global_msgs: dict[str, TokenStep] = {}
        global_compactions: dict[str, CompactionEvent] = {}
        global_prompts: dict[str, tuple[str, datetime]] = {}
        merged_meta: dict[str, dict] = {}

        for fp in parsed_files:
            for sid, m in fp.session_meta.items():
                dst = merged_meta.get(sid)
                if dst is None:
                    merged_meta[sid] = dict(m)
                else:
                    if m["has_cwd"] and not dst["has_cwd"]:
                        dst["workspace"] = m["workspace"]
                        dst["has_cwd"] = True
                    if m["git_branch"]:
                        dst["git_branch"] = m["git_branch"]
                    if m["version"]:
                        dst["version"] = m["version"]
                    if m["entrypoint_at"] is not None:
                        if dst["entrypoint_at"] is None or m["entrypoint_at"] < dst["entrypoint_at"]:
                            dst["entrypoint"], dst["entrypoint_at"] = m["entrypoint"], m["entrypoint_at"]
                    if m["custom_title"]:
                        dst["custom_title"] = m["custom_title"]
                    if m["ai_title"]:
                        dst["ai_title"] = m["ai_title"]
                    if m["summary"]:
                        dst["summary"] = m["summary"]
                    if m["started_at"] is not None:
                        if dst["started_at"] is None or m["started_at"] < dst["started_at"]:
                            dst["started_at"] = m["started_at"]
                    if m["last_activity"] is not None:
                        if dst["last_activity"] is None or m["last_activity"] > dst["last_activity"]:
                            dst["last_activity"] = m["last_activity"]

            for cid, ce in fp.compactions.items():
                if cid not in global_compactions:
                    global_compactions[cid] = ce

            for pid, pval in fp.prompts.items():
                if pid not in global_prompts:
                    global_prompts[pid] = pval

            for mid, st in fp.messages.items():
                prev = global_msgs.get(mid)
                if prev is None:
                    global_msgs[mid] = TokenStep(
                        message_id=st.message_id,
                        session_id=st.session_id,
                        step_index=0,
                        timestamp=st.timestamp,
                        raw_model=st.raw_model,
                        model=st.model,
                        input_tokens=st.input_tokens,
                        cache_read_tokens=st.cache_read_tokens,
                        cache_write_tokens=st.cache_write_tokens,
                        cache_write_5m_tokens=st.cache_write_5m_tokens,
                        cache_write_1h_tokens=st.cache_write_1h_tokens,
                        output_tokens=st.output_tokens,
                        thinking_tokens=st.thinking_tokens,
                        context_tokens=st.context_tokens,
                        is_sidechain=st.is_sidechain,
                        tools=dict(st.tools),
                    )
                else:
                    if st.output_tokens >= prev.output_tokens:
                        prev.input_tokens = st.input_tokens
                        prev.cache_read_tokens = st.cache_read_tokens
                        prev.cache_write_tokens = st.cache_write_tokens
                        prev.cache_write_5m_tokens = st.cache_write_5m_tokens
                        prev.cache_write_1h_tokens = st.cache_write_1h_tokens
                        prev.output_tokens = st.output_tokens
                        prev.thinking_tokens = max(prev.thinking_tokens, st.thinking_tokens)
                        prev.context_tokens = st.context_tokens
                        prev.raw_model = st.raw_model
                        prev.model = st.model
                    if st.timestamp < prev.timestamp:
                        prev.timestamp = st.timestamp
                    if st.tools:
                        prev.tools.update(st.tools)

        # Group into sessions
        sessions: dict[str, SessionRecord] = {}
        for sid, m in merged_meta.items():
            title = m["custom_title"] or m["ai_title"] or m["summary"] or f"Session {sid[:8]}"
            sessions[sid] = SessionRecord(
                session_id=sid,
                title=title,
                workspace=m["workspace"] or "No project",
                git_branch=m["git_branch"] or "",
                claude_version=m["version"] or "",
                entrypoint=m["entrypoint"],
                started_at=m["started_at"],
                last_activity=m["last_activity"],
            )

        for st in global_msgs.values():
            sess = sessions.get(st.session_id)
            if sess is None:
                sess = SessionRecord(
                    session_id=st.session_id,
                    title=f"Session {st.session_id[:8]}",
                    started_at=st.timestamp,
                    last_activity=st.timestamp,
                )
                sessions[st.session_id] = sess
            sess.steps.append(st)
            if sess.started_at is None or st.timestamp < sess.started_at:
                sess.started_at = st.timestamp
            if sess.last_activity is None or st.timestamp > sess.last_activity:
                sess.last_activity = st.timestamp

        for sid, _ts in global_prompts.values():
            sess = sessions.get(sid)
            if sess is not None:
                sess.prompt_count += 1

        for ce in global_compactions.values():
            sess = sessions.get(ce.session_id)
            if sess is not None:
                sess.compactions.append(ce)

        # Sort steps & map compaction markers onto the peak step right before each drop
        total_steps = 0
        for sess in sessions.values():
            sess.steps.sort(key=lambda s: (s.timestamp, s.message_id))
            sess.compactions.sort(key=lambda c: c.timestamp)
            sess.compaction_count = len(sess.compactions)

            main_steps = [s for s in sess.steps if not s.is_sidechain]
            for idx, st in enumerate(sess.steps, start=1):
                st.step_index = idx

            if main_steps and sess.compactions:
                for ce in sess.compactions:
                    # Find last main step at or before compaction timestamp
                    target = None
                    for st in main_steps:
                        if st.timestamp <= ce.timestamp:
                            target = st
                        else:
                            break
                    if target is None:
                        target = main_steps[0]
                    target.is_checkpoint = True
                    target.compact_trigger = ce.trigger
                    target.compact_pre_tokens = ce.pre_tokens or target.context_tokens
                    target.compact_post_tokens = ce.post_tokens

            if main_steps:
                sess.last_model = main_steps[-1].model
                sess.last_raw_model = main_steps[-1].raw_model
            elif sess.steps:
                sess.last_model = sess.steps[-1].model
                sess.last_raw_model = sess.steps[-1].raw_model

            total_steps += len(sess.steps)

        return ScanResult(
            claude_dir=self.claude_dir,
            scanned_at=datetime.now(timezone.utc),
            sessions=sessions,
            transcript_count=transcript_count,
            step_count=total_steps,
            parse_errors=total_errors,
            retention_days=retention_days(self.claude_dir),
        )
