# Game night extras: design

## Goal

Six improvements to how the night runs:

1. A TV screen for the audience, separate from the host's laptop.
2. The Charades prompt shown only on the actor's phone.
3. Each team's result and standing on their phones after Reveal.
4. Bulk paste and export of questions in the editor.
5. A countdown that's hard to miss.
6. A few smaller touches: where-am-I on phones, saved results, and joining late from the TV.

## Decisions

| Topic | Decision |
|---|---|
| TV connection | Both a plugged-in second window on the laptop and a separate device that opens a link over Wi-Fi. |
| TV updates | Instant for a window on the laptop (BroadcastChannel); a twice-a-second check over Wi-Fi. |
| What the TV may know | Only what the room sees. The host sends answers to the server only after Reveal, so the TV page is safe on any device. |
| Where clips play | On the TV when one is connected (it has checked in within the last 5 seconds); otherwise on the laptop, as today. |
| Charades | The host taps who's acting. Only that phone gets the prompt. |
| Phone results | Shown after Reveal, and updated live if the host changes a tick. |
| Paste format | Rows copied from Google Sheets or Excel (tab-separated) or CSV. The first row names the columns. |
| Results | Saved on the laptop in `results/` (kept out of git) when the Final step is reached, plus a spreadsheet download. |
| Unchanged | Scoring by hand, phone answering rules, the game file format (apart from the paste and export columns), and Daily Double. |

## 1. TV screen (`screen.html`)

**Who can open it:** anyone (no laptop-only check). It only receives what the room may see.

**Start:** a full-screen "▶ Start TV screen" button. One click is needed so the browser allows sound and video. After that, the page shows the night.

**What it shows, by host step:**

| Host step | TV shows |
|---|---|
| Setup | Game title, "Scan to join" with a big QR code and the link, and the players who've joined per team. |
| Round intro | Emoji, round title, blurb and scoring line, as on the host today. |
| Question | Round, "Q 4/12", points, tier badge, question text, tag (Charades clue type), media, a big countdown (red for the last 10 seconds), and team status chips (✍️ 🗳 🔒). For Charades: "🎭 Team Red is acting: Anna", and never the prompt. |
| After Reveal | Answers per part, each team's locked answer under each part (as on the host), Daily Double outcomes, and the note. Charades: the prompt appears only after Reveal. |
| Daily Double wagers | "💥 DAILY DOUBLE", with the teams that are wagering. |
| Tiebreaker / Final | The tiebreaker question (if any), or the podium. |

The leaderboard is always visible at the side (bottom on narrow screens). A small QR code and join link stay in a corner on every step except Setup, where the QR code is big.

**Media on the TV:** it uses the same media code as the host (moved into a shared `ui.js`). The host's ▶ Play and ⏸ Pause send a command, the TV plays or pauses its own copy, and a song stays a black screen until Reveal. Commands carry a sequence number, so the TV acts on each one once.

**Sound at zero:** a short beep on the TV when the countdown reaches 0. If no TV is connected, the laptop beeps instead.

## 2. How the host feeds the TV

The host page builds a **view** (a plain object describing what the TV shows) on every render and every change: ticks, Reveal, timer actions, media commands and joins.

It sends the view two ways:
- `BroadcastChannel('trivia-screen')`: instant for a TV window on the same laptop.
- `POST /api/screen {view}` (laptop-only): for TVs on Wi-Fi. Repeated posts with an unchanged view are skipped.

View fields: `step` (setup / intro / q / dd / tb / final), `game` (title), `round` {title, emoji, blurb, scoring, n, of}, `question` {key, n, of, q, tag, points, tier, media, parts: labels only}, `revealed`, `answers` (part answers, only when revealed), `note` (only when revealed), `actor` {team, name} (Charades), `dd` (wagering team names; outcomes after Reveal), `media` {cmd: 'play' | 'pause' | null, seq}, `standings` [{team, name, color, score, rank}], `result` {key, teams: [{points, parts: [true | false]}]} (only when revealed), `tb` {q} and `final` {podium}.

**The rule the host enforces:** `answers`, `note`, `result`, the Charades prompt and Daily Double outcomes are only filled in when the current question has been revealed. A test checks the view-building function for this.

**`GET /api/screen` (anyone):** returns `{now, view, live, join}`.
- `live` is the server's own timer and team status for the current question: `{deadline, voteDeadline, phase, teams: [{locked, n}]}`. It never includes proposals or locked answer text before the view says revealed. After Reveal, the TV shows locked answers taken from the view.
- `join` is the phone link.
- The server records when the TV last checked in (`screenSeen`). `GET /api/host` includes it, so the host knows whether a TV is connected.

The view is stored in the live game state (saved in `live.json` like the rest) and is limited to 200 KB.

## 3. Charades on the actor's phone

**On the laptop:** on an Act-it-out question, the host screen lists the acting team's players (the acting team is chosen as today: question number modulo team count). The host taps one to make them the actor. Tapping another player changes the actor.

**`POST /api/actor {key, player, prompt}` (laptop-only):** stores `actor = {key, player, prompt}`. It's refused if the player isn't on the game's team list.

