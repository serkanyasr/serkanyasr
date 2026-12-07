"""Mirror work-account activity into a private repo of the personal account.

For each day in data/activity.json, the mirror repo gets as many empty commits
as there were work commits that day. Commits carry only a date; no code, repo
names or messages are copied. Idempotent: only the missing difference per day
is added.

Usage: python3 scripts/mirror.py <path-to-mirror-clone> <author-name> <author-email>
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "activity.json"


def git(repo: Path, *args: str, env: dict | None = None) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                          capture_output=True, env=env).stdout


def existing(repo: Path) -> Counter:
    try:
        out = git(repo, "log", "--format=%ad", "--date=short")
    except subprocess.CalledProcessError:  # empty repo, no commits yet
        return Counter()
    return Counter(out.split())


def main() -> int:
    repo, name, email = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    days = json.loads(DATA.read_text())["days"]
    have = existing(repo)
    added = 0
    for day in sorted(days):
        missing = days[day]["work"] - have.get(day, 0)
        for i in range(max(0, missing)):
            stamp = f"{day}T12:{i // 60 % 60:02d}:{i % 60:02d}+03:00"
            env = {**os.environ,
                   "GIT_AUTHOR_NAME": name, "GIT_AUTHOR_EMAIL": email, "GIT_AUTHOR_DATE": stamp,
                   "GIT_COMMITTER_NAME": name, "GIT_COMMITTER_EMAIL": email, "GIT_COMMITTER_DATE": stamp}
            git(repo, "commit", "--allow-empty", "-q", "-m", f"work activity {day}", env=env)
            added += 1
    print(f"mirror: added {added} commits")
    return 0


if __name__ == "__main__":
    sys.exit(main())
