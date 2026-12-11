#!/usr/bin/env python3
"""Refresh the scoreboard: snapshot + live GitHub data -> stats.json -> SVG cards.

Env:
  GH_TOKEN   classic PAT with `repo` + `read:user` (sees private contributions)
  AREA_MAP   JSON of tools/area_map.json (kept in a secret: private repo names).
             Falls back to reading tools/area_map.json when run locally.

Nothing printed here may name a private repo: Actions logs on a public repo
are public.
"""
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import render  # noqa: E402

CONFIG = json.load(open(os.path.join(HERE, "config.json")))
TZ = ZoneInfo(CONFIG.get("timezone", "UTC"))
# Per-commit additions above this are lockfiles / vendored code / data dumps.
MAX_LIVE_LINES_PER_COMMIT = 5000


def gql(token, query, variables=None):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables or {}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-scoreboard"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"GraphQL HTTP {e.code}: check that GH_TOKEN is valid")


CAL_Q = """query($from: DateTime!, $to: DateTime!) { viewer { contributionsCollection(from: $from, to: $to) {
  totalCommitContributions totalPullRequestContributions totalPullRequestReviewContributions
  totalIssueContributions restrictedContributionsCount
  contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } }
} } }"""

HIST_Q = """query($owner: String!, $name: String!, $since: GitTimestamp!, $emails: [String!], $after: String) {
  repository(owner: $owner, name: $name) { primaryLanguage { name } defaultBranchRef { target { ... on Commit {
    history(first: 100, since: $since, after: $after, author: {emails: $emails}) {
      pageInfo { hasNextPage endCursor }
      nodes { authoredDate committedDate additions deletions parents { totalCount } }
} } } } } }"""


def fetch_years(token, first_year, now):
    years = {}
    for y in range(first_year, now.year + 1):
        start = datetime(y, 1, 1, tzinfo=timezone.utc)
        end = min(datetime(y, 12, 31, 23, 59, 59, tzinfo=timezone.utc), now)
        res = gql(token, CAL_Q, {"from": start.isoformat(), "to": end.isoformat()})
        if "data" not in res or not res["data"]:
            sys.exit("could not read contribution calendar")
        c = res["data"]["viewer"]["contributionsCollection"]
        days = {d["date"]: d["contributionCount"]
                for w in c["contributionCalendar"]["weeks"] for d in w["contributionDays"]}
        years[y] = {
            "contributions": c["contributionCalendar"]["totalContributions"],
            "prs": c["totalPullRequestContributions"],
            "reviews": c["totalPullRequestReviewContributions"],
            "issues": c["totalIssueContributions"],
            "days": {k: v for k, v in days.items() if k.startswith(str(y))},
        }
    return years


def fetch_live_commits(token, area_map, cutoff):
    """Commits on default branches after the snapshot cutoff, per area."""
    out = []
    unreachable = 0
    for meta in area_map["repos"].values():
        owner, name = meta["remote"].split("/", 1)
        after = None
        while True:
            res = gql(token, HIST_Q, {"owner": owner, "name": name, "since": cutoff,
                                      "emails": area_map["emails"], "after": after})
            repo = (res.get("data") or {}).get("repository")
            target = repo and repo["defaultBranchRef"] and repo["defaultBranchRef"]["target"]
            if not target:
                unreachable += 1
                break
            lang = (repo["primaryLanguage"] or {}).get("name", "Other")
            hist = target["history"]
            for n in hist["nodes"]:
                if n["parents"]["totalCount"] > 1 or n["committedDate"] <= cutoff:
                    continue
                out.append({**n, "area": meta["area"], "lang": lang})
            if not hist["pageInfo"]["hasNextPage"]:
                break
            after = hist["pageInfo"]["endCursor"]
    print(f"live: {len(out)} new commits; {unreachable} repo(s) not reachable with this token")
    return out


def streaks(days, today, skip_weekends=False):
    """Longest and current run of active days. Weekends optionally don't break a run."""
    longest = run = 0
    d = min(date.fromisoformat(k) for k in days)
    while d <= today:
        n = days.get(d.isoformat(), 0)
        if n:
            run += 1
            longest = max(longest, run)
        elif not (skip_weekends and d.weekday() >= 5):
            run = 0
        d += timedelta(days=1)
    current, d = 0, today
    if not days.get(d.isoformat()):
        d -= timedelta(days=1)  # today isn't over yet
    while d.isoformat() >= min(days):
        if days.get(d.isoformat()):
            current += 1
        elif not (skip_weekends and d.weekday() >= 5):
            break
        d -= timedelta(days=1)
    return longest, current


def tenure(joined, today):
    months = (today.year - joined.year) * 12 + today.month - joined.month - (today.day < joined.day)
    return months // 12, months % 12


