# Game Editor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The host builds and keeps several trivia games on an editor page (categories, questions, answers, points, YouTube or uploaded media), and the host screen plays the picked game.

**Architecture:** Games are JSON files in `games/`, read and written by `server.py` through laptop-only endpoints. Uploads go to `media/uploads/`. A shared `game.js` turns a saved game into the round structure `index.html` already plays, so the play screens barely change. The new `editor.html` edits one game in memory and saves it whole. Today's `questions.js` and `clips.js` are converted once into `games/2000s-trivia-night.json` and then deleted.

**Tech Stack:** Python 3 standard library, vanilla HTML/CSS/JS. Node is used only to run `test_game.js` and the one-time `convert.js`; the game never needs it.

**Spec:** `docs/superpowers/specs/2026-11-19-game-editor-design.md`

## Global Constraints

- No installs: Python standard library for the server; nothing added to npm or pip.
- Every game and upload endpoint is laptop-only (`is_host`), like the phone-answer host endpoints. `editor.html` redirects non-laptop visitors to `play.html`.
- Game ids match `^[a-z0-9-]{1,60}$`. Uploads are limited to mp3, m4a, wav, ogg, mp4, mov, webm, m4v, jpg, jpeg, png, webp, gif and 200 MB. Game files are limited to 2 MB.
- Game files and uploads are written to a temporary file and then renamed.
- Daily Double, tiebreaker, phone answering, leaderboard and scoring behave exactly as before.
- Match the existing style: the `h()` helper and dense one-line JS; short Python functions with few comments.
- Branch: `game-editor` (off `phone-answers`).

## Review Focus

- **Path tricks in game ids and upload names** (`../server`, `x/y`, `../../a.mp3`): they must never read or write outside `games/` or `media/uploads/`. Tests: `test_game_names_cannot_leave_the_games_folder` and `test_upload_names_are_cleaned_and_limited_to_media` (Task 1).
- **Saved state from before this change:** a host whose browser storage already has scores and no `S.game` must land on the 2000s game with their scores intact. Check: Task 5, step 4.
- **Editing while typing:** editor inputs must never lose focus or text while typing, because only structural changes redraw. Check: Task 6, step 3.
- **A hand-broken game file:** it must be listed with a warning and must not crash the list, the editor or the host. Test: `test_a_broken_game_file_is_listed_with_a_warning` (Task 1); check in Task 7.
- **YouTube links in odd forms** (`youtu.be` with `?t=`, `m.youtube.com`, `shorts`, extra parameters): they must be turned into the right id, or refused clearly. Test: `youtube links in every common form become the id` (Task 3).

## Spec deviations

