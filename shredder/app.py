"""App shell — window chrome, tab navigation, global CSS, first-run wizard,
wipe confirmation and the background HIBP catalog fetch.

The four tab panes themselves live in ``screens.py``; this module owns
everything app-level.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

import httpx
from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import (
    Button, Footer, Header, Input, Label, Static, TabbedContent, TabPane,
)

from . import checks
from .screens import DashboardPane, ReportsPane, ScanPane, TrackerPane
from .state import State


class ShredderApp(App):
    """Tabbed shell: Dashboard (F1) · Live Scan (F2) · Tracker (F3) · Reports (F4)."""

    TITLE = "DATA SHREDDER"
    SUB_TITLE = "local-first personal data removal toolkit"
    CSS_PATH = "shredder.tcss"

    BINDINGS = [
        Binding("f1", "switch_tab('tab-dashboard')", "Dashboard", show=True),
        Binding("f2", "switch_tab('tab-scan')", "Live Scan", show=True),
        Binding("f3", "switch_tab('tab-tracker')", "Opt-Out Tracker", show=True),
        Binding("f4", "switch_tab('tab-reports')", "Reports", show=True),
        Binding("q", "quit", "Quit", show=True),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.state = State()

    # ---------------------------------------------------------------- layout
    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with TabbedContent(initial="tab-dashboard"):
            with TabPane("Dashboard", id="tab-dashboard"):
                yield DashboardPane()
            with TabPane("Live Scan", id="tab-scan"):
                yield ScanPane()
            with TabPane("Opt-Out Tracker", id="tab-tracker"):
                yield TrackerPane()
            with TabPane("Reports", id="tab-reports"):
                yield ReportsPane()
        yield Footer()

    def on_mount(self) -> None:
        try:
            self.theme = "textual-light"
        except Exception:
            pass
        self.refresh_all()
        self._fetch_catalog()
        self.call_after_refresh(self._maybe_show_wizard)

    # ------------------------------------------------------------- navigation
    def action_switch_tab(self, pane_id: str) -> None:
        try:
            self.query_one(TabbedContent).active = pane_id
        except Exception:
            return
        if pane_id == "tab-tracker":
            self.call_after_refresh(self._focus_broker_table)

    def _focus_broker_table(self) -> None:
        try:
            self.query_one("#broker-table").focus()
        except Exception:
            pass

    def action_edit_profile(self) -> None:
        self.push_screen(WizardScreen(self.state))

    def _maybe_show_wizard(self) -> None:
        if not self.state.data.get("profile"):
            self.push_screen(WizardScreen(self.state))

    # ---------------------------------------------------------------- refresh
    def refresh_all(self) -> None:
        """Ask every mounted pane to re-render from shared state."""
        for pane in (DashboardPane, ScanPane, TrackerPane, ReportsPane):
            try:
                self.query_one(pane).refresh_data()
            except Exception:
                pass

    # --------------------------------------------------------------- dangerous
    def do_wipe(self) -> None:
        self.state.wipe()
        self.refresh_all()
        self.notify("All local data deleted.", title="Wiped", severity="warning")
        self.call_after_refresh(self._maybe_show_wizard)

    # --------------------------------------------------------------- lifecycle
    def action_quit(self) -> None:
        try:
            self.state.save()
        except Exception:
            pass
        self.exit()

    # ------------------------------------------------- background HIBP fetch
    @work(group="catalog", exclusive=True)
    async def _fetch_catalog(self) -> None:
        """Keep a ≤24h-old copy of the public breach catalog for the dashboard."""
        state = self.state
        cache = state.data.get("hibp_catalog")
        if isinstance(cache, dict) and cache.get("total"):
            try:
                fetched = datetime.fromisoformat(cache.get("fetched", ""))
                if datetime.now(timezone.utc) - fetched < timedelta(hours=24):
                    return
            except Exception:
                pass

        try:
            async with httpx.AsyncClient(
                headers={"user-agent": checks.USER_AGENT}, timeout=15.0
            ) as client:
                breaches = await checks.fetch_all_breaches(client)
            summary = checks.summarize_breach_catalog(breaches)
            summary["fetched"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
            state.data["hibp_catalog"] = summary
            state.save()
        except Exception:
            # keep any previous cache; flag a temporary outage in memory only
            state.data["hibp_catalog"] = {"unavailable": True}
        try:
            self.refresh_all()
        except Exception:
            pass


# ===========================================================================
# First-run / edit-profile wizard (modal)
# ===========================================================================
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

WIZARD_INTRO = (
    "Everything below stays on this machine (a single JSON file) — it is never uploaded.\n"
    "Scans only send: your email to HaveIBeenPwned (with your own API key), a 5-character "
    "hash prefix to Pwned Passwords, and public profile URLs for username checks."
)


class WizardScreen(ModalScreen[bool]):
    """Collect the local profile. Says exactly which network calls scans make,
    so the user can give informed consent."""

    BINDINGS = [Binding("escape", "cancel_wizard", "Cancel", show=False)]

    def __init__(self, state: State) -> None:
        super().__init__()
        self.state = state

    def compose(self):
        profile = self.state.profile
        with Vertical(id="wizard-card"):
            yield Static("Set up your privacy profile", id="wizard-title")
            yield Static(WIZARD_INTRO, id="wizard-intro")

            yield Label("Full name")
            yield Input(placeholder="Jane Doe", id="w-name", value=profile.get("name", ""))
            yield Label("Email address (required — used for breach lookups)")
            yield Input(
                placeholder="jane@example.com", id="w-email", value=profile.get("email", "")
            )
            yield Label("Phone, with country code (optional)")
            yield Input(
                placeholder="+55 11 98765-4321", id="w-phone", value=profile.get("phone", "")
            )
            yield Label("CPF (optional — Brasil plugin dorks only; stored locally)")
            yield Input(
                placeholder="123.456.789-00", id="w-cpf", value=profile.get("cpf", "")
            )
            yield Label("City (optional)")
            yield Input(placeholder="Springfield", id="w-city", value=profile.get("city", ""))
            yield Label("State / region (optional)")
            yield Input(placeholder="IL", id="w-region", value=profile.get("region", ""))
            yield Label("Username / handle (optional — for the footprint scan)")
            yield Input(
                placeholder="janedoe", id="w-username", value=profile.get("username", "")
            )
            yield Label("HIBP API key (optional — required only for breach lookups)")
            yield Input(
                placeholder="from haveibeenpwned.com/API/Key",
                id="w-key",
                value=self.state.hibp_key(),
            )

            with Horizontal(id="wizard-buttons"):
                yield Button("Save profile", variant="primary", id="w-save")
                yield Button("Cancel", id="w-cancel")

    @on(Button.Pressed, "#w-save")
    def save_profile(self) -> None:
        values = {
            field_id: self.query_one(f"#{field_id}", Input).value.strip()
            for field_id in (
                "w-name", "w-email", "w-phone", "w-cpf", "w-city", "w-region",
                "w-username", "w-key"
            )
        }
        email = values["w-email"]
        if not EMAIL_RE.match(email):
            self.notify(
                "A valid email address is required.",
                title="Check the form",
                severity="error",
            )
            return

        had_profile = bool(self.state.data.get("profile"))
        self.state.data["profile"] = {
            "name": values["w-name"],
            "email": email,
            "phone": values["w-phone"],
            "cpf": values["w-cpf"],
            "city": values["w-city"],
            "region": values["w-region"],
            "username": values["w-username"],
        }
        self.state.data.setdefault("settings", {})["hibp_api_key"] = values["w-key"]
        self.state.log_event("Profile updated" if had_profile else "Profile created")
        self.state.save()
        self.app.refresh_all()
        self.notify("Profile saved locally.", title="Data Shredder")
        self.dismiss(True)

    @on(Button.Pressed, "#w-cancel")
    def cancel(self) -> None:
        self.dismiss(False)

    def action_cancel_wizard(self) -> None:
        self.dismiss(False)


# ===========================================================================
# Wipe confirmation (modal)
# ===========================================================================
class ConfirmScreen(ModalScreen[bool]):
    """Double-check before the destructive local wipe."""

    BINDINGS = [Binding("escape", "say_no", "No", show=False)]

    def __init__(self, message: str) -> None:
        super().__init__()
        self.message = message

    def compose(self):
        with Vertical(id="confirm-card"):
            yield Static("Are you sure?", id="confirm-title")
            yield Static(self.message, id="confirm-message")
            with Horizontal(id="confirm-buttons"):
                yield Button("Yes, delete everything", variant="error", id="confirm-yes")
                yield Button("No, keep my data", id="confirm-no")

    @on(Button.Pressed, "#confirm-yes")
    def say_yes(self) -> None:
        self.app.do_wipe()
        self.dismiss(True)

    @on(Button.Pressed, "#confirm-no")
    def say_no(self) -> None:
        self.dismiss(False)

    def action_say_no(self) -> None:
        self.dismiss(False)
