"""Collect daily commit counts from the work and personal GitHub accounts.

Only per-day counts are written; repository names, messages and code never leave
this script. Identities (logins + emails) come from the AUTHOR_IDENTITIES env var
so they are not committed to the public profile repo.

Env:
  WORK_TOKEN          token of the work account (read access to its repos)
  PERSONAL_TOKEN      token of the personal account
  AUTHOR_IDENTITIES   comma separated logins and emails that count as "me"
  EXCLUDE_REPOS       comma separated full names to skip (e.g. the mirror repo)
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

API = "https://api.github.com"
OUT = Path(__file__).resolve().parent.parent / "data" / "activity.json"


def get(url: str, token: str):
    """GET with pagination; yields JSON items."""
    while url:
        req = urllib.request.Request(url, headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        })
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.load(resp)
                link = resp.headers.get("Link", "")
        except urllib.error.HTTPError as e:
            if e.code in (404, 409, 451):  # missing, empty or blocked repo
                return
            raise
        yield from (data if isinstance(data, list) else [data])
        url = None
        for part in link.split(","):
            if 'rel="next"' in part:
                url = part[part.find("<") + 1:part.find(">")]


def repos(token: str) -> list[str]:
    url = f"{API}/user/repos?per_page=100&affiliation=owner,collaborator,organization_member"
    return [r["full_name"] for r in get(url, token)]


def collect(token: str, ids: set[str], exclude: set[str], seen: set[str]) -> dict[str, int]:
    days: dict[str, int] = defaultdict(int)
    for full in repos(token):
        if full in exclude:
            continue
        for c in get(f"{API}/repos/{full}/commits?per_page=100", token):
            sha = c.get("sha")
            if not sha or sha in seen:
                continue
            author = c["commit"]["author"]
            login = (c.get("author") or {}).get("login", "")
            if login.lower() not in ids and author["email"].lower() not in ids:
                continue
            seen.add(sha)
            days[author["date"][:10]] += 1
    return days


def main() -> int:
    ids = {s.strip().lower() for s in os.environ["AUTHOR_IDENTITIES"].split(",") if s.strip()}
    exclude = {s.strip() for s in os.environ.get("EXCLUDE_REPOS", "").split(",") if s.strip()}
    seen: set[str] = set()
    work = collect(os.environ["WORK_TOKEN"], ids, exclude, seen)
    personal = collect(os.environ["PERSONAL_TOKEN"], ids, exclude, seen)

    out = {}
    for day in sorted(set(work) | set(personal)):
        out[day] = {"work": work.get(day, 0), "personal": personal.get(day, 0)}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "days": out,
    }, indent=1))
    print(f"work={sum(work.values())} personal={sum(personal.values())} days={len(out)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