- Act-it-out questions keep an optional `tag` field (the clue type everyone sees, for example "Movies") instead of folding it into `note`. `note` only shows after Reveal, and today the tag shows before it.
- The fixed answer label for act-it-out is "Guessed it" (today's label), not "Prompt".
- The host header and page title show the picked game's title.

---

### Task 1: Saved-game storage rules with tests

**Files:**
- Modify: `trivia-night/server.py` (add `re` to the imports, and a saved-games block before `# ---------- http ----------`)
- Test: `trivia-night/test_server.py`

**Interfaces:**
- Produces: `check_game(g)` (raises `Nope(msg, 400)`), `game_path(folder, gid)`, `new_game_id(folder, title)`, `list_games(folder=GAMES) -> [{id, title, categories, questions} | {id, title, broken: True}]`, `read_game(gid, folder=GAMES) -> dict`, `write_game(d, folder=GAMES) -> {id}` (`d = {id?, game}`), `delete_game(d, folder=GAMES) -> {}`, `upload_name(name) -> '<8 hex>-<clean>.<ext>'`; constants `GAMES`, `UPLOADS`, `MAX_UPLOAD`.

- [ ] **Step 1: Write the failing tests**

In `trivia-night/test_server.py`, change `import os, tempfile` to `import os, re, tempfile`, and change the start of the `from server import` line to:

```python
from server import Nope, check_game, delete_game, fresh, is_host, list_games, read_game, upload_name, write_game,
```

(keep the rest of that import line as it is). Then add these tests just above `if __name__ == '__main__':`:

```python
# ---------- saved games ----------
def good_game():
    return {'title': 'Movie Night', 'categories': [
        {'title': 'Films', 'emoji': '🎬', 'blurb': '', 'kind': 'questions', 'included': True, 'points': {'rule': 'same', 'value': 2},
         'questions': [{'q': 'Name it', 'parts': [{'label': 'Film', 'answer': 'Up'}],
                        'media': {'type': 'video', 'youtube': ['ORFWdXl_zJ4'], 'start': 5, 'file': 'uploads/1a2b3c4d-up.mp4'}}]},
        {'title': 'Prices', 'kind': 'closest', 'points': {'rule': 'ascending'},
         'questions': [{'q': 'How much?', 'parts': [{'label': 'Winner', 'answer': '€2'}]}]}]}


def refused(g):
    try:
        check_game(g)
    except Nope as e:
        return str(e)
    raise AssertionError('expected the game to be refused')


def test_check_game_accepts_a_good_game():
    check_game(good_game())
    check_game({'title': 'Empty', 'categories': []})


def test_check_game_refuses_what_the_host_cannot_play():
    def broken(change):
        g = good_game(); change(g); return refused(g)
    assert broken(lambda g: g.update(title=' ')) == 'The game needs a title (at most 80 characters)'
    assert broken(lambda g: g.update(categories=None)) == 'The game has no category list'
    assert broken(lambda g: g['categories'][0].update(kind='quiz')) == 'Category "Films" has an unknown type'
    assert broken(lambda g: g['categories'][0]['points'].update(rule='double')) == 'Category "Films" has an unknown points rule'
    assert broken(lambda g: g['categories'][0]['questions'][0].update(parts=[])) == 'Category "Films", question 1 needs at least one answer with a label'
    assert broken(lambda g: g['categories'][1]['questions'][0]['parts'].append({'label': 'x'})).endswith('exactly one answer')
    assert broken(lambda g: g['categories'][0]['questions'][0]['media'].update(type='gif')).endswith('unknown media type')
    assert broken(lambda g: g['categories'][0]['questions'][0]['media'].update(youtube=['not an id'])).endswith("isn't valid")
    assert broken(lambda g: g['categories'][0]['questions'][0]['media'].update(start=-1)).endswith('below 0')
    assert broken(lambda g: g['categories'][0]['questions'][0]['media'].update(file='../server.py')).endswith("isn't allowed")


def test_games_save_load_list_and_delete():
    folder = tempfile.mkdtemp()
    gid = write_game({'game': good_game()}, folder)['id']
    assert gid == 'movie-night'
    assert write_game({'game': good_game()}, folder)['id'] == 'movie-night-2'  # same title: a new name
    assert read_game(gid, folder) == good_game()
    write_game({'id': gid, 'game': {**good_game(), 'title': 'Film Night'}}, folder)  # saving with an id overwrites
    assert [(g['id'], g['title'], g['questions']) for g in list_games(folder)] == [('movie-night', 'Film Night', 2), ('movie-night-2', 'Movie Night', 2)]
    delete_game({'id': gid}, folder)
    assert [g['id'] for g in list_games(folder)] == ['movie-night-2']
    assert nope(lambda: read_game(gid, folder)) == 'No game with that name'


def test_game_names_cannot_leave_the_games_folder():
    folder = tempfile.mkdtemp()
    for gid in ('../server', 'A B', '', 'x/y'):
        assert nope(lambda: read_game(gid, folder)) == "That game name isn't allowed"
        if gid:  # an empty id on save means "new game"
            assert nope(lambda: write_game({'id': gid, 'game': good_game()}, folder)) == "That game name isn't allowed"
        assert nope(lambda: delete_game({'id': gid}, folder)) == "That game name isn't allowed"


def test_a_broken_game_file_is_listed_with_a_warning():
    folder = tempfile.mkdtemp()
    with open(os.path.join(folder, 'oops.json'), 'w') as f:
        f.write('{ not json')
    assert list_games(folder) == [{'id': 'oops', 'title': "⚠ oops (can't be read)", 'broken': True}]
    assert nope(lambda: read_game('oops', folder)).startswith("This game file can't be read")


def test_upload_names_are_cleaned_and_limited_to_media():
    name = upload_name('../../My Song!.MP3')
    assert re.fullmatch(r'[0-9a-f]{8}-my-song\.mp3', name), name
    assert upload_name('photo.jpeg').endswith('-photo.jpeg')
    for bad_name in ('virus.exe', 'noext', '.mp3'):
        assert nope(lambda: upload_name(bad_name)).startswith('Only songs, videos and pictures')
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `cd trivia-night && python3 test_server.py`
Expected: `ImportError: cannot import name 'check_game' from 'server'`

- [ ] **Step 3: Write the storage block**

In `trivia-night/server.py`, change `import json, os, secrets, socket, threading, time, traceback` to `import json, os, re, secrets, socket, threading, time, traceback`, then insert this block directly above the line `# ---------- http ----------`:

```python
# ---------- saved games (games/<id>.json) and uploads (media/uploads/) ----------
GAMES = os.path.join(HERE, 'games')
UPLOADS = os.path.join(HERE, 'media', 'uploads')
KINDS = ('questions', 'closest', 'act')
RULES = ('same', 'ascending', 'tiers')
MEDIA_TYPES = ('audio', 'video', 'image')
UPLOAD_EXTS = ('mp3', 'm4a', 'wav', 'ogg', 'mp4', 'mov', 'webm', 'm4v', 'jpg', 'jpeg', 'png', 'webp', 'gif')
MAX_GAME = 2 * 1024 * 1024
MAX_UPLOAD = 200 * 1024 * 1024
GAME_ID = re.compile(r'^[a-z0-9-]{1,60}$')
YOUTUBE_ID = re.compile(r'^[A-Za-z0-9_-]{11}$')


def check_game(g):
    """Refuse a game file the host screen couldn't play, saying what's wrong."""
    def bad(msg):
        raise Nope(msg, 400)
    if not isinstance(g, dict) or not isinstance(g.get('title'), str) or not g['title'].strip() or len(g['title']) > 80:
        bad('The game needs a title (at most 80 characters)')
    if not isinstance(g.get('categories'), list):
        bad('The game has no category list')
    for c in g['categories']:
        name = f'Category "{c.get("title") if isinstance(c, dict) else c}"'
        if not isinstance(c, dict) or not isinstance(c.get('title'), str) or not c['title'].strip():
            bad('Every category needs a title')
        if c.get('kind') not in KINDS:
            bad(f'{name} has an unknown type')
        if not isinstance(c.get('points'), dict) or c['points'].get('rule') not in RULES:
            bad(f'{name} has an unknown points rule')
        if not isinstance(c.get('questions'), list):
            bad(f'{name} has no question list')
        for i, q in enumerate(c['questions'], 1):
            where = f'{name}, question {i}'
            if not isinstance(q, dict) or not isinstance(q.get('q'), str):
                bad(f'{where} has no question text')
            parts = q.get('parts')
            if not isinstance(parts, list) or not parts or not all(isinstance(p, dict) and isinstance(p.get('label'), str) and p['label'].strip() for p in parts):
                bad(f'{where} needs at least one answer with a label')
            if c['kind'] == 'closest' and len(parts) != 1:
                bad(f'{where}: a closest-number question has exactly one answer')
            m = q.get('media')
            if m is not None:
                if not isinstance(m, dict) or m.get('type') not in MEDIA_TYPES:
                    bad(f'{where} has an unknown media type')
                if not isinstance(m.get('youtube', []), list) or not all(isinstance(y, str) and YOUTUBE_ID.match(y) for y in m.get('youtube', [])):
                    bad(f'{where} has a YouTube id that isn\'t valid')
                if not isinstance(m.get('start', 0), (int, float)) or m.get('start', 0) < 0:
                    bad(f'{where} has a start second below 0')
                f = m.get('file')
                if f is not None and (not isinstance(f, str) or '..' in f or not re.match(r'^[A-Za-z0-9]', f)):
                    bad(f'{where} has a media file name that isn\'t allowed')


def game_path(folder, gid):
    if not isinstance(gid, str) or not GAME_ID.match(gid):
        raise Nope('That game name isn\'t allowed', 400)
    return os.path.join(folder, gid + '.json')


def new_game_id(folder, title):
    base = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')[:55] or 'game'
    gid, n = base, 2
    while os.path.exists(os.path.join(folder, gid + '.json')):
        gid, n = f'{base}-{n}', n + 1
    return gid


def list_games(folder=GAMES):
    out = []
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        gid = name[:-5]
        if not name.endswith('.json') or not GAME_ID.match(gid):
            continue
        try:
            with open(os.path.join(folder, name)) as f:
                g = json.load(f)
            out.append({'id': gid, 'title': g['title'], 'categories': len(g['categories']),
                        'questions': sum(len(c['questions']) for c in g['categories'])})
        except (OSError, ValueError, KeyError, TypeError):
            out.append({'id': gid, 'title': f'⚠ {gid} (can\'t be read)', 'broken': True})
    return sorted(out, key=lambda g: g['title'].lower())


def read_game(gid, folder=GAMES):
    path = game_path(folder, gid)
    if not os.path.isfile(path):
        raise Nope('No game with that name', 404)
    try:
        with open(path) as f:
            return json.load(f)
    except ValueError:
        raise Nope('This game file can\'t be read (was it edited by hand?)', 500)


def write_game(d, folder=GAMES):
    g = d.get('game')
    check_game(g)
    os.makedirs(folder, exist_ok=True)
    gid = d.get('id') or new_game_id(folder, g['title'])
    path = game_path(folder, gid)
    data = json.dumps(g, ensure_ascii=False, indent=1)
    if len(data.encode()) > MAX_GAME:
        raise Nope('The game is too big to save (over 2 MB)', 400)
    with open(path + '.tmp', 'w') as f:
        f.write(data)
    os.replace(path + '.tmp', path)
    return {'id': gid}


def delete_game(d, folder=GAMES):
    path = game_path(folder, d.get('id'))
    if os.path.isfile(path):
        os.remove(path)
    return {}


def upload_name(name):
    """'My Song!.MP3' -> '1a2b3c4d-my-song.mp3'; refuses file types the game can't play."""
    base, _, ext = os.path.basename(str(name)).rpartition('.')
    ext = ext.lower()
    if not base or ext not in UPLOAD_EXTS:
        raise Nope('Only songs, videos and pictures can be uploaded (' + ', '.join(UPLOAD_EXTS) + ')', 400)
    clean = re.sub(r'[^a-z0-9]+', '-', base.lower()).strip('-')[:60] or 'file'
    return f'{secrets.token_hex(4)}-{clean}.{ext}'
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `cd trivia-night && python3 test_server.py`
Expected: `30 checks passed`

- [ ] **Step 5: Commit**

```bash
cd trivia-night && git add server.py test_server.py && git commit -m "Add saved-game storage rules with tests"
```

---

### Task 2: Game and upload endpoints

**Files:**
- Modify: `trivia-night/server.py` (replace `class Handler` from its first line up to, not including, `    def end_headers(self):`)

**Interfaces:**
- Consumes: Task 1's functions; `is_host`, `HOST_ONLY`, `handle`, `save`, `STATE`, `LOCK`, `JOIN_URL` (existing).
- Produces the HTTP API used by Tasks 5 and 6:
  - `GET /api/games` → list; `GET /api/game?id=` → game; `POST /api/game {id?, game}` → `{id}`; `POST /api/game/delete {id}` → `{}`.
  - `POST /api/upload?name=<file name>` with the raw file as the body → `{file: "uploads/<…>"}`.
  - All laptop-only (403 `{error}` otherwise). Refusals are `{error}` with 400/404/413/500.
  - `/`, `/index.html` and `/editor.html` redirect non-laptop visitors to `/play.html`.

- [ ] **Step 1: Replace the handler**

In `trivia-night/server.py`, replace everything from `class Handler(SimpleHTTPRequestHandler):` up to (not including) `    def end_headers(self):` with:

```python
FILE_GETS = {'/api/games': lambda d: list_games(), '/api/game': lambda d: read_game(d.get('id'))}
FILE_POSTS = {'/api/game': write_game, '/api/game/delete': delete_game}
HOST_PAGES = ('/', '/index.html', '/editor.html')


class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path in GETS:
            return self.api(GETS[u.path], q)
        if u.path in FILE_GETS:
            return self.files(lambda: FILE_GETS[u.path](q))
        if u.path in HOST_PAGES and not is_host(self.client_address[0]):  # a guest opened a host page
            self.send_response(302)
            self.send_header('Location', '/play.html')
            return self.end_headers()
        if os.path.basename(self.translate_path(self.path)).lower().startswith('live.json'):  # holds every player id
            return self.send_error(404)
        super().do_GET()

    def do_POST(self):
        u = urlparse(self.path)
        if u.path == '/api/upload':
            return self.files(lambda: self.save_upload({k: v[0] for k, v in parse_qs(u.query).items()}))
        if u.path not in POSTS and u.path not in FILE_POSTS:
            return self.send_error(404)
        try:
            d = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)) or b'{}')
        except (ValueError, RecursionError):
            d = None
        d = d if isinstance(d, dict) else {}
        if u.path in FILE_POSTS:
            return self.files(lambda: FILE_POSTS[u.path](d))
        self.api(POSTS[u.path], d, write=True)

    def api(self, fn, d, write=False):
        with LOCK:
            try:
                if fn in HOST_ONLY and not is_host(self.client_address[0]):
                    raise Nope('Only the host laptop can do that', 403)
                out, status = handle(STATE, fn, d, time.time()), 200
                if write:
                    save(STATE)
            except Nope as e:
                out, status = {'error': str(e)}, e.status
            except Exception:  # a request the rules didn't expect: answer it instead of dropping the connection
                traceback.print_exc()
                out, status = {'error': 'Bad request'}, 400
            if fn is host_view and status == 200:
                out['join'] = JOIN_URL
            body = json.dumps(out).encode()
        self.send_json(status, body)

    def files(self, fn):
        """Saved games and uploads: laptop only; they don't touch the live game, so no lock."""
        try:
            if not is_host(self.client_address[0]):
                raise Nope('Only the host laptop can do that', 403)
            out, status = fn(), 200
        except Nope as e:
            out, status = {'error': str(e)}, e.status
        except Exception:
            traceback.print_exc()
            out, status = {'error': 'Bad request'}, 400
        self.send_json(status, json.dumps(out, ensure_ascii=False).encode())

    def save_upload(self, q):
        size = int(self.headers.get('Content-Length') or 0)
        if size > MAX_UPLOAD:
            raise Nope('That file is too big (over 200 MB)', 413)
        name = upload_name(q.get('name', ''))
        os.makedirs(UPLOADS, exist_ok=True)
        path, left = os.path.join(UPLOADS, name), size
        with open(path + '.tmp', 'wb') as f:
            while left > 0:
                chunk = self.rfile.read(min(left, 1 << 20))
                if not chunk:
                    raise Nope('The upload was cut off', 400)
                f.write(chunk)
                left -= len(chunk)
        os.replace(path + '.tmp', path)
        return {'file': 'uploads/' + name}

    def send_json(self, status, body):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)
