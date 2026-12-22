"""API list pricing, cache TTL multipliers, and context limits for Claude models.

All rates are USD per 1,000,000 tokens.
Subscription (Pro / Max / Team) users do not pay API rates directly; these figures
represent "API-equivalent" list cost so you can measure workload value & cache savings.

Anthropic prompt caching rates:
- Cache Read: ~0.05x–0.10x of base input rate (per model spec)
- Cache Write (5-minute ephemeral TTL): 1.25x base input rate
- Cache Write (1-hour ephemeral TTL, Claude Code's main default): 2.00x base input rate
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

PRICES_UPDATED = "2026-12"

CACHE_WRITE_5M_MULT = 1.25
CACHE_WRITE_1H_MULT = 2.00


@dataclass(frozen=True)
class ModelSpec:
    canonical: str
    label: str
    tier: str  # "opus" | "fable" | "sonnet" | "haiku" | "other"
    input_per_m: float
    cache_read_per_m: float
    output_per_m: float
    context_limit: int
    cache_write_5m_per_m: float | None = None
    cache_write_1h_per_m: float | None = None

    def __post_init__(self) -> None:
        if self.cache_write_5m_per_m is None:
            object.__setattr__(
                self,
                "cache_write_5m_per_m",
                round(self.input_per_m * CACHE_WRITE_5M_MULT, 6),
            )
        if self.cache_write_1h_per_m is None:
            object.__setattr__(
                self,
                "cache_write_1h_per_m",
                round(self.input_per_m * CACHE_WRITE_1H_MULT, 6),
            )


# Reference API list rates (USD / 1M tokens) and context window limits.
MODEL_SPECS: dict[str, ModelSpec] = {
    # Opus family
    "claude-opus-5-6": ModelSpec("claude-opus-5-6", "Claude Opus 5.6", "opus", 4.00, 0.20, 20.00, 1_000_000),
    "claude-opus-5-5": ModelSpec("claude-opus-5-5", "Claude Opus 5.5", "opus", 4.00, 0.20, 20.00, 1_000_000),
    "claude-opus-5": ModelSpec("claude-opus-5", "Claude Opus 5", "opus", 5.00, 0.50, 25.00, 1_000_000),
    "claude-opus-4-8": ModelSpec("claude-opus-4-8", "Claude Opus 4.8", "opus", 5.00, 0.50, 25.00, 1_000_000),
    "claude-opus-4-7": ModelSpec("claude-opus-4-7", "Claude Opus 4.7", "opus", 5.00, 0.50, 25.00, 1_000_000),
    "claude-opus-4-6": ModelSpec("claude-opus-4-6", "Claude Opus 4.6", "opus", 5.00, 0.50, 25.00, 1_000_000),
    "claude-opus-4-5": ModelSpec("claude-opus-4-5", "Claude Opus 4.5", "opus", 5.00, 0.50, 25.00, 200_000),
    "claude-opus-4-1": ModelSpec("claude-opus-4-1", "Claude Opus 4.1", "opus", 15.00, 1.50, 75.00, 200_000),
    "claude-opus-4": ModelSpec("claude-opus-4", "Claude Opus 4", "opus", 15.00, 1.50, 75.00, 200_000),
    # Fable family
    "claude-fable-5-2": ModelSpec("claude-fable-5-2", "Claude Fable 5.2", "fable", 8.00, 0.20, 40.00, 1_000_000),
    "claude-fable-5-1": ModelSpec("claude-fable-5-1", "Claude Fable 5.1", "fable", 10.00, 0.25, 50.00, 1_000_000),
    "claude-fable-5": ModelSpec("claude-fable-5", "Claude Fable 5", "fable", 10.00, 1.00, 50.00, 1_000_000),
    # Sonnet family
    "claude-sonnet-5-6": ModelSpec("claude-sonnet-5-6", "Claude Sonnet 5.6", "sonnet", 2.00, 0.10, 10.00, 1_000_000),
    "claude-sonnet-5-5": ModelSpec("claude-sonnet-5-5", "Claude Sonnet 5.5", "sonnet", 2.00, 0.10, 10.00, 1_000_000),
    "claude-sonnet-5": ModelSpec("claude-sonnet-5", "Claude Sonnet 5", "sonnet", 2.00, 0.20, 10.00, 1_000_000),
    "claude-sonnet-4-6": ModelSpec("claude-sonnet-4-6", "Claude Sonnet 4.6", "sonnet", 3.00, 0.30, 15.00, 1_000_000),
    "claude-sonnet-4-5": ModelSpec("claude-sonnet-4-5", "Claude Sonnet 4.5", "sonnet", 3.00, 0.30, 15.00, 200_000),
    "claude-sonnet-4": ModelSpec("claude-sonnet-4", "Claude Sonnet 4", "sonnet", 3.00, 0.30, 15.00, 200_000),
    "claude-3-7-sonnet": ModelSpec("claude-3-7-sonnet", "Claude 3.7 Sonnet", "sonnet", 3.00, 0.30, 15.00, 200_000),
    "claude-3-5-sonnet": ModelSpec("claude-3-5-sonnet", "Claude 3.5 Sonnet", "sonnet", 3.00, 0.30, 15.00, 200_000),
    # Haiku family
    "claude-haiku-5-5": ModelSpec("claude-haiku-5-5", "Claude Haiku 5.5", "haiku", 0.10, 0.01, 0.50, 1_000_000),
    "claude-haiku-4-5": ModelSpec("claude-haiku-4-5", "Claude Haiku 4.5", "haiku", 1.00, 0.10, 5.00, 200_000),
    "claude-3-5-haiku": ModelSpec("claude-3-5-haiku", "Claude 3.5 Haiku", "haiku", 0.80, 0.08, 4.00, 200_000),
}

# Whole-request tiered pricing when prompt tokens (input + cache_read + cache_write)
# exceed the long-context threshold: canonical -> (threshold, (input, cache_read, output)).
LONG_CONTEXT_RATES: dict[str, tuple[int, tuple[float, float, float]]] = {
    "claude-haiku-5-5": (100_000, (0.50, 0.05, 2.50)),
}

_DATE_RE = re.compile(r"-\d{8}$")
_CTX_TAG_RE = re.compile(r"\[(\d+)([km])\]$", re.IGNORECASE)
_EFFORT_RE = re.compile(r"-(?:minimal|low|medium|high|xhigh|max)$", re.IGNORECASE)


def _infer_tier(canonical: str) -> str:
    if "opus" in canonical:
        return "opus"
    if "fable" in canonical:
        return "fable"
    if "sonnet" in canonical:
        return "sonnet"
    if "haiku" in canonical:
        return "haiku"
    return "other"


def normalize_model(raw: str | None) -> str:
    """Normalize a Claude model ID (strip date stamp or [1m] context tag) without blind prefix fallback."""
    if not raw:
        return "unknown"
    s = raw.strip().lower()
    if s in MODEL_SPECS:
        return s
    s = _CTX_TAG_RE.sub("", s).strip()
    if s in MODEL_SPECS:
        return s
    s = _DATE_RE.sub("", s)
    if s in MODEL_SPECS:
        return s
    s = _EFFORT_RE.sub("", s)
    return s


def prettify_model_name(canonical: str) -> str:
    if canonical in MODEL_SPECS:
        return MODEL_SPECS[canonical].label
    if not canonical or canonical == "unknown":
        return "Unknown Model"
    m = re.match(r"^claude-([a-z]+)-([\d-]+)$", canonical)
    if m:
        return f"Claude {m.group(1).title()} {m.group(2).replace('-', '.')}"
    parts = canonical.replace("_", "-").split("-")
    return " ".join(p.capitalize() for p in parts)


def load_custom_prices(path: str | Path | None) -> dict[str, ModelSpec]:
    """Load optional JSON price overrides.

    Supports both object format:
      {"claude-opus-5-5": {"input": 4.0, "cache_read": 0.2, "cache_write_5m": 5.0, "cache_write_1h": 8.0, "output": 20.0, "context_limit": 1000000}}
    and compact list format (compatible with claude-wrapped):
      {"claude-opus-5-5": [4.0, 20.0, 0.20]}  # [input, output, cache_read] or [input, output, cache_read, cache_write]
    """
    specs = dict(MODEL_SPECS)
    if not path:
        return specs
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Custom prices JSON must be an object mapping model IDs to pricing specs.")
    for raw_name, cfg in raw.items():
        key = normalize_model(raw_name)
        existing = specs.get(key)
        if isinstance(cfg, list):
            if len(cfg) not in (3, 4):
                raise ValueError(
                    f"Invalid price list for {raw_name!r}: expected [input, output, cache_read] or [input, output, cache_read, cache_write]"
                )
            inp = float(cfg[0])
            out = float(cfg[1])
            cr = float(cfg[2])
            cw5 = float(cfg[3]) if len(cfg) == 4 else round(inp * CACHE_WRITE_5M_MULT, 6)
            cw1h = float(cfg[3]) if len(cfg) == 4 else round(inp * CACHE_WRITE_1H_MULT, 6)
            ctx = existing.context_limit if existing else 200_000
            tier = existing.tier if existing else _infer_tier(key)
            label = existing.label if existing else prettify_model_name(key)
            specs[key] = ModelSpec(key, label, tier, inp, cr, out, ctx, cw5, cw1h)
        elif isinstance(cfg, dict):
            inp = float(cfg.get("input", existing.input_per_m if existing else 0.0))
            cr = float(cfg.get("cache_read", existing.cache_read_per_m if existing else inp * 0.1))
            out = float(cfg.get("output", existing.output_per_m if existing else 0.0))
            ctx = int(cfg.get("context_limit", existing.context_limit if existing else 200_000))
            tier = str(cfg.get("tier", existing.tier if existing else _infer_tier(key)))
            label = str(cfg.get("label", existing.label if existing else prettify_model_name(key)))
            if "cache_write_5m" in cfg:
                cw5 = float(cfg["cache_write_5m"])
            elif "cache_write" in cfg:
                cw5 = float(cfg["cache_write"])
            elif existing is not None and "input" not in cfg:
                cw5 = existing.cache_write_5m_per_m
            else:
                cw5 = round(inp * CACHE_WRITE_5M_MULT, 6)

            if "cache_write_1h" in cfg:
                cw1h = float(cfg["cache_write_1h"])
            elif "cache_write" in cfg:
                cw1h = float(cfg["cache_write"])
            elif existing is not None and "input" not in cfg:
                cw1h = existing.cache_write_1h_per_m
            else:
                cw1h = round(inp * CACHE_WRITE_1H_MULT, 6)
            specs[key] = ModelSpec(key, label, tier, inp, cr, out, ctx, cw5, cw1h)
        else:
            raise ValueError(f"Invalid price entry for {raw_name!r}")
    return specs


def get_model_spec(raw_model: str | None, specs: dict[str, ModelSpec] | None = None) -> ModelSpec | None:
    catalog = specs if specs is not None else MODEL_SPECS
    key = normalize_model(raw_model)
    return catalog.get(key)


def context_limit_for_model(raw_model: str | None, specs: dict[str, ModelSpec] | None = None) -> int:
    if raw_model and isinstance(raw_model, str):
        m = _CTX_TAG_RE.search(raw_model.strip())
        if m:
            num = int(m.group(1))
            unit = m.group(2).lower()
            return num * (1_000_000 if unit == "m" else 1_000)
    spec = get_model_spec(raw_model, specs)
    if spec is not None:
        return spec.context_limit
    return 200_000


@dataclass(frozen=True)
class CostBreakdown:
    input_cost: float
    cache_read_cost: float
    cache_write_cost: float
    cache_write_5m_cost: float
    cache_write_1h_cost: float
    output_cost: float
    total_cost: float
    uncached_equivalent_cost: float
    cache_savings: float
    priced: bool


def calculate_cost(
    raw_model: str | None,
    input_tokens: int,
    cache_read_tokens: int,
    output_tokens: int,
    specs: dict[str, ModelSpec] | None = None,
    cache_write_tokens: int = 0,
    cache_write_5m_tokens: int | None = None,
    cache_write_1h_tokens: int | None = None,
) -> CostBreakdown:
    """Calculate API-equivalent USD cost with 5m/1h cache write TTL & long-context tiers."""
    catalog = specs if specs is not None else MODEL_SPECS
    key = normalize_model(raw_model)
    spec = catalog.get(key)
    if spec is None:
        return CostBreakdown(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, False)

    prompt_tokens = input_tokens + cache_read_tokens + cache_write_tokens
    pin = spec.input_per_m
    pread = spec.cache_read_per_m
    pout = spec.output_per_m
    pcw5 = spec.cache_write_5m_per_m if spec.cache_write_5m_per_m is not None else pin * CACHE_WRITE_5M_MULT
    pcw1h = spec.cache_write_1h_per_m if spec.cache_write_1h_per_m is not None else pin * CACHE_WRITE_1H_MULT

    # Apply long-context whole-request tier when using built-in default pricing
    if key in LONG_CONTEXT_RATES and spec == MODEL_SPECS.get(key):
        threshold, (l_in, l_cr, l_out) = LONG_CONTEXT_RATES[key]
        if prompt_tokens > threshold:
            pin, pread, pout = l_in, l_cr, l_out
            pcw5 = pin * CACHE_WRITE_5M_MULT
            pcw1h = pin * CACHE_WRITE_1H_MULT

    # Resolve 5m vs 1h split cleanly
    if cache_write_5m_tokens is not None or cache_write_1h_tokens is not None:
        cw5 = max(0, int(cache_write_5m_tokens or 0))
        cw1h = max(0, int(cache_write_1h_tokens or 0))
        if cw5 + cw1h < cache_write_tokens:
            cw1h += cache_write_tokens - (cw5 + cw1h)
        elif cw5 + cw1h > cache_write_tokens and cache_write_tokens > 0:
            cw5 = min(cw5, cache_write_tokens)
            cw1h = max(0, cache_write_tokens - cw5)
    else:
        cw5 = max(0, cache_write_tokens)
        cw1h = 0

    inp_c = (input_tokens / 1_000_000.0) * pin
    cr_c = (cache_read_tokens / 1_000_000.0) * pread
    cw5_c = (cw5 / 1_000_000.0) * pcw5
    cw1h_c = (cw1h / 1_000_000.0) * pcw1h
    cw_c = cw5_c + cw1h_c
    out_c = (output_tokens / 1_000_000.0) * pout
    total_c = inp_c + cr_c + cw_c + out_c

    # What this step would have cost without prompt caching (all prompt tokens at base input rate)
    uncached_equiv = (prompt_tokens / 1_000_000.0) * pin + out_c
    savings = max(0.0, uncached_equiv - total_c)

    return CostBreakdown(
        input_cost=inp_c,
        cache_read_cost=cr_c,
        cache_write_cost=cw_c,
        cache_write_5m_cost=cw5_c,
        cache_write_1h_cost=cw1h_c,
        output_cost=out_c,
        total_cost=total_c,
        uncached_equivalent_cost=uncached_equiv,
        cache_savings=savings,
        priced=True,
    )
