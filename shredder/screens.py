"""The four tab panes — Dashboard, Live Scan, Opt-Out Tracker and Reports.

Every pane subclasses ``Pane``, which gives them the shared ``refresh_data()``
contract (called by the app whenever state changes) and a tiny ``set()``
helper for updating Static widgets by id.
"""
from __future__ import annotations

import asyncio
import secrets
import webbrowser
from datetime import datetime

import httpx
from rich.text import Text

from textual import on, work
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import (
    Button, DataTable, Input, Label, ProgressBar, RichLog, Select, Static, Switch,
)

from . import checks, scoring
from . import plugins as plugins_registry
from .brokers import BROKERS, BY_ID, CATEGORIES, STATUSES
from .state import local_ts, utcnow


class Pane(VerticalScroll):
    """Base class for tab panes: refresh contract + widget-update helper."""

    def refresh_data(self) -> None:
        """Re-render from shared state. Overridden by every pane."""

    def set(self, widget_id: str, markup: str) -> None:
        """Update a child Static's content by DOM id."""
        self.query_one(f"#{widget_id}", Static).update(markup)


# ===========================================================================
# F1 · Dashboard
# ===========================================================================
def _bar(score: int, color: str, width: int = 24) -> str:
    filled = round(width * min(100, max(0, score)) / 100)
    return f"[{color}]{'█' * filled}[/][#e5e7eb]{'░' * (width - filled)}[/]"


