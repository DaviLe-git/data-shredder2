"""Curated catalog of real data brokers and their public opt-out channels.

This is the heart of the DeleteMe-inspired workflow: each entry is a real
company that aggregates and sells (or publicly exposes) personal data,
together with its real opt-out URL, expected difficulty, verification
requirements and typical processing time.

This module is pure data — it imports nothing from the package, so any
other module (state, scoring, screens) can depend on it freely.

Scope note: the people-search / background-check industry is overwhelmingly
US-centric, so the catalog focuses on US brokers plus globally relevant
directories (B2B, phone, search engines). Opt-out URLs change over time;
entries that point at a privacy-page root should be followed to the current
"opt out" / "do not sell" form.
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# Tracker statuses — the single source of truth for labels and colors.
# Order matters: it drives the status filter dropdown and report sorting.
# ---------------------------------------------------------------------------
STATUSES: dict[str, tuple[str, str]] = {
    "pending": ("Pending", "#6b7280"),      # not investigated yet
    "exposed": ("Exposed", "#dc2626"),      # your data is listed there
    "requested": ("Requested", "#d97706"),  # opt-out submitted, waiting
    "removed": ("Removed", "#16a34a"),      # profile confirmed gone
    "reappeared": ("Reappeared", "#b91c1c"),  # came back after removal
    "clear": ("Clear", "#0891b2"),          # investigated, nothing found
}

# ---------------------------------------------------------------------------
# The 37 brokers, grouped by category.
# ---------------------------------------------------------------------------
BROKERS: list[dict] = [
    # ------------------------------------------------------ people search
    dict(id="spokeo", name="Spokeo", category="People search", region="US",
         optout_url="https://www.spokeo.com/optout", difficulty="Easy",
         verification="Email link", days="1-3 days",
         notes="Find your profile first, copy its URL, then submit it on the opt-out page."),
    dict(id="truepeoplesearch", name="TruePeopleSearch", category="People search", region="US",
         optout_url="https://www.truepeoplesearch.com/removal", difficulty="Easy",
         verification="Email link", days="24-48h",
         notes="Open your record page, click 'Remove This Record', confirm the email link."),
    dict(id="fastpeoplesearch", name="FastPeopleSearch", category="People search", region="US",
         optout_url="https://www.fastpeoplesearch.com/removal", difficulty="Easy",
         verification="Email link", days="1-3 days",
         notes="Locate your record, click 'Control My Information', confirm via email."),
    dict(id="whitepages", name="Whitepages", category="People search", region="US",
         optout_url="https://www.whitepages.com/suppression-requests", difficulty="Medium",
         verification="Phone code", days="1-2 days",
         notes="Find your listing, start removal, verify with the code sent to your phone."),
    dict(id="radaris", name="Radaris", category="People search", region="US",
         optout_url="https://radaris.com/pg/o/remove", difficulty="Medium",
         verification="Account + email", days="7-14 days",
         notes="Create a Radaris account, verify your email, then submit your profile for removal."),
    dict(id="mylife", name="MyLife", category="People search", region="US",
         optout_url="https://www.mylife.com/ccpa", difficulty="Hard",
         verification="Email (may need ID)", days="7-30 days",
         notes="If the form stalls, email privacy@mylife.com with your profile URL and details."),
    dict(id="peoplefinders", name="PeopleFinders", category="People search", region="US",
         optout_url="https://www.peoplefinders.com/opt-out", difficulty="Easy",
         verification="Email link", days="3-7 days",
         notes="Use the online opt-out form and confirm via email."),
    dict(id="thatsthem", name="That'sThem", category="People search", region="US",
         optout_url="https://thatsthem.com/opt-out", difficulty="Easy",
         verification="Email link", days="1-7 days",
         notes="Search yourself, click 'Opt Out' on the record, confirm the email link."),
    dict(id="nuwber", name="Nuwber", category="People search", region="US",
         optout_url="https://nuwber.com/removal/link", difficulty="Easy",
         verification="Email link", days="3-10 days",
         notes="Find your profile, click 'Remove My Information', confirm via email."),
    dict(id="peekyou", name="PeekYou", category="People search", region="US",
         optout_url="https://www.peekyou.com/optout/", difficulty="Easy",
         verification="Email link", days="2-15 days",
         notes="Submit the opt-out form with your profile URL; removal can take up to 15 days."),
    dict(id="searchpeoplefree", name="SearchPeopleFREE", category="People search", region="US",
         optout_url="https://www.searchpeoplefree.com/opt-out/", difficulty="Easy",
         verification="Email link", days="3-7 days",
         notes="Open your record page, click the remove link, confirm via email."),
    dict(id="unmask", name="UnMask", category="People search", region="US",
         optout_url="https://unmask.com/opt-out", difficulty="Easy",
         verification="Email link", days="3-7 days",
         notes="Opt-out form with email confirmation."),
    dict(id="veripages", name="Veripages", category="People search", region="US",
         optout_url="https://veripages.com/opt-out", difficulty="Easy",
         verification="Email link", days="3-7 days",
         notes="Opt-out form with email confirmation."),
    dict(id="addressescom", name="Addresses.com", category="People search", region="US",
         optout_url="https://www.addresses.com/optout.php", difficulty="Medium",
         verification="Email link", days="7-14 days",
         notes="Opt-out form (PeopleFinders family)."),
    # ---------------------------------------------------- background check
    dict(id="beenverified", name="BeenVerified", category="Background check", region="US",
         optout_url="https://www.beenverified.com/app/optout/search", difficulty="Easy",
         verification="Email link", days="2-7 days",
         notes="Search your record, submit the removal, confirm the email link."),
    dict(id="truthfinder", name="TruthFinder", category="Background check", region="US",
         optout_url="https://www.truthfinder.com/opt-out/", difficulty="Medium",
         verification="Email / phone", days="7-10 days",
         notes="Online opt-out form; may require phone verification."),
    dict(id="intelius", name="Intelius", category="Background check", region="US",
         optout_url="https://www.intelius.com/opt-out/", difficulty="Medium",
         verification="Email link", days="7-10 days",
         notes="Submit the form, then confirm the link sent to your email."),
    dict(id="instantcheckmate", name="Instant Checkmate", category="Background check", region="US",
         optout_url="https://www.instantcheckmate.com/opt-out/", difficulty="Medium",
         verification="Email link", days="3-7 days",
         notes="Form + email confirmation."),
    dict(id="peoplelooker", name="PeopleLooker", category="Background check", region="US",
         optout_url="https://www.peoplelooker.com/opt-out/", difficulty="Easy",
         verification="Email link", days="3-7 days",
         notes="BeenVerified family — search, submit, confirm email."),
    dict(id="ussearch", name="US Search", category="Background check", region="US",
         optout_url="https://www.ussearch.com/opt-out/", difficulty="Medium",
         verification="Email link", days="3-7 days",
         notes="Same family as Intelius — form + email confirmation."),
    dict(id="checkpeople", name="CheckPeople", category="Background check", region="US",
         optout_url="https://checkpeople.com/opt-out", difficulty="Medium",
         verification="Email link", days="~7 days",
         notes="Form + email confirmation."),
    dict(id="fastbackgroundcheck", name="FastBackgroundCheck", category="Background check", region="US",
         optout_url="https://www.fastbackgroundcheck.com/opt-out", difficulty="Easy",
         verification="Email link", days="2-4 weeks",
         notes="Form + email; they state removal can take up to a few weeks."),
    dict(id="infotracer", name="InfoTracer", category="Background check", region="US",
         optout_url="https://infotracer.com/optout/", difficulty="Medium",
         verification="Email link", days="7-10 days",
         notes="Opt-out form + email confirmation."),
    # ------------------------------------------------------ public records
    dict(id="staterecords", name="StateRecords.org", category="Public records", region="US",
         optout_url="https://www.staterecords.org/removal", difficulty="Easy",
         verification="Email link", days="7-14 days",
         notes="Use the removal form or email the request."),
    # ----------------------------------------------------- phone directory
    dict(id="truecaller", name="Truecaller", category="Phone directory", region="Global",
         optout_url="https://www.truecaller.com/unlisting", difficulty="Easy",
         verification="Phone / in-app", days="~24h",
         notes="Unlist your number on the website, or in-app: Settings → Privacy Center."),
    dict(id="spydialer", name="SpyDialer", category="Phone directory", region="US",
         optout_url="https://www.spydialer.com/optout.aspx", difficulty="Easy",
         verification="Email link", days="1-5 days",
         notes="Opt-out form with email confirmation."),
    dict(id="nationalcellulardirectory", name="National Cellular Directory", category="Phone directory", region="US",
         optout_url="https://www.nationalcellulardirectory.com/privacy-policy/", difficulty="Medium",
         verification="Email to support", days="~30 days",
         notes="Email support with your number to opt out (see privacy page)."),
    # --------------------------------------------------- address & property
    dict(id="clustrmaps", name="ClustrMaps", category="Address & property", region="US",
         optout_url="https://clustrmaps.com/removal", difficulty="Easy",
         verification="Email link", days="2-7 days",
         notes="Find your map page, use the removal form, confirm via email."),
    dict(id="neighborwho", name="NeighborWho", category="Address & property", region="US",
         optout_url="https://www.neighborwho.com/opt-out/", difficulty="Easy",
         verification="Email link", days="3-7 days",
         notes="Find your listing, submit the removal, confirm via email."),
    dict(id="propertyshark", name="PropertyShark", category="Address & property", region="US",
         optout_url="https://www.propertyshark.com/privacy/", difficulty="Medium",
         verification="Form", days="~30 days",
         notes="Privacy page → opt-out request form."),
    # ---------------------------------------------------- B2B / professional
    dict(id="zoominfo", name="ZoomInfo", category="B2B / professional", region="Global",
         optout_url="https://www.zoominfo.com/privacy", difficulty="Medium",
         verification="Form + email", days="~30 days",
         notes="Follow the privacy page to 'Remove My Data'; verify via email."),
    dict(id="apollo", name="Apollo.io", category="B2B / professional", region="Global",
         optout_url="https://www.apollo.io/privacy", difficulty="Medium",
         verification="Form", days="~30 days",
         notes="Privacy page → 'Do Not Sell or Share My Personal Information' form."),
    dict(id="lusha", name="Lusha", category="B2B / professional", region="Global",
         optout_url="https://www.lusha.com/privacy-policy/", difficulty="Medium",
         verification="Form", days="~30 days",
         notes="Privacy page → opt-out request form."),
    dict(id="peoplesmart", name="PeopleSmart", category="B2B / professional", region="US",
         optout_url="https://www.peoplesmart.com/privacy", difficulty="Medium",
         verification="Form (CCPA)", days="~30 days",
         notes="Follow the privacy page to the suppression request form."),
    dict(id="rocketreach", name="RocketReach", category="B2B / professional", region="US",
         optout_url="https://rocketreach.co/privacy", difficulty="Hard",
         verification="Email to support", days="~30 days",
         notes="Email privacy@rocketreach.com requesting removal — responses can be slow."),
    # --------------------------------------------------------- search engine
    dict(id="google-results-about-you", name="Google 'Results about you'", category="Search engine", region="Global",
         optout_url="https://support.google.com/websearch/answer/12719076", difficulty="Easy",
         verification="Google account", days="days-weeks",
         notes="Google's official tool to request removal of personal info from Search results."),
    dict(id="msft-privacy", name="Microsoft / Bing privacy", category="Search engine", region="Global",
         optout_url="https://privacy.microsoft.com", difficulty="Medium",
         verification="Form", days="~30 days",
         notes="Microsoft privacy portal — search-result removal requests where locally applicable."),
]

BY_ID = {broker["id"]: broker for broker in BROKERS}
CATEGORIES = sorted({broker["category"] for broker in BROKERS})

# ---------------------------------------------------------------------------
# Plugins: entries contributed by plugin files are appended at import time
# (plugins.py imports nothing from the package, so no import cycle). A plugin
# broker with a duplicate id is rejected at load and reported in
# plugins.ERRORS — the core catalog is never shadowed.
# ---------------------------------------------------------------------------
from . import plugins as _plugins  # noqa: E402

PLUGIN_BROKERS = _plugins.plugin_brokers()
if PLUGIN_BROKERS:
    _ids = {broker["id"] for broker in BROKERS}
    PLUGIN_BROKERS = [b for b in PLUGIN_BROKERS if b["id"] not in _ids]
    BROKERS = BROKERS + PLUGIN_BROKERS
    BY_ID = {broker["id"]: broker for broker in BROKERS}
    CATEGORIES = sorted({broker["category"] for broker in BROKERS})
