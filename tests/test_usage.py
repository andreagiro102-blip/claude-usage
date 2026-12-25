"""Unit and integration tests for Claude Usage scanner, pricing, metrics, server, and CLI."""

from __future__ import annotations

import http.client
import json
import re
import socket
import tempfile
import threading
import unittest
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from claude_usage.cli import main as cli_main
from claude_usage.config import DashboardConfig
from claude_usage.dashboard import render_dashboard_html
from claude_usage.metrics import compute_dashboard_data
from claude_usage.pricing import (
    calculate_cost,
    context_limit_for_model,
    load_custom_prices,
    normalize_model,
)
from claude_usage.scan import ClaudeScanner
from claude_usage.server import DashboardState, create_server


class TestPricing(unittest.TestCase):
    def test_normalize_date_and_context_tags(self) -> None:
        self.assertEqual(normalize_model("claude-opus-5-5"), "claude-opus-5-5")
        self.assertEqual(normalize_model("claude-haiku-4-5-20251001"), "claude-haiku-4-5")
        self.assertEqual(normalize_model("claude-sonnet-4-6[1m]"), "claude-sonnet-4-6")
        self.assertEqual(normalize_model("claude-unknown-9-9"), "claude-unknown-9-9")
        self.assertEqual(context_limit_for_model("claude-opus-5-5"), 1_000_000)
        self.assertEqual(context_limit_for_model("claude-haiku-5-5"), 1_000_000)
        self.assertEqual(context_limit_for_model("claude-sonnet-4-5[1m]"), 1_000_000)

    def test_5m_and_1h_cache_write_ttl_billing(self) -> None:
        # claude-opus-5-5: $4 in, $0.20 cr, $20 out; cw5m = $5/M (1.25x), cw1h = $8/M (2.0x)
        cb = calculate_cost(
            "claude-opus-5-5",
            input_tokens=100_000,
            cache_read_tokens=500_000,
            output_tokens=10_000,
            cache_write_tokens=300_000,
            cache_write_5m_tokens=100_000,
            cache_write_1h_tokens=200_000,
        )
        self.assertTrue(cb.priced)
        self.assertAlmostEqual(cb.input_cost, 0.40, places=6)
        self.assertAlmostEqual(cb.cache_read_cost, 0.10, places=6)
        self.assertAlmostEqual(cb.cache_write_5m_cost, 0.50, places=6)
        self.assertAlmostEqual(cb.cache_write_1h_cost, 1.60, places=6)
        self.assertAlmostEqual(cb.cache_write_cost, 2.10, places=6)
        self.assertAlmostEqual(cb.output_cost, 0.20, places=6)
        self.assertAlmostEqual(cb.total_cost, 2.80, places=6)
        # Uncached: 900k * $4/M ($3.60) + 10k * $20/M ($0.20) = $3.80 -> savings = $1.00
        self.assertAlmostEqual(cb.cache_savings, 1.00, places=6)

    def test_opus_5_6_and_sonnet_5_6_pricing(self) -> None:
        # (model, $ in, $ cache read, $ cw5m, $ cw1h, $ out) for 1M tokens of each kind
        for model, pin, pcr, pcw5, pcw1h, pout in (
            ("claude-opus-5-6", 4.00, 0.20, 5.00, 8.00, 20.00),
            ("claude-sonnet-5-6", 2.00, 0.10, 2.50, 4.00, 10.00),
        ):
            with self.subTest(model=model):
                cb = calculate_cost(
                    model,
                    input_tokens=1_000_000,
                    cache_read_tokens=1_000_000,
                    output_tokens=1_000_000,
                    cache_write_tokens=2_000_000,
                    cache_write_5m_tokens=1_000_000,
                    cache_write_1h_tokens=1_000_000,
                )
                self.assertTrue(cb.priced)
                self.assertAlmostEqual(cb.input_cost, pin, places=6)
                self.assertAlmostEqual(cb.cache_read_cost, pcr, places=6)
                self.assertAlmostEqual(cb.cache_write_5m_cost, pcw5, places=6)
                self.assertAlmostEqual(cb.cache_write_1h_cost, pcw1h, places=6)
                self.assertAlmostEqual(cb.output_cost, pout, places=6)
                self.assertEqual(context_limit_for_model(model), 1_000_000)

    def test_long_context_tier_haiku_5_5(self) -> None:
        # Under 100k -> $0.10 in / $0.50 out
        cb_short = calculate_cost("claude-haiku-5-5", 50_000, 0, 10_000)
        self.assertAlmostEqual(cb_short.total_cost, 0.005 + 0.005, places=6)
        # Over 100k -> $0.50 in / $0.05 cr / $2.50 out
        cb_long = calculate_cost("claude-haiku-5-5", 20_000, 100_000, 10_000)
        self.assertAlmostEqual(cb_long.input_cost, 0.010, places=6)
        self.assertAlmostEqual(cb_long.cache_read_cost, 0.005, places=6)
        self.assertAlmostEqual(cb_long.output_cost, 0.025, places=6)

    def test_custom_prices_both_formats(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "prices.json"
            p.write_text(
                json.dumps(
                    {
                        "my-claude-obj": {"input": 2.0, "cache_read": 0.2, "cache_write_1h": 4.0, "output": 10.0, "context_limit": 500_000},
                        "my-claude-list": [3.0, 15.0, 0.3],
                    }
                ),
                encoding="utf-8",
            )
            specs = load_custom_prices(p)
            cb1 = calculate_cost("my-claude-obj", 500_000, 0, 0, specs, cache_write_tokens=250_000, cache_write_5m_tokens=0, cache_write_1h_tokens=250_000)
            self.assertAlmostEqual(cb1.total_cost, 1.0 + 1.0, places=6)
            self.assertEqual(context_limit_for_model("my-claude-obj", specs), 500_000)

            cb2 = calculate_cost("my-claude-list", 1_000_000, 0, 0, specs)
            self.assertAlmostEqual(cb2.total_cost, 3.0, places=6)


class TestScannerAndMetrics(unittest.TestCase):
    def _build_fixture(self, root: Path, now: datetime) -> None:
        proj = root / "projects" / "Users-dev-my-repo"
        proj.mkdir(parents=True)
        sid = "sess-1111-2222"

        t1 = (now - timedelta(minutes=30)).isoformat().replace("+00:00", "Z")
        t2 = (now - timedelta(minutes=20)).isoformat().replace("+00:00", "Z")
        t3 = (now - timedelta(minutes=15)).isoformat().replace("+00:00", "Z")
        t4 = (now - timedelta(minutes=5)).isoformat().replace("+00:00", "Z")

        records = [
            {"type": "ai-title", "aiTitle": "Streaming Telemetry Fix", "sessionId": sid},
            {
                "type": "user",
                "uuid": "u-1",
                "sessionId": sid,
                "cwd": "/Users/dev/my-repo",
                "gitBranch": "feat/telemetry",
                "timestamp": t1,
                "origin": {"kind": "human"},
                "message": {"role": "user", "content": "Fix parser"},
            },
            # Same message.id emitted twice (streaming): second has higher output_tokens & tool_use
            {
                "type": "assistant",
                "uuid": "a-1a",
                "sessionId": sid,
                "cwd": "/Users/dev/my-repo",
                "timestamp": t1,
                "message": {
                    "id": "msg_001",
                    "model": "claude-opus-5-5",
                    "content": [{"type": "thinking", "thinking": "..."}],
                    "usage": {
                        "input_tokens": 1_000,
                        "output_tokens": 300,
                        "cache_read_input_tokens": 0,
                        "cache_creation_input_tokens": 49_000,
                        "cache_creation": {"ephemeral_5m_input_tokens": 0, "ephemeral_1h_input_tokens": 49_000},
                        "output_tokens_details": {"thinking_tokens": 200},
                    },
                },
            },
            {
                "type": "assistant",
                "uuid": "a-1b",
                "sessionId": sid,
                "cwd": "/Users/dev/my-repo",
                "timestamp": t1,
                "message": {
                    "id": "msg_001",
                    "model": "claude-opus-5-5",
                    "content": [{"type": "tool_use", "id": "tu_1", "name": "Read"}],
                    "usage": {
                        "input_tokens": 1_000,
                        "output_tokens": 1_000,
                        "cache_read_input_tokens": 0,
                        "cache_creation_input_tokens": 49_000,
                        "cache_creation": {"ephemeral_5m_input_tokens": 0, "ephemeral_1h_input_tokens": 49_000},
                        "output_tokens_details": {"thinking_tokens": 400},
                    },
                },
            },
            # Second turn grows context to 80,000
            {
                "type": "assistant",
                "uuid": "a-2",
                "sessionId": sid,
                "cwd": "/Users/dev/my-repo",
                "timestamp": t2,
                "message": {
                    "id": "msg_002",
                    "model": "claude-opus-5-5",
                    "content": [{"type": "tool_use", "id": "tu_2", "name": "Edit"}],
                    "usage": {
                        "input_tokens": 2_000,
                        "output_tokens": 2_000,
                        "cache_read_input_tokens": 50_000,
                        "cache_creation_input_tokens": 28_000,
                        "cache_creation": {"ephemeral_5m_input_tokens": 8_000, "ephemeral_1h_input_tokens": 20_000},
                        "output_tokens_details": {"thinking_tokens": 600},
                    },
                },
            },
            # Compaction boundary at t3
            {
                "type": "system",
                "subtype": "compact_boundary",
                "uuid": "cmp-1",
                "sessionId": sid,
                "cwd": "/Users/dev/my-repo",
                "timestamp": t3,
                "compactMetadata": {"trigger": "manual", "preTokens": 80_000, "postTokens": 20_000, "cumulativeDroppedTokens": 60_000},
            },
            # Post-compaction turn drops context to 20,000
            {
                "type": "assistant",
                "uuid": "a-3",
                "sessionId": sid,
                "cwd": "/Users/dev/my-repo",
                "timestamp": t4,
                "message": {
                    "id": "msg_003",
                    "model": "claude-opus-5-5",
                    "content": [{"type": "tool_use", "id": "tu_3", "name": "Bash"}],
                    "usage": {
                        "input_tokens": 500,
                        "output_tokens": 500,
                        "cache_read_input_tokens": 0,
                        "cache_creation_input_tokens": 19_500,
                        "cache_creation": {"ephemeral_5m_input_tokens": 0, "ephemeral_1h_input_tokens": 19_500},
                    },
                },
            },
        ]
        (proj / f"{sid}.jsonl").write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")

        # Sidechain subagent call: should count in totals/tools/cost, NOT distort main context curve!
        sub_dir = proj / sid / "subagents"
        sub_dir.mkdir(parents=True)
        sub_rec = {
            "type": "assistant",
            "uuid": "sub-1",
            "sessionId": sid,
            "cwd": "/Users/dev/my-repo",
            "isSidechain": True,
            "timestamp": t4,
            "message": {
                "id": "msg_sub_001",
                "model": "claude-haiku-5-5",
                "content": [{"type": "tool_use", "id": "tu_sub_1", "name": "Grep"}],
                "usage": {
                    "input_tokens": 500,
                    "output_tokens": 500,
                    "cache_read_input_tokens": 5_000,
                    "cache_creation_input_tokens": 1_000,
                    "cache_creation": {"ephemeral_5m_input_tokens": 1_000, "ephemeral_1h_input_tokens": 0},
                },
            },
        }
        (sub_dir / "agent-abc.jsonl").write_text(json.dumps(sub_rec) + "\n", encoding="utf-8")

    def test_scan_dedup_compaction_subagent_and_metrics(self) -> None:
        now = datetime(2026, 12, 17, 18, 0, 0, tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._build_fixture(root, now)
            scanner = ClaudeScanner(root)
            scan = scanner.scan()

            self.assertEqual(scan.transcript_count, 2)
            self.assertEqual(scan.step_count, 4)  # 3 main + 1 subagent (streaming duplicate merged!)
            self.assertEqual(scan.parse_errors, 0)

            data = compute_dashboard_data(scan, DashboardConfig(), range_key="5h", now=now)
            s = data["summary"]
            self.assertEqual(s["range_steps"], 4)
            self.assertEqual(s["range_prompts"], 1)
            self.assertEqual(s["range_tool_calls"], 4)
            self.assertEqual(s["subagent_steps"], 1)
            self.assertEqual(s["input_tokens"], 4_000)
            self.assertEqual(s["cache_read_tokens"], 55_000)
            self.assertEqual(s["cache_write_tokens"], 97_500)
            self.assertEqual(s["cache_write_5m_tokens"], 9_000)
            self.assertEqual(s["cache_write_1h_tokens"], 88_500)
            self.assertEqual(s["output_tokens"], 4_000)
            self.assertEqual(s["thinking_tokens"], 1_000)
            self.assertGreater(s["total_cost"], 0.0)

            # Main context inspector isolates sidechain subagent!
            ctx = data["active_context"]
            self.assertIsNotNone(ctx)
            self.assertEqual(ctx["title"], "Streaming Telemetry Fix")
            self.assertEqual(ctx["workspace"], "my-repo")
            self.assertEqual(ctx["git_branch"], "feat/telemetry")
            self.assertEqual(ctx["current_context"], 20_000)  # msg_003, NOT msg_sub_001 (6,500)!
            self.assertEqual(ctx["peak_context"], 80_000)
            self.assertEqual(ctx["compactions"], 1)
            self.assertEqual(ctx["subagent_steps"], 1)
            self.assertEqual(len(ctx["series"]), 3)
            self.assertTrue(ctx["series"][1]["is_checkpoint"])
            self.assertEqual(ctx["series"][1]["compact_trigger"], "manual")

            # Rolling windows
            fh = data["windows"]["five_hour"]
            self.assertEqual(fh["tokens_used"], 160_500)
            self.assertEqual(fh["steps"], 4)
            self.assertGreater(fh["cost"], 0.0)

            # The cost chart stacks token types, so they must add up to each bucket's cost
            timeline = data["timeline"]
            self.assertAlmostEqual(sum(b["cost"] for b in timeline), s["total_cost"], places=3)
            for b in timeline:
                parts = sum(b[f"{k}_cost"] for k in ("input", "cache_read", "cache_write", "output"))
                self.assertAlmostEqual(parts, b["cost"], places=3)

            # Tools
            tool_names = {t["name"] for t in data["tools"]}
            self.assertEqual(tool_names, {"Read", "Edit", "Bash", "Grep"})

    def test_live_server_and_snapshot_cli(self) -> None:
        now = datetime.now(timezone.utc)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._build_fixture(root, now)

            snap_path = root / "snap.html"
            rc = cli_main(["--claude-dir", str(root), "--snapshot", str(snap_path)])
            self.assertEqual(rc, 0)
            html = snap_path.read_text(encoding="utf-8")
            self.assertIn("Claude Usage", html)
            self.assertIn("Streaming Telemetry Fix", html)
            self.assertIn("my-repo", html)

            # Test --status and --json
            self.assertEqual(cli_main(["--claude-dir", str(root), "--status"]), 0)
            self.assertEqual(cli_main(["--claude-dir", str(root), "--json", "--hide-projects"]), 0)

            # Test live server
            scanner = ClaudeScanner(root)
            state = DashboardState(scanner, DashboardConfig(), load_custom_prices(None), config_path=root / "cfg.json")
            srv = create_server("127.0.0.1", 0, state, default_range="7d")
            port = srv.server_address[1]
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/data?range=7d", timeout=3) as resp:
                    payload = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(payload["summary"]["total_tokens"], 160_500)
                self.assertEqual(payload["windows"]["five_hour"]["tokens_used"], 160_500)

                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/config",
                    data=json.dumps({"context_warn_pct": 65, "context_critical_pct": 80, "refresh_seconds": 10}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=3) as resp:
                    updated = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(updated["context_warn_pct"], 65.0)
                self.assertEqual(updated["context_critical_pct"], 80.0)
                self.assertEqual(updated["refresh_seconds"], 10)
            finally:
                srv.shutdown()
                srv.server_close()


class TestServerRefusesOtherSites(unittest.TestCase):
    def _serve(self, host: str = "127.0.0.1", allow_hosts: tuple[str, ...] = ()) -> int:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.cfg_path = root / "cfg.json"
        state = DashboardState(ClaudeScanner(root), DashboardConfig(), load_custom_prices(None), config_path=self.cfg_path)
        srv = create_server(host, 0, state, allow_hosts=allow_hosts)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        return srv.server_address[1]

    def _status(self, port: int, host: str, path: str = "/api/data", origin: str | None = None, post: bool = False) -> int:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
        headers = {"Host": host}
        if origin is not None:
            headers["Origin"] = origin
        try:
            if post:
                headers["Content-Type"] = "text/plain"
                conn.request("POST", "/api/config", body=b'{"context_warn_pct": 99}', headers=headers)
            else:
                conn.request("GET", path, headers=headers)
            resp = conn.getresponse()
            resp.read()
            return resp.status
        finally:
            conn.close()

    def test_unknown_host_names_are_refused(self) -> None:
        port = self._serve()
        for host in (f"evil.example:{port}", "127.0.0.1.evil.example", "localhost.evil.example", "", "user@localhost"):
            for path in ("/", "/api/data", "/api/config"):
                with self.subTest(host=host, path=path):
                    self.assertEqual(self._status(port, host, path), 403)
        self.assertEqual(self._status(port, "evil.example", post=True), 403)
        self.assertFalse(self.cfg_path.exists())

    def test_local_names_and_addresses_still_work(self) -> None:
        port = self._serve()
        for host in (f"127.0.0.1:{port}", f"localhost:{port}", "LOCALHOST", f"[::1]:{port}", "192.168.1.20:8766"):
            with self.subTest(host=host):
                self.assertEqual(self._status(port, host), 200)

    def test_machine_name_works_only_when_open_to_the_network(self) -> None:
        name = socket.gethostname()
        self.assertEqual(self._status(self._serve("0.0.0.0"), name), 200)
        if name.lower() != "localhost":
            self.assertEqual(self._status(self._serve(), name), 403)

    def test_allow_host(self) -> None:
        port = self._serve(allow_hosts=("Usage.Home.example",))
        self.assertEqual(self._status(port, "usage.home.example"), 200)
        self.assertEqual(self._status(port, "other.home.example"), 403)
        # A proxy may replace Host with the address it connects to.
        self.assertEqual(self._status(port, f"127.0.0.1:{port}", origin="https://usage.home.example", post=True), 200)

    def test_other_sites_cannot_change_settings(self) -> None:
        port = self._serve()
        own = f"127.0.0.1:{port}"
        for origin in ("https://evil.example", "http://127.0.0.1:1", "null", ""):
            with self.subTest(origin=origin):
                self.assertEqual(self._status(port, own, origin=origin, post=True), 403)
        self.assertFalse(self.cfg_path.exists())
        self.assertEqual(self._status(port, own, origin=f"http://{own}", post=True), 200)
        self.assertEqual(self._status(port, own, post=True), 200)
        self.assertTrue(self.cfg_path.exists())


class TestDashboardPage(unittest.TestCase):
    def test_long_session_keeps_real_step_numbers(self) -> None:
        """The chart samples long sessions, but its step labels must not be renumbered."""
        now = datetime(2026, 12, 17, 18, 0, 0, tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "projects" / "long"
            proj.mkdir(parents=True)
            lines = [
                json.dumps(
                    {
                        "type": "assistant",
                        "uuid": f"u{i}",
                        "sessionId": "long",
                        "cwd": "/Users/dev/long",
                        "timestamp": (now - timedelta(seconds=1000 - i)).isoformat(),
                        "message": {
                            "id": f"m{i}",
                            "model": "claude-opus-5-5",
                            "role": "assistant",
                            "content": [],
                            "usage": {"input_tokens": 1_000 + i, "output_tokens": 1},
                        },
                    }
                )
                for i in range(900)
            ]
            (proj / "long.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
            data = compute_dashboard_data(ClaudeScanner(Path(tmp)).scan(), DashboardConfig(), now=now)

        series = data["active_context"]["series"]
        self.assertLess(len(series), 900)
        self.assertEqual(series[-1]["step"], 900)
        for point in series:
            self.assertEqual(point["context_tokens"], 999 + point["step"])

    def test_session_starts_split_and_resume(self) -> None:
        now = datetime(2026, 12, 17, 18, 0, 0, tzinfo=timezone.utc)

        def line(sid: str, mid: str, mins_ago: int, entry: str | None) -> str:
            rec = {
                "type": "assistant", "uuid": mid, "sessionId": sid, "cwd": "/Users/dev/same",
                "timestamp": (now - timedelta(minutes=mins_ago)).isoformat(),
                "message": {"id": mid, "model": "claude-opus-5-5", "role": "assistant", "content": [],
                            "usage": {"input_tokens": 1_000, "output_tokens": 100}},
            }
            if entry:
                rec["entrypoint"] = entry
            return json.dumps(rec) + "\n"

        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "projects" / "p"
            proj.mkdir(parents=True)
            (proj / "typed.jsonl").write_text(line("typed", "a", 50, "cli"), encoding="utf-8")
            # Began with claude -p and resumed by hand in another file, which sorts first
            (proj / "run.jsonl").write_text(line("run", "b", 40, "sdk-cli"), encoding="utf-8")
            (proj / "again.jsonl").write_text(line("run", "c", 30, "cli"), encoding="utf-8")
            (proj / "old.jsonl").write_text(line("old", "d", 20, None), encoding="utf-8")
            data = compute_dashboard_data(ClaudeScanner(Path(tmp)).scan(), DashboardConfig(), range_key="5h", now=now)

        starts = {r["kind"]: r for r in data["session_starts"]}
        self.assertEqual({k: (r["sessions"], r["steps"]) for k, r in starts.items()},
                         {"interactive": (1, 1), "automated": (1, 2), "unknown": (1, 1)})
        self.assertAlmostEqual(sum(r["cost"] for r in starts.values()), data["summary"]["total_cost"], places=3)
        self.assertEqual({c["id"]: c["started"] for c in data["conversations"]},
                         {"typed": "interactive", "run": "automated", "old": "unknown"})

    def test_page_is_self_contained_and_wired(self) -> None:
        html = render_dashboard_html()
        self.assertIsNone(re.search(r"""(?:src|href)=["']?https?:|url\(["']?https?:|@import""", html))
        ids = set(re.findall(r'\bid="([^"]+)"', html))
        used = set(re.findall(r'\$\("([^"]+)"\)', html))
        used |= set(re.findall(r'bindSwitch\("([^"]+)"', html))
        self.assertTrue(used)
        self.assertEqual(used - ids, set())
        # Cost opens the page; context and sessions follow
        order = [html.index(f'id="{i}"') for i in ("costTotal", "typeTable", "context", "convTable")]
        self.assertEqual(order, sorted(order))


if __name__ == "__main__":
    unittest.main()