class DashboardPane(Pane):
    BINDINGS = [Binding("e", "edit_profile", "Edit profile", show=False)]

    def compose(self):
        with Horizontal(classes="row"):
            with Vertical(classes="card"):
                yield Static("PROFILE", classes="card-title")
                yield Static(
                    "No profile yet — press [b]E[/] to create one.",
                    id="profile-body",
                    classes="card-sub",
                )
                yield Button("Edit profile [E]", id="btn-edit", compact=True)
            with Vertical(classes="card"):
                yield Static("EXPOSURE RISK", classes="card-title")
                yield Static("[#6b7280]— / 100[/]", id="risk-value", classes="risk-value")
                yield Static(_bar(0, "#e5e7eb"), id="risk-bar")
                yield Static("Run a scan to compute your score.", id="risk-breakdown", classes="card-sub")

        with Horizontal(classes="row", id="stats-row"):
            with Vertical(classes="stat"):
                yield Static("BREACHES", classes="stat-label")
                yield Static("[#6b7280]—[/]", id="stat-breach", classes="stat-value")
            with Vertical(classes="stat"):
                yield Static("PASSWORDS EXPOSED", classes="stat-label")
                yield Static("[#6b7280]—[/]", id="stat-password", classes="stat-value")
            with Vertical(classes="stat"):
                yield Static("PLATFORMS FOUND", classes="stat-label")
                yield Static("[#6b7280]—[/]", id="stat-footprint", classes="stat-value")
            with Vertical(classes="stat"):
                yield Static("OPT-OUTS DONE", classes="stat-label")
                yield Static("[#6b7280]0[/]", id="stat-optout", classes="stat-value")

        with Horizontal(classes="row"):
            with Vertical(classes="card"):
                yield Static("BREACH CATALOG — HAVEIBEENPWNED", classes="card-title")
                yield Static("Fetching catalog…", id="catalog-body", classes="card-sub")
            with Vertical(classes="card"):
                yield Static("QUARTERLY RE-SCAN", classes="card-title")
                yield Static("No scan yet — start one on the Live Scan tab.", id="quarterly-body", classes="card-sub")

        with Vertical(classes="card"):
            yield Static("RECENT ACTIVITY", classes="card-title")
            yield RichLog(id="activity-log", markup=True, wrap=True, max_lines=100)

        with Horizontal(classes="row"):
            yield Button("Run full scan [F2]", variant="primary", id="btn-go-scan")
            yield Button("Opt-out tracker [F3]", id="btn-go-tracker")
            yield Button("New report [F4]", id="btn-go-reports")

    # -------------------------------------------------------------- handlers
    @on(Button.Pressed, "#btn-edit")
    def edit_profile(self) -> None:
        self.app.action_edit_profile()

    @on(Button.Pressed, "#btn-go-scan")
    def go_scan(self) -> None:
        self.app.action_switch_tab("tab-scan")

    @on(Button.Pressed, "#btn-go-tracker")
    def go_tracker(self) -> None:
        self.app.action_switch_tab("tab-tracker")

    @on(Button.Pressed, "#btn-go-reports")
    def go_reports(self) -> None:
        self.app.action_switch_tab("tab-reports")

    def action_edit_profile(self) -> None:
        self.app.action_edit_profile()

    # --------------------------------------------------------------- refresh
    def refresh_data(self) -> None:
        state = self.app.state
        profile = state.profile

        # -- profile card
        if profile:
            location = ", ".join(
                part for part in (profile.get("city"), profile.get("region")) if part
            )
            lines = [profile.get("name") or "—", profile.get("email") or "—"]
            if location:
                lines.append(location)
            if profile.get("username"):
                lines.append(f"@{profile['username']}")
            key_state = (
                "[#16a34a]HIBP key set[/]" if state.hibp_key() else "[#d97706]no HIBP key[/]"
            )
            lines.append(f"Breach lookups: {key_state}")
            body = "\n".join(lines)
        else:
            body = "No profile yet — press [b]E[/] to create one."
        self.set("profile-body", body)

        # -- risk card
        risk = state.data.get("risk")
        if isinstance(risk, dict) and "score" in risk:
            color = risk.get("color", "#111827")
            self.set("risk-value", f"[{color}]{risk['score']} / 100[/]  ·  [{color}]{risk['band']}[/]")
            self.set("risk-bar", _bar(risk["score"], color))
            components = risk.get("components", {})
            self.set(
                "risk-breakdown",
                " · ".join(
                    f"{label} [+{components.get(key, 0)}]"
                    for label, key in (
                        ("Breaches", "breaches"),
                        ("Passwords", "passwords"),
                        ("Footprint", "footprint"),
                        ("Brokers", "brokers"),
                    )
                ),
            )
        else:
            self.set("risk-value", "[#6b7280]— / 100[/]")
            self.set("risk-bar", _bar(0, "#e5e7eb"))
            self.set("risk-breakdown", "Run a scan (F2) to compute your score.")

        # -- stat tiles
        scan = state.latest_breach_scan()
        if scan is not None:
            count = len(scan.get("breaches") or [])
            color = "#dc2626" if count else "#16a34a"
            self.set("stat-breach", f"[{color}]{count}[/]")
        else:
            self.set("stat-breach", "[#6b7280]—[/]")

        checks_done = state.data.get("password_checks") or []
        exposed = sum(1 for check in checks_done if check.get("exposed"))
        if checks_done:
            color = "#dc2626" if exposed else "#16a34a"
            self.set("stat-password", f"[{color}]{exposed}[/] / {len(checks_done)} tested")
        else:
            self.set("stat-password", "[#6b7280]—[/]")

        footprint = state.data.get("footprint") or {}
        found = sum(1 for value in footprint.values() if value.get("found"))
        if footprint:
            color = "#d97706" if found else "#16a34a"
            self.set("stat-footprint", f"[{color}]{found}[/] / {len(footprint)}")
        else:
            self.set("stat-footprint", "[#6b7280]—[/]")

        counts = state.broker_counts()
        self.set("stat-optout", f"[#16a34a]{counts['removed']}[/] / {counts['total']}")

        # -- breach catalog card
        catalog = state.data.get("hibp_catalog")
        if isinstance(catalog, dict) and catalog.get("total"):
            latest = catalog.get("latest") or {}
            text = (
                f"Tracking {catalog['total']:,} breaches\n"
                f"~{catalog['accounts']:,} account records\n"
                f"Latest: {latest.get('title') or '—'} ({latest.get('date') or '—'})"
            )
        elif isinstance(catalog, dict) and catalog.get("unavailable"):
            text = "Catalog unavailable (offline). Stats return when a connection is up."
        else:
            text = "Fetching catalog…"
        self.set("catalog-body", text)

        # -- quarterly card
        info = scoring.next_scan_info(state)
        if info["last"]:
            if info["overdue"]:
                text = (
                    f"Last scan: {local_ts(state.data['last_scan'])}\n"
                    f"[#dc2626]OVERDUE by {-info['days_left']} days — brokers re-add data, run a scan (F2).[/]"
                )
            else:
                text = (
                    f"Last scan: {local_ts(state.data['last_scan'])}\n"
                    f"Next re-scan: {info['due']:%Y-%m-%d} — [b]{info['days_left']} days[/b]"
                )
        else:
            text = "No scan yet — start one on the Live Scan tab (F2)."
        self.set("quarterly-body", text)

        # -- activity feed
        log = self.query_one("#activity-log", RichLog)
        log.clear()
        events = (state.data.get("activity") or [])[:10]
        if events:
            for event in events:
                log.write(f"[#6b7280]{local_ts(event['ts'])}[/]  {event['text']}")
        else:
            log.write("[#6b7280]No activity yet.[/]")


