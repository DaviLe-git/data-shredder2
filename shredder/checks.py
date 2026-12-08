"""The four real network checks behind the Live Scan tab.

Every outbound request the app can make lives in this one module:

  1. HaveIBeenPwned  — public breach catalog (free) + per-account lookup
                       (requires the user's own paid API key)
  2. Pwned Passwords — password exposure check with k-anonymity
  3. Footprint       — public profile probes across 22 platforms
  4. Dorks           — self-OSINT Google query generator (browser only)

Everything else in the app is purely local.
"""
from __future__ import annotations

import asyncio
import hashlib
from typing import Any, AsyncIterator
from urllib.parse import quote_plus

import httpx

# Plugin registry — imports nothing from the package, so importing it this
# early is cycle-safe. Plugins may add platforms, dork sites and dorks.
from . import plugins as _plugins

# ===========================================================================
# 1 · HaveIBeenPwned (API v3)
# ===========================================================================
HIBP_BASE = "https://haveibeenpwned.com/api/v3"
USER_AGENT = "DataShredder-TUI/2.0 (local privacy tool)"


class HibpError(Exception):
    """Raised when the account lookup fails for a known reason."""

    def __init__(self, kind: str, message: str) -> None:
        super().__init__(message)
        self.kind = kind  # "auth" | "rate" | "network" | "other"


def _slim(breach: dict[str, Any]) -> dict[str, Any]:
    """Keep only the fields the app actually uses."""
    return {
        "name": breach.get("Name", ""),
        "title": breach.get("Title", ""),
        "domain": breach.get("Domain", ""),
        "breach_date": breach.get("BreachDate", ""),
        "pwn_count": breach.get("PwnCount", 0),
        "data_classes": breach.get("DataClasses") or [],
        "verified": bool(breach.get("IsVerified", False)),
    }


async def fetch_all_breaches(client: httpx.AsyncClient) -> list[dict[str, Any]]:
    """Fetch the entire public breach catalog (free, no key required)."""
    response = await client.get(f"{HIBP_BASE}/breaches")
    response.raise_for_status()
    return [_slim(breach) for breach in response.json()]


async def fetch_account_breaches(
    client: httpx.AsyncClient, email: str, api_key: str
) -> list[dict[str, Any]]:
    """Look up breaches for one account. Returns [] when the account is clean."""
    try:
        response = await client.get(
            f"{HIBP_BASE}/breachedaccount/{email}",
            params={"truncateResponse": "false"},
            headers={"hibp-api-key": api_key},
        )
    except httpx.HTTPError as exc:
        raise HibpError("network", f"network error: {exc}") from exc

    if response.status_code == 404:
        return []
    if response.status_code in (401, 402, 403):
        raise HibpError(
            "auth",
            "HIBP rejected the API key — check the key and your subscription.",
        )
    if response.status_code == 429:
        raise HibpError("rate", "HIBP rate limit hit (429) — retry in a minute.")
    if response.status_code != 200:
        raise HibpError("other", f"HIBP returned HTTP {response.status_code}.")
    return [_slim(breach) for breach in response.json()]


def summarize_breach_catalog(breaches: list[dict[str, Any]]) -> dict[str, Any]:
    """Compact stats for the dashboard card."""
    total = len(breaches)
    accounts = sum(breach.get("pwn_count", 0) for breach in breaches)
    latest = max(breaches, key=lambda b: b.get("breach_date") or "", default=None)
    latest_info = None
    if latest:
        latest_info = {
            "title": latest.get("title") or latest.get("name"),
            "date": latest.get("breach_date", ""),
            "pwn_count": latest.get("pwn_count", 0),
        }
    return {"total": total, "accounts": accounts, "latest": latest_info}


# ===========================================================================
# 2 · Pwned Passwords (range API, k-anonymity)
# ===========================================================================
PWNED_BASE = "https://api.pwnedpasswords.com/range"


async def check_password(client: httpx.AsyncClient, password: str) -> dict:
    """Return {"exposed": bool, "count": int} for the given password.

    Only the first five characters of the SHA-1 hash are ever sent over
    the wire; the server answers with all hash suffixes sharing that
    prefix and the match is done locally. The password itself never
    leaves the machine and is never stored or logged.
    """
    digest = hashlib.sha1(password.encode("utf-8")).hexdigest().upper()
    prefix, suffix = digest[:5], digest[5:]
    try:
        response = await client.get(
            f"{PWNED_BASE}/{prefix}",
            headers={"Add-Padding": "true"},
        )
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise RuntimeError(f"Pwned Passwords request failed: {exc}") from exc

    for line in response.text.splitlines():
        candidate, _, count = line.strip().partition(":")
        if candidate == suffix:
            return {"exposed": True, "count": int(count)}
    return {"exposed": False, "count": 0}


# ===========================================================================
# 3 · Username footprint (public profile probes)
# ===========================================================================
BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)