**`team_view` for the current question with that key:**
- **The actor's phone:** `{role: 'actor', prompt}`. The phone shows "🎭 You're acting!" and a "Hold to see the prompt" button that shows the prompt only while it's held.
- **Same team:** `{role: 'guessing', actor: name}`. The phone shows "Your team is guessing: shout it out! (Anna is acting)".
- **Other teams:** `{role: 'watching', team: name, actor: name}`. The phone shows "Watch Team Red act".
- The prompt is never in any other response (TV view before Reveal, other phones, the host's `/api/host`).

If no actor is picked, phones show "Answer out loud 🎭" as today, and the laptop's "Show prompt (actor only!)" still works.

## 4. Phone results and position

- `/api/question` gains `label` (for example "Music · Question 4 of 12"), shown at the top of the phone's question card.
- `team_view` adds:
  - `result`: this team's entry from `view.result` when `view.result.key` is the current question → "✅ +4: Song ✓ · Artist ✓ · Year ✗". With 0 points: "❌ No points this time". After a Daily Double: "💥 Daily Double: +5" or "−5".
  - `standing`: this team's entry from `view.standings` → "Red · 2nd · 31 pts", shown under the result and on the waiting screen.
- Scores show at most one decimal place (multi-part questions can give halves).

## 5. Countdown you can't miss

- **Last 10 seconds:** the countdown turns red on the host, the TV and the phones.
- **Phones vibrate** (`navigator.vibrate`, where supported) once when 10 seconds are left and once at 0, once per question.
- **A beep at 0:** on the TV, or on the laptop when no TV is connected. This doesn't replace the Charades 60/90s timer, which keeps its own beep.

## 6. Bulk paste and export (`editor.html`)

**📋 Paste questions:** a button on each category, and one in the game bar for a sheet with a `Category` column. It opens a box with a big text area.

**Format:** tab-separated (as Google Sheets and Excel copy) or comma-separated (CSV with quotes).
- The first row is the header. Column names are matched ignoring case and spaces.
- `Question` (required) holds the question text. In Act-it-out categories it may be left out, and "Act it out!" is used.
- `Points`: an override number. `Tier`: Easy / Medium / Hard.
- `YouTube`: a link or id, with backups separated by spaces. `Start`: seconds.
- `Note`. `Clue`: the Act-it-out tag.
- `Category`: in the game-bar paste only. Rows go to the category with that title, which is created as a Questions category with the "same, 1 point" rule if it's missing.
- **Every other column is an answer part**, using its header as the label, in column order. Empty cells are skipped for that row. For Closest-number and Act-it-out categories, only the first answer column is used, with the category's fixed label.

**Preview:** "12 questions into Music · 1 row skipped (no question)", with the first 3 rows shown. Then **Add questions**. Rows with errors (for example, a YouTube cell that isn't a link) are listed and not added.

**⬇ Export:** in the game bar. It downloads `<game id>.csv` with every category: `Category, Question, Points, Tier, YouTube, Start, Note, Clue`, then the answer columns, using the union of answer labels in first-seen order. Pasting an exported file into the game-bar paste recreates the questions (not their ids, so pasted questions are new questions).

The parse and export logic lives in `game.js` (`parseSheet`, `sheetToQuestions`, `gameToSheet`) and is tested in Node.

## 7. Saved results

When the host reaches the Final step, the host page posts `POST /api/results` (laptop-only), with this body:

```
{ game, title, savedAt, teams: [{name, score, rank}], questions: [{key, round, n, q, points, answers: [..], ticks: [[team..]..], dd, locked: {team: [parts] | "none"}}] }
```

- The server writes `results/<YYYY-MM-DD-HHMM>-<game id>.json`. The game id is checked like game ids, and the body is limited to 2 MB.
- Reaching Final again in the same night overwrites that file: the file name is kept in the host's state.
- The Final step has **⬇ Download results**, which builds a CSV on the laptop (team totals, then one row per question with each team's points) and downloads it.
- `results/` is added to `.gitignore`.

## Shared code

- **`ui.js` (new):** the `h()` helper, media loading (`EXTS`, `loadMedia`, YouTube player), `mediaEl(m, opts)` returning a box with `play()` and `pause()`, `beep()`, `fmt(n)` (one decimal place), and the team colours. It's used by `index.html`, `screen.html` and `editor.html` (the editor uses only `h`).
- **`game.js`:** adds `screenView(...)` (builds the TV view from the host's state; this is the function that enforces the "only after Reveal" rule) and the sheet functions.

## Error handling

- **TV not started** (no click yet): it shows the start button. Host commands still arrive and are applied after the click.
- **TV loses Wi-Fi:** it shows "Reconnecting…" in a corner and catches up from the next view.
- **The laptop window closes while the TV is open over BroadcastChannel:** the TV keeps polling `/api/screen`, so it keeps working.
- **Paste errors** are listed per row in the box, and nothing is added until you press **Add questions**.
- **Results save fails:** the Final step shows "Couldn't save results on the laptop", and Download still works.

## Testing

**`test_server.py`:**
- `/api/screen` view storage and size limit, and `screenSeen`.
- Actor roles in `team_view` (actor, teammate, other team, other question, no actor).
- The prompt is never in the host view or the TV response.
- `result` and `standing` are picked for the right team.
- Results saving: file name, id check, size limit and overwrite.

**`test_game.js`:**
- `screenView` leaves out answers, notes, results and prompts before Reveal and includes them after.
- Sheet parsing: tabs, CSV quotes, header matching, answer columns, the Category column, closest/act categories, bad YouTube cells, empty rows.
- An export → paste round trip.

**Browser:** the laptop host, a TV tab (same laptop, then the Wi-Fi address), and two phones on different teams. Check:
- a song plays on the TV;
- the countdown turns red and beeps;
- Reveal shows the answers on the TV and the results on the phones;
- Charades with an actor (three different phone views);
- Daily Double;
- the Final step saves a results file and the CSV downloads;
- pasting 10 questions from a sheet into a new category, then exporting.

## Out of scope

- Phones playing media.
- Automatic scoring.
- More than one TV, or a TV-specific layout setting.
- Editing results after the night.