# ===========================================================================
# F2 · Live Scan
# ===========================================================================
SCAN_CHECKS = [
    ("sw-breach", "Breach exposure",
     "HaveIBeenPwned account lookup — needs your own HIBP API key (paid)."),
    ("sw-password", "Password exposure",
     "Pwned Passwords check with k-anonymity — only a 5-char hash prefix is sent."),
    ("sw-footprint", "Username footprint",
     f"Probes {len(checks.PLATFORMS)} public platform profiles for your handle."),
    ("sw-dorks", "Self-OSINT dork pack",
     "Opens ready-made Google queries in your browser to hunt public exposures."),
]


def _summary_parts(record: dict) -> list[str]:
    """One-line findings summary, shared by the activity log and the pane."""
    parts = []
    if record.get("breaches") is not None:
        parts.append(f"{len(record['breaches'])} breaches")
    if record.get("password_exposed") is True:
        parts.append("password exposed")
    elif record.get("password_exposed") is False:
        parts.append("password clean")
    if record.get("footprint_total"):
        parts.append(f"footprint {record['footprint_found']}/{record['footprint_total']}")
    if record.get("dorks_opened") is not None:
        parts.append(f"{record['dorks_opened']} dorks")
    return parts


class ScanPane(Pane):
    busy = False

    def compose(self):
        with Vertical(classes="card"):
            yield Static("SCAN OPTIONS", classes="card-title")
            for switch_id, title, description in SCAN_CHECKS:
                with Horizontal(classes="check-row"):
                    with Vertical(classes="grow"):
                        yield Static(title, classes="check-name")
                        yield Static(description, classes="card-sub")
                    yield Switch(value=True, id=switch_id)
            yield Label("Password to test (optional — never stored, never logged):")
            yield Input(
                password=True,
                placeholder="type a password to check against breach corpora",
                id="pw-input",
            )
            with Horizontal(classes="row"):
                yield Button("Run scan", variant="primary", id="btn-run")
                yield Button("Cancel", variant="error", id="btn-cancel")
                yield Button("Clear log", id="btn-clear")

        with Vertical(classes="card"):
            yield Static("LIVE OUTPUT", classes="card-title")
            yield ProgressBar(id="scan-progress", show_eta=False, show_percentage=False)
            yield RichLog(id="scan-log", markup=True, highlight=False, wrap=True, max_lines=600)

        with Vertical(classes="card"):
            yield Static("SUMMARY", classes="card-title")
            yield Static("No scan in this session yet.", id="scan-summary", classes="card-sub")

    # --------------------------------------------------------------- helpers
    def log_line(self, text: str) -> None:
        self.query_one("#scan-log", RichLog).write(text)

    @on(Button.Pressed, "#btn-clear")
    def clear_log(self) -> None:
        self.query_one("#scan-log", RichLog).clear()

    # ---------------------------------------------------------------- runner
    @on(Button.Pressed, "#btn-run")
    def run_scan(self) -> None:
        if self.busy:
            self.app.notify("A scan is already running.", severity="warning")
            return
        selected = {
            switch_id
            for switch_id, _, _ in SCAN_CHECKS
            if self.query_one(f"#{switch_id}", Switch).value
        }
        if not selected:
            self.app.notify("Select at least one check.", severity="warning")
            return
        password = self.query_one("#pw-input", Input).value
        self._execute(selected, password or None)

    @on(Button.Pressed, "#btn-cancel")
    def cancel_scan(self) -> None:
        if not self.busy:
            return
        try:
            self.workers.cancel_group(self, "scan")
        except Exception:
            self.workers.cancel_all()
        self.log_line("[#d97706]Scan cancelled.[/]")

    # ---------------------------------------------------------------- worker
    @work(group="scan", exclusive=True)
    async def _execute(self, selected: set[str], password: str | None) -> None:
        state = self.app.state
        record: dict = {
            "id": secrets.token_hex(4),
            "ts": utcnow(),
            "breaches": None,
            "password_exposed": None,
            "password_count": None,
            "footprint_found": None,
            "footprint_total": None,
            "dorks_opened": None,
            "risk_after": None,
        }
        ran_any = False
        progress = self.query_one("#scan-progress", ProgressBar)

        self.busy = True
        progress.update(total=len(selected) * 100, progress=0)
        self.log_line(
            f"[#2563eb]━━━ Data Shredder scan — {datetime.now():%Y-%m-%d %H:%M} ━━━[/]"
        )
        plugin_line = plugins_registry.summary_line()
        if plugin_line:
            self.log_line(f"[#2563eb]{plugin_line}[/]")
        try:
            async with httpx.AsyncClient(
                headers={"user-agent": checks.USER_AGENT},
                timeout=httpx.Timeout(14.0),
                follow_redirects=True,
            ) as client:
                done = 0
                if "sw-breach" in selected:
                    ran_any |= await self._step_breaches(client, record)
                    done += 1
                    progress.update(progress=done * 100)
                if "sw-password" in selected:
                    ran_any |= await self._step_password(client, record, password)
                    done += 1
                    progress.update(progress=done * 100)
                if "sw-footprint" in selected:
                    ran_any |= await self._step_footprint(client, record, progress, done)
                    done += 1
                    progress.update(progress=done * 100)
                if "sw-dorks" in selected:
                    ran_any |= await self._step_dorks(record)
                    done += 1
                    progress.update(progress=done * 100)

            self.log_line("")
            if ran_any:
                self.log_line("[#16a34a]Scan complete.[/]")
        except asyncio.CancelledError:
            self.log_line("[#d97706]Scan cancelled by user.[/]")
            return
        except Exception as exc:  # defensive: a TUI crash is worse than a lost scan
            self.log_line(f"[#dc2626]Scan error: {exc}[/]")
        finally:
            self.busy = False
            try:
                self._finish(state, record, ran_any)
            except Exception:
                pass

    # -------------------------------------------------------- scan steps
    async def _step_breaches(self, client: httpx.AsyncClient, record: dict) -> bool:
        log = self.log_line
        log("")
        log("[b]1 · Breach exposure[/b] — HaveIBeenPwned")
        state = self.app.state
        email = state.profile.get("email")
        key = state.hibp_key()
        if not email:
            log("[#d97706]Skipped — no email in profile (press E to edit).[/]")
            return False
        if not key:
            log(
                "[#d97706]Skipped — no HIBP API key. Get one at "
                "https://haveibeenpwned.com/API/Key and add it via Edit profile.[/]"
            )
            return False

        log(f"Looking up {email} …")
        try:
            breaches = await checks.fetch_account_breaches(client, email, key)
        except checks.HibpError as exc:
            if exc.kind == "auth":
                log("[#dc2626]HIBP rejected the key — check it in Edit profile.[/]")
            elif exc.kind == "rate":
                log("[#d97706]Rate limited — try again in a minute.[/]")
            else:
                log(f"[#dc2626]Lookup failed: {exc}[/]")
            return False

        record["breaches"] = breaches
        if not breaches:
            log("[#16a34a]No breaches found for this account. Excellent.[/]")
        else:
            log(f"[#dc2626]{len(breaches)} breach(es) found:[/]")
            for breach in breaches:
                classes = ", ".join((breach.get("data_classes") or [])[:4]) or "n/a"
                log(
                    f"  [#dc2626]PWNED[/] {breach['title']} "
                    f"({breach.get('breach_date')}) — "
                    f"{breach.get('pwn_count', 0):,} accounts — {classes}"
                )
            log("  → change these passwords and anything that shares them.")
        return True

    async def _step_password(
        self, client: httpx.AsyncClient, record: dict, password: str | None
    ) -> bool:
        log = self.log_line
        log("")
        log("[b]2 · Password exposure[/b] — Pwned Passwords (k-anonymity)")
        if not password:
            log("[#6b7280]Skipped — no password typed above.[/]")
            return False

        try:
            result = await checks.check_password(client, password)
        except Exception as exc:
            log(f"[#dc2626]Check failed: {exc}[/]")
            return False

        record["password_exposed"] = result["exposed"]
        record["password_count"] = result["count"]
        if result["exposed"]:
            log(
                f"  [#dc2626]PWNED[/] — this password appears "
                f"{result['count']:,} times in known breach corpora."
            )
            log("  → stop using it anywhere; let a password manager generate unique ones.")
        else:
            log("  [#16a34a]Not found[/] in any known breach corpus (still: never reuse passwords).")
        self.app.state.add_password_check(result["exposed"], result["count"])
        return True

    async def _step_footprint(
        self, client: httpx.AsyncClient, record: dict, progress: ProgressBar, base: int
    ) -> bool:
        log = self.log_line
        state = self.app.state
        log("")
        log(f"[b]3 · Username footprint[/b] — {len(checks.PLATFORMS)} platforms")
        username = state.profile.get("username")
        if not username:
            log("[#d97706]Skipped — no username in profile (press E to edit).[/]")
            return False

        log(f"Probing handle @{username} …")
        total = len(checks.PLATFORMS)
        found_map: dict = {}
        done = 0
        async for result in checks.scan_footprint(client, username):
            done += 1
            progress.update(progress=(base + done / total) * 100)
            if result["status"] == "error":
                log(f"  [#d97706]ERROR[/] {result['platform']} ({result.get('detail') or 'blocked'})")
                continue
            found_map[result["platform"]] = {
                "found": result["found"],
                "url": result["url"],
                "ts": utcnow(),
            }
            if result["found"]:
                log(f"  [#16a34a]FOUND[/] {result['platform']} — {result['url']}")

        state.data["footprint"] = found_map
        record["footprint_found"] = sum(1 for value in found_map.values() if value["found"])
        record["footprint_total"] = total
        log(f"  → {record['footprint_found']} of {total} platforms publicly expose this handle.")
        return True

    async def _step_dorks(self, record: dict) -> bool:
        log = self.log_line
        log("")
        log("[b]4 · Self-OSINT dork pack[/b] — opens in your browser")
        queries = checks.build_dorks(self.app.state.profile)
        if not queries:
            log("[#d97706]Skipped — profile has no name/email/phone/username.[/]")
            return False

        opened = 0
        for query in queries:
            log(f"  • {query['title']}: {query['url']}")
            try:
                if await asyncio.to_thread(webbrowser.open, query["url"]):
                    opened += 1
            except Exception:
                pass
        record["dorks_opened"] = opened
        log(
            f"  → {opened} of {len(queries)} queries opened. Review the results, "
            "then mark what you find in the Opt-Out Tracker (F3)."
        )
        return True

    # --------------------------------------------------------------- wrap-up
    def _finish(self, state, record: dict, ran_any: bool) -> None:
        if ran_any:
            risk = scoring.compute_risk(state)
            record["risk_after"] = {"score": risk["score"], "band": risk["band"]}
            state.add_scan(record)
            parts = _summary_parts(record)
            state.log_event("Scan completed — " + (" · ".join(parts) or "no findings"))
        state.data["risk"] = scoring.compute_risk(state)
        state.save()

        self._render_summary(record)
        self.app.refresh_all()
        try:
            self.query_one("#pw-input", Input).value = ""
        except Exception:
            pass
        self.app.notify("Scan finished.", title="Data Shredder")

    def _render_summary(self, record: dict) -> None:
        risk = self.app.state.data.get("risk") or {}
        parts = [f"[b]Scan {utcnow()[:16].replace('T', ' ')}[/b]"]
        if record.get("breaches") is not None:
            count = len(record["breaches"])
            color = "#dc2626" if count else "#16a34a"
            parts.append(f"Breaches: [{color}]{count}[/]")
        if record.get("password_exposed") is not None:
            color = "#dc2626" if record["password_exposed"] else "#16a34a"
            parts.append(
                f"Password: [{color}]"
                + ("EXPOSED" if record["password_exposed"] else "clean")
                + "[/]"
            )
        if record.get("footprint_total"):
            parts.append(f"Footprint: {record['footprint_found']}/{record['footprint_total']} platforms")
        if record.get("dorks_opened") is not None:
            parts.append(f"Dorks opened: {record['dorks_opened']}")
        color = risk.get("color", "#111827")
        parts.append(
            f"Exposure risk: [{color}]{risk.get('score', 0)}/100 — {risk.get('band', '—')}[/]"
        )
        self.set("scan-summary", "\n".join(parts))