def main():
    token = os.environ.get("GH_TOKEN")
    if not token:
        sys.exit("GH_TOKEN is not set")
    raw_map = os.environ.get("AREA_MAP")
    area_map = json.loads(raw_map) if raw_map else json.load(
        open(os.path.join(ROOT, "tools", "area_map.json")))
    snap = json.load(open(os.path.join(HERE, "snapshot.json")))

    now = datetime.now(timezone.utc).replace(microsecond=0)
    today = now.astimezone(TZ).date()
    joined = date.fromisoformat(CONFIG.get("joined") or snap["since"])

    years = fetch_years(token, joined.year, now)
    live = fetch_live_commits(token, area_map, snap["cutoff"])

    # ---- merge commit-level stats (snapshot + live) ----
    commits, added, deleted = snap["commits"], snap["added"], snap["deleted"]
    year_commits = {int(k): v for k, v in snap["years"].items()}
    hours, weekdays = list(snap["hours"]), list(snap["weekdays"])
    langs = dict(snap["languages"])
    areas = {k: dict(v) for k, v in snap["areas"].items()}
    for c in live:
        dt = datetime.fromisoformat(c["authoredDate"].replace("Z", "+00:00")).astimezone(TZ)
        a, d = c["additions"], c["deletions"]
        if a > MAX_LIVE_LINES_PER_COMMIT:
            a = d = 0
        commits += 1
        added += a
        deleted += d
        year_commits[dt.year] = year_commits.get(dt.year, 0) + 1
        hours[dt.hour] += 1
        weekdays[dt.weekday()] += 1
        langs[c["lang"]] = langs.get(c["lang"], 0) + a
        ar = areas[c["area"]]
        ar["commits"] += 1
        ar["added"] += a
        ar["deleted"] += d
        ar["last"] = max(ar["last"], dt.date().isoformat())
    for key, ar in areas.items():
        mapped = sum(1 for m in area_map["repos"].values() if m["area"] == key)
        ar["repos"] = max(ar["repos"], mapped)

    # ---- calendar-level stats (fully live) ----
    all_days = {}
    for y in years.values():
        all_days.update(y["days"])
    all_days = {k: v for k, v in all_days.items() if joined.isoformat() <= k <= today.isoformat()}
    longest, current = streaks(all_days, today)
    longest_wd, current_wd = streaks(all_days, today, skip_weekends=True)
    best_day = max(all_days.items(), key=lambda kv: kv[1])
    last_year_start = today - timedelta(days=364 + (today.weekday() + 1) % 7)
    heat = [(k, v) for k, v in sorted(all_days.items()) if k >= last_year_start.isoformat()]
    ty, tm = tenure(joined, today)

    seasons = []
    for y, info in sorted(years.items()):
        ys = {k: v for k, v in info["days"].items() if k in all_days}
        if not ys or not any(ys.values()):
            continue
        seasons.append({
            "year": y,
            "contributions": sum(ys.values()),
            "commits": year_commits.get(y, 0),
            "prs": info["prs"],
            "reviews": info["reviews"],
            "active_days": sum(1 for v in ys.values() if v),
            "live": y == today.year,
        })

    stats = {
        "updated": today.isoformat(),
        "company": CONFIG["company"],
        "role": CONFIG["role"],
        "joined": joined.isoformat(),
        "tenure": [ty, tm],
        "contributions": sum(all_days.values()),
        "commits": commits,
        "added": added,
        "deleted": deleted,
        "prs": sum(y["prs"] for y in years.values()),
        "reviews": sum(y["reviews"] for y in years.values()),
        "repos": max(snap["repos"], len(area_map["repos"])),
        "products": len(areas),
        "active_days": sum(1 for v in all_days.values() if v),
        "calendar_days": len(all_days),
        "longest_streak": longest,
        "current_streak": current,
        "longest_workday_streak": longest_wd,
        "current_workday_streak": current_wd,
        "best_day": {"date": best_day[0], "count": best_day[1]},
        "last_year": sum(v for _, v in heat),
        "hours": hours,
        "weekdays": weekdays,
        "languages": dict(sorted(langs.items(), key=lambda kv: -kv[1])),
        "areas": areas,
        "seasons": seasons,
        "heatmap": heat,
    }

    path = os.path.join(HERE, "stats.json")
    old = json.load(open(path)) if os.path.exists(path) else {}
    if {**old, "updated": None} == {**stats, "updated": None} and not os.environ.get("FORCE"):
        print("no change in numbers; leaving files untouched")
        return
    with open(path, "w") as f:
        json.dump(stats, f, indent=1)
        f.write("\n")
    render.render_all(stats, os.path.join(ROOT, "assets"))
    print(f"updated: {stats['contributions']} contributions, {commits} commits, "
          f"streak {current}/{longest}")


if __name__ == "__main__":
    main()
