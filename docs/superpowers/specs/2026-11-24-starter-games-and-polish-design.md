# Starter games, category import and polish: design

## Goal

Make the game useful from the moment it's downloaded, and easier to run well:

- **20 ready-to-play starter games.**
- **Reuse:** import categories from other games, and share a whole game, with its media, as one file.
- **Practice:** a warm-up question before the scoring starts.
- **Competition:** an optional fastest-correct bonus.
- **Fit:** a TV text-size control.
- **Polish:** the remaining review findings.
- **The repo page:** a README demo animation and a starter-games section.

## Decisions

| Topic | Decision |
|---|---|
| Starter games | 20 games, 4 categories × 10 questions each, points rising within each round. Some games include music or video rounds using YouTube clips. |
| Starter game storage | Read-only templates in `starters/`, listed and playable next to your own games. Saving a change to one creates your own copy in `games/`. |
| Clip checking | Every YouTube id is checked with YouTube's oEmbed service: it must exist, allow embedding, and have a title naming the expected song or film. Failing clips are replaced or the question is dropped. |
| Fact checking | Every question is written and then checked by a separate pass. Anything ambiguous or uncertain is rewritten or dropped. |
| Category import | Copies (new question ids), never links. |
| Game sharing | A `.zip` holding `game.json` plus the media files the game uses. |
| Practice question | An optional step before Round 1 (on by default). The full phone flow, worth 0 points. |
| Fastest bonus | Optional, off by default. +1 to the team whose locked answer was proposed first, among teams the host marked fully correct. Not for Daily Double teams, Closest-number or Act-it-out questions. |
| TV text size | A− / A+ on the host. The TV applies the scale. |

## 1. Starter games

**Topics.** These get music or video rounds:

| Game | Clip round |
|---|---|
| 80s Night | songs |
| 90s Night | songs |
| 2010s Night | songs |
| Music Legends (60s–70s) | songs |
| Movie Night | film clips, as video |
| TV Theme Tunes | theme songs |
| Disney & Pixar | songs |
| Christmas & Holidays | songs |

These are text only: General Knowledge (Easy, family) · General Knowledge (Hard) · Geography · History · Science & Nature · Space & Astronomy · Sports · Food & Drink · Animals · Kids & Family Night · Video Games · Mythology & Literature.

**Shape.** Each game has 4 categories of 10 questions.
- Text categories use the "Question 1 = 1 … question 10 = 10" rule, so difficulty rises through the round.
- Clip categories use Easy/Medium/Hard tiers (4 easy, 3 medium, 3 hard), with answer parts like Song / Artist / Year (or Film / Year).
- Clip rounds hide the title (song clips play on a black screen), as in the 2000s night.
- Answers are short and unambiguous. Where a common alternative answer exists, it goes in the note: for example "Accept: Holland".

**Content rules.** Questions must be:
- **Accurate:** facts that are stable and not "as of last year".
- **Family-friendly.**
- **Not trick questions.**
- **Free of trademarked images:** text and YouTube links only, so no media files are shipped.
- **Single-answer:** a question with several right answers either asks for one of them clearly, or is rewritten.

**Checks before a game is accepted:**
- `check_game` passes.
- Exactly 4 categories × 10 questions.
- Every YouTube id passes the oEmbed check, and its title contains the song or film name (ignoring case and punctuation).
- A second, independent review of every answer. That pass lists any question it would change or drop, and those are fixed before merging.

**Storage and behaviour:**
- Starter games are files in `starters/<slug>.json`, with ids like `starter-80s-night`.
- `list_games` lists them after your own games, with `starter: true`. The host's Game picker groups them under "Starter games".
- `read_game` serves them. `write_game` and `delete_game` refuse `starter-` ids: "Starter games can't be changed. Duplicate it to make your own copy."
- In the editor, opening a starter game shows a note ("Starter game: press Duplicate to make your own copy") and disables Save and Delete. Duplicate and category import work.
- New game ids can never start with `starter-` (a title like "Starter quiz" gets `my-starter-quiz`).

## 2. Import categories (editor)

- **📥 Import category** is a button in the game bar.
- It opens a dialog listing every category of every game (yours and the starters), grouped by game: "Music · 12 questions · Easy 3 · Medium 6 · Hard 9".
- Tick one or more categories, then press **Import**. Each one is copied to the end of the current game, with new question ids, and switched on.
- The dialog loads games on demand, one request per game, and shows "Loading…" while it does.

## 3. Share a whole game (.zip)

**`GET /api/game/zip?id=` (laptop-only)** returns `<id>.zip` with:
- `game.json`;
- `media/<path>` for every media file the game references that exists on disk. That's `file` names with an extension, and for names without one, every `media/<name>.<ext>` and `media/<name>-reveal.<ext>` with an allowed extension.

**`POST /api/game/import` (laptop-only)** takes the zip as the raw request body (at most 300 MB) and:
- reads `game.json` and runs `check_game` on it;
- extracts only `media/…` members whose path passes the media path rules (no `..`, no absolute paths, an allowed extension, segments made of `[A-Za-z0-9._-]`) and never overwrites an existing file with different content; a clash is saved under `uploads/<8 hex>-<name>` and the game's reference is rewritten to match;
- saves the game under a new id from its title;
- returns `{id, media: n}`.

**Editor:** **⬇ Export game** (zip) sits next to the spreadsheet **⬇ Export**, which is renamed **⬇ Spreadsheet**. **⬆ Import game** uploads a `.zip` and then opens the imported game.

## 4. Practice question

