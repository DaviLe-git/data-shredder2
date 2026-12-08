"""Interpretation layer — turn raw local state into human answers.

Everything here is computed from the local state file, offline:

  * compute_risk()      — 0-100 exposure score with component breakdown
  * next_scan_info()    — the quarterly re-scan schedule (single source)
  * recommendations()   — prioritized advice derived from real findings
  * generate_markdown() / write_report() — the Markdown report
  * export_json()       — full state export
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from .brokers import BROKERS, BY_ID
from .state import State, local_ts, utcnow
from . import plugins as _plugins

RESCAN_DAYS = 90

# Data classes that make a breach materially worse than a plain email leak.
SENSITIVE_CLASSES = {
    "Passwords",
    "Password hints",
    "Credit cards",
    "Credit card data",
    "Social security numbers",
    "Bank account numbers",
    "Security questions and answers",
    "Historical passwords",
}

# Risk bands: score ceiling -> (label, color).
BANDS = (
    (20, "Low", "#16a34a"),
    (45, "Moderate", "#d97706"),
    (70, "High", "#ea580c"),
    (100, "Critical", "#dc2626"),
)

# Report sorting: worst statuses first.
REPORT_STATUS_ORDER = {
    "exposed": 0, "reappeared": 1, "requested": 2, "pending": 3, "clear": 4, "removed": 5,
}


# ---------------------------------------------------------------------------
# Risk score
# ---------------------------------------------------------------------------
def band_for(score: int) -> tuple[str, str]:
    for cap, label, color in BANDS:
        if score <= cap:
            return label, color
    return "Critical", "#dc2626"


def compute_risk(state: State) -> dict[str, Any]:
    """Combine every real finding into a 0-100 exposure score.

    Components (additive, capped individually):
      breaches  — 8 pts for the first breach, +4 per extra (cap 36),
                  +6 if any breach exposed sensitive data classes
      passwords — 12 pts per exposed password check (cap 24)
      footprint — 2 pts per platform where the handle is public (cap 20)
      brokers   — 5 pts per open broker exposure (cap 20)
    """
    scan = state.latest_breach_scan()
    breaches = (scan or {}).get("breaches") or []
    n_breaches = len(breaches)
    sensitive = any(
        data_class in SENSITIVE_CLASSES
        for breach in breaches
        for data_class in breach.get("data_classes") or []
    )

    password_exposed = sum(
        1 for check in state.data.get("password_checks") or [] if check.get("exposed")
    )
    footprint_found = sum(
        1 for value in (state.data.get("footprint") or {}).values() if value.get("found")
    )
    open_exposures = state.broker_counts()["open"]

    c_breach = 0
    if n_breaches:
        c_breach = min(36, 8 + 4 * (n_breaches - 1)) + (6 if sensitive else 0)
    c_password = min(24, password_exposed * 12)
    c_footprint = min(20, footprint_found * 2)
    c_brokers = min(20, open_exposures * 5)

    score = min(100, c_breach + c_password + c_footprint + c_brokers)
    label, color = band_for(score)

    return {
        "score": score,
        "band": label,
        "color": color,
        "components": {
            "breaches": c_breach,
            "passwords": c_password,
            "footprint": c_footprint,
            "brokers": c_brokers,
        },
        "detail": {
            "breach_count": n_breaches,
            "sensitive_classes": sensitive,
            "passwords_exposed": password_exposed,
            "platforms_found": footprint_found,
            "open_exposures": open_exposures,
        },
        "ts": utcnow(),
    }


# ---------------------------------------------------------------------------
# Quarterly re-scan schedule (single source for dashboard, reports tab, report)
# ---------------------------------------------------------------------------
def next_scan_info(state: State) -> dict[str, Any]:
    """Return {last, due, days_left, overdue}; last is None when never scanned."""
    raw = state.data.get("last_scan")
    if not raw:
        return {"last": None, "due": None, "days_left": None, "overdue": False}
    try:
        last = datetime.fromisoformat(raw)
    except ValueError:
        return {"last": None, "due": None, "days_left": None, "overdue": False}
    due = last + timedelta(days=RESCAN_DAYS)
    days_left = (due - datetime.now(last.tzinfo)).days
    return {"last": last, "due": due, "days_left": days_left, "overdue": days_left < 0}


# ---------------------------------------------------------------------------
# Recommendations
# ---------------------------------------------------------------------------
def recommendations(state: State) -> list[str]:
    tips: list[str] = []

    scan = state.latest_breach_scan()
    breaches = (scan or {}).get("breaches") or []
    if breaches:
        with_passwords = [
            breach for breach in breaches
            if "Passwords" in (breach.get("data_classes") or [])
        ]
        if with_passwords:
            names = ", ".join(breach["title"] for breach in with_passwords[:4])
            tips.append(
                f"Passwords were exposed in: {names}. Change those credentials now "
                "and stop reusing them across sites."
            )
        tips.append(
            "Enable two-factor authentication everywhere a breach exposed "
            "credentials or security answers."
        )

    password_exposed = [
        check for check in state.data.get("password_checks") or [] if check.get("exposed")
    ]
    if password_exposed:
        tips.append(
            "A password you tested appears in known breach corpora — retire it "
            "immediately and let a password manager generate unique ones."
        )

    footprint = state.data.get("footprint") or {}
    found_platforms = [name for name, value in footprint.items() if value.get("found")]
    if len(found_platforms) >= 4:
        tips.append(
            f"Your handle is publicly visible on {len(found_platforms)} platforms "
            f"({', '.join(found_platforms[:5])}...). Review privacy settings or "
            "rename little-used accounts."
        )

    counts = state.broker_counts()
    if counts["open"]:
        open_ids = [
            broker_id for broker_id, entry in (state.data.get("brokers") or {}).items()
            if isinstance(entry, dict) and entry.get("status") in ("exposed", "reappeared")
        ]
        easy = [
            BY_ID[broker_id]["name"] for broker_id in open_ids
            if BY_ID.get(broker_id, {}).get("difficulty") == "Easy"
        ]
        hint = f" Start with the easy ones: {', '.join(easy[:5])}." if easy else ""
        tips.append(
            f"{counts['open']} data-broker exposure(s) are still open — submit their "
            f"opt-outs and track them here.{hint}"
        )

    if counts["removed"]:
        tips.append(
            f"{counts['removed']} broker profile(s) removed. Re-check them quarterly — "
            "brokers re-import data and listings often come back."
        )

    if not tips:
        tips.append(
            "No exposures recorded yet. Run a full scan (F2) and the dork pack to "
            "establish your baseline."
        )
    return tips


# ---------------------------------------------------------------------------
# Markdown report
# ---------------------------------------------------------------------------
def redact_email(email: str | None) -> str:
    if not email or "@" not in email:
        return "—"
    local, _, domain = email.partition("@")
    if len(local) <= 2:
        return f"{local[0]}*@{domain}" if local else "—"
    return f"{local[:2]}{'*' * (len(local) - 2)}@{domain}"


def _tracked_brokers(state: State) -> list[tuple[str, dict]]:
    """Brokers whose status was touched (anything but pending), worst first."""
    rows = [
        (state.broker_status(broker["id"]), broker)
        for broker in BROKERS
        if state.broker_status(broker["id"]) != "pending"
    ]
    rows.sort(key=lambda item: REPORT_STATUS_ORDER.get(item[0], 9))
    return rows


def generate_markdown(state: State) -> str:
    profile = state.profile
    risk = state.data.get("risk") or compute_risk(state)

    scan = state.latest_breach_scan()
    breaches = (scan or {}).get("breaches") or []
    has_breach_scan = scan is not None

    password_checks = state.data.get("password_checks") or []
    footprint = state.data.get("footprint") or {}
    found_footprint = [
        (name, value) for name, value in footprint.items() if value.get("found")
    ]
    counts = state.broker_counts()

    lines: list[str] = []
    add = lines.append

    add("# Data Shredder — Privacy Report")
    add("")
    add(f"*Generated {datetime.now().strftime('%Y-%m-%d %H:%M')} · all data collected locally*")
    plugin_line = _plugins.summary_line()
    if plugin_line:
        add(f"*{plugin_line}*")
    add("")

    add("## Profile")
    add(f"- Name: {profile.get('name') or '—'}")
    add(f"- Email: {redact_email(profile.get('email'))}")
    location = ", ".join(x for x in (profile.get("city"), profile.get("region")) if x)
    add(f"- Location: {location or '—'}")
    add(f"- Username: {profile.get('username') or '—'}")
    add("")

    add("## Exposure risk")
    add(f"**{risk.get('score', 0)}/100 — {risk.get('band', '—')}**")
    add("")
    add("| Component | Points |")
    add("|---|---|")
    for label, key in (
        ("Breach exposure", "breaches"),
        ("Password exposure", "passwords"),
        ("Digital footprint", "footprint"),
        ("Open broker exposures", "brokers"),
    ):
        add(f"| {label} | {risk.get('components', {}).get(key, 0)} |")
    add("")

    add("## Breach exposure (HaveIBeenPwned)")
    if breaches:
        add("| Breach | Date | Accounts | Data exposed |")
        add("|---|---|---|---|")
        for breach in breaches:
            classes = ", ".join((breach.get("data_classes") or [])[:6]) or "n/a"
            add(
                f"| {breach['title']} | {breach.get('breach_date') or '—'} | "
                f"{breach.get('pwn_count', 0):,} | {classes} |"
            )
    elif has_breach_scan:
        add("No breaches found for this account.")
    else:
        add("No breach lookup performed yet (requires an HIBP API key).")
    add("")

    add("## Password exposure checks")
    if password_checks:
        add("| When | Result | Times seen |")
        add("|---|---|---|")
        for check in password_checks:
            result = "EXPOSED" if check.get("exposed") else "clean"
            add(f"| {local_ts(check.get('ts', ''))} | {result} | {check.get('count', 0):,} |")
        add("")
        add("*Only dates and counts are stored — never the passwords themselves.*")
    else:
        add("No password checks recorded yet.")
    add("")

    add("## Digital footprint (username scan)")
    if found_footprint:
        add("| Platform | Public profile |")
        add("|---|---|")
        for name, value in sorted(found_footprint):
            add(f"| {name} | {value.get('url', '')} |")
        add("")
        add(f"{len(found_footprint)} of {len(footprint)} checked platforms expose this handle.")
    else:
        add("No username footprint scan recorded yet.")
    add("")

    add("## Data broker opt-out tracker")
    add(
        f"**{counts['removed']}/{counts['total']} removed** · {counts['open']} exposures open · "
        f"{counts['requested']} requested · {counts['pending']} pending"
    )
    add("")
    rows = _tracked_brokers(state)
    if rows:
        add("| Status | Broker | Category | Opt-out |")
        add("|---|---|---|---|")
        for status, broker in rows:
            label = {
                "exposed": "EXPOSED",
                "reappeared": "REAPPEARED",
                "requested": "Requested",
                "removed": "Removed",
                "clear": "Clear",
            }.get(status, status)
            add(
                f"| {label} | {broker['name']} | {broker['category']} | "
                f"[open opt-out]({broker['optout_url']}) |"
            )
    else:
        add("No broker statuses recorded yet — run the dork pack (F2) and mark what you find.")
    add("")

    add("## Recommendations")
    for tip in recommendations(state):
        add(f"- {tip}")
    add("")

    add("## Next quarterly re-scan")
    info = next_scan_info(state)
    if info["last"]:
        if info["overdue"]:
            add(
                f"Last scan {info['last'].date()} · re-scan **OVERDUE by "
                f"{-info['days_left']} days** — run it now."
            )
        else:
            add(
                f"Last scan {info['last'].date()} · next re-scan due "
                f"**{info['due'].date()}** ({info['days_left']} days)."
            )
    else:
        add("No scan recorded yet.")
    add("")

    return "\n".join(lines)


def write_report(state: State) -> tuple[Path, str]:
    """Render the Markdown report and save it under the reports directory."""
    state.reports_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = state.reports_dir / f"report-{stamp}.md"
    path.write_text(generate_markdown(state), encoding="utf-8")
    return path, path.read_text(encoding="utf-8")


def export_json(state: State) -> Path:
    """Dump the full state (including profile) as JSON for backup/review."""
    state.reports_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = state.reports_dir / f"state-export-{stamp}.json"
    path.write_text(
        json.dumps(state.data, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return path
