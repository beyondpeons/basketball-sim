# Developing Build-a-GOAT League

A basketball dynasty sim in one file, `index.html` (vanilla JS, no build step, no dependencies).
It runs three ways: as a Claude artifact, as an offline app on GitHub Pages, and from `file://` in tests.

## What the owner wants
- The best possible basketball *sim*, fun like GOATED (build players from NBA legends' ratings), with real-player modes.
- Realism checked against NBA numbers. He loves stats. No injuries, no All-Star weekend, no pop-ups or unprompted prompts.
- He plays on an Android phone, often offline. Keep it mobile-first and fast.

## Layout of index.html
- `<head>` script picks the mode: on `*.github.io`/localhost (`window.__SA`) it loads local fonts, the manifest and `sw.js`; elsewhere it loads Google Fonts. Keep both paths working.
- `NBA` (266 legends: `name|franchises|price|10 ratings`), `NBA30` (teams), `catsR`, `ovrAt`, `PW` (position weights).
- Ratings index: 0 FIN, 1 MID, 2 3PT, 3 HND, 4 PAS, 5 PER (perimeter D), 6 INT (interior D), 7 REB, 8 ATH, 9 IQ.
- Box score index constants: `GP, MIN, PTS, REB, AST, STL, BLK, TOV, FGM, FGA, TPM, TPA, FTM, FTA, OREB, PM, PF, RA, RM, CP, CFM, CFA, TMG`.
- Engine: `ctx`/`ctxFrom` (lineup context), `refresh` (on-court shares, garbage time), `poss` (one possession), `simCore` (a game). Tunables live in `SIM`, `K0`, `FTX`; `chx()` = realism/chaos setting.
- Minutes: `dcMinutes(t)` — starters from `t.sm`, bench split by quality (`waterFill`), third string plays only in blowouts. `tired()` = fatigue past 34 min.
- Season flow: `simDay`, `startPO`/`poDay` (conferences + play-in), `finishSeason`, `computeAwards` (Game Score based), offseason steps `recap → dev → draft → fa` (`runDev`, `startDraft`, …).
- State `S` (save version `SV`, upgrades in `migrate()`); saves are gzip+base64 in localStorage (`flushLocal`), cloud save only inside Claude.
- UI: `render()` → `renderRaw()`; views are `v*` functions returning HTML strings; clicks go through `data-act` → `ACT` (sync) or `ASYNC` (background sims with a progress bar).
- `window.__G` exposes internals for tests.

## Rules
- Keep it a single self-contained `index.html`. Old saves must keep loading: add fields with defaults and bump `SV` + `migrate()` when the shape changes.
- After engine changes run `python3 tests/audit.py 2` (all lines should read OK) and `python3 tests/smoke.py 2` (no errors).
- `sw.js` serves the cache first and refreshes it in the background, so edits to existing files need nothing else. Bump `CACHE` in `sw.js` only if you add or rename files, and add new files to `CORE`.
- Add a dated one-line entry at the top of `WHATS` (the Menu's What's new card) for every change the owner would notice.
- Write player-facing text in plain, friendly sentences. Real-player ratings are rough estimates for fun.