- **Setup:** a "Start with a practice question" switch, on by default, stored as `S.practice`.
- **When it's on,** `ROUNDS` gets an extra first round `{practice: true, title: 'Practice', emoji: '🧪', questions: [{id: 'practice', q: 'Practice: what colour is a ripe banana?', points: 0, parts: [{label: 'Answer', answer: 'Yellow'}]}]}`. It has no intro step.
- **It plays like any question:** timer, proposals, votes, lock and reveal. The TV shows it as "🧪 Practice: no points", and phones show "Practice: no points" in place of the round label.
- **Scores ignore it** (0 points). It's skipped in the saved results.

## 5. Fastest-correct bonus

**Server:**
- A proposal gets a time `t` (server clock) when it's made or updated.
- When a team's answer locks, `at` = the time of the chosen proposal.
- `host_view` answers include `at`.

**Pure function in `game.js`:** `fastestTeam(Q, res, at)`.
- `at` is the team-indexed lock times.
- It returns the team index with the smallest `at` among teams that ticked every answer part and aren't Daily Double wagerers, or `null`.

**Host:**
- **Setup** has a switch, "Fastest correct team gets +1", stored as `S.fastBonus`.
- **On a revealed question** with the bonus on, each tick change sets `res.bonus = fastestTeam(...)`.
- **Scoring:** `scoreResults` adds +1 for `res.bonus`, and `questionResults` reports `bonus: true` for that team.
- **Shown:**
  - the host shows "⚡ Fastest: Red +1" under the answers;
  - the TV shows it after Reveal;
  - the team's phone result adds "⚡ +1 fastest".

The bonus is stored per question in `S.res`, so it survives reloads. Closest-number and Act-it-out questions never get it.

## 6. TV text size

- **Host:** A− / A+ in the join card and on every question screen's controls row, stepping 0.7–1.6 by 0.1. It's stored as `S.tvScale` and sent in the view as `scale`.
- **TV:** applies `document.body.style.zoom = scale`.

## 7. Polish

1. **No replay after a TV reload:** the TV remembers the media `seq` from the first view it receives after loading, and Start only plays a command newer than that.
2. **Pause then Play resumes:**
   - Play continues from where it paused when paused inside the 30-second clip, and otherwise starts from `start`.
   - Applies to both local files and YouTube.
   - **⏮ Restart** starts from `start`.
3. **One shared sound player:**
   - `ui.js` keeps one `AudioContext` (`audioCtx()`), and `beep()` reuses it.
   - The TV's Start click and any host click call `audioCtx().resume()`.
4. **Smarter paste:**
   - **Separator:** tab if the first line has a tab; otherwise `;` if the first line has more `;` than `,`; otherwise `,`.
   - **Quotes:** a quote at the start of a cell opens a quoted cell only if a closing quote followed by the separator or the end of a line exists. Otherwise the quote is kept as text.
   - **Preview:** lists the answer columns it found: "Answer columns: Song, Artist, Notes". An unexpected column is visible before adding.
5. **Hold-to-see:** the prompt hides on `visibilitychange` and `blur`, and the hold button gets `-webkit-touch-callout:none`.
6. **Results file:** `S.resultsFile` is cleared whenever the scores are reset because the picked game is gone. A save already in progress isn't started twice.
7. **Host media button label:** the "on the TV" label is refreshed once a second (in `liveDraw`), not only at render.

## 8. README

**A demo GIF** (`docs/images/demo.gif`, at most about 2 MB) at the top: 4–6 frames of the TV question, a phone answering, the host revealing, and the phone result. It's made once from real screenshots of the app, with a small canvas-based encoder run in the browser. No tool is shipped.

**New sections:**
- **Starter games:** a table of the 20 games and what's in them.
- **Reusing categories and sharing games.**
- **Practice question, fastest bonus and TV text size.**

The features list and FAQ are updated to match.

## Error handling

- **Importing a broken zip** (no `game.json`, a bad game, or too big): a clear message, and nothing is written.
- **Importing a zip with unsafe paths:** those members are skipped and counted in the reply as `skipped`.
- **Editing a starter game:** Save is disabled, and the server refuses a save even if the editor doesn't stop it.
- **Category import while games are still loading:** the Import button stays disabled until every ticked category has loaded.

## Testing

**`test_server.py`:**
- the starter-game listing and read-only rule, and that a new id never starts with `starter-`;
- the zip round trip: export, then import into a temp folder, gives the same game and media;
- zip path safety (`../`, absolute paths, bad extensions), the size limit and a missing `game.json`;
- proposal and lock times;
- every starter file passes `check_game`, with exactly 4 × 10.

**`test_game.js`:**
- `fastestTeam` (a tie on `at`, Daily Double teams excluded, partly-correct teams excluded, closest/act excluded);
- `scoreResults` with a bonus;
- the paste fixes (`;` CSV, stray quotes, the answer-column list).

**A clip-check script** (`tools/check_clips.py`, kept in the repo) runs the oEmbed check on every YouTube id in `starters/` and `games/`, and prints any failures. It's run once during the build, and can be re-run later to catch links that have died.

**Browser:**
- practice → Round 1;
- the fastest bonus showing on the host, TV and phone;
- A+/A− on the TV;
- category import;
- the zip export → import round trip;
- a starter game played for one question;
- Pause and resume;
- TV reload not replaying a clip.

## Out of scope

- Picture rounds with shipped images in the starter games (licensing).
- Online sharing of games (a gallery or upload site).
- Automatic re-checking of clips on a schedule.
