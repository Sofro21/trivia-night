# Game editor: design

## Goal

The host can build and keep several trivia games from a page instead of editing code: create a game from scratch, duplicate or delete one, add or remove categories, switch a category off for one night, and add questions, answers, points and media (YouTube links or uploaded files). The host screen plays whichever game is picked.

## Decisions

| Topic | Decision |
|---|---|
| Games | Several saved games; New (empty), Duplicate, Rename, Delete. |
| Storage | One JSON file per game in `games/`, written by the server. |
| Media | YouTube link plus start second, or an uploaded file copied into `media/uploads/`. |
| Category types | Questions, Closest number, Act it out. |
| Points | Per-category rule (same / 1…10 ascending / Easy-Medium-Hard 3-6-9), and any question can override its own points. |
| Editor access | Laptop only (same host lock as the phone-answer host endpoints). |
| Today's game | Converted once into `games/2000s-trivia-night.json`; `questions.js` and `clips.js` are then deleted. |
| Unchanged | Daily Double, tiebreaker, phone answering, leaderboard and scoring. |

## Game file

`games/<id>.json`, where `id` matches `^[a-z0-9-]{1,60}$`:

```
{
  "title": "2000s Trivia Night",
  "categories": [
    {
      "title": "Music", "emoji": "🎵", "blurb": "Listen to the clip. Write the song title, artist and year.",
      "kind": "questions" | "closest" | "act",
      "included": true,
      "points": { "rule": "same" | "ascending" | "tiers", "value": 1 },
      "questions": [
        {
          "q": "Name the song, artist and year",
          "tier": "Easy" | "Medium" | "Hard",       // only used by the "tiers" rule
          "points": 3,                               // optional override; otherwise from the rule
          "note": "Clip: …",                         // optional, shown after Reveal
          "parts": [{ "label": "Song", "answer": "Chasing Cars" }],
          "media": {                                 // optional
            "type": "audio" | "video" | "image",
            "youtube": ["GemKqzILV4w"],              // tried in order; may be empty
            "start": 20,                             // seconds; YouTube and local audio
            "file": "music/chasing-cars"             // optional: "uploads/<name>.<ext>", or a name without extension (tries mp3/m4a/… as today)
          }
        }
      ]
    }
  ]
}
```

Rules:
- `points.value` is used only by the `same` rule. `ascending` gives question *n* *n* points. `tiers` gives Easy 3, Medium 6, Hard 9.
- The round's scoring line on the intro is generated from the rule, for example "Question 1 = 1 point … question 10 = 10 points".
- `closest`: each question has exactly one part. Phones show a number box. The host picks one winning team, as Price Is Right does today.
- `act`: the part's answer is the prompt; the reveal button says "Show prompt (actor only!)". There are no phone answers, and the host gets the 60s/90s charades timer, as today.
- `media.type` `audio` plays with the screen black and shows `<file>-reveal.(jpg|png)` after Reveal if one exists. `video` shows the picture once it's playing. `image` shows the picture. These all match today's behaviour.

## Validation (server, on save)

A game is refused with a message saying what's wrong unless:
- `title` is a non-empty string of at most 80 characters.
- `categories` is a list, and each category has a non-empty `title`, a `kind` from the three above, and a `points.rule` from the three above.
- Each question has a `q` string and at least one part with a `label`. An empty `answer` is allowed, for drafts.
- `closest` questions have exactly one part.
- `media.type` is one of the three types, `youtube` is a list of 11-character ids, `start` is a number of at least 0, and `file` contains no `..` and starts with a letter or digit.
- The whole file is at most 2 MB.

## Server API (all laptop-only)

| Method and path | Does |
|---|---|
| `GET /api/games` | `[{id, title, categories, questions}]`, sorted by title. |
| `GET /api/game?id=` | The game file. 404 if missing. |
| `POST /api/game {id?, game}` | Validates and saves. With no `id`, a new id is made from the title (`2000s Trivia Night` → `2000s-trivia-night`, adding `-2`, `-3`… if taken). Returns `{id}`. |
| `POST /api/game/delete {id}` | Deletes the file. Uploaded media stay. |
| `POST /api/upload?name=<file name>` | Raw request body. The extension must be one of mp3, m4a, wav, ogg, mp4, mov, webm, m4v, jpg, jpeg, png, webp, gif. At most 200 MB. Saved as `media/uploads/<8 random hex>-<cleaned name>`. Returns `{file: "uploads/<…>"}`. |

Game files are written to a temporary file and then renamed. Non-laptop callers get 403, and `editor.html` redirects non-laptop visitors to `play.html`, like the main page.