# ``error_text`` marks platforms that return HTTP 200 even for missing
# profiles — a body marker is needed to tell a miss from a hit.
PLATFORMS: list[dict[str, Any]] = [
    dict(name="GitHub", url="https://github.com/{u}"),
    dict(name="GitLab", url="https://gitlab.com/{u}"),
    dict(name="Reddit", url="https://www.reddit.com/user/{u}/"),
    dict(name="Hacker News", url="https://news.ycombinator.com/user?id={u}",
         error_text="No such user."),
    dict(name="Medium", url="https://medium.com/@{u}"),
    dict(name="Dev.to", url="https://dev.to/{u}"),
    dict(name="CodePen", url="https://codepen.io/{u}"),
    dict(name="Keybase", url="https://keybase.io/_/api/1.0/user/lookup.json?username={u}",
         error_text='"them":null'),
    dict(name="Steam", url="https://steamcommunity.com/id/{u}",
         error_text="The specified profile could not be found"),
    dict(name="Tumblr", url="https://{u}.tumblr.com",
         error_text="There's nothing here"),
    dict(name="SoundCloud", url="https://soundcloud.com/{u}"),
    dict(name="Bandcamp", url="https://{u}.bandcamp.com",
         error_text="Sorry, that something"),
    dict(name="Pinterest", url="https://www.pinterest.com/{u}/"),
    dict(name="Behance", url="https://www.behance.net/{u}"),
    dict(name="Dribbble", url="https://dribbble.com/{u}"),
    dict(name="Telegram", url="https://t.me/{u}",
         error_text="If you have <strong>Telegram</strong>"),
    dict(name="Vimeo", url="https://vimeo.com/{u}"),
    dict(name="Flickr", url="https://www.flickr.com/people/{u}"),
    dict(name="SlideShare", url="https://www.slideshare.net/{u}"),
    dict(name="About.me", url="https://about.me/{u}"),
    dict(name="Goodreads", url="https://www.goodreads.com/{u}"),
    dict(name="Patreon", url="https://www.patreon.com/{u}"),
]

# Plugin-contributed platforms are probed exactly like the built-in ones
# (e.g. the Brasil pack adds TabNews). Appended after the core list.
PLATFORMS = PLATFORMS + _plugins.plugin_platforms()

FOOTPRINT_CONCURRENCY = 8
FOOTPRINT_TIMEOUT = 12.0


async def _probe(
    client: httpx.AsyncClient,
    platform: dict[str, Any],
    username: str,
    semaphore: asyncio.Semaphore,
) -> dict[str, Any]:
    """Probe one platform. Heuristics (Sherlock-style):
    404 -> not found · 200 + error marker -> not found ·
    200 without marker -> found · anything else -> error (blocked/throttled).
    """
    url = platform["url"].format(u=username)
    async with semaphore:
        try:
            response = await client.get(
                url, headers={"user-agent": BROWSER_UA}, timeout=FOOTPRINT_TIMEOUT
            )
        except httpx.HTTPError as exc:
            return {"platform": platform["name"], "status": "error", "found": False,
                    "url": url, "detail": type(exc).__name__}

    code = response.status_code
    marker = platform.get("error_text")
    if code == 404:
        found = False
    elif code == 200:
        found = not (marker and marker.lower() in response.text.lower())
    else:
        return {"platform": platform["name"], "status": "error", "found": False,
                "url": url, "detail": f"HTTP {code}"}
    return {"platform": platform["name"], "status": "found" if found else "not_found",
            "found": found, "url": url, "detail": ""}


async def scan_footprint(
    client: httpx.AsyncClient, username: str
) -> AsyncIterator[dict[str, Any]]:
    """Yield probe results as they complete, for live streaming output."""
    semaphore = asyncio.Semaphore(FOOTPRINT_CONCURRENCY)
    tasks = [
        asyncio.ensure_future(_probe(client, platform, username, semaphore))
        for platform in PLATFORMS
    ]
    try:
        for coro in asyncio.as_completed(tasks):
            yield await coro
    except asyncio.CancelledError:
        for task in tasks:
            task.cancel()
        raise


# ===========================================================================
# 4 · Self-OSINT dorks (Google query generator)
# ===========================================================================
PEOPLE_SEARCH_SITES = [
    "truepeoplesearch.com",
    "fastpeoplesearch.com",
    "spokeo.com",
    "radaris.com",
    "beenverified.com",
    "thatsthem.com",
    "nuwber.com",
    "whitepages.com",
    "intelius.com",
    "mylife.com",
]

# Plugins can extend the people-search dork with extra sites (e.g. the
# Brasil pack adds escavador/jusbrasil/telelistas…).
PEOPLE_SEARCH_SITES = PEOPLE_SEARCH_SITES + _plugins.plugin_dork_sites()


def build_dorks(profile: dict) -> list[dict[str, str]]:
    """Build the same Google queries privacy researchers use to find what
    data brokers and random sites publish about a person. They open in the
    user's own browser (no scraping, no API abuse) and the results are
    reviewed by hand — then recorded in the Opt-Out Tracker.
    """
    dorks: list[tuple[str, str]] = []
    name = (profile.get("name") or "").strip()
    email = (profile.get("email") or "").strip()
    phone = (profile.get("phone") or "").strip()
    city = (profile.get("city") or "").strip()
    username = (profile.get("username") or "").strip()

    if name:
        query = f'"{name}" "{city}"' if city else f'"{name}"'
        dorks.append(("Name + city (exact match)", query))
        sites = " OR ".join(f"site:{site}" for site in PEOPLE_SEARCH_SITES)
        dorks.append(("Name across people-search sites", f'"{name}" ({sites})'))
        dorks.append(
            (
                "Name in exposed documents",
                f'"{name}" (filetype:pdf OR filetype:doc OR filetype:docx OR filetype:xlsx)',
            )
        )
    if email:
        dorks.append(("Email address", f'"{email}"'))
        dorks.append(("Email near leak keywords", f'"{email}" (password OR dump OR leak)'))
    if phone:
        dorks.append(("Phone number", f'"{phone}"'))
    if username:
        dorks.append(("Username / handle", f'"{username}"'))

    # Plugin-contributed dorks (e.g. the Brasil pack appends name/CPF/phone
    # queries against Brazilian directories). A failing plugin dork builder
    # is skipped, never fatal.
    dorks += _plugins.plugin_dorks(profile)

    return [
        {
            "title": title,
            "query": query,
            "url": "https://www.google.com/search?q=" + quote_plus(query),
        }
        for title, query in dorks
    ]
