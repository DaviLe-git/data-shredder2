"""Plugin registry — extend Data Shredder with new regions and checks.

A plugin is a plain Python file dropped into a ``plugins/`` folder. It can
contribute four kinds of things, all optional:

  * ``BROKERS``     — data-broker catalog entries (same shape as brokers.py)
  * ``PLATFORMS``   — extra username-footprint platforms for the live scan
  * ``DORK_SITES``  — extra ``site:`` targets for the people-search dork
  * ``DORKS``       — extra self-OSINT dorks: a static list of
                      ``(title, query)`` pairs or a callable
                      ``DORKS(profile) -> [(title, query), ...]``

Minimal plugin file::

    ID     = "brasil"          # required, unique, lowercase, [a-z0-9-]
    LABEL  = "Brasil"          # human-readable name
    NOTES  = "what it adds"    # optional
    BROKERS = [dict(...)]      # see PLUGINS.md for the full contract

Folders scanned (all optional, missing folders are silently skipped):

  1. ``plugins/`` next to the package (project-level; ``brasil.py`` ships here)
  2. ``~/.data_shredder/plugins/`` (user-level, survives app updates)
  3. extra folders listed in ``DATA_SHREDDER_PLUGINS`` (colon-separated)

Files whose name starts with ``_`` are ignored (handy for work in progress).
A broken or invalid plugin never crashes the app: it is skipped and the
reason recorded in ``ERRORS``.

This module imports NOTHING from the package, so ``brokers.py`` and
``checks.py`` can import it at their module bottom without cycles.
"""
from __future__ import annotations

import importlib.util
import os
from pathlib import Path
from typing import Any, Callable

REQUIRED_BROKER_KEYS = (
    "id", "name", "category", "region", "optout_url", "difficulty",
    "verification", "days", "notes",
)
VALID_ID = __import__("re").compile(r"^[a-z0-9][a-z0-9-]*$")

# Filled once at import time by load_all(); read by the rest of the app.
ACTIVE: list[dict[str, Any]] = []   # [{id, label, notes, file}]
ERRORS: list[str] = []              # human-readable load failures


# ---------------------------------------------------------------------------
# Discovery + loading
# ---------------------------------------------------------------------------
def home_plugins_dir() -> Path:
    """User-level plugin folder (honours DATA_SHREDDER_HOME like state.py)."""
    base = Path(os.environ.get("DATA_SHREDDER_HOME", str(Path.home())))
    return base / ".data_shredder" / "plugins"


def discover_dirs() -> list[Path]:
    """Every folder that may hold plugins, in priority order."""
    dirs = [
        Path(__file__).resolve().parent.parent / "plugins",
        home_plugins_dir(),
    ]
    extra = os.environ.get("DATA_SHREDDER_PLUGINS", "")
    dirs += [Path(part) for part in extra.split(":") if part.strip()]
    return [d for d in dirs if d.is_dir()]


