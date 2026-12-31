#!/usr/bin/env python3
"""Builds the two profile stat cards (light and dark) in assets/.

Reads public repository data for the accounts listed in ACCOUNTS through the
GitHub REST API (authenticated with the workflow's built-in token) and writes
assets/stats-light.svg and assets/stats-dark.svg. Standard library only.

Run with --placeholder to write neutral cards that contain no numbers.
"""
import http.client
import json
import os
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from xml.sax.saxutils import escape

ACCOUNTS = [
    ("users", "babatundeawo"),
    ("orgs", "techbaseng"),
    ("orgs", "kbischool"),
    ("orgs", "termbook"),
    ("orgs", "agrictool"),
    ("orgs", "rccgkingdomdiplomats"),
]
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "assets")
FONT = "Inter, 'Segoe UI', -apple-system, BlinkMacSystemFont, Helvetica, Arial, sans-serif"

THEMES = {
    "dark": dict(bg="#0F1E1C", border="#6FCAB8", text="#F1F4F1", muted="#9FB2AD", track="#1F3532", accent="#6FCAB8"),
    "light": dict(bg="#FFFFFF", border="#0F6B62", text="#0C2326", muted="#55666A", track="#E3EAEA", accent="#0F6B62"),
}
LANG_COLORS = {
    "HTML": "#E34F26", "CSS": "#2965F1", "JavaScript": "#F1C40F", "Python": "#3776AB",
    "TypeScript": "#3178C6", "Jupyter Notebook": "#DA5B0B", "Shell": "#4EAA25",
    "Fortran": "#734F96", "SCSS": "#C6538C", "Java": "#B07219",
}
FALLBACK_COLORS = ["#60A5FA", "#2DD4BF", "#FBBF24", "#A78BFA", "#F472B6", "#34D399"]


def rate_limit_wait(err, attempt):
    """Seconds to wait if GitHub refused because of a rate limit, otherwise None."""
    if err.code not in (403, 429):
        return None
    headers = err.headers or {}
    if headers.get("Retry-After"):
        return int(headers["Retry-After"])
    if headers.get("X-RateLimit-Remaining") == "0":
        return max(int(headers.get("X-RateLimit-Reset", 0)) - int(time.time()), 0) + 1
    try:
        body = err.read().decode("utf-8", "replace")
    except (OSError, AttributeError, KeyError):
        body = ""
    # GitHub asks for at least a minute when a limit gives no timing.
    return 60 * attempt if err.code == 429 or "rate limit" in body.lower() else None


def get_json(req, attempts=3, pause=5, max_wait=120):
    """Fetch one page, retrying brief failures (network, rate limit, server error)."""
    for attempt in range(1, attempts + 1):
        wait = pause * attempt
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as err:
            limit = rate_limit_wait(err, attempt)
            if attempt == attempts or (limit is None and err.code < 500):
                raise
            if limit is not None:
                if limit > max_wait:
                    raise
                wait = limit
        except (OSError, ValueError, http.client.HTTPException):
            if attempt == attempts:
                raise
        time.sleep(wait)


def fetch_repos(kind, name, token):
    """Return every public repository for one account, following pagination."""
    repos, page = [], 1
    while True:
        url = f"https://api.github.com/{kind}/{name}/repos?type=public&per_page=100&page={page}"
        req = urllib.request.Request(url, headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "profile-stats-generator",
            **({"Authorization": f"Bearer {token}"} if token else {}),
        })
        batch = get_json(req)
        repos.extend(batch)
        if len(batch) < 100:
            return repos
        page += 1


def summarise(repos):
    """Collapse repository records into the numbers shown on the card."""
    own = [r for r in repos if not r.get("fork") and not r.get("archived")]
    langs = Counter(r["language"] for r in own if r.get("language"))
    return {
        "repos": len(own),
        "language_count": len(langs),
        "languages": langs.most_common(6),
    }


def card(theme, data, updated):
    t = THEMES[theme]
    metrics = [
        ("Public repositories", "—" if data is None else str(data["repos"])),
        ("Accounts", str(len(ACCOUNTS))),
        ("Languages", "—" if data is None else str(data["language_count"])),
    ]
    parts = []
    for i, (label, value) in enumerate(metrics):
        x = 48 + i * 310
        parts.append(f'<text x="{x}" y="92" class="num">{escape(value)}</text>')
        parts.append(f'<text x="{x}" y="118" class="lbl">{escape(label)}</text>')
    bar, legend = [], []
    if data and data["languages"]:
        total = sum(c for _, c in data["languages"])
        x = 48.0
        for i, (lang, count) in enumerate(data["languages"]):
            w = 904 * count / total
            color = LANG_COLORS.get(lang, FALLBACK_COLORS[i % len(FALLBACK_COLORS)])
            bar.append(f'<rect x="{x:.1f}" y="150" width="{max(w - 3, 2):.1f}" height="10" rx="5" fill="{color}"/>')
            lx = 48 + (i % 3) * 300
            ly = 192 + (i // 3) * 24
            legend.append(f'<circle cx="{lx + 5}" cy="{ly - 5}" r="5" fill="{color}"/>'
                          f'<text x="{lx + 18}" y="{ly}" class="leg">{escape(lang)} · {count}</text>')
            x += w
    else:
        bar.append(f'<rect x="48" y="150" width="904" height="10" rx="5" fill="{t["track"]}"/>')
    foot = ("Refreshed automatically from public repositories." if data is None
            else f"Public repositories across {len(ACCOUNTS)} accounts · refreshed {updated}")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="276" viewBox="0 0 1000 276" role="img" aria-labelledby="t">
  <title id="t">GitHub activity summary: public repositories, accounts and top languages</title>
  <style>
    .num {{ font: 700 40px {FONT}; fill: {t["text"]}; letter-spacing: -1px; }}
    .lbl {{ font: 500 14px {FONT}; fill: {t["muted"]}; }}
    .leg {{ font: 500 14px {FONT}; fill: {t["text"]}; }}
    .foot {{ font: 500 12px {FONT}; fill: {t["muted"]}; }}
    .head {{ font: 600 12px {FONT}; letter-spacing: 2.5px; fill: {t["accent"]}; }}
  </style>
  <rect x="0.5" y="0.5" width="999" height="275" rx="16" fill="{t["bg"]}" stroke="{t["border"]}" stroke-opacity="0.35"/>
  <text x="48" y="44" class="head">GITHUB AT A GLANCE</text>
  {chr(10).join("  " + p for p in parts).strip()}
  <rect x="48" y="150" width="904" height="10" rx="5" fill="{t["track"]}"/>
  {"".join(bar)}
  {"".join(legend)}
  <text x="48" y="262" class="foot">{escape(foot)}</text>
</svg>
'''


def main():
    placeholder = "--placeholder" in sys.argv
    data = None
    if not placeholder:
        token = os.environ.get("GITHUB_TOKEN", "")
        repos = []
        for kind, name in ACCOUNTS:
            try:
                repos.extend(fetch_repos(kind, name, token))
            except (OSError, ValueError, http.client.HTTPException) as err:
                # Keep the previous cards rather than publishing partial numbers.
                print(f"Could not read {name}: {err}. Cards left unchanged.", file=sys.stderr)
                return 0
        data = summarise(repos)
    updated = datetime.now(timezone.utc).strftime("%d %b %Y")
    os.makedirs(OUT_DIR, exist_ok=True)
    for theme in THEMES:
        with open(os.path.join(OUT_DIR, f"stats-{theme}.svg"), "w", encoding="utf-8") as fh:
            fh.write(card(theme, data, updated))
    print("Stat cards written.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
