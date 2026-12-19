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

## 73-9 challenge (separate mini-game)
- Lives in one block after `ACT`, starting at `// ---------- 73-9 challenge`. It needs no league (`S`) and saves apart in localStorage key `bag-7390-v1` (`W7`), so `doNew()` and league saves never touch it. Opened with `ui.w73` (`renderRaw` shows `vW73()`); entry buttons are on the start screen and in the Menu.
- Data: `WLG` (legend → birth year, prime season, team stints as `TEAM:first-last`, season = start year), `WMVP`/`WSCR` (award tags), `WX` (extra real players per team-season). 2025-26 rosters come from `NOWD`. Teams with few real players get seeded made-up role players (`wFiller`), so every spin offers 6+ players and one minimum-salary option.
- A legend's listed ratings are his prime; `wAgeR` fades him with `ageStep`. `wPrice` sets the contract: market price from the previous season's rating (breakouts cheap, fading stars overpaid), rookie scale in career seasons 1-4, vets discounted. `wFit` applies the out-of-position penalty (height vs slot, plus distance from his natural spot). `wLine` estimates the card's stat line (fitted to the sim's own box scores).
- The sim reuses `ctxFrom` + `simCore` directly with plain player objects (`wGame`), with `LA` set to `W_LA` and `COMOFF` on, restored afterwards. Difficulty is tuned with `W_P.gb` (the Warriors' chemistry bonus), the price curve `W_P`, and the opponent strengths in `wOpps`.
- Results extras: `wBestPick` (dynamic programming over slots used and money spent) finds the best five from the rosters you signed from; `wFinish` simulates it once and stores it in `res.bs`. `wFitNotes(R)` builds the fit notes from `R.slots` (natural ratings; fits are applied inside), and `wShareText` builds the Copy result text. Show natural ratings from `R.slots`, not from `wFive` (its ratings are already fitted).
- Daily board: `wNewRun(day)` sets `R.day`; `wSpinNow` seeds each spin with `wRng(wHash('73-9 daily '+day+':'+k))`, so spin k of a date never changes. Best per day lives in `W.daily` (last 30 days). Tests set `window.__W_DAY` to fake the date.
- Pick screen: `wPick` shows the sticky bar, five slot boxes (`wSlotsCard`) and the roster in one horizontally scrolling column per position (`wCard`). One tap on a card runs `w73sign`, which uses `wAutoSlot`: his own position if that slot is open, otherwise the open slot where `wFitO` is best. There is no slot picker. Tapping a filled slot box and then another box swaps or moves players (`w73mv`, selection in `ui.wmv`, and it keeps `R.undo.q` pointing at the last signing). `R.undo` holds the last signing until the next spin (`w73undo`). The spin reel is `wReelHTML`; the results have a win ring (`.wring`) and `wH2H` bars. While 73-9 is open `renderRaw` puts class `w73m` on `<body>`, and the whole dark arcade theme lives in the one `<style>` block near the end of `<head>` under `body.w73m`, so nothing else in the app is affected. The 5th signing starts the sim straight away. `tests/wheel.py` (FLOW and AUTO) checks all of it.
- Series: `wSerPlay` plays one game with `wGame` (your home games are `W_SH`) and stores box scores in `R.res.ser`; `wSeriesView` shows it.
- Depth: `WX` holds real role players per team-season as `'CHI1995':'Name,POS,heightInches,age,rating,archetype;...'` (age = season start + 1 - birth year, rating is the card's OVR on the game scale, archetype is a key of `ARCH`). 1990-91 to 2004-05 are filled in (2005-06 on are not yet); a name must not repeat a legend already on that team that year, and nobody may sit on two teams in one year (`tests/wheel.py` DEPTH checks every roster and that a spin offers 5+ real players on average for each year from 1990 to 2004). `WAWD` has All-NBA 1st/2nd/3rd, Defensive Player of the Year and Finals MVP per season (`yy|1st|2nd|3rd|DPOY|FMVP`, names exactly as in the game, so Metta World Peace, Amar'e Stoudemire). `wTags(p,y)` turns those and `WMVP`/`WSCR` into at most three badges; those two tables are keyed by year minus 1900 (90 = 1990-91). `wExists` keeps the wheel off seasons before a franchise existed.
- After touching any of that, run `python3 tests/wheel.py`: it checks the data, clicks through a full run, and checks that typical builds win about 25-45% against the Warriors and the best squad from the spins about 40-60%.

## Rebuild challenges
- One block starting at `// ---------- rebuild challenges` (just before the trades section). `CHAL` defines the four presets (title5, notrade, youth, cellar: goal text, deadline in seasons, and how many of the worst teams you may start with). A league carries one in `S.ch = {id, st:'on'|'won'|'lost', tm, end, log}`; it only works in Current NBA and All-time franchises leagues.
- `newLeagueCh` starts the league (weak-start presets re-roll until your team is among the worst by `tPow`). `chEval(y, champ)` runs once a season from `finishSeason` and sets won/lost. `chCard` is the Home/recap card, `chMenuCard` the Menu one. The No trades rule is one line in `tradeWhy`.
- Won challenges are also kept in localStorage key `bag-chal-v1`, apart from league saves.
- After touching it, run `python3 tests/challenges.py` (starts each preset, checks the team, the rules, the win/lose result and the old-save upgrade).

## Rules
- Keep it a single self-contained `index.html`. Old saves must keep loading: add fields with defaults and bump `SV` + `migrate()` when the shape changes.
- After challenge changes run `python3 tests/challenges.py`. After engine changes run `python3 tests/audit.py 2` (all lines should read OK) and `python3 tests/smoke.py 2` (no errors). After 73-9 changes run `python3 tests/wheel.py`.
- `sw.js` serves the cache first and refreshes it in the background, so edits to existing files need nothing else. Bump `CACHE` in `sw.js` only if you add or rename files, and add new files to `CORE`.
- Add a dated one-line entry at the top of `WHATS` (the Menu's What's new card) for every change the owner would notice.
- Write player-facing text in plain, friendly sentences. Real-player ratings are rough estimates for fun.
