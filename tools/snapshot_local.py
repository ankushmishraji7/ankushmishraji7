#!/usr/bin/env python3
"""Build scoreboard/snapshot.json from local git clones.

Run this on a machine that has the work repos cloned. It reads
tools/area_map.json (gitignored: it holds private repo names) and writes only
aggregate numbers, so the output is safe to commit to a public repo.

    python3 tools/snapshot_local.py ~/Documents/Appbroda

The daily GitHub Action adds everything committed after the snapshot's
`cutoff` on top of these numbers.
"""
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

LANG_BY_EXT = {
    "js": "JavaScript", "jsx": "JavaScript", "mjs": "JavaScript", "cjs": "JavaScript",
    "ts": "TypeScript", "tsx": "TypeScript",
    "py": "Python", "jinja2": "Python",
    "java": "Java", "kt": "Kotlin", "gradle": "Kotlin",
    "css": "CSS", "scss": "CSS", "less": "CSS",
    "html": "HTML", "ejs": "HTML", "hbs": "HTML",
    "sql": "SQL", "sh": "Shell",
    "yml": "Config", "yaml": "Config", "toml": "Config",
}
SKIP_PATH = re.compile(
    r"(^|/)(node_modules|dist|build|out|coverage|vendor|user_data|\.next|"
    r"__pycache__|venv|\.venv|generated)(/|$)|\.min\.|\.map$|\.d\.ts$"
)
MAX_FILE_LINES_PER_COMMIT = 2500  # larger than this is almost always generated


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True,
                          text=True, errors="replace").stdout


def main():
    work = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/Documents/Appbroda")
    cfg = json.load(open(os.path.join(HERE, "area_map.json")))
    author_re = "|".join(re.escape(e) for e in cfg["emails"])
    cutoff = datetime.now(timezone.utc).replace(microsecond=0)

    seen = set()
    commits = 0
    added = deleted = 0
    years, days = Counter(), Counter()
    hours, weekdays = [0] * 24, [0] * 7
    langs = Counter()
    areas = defaultdict(lambda: {"commits": 0, "added": 0, "deleted": 0,
                                 "repos": 0, "first": None, "last": None})

    for name, meta in cfg["repos"].items():
        path = os.path.join(work, name)
        if not os.path.isdir(os.path.join(path, ".git")):
            print(f"  skip (no clone): {meta['area']}", file=sys.stderr)
            continue
        out = git(path, "log", "--all", "--no-merges", "-E", f"--author={author_re}",
                  f"--until={cutoff.isoformat()}", "--numstat",
                  "--format=\x1e%H\x1f%aI\x1f%s")
        area = areas[meta["area"]]
        repo_commits = 0
        for block in out.split("\x1e")[1:]:
            head, _, body = block.partition("\n")
            sha, adate, subject = head.split("\x1f", 2)
            key = (adate, subject)  # cherry-picks keep author date + subject
            if sha in seen or key in seen:
                continue
            seen.update((sha, key))
            a = d = 0
            for line in body.splitlines():
                parts = line.split("\t")
                if len(parts) != 3 or not parts[0].isdigit():
                    continue
                fa, fd, fpath = int(parts[0]), int(parts[1]), parts[2]
                ext = fpath.rsplit(".", 1)[-1].lower() if "." in fpath else ""
                if ext not in LANG_BY_EXT or SKIP_PATH.search(fpath):
                    continue
                if fa > MAX_FILE_LINES_PER_COMMIT:
                    continue
                a += fa
                d += min(fd, MAX_FILE_LINES_PER_COMMIT)
                langs[LANG_BY_EXT[ext]] += fa
            dt = datetime.fromisoformat(adate)
            day = dt.date().isoformat()
            commits += 1
            repo_commits += 1
            added += a
            deleted += d
            years[str(dt.year)] += 1
            days[day] += 1
            hours[dt.hour] += 1
            weekdays[dt.weekday()] += 1
            area["commits"] += 1
            area["added"] += a
            area["deleted"] += d
            area["first"] = min(filter(None, [area["first"], day]))
            area["last"] = max(filter(None, [area["last"], day]))
        if repo_commits:
            area["repos"] += 1

    snapshot = {
        "cutoff": cutoff.isoformat().replace("+00:00", "Z"),
        "since": min(days),
        "commits": commits,
        "added": added,
        "deleted": deleted,
        "repos": sum(a["repos"] for a in areas.values()),
        "commit_days": len(days),
        "years": dict(sorted(years.items())),
        "hours": hours,
        "weekdays": weekdays,
        "languages": dict(langs.most_common()),
        "areas": {k: {**cfg["areas"][k], **areas[k]} for k in cfg["areas"] if k in areas},
    }
    dest = os.path.join(ROOT, "scoreboard", "snapshot.json")
    with open(dest, "w") as f:
        json.dump(snapshot, f, indent=2)
        f.write("\n")
    print(f"wrote {dest}: {commits} commits, +{added}/-{deleted} lines, "
          f"{snapshot['repos']} repos, since {snapshot['since']}")


if __name__ == "__main__":
    main()
