"""Single source of truth for file paths and JSON/YAML state persistence.

Everything that touches disk goes through here so paths stay consistent
across the engines, the report generator, and the static exporter.

State layout (all plain JSON/JSONL — no database client in this process).
PostgreSQL is the engine to use if a live backend is ever started; it is not
wired up. Phase 4 live automation stays parked until paper evidence and the
safety gates in docs/future_real_trading_transition.md are met. A database
does not unlock that.

    data/state/portfolio.json         current fake portfolio
    data/state/monthly_budget.json    monthly capital + buy counters
    data/state/trade_history.json     list of executed paper trades
    data/state/signal_history.json    list of generated signals
    data/state/api_usage.json         SerpApi call counters / budget
    data/state/approvals.json         manual-approval queue (future use)
    data/state/execution_state.json   live mode / adapter / kill switch
    data/state/audit_log.jsonl        append-only audit trail
"""
from __future__ import annotations

import os
from typing import Any

from utils import append_jsonl, load_yaml, now_ist_iso, read_json, read_jsonl, write_json

# repo root = parent of src/
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CONFIG_DIR = os.path.join(ROOT, "config")
DATA_DIR = os.path.join(ROOT, "data")
RAW_DIR = os.path.join(DATA_DIR, "raw")
PROCESSED_DIR = os.path.join(DATA_DIR, "processed")
STATE_DIR = os.path.join(DATA_DIR, "state")
REPORTS_DIR = os.path.join(DATA_DIR, "reports")
DAILY_REPORTS_DIR = os.path.join(REPORTS_DIR, "daily")
PUBLIC_DATA_DIR = os.path.join(ROOT, "public", "data")

AUDIT_LOG_PATH = os.path.join(STATE_DIR, "audit_log.jsonl")

STATE_FILES = {
    "portfolio": "portfolio.json",
    "monthly_budget": "monthly_budget.json",
    "trade_history": "trade_history.json",
    "signal_history": "signal_history.json",
    "api_usage": "api_usage.json",
    "approvals": "approvals.json",
    "execution_state": "execution_state.json",
}


def ensure_dirs() -> None:
    for d in (RAW_DIR, PROCESSED_DIR, STATE_DIR, REPORTS_DIR, DAILY_REPORTS_DIR, PUBLIC_DATA_DIR):
        os.makedirs(d, exist_ok=True)


def redirect_runtime_dirs(tmp_root: str) -> None:
    """Point data/state/reports/public at a temp tree (offline tests only).

    Prevents scripts/test_*.py from wiping the live paper ledger under data/state.
    CONFIG_DIR stays on the real repo so YAML loads still work.
    """
    global DATA_DIR, RAW_DIR, PROCESSED_DIR, STATE_DIR, REPORTS_DIR
    global DAILY_REPORTS_DIR, PUBLIC_DATA_DIR, AUDIT_LOG_PATH
    DATA_DIR = os.path.join(tmp_root, "data")
    RAW_DIR = os.path.join(DATA_DIR, "raw")
    PROCESSED_DIR = os.path.join(DATA_DIR, "processed")
    STATE_DIR = os.path.join(DATA_DIR, "state")
    REPORTS_DIR = os.path.join(DATA_DIR, "reports")
    DAILY_REPORTS_DIR = os.path.join(REPORTS_DIR, "daily")
    PUBLIC_DATA_DIR = os.path.join(tmp_root, "public", "data")
    AUDIT_LOG_PATH = os.path.join(STATE_DIR, "audit_log.jsonl")
    ensure_dirs()


# --------------------------------------------------------------------------- #
# Config
# --------------------------------------------------------------------------- #
def config_path(name: str) -> str:
    return os.path.join(CONFIG_DIR, name)


def load_config(name: str) -> dict:
    """Load one config file, e.g. load_config('settings.yml')."""
    return load_yaml(config_path(name))


def load_all_configs() -> dict:
    """Load every config file into one dict keyed by base name."""
    return {
        "settings": load_config("settings.yml"),
        "broker": load_config("broker.yml"),
        "risk": load_config("risk.yml"),
        "scoring": load_config("scoring.yml"),
        "universe": load_config("universe.yml"),
        "costs": load_config("costs.yml"),
        "news": _load_optional("news.yml"),
        "evaluation": _load_optional("evaluation.yml"),
        "observation": _load_optional("observation.yml"),
        "context": _load_optional("context.yml"),
    }


def _load_optional(name: str) -> dict:
    """Load a config that may be absent on older checkouts (returns {} if missing)."""
    try:
        return load_yaml(config_path(name))
    except FileNotFoundError:
        return {}


# --------------------------------------------------------------------------- #
# State
# --------------------------------------------------------------------------- #
def state_path(name: str) -> str:
    if name not in STATE_FILES:
        raise KeyError(f"Unknown state file: {name}")
    return os.path.join(STATE_DIR, STATE_FILES[name])


def state_file(filename: str) -> str:
    """Path for an ad-hoc state file not in the fixed STATE_FILES map."""
    return os.path.join(STATE_DIR, filename)


def report_file(filename: str) -> str:
    return os.path.join(REPORTS_DIR, filename)


def public_file(filename: str) -> str:
    return os.path.join(PUBLIC_DATA_DIR, filename)


def load_state(name: str, default: Any = None) -> Any:
    return read_json(state_path(name), default if default is not None else {})


def save_state(name: str, data: Any) -> None:
    write_json(state_path(name), data)


# --------------------------------------------------------------------------- #
# Audit log (append-only JSONL)
# --------------------------------------------------------------------------- #
# GitHub rejects any blob over 100 MB. A full NIFTY 500 run writes one audit
# line per symbol, so the jsonl walks into that limit and the data commit
# never lands. Keep a recent tail well under the cap. The dashboard only
# exports the last 500 lines.
_AUDIT_MAX_BYTES = 8 * 1024 * 1024
_AUDIT_KEEP_LINES = 4000


def append_audit(record: dict) -> dict:
    """Append a single audit record. Always stamps a timestamp."""
    record = {"ts": now_ist_iso(), **record}
    append_jsonl(AUDIT_LOG_PATH, record)
    _trim_audit_log()
    return record


def _trim_audit_log() -> None:
    """Drop old audit lines once the file exceeds _AUDIT_MAX_BYTES."""
    try:
        if os.path.getsize(AUDIT_LOG_PATH) <= _AUDIT_MAX_BYTES:
            return
    except OSError:
        return
    from collections import deque
    keep: deque = deque(maxlen=_AUDIT_KEEP_LINES)
    with open(AUDIT_LOG_PATH, "r", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                keep.append(line if line.endswith("\n") else line + "\n")
    with open(AUDIT_LOG_PATH, "w", encoding="utf-8") as fh:
        fh.writelines(keep)


def read_audit(limit: int | None = None) -> list:
    records = read_jsonl(AUDIT_LOG_PATH)
    if limit is not None:
        return records[-limit:]
    return records
