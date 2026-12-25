#!/usr/bin/env python3
"""Static checks for this single-page data explorer. No dependencies.

The repository had no CI, so nothing held the page to its own security policy.

The specific thing this exists for: the Content-Security-Policy is declared
**twice**, as a `<meta http-equiv>` in index.html and as a header in
netlify.toml. A browser enforces the intersection of the two, so the tighter one
governs and the looser one is invisible. They had drifted: the header was copied
verbatim from the Experiments repository, which hosts many tools, and allowed 17
origins this site never touches. Nothing broke, and nothing would have, until
someone deleted the meta tag believing the header covered it and silently widened
the policy instead.

A CSP that is too tight fails silently too: the script simply does not load, the
chart does not draw, and only the browser console says why.

Run:  python3 scripts/check.py
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "index.html").read_text(encoding="utf-8")
TOML = (ROOT / "netlify.toml").read_text(encoding="utf-8")

failures = []


def check(name, fn):
    try:
        note = fn()
        print(f"  ok    {name}" + (f" ({note})" if note else ""))
    except AssertionError as e:
        failures.append(name)
        print(f"  FAIL  {name}\n        {e}")


def parse_csp(text):
    out = {}
    for part in text.split(";"):
        part = part.strip()
        if not part:
            continue
        name, *values = part.split()
        out[name] = set(values)
    return out


def origins(urls):
    got = set()
    for u in urls:
        m = re.match(r"(https?://[^/\s]+)", u)
        if m:
            got.add(m.group(1))
    return got


meta_m = re.search(r'http-equiv="Content-Security-Policy"\s+content="([^"]+)"', HTML)
head_m = re.search(r'Content-Security-Policy\s*=\s*"([^"]+)"', TOML)


def _both_present():
    assert meta_m, "index.html has no Content-Security-Policy meta tag"
    assert head_m, "netlify.toml sets no Content-Security-Policy header"
check("the page and the deploy config both declare a CSP", _both_present)

meta = parse_csp(meta_m.group(1)) if meta_m else {}
head = parse_csp(head_m.group(1)) if head_m else {}

# Directives the header adds as hardening; the meta tag has no reason to repeat
# them because they cannot be relaxed by their absence.
HEADER_ONLY = {"object-src", "worker-src", "media-src"}


def _agree():
    shared = (set(meta) | set(head)) - HEADER_ONLY
    diffs = []
    for d in sorted(shared):
        a, b = meta.get(d, set()), head.get(d, set())
        if a != b:
            only_head = sorted(b - a)
            only_meta = sorted(a - b)
            bits = []
            if only_head:
                bits.append(f"header allows {only_head}")
            if only_meta:
                bits.append(f"meta allows {only_meta}")
            diffs.append(f"{d}: " + "; ".join(bits))
    assert not diffs, (
        "the two policies disagree, so the tighter one silently governs:\n        "
        + "\n        ".join(diffs)
    )
    return f"{len(shared)} directives identical in both"
check("the meta CSP and the header CSP say the same thing", _agree)


def _covers_usage():
    """Anything the page loads must be allowed, or it fails with no visible error."""
    checks = [
        ("script-src", origins(re.findall(r'<script[^>]+src="([^"]+)"', HTML))),
        # Only real stylesheets. A Google Fonts <link> pulls CSS from
        # fonts.googleapis.com (style-src) and the font files from
        # fonts.gstatic.com (font-src); lumping them together reports a
        # violation that does not exist.
        ("style-src", origins(
            re.findall(r'<link[^>]+rel="stylesheet"[^>]*href="([^"]+)"', HTML)
            + re.findall(r'<link[^>]+href="([^"]+)"[^>]*rel="stylesheet"', HTML))),
        ("font-src", origins(
            re.findall(r'<link[^>]+href="(https://fonts\.gstatic\.com[^"]*)"', HTML))),
        ("img-src", origins(re.findall(r'<img[^>]+src="([^"]+)"', HTML))),
    ]
    blocked = []
    for directive, used in checks:
        allowed = meta.get(directive, set()) | meta.get("default-src", set())
        for origin in used:
            if origin not in allowed:
                blocked.append(f"{directive}: {origin}")
    assert not blocked, "loaded but not allowed by the CSP: " + ", ".join(blocked)
    return "every subresource origin in the page is allowed"
check("the CSP allows everything the page actually loads", _covers_usage)


def _shared_bar():
    """The ImpactMojo bar is a copy, and the page depends on five things about it."""
    for ref in re.findall(r'(?:src|href)="(site-chrome/[^"]+)"', HTML):
        assert (ROOT / ref).is_file(), f"{ref} is linked and not in the repository"
    for ref in ("site-chrome/site-chrome.js", "site-chrome/site-chrome.css", "site-chrome/data-site.css"):
        assert f'"{ref}"' in HTML, f"the page does not load {ref}"
    slot = re.search(r'<div class="im-bar-slot" data-im-bar data-theme-key="([^"]+)"><a href="https://www\.impactmojo\.in/">', HTML)
    assert slot, "the slot for the bar, with its plain link home, is missing"
    assert f"localStorage.getItem('{slot.group(1)}')" in HTML.split("</head>")[0], (
        "the head script and the bar read different theme keys, so a chosen theme is lost on reload")
    assert "addEventListener('im:theme'" in HTML, "nothing redraws the charts when the bar changes the theme"
    assert "iconify" not in HTML.lower() and "fonts.googleapis.com" not in HTML, (
        "fonts and icons are served from this site; the policy no longer allows their old hosts")
    return "copied files present, one theme key"
check("the shared bar is wired", _shared_bar)


def _site_icon():
    """Every subdomain site shows the ImpactMojo mark, served from this site."""
    for page in sorted(ROOT.glob("*.html")):
        icons = re.findall(r'<link rel="(icon|apple-touch-icon)"[^>]*href="([^"]+)"', page.read_text(encoding="utf-8"))
        assert icons == [("icon", "site-chrome/favicon.png"), ("apple-touch-icon", "site-chrome/logo.png")], (
            f"{page.name}: icons are {icons}")
    for ref in ("favicon.png", "logo.png"):
        assert (ROOT / "site-chrome" / ref).is_file(), f"site-chrome/{ref} is not here"
    return "the ImpactMojo mark"
check("the site icon is the shared one", _site_icon)


def _analytics_consent():
    """Google Analytics loads only after the reader accepts. A tag put back in a
    page would load it for everybody, and nothing on the page would show it."""
    asked = 0
    for page in sorted(ROOT.glob("*.html")):
        text = page.read_text(encoding="utf-8")
        name = page.relative_to(ROOT)
        assert not re.search(r'<script[^>]+src="https://www\.googletagmanager\.com', text), (
            f"{name}: loads Google Analytics before the reader is asked")
        if "gtag('config'" not in text:
            continue
        asked += 1
        assert re.search(r'<script src="[^"]*site-chrome/ga-load\.js" defer>', text), f"{name}: does not load ga-load.js"
        head = text.split("gtag('config'")[0]
        assert "gtag('consent','default'" in head, f"{name}: no consent default before gtag('config')"
    loader = (ROOT / "site-chrome/ga-load.js").read_text(encoding="utf-8")
    assert "if (granted()) window.imLoadGA();" in loader, "ga-load.js no longer waits for the reader"
    bar = (ROOT / "site-chrome/site-chrome.js").read_text(encoding="utf-8")
    assert "if (GUEST) { if (HAS_GA) injectConsent(); return; }" in bar, "the bar no longer asks the reader"
    assert asked, "no page has analytics, so this check looks at nothing"
    return f"{asked} page(s) ask first"
check("analytics waits for consent", _analytics_consent)


def _no_hardcoded_latest_year():
    """A pinned year makes the page quietly stale a year after it is written."""
    if "new Date().getFullYear()" in HTML:
        return "the latest year is derived from the clock, not pinned"
    pinned = re.findall(r"(?:LATEST|YEAR_MAX|CURRENT_YEAR)\s*=\s*(20\d\d)", HTML)
    assert not pinned, (
        f"a year is hardcoded ({', '.join(pinned)}). The page will show stale data "
        f"from the next release onwards without anything failing."
    )
check("no hardcoded 'latest year'", _no_hardcoded_latest_year)


def _page_basics():
    assert re.search(r"<html[^>]+lang=", HTML), "no lang attribute on <html>"
    assert re.search(r'<meta[^>]+name=["\']?viewport', HTML, re.I), (
        "no viewport meta; a phone lays the page out at desktop width")
    assert re.search(r"<title>[^<]+</title>", HTML), "no title"
    m = re.search(r"<title>([^<]+)</title>", HTML)
    return m.group(1)[:48]
check("page basics", _page_basics)


def _inline_handlers_are_permitted():
    """Inline handlers are fine here, and only here, because script-src carries
    'unsafe-inline'. If that is ever tightened to a nonce or hash, every one of
    them stops firing with no error on the page."""
    found = re.findall(r"\son(?:click|change|load|submit|error)\s*=", HTML)
    if not found:
        return "none used"
    allowed = "'unsafe-inline'" in meta.get("script-src", set())
    assert allowed, (
        f"{len(found)} inline event handlers, but script-src no longer allows "
        f"'unsafe-inline', so none of them fire. Move them to addEventListener.")
    return f"{len(found)} used, and script-src still allows 'unsafe-inline'"
check("inline handlers match what the CSP permits", _inline_handlers_are_permitted)

GOAL = re.compile(r"\{ num: (\d+), name: \"[^\"]+\", score: (\w+), prev: (\w+), color: \"#\w+\", un: '(\w+)', trend: ('\w+'|null) \}")
EDITION = re.compile(r"\{ edition: '([\d-]+)',\s+x: \d+, score: ([\d.]+) \}")


def _scores_match_the_index():
    """Until 24 December 2026 this page showed seven yearly composites, three of
    them for editions that do not exist, and eight goal scores that NITI Aayog
    never published. Nothing failed. The published composite is the mean of the
    fifteen national goal scores, so a wrong goal score moves it."""
    goals = {int(n): (a, b) for n, a, b, _, _ in GOAL.findall(HTML)}
    assert sorted(goals) == list(range(1, 18)), f"expected 17 goals, read {sorted(goals)}"
    editions = EDITION.findall(HTML)
    assert editions == [("2018", "57"), ("2019-20", "60"), ("2020-21", "66"), ("2023-24", "71")], (
        f"the index has four published editions (57, 60, 66, 71); the page has {editions}. "
        f"If NITI Aayog has published a fifth, add it here with its goal scores.")
    for n in (14, 17):
        assert goals[n] == ("null", "null"), f"Goal {n} has no national score; the page gives {goals[n]}"
    # The exact sums, because a rounded mean hides an error of a few points.
    for i, want, total in ((0, 71, 1067), (1, 66, 991)):
        vals = [int(v[i]) for n, v in goals.items() if n not in (14, 17)]
        assert sum(vals) == total and round(sum(vals) / 15) == want, (
            f"the fifteen goal scores add to {sum(vals)}, and the published ones add to {total}")
    return "17 goals, four editions"
check("goal scores agree with the published composites", _scores_match_the_index)


def _sdsn_counts():
    from collections import Counter
    c = Counter(u for _, _, _, u, _ in GOAL.findall(HTML))
    assert c == {"achieved": 1, "challenges": 3, "significant": 6, "major": 7}, (
        f"SDSN 2026 ratings read as {dict(c)}")
    assert "one goal achieved, three with challenges, six with significant challenges and seven with major" in HTML, (
        "the diagram's description no longer matches the ratings")
check("SDSN 2026 ratings match the diagram's description", _sdsn_counts)


def _vendored_files_exist():
    for src in re.findall(r'<script[^>]+src="([^"]+)"', HTML):
        if not src.startswith("http"):
            assert (ROOT / src).is_file(), f"{src} is loaded and not in the repository"
check("every local script exists", _vendored_files_exist)



print()
if failures:
    print(f"FAIL - {len(failures)} check(s) failed")
    sys.exit(1)
print("PASS - all checks passed")