def _import_file(path: Path) -> Any:
    """Import one plugin file as a module (may raise — callers catch it)."""
    spec = importlib.util.spec_from_file_location(f"shredder_plugin_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    return module


def scan_file(path: Path, known_broker_ids: set[str] | None = None) -> dict[str, Any]:
    """Load one plugin file and return what it contributes.

    Raises ValueError with a plain message on any contract violation, so the
    caller can record it in ERRORS and move on.
    """
    module = _import_file(path)

    plugin_id = getattr(module, "ID", "")
    if not plugin_id or not VALID_ID.match(str(plugin_id)):
        raise ValueError(f"{path.name}: missing or invalid ID (lowercase, digits, dashes)")
    label = str(getattr(module, "LABEL", plugin_id))
    notes = str(getattr(module, "NOTES", ""))

    brokers = _take_list(module, "BROKERS")
    for broker in brokers:
        missing = [key for key in REQUIRED_BROKER_KEYS if not broker.get(key)]
        if missing:
            raise ValueError(
                f"{path.name}: broker '{broker.get('id', '?')}' missing {missing}"
            )
        if known_broker_ids is not None:
            if broker["id"] in known_broker_ids:
                raise ValueError(f"{path.name}: duplicate broker id '{broker['id']}'")
            known_broker_ids.add(broker["id"])

    platforms = _take_list(module, "PLATFORMS")
    for platform in platforms:
        if not platform.get("name") or not platform.get("url") or "{u}" not in platform["url"]:
            raise ValueError(
                f"{path.name}: platform '{platform.get('name', '?')}' needs "
                "name and a url containing '{u}'"
            )

    dork_sites = [str(site) for site in _take_list(module, "DORK_SITES")]

    dorks = getattr(module, "DORKS", None)
    if dorks is not None and not callable(dorks):
        pairs = []
        for pair in dorks:
            if len(pair) != 2:
                raise ValueError(f"{path.name}: DORKS entries must be (title, query) pairs")
            pairs.append((str(pair[0]), str(pair[1])))
        dorks = pairs

    return {
        "id": plugin_id,
        "label": label,
        "notes": notes,
        "file": str(path),
        "brokers": brokers,
        "platforms": platforms,
        "dork_sites": dork_sites,
        "dorks": dorks,
    }


def _take_list(module: Any, name: str) -> list:
    value = getattr(module, name, None)
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValueError(f"{module.__name__ if hasattr(module, '__name__') else '?'}: {name} must be a list")
    return list(value)


def load_all(dirs: list[Path] | None = None) -> None:
    """Scan every plugin folder and fill ACTIVE / ERRORS (idempotent)."""
    global ACTIVE, ERRORS
    ACTIVE, ERRORS = [], []
    known: set[str] = set()
    seen_ids: set[str] = set()
    for folder in dirs if dirs is not None else discover_dirs():
        for path in sorted(folder.glob("*.py")):
            if path.stem.startswith("_"):
                continue
            try:
                contribution = scan_file(path, known)
            except Exception as exc:  # any broken plugin is skipped, never fatal
                ERRORS.append(str(exc))
                continue
            if contribution["id"] in seen_ids:
                ERRORS.append(f"{path.name}: duplicate plugin id '{contribution['id']}'")
                continue
            seen_ids.add(contribution["id"])
            ACTIVE.append(contribution)


# ---------------------------------------------------------------------------
# Merge helpers used by brokers.py / checks.py at import time
# ---------------------------------------------------------------------------
def plugin_brokers() -> list[dict[str, Any]]:
    """All broker entries contributed by active plugins."""
    return [
        dict(broker)
        for plugin in ACTIVE
        for broker in plugin["brokers"]
    ]


def plugin_platforms() -> list[dict[str, Any]]:
    """All footprint platforms contributed by active plugins."""
    return [dict(platform) for plugin in ACTIVE for platform in plugin["platforms"]]


def plugin_dork_sites() -> list[str]:
    """Extra ``site:`` targets contributed by active plugins."""
    return [site for plugin in ACTIVE for site in plugin["dork_sites"]]


def plugin_dorks(profile: dict) -> list[tuple[str, str]]:
    """Extra (title, query) dorks — static entries plus callable results."""
    pairs: list[tuple[str, str]] = []
    for plugin in ACTIVE:
        dorks = plugin["dorks"]
        if dorks is None:
            continue
        if callable(dorks):
            try:
                produced = dorks(profile)
            except Exception:
                continue  # a failing dork builder is skipped, never fatal
            pairs += [(str(t), str(q)) for t, q in produced]
        else:
            pairs += list(dorks)
    return pairs


def summary_line() -> str:
    """One-line description of what active plugins add (UI + report)."""
    if not ACTIVE:
        return ""
    parts = [f"{sum(len(p['brokers']) for p in ACTIVE)} broker(s)"]
    platforms = sum(len(p["platforms"]) for p in ACTIVE)
    if platforms:
        parts.append(f"{platforms} platform(s)")
    names = ", ".join(p["label"] for p in ACTIVE)
    return f"Plugins: {names} (+" + " · ".join(parts) + ")"


# Load once on first import; errors stay visible in ERRORS.
load_all()