# ===========================================================================
# F3 · Opt-Out Tracker
# ===========================================================================
class BrokerTable(DataTable):
    """Broker list with per-row keyboard actions (o/e/r/d/b/c/p)."""

    BINDINGS = [
        Binding("o", "open_url", "Open opt-out", show=True),
        Binding("e", "mark('exposed')", "Exposed", show=True),
        Binding("r", "mark('requested')", "Requested", show=True),
        Binding("d", "mark('removed')", "Removed", show=True),
        Binding("b", "mark('reappeared')", "Reappeared", show=True),
        Binding("c", "mark('clear')", "Clear", show=False),
        Binding("p", "mark('pending')", "Reset", show=False),
    ]

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.pane: "TrackerPane | None" = None
        self.row_key = None

    @on(DataTable.RowHighlighted)
    def _remember_row(self, event: DataTable.RowHighlighted) -> None:
        self.row_key = event.row_key

    def action_open_url(self) -> None:
        if self.pane is not None and self.row_key is not None:
            self.pane.open_broker(self.row_key.value)

    def action_mark(self, status: str) -> None:
        if self.pane is not None and self.row_key is not None:
            self.pane.set_status(self.row_key.value, status)


class TrackerPane(Pane):
    def compose(self):
        with Vertical(classes="card"):
            yield Static("DATA BROKER OPT-OUT TRACKER", classes="card-title")
            yield Static("", id="opt-progress", classes="card-sub")
            yield Static("", id="plugins-line", classes="card-sub")
            yield Static(
                "Select a broker row, then: [b]o[/]/Enter open its opt-out page · "
                "[b]e[/] exposed · [b]r[/] request sent · [b]d[/] removed · "
                "[b]b[/] reappeared · [b]c[/] clear (not found) · [b]p[/] reset.",
                classes="card-sub",
            )
            with Horizontal(classes="row"):
                yield Select(
                    [("All categories", "all")] + [(c, c) for c in CATEGORIES],
                    value="all",
                    allow_blank=False,
                    id="sel-cat",
                )
                yield Select(
                    [("All statuses", "all")]
                    + [(label, status) for status, (label, _) in STATUSES.items()],
                    value="all",
                    allow_blank=False,
                    id="sel-status",
                )
                yield Button("Open selected opt-out", id="btn-open-selected")
        yield BrokerTable(id="broker-table")

    def on_mount(self) -> None:
        table = self.query_one("#broker-table", BrokerTable)
        table.pane = self
        table.cursor_type = "row"
        table.zebra_stripes = True
        table.add_columns(
            "Broker", "Category", "Status", "Difficulty", "Verification", "Est. time", "Region"
        )
        self.refresh_data()

    # ---------------------------------------------------------------- filter
    @on(Select.Changed, "#sel-cat")
    @on(Select.Changed, "#sel-status")
    def filter_changed(self) -> None:
        self.refresh_data()

    @on(Button.Pressed, "#btn-open-selected")
    def open_selected(self) -> None:
        table = self.query_one("#broker-table", BrokerTable)
        if table.row_key is not None:
            self.open_broker(table.row_key.value)

    @on(DataTable.RowSelected, "#broker-table")
    def row_selected(self, event: DataTable.RowSelected) -> None:
        self.open_broker(event.row_key.value)

    # --------------------------------------------------------------- actions
    def open_broker(self, broker_id: str) -> None:
        broker = BY_ID.get(broker_id)
        if not broker:
            return
        url = broker["optout_url"]
        try:
            opened = webbrowser.open(url)
        except Exception:
            opened = False
        note = broker.get("notes") or ""
        if opened:
            self.app.notify(
                f"Opened {broker['name']} opt-out. {note}",
                title="Browser",
                timeout=8,
            )
        else:
            self.app.notify(
                f"No browser available — copy this URL:\n{url}",
                title=broker["name"],
                timeout=12,
            )

    def set_status(self, broker_id: str, status: str) -> None:
        broker = BY_ID.get(broker_id)
        if not broker:
            return
        state = self.app.state
        state.set_broker_status(broker_id, status, broker["name"])
        state.data["risk"] = scoring.compute_risk(state)
        state.save()
        self.refresh_data()
        self.app.refresh_all()
        self.app.notify(
            f"{broker['name']} → {STATUSES[status][0]}",
            title="Opt-out tracker",
        )

    # --------------------------------------------------------------- refresh
    def refresh_data(self) -> None:
        state = self.app.state
        table = self.query_one("#broker-table", BrokerTable)
        keep = table.row_key.value if table.row_key is not None else None
        try:
            category = self.query_one("#sel-cat", Select).value or "all"
            status_filter = self.query_one("#sel-status", Select).value or "all"
        except Exception:
            category = status_filter = "all"

        rows = []
        for broker in BROKERS:
            status = state.broker_status(broker["id"])
            if category != "all" and broker["category"] != category:
                continue
            if status_filter != "all" and status != status_filter:
                continue
            rows.append((broker, status))

        table.clear()
        for broker, status in rows:
            label, color = STATUSES.get(status, (status, "#111827"))
            table.add_row(
                broker["name"],
                broker["category"],
                Text(label, style=color),
                broker["difficulty"],
                broker["verification"],
                broker["days"],
                broker["region"],
                key=broker["id"],
            )

        # Keep the cursor on the same broker after the rebuild that every
        # status change / filter change triggers (falls back to row 0).
        if keep is not None:
            for index, (broker, _status) in enumerate(rows):
                if broker["id"] == keep:
                    try:
                        table.move_cursor(row=index)
                    except Exception:
                        pass
                    break

        counts = state.broker_counts()
        self.set(
            "opt-progress",
            f"[#16a34a]{counts['removed']}[/]/{counts['total']} removed · "
            f"[#dc2626]{counts['open']}[/] exposures open · "
            f"[#d97706]{counts['requested']}[/] requested · "
            f"[#6b7280]{counts['pending']}[/] unchecked · {len(rows)} shown",
        )

        # Plugins line: what regional packs add to the catalog right now.
        plugin_line = plugins_registry.summary_line()
        if plugins_registry.ERRORS:
            plugin_line = f"[#dc2626]Plugin problem: {plugins_registry.ERRORS[0]}[/]"
        self.set("plugins-line", f"[#2563eb]{plugin_line}[/]" if plugin_line else "")