```

- [ ] **Step 2: Check the endpoints by hand**

Run `python3 test_server.py` (expect `30 checks passed`). Then start `python3 server.py` in the background from `trivia-night/` and run:

```bash
IP=$(python3 -c "from server import lan_ip; print(lan_ip())")
c() { curl -s -w ' [%{http_code}]\n' --max-time 3 "$@"; }
c -X POST localhost:8765/api/game -d '{"game":{"title":"Quiz One","categories":[]}}'
c localhost:8765/api/games
c "localhost:8765/api/game?id=quiz-one"
c "localhost:8765/api/game?id=../server"
c -X POST localhost:8765/api/game -d '{"game":{"title":""}}'
printf 'fakejpg' | c -X POST --data-binary @- "localhost:8765/api/upload?name=My%20Pic.JPG"
printf 'x' | c -X POST --data-binary @- "localhost:8765/api/upload?name=a.exe"
c http://$IP:8765/api/games
printf 'x' | c -X POST --data-binary @- "http://$IP:8765/api/upload?name=a.jpg"
curl -s -o /dev/null -w '%{http_code} -> %{redirect_url}\n' http://$IP:8765/editor.html
c -X POST localhost:8765/api/game/delete -d '{"id":"quiz-one"}'
c localhost:8765/api/games
```

Expected, in order: `{"id": "quiz-one"} [200]`; a list with Quiz One `[200]`; `{"title": "Quiz One", "categories": []} [200]`; `That game name isn't allowed [400]`; `The game needs a title… [400]`; `{"file": "uploads/<8 hex>-my-pic.jpg"} [200]`; `Only songs, videos and pictures… [400]`; `Only the host laptop can do that [403]`; the same 403; `302 -> http://<ip>:8765/play.html`; `{} [200]`; `[] [200]`.

Then stop the server and delete the test upload: `rm -rf media/uploads games`.

- [ ] **Step 3: Commit**

```bash
cd trivia-night && git add server.py && git commit -m "Serve saved games and uploads to the laptop"
```

---

### Task 3: Shared game logic (`game.js`) with tests

**Files:**
- Create: `trivia-night/game.js`
- Test: `trivia-night/test_game.js` (run with `node test_game.js`)

**Interfaces:**
- Produces (browser globals, and `module.exports` under Node): `TIERS`, `FIXED_PART`, `pointsFor(cat, q, i) -> number`, `scoringText(cat) -> string`, `youtubeId(text) -> id | null`, `gameToRounds(game) -> rounds` (the shape the old `questions.js` gave: `{title, emoji, blurb, scoring, charades?, revealLabel?, questions: [{q, points, tier?, tag?, note?, mode?, parts, media?: {type, name, ids?, start?}}]}`).

- [ ] **Step 1: Write the failing tests**

Create `trivia-night/test_game.js`:

```js
// Checks for game.js. Run: node test_game.js
const assert = require('assert');
const { pointsFor, scoringText, youtubeId, gameToRounds } = require('./game.js');

const tests = {
  'points follow the category rule unless a question overrides them'() {
    const same = { points: { rule: 'same', value: 2 } }, asc = { points: { rule: 'ascending' } }, tiers = { points: { rule: 'tiers' } };
    assert.strictEqual(pointsFor(same, {}, 4), 2);
    assert.strictEqual(pointsFor(asc, {}, 4), 5);
    assert.strictEqual(pointsFor(tiers, { tier: 'Hard' }, 0), 9);
    assert.strictEqual(pointsFor(asc, { points: 7 }, 0), 7);
    assert.strictEqual(pointsFor(asc, { points: '' }, 2), 3); // a blank override box means "use the rule"
  },
  'scoring line is generated from the rule'() {
    assert.strictEqual(scoringText({ points: { rule: 'ascending' }, questions: [1, 2, 3] }), 'Question 1 = 1 point … question 3 = 3 points');
    assert.strictEqual(scoringText({ kind: 'closest', points: { rule: 'same', value: 1 }, questions: [] }), 'Closest WITHOUT going over wins · 1 point per question');
    assert.strictEqual(scoringText({ points: { rule: 'tiers' }, questions: [] }), 'Easy 3 · Medium 6 · Hard 9 points');
  },
  'youtube links in every common form become the id'() {
    for (const link of ['dQw4w9WgXcQ', 'https://youtu.be/dQw4w9WgXcQ?t=5', 'https://www.youtube.com/watch?v=dQw4w9WgXcQ&list=x',
      'https://youtube.com/shorts/dQw4w9WgXcQ', 'https://www.youtube.com/embed/dQw4w9WgXcQ', '  https://m.youtube.com/watch?feature=share&v=dQw4w9WgXcQ '])
      assert.strictEqual(youtubeId(link), 'dQw4w9WgXcQ', link);
    for (const bad of ['', 'hello', 'https://vimeo.com/123456', 'https://youtube.com/watch?v=short'])
      assert.strictEqual(youtubeId(bad), null, bad);
  },
  'rounds skip switched-off categories and keep each kind\'s behaviour'() {
    const rounds = gameToRounds({ title: 'T', categories: [
      { title: 'Off', kind: 'questions', included: false, points: { rule: 'same', value: 1 }, questions: [{ q: 'x', parts: [{ label: 'A', answer: 'a' }] }] },
      { title: 'Prices', kind: 'closest', points: { rule: 'ascending' }, questions: [{ q: 'How much?', parts: [{ label: 'Winner', answer: '€2' }], media: { type: 'image', file: 'price/eggs' } }] },
      { title: 'Act', emoji: '🎭', kind: 'act', points: { rule: 'same', value: 5 }, questions: [{ q: 'Act it out!', tag: 'Movies', parts: [{ label: 'Prompt', answer: 'Shrek' }] }] },
      { title: 'Songs', kind: 'questions', points: { rule: 'tiers' }, questions: [{ q: 'Song?', tier: 'Easy', parts: [{ label: 'Song', answer: 's' }], media: { type: 'audio', youtube: ['dQw4w9WgXcQ'], start: 20 } }] },
    ] });
    assert.deepStrictEqual(rounds.map(r => r.title), ['Prices', 'Act', 'Songs']);
    assert.deepStrictEqual(rounds[0].questions[0], { q: 'How much?', points: 1, mode: 'one', parts: [{ label: 'Winner', answer: '€2' }], media: { type: 'image', name: 'price/eggs' } });
    assert.strictEqual(rounds[1].charades, true);
    assert.strictEqual(rounds[1].questions[0].tag, 'Movies');
    assert.deepStrictEqual(rounds[2].questions[0].media, { type: 'audio', name: '', ids: ['dQw4w9WgXcQ'], start: 20 });
    assert.strictEqual(rounds[2].questions[0].points, 3);
  },
};

let n = 0;
for (const [name, t] of Object.entries(tests)) { try { t(); n++; } catch (e) { console.error('FAIL:', name, '\n', e.message); process.exitCode = 1; } }
if (!process.exitCode) console.log(`${n} checks passed`);
```

- [ ] **Step 2: Run them to verify they fail**

Run: `cd trivia-night && node test_game.js`
Expected: `Error: Cannot find module './game.js'`

- [ ] **Step 3: Write `game.js`**

Create `trivia-night/game.js`:

```js
// Shared by the host screen (index.html) and the editor (editor.html): turns a saved game (games/<id>.json) into rounds.
const TIERS = { Easy: 3, Medium: 6, Hard: 9 };
const FIXED_PART = { closest: 'Winner (closest without going over)', act: 'Guessed it' };

// A question's own points win; otherwise the category rule decides (i = 0-based position in the category)
function pointsFor(cat, q, i) {
  if (q.points != null && q.points !== '') return +q.points;
  const r = cat.points || {};
  return r.rule === 'ascending' ? i + 1 : r.rule === 'tiers' ? TIERS[q.tier] || 0 : +r.value || 0;
}

function scoringText(cat) {
  const r = cat.points || {}, n = (cat.questions || []).length, v = +r.value || 0;
  const rule = r.rule === 'ascending' ? `Question 1 = 1 point … question ${n} = ${n} points`
    : r.rule === 'tiers' ? 'Easy 3 · Medium 6 · Hard 9 points'
    : `${v} point${v === 1 ? '' : 's'} per question`;
  return cat.kind === 'closest' ? 'Closest WITHOUT going over wins · ' + rule : rule;
}

// Accepts youtu.be/ID, watch?v=ID, shorts/ID, embed/ID or a bare id; null if it isn't one
function youtubeId(text) {
  const s = String(text || '').trim();
  if (/^[\w-]{11}$/.test(s)) return s;
  const m = s.match(/(?:youtu\.be\/|[?&]v=|\/shorts\/|\/embed\/)([\w-]{11})/);
  return m ? m[1] : null;
}

// Included categories become the rounds index.html plays (same shape the old questions.js produced)
function gameToRounds(game) {
  return (game.categories || []).filter(c => c.included !== false).map(c => ({
    title: c.title, emoji: c.emoji || '❓', blurb: c.blurb || '', scoring: scoringText(c),
    ...(c.kind === 'act' ? { charades: true, revealLabel: 'Show prompt (actor only!)' } : {}),
    questions: c.questions.map((q, i) => ({
      q: q.q, points: pointsFor(c, q, i),
      ...(c.points.rule === 'tiers' && q.tier ? { tier: q.tier } : {}),
      ...(q.tag ? { tag: q.tag } : {}),
      ...(q.note ? { note: q.note } : {}),
      ...(c.kind === 'closest' ? { mode: 'one' } : {}),
      parts: q.parts.map(p => ({ label: p.label, answer: p.answer || '' })),
      ...(q.media ? { media: { type: q.media.type, name: q.media.file || '',
        ...((q.media.youtube || []).length ? { ids: q.media.youtube, start: q.media.start || 0 } : {}) } } : {}),
    })),
  }));
}

if (typeof module !== 'undefined') module.exports = { TIERS, FIXED_PART, pointsFor, scoringText, youtubeId, gameToRounds };
```

- [ ] **Step 4: Run them to verify they pass**

Run: `cd trivia-night && node test_game.js`
Expected: `4 checks passed`

- [ ] **Step 5: Commit**

```bash
cd trivia-night && git add game.js test_game.js && git commit -m "Add shared game logic: points, scoring text, YouTube links, rounds"
```

---

### Task 4: Convert today's game

**Files:**
- Create (temporarily, not committed): `trivia-night/convert.js`
- Create: `trivia-night/games/2000s-trivia-night.json`

**Interfaces:**
- Consumes: `pointsFor`, `gameToRounds` (Task 3); `check_game` (Task 1).
- Produces: the saved game that Task 5 loads by default.

- [ ] **Step 1: Write the converter**

Create `trivia-night/convert.js`:

