"""Zero-dependency local HTTP server for the Claude Usage live dashboard."""

from __future__ import annotations

import ipaddress
import json
import re
import socket
import threading
import urllib.parse
from collections.abc import Iterable
from dataclasses import asdict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .config import DashboardConfig, save_config
from .dashboard import render_dashboard_html
from .metrics import VALID_RANGES, compute_dashboard_data
from .pricing import ModelSpec
from .scan import ClaudeScanner


class DashboardState:
    def __init__(
        self,
        scanner: ClaudeScanner,
        config: DashboardConfig,
        specs: dict[str, ModelSpec],
        hide_projects: bool = False,
        config_path: Path | None = None,
    ) -> None:
        self.scanner = scanner
        self.config = config
        self.specs = specs
        self.hide_projects = hide_projects
        self.config_path = config_path
        self.lock = threading.Lock()

    def get_payload(self, range_key: str) -> dict:
        with self.lock:
            scan = self.scanner.scan()
            return compute_dashboard_data(
                scan=scan,
                config=self.config,
                range_key=range_key,
                specs=self.specs,
                hide_projects=self.hide_projects,
            )

    def update_config(self, updates: dict) -> dict:
        with self.lock:
            cfg = self.config
            for field_name, cast in (
                ("context_warn_pct", float),
                ("context_critical_pct", float),
                ("refresh_seconds", int),
            ):
                if field_name in updates and updates[field_name] is not None:
                    try:
                        val = cast(updates[field_name])
                        if val > 0:
                            setattr(cfg, field_name, val)
                    except (TypeError, ValueError):
                        pass

            self.config = cfg
            try:
                save_config(cfg, self.config_path)
            except OSError:
                pass
            return asdict(cfg)


def host_name(value: str | None) -> str:
    """Name part of a Host header, lower case and without the port. Empty if malformed."""
    match = re.fullmatch(r"(?:\[([0-9A-Fa-f:.]+)\]|([^\s:\[\]@/]+))(?::\d+)?", (value or "").strip())
    if match is None:
        return ""
    return (match[1] or match[2]).lower().rstrip(".")


def _is_ip(name: str) -> bool:
    try:
        ipaddress.ip_address(name)
        return True
    except ValueError:
        return False


def _own_names(bind_host: str) -> set[str]:
    """Names this server answers to, besides IP addresses."""
    names = {"localhost", bind_host.lower().rstrip(".")}
    if bind_host != "localhost" and not bind_host.startswith("127."):
        # Reachable from the network, where people type the computer's name.
        machine = socket.gethostname().lower()
        names |= {machine, f"{machine}.local"}
    names.discard("")
    return names


def create_server(
    host: str,
    port: int,
    state: DashboardState,
    default_range: str = "7d",
    allow_hosts: Iterable[str] = (),
) -> ThreadingHTTPServer:
    extra_names = {host_name(h) for h in allow_hosts} - {""}
    names = _own_names(host) | extra_names
    html_bytes = render_dashboard_html(
        initial_data=None,
        default_range=default_range,
        live_mode=True,
    ).encode("utf-8")

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args) -> None:  # noqa: A002
            return

        def _host_ok(self) -> bool:
            """Refuse other host names, which is how DNS rebinding reaches a local server.

            A website can point its own domain at 127.0.0.1, and the browser then lets
            its scripts read our replies. The Host header still carries that domain.
            IP addresses are safe because they involve no DNS lookup.
            """
            name = host_name(self.headers.get("Host"))
            if name in names or _is_ip(name):
                return True
            text = "Claude Usage refused this request because it does not know this host name.\n"
            if name:
                text += f"If the name is yours, restart with: claude-usage --allow-host {name}\n"
            self._send_bytes(HTTPStatus.FORBIDDEN, text.encode("utf-8"), "text/plain; charset=utf-8")
            return False

        def _origin_ok(self) -> bool:
            """Browsers name the calling site in Origin. Command-line clients send none."""
            origin = self.headers.get("Origin")
            if origin is None:
                return True
            netloc = origin.partition("://")[2].lower()
            return bool(netloc) and (
                netloc == (self.headers.get("Host") or "").strip().lower() or host_name(netloc) in extra_names
            )

        def _send_bytes(self, status: int, body: bytes, content_type: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def _send_json(self, status: int, payload: dict) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self._send_bytes(status, raw, "application/json; charset=utf-8")

        def do_GET(self) -> None:  # noqa: N802
            if not self._host_ok():
                return
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path

            if path in ("/", "/index.html"):
                self._send_bytes(HTTPStatus.OK, html_bytes, "text/html; charset=utf-8")
                return

            if path == "/api/health":
                self._send_json(HTTPStatus.OK, {"status": "ok"})
                return

            if path == "/api/config":
                with state.lock:
                    self._send_json(HTTPStatus.OK, asdict(state.config))
                return

            if path == "/api/data":
                qs = urllib.parse.parse_qs(parsed.query)
                rk = (qs.get("range") or [default_range])[0]
                if rk not in VALID_RANGES:
                    rk = default_range
                payload = state.get_payload(rk)
                self._send_json(HTTPStatus.OK, payload)
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

        def do_POST(self) -> None:  # noqa: N802
            # Read the body before any refusal: closing with unread data can reset
            # the connection and lose the reply.
            try:
                body_length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                body_length = 0
            raw = self.rfile.read(max(0, min(body_length, 65_536)))

            if not self._host_ok():
                return
            if not self._origin_ok():
                self._send_json(HTTPStatus.FORBIDDEN, {"error": "Requests from other websites are refused"})
                return
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path != "/api/config":
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})
                return

            try:
                updates = json.loads(raw.decode("utf-8"))
                if not isinstance(updates, dict):
                    raise ValueError("Expected JSON object")
            except Exception as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                return

            updated = state.update_config(updates)
            self._send_json(HTTPStatus.OK, updated)

    return ThreadingHTTPServer((host, port), Handler)
