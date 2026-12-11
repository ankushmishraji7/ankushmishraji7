# Scoreboard

The cards on my profile are generated, not hand-made.

| File | What it does |
|---|---|
| `snapshot.json` | Aggregate history (commits, lines, product areas) built once from local clones by `tools/snapshot_local.py`. Totals only; no repo names, no code. |
| `build.py` | Every 6 hours: reads the contribution calendar, PRs and reviews from GitHub GraphQL, adds commits made after the snapshot, and writes `stats.json`. |
| `render.py` | Turns `stats.json` into animated SVG cards, each in a dark and a light variant (`assets/*-dark.svg`, `assets/*-light.svg`). |
| `config.json` | Company, role, start date, timezone. |

## Secrets

- `SCOREBOARD_TOKEN`: a classic personal access token with the `repo` and `read:user` scopes, so it can read private contributions.
- `AREA_MAP`: the repo-to-product-area map and commit e-mails (the contents of the gitignored `tools/area_map.json`). It's a secret because the repo names are private.

## Run it locally

```sh
GH_TOKEN=$(gh auth token) FORCE=1 python3 scoreboard/build.py
```

To rebuild the history baseline after cloning more repos: `python3 tools/snapshot_local.py ~/path/to/work/repos`