```js
// One-time: turn questions.js + clips.js into games/2000s-trivia-night.json, then prove nothing changed.
// Run: node convert.js   (delete this file, questions.js and clips.js once it prints OK)
const vm = require('vm'), fs = require('fs'), assert = require('assert');
const { pointsFor, gameToRounds } = require('./game.js');

const ROUNDS = vm.runInNewContext(fs.readFileSync('questions.js', 'utf8') + '\n' + fs.readFileSync('clips.js', 'utf8') + '\n;ROUNDS');

const kindOf = R => R.charades ? 'act' : R.questions.every(q => q.mode === 'one') ? 'closest' : 'questions';
const rulesOf = R => R.charades ? { rule: 'same', value: R.questions[0].points } : R.questions.some(q => q.tier) ? { rule: 'tiers' } : { rule: 'ascending' };

const game = {
  title: '2000s Trivia Night',
  categories: ROUNDS.map(R => {
    const cat = { title: R.title, emoji: R.emoji, blurb: R.blurb, kind: kindOf(R), included: true, points: rulesOf(R), questions: [] };
    cat.questions = R.questions.map((Q, i) => {
      const m = Q.media;
      if (m && m.yt && !(m.ids || []).length) throw new Error('Clip only has a YouTube search, no video id: ' + m.name);
      const q = {
        q: Q.q, ...(Q.tier ? { tier: Q.tier } : {}), ...(Q.tag ? { tag: Q.tag } : {}), ...(Q.note ? { note: Q.note } : {}),
        parts: Q.parts.map(p => ({ label: p.label, answer: String(p.answer) })),
        ...(m ? { media: { type: m.type, youtube: m.ids || [], start: m.start || 0, file: m.name } } : {}),
      };
      if (pointsFor(cat, q, i) !== Q.points) q.points = Q.points; // keep any question that doesn't follow its round's rule
      return q;
    });
    return cat;
  }),
};

// Prove the new file plays exactly like the old one (the scoring line is now generated, so it's left out)
const pick = (o, keys) => Object.fromEntries(keys.filter(k => o[k] !== undefined).map(k => [k, o[k]]));
const QK = ['q', 'points', 'tier', 'tag', 'note', 'mode'], MK = ['type', 'name', 'ids', 'start'];
const shape = rounds => rounds.map(R => ({
  ...pick(R, ['title', 'emoji', 'blurb', 'charades', 'revealLabel']),
  questions: R.questions.map(Q => ({ ...pick(Q, QK), parts: Q.parts.map(p => ({ label: p.label, answer: String(p.answer) })), media: Q.media && pick(Q.media, MK) })),
}));
assert.deepStrictEqual(shape(gameToRounds(game)), shape(ROUNDS));

fs.mkdirSync('games', { recursive: true });
fs.writeFileSync('games/2000s-trivia-night.json', JSON.stringify(game, null, 1));
console.log(`OK: ${game.categories.length} categories, ${game.categories.reduce((n, c) => n + c.questions.length, 0)} questions written to games/2000s-trivia-night.json`);
```

- [ ] **Step 2: Run it**

Run: `cd trivia-night && node convert.js`
Expected: `OK: 7 categories, 84 questions written to games/2000s-trivia-night.json`. If the assertion fails, the diff names the field that differs: fix the converter, not the check.

- [ ] **Step 3: Check that the server accepts it**

Run: `cd trivia-night && python3 -c "import json; from server import check_game; check_game(json.load(open('games/2000s-trivia-night.json'))); print('valid')"`
Expected: `valid`

- [ ] **Step 4: Commit the game file (not the converter)**

```bash
cd trivia-night && git add games/2000s-trivia-night.json && git commit -m "Convert the 2000s night into a saved game"
```

---

### Task 5: Host screen plays the picked game

**Files:**
- Modify: `trivia-night/index.html` (10 edits, applied by the script below)
- Delete: `trivia-night/questions.js`, `trivia-night/clips.js`, `trivia-night/convert.js`

