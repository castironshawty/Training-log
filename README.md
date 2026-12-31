# Training log

A phone-first workout app. It builds each session from your logged loads, effort (RPE), muscle recovery and the equipment you have, lets you swap lifts, shows a recovery map and lift progress charts, and can send finished sessions to a Google Sheet.

Length: the Plan tab also sets lifts per session (4, 5, 6, 7 or All). Sessions are built at that length: compounds first, then the priority muscle furthest behind this week, so the lifts you tend to skip aren't always the same ones.

Split: you pick 3 or 4 days a week on the Plan tab. 4 days is Upper and Lower, twice each. 3 days is Full body A, B and C. Every muscle is hit at least twice a week, and each session leads with compound lifts.

Everything lives in one file: `index.html` (vanilla JS, no build step).

## Run it

Two ways, same file:

- **Standalone web app** (GitHub Pages, installable on a phone): saves to the browser, sends finished sessions to your Sheet through the Google Apps Script in `apps-script/Code.gs`. Setup is in `docs/SETUP.md`.
- **claude.ai artifact**: uses the artifact runtime for private per-user storage and the Google Sheets connector. No Apps Script needed.

Open `index.html` directly in a browser to tinker. With no `window.claude` it runs as the standalone web app.

## Where the logic is (all in `index.html`)

| Thing | Look for |
|---|---|
| Exercise library, muscles | `LIB`, `X(`, `MUSCLES` |
| Session templates (a trailing `*` means a variation slot) | `SLOTS`, `T(` |
| Equipment list and presets | `EQUIP`, `HOME_HAVE`, `avail()` |
| Days per week and gear settings | `prefs()`, `renderPlan()` |
| Dumbbell ladder and cable/machine steps | `ladder()`, `nextLoad()`, the `step` option on `X(` |
| Go up / hold / ease back rules | `suggest()` |
| Recovery math | `recoveryMap()` |
| Which lift fills each slot | `generate()`, `scoreEx()` |
| Which session is next | `recommend()` |
| Which lifts make the cut at N lifts | `trimToMoves()`, `SLOT_BASE` |
| Prep, knee, core and after checklists | `PROGRAM` |
| Google Sheet link (claude.ai mode) | `SHEET_ID` near the top of the script |
| Standalone sync, import, backup | `callScript()`, `docsFromSheet()`, `renderSettings()` |
| Apps Script backend | `apps-script/Code.gs` |
| Offline and install | `sw.js`, `manifest.webmanifest` |

## Tests

Needs Python and Playwright (`pip install playwright && playwright install chromium`).

    python3 tests/seeded_history.py   # claude.ai mode: generator, swap, recovery, charts, Sheet rows
    python3 tests/recovery_trim.py    # recovery trims sets and flips the recommendation
    python3 tests/web_mode.py         # standalone mode: storage, Apps Script sync, import, backup
    python3 tests/plan_gear.py        # Plan tab: 3 or 4 days, gear filtering, load steps, bodyweight lifts

The first two mock `window.claude` (user, db, mcp). The third runs without it and mocks the Apps Script URL. All seed fake history relative to today's date.

## Running it as a claude.ai artifact

The page expects the artifact runtime: `claude.use("user")`, `claude.use("db")` for private per-user storage, and `claude.use("mcp")` to call the Google Sheets connector (`append_values`). Declared capabilities:

    {"db":{},"user":{},"mcp":{"servers":[{"server":"Google Sheets","tools":["append_values"]}]}}

## Before making the repo public

`SHEET_ID` is a Google Sheet ID, not a password. Access is controlled by Google sharing, so a public repo is fine as long as the Sheet is not shared by link. The Apps Script secret is never in the repo.

## Adding a lift

Copy a line in `index.html` that starts with `X(`. The `q` option lists the gear it needs, for example `q:["cable"]`, and `step` is the load jump for cable, machine and Smith lifts. Dumbbell lifts use the ladder instead. Lift names must be unique: the Sheet import matches on them.
