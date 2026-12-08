"""Local state — everything the app knows about you, in one JSON file.

The state lives at ``~/.data_shredder.json`` (override the base directory
with the ``DATA_SHREDDER_HOME`` environment variable). Reports are written
to ``~/.data_shredder/reports/``. Nothing is ever uploaded anywhere: the
only code that talks to the network lives in ``checks.py``.

Responsibilities of this module — and nothing else:
  * load / save / wipe the state file (corrupt files never crash the app)
  * small typed accessors and mutators used by the rest of the app
"""
from __future__ import annotations

import copy
import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .brokers import BROKERS, STATUSES

VERSION = 2

# The complete shape of the state file. Missing keys are back-filled on
# load, so older files keep working after an upgrade.
DEFAULTS: dict[str, Any] = {
    "version": VERSION,
    "profile": None,           # {name, email, phone, city, region, username}
    "settings": {"hibp_api_key": ""},
    "brokers": {},             # broker id -> {status, updated, history[]}
    "scans": [],               # scan records, newest first (capped at 25)
    "password_checks": [],     # {ts, exposed, count} — never the password
    "footprint": {},           # platform -> {found, url, ts}
    "hibp_catalog": None,      # cached public breach-catalog summary
    "activity": [],            # human-readable event log (capped at 200)
    "last_scan": None,         # ISO timestamp of the latest completed scan
    "risk": None,              # last computed risk score
}


def utcnow() -> str:
    """ISO-8601 UTC timestamp used everywhere in the state file."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def home_dir() -> Path:
    """Base directory for all app files (``DATA_SHREDDER_HOME`` or ~)."""
    return Path(os.environ.get("DATA_SHREDDER_HOME", str(Path.home())))


def local_ts(iso: str) -> str:
    """Render a stored UTC timestamp in the user's local timezone."""
    try:
        return datetime.fromisoformat(iso).astimezone().strftime("%Y-%m-%d %H:%M")
    except Exception:
        return iso or "—"


class State:
    """Thin persistence layer around the single state JSON file."""

    def __init__(self, path: Path | None = None) -> None:
        base = home_dir()
        self.path = Path(path) if path else base / ".data_shredder.json"
        self.reports_dir = base / ".data_shredder" / "reports"
        self.data: dict[str, Any] = copy.deepcopy(DEFAULTS)
        self.load()

    # --------------------------------------------------------------- file io
    def load(self) -> None:
        try:
            if self.path.exists():
                with open(self.path, "r", encoding="utf-8") as fh:
                    stored = json.load(fh)
                if isinstance(stored, dict):
                    for key, value in DEFAULTS.items():
                        stored.setdefault(key, copy.deepcopy(value))
                    self.data = stored
        except Exception:
            # A corrupt file should never crash the app — start fresh.
            pass

    def save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.path, "w", encoding="utf-8") as fh:
                json.dump(self.data, fh, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def wipe(self) -> None:
        """Delete every trace of the app from this machine (no undo)."""
        self.data = copy.deepcopy(DEFAULTS)
        try:
            if self.path.exists():
                self.path.unlink()
        except Exception:
            pass
        shutil.rmtree(self.reports_dir, ignore_errors=True)

    # ------------------------------------------------------------- profile
    @property
    def profile(self) -> dict[str, Any]:
        return self.data.get("profile") or {}

    def hibp_key(self) -> str:
        return ((self.data.get("settings") or {}).get("hibp_api_key") or "").strip()

    # ------------------------------------------------------- broker tracker
    def broker_status(self, broker_id: str) -> str:
        entry = (self.data.get("brokers") or {}).get(broker_id)
        if isinstance(entry, dict):
            return entry.get("status", "pending")
        return "pending"

    def set_broker_status(self, broker_id: str, status: str, name: str = "") -> None:
        if status not in STATUSES:
            return
        brokers = self.data.setdefault("brokers", {})
        entry = brokers.setdefault(
            broker_id, {"status": "pending", "updated": None, "history": []}
        )
        previous = entry.get("status", "pending")
        entry["status"] = status
        entry["updated"] = utcnow()
        entry["history"] = (entry.get("history") or [])[-19:] + [
            {"at": utcnow(), "from": previous, "to": status}
        ]
        self.save()
        label = STATUSES[status][0]
        self.log_event(f"Opt-out tracker: {name or broker_id} → {label}")

    def broker_counts(self) -> dict[str, int]:
        """Status counts across the whole catalog (used by 3 screens + report)."""
        statuses = [self.broker_status(broker["id"]) for broker in BROKERS]
        return {
            "total": len(BROKERS),
            "removed": statuses.count("removed"),
            "open": sum(1 for s in statuses if s in ("exposed", "reappeared")),
            "requested": statuses.count("requested"),
            "pending": statuses.count("pending"),
        }

    # --------------------------------------------------------------- scans
    def add_scan(self, record: dict[str, Any]) -> None:
        scans = self.data.setdefault("scans", [])
        scans.insert(0, record)
        del scans[25:]
        self.data["last_scan"] = utcnow()

    def add_password_check(self, exposed: bool, count: int) -> None:
        checks = self.data.setdefault("password_checks", [])
        checks.insert(0, {"ts": utcnow(), "exposed": exposed, "count": count})
        del checks[25:]

    def latest_breach_scan(self) -> dict[str, Any] | None:
        for scan in self.data.get("scans") or []:
            if scan.get("breaches") is not None:
                return scan
        return None

    # ------------------------------------------------------------ activity
    def log_event(self, text: str) -> None:
        events = self.data.setdefault("activity", [])
        events.insert(0, {"ts": utcnow(), "text": text})
        del events[200:]