**Interfaces:**
- Consumes: `GET /api/games`, `GET /api/game?id=` (Task 2); `gameToRounds` (Task 3).
- Produces: `S.game` (the picked game id, kept in the host's saved state), globals `ROUNDS`, `STEPS`, `GAMES`, and functions `loadGame()` and `buildSteps()`.

- [ ] **Step 1: Apply the edits**

Save this as `/tmp/index_edits.py` (outside the repo) and run `python3 /tmp/index_edits.py trivia-night/index.html`. Each edit must match exactly once, or the script stops without writing anything:

```python
EDITS = [
# 1. load the shared game logic instead of the old question files
("""<script src="questions.js"></script>
<script src="clips.js"></script>
""", """<script src="game.js"></script>
"""),

# 2. rounds and steps come from the picked saved game
("""const STEPS = [{ t: 'setup' }];
ROUNDS.forEach((r, ri) => { STEPS.push({ t: 'intro', r: ri }); r.questions.forEach((_, qi) => STEPS.push({ t: 'q', r: ri, q: qi })); });
STEPS.push({ t: 'tb' }, { t: 'final' });
""", """// ROUNDS and STEPS come from the picked saved game (games/<id>.json through the server); see loadGame()
let ROUNDS = [], STEPS = [], GAMES = [];
function buildSteps() {
  STEPS = [{ t: 'setup' }];
  ROUNDS.forEach((r, ri) => { STEPS.push({ t: 'intro', r: ri }); r.questions.forEach((_, qi) => STEPS.push({ t: 'q', r: ri, q: qi })); });
  STEPS.push({ t: 'tb' }, { t: 'final' });
  if (S.step >= STEPS.length) S.step = 0;
}
async function loadGame() {
  try {
    GAMES = (await (await fetch('/api/games', { cache: 'no-store' })).json()).filter(g => !g.broken);
    if (!GAMES.some(g => g.id === S.game)) S.game = GAMES[0] && GAMES[0].id; // first run, or the picked game was deleted
    const g = S.game ? await (await fetch('/api/game?id=' + encodeURIComponent(S.game), { cache: 'no-store' })).json() : {};
    ROUNDS = g.categories ? gameToRounds(g) : [];
    document.title = g.title || 'Trivia Night';
    document.querySelector('header h1').textContent = `✨ ${document.title} ✨`;
  } catch { GAMES = []; ROUNDS = []; } // no server (page opened as a file)
  buildSteps();
}
"""),

# 3. reset keeps the picked game
("""  S = { teams: [], res: {}, step: 0, tb: { q: '', a: '', winner: null } };
  buildBoard(); render();""", """  S = { teams: [], res: {}, step: 0, tb: { q: '', a: '', winner: null }, game: S.game };
  buildBoard(); render();"""),

# 4. uploaded files keep their own extension; older media names still try mp3/m4a/...
("""  const ex = EXTS[m.type]; let i = 0, done = false;""",
 """  const ex = /\\.[a-z0-9]{2,4}$/i.test(m.name) ? [''] : EXTS[m.type]; let i = 0, done = false;"""),
("""  const next = () => { if (done) return; if (i < ex.length) el.src = `media/${m.name}.${ex[i++]}`; else fail(); };""",
 """  const next = () => { if (done) return; if (i < ex.length) { const e = ex[i++]; el.src = `media/${m.name}${e && '.' + e}`; } else fail(); };"""),

# 5. media with only a YouTube link (or nothing set) skip the file lookup
("""    : h('div', { class: 'missing' }, `📁 media missing: media/${m.name}.(${EXTS[m.type].join('/')})`));
  loadMedia(m, el => {""", """    : h('div', { class: 'missing' }, m.name ? `📁 media missing: media/${m.name}.(${EXTS[m.type].join('/')})` : '📁 No song, video or picture set for this question (✏️ Edit games)'));
  if (!m.name) { fallback(); return box; }
  loadMedia(m, el => {"""),

# 6. setup screen: game picker, edit link, and "Let's go" needs a playable game
("""  const go = () => {
    const fresh = !S.teams.length; // a new game: clear whatever an earlier run left on the server first
    S.teams = inputs.map((x, i) => x.value.trim() || 'Team ' + (i + 1));
    S.mode = mode.value; S.timer = Math.min(600, Math.max(10, Math.round(+secs.value) || 60));
    (fresh ? post('/api/reset', {}) : Promise.resolve()).then(pushSetup);
    buildBoard(); S.step = S.last || 1; render();
  };""", """  const pick = h('select', { onchange: () => {
    if (Object.keys(S.res).length && !confirm('Changing the game resets the scores. Continue?')) { pick.value = S.game; return; }
    S.game = pick.value; S.res = {}; S.tb = { q: '', a: '', winner: null }; S.last = 0; save();
    loadGame().then(render);
  } }, GAMES.map(g => h('option', { value: g.id, selected: g.id === S.game }, `${g.title} (${g.questions} questions)`)));
  const go = () => loadGame().then(() => { // picks up edits made in ✏️ Edit games since the page loaded
    if (!ROUNDS.length) return render();
    const fresh = !S.teams.length; // a new game: clear whatever an earlier run left on the server first
    S.teams = inputs.map((x, i) => x.value.trim() || 'Team ' + (i + 1));
    S.mode = mode.value; S.timer = Math.min(600, Math.max(10, Math.round(+secs.value) || 60));
    (fresh ? post('/api/reset', {}) : Promise.resolve()).then(pushSetup);
    buildBoard(); S.step = Math.min(S.last || 1, STEPS.length - 1); render();
  });"""),
("""    h('h2', {}, '🎤 Host setup'),
""", """    h('h2', {}, '🎤 Host setup'),
    h('div', { class: 'row' }, h('label', {}, 'Game ', pick), h('a', { class: 'btn ghost', href: 'editor.html' + (S.game ? '?id=' + encodeURIComponent(S.game) : '') }, '✏️ Edit games'),
      !ROUNDS.length && h('span', { class: 'note' }, GAMES.length ? 'Switch on at least one category in this game.' : 'No games found. Start the night with start.command, then make a game in ✏️ Edit games.')),
"""),
("""      h('button', { class: 'btn pink', onclick: go }, S.teams.length ? 'Save & continue →' : "Let's go →"),""",
 """      h('button', { class: 'btn pink', onclick: go, disabled: !ROUNDS.length }, S.teams.length ? 'Save & continue →' : "Let's go →"),"""),

# 7. start once the game has loaded
("""if (S.teams.length) { buildBoard(); pushSetup(); }
render();
livePoll(); setInterval(livePoll, 1000);""", """loadGame().then(() => {
  if (S.teams.length) { buildBoard(); pushSetup(); }
  render();
  livePoll(); setInterval(livePoll, 1000);
});"""),
]

if __name__ == '__main__':
    import sys
    path = sys.argv[1]
    s = open(path).read()
    for old, new in EDITS:
        assert s.count(old) == 1, 'not found exactly once:\n' + old
        s = s.replace(old, new)
    open(path, 'w').write(s)
    print(f'{len(EDITS)} edits applied')
```

Expected: `10 edits applied`.

- [ ] **Step 2: Remove the old question files**

```bash
cd trivia-night && git rm -q questions.js clips.js && rm convert.js
```

- [ ] **Step 3: Check that the script parses**

Run: `cd trivia-night && node -e "const s=require('fs').readFileSync('index.html','utf8'); new Function(s.slice(s.lastIndexOf('<script>')+8, s.lastIndexOf('</script>'))); console.log('parses')"`
Expected: `parses`

- [ ] **Step 4: Check it in the browser pane**

Start the `trivia` preview. Verify each of these:
1. **Old saved state:** before reloading, the host tab still has its old browser storage (teams and scores, no `S.game`). After a reload it shows the 2000s game, `S.game === '2000s-trivia-night'`, and the same scores.
2. **Fresh start:** after `localStorage.clear()` and a reload, the setup screen shows "Game: 2000s Trivia Night (84 questions)" and ✏️ Edit games, and the header reads "✨ 2000s Trivia Night ✨".
3. Step through the Music intro, one song (YouTube black screen), a Price Is Right picture (`media/price/…` file, if present), and a Charades question (tag shown, "Show prompt (actor only!)").
4. `read_console_messages` shows no uncaught errors.

- [ ] **Step 5: Commit**

```bash
cd trivia-night && git add index.html && git commit -m "Host screen plays the picked saved game"
```

---

### Task 6: Editor page

**Files:**
- Create: `trivia-night/editor.html`

**Interfaces:**
- Consumes: `GET /api/games`, `GET /api/game?id=`, `POST /api/game`, `POST /api/game/delete`, `POST /api/upload?name=` (Task 2); `TIERS`, `FIXED_PART`, `pointsFor`, `youtubeId` (Task 3).

- [ ] **Step 1: Create `trivia-night/editor.html`**

```html
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Trivia Night · Edit games</title>
<style>
:root{--line:#ffffff33;--card:#ffffff14;--txt:#fff;--dim:#c8c2e8;--pink:#ff4fa3;--cyan:#29d3ff;--gold:#ffd23f;--red:#ff6b6b}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;padding:0 20px 80px;color:var(--txt);font:16px/1.35 "Trebuchet MS",system-ui,sans-serif;background:linear-gradient(135deg,#1b0a45,#08224f);background-attachment:fixed}
header{position:sticky;top:0;z-index:5;display:flex;gap:10px;align-items:center;flex-wrap:wrap;padding:12px 0;background:#140a3aee;backdrop-filter:blur(6px);border-bottom:1px solid var(--line)}
h1{margin:0;font-size:22px;background:linear-gradient(90deg,var(--pink),var(--cyan));-webkit-background-clip:text;background-clip:text;color:transparent}
.card{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:16px 18px;margin-top:16px}
.card.off{opacity:.55}
.row{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.sp{flex:1}
.grow{flex:1;min-width:180px}
input,select{font:inherit;padding:8px 10px;border-radius:10px;border:1px solid var(--line);background:#00000040;color:#fff}
input[type=checkbox]{width:20px;height:20px}
.btn{font:inherit;font-weight:800;cursor:pointer;border:0;border-radius:12px;padding:8px 14px;color:#1b0a45;background:var(--cyan);text-decoration:none;display:inline-block}
.btn.pink{background:var(--pink)}
.btn.ghost{background:#ffffff1f;color:#fff;border:1px solid var(--line)}
.btn.mini{padding:4px 10px}
.btn:disabled{opacity:.4;cursor:not-allowed}
.q{border-top:1px solid var(--line);padding:12px 0;display:grid;gap:8px}
.num{color:var(--gold);font-weight:900;min-width:28px}
.lbl{color:var(--dim);font-weight:700;width:200px}
.note{color:var(--dim);font-size:14px}
.err{color:var(--red);font-weight:700}
.dirty{color:var(--gold);font-weight:700}
.yt{width:320px;max-width:100%;aspect-ratio:16/9;border:0;border-radius:10px}
</style>
</head>
<body>
<header>
  <h1>✏️ Edit games</h1>
  <select id="pick" title="Saved games"></select>
  <button class="btn ghost" id="new">+ New game</button>
  <button class="btn ghost" id="dup">Duplicate</button>
  <button class="btn ghost" id="del">Delete</button>
  <span class="sp"></span>
  <span class="dirty" id="dirty"></span>
  <button class="btn pink" id="save">💾 Save</button>
  <a class="btn ghost" href="/">◀ Back to the game</a>
</header>
<div id="msg" class="err"></div>
<main id="main"></main>
<script src="game.js"></script>
<script>
const $ = id => document.getElementById(id);
const h = (tag, props = {}, ...kids) => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k === 'class') e.className = v;
    else if (k === 'style') e.style.cssText = v;
    else if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else e[k] = v;
  }
  e.append(...kids.flat().filter(x => x != null && x !== false));
  return e;
};
const KINDS = { questions: 'Questions', closest: 'Closest number', act: 'Act it out' };
const RULES = { same: 'Same for every question', ascending: 'Question 1 = 1 … question N = N', tiers: 'Easy 3 · Medium 6 · Hard 9' };
const MEDIA = { '': 'No media', audio: 'Song (black screen)', video: 'Video clip', image: 'Picture' };
const MAX_UPLOAD = 200 * 1024 * 1024;
let games = [], gid = null, G = null, saved = 'null'; // G = the game being edited; saved = it as last saved

const blankCat = () => ({ title: 'New category', emoji: '❓', blurb: '', kind: 'questions', included: true, points: { rule: 'same', value: 1 }, questions: [] });
const blankQ = c => ({ q: c.kind === 'act' ? 'Act it out!' : '', ...(c.points.rule === 'tiers' ? { tier: 'Easy' } : {}), parts: [{ label: FIXED_PART[c.kind] || 'Answer', answer: '' }] });

async function api(path, body) {
  const r = await fetch(path, body === undefined ? { cache: 'no-store' } : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(d.error || 'Something went wrong');
  return d;
}
const flash = t => { $('msg').textContent = t; };
const dirty = () => JSON.stringify(G) !== saved;
const mark = () => { $('dirty').textContent = dirty() ? 'Unsaved changes' : ''; };
const leaveOk = () => !dirty() || confirm('You have unsaved changes. Throw them away?');
addEventListener('beforeunload', e => { if (dirty()) { e.preventDefault(); e.returnValue = ''; } });

// text box bound to obj[key]; typing updates the game without redrawing (so focus stays put)
const field = (obj, key, props = {}) => h('input', { value: obj[key] ?? '', ...props, oninput: e => { obj[key] = e.target.value; mark(); } });
const moveIn = (arr, i, d) => { const j = i + d; if (j < 0 || j >= arr.length) return; [arr[i], arr[j]] = [arr[j], arr[i]]; draw(); };
const dropFrom = (arr, i, what) => { if (confirm(`Delete this ${what}?`)) { arr.splice(i, 1); draw(); } };
const tools = (arr, i, what) => [
  h('button', { class: 'btn ghost mini', title: 'Move up', onclick: () => moveIn(arr, i, -1) }, '↑'),
  h('button', { class: 'btn ghost mini', title: 'Move down', onclick: () => moveIn(arr, i, 1) }, '↓'),
  h('button', { class: 'btn ghost mini', title: 'Delete', onclick: () => dropFrom(arr, i, what) }, '✕')];

async function refreshList(select) {
  games = await api('/api/games');
  $('pick').replaceChildren(h('option', { value: '', disabled: true, selected: !select }, G && !gid ? 'New game (not saved yet)' : 'Choose a game'),
    ...games.map(g => h('option', { value: g.id, disabled: !!g.broken, selected: g.id === select }, g.title)));
}
async function open(id) {
  flash('');
  try { G = await api('/api/game?id=' + encodeURIComponent(id)); gid = id; $('pick').value = id; }
  catch (e) { G = null; gid = null; flash(e.message); }
  saved = JSON.stringify(G);
  draw();
}

function draw() {
  mark();
  $('dup').disabled = $('del').disabled = !G;
  $('save').disabled = !G;
  if (!G) return $('main').replaceChildren(h('div', { class: 'card' }, games.length ? 'Pick a game above, or press + New game.' : 'No games yet. Press + New game.'));
  $('main').replaceChildren(
    h('div', { class: 'card row' }, h('b', {}, 'Game title'), field(G, 'title', { class: 'grow', maxLength: 80 })),
    ...G.categories.map(catCard),
    h('button', { class: 'btn', style: 'margin-top:16px', onclick: () => { G.categories.push(blankCat()); draw(); } }, '+ Category'));
}

function catCard(c, ci) {
  const setKind = k => {
    c.kind = k;
    if (FIXED_PART[k]) c.questions.forEach(q => { q.parts = [{ label: FIXED_PART[k], answer: q.parts[0] ? q.parts[0].answer : '' }]; });
    if (k === 'act') c.questions.forEach(q => { delete q.media; });
    draw();
  };
  const setRule = r => { c.points.rule = r; if (r === 'tiers') c.questions.forEach(q => { q.tier = q.tier || 'Easy'; }); draw(); };
  return h('div', { class: 'card' + (c.included === false ? ' off' : '') },
    h('div', { class: 'row' },
      field(c, 'emoji', { style: 'width:64px;text-align:center', maxLength: 4, title: 'Emoji' }),
      field(c, 'title', { class: 'grow', placeholder: 'Category title' }),
      h('label', { class: 'row' }, h('input', { type: 'checkbox', checked: c.included !== false, onchange: e => { c.included = e.target.checked; draw(); } }), "In tonight's game"),
      tools(G.categories, ci, 'category and all its questions')),
    field(c, 'blurb', { style: 'width:100%;margin-top:8px', placeholder: 'Instructions shown on the round intro' }),
    h('div', { class: 'row', style: 'margin-top:8px' },
      h('label', {}, 'Type ', h('select', { onchange: e => setKind(e.target.value) }, Object.entries(KINDS).map(([k, l]) => h('option', { value: k, selected: c.kind === k }, l)))),
      h('label', {}, 'Points ', h('select', { onchange: e => setRule(e.target.value) }, Object.entries(RULES).map(([k, l]) => h('option', { value: k, selected: c.points.rule === k }, l)))),
      c.points.rule === 'same' && h('label', {}, 'each ', h('input', { type: 'number', min: 0, style: 'width:80px', value: c.points.value ?? 1, oninput: e => { c.points.value = +e.target.value || 0; mark(); } })),
      h('span', { class: 'note' }, c.kind === 'act' ? 'No phone answers: one player acts, their team guesses.' : c.kind === 'closest' ? 'One number answer; closest without going over wins.' : '')),
    c.questions.map((q, qi) => qRow(c, q, qi)),
    h('button', { class: 'btn ghost', style: 'margin-top:8px', onclick: () => { c.questions.push(blankQ(c)); draw(); } }, '+ Question'));
}

function qRow(c, q, qi) {
  const fixed = !!FIXED_PART[c.kind];
  return h('div', { class: 'q' },
    h('div', { class: 'row' }, h('span', { class: 'num' }, qi + 1 + '.'),
      field(q, 'q', { class: 'grow', placeholder: 'Question' }),
      c.points.rule === 'tiers' && h('select', { title: 'Difficulty', onchange: e => { q.tier = e.target.value; mark(); } }, Object.keys(TIERS).map(t => h('option', { selected: q.tier === t }, t))),
      h('input', { type: 'number', min: 0, style: 'width:100px', title: 'Points (leave blank to use the category rule)', placeholder: pointsFor(c, { ...q, points: null }, qi) + ' pts', value: q.points ?? '',
        oninput: e => { if (e.target.value === '') delete q.points; else q.points = +e.target.value; mark(); } }),
      tools(c.questions, qi, 'question')),
    c.kind === 'act' && field(q, 'tag', { placeholder: 'Clue type everyone sees, e.g. Movies' }),
    q.parts.map((p, pi) => h('div', { class: 'row' },
      fixed ? h('span', { class: 'lbl' }, p.label) : h('input', { value: p.label, placeholder: 'Label, e.g. Artist', style: 'width:200px', oninput: e => { p.label = e.target.value; mark(); } }),
      field(p, 'answer', { class: 'grow', placeholder: c.kind === 'act' ? 'What the actor acts out' : c.kind === 'closest' ? 'The right number, e.g. €2.70' : 'Answer' }),
      !fixed && q.parts.length > 1 && h('button', { class: 'btn ghost mini', title: 'Remove this answer', onclick: () => { q.parts.splice(pi, 1); draw(); } }, '✕'))),
    !fixed && h('div', {}, h('button', { class: 'btn ghost mini', onclick: () => { q.parts.push({ label: '', answer: '' }); draw(); } }, '+ Answer part')),
    c.kind !== 'act' && mediaRow(q),
    field(q, 'note', { placeholder: 'Note shown after the reveal (optional)' }));
}

function mediaRow(q) {
  const m = q.media, msg = h('span', { class: 'err' });
  const setType = t => { if (!t) delete q.media; else q.media = { youtube: [], start: 0, ...q.media, type: t }; draw(); };
  const kids = [h('select', { title: 'Media', onchange: e => setType(e.target.value) }, Object.entries(MEDIA).map(([v, l]) => h('option', { value: v, selected: (m ? m.type : '') === v }, l)))];
  if (m) {
    if (m.type !== 'image') kids.push(
      h('input', { class: 'grow', placeholder: 'YouTube link (add more, separated by spaces, as backups)', value: (m.youtube || []).join(' '), onchange: e => {
        const ids = e.target.value.split(/\s+/).filter(Boolean).map(youtubeId);
        if (ids.includes(null)) return void (msg.textContent = "That isn't a YouTube link");
        msg.textContent = ''; m.youtube = ids; e.target.value = ids.join(' '); mark();
      } }),
      h('label', {}, 'start at ', h('input', { type: 'number', min: 0, style: 'width:80px', value: m.start || 0, oninput: e => { m.start = Math.max(0, +e.target.value || 0); mark(); } }), ' s'),
      h('button', { class: 'btn ghost mini', onclick: e => preview(m, e.currentTarget) }, '▶ Preview'));
    const file = h('input', { type: 'file', accept: m.type + '/*', style: 'display:none', onchange: e => upload(e.target.files[0], m, msg) });
    kids.push(file, h('button', { class: 'btn ghost mini', onclick: () => file.click() }, '⬆ Upload file'),
      m.file && h('span', { class: 'note' }, '📁 ' + m.file + ' ', h('button', { class: 'btn ghost mini', title: 'Stop using this file', onclick: () => { delete m.file; draw(); } }, '✕')));
  }
  return h('div', { class: 'row' }, kids, msg);
}

function preview(m, btn) {
  const old = btn.parentElement.querySelector('iframe');
  if (old) return old.remove();
  if (!(m.youtube || []).length) return;
  const s = m.start || 0;
  btn.after(h('iframe', { class: 'yt', allow: 'autoplay', src: `https://www.youtube.com/embed/${m.youtube[0]}?start=${s}&end=${s + 30}&autoplay=1` }));
}

