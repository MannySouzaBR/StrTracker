# StrTracker

Gym progressive-overload tracker (PWA, EN/PT). Live: https://mannysouzabr.github.io/StrTracker/

- `index.html`: the whole app (vanilla JS, no build step), plus `sw.js` (offline) and `manifest.webmanifest`
- `data/exercises.json`: exercise library (1,800+ exercises; sources and licenses in `data/EXERCISES-DATA-LICENSE.txt`)
- `tests/`: Playwright test suites (`tests/run_all.sh`)
- `tools/library/`: builds the exercise library from its open-data sources

Developer notes: see `CLAUDE.md`.