# ===========================================================================
# F4 · Reports
# ===========================================================================
class ReportsPane(Pane):
    def compose(self):
        with Vertical(classes="card"):
            yield Static("QUARTERLY RE-SCAN", classes="card-title")
            yield Static("", id="quarterly-body", classes="card-sub")
        with Vertical(classes="card"):
            yield Static("SCAN HISTORY", classes="card-title")
            yield DataTable(id="scan-table")
        with Vertical(classes="card"):
            yield Static("EXPORT", classes="card-title")
            with Horizontal(classes="row"):
                yield Button("Generate Markdown report", variant="primary", id="btn-report")
                yield Button("Export state (JSON)", id="btn-json")
            yield RichLog(id="report-preview", markup=False, wrap=True, max_lines=400)
        with Vertical(classes="card"):
            yield Static("DANGER ZONE", classes="card-title")
            yield Static(
                "Deletes the local profile, every scan result, tracker state and all "
                "exported reports from this machine. There is no undo.",
                classes="card-sub",
            )
            yield Button("Wipe all local data", variant="error", id="btn-wipe")

    def on_mount(self) -> None:
        table = self.query_one("#scan-table", DataTable)
        table.cursor_type = "row"
        table.zebra_stripes = True
        table.add_columns("When", "Findings", "Risk after")
        self.refresh_data()

    # --------------------------------------------------------------- actions
    @on(Button.Pressed, "#btn-report")
    def generate_report(self) -> None:
        state = self.app.state
        path, content = scoring.write_report(state)
        state.log_event(f"Markdown report generated: {path.name}")
        state.save()
        preview = self.query_one("#report-preview", RichLog)
        preview.clear()
        for line in content.splitlines():
            preview.write(line)
        self.refresh_data()
        self.app.notify(f"Saved: {path}", title="Report", timeout=10)

    @on(Button.Pressed, "#btn-json")
    def export_json(self) -> None:
        state = self.app.state
        path = scoring.export_json(state)
        state.log_event(f"State exported: {path.name}")
        state.save()
        self.app.notify(f"Saved: {path}", title="Export", timeout=10)

    @on(Button.Pressed, "#btn-wipe")
    def wipe(self) -> None:
        from .app import ConfirmScreen  # late import: app imports screens

        self.app.push_screen(
            ConfirmScreen(
                "Delete ALL local Data Shredder data?\n"
                "Profile, scans, tracker and reports will be erased from this machine."
            )
        )

    # --------------------------------------------------------------- refresh
    def refresh_data(self) -> None:
        state = self.app.state

        # -- quarterly card
        info = scoring.next_scan_info(state)
        if info["last"]:
            if info["overdue"]:
                text = (
                    f"Last scan: {local_ts(state.data['last_scan'])}\n"
                    f"[#dc2626][b]OVERDUE by {-info['days_left']} days[/b] — run a scan now (F2).[/]"
                )
            else:
                text = (
                    f"Last scan: {local_ts(state.data['last_scan'])}\n"
                    f"Next quarterly scan: [b]{info['due']:%Y-%m-%d}[/b] — {info['days_left']} days left. "
                    "Data brokers re-import profiles constantly; a 90-day cycle "
                    "matches what DeleteMe-style services do."
                )
        else:
            text = (
                "No scan recorded yet. Quarterly re-scans are what catches brokers "
                "that re-list your data after a removal."
            )
        self.set("quarterly-body", text)

        # -- scan history
        table = self.query_one("#scan-table", DataTable)
        table.clear()
        for scan in (state.data.get("scans") or [])[:20]:
            when = local_ts(scan.get("ts", ""))
            parts = []
            if scan.get("breaches") is not None:
                parts.append(f"breaches: {len(scan['breaches'])}")
            if scan.get("password_exposed") is not None:
                parts.append("password: " + ("exposed" if scan["password_exposed"] else "clean"))
            if scan.get("footprint_total"):
                parts.append(f"footprint: {scan['footprint_found']}/{scan['footprint_total']}")
            if scan.get("dorks_opened") is not None:
                parts.append(f"dorks: {scan['dorks_opened']}")
            findings = " · ".join(parts) or "—"
            risk_after = scan.get("risk_after") or {}
            risk = (
                f"{risk_after.get('score', '—')}/100 {risk_after.get('band', '')}".strip()
                if risk_after
                else "—"
            )
            table.add_row(when, findings, risk)