async function upload(f, m, msg) {
  if (!f) return;
  if (f.size > MAX_UPLOAD) return void (msg.textContent = 'That file is too big (over 200 MB)');
  msg.textContent = 'Uploading…';
  try {
    const r = await fetch('/api/upload?name=' + encodeURIComponent(f.name), { method: 'POST', body: f });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(d.error || 'Upload failed');
    m.file = d.file; draw();
  } catch (e) { msg.textContent = e.message; }
}

$('pick').onchange = () => { if (!leaveOk()) { $('pick').value = gid || ''; return; } open($('pick').value); };
$('new').onclick = () => { if (!leaveOk()) return; G = { title: 'New game', categories: [blankCat()] }; gid = null; saved = 'null'; refreshList(null); draw(); };
$('dup').onclick = () => { G = JSON.parse(JSON.stringify(G)); G.title = (G.title + ' (copy)').slice(0, 80); gid = null; saved = 'null'; refreshList(null); draw(); };
$('del').onclick = async () => {
  if (!confirm(`Delete "${G.title}"? This can't be undone.`)) return;
  try { if (gid) await api('/api/game/delete', { id: gid }); } catch (e) { return flash(e.message); }
  G = null; gid = null; saved = 'null'; await refreshList(null); draw();
};
$('save').onclick = async () => {
  try {
    gid = (await api('/api/game', { ...(gid ? { id: gid } : {}), game: G })).id;
    saved = JSON.stringify(G); flash(''); await refreshList(gid); mark();
  } catch (e) { flash(e.message); }
};

