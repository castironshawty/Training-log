# Training log

A phone-first workout app. It builds each Upper or Lower session from your logged loads, effort (RPE) and muscle recovery, lets you swap lifts, shows a recovery map and lift progress charts, and can send finished sessions to a Google Sheet.

Everything lives in one file: `index.html` (vanilla JS, no build step).

## Run it

Two ways, same file:

- **Standalone web app** (GitHub Pages, installable on a phone): saves to the browser, sends finished sessions to your Sheet through the Google Apps Script in `apps-script/Code.gs`. Setup is in `docs/SETUP.md`.
- **claude.ai artifact**: uses the artifact runtime for private per-user storage and the Google Sheets connector. No Apps Script needed.

Open `index.html` directly in a browser to tinker. With no `window.claude` it runs as the standalone web app.

## Where the logic is (all in `index.html`)

| Thing | Look for |
|---|---|
| Exercise library, muscles, slots | `LIB`, `X(`, `MUSCLES`, `SLOTS` |
| Load ladder (5s, no 60) | `LADDER` |
| Go up / hold / ease back rules | `suggest()` |
| Recovery math | `recoveryMap()` |
| Which lift fills each slot | `generate()`, `scoreEx()` |
| Upper or Lower recommendation | `recommend()` |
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

The first two mock `window.claude` (user, db, mcp). The third runs without it and mocks the Apps Script URL. All seed fake history relative to today's date.

## Running it as a claude.ai artifact

The page expects the artifact runtime: `claude.use("user")`, `claude.use("db")` for private per-user storage, and `claude.use("mcp")` to call the Google Sheets connector (`append_values`). Declared capabilities:

    {"db":{},"user":{},"mcp":{"servers":[{"server":"Google Sheets","tools":["append_values"]}]}}

## Before making the repo public

`SHEET_ID` points at a private Google Sheet. Access is still controlled by Google sharing, but keep the repo private or swap the ID out first.
