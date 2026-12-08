#!/usr/bin/env python3
"""Build the weekly Claude Boost Feed from GitHub.

Standard library only. Set GITHUB_TOKEN for higher rate limits (GitHub Actions
provides one automatically). Writes:
  README.md          human-readable feed
  feed.json          JSON Feed 1.1
  feed.xml           RSS 2.0
  data/state.json    what was seen last run (to flag NEW items)
  weekly/<date>.md   what changed this week
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
API = "https://api.github.com"
FEED_URL = os.environ.get("FEED_HOME", "https://github.com/Aush10/claude-boost-feed")
OPEN_LICENSES = {
    "mit", "apache-2.0", "bsd-2-clause", "bsd-3-clause", "isc", "mpl-2.0",
    "gpl-2.0", "gpl-3.0", "lgpl-2.1", "lgpl-3.0", "agpl-3.0", "unlicense",
    "cc0-1.0", "cc-by-4.0", "cc-by-sa-4.0", "0bsd", "zlib", "bsl-1.0", "epl-2.0",
}
CATEGORY_ORDER = [
    "Connectivity (MCP)", "Memory & Knowledge", "Reasoning & Prompting",
    "Agents & Workflows", "Skills & Prompts",
]


def gh(path: str, params: dict | None = None) -> dict | None:
    url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "claude-boost-feed"}
    if tok := os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {tok}"
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code in (403, 429) and attempt < 2:
                time.sleep(20 * (attempt + 1))
                continue
            print(f"warn: {e.code} for {url}", file=sys.stderr)
            return None
        except urllib.error.URLError as e:
            print(f"warn: {e} for {url}", file=sys.stderr)
            time.sleep(3)
    return None


def to_item(r: dict, category: str, why: str = "", pinned: bool = False) -> dict:
    lic = (r.get("license") or {}).get("spdx_id") or ""
    return {
        "repo": r["full_name"],
        "url": r["html_url"],
        "description": (why or r.get("description") or "").strip(),
        "stars": r.get("stargazers_count", 0),
        "license": lic,
        "pushed_at": r.get("pushed_at", ""),
        "language": r.get("language") or "",
        "category": category,
        "pinned": pinned,
        "archived": r.get("archived", False),
    }


def main() -> int:
    cfg = json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))
    rules = cfg["rules"]
    today = dt.date.today()
    cutoff = (today - dt.timedelta(days=rules["pushed_within_days"])).isoformat()
    items: dict[str, dict] = {}

    for p in cfg["pinned"]:
        r = gh(f"/repos/{p['repo']}")
        if r and not r.get("archived"):
            items[r["full_name"].lower()] = to_item(r, p["category"], p.get("why", ""), True)
        else:
            print(f"note: pinned repo unavailable: {p['repo']}", file=sys.stderr)

    for s in cfg["searches"]:
        q = f"{s['q']} stars:>={rules['min_stars']} pushed:>={cutoff} archived:false"
        res = gh("/search/repositories", {"q": q, "sort": "stars", "order": "desc",
                                         "per_page": rules["per_search"]})
        for r in (res or {}).get("items", []):
            key = r["full_name"].lower()
            if key in items:
                continue
            lic = ((r.get("license") or {}).get("key") or "").lower()
            if rules.get("require_open_license") and lic not in OPEN_LICENSES:
                continue
            items[key] = to_item(r, s["category"])
        time.sleep(2 if os.environ.get("GITHUB_TOKEN") else 7)  # search API: 10/min unauthenticated

    if not items:
        print("error: nothing fetched; leaving existing feed untouched", file=sys.stderr)
        return 1

    # Group, cap, sort
    by_cat: dict[str, list[dict]] = {}
    for it in items.values():
        by_cat.setdefault(it["category"], []).append(it)
    for cat, lst in by_cat.items():
        lst.sort(key=lambda x: (not x["pinned"], -x["stars"]))
        by_cat[cat] = lst[: rules["max_per_category"]]
    cats = [c for c in CATEGORY_ORDER if c in by_cat] + sorted(set(by_cat) - set(CATEGORY_ORDER))
    final = [it for c in cats for it in by_cat[c]]

    # Diff against last week
    state_path = ROOT / "data" / "state.json"
    prev = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}
    prev_keys = set(prev.get("repos", {}))
    first_seen = prev.get("first_seen", {})
    now_keys = {it["repo"].lower() for it in final}
    for it in final:
        k = it["repo"].lower()
        first_seen.setdefault(k, today.isoformat())
        it["first_seen"] = first_seen[k]
        it["new"] = bool(prev_keys) and k not in prev_keys
    added = [it for it in final if it["new"]]
    dropped = sorted(prev_keys - now_keys)

    write_readme(final, cats, by_cat, today, added)
    write_json_feed(final, today)
    write_rss(final, today)
    write_weekly(today, added, dropped, len(final))
    state_path.parent.mkdir(exist_ok=True)
    state_path.write_text(json.dumps({
        "updated": today.isoformat(),
        "repos": {it["repo"].lower(): it["stars"] for it in final},
        "first_seen": {k: v for k, v in first_seen.items() if k in now_keys},
    }, indent=2), encoding="utf-8")
    print(f"ok: {len(final)} items, {len(added)} new, {len(dropped)} dropped")
    return 0


def md_row(it: dict) -> str:
    flag = " 🆕" if it["new"] else (" 📌" if it["pinned"] else "")
    desc = it["description"].replace("|", "\\|").replace("\n", " ")[:160]
    return (f"| [{it['repo']}]({it['url']}){flag} | {desc} | ⭐ {it['stars']:,} | "
            f"{it['license'] or '—'} | {it['pushed_at'][:10]} |")


def write_readme(final, cats, by_cat, today, added):
    tmpl = (ROOT / "templates" / "README.header.md").read_text(encoding="utf-8")
    out = [tmpl.replace("{{DATE}}", today.isoformat()).replace("{{COUNT}}", str(len(final)))
              .replace("{{NEW}}", str(len(added)))]
    out.append("\n## Contents\n")
    out += [f"- [{c}](#{c.lower().replace(' ', '-').replace('(', '').replace(')', '').replace('&', '')})"
            f" ({len(by_cat[c])})" for c in cats]
    for c in cats:
        out += [f"\n## {c}\n", "| Repo | What it does | Stars | License | Last push |",
                "| --- | --- | --- | --- | --- |"]
        out += [md_row(it) for it in by_cat[c]]
    out.append("\n---\n📌 pinned pick · 🆕 new this week · Updated automatically every Monday by "
               "[`.github/workflows/weekly-feed.yml`](.github/workflows/weekly-feed.yml).\n")
    (ROOT / "README.md").write_text("\n".join(out), encoding="utf-8")


def write_json_feed(final, today):
    feed = {
        "version": "https://jsonfeed.org/version/1.1",
        "title": "Claude Boost Feed",
        "home_page_url": FEED_URL,
        "description": "Free, open tools that improve Claude's connectivity, memory and reasoning. Updated weekly.",
        "items": [{
            "id": it["url"], "url": it["url"], "title": f"{it['repo']} ({it['category']})",
            "content_text": it["description"], "date_published": f"{it['first_seen']}T00:00:00Z",
            "date_modified": it["pushed_at"] or None, "tags": [it["category"]] + (["new"] if it["new"] else []),
            "_meta": {k: it[k] for k in ("stars", "license", "language", "pinned")},
        } for it in final],
    }
    (ROOT / "feed.json").write_text(json.dumps(feed, indent=2, ensure_ascii=False), encoding="utf-8")


def write_rss(final, today):
    now = dt.datetime.now(dt.timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
    newest = sorted(final, key=lambda x: x["first_seen"], reverse=True)[:100]
    entries = "".join(
        f"<item><title>{escape(it['repo'])} — {escape(it['category'])}</title>"
        f"<link>{escape(it['url'])}</link><guid isPermaLink=\"true\">{escape(it['url'])}</guid>"
        f"<category>{escape(it['category'])}</category>"
        f"<pubDate>{dt.datetime.fromisoformat(it['first_seen']).strftime('%a, %d %b %Y 00:00:00 +0000')}</pubDate>"
        f"<description>{escape(it['description'])} (⭐ {it['stars']}, {escape(it['license'] or 'n/a')})</description></item>"
        for it in newest)
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>'
           f"<title>Claude Boost Feed</title><link>{escape(FEED_URL)}</link>"
           "<description>Free tools for Claude connectivity, memory and reasoning. Weekly.</description>"
           f"<lastBuildDate>{now}</lastBuildDate><ttl>10080</ttl>{entries}</channel></rss>\n")
    (ROOT / "feed.xml").write_text(xml, encoding="utf-8")


def write_weekly(today, added, dropped, total):
    d = ROOT / "weekly"
    d.mkdir(exist_ok=True)
    lines = [f"# Week of {today.isoformat()}\n", f"{total} tools tracked · {len(added)} new · {len(dropped)} dropped\n"]
    if added:
        lines += ["## New", *[f"- [{it['repo']}]({it['url']}) — {it['category']}: {it['description'][:140]}" for it in added], ""]
    if dropped:
        lines += ["## Dropped (stale, archived or below threshold)", *[f"- {k}" for k in dropped], ""]
    (d / f"{today.isoformat()}.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