refreshList(null).then(() => {
  const want = new URLSearchParams(location.search).get('id'), first = games.find(g => !g.broken);
  if (games.some(g => g.id === want)) open(want); else if (first) open(first.id); else draw();
}).catch(e => flash(e.message));
</script>
</body>
</html>
```

- [ ] **Step 2: Check that the script parses**

Run: `cd trivia-night && node -e "const s=require('fs').readFileSync('editor.html','utf8'); new Function(s.slice(s.lastIndexOf('<script>')+8, s.lastIndexOf('</script>'))); console.log('parses')"`
Expected: `parses`

- [ ] **Step 3: Check it in the browser pane**

With the `trivia` preview running, open `http://localhost:8765/editor.html` and verify each of these:
1. The picker shows "2000s Trivia Night" with all 7 categories. Music question 1 shows Song / Artist / Year, "Easy", the "3 pts" placeholder, and its YouTube ids and start second.
2. **Typing:** type a sentence into a question's text box. Focus and text stay, "Unsaved changes" appears, and the page doesn't redraw.
3. **+ New game:** rename it "Editor Check", add a question with the answer parts Song / Artist, and paste `https://youtu.be/dQw4w9WgXcQ?t=3` as a song. The box then shows `dQw4w9WgXcQ`. Paste `hello` and get "That isn't a YouTube link".
4. Upload a small picture to a second question (picture type): "📁 uploads/…" appears.
5. Save: the id `editor-check` is shown in the picker, and "Unsaved changes" clears. A reload keeps everything.
6. Duplicate gives "Editor Check (copy)", unsaved. Save it, then Delete it (after confirming).
7. Switch a 2000s category off. The card dims. Don't save, switch games, and get the "Throw them away?" prompt.
8. `read_console_messages` shows no uncaught errors.

Afterwards, delete `games/editor-check.json` and the test upload.

- [ ] **Step 4: Commit**

```bash
cd trivia-night && git add editor.html && git commit -m "Add the game editor page"
```

---

### Task 7: End-to-end check

**Files:** none changed unless a check fails (then fix it in the file at fault and re-run).

- [ ] **Step 1: Run both test suites**

Run: `cd trivia-night && python3 test_server.py && node test_game.js`
Expected: `30 checks passed` then `4 checks passed`

- [ ] **Step 2: Build and play a game from scratch**

In the editor, make "Movie Night" with three categories:
- "Films": questions, same 2 points, one question with a YouTube video.
- "Prices": closest number, ascending, one question with an uploaded picture.
- "Mime": act it out, same 5 points, with the tag "Movies".

Switch "Prices" off, then save. On the host, pick Movie Night. Expect: "Changing the game resets the scores" when scores exist, and only Films and Mime are played. With one phone tab joined, answer the Films question: it locks, and Reveal shows the answer. Mime shows "Answer out loud" on the phone.

- [ ] **Step 3: Phones can't reach the editor**

Open `http://<laptop ip>:8765/editor.html` in a phone tab. Expect a redirect to `play.html`.

- [ ] **Step 4: Broken game file**

Write `{ not json` to `games/broken.json`. The editor's picker shows "⚠ broken (can't be read)", greyed out. The host picker leaves it out, and nothing crashes. Delete the file afterwards.

- [ ] **Step 5: Clean up**

Pick the 2000s game again on the host, delete Movie Night in the editor, `rm -rf media/uploads`, and confirm with `git status` that nothing unexpected changed.