## Editor page (`editor.html`)

Same look and helpers as `index.html` (the `h()` helper, colours, cards, buttons).

- **Game bar:** a game picker, **New game**, **Duplicate**, **Rename** (title field), **Delete** (asks first), **Save**, and **◀ Back to the game**. It shows "Unsaved changes" when the game differs from what was last saved, and warns before leaving the page or switching games.
- **Category card:** title, emoji, blurb, kind, "In tonight's game" switch, points rule (plus a value box for "same"), ↑ / ↓ / ✕ (✕ asks first), and a collapsible list of questions. **+ Category** adds an empty "questions" category.
- **Question row:** text, tier select (only for the tiers rule), points override box (blank means "use the rule"), note, answer parts (label + answer, ✕, **+ Part**; hidden for closest and act, which have one fixed part labelled "Winner (closest without going over)" / "Prompt"), ↑ / ↓ / ✕, and media:
  - Media type select: none / song (audio) / video / picture.
  - **YouTube link** box: accepts `youtu.be/ID`, `youtube.com/watch?v=ID`, `youtube.com/shorts/ID`, `youtube.com/embed/ID` or a bare id. The page stores the id, and anything else shows "That isn't a YouTube link". A start-second box (audio and video). A **▶ Preview** button plays the 30-second clip in a small player.
  - **Upload file** button: sends the file to `/api/upload` and stores the returned `file`, showing the file name with ✕ to clear it.
- New questions get points from the rule. **+ Question** adds an empty question at the end of the category.

## Host screen changes (`index.html`)

- `questions.js` and `clips.js` are no longer loaded. `ROUNDS` is built from the picked game: only `included` categories, mapped to today's round shape (`title, emoji, scoring, blurb, questions[{q, tier, points, note, parts, media, mode, tag}], charades, revealLabel`). Media map to today's `{type, name, ids, start}`, so the media code is unchanged except that it reads `file` for `name`.
- `STEPS` is rebuilt after a game loads.
- **Setup screen:** a **Game** picker (from `/api/games`) and an **✏️ Edit games** link to `editor.html`. The picked id is saved in the host state (`S.game`). Changing the game when scores exist asks "Changing the game resets the scores. Continue?" and then clears `S.res`, the tiebreaker and the step.
- **Load:** on page load and on "Save & continue", the host fetches the picked game. If it's missing (deleted), the host takes the first game in the list. If there are no games or no included categories, "Let's go" is disabled with a note.
- **No server** (file opened directly): the game can't be loaded, so the setup screen says "Start the game with start.command".

## Conversion of today's game

Done once during implementation with a small throwaway page or script that loads `questions.js` and `clips.js` and writes the game file. Mapping:

| Today | Game file |
|---|---|
| Music / Movies rounds (tier points) | kind `questions`, rule `tiers`, `tier` kept |
| World / Cartoons / General Knowledge (`text10`) | kind `questions`, rule `ascending` |
| Price Is Right (`mode: 'one'`) | kind `closest`, rule `ascending`, picture `file: "price/<pic>"` |
| Charades (`charades: true`) | kind `act`, rule `same`, value 5, `tag` kept in `note` |
| `media.name` | `media.file` (no extension) |
| `CLIPS[name].ids / start` | `media.youtube / start` |
| `media.yt` (search text) | dropped (no clip in today's data uses it once `ids` exist; checked during conversion) |

The conversion check compares, for every question, the text, points, answers and YouTube ids before and after. The old files are deleted only once it matches.

## Error handling

- Save refused: the editor shows the server's message and keeps the unsaved edits.
- Upload refused or failed: the message shows next to the question, and the question keeps its previous media.
- Game file unreadable (hand-edited and broken): `/api/games` lists it as "⚠ <id> (can't be read)", and the editor shows the error instead of the editor.

## Testing

- `test_server.py` gains checks for: game validation (each rule above), id generation and collisions, refusing ids like `../x` or `A B`, save/load/delete round trip in a temp folder, upload name cleaning, extension and size limits.
- Conversion check (above).
- Browser run: create a new game from scratch with a YouTube song (link pasted in `youtu.be` form) and an uploaded picture, switch one category off, play it on the host with one phone, then duplicate and delete a game. Check that a phone opening `editor.html` is sent to `play.html`.

## Out of scope

- Editing on a phone or from another computer.
- Deleting uploaded media files when a question or game is deleted.
- Importing or exporting games other than copying the files.
- Undo history beyond "leave without saving".
