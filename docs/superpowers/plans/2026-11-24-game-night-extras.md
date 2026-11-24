# Game Night Extras Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A TV screen for the audience, the Charades prompt on the actor's phone, phone results after Reveal, bulk paste and export of questions, a countdown that's hard to miss, saved results, and where-am-I on phones.

**Architecture:**
- **Pure logic in `game.js`** (Node-tested): `screenView` builds what the TV may see, and only adds answers after Reveal. `questionResults` is per-team outcomes. The sheet functions parse and export questions.
- **The host page publishes the view** over `BroadcastChannel` (instant, same laptop) and `POST /api/screen` (TV on Wi-Fi). The new `screen.html` renders it.
- **The server stores** the view, the Charades actor, and the results files. `team_view` serves each phone its role, result and standing.
- **Shared page code** (the `h()` helper, media players, `beep`, `fmt`) moves into `ui.js`.

**Tech Stack:** Python 3 standard library, vanilla HTML/CSS/JS; Node only for `test_game.js`.

**Spec:** `docs/superpowers/specs/2026-11-24-game-night-extras-design.md`

## Global Constraints

- No installs; the game must run with `python3 server.py` alone.
- The TV page (`/screen.html`, `GET /api/screen`) is open to any device and must never receive an answer, note, Charades prompt, locked answer, result or Daily Double outcome before the question is revealed.
- `POST /api/screen`, `POST /api/actor` and `POST /api/results` are laptop-only (`is_host`), like the other host endpoints.
- `results/` is kept out of git.
- Team colours stay in the same order everywhere (`ui.js`'s `COLORS`, `play.html`'s copy).
- Match the existing style: the `h()` helper and dense one-line JS; short Python functions.
- Branch: `game-night-extras`.

## Review Focus

- **Secrets reaching the TV before Reveal:** this covers the Charades prompt, answers, notes, phone answers and Daily Double outcomes, through either the view or `live`. Tests: `the TV gets no answers, notes, results or prompts before Reveal` and `the TV shows the Daily Double wager screen without the question` (Task 2); `test_the_tv_gets_the_view_and_live_status_but_no_answers` and `test_only_the_actor_sees_the_charades_prompt` (Task 1).
- **Two view posts arriving out of order:** the server and the TV must keep the newest. This was found during drafting: a phone showed a stale result. Test: `test_an_older_tv_view_arriving_late_is_ignored` (Task 1); the TV compares `seq`.
- **Browser autoplay rules on the TV:** nothing plays before the "▶ Start TV screen" click, and a Play pressed before the click starts right after it. Check: Task 3, step 4.
- **Hold-to-see on touch phones:** a long press must not open the context menu or select text, and lifting the finger hides the prompt. The CSS uses `touch-action:none` and `user-select:none`, `contextmenu` is prevented, and `pointerup`, `pointerleave` and `pointercancel` all hide it. Check: Task 4, step 3.
- **Real spreadsheet text:** this means Excel's CRLF line endings, Sheets' quoted cells containing tabs or line breaks, doubled quotes, and blank trailing rows. Tests: `sheets from Google Sheets, Excel or CSV are read into rows` and `an exported game pastes back as the same questions` (Task 2).

## Spec deviations

- The paste and export columns gain `Media` (song / video / picture; default is the category's most common media type, else video) and `File` (an uploaded or local media name), so media survive an export and paste-back.
- The `POST /api/results` body is `{game, file?, results}`. The server names the file on the first save and returns it, and later saves pass `file` to overwrite it.
- `POST /api/screen` ignores a view whose `seq` is older than the stored one (found during drafting).
- After Reveal, the TV hides the countdown and team chips and shrinks the media, so the answers fit on screen.
- On a Charades question with a TV connected, the host's reveal button reads "👁 Reveal the prompt to everyone".
- `questionResults(Q, res, teams)` is shared by the TV view and the saved results.

---

### Task 1: Server: TV view, Charades actor, phone results, saved results

**Files:**
- Modify: `trivia-night/server.py`, `trivia-night/.gitignore`
- Test: `trivia-night/test_server.py`

**Interfaces:**
- Produces:
  - `set_view(S, d, now)` handles `POST /api/screen {view}`: laptop-only, at most 200 KB, keeps the newest `seq`.
  - `screen_view(S, d, now)` handles `GET /api/screen` for anyone: `{now, view, live, join}`, where `live = {deadline, voteDeadline, phase, teams: [{n, locked: bool}]}`. It also records `screenSeen`.
  - `set_actor(S, d, now)` handles `POST /api/actor {key, player, prompt}` (laptop-only). `{player: null}` clears it.
  - `save_results(d, folder)` handles `POST /api/results {game, file?, results}` (laptop-only) and returns `{file}`.
- Changes:
  - `fresh()` gains `view`, `actor` and `screenSeen`.
  - `set_question` stores `label`.
  - `team_view` adds `q.role` (`actor` with the prompt, `guessing` or `watching`), `q.result` (this team's entry from `view.result` for the current key) and `standing`.
  - `host_view` adds `screenSeen` and `actor: {key, player}` (no prompt).

- [ ] **Step 1: Write the failing tests**

Apply this patch to `trivia-night/test_server.py` (save it and run `git apply`, from `trivia-night/`):

```diff
diff --git a/test_server.py b/test_server.py
index 95776b7..1bebea0 100644
--- a/test_server.py
+++ b/test_server.py
@@ -1,6 +1,6 @@
 """Checks for the phone-answer rules in server.py. Run: python3 test_server.py"""
 import io, json, os, re, tempfile
-from server import MAX_UPLOAD, Nope, check_game, store_upload, delete_game, fresh, is_host, list_games, read_game, upload_name, write_game, handle, host_view, join, load, move, propose, save, set_question, setup, team_view, tick, timer, vote
+from server import MAX_UPLOAD, Nope, check_game, save_results, screen_view, set_actor, set_view, store_upload, delete_game, fresh, is_host, list_games, read_game, upload_name, write_game, handle, host_view, join, load, move, propose, save, set_question, setup, team_view, tick, timer, vote
 
 
 def game(mode='live', teams=('Red', 'Blue')):
@@ -379,6 +379,77 @@ def test_stepping_back_uses_the_question_position_not_its_id():
     assert S['current']['key'] == 'aa111111'
 
 
+
+# ---------- TV screen, Charades actor, phone results ----------
+def test_the_tv_gets_the_view_and_live_status_but_no_answers():
+    S = game(); a = add(S, 'Ann', 0)
+    handle(S, set_question, {'key': 'q1', 'q': 'Name the song', 'parts': ['Song']}, 0)
+    handle(S, set_view, {'view': {'step': 'q', 'question': {'key': 'q1', 'q': 'Name the song'}}}, 0)
+    start(S); say(S, a, 'Secret answer')
+    tv = handle(S, screen_view, {}, 5)
+    assert tv['view']['question']['key'] == 'q1' and tv['live']['deadline'] == 60
+    assert tv['live']['teams'] == [{'n': 1, 'locked': False}, {'n': 0, 'locked': False}]
+    assert 'Secret answer' not in str(tv) and a not in str(tv)
+    assert handle(S, host_view, {}, 6)['screenSeen'] == 5
+
+
+def test_the_tv_view_has_a_size_limit():
+    S = game()
+    assert nope(lambda: handle(S, set_view, {'view': {'x': 'y' * 300000}}, 0)) == 'The screen view is missing or too big'
+    assert nope(lambda: handle(S, set_view, {'view': 'not a dict'}, 0)) == 'The screen view is missing or too big'
+
+
+def test_an_older_tv_view_arriving_late_is_ignored():
+    S = game()
+    handle(S, set_view, {'view': {'seq': 2, 'step': 'q'}}, 0)
+    handle(S, set_view, {'view': {'seq': 1, 'step': 'intro'}}, 0)  # sent earlier, arrived later
+    assert S['view']['seq'] == 2
+    handle(S, set_view, {'view': {'seq': 3, 'step': 'final'}}, 0)
+    assert S['view']['step'] == 'final'
+
+
+def test_only_the_actor_sees_the_charades_prompt():
+    S = game(); a, b, c = add(S, 'Ann', 0), add(S, 'Bob', 0), add(S, 'Cy', 1)
+    handle(S, set_question, {'key': 'act1', 'q': 'Act it out!', 'parts': ['Guessed it'], 'oral': True}, 0)
+    handle(S, set_actor, {'key': 'act1', 'player': a, 'prompt': 'Shrek'}, 0)
+    view = lambda p: handle(S, team_view, {'player': p}, 1)
+    assert view(a)['q']['role'] == {'role': 'actor', 'prompt': 'Shrek'}
+    assert view(b)['q']['role'] == {'role': 'guessing', 'actor': 'Ann'}
+    assert view(c)['q']['role'] == {'role': 'watching', 'team': 'Red', 'actor': 'Ann'}
+    for v in (view(b), view(c), handle(S, host_view, {}, 1), handle(S, screen_view, {}, 1)):
+        assert 'Shrek' not in str(v)
+    handle(S, set_question, {'key': 'act2', 'q': 'Act it out!', 'parts': ['Guessed it'], 'oral': True}, 2)
+    assert 'role' not in view(a)['q']  # the next prompt needs its own actor
+    handle(S, set_actor, {'player': None}, 3)
+    assert S['actor'] is None
+
+
+def test_phones_get_their_own_result_standing_and_position():
+    S = game(); a, c = add(S, 'Ann', 0), add(S, 'Cy', 1)
+    handle(S, set_question, {'key': 'q1', 'q': 'Q', 'parts': ['Song', 'Artist'], 'label': 'Music · Question 4 of 12'}, 0)
+    handle(S, set_view, {'view': {'result': {'key': 'q1', 'teams': [{'points': 3, 'parts': [True, False]}, {'points': 0, 'parts': [False, False]}]},
+                                  'standings': [{'team': 0, 'name': 'Red', 'score': 31, 'rank': 1}, {'team': 1, 'name': 'Blue', 'score': 12, 'rank': 2}]}}, 0)
+    vc = handle(S, team_view, {'player': c}, 1)
+    assert vc['q']['label'] == 'Music · Question 4 of 12'
+    assert vc['q']['result'] == {'points': 0, 'parts': [False, False]} and vc['standing']['rank'] == 2
+    assert handle(S, team_view, {'player': a}, 1)['q']['result']['points'] == 3
+    handle(S, set_question, {'key': 'q2', 'q': 'Next', 'parts': ['Answer']}, 2)
+    assert 'result' not in handle(S, team_view, {'player': a}, 2)['q']  # results belong to their own question
+
+
+def test_results_are_saved_once_per_night():
+    folder = tempfile.mkdtemp()
+    name = save_results({'game': '2000s-trivia-night', 'results': {'teams': [1]}}, folder)['file']
+    assert re.fullmatch(r'\d{4}-\d{2}-\d{2}-\d{4}-2000s-trivia-night', name)
+    save_results({'file': name, 'results': {'teams': [2]}}, folder)  # reaching Final again overwrites the same file
+    assert os.listdir(folder) == [name + '.json']
+    with open(os.path.join(folder, name + '.json')) as f:
+        assert json.load(f) == {'teams': [2]}
+    assert nope(lambda: save_results({'game': '../x', 'results': {}}, folder)) == "That game name isn't allowed"
+    assert nope(lambda: save_results({'file': '../../server', 'results': {}}, folder)) == "That results file name isn't allowed"
+    assert nope(lambda: save_results({'game': 'g', 'results': 'x' * (3 * 1024 * 1024)}, folder)) == 'The results are too big to save (over 2 MB)'
+
+
 if __name__ == '__main__':
     tests = [f for n, f in sorted(globals().items()) if n.startswith('test_')]
     for f in tests:
```

- [ ] **Step 2: Run them to verify they fail**

Run: `cd trivia-night && python3 test_server.py`
Expected: `ImportError: cannot import name 'save_results' from 'server'`

- [ ] **Step 3: Write the server changes**

Apply this patch (it changes `server.py` and `.gitignore`):

```diff
diff --git a/.gitignore b/.gitignore
index 3ce015d..f7aabd8 100644
--- a/.gitignore
+++ b/.gitignore
@@ -1,2 +1,3 @@
 .DS_Store
 live.json
+results/
diff --git a/server.py b/server.py
index 57eda97..bd3d133 100644
--- a/server.py
+++ b/server.py
@@ -23,7 +23,8 @@ class Nope(Exception):
 
 
 def fresh():
-    return {'mode': 'live', 'timer': 60, 'teams': [], 'players': {}, 'current': None, 'times': {}, 'answers': {}}
+    return {'mode': 'live', 'timer': 60, 'teams': [], 'players': {}, 'current': None, 'times': {}, 'answers': {},
+            'view': None, 'actor': None, 'screenSeen': 0}
 
 
 # ---------- rules ----------
@@ -171,7 +172,7 @@ def set_question(S, d, now):
         return {}
     parts = d.get('parts') if isinstance(d.get('parts'), list) and d['parts'] else ['Answer']
     S['current'] = {'key': str(d['key']), 'pos': list(position(d)), 'q': str(d.get('q') or ''), 'parts': [str(x) for x in parts],
-                    'numeric': bool(d.get('numeric')), 'oral': bool(d.get('oral'))}
+                    'numeric': bool(d.get('numeric')), 'oral': bool(d.get('oral')), 'label': str(d.get('label') or '')[:80]}
     return {}
 
 
@@ -212,6 +213,28 @@ def move(S, d, now):
     return {}
 
 
+def set_actor(S, d, now):
+    """Host picks who acts out a Charades prompt: only that player's phone gets the prompt. No player clears it."""
+    if not d.get('player'):
+        S['actor'] = None
+        return {}
+    player(S, d)
+    S['actor'] = {'key': str(d.get('key') or ''), 'player': str(d['player']), 'prompt': str(d.get('prompt') or '')[:300]}
+    return {}
+
+
+def set_view(S, d, now):
+    """The host publishes what the TV shows (built by screenView in game.js, which leaves answers out until Reveal)."""
+    view = d.get('view')
+    if not isinstance(view, dict) or len(json.dumps(view)) > MAX_VIEW:
+        raise Nope('The screen view is missing or too big', 400)
+    old = S.get('view') or {}
+    if isinstance(view.get('seq'), (int, float)) and isinstance(old.get('seq'), (int, float)) and view['seq'] < old['seq']:
+        return {}  # two posts sent close together can arrive in either order: keep the newest
+    S['view'] = view
+    return {}
+
+
 def reset(S, d, now):
     S.clear()
     S.update(fresh())
@@ -227,22 +250,45 @@ def team_view(S, d, now):
     v = {'now': now, 'mode': S['mode'], 'teams': names, 'q': None,
          'me': {'name': p['name'], 'team': p['team'], 'captain': S['teams'][p['team']]['captain'] == pid}}
     c = S['current']
+    view = S.get('view') or {}
     if c:
         t, a = S['times'].get(c['key']) or {}, team_ans(S, c['key'], p['team'])
         n = Counter(a['votes'].values())
         v['q'] = {**c, 'deadline': t.get('deadline'), 'voteDeadline': t.get('voteDeadline'), 'phase': phase(t, now),
                   'proposals': [{'id': x['id'], 'name': x['name'], 'parts': x['parts'], 'votes': n[x['id']], 'mine': x['by'] == pid} for x in a['proposals']],
                   'myVote': a['votes'].get(pid), 'picked': a['picked'], 'locked': a['locked']}
+        act = S.get('actor')
+        if c['oral'] and act and act['key'] == c['key'] and act['player'] in S['players']:
+            actor = S['players'][act['player']]
+            v['q']['role'] = ({'role': 'actor', 'prompt': act['prompt']} if act['player'] == pid
+                              else {'role': 'guessing', 'actor': actor['name']} if actor['team'] == p['team']
+                              else {'role': 'watching', 'team': names[actor['team']], 'actor': actor['name']})
+        r = view.get('result') or {}
+        if r.get('key') == c['key'] and isinstance(r.get('teams'), list) and p['team'] < len(r['teams']):
+            v['q']['result'] = r['teams'][p['team']]
+    v['standing'] = next((s for s in view.get('standings') or [] if isinstance(s, dict) and s.get('team') == p['team']), None)
     return v
 
 
 def host_view(S, d, now):
     """What the host screen sees: everything, but per team only a proposal count until the answer locks."""
     return {'now': now, 'mode': S['mode'], 'timer': S['timer'], 'teams': S['teams'], 'players': S['players'],
-            'current': S['current'], 'times': S['times'],
+            'current': S['current'], 'times': S['times'], 'screenSeen': S.get('screenSeen', 0),
+            'actor': S['actor'] and {'key': S['actor']['key'], 'player': S['actor']['player']},
             'answers': {k: {t: {'n': len(a['proposals']), 'locked': a['locked']} for t, a in v.items()} for k, v in S['answers'].items()}}
 
 
+def screen_view(S, d, now):
+    """What the TV gets: the host's view plus the live timer and team status. Anyone may ask, so nothing secret is in it."""
+    S['screenSeen'] = now
+    c, view, live = S['current'], S.get('view') or {}, None
+    if c and (view.get('question') or {}).get('key') == c['key']:
+        t = S['times'].get(c['key']) or {}
+        live = {'deadline': t.get('deadline'), 'voteDeadline': t.get('voteDeadline'), 'phase': phase(t, now),
+                'teams': [{'n': len(a['proposals']), 'locked': a['locked'] is not None} for a in (team_ans(S, c['key'], i) for i in range(len(S['teams'])))]}
+    return {'now': now, 'view': view, 'live': live}
+
+
 def handle(S, fn, d, now):
     """Every request goes through here: lock whatever's due, then run the route."""
     tick(S, now)
@@ -268,6 +314,9 @@ def save(S, path=SAVE):
 # ---------- saved games (games/<id>.json) and uploads (media/uploads/) ----------
 GAMES = os.path.join(HERE, 'games')
 UPLOADS = os.path.join(HERE, 'media', 'uploads')
+RESULTS = os.path.join(HERE, 'results')
+MAX_RESULTS = 2 * 1024 * 1024
+MAX_VIEW = 200 * 1024
 KINDS = ('questions', 'closest', 'act')
 RULES = ('same', 'ascending', 'tiers')
 MEDIA_TYPES = ('audio', 'video', 'image')
@@ -435,6 +484,27 @@ def store_upload(stream, size, name, folder=UPLOADS):
     return {'file': 'uploads/' + name}
 
 
+def save_results(d, folder=RESULTS):
+    """Final step: keep the night's scores and answers on the laptop. A night re-saving passes its file name back to overwrite it."""
+    name = d.get('file')
+    if not name:
+        gid = d.get('game')
+        game_path(folder, gid)  # same rules as game ids
+        name = time.strftime('%Y-%m-%d-%H%M') + '-' + gid
+    if not isinstance(name, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}-\d{4}-[a-z0-9-]{1,60}', name):
+        raise Nope('That results file name isn\'t allowed', 400)
+    data = json.dumps(d.get('results'), ensure_ascii=False, indent=1)
+    if len(data.encode()) > MAX_RESULTS:
+        raise Nope('The results are too big to save (over 2 MB)', 400)
+    os.makedirs(folder, exist_ok=True)
+    path = os.path.join(folder, name + '.json')
+    tmp = f'{path}.{secrets.token_hex(4)}.tmp'
+    with open(tmp, 'w') as f:
+        f.write(data)
+    os.replace(tmp, path)
+    return {'file': name}
+
+
 def upload_name(name):
     """'My Song!.MP3' -> '1a2b3c4d-my-song.mp3'; refuses file types the game can't play."""
     base, _, ext = os.path.basename(str(name)).rpartition('.')
@@ -446,10 +516,11 @@ def upload_name(name):
 
 
 # ---------- http ----------
-GETS = {'/api/state': team_view, '/api/host': host_view}
+GETS = {'/api/state': team_view, '/api/host': host_view, '/api/screen': screen_view}
 POSTS = {'/api/join': join, '/api/propose': propose, '/api/vote': vote, '/api/setup': setup,
-         '/api/question': set_question, '/api/timer': timer, '/api/player': move, '/api/reset': reset}
-HOST_ONLY = {host_view, setup, set_question, timer, move, reset}
+         '/api/question': set_question, '/api/timer': timer, '/api/player': move, '/api/reset': reset,
+         '/api/actor': set_actor, '/api/screen': set_view}
+HOST_ONLY = {host_view, setup, set_question, timer, move, reset, set_actor, set_view}
 STATE, LOCK = load(), threading.Lock()
 
 
@@ -468,7 +539,7 @@ JOIN_URL = f'http://{lan_ip()}:{PORT}/play.html'
 
 
 FILE_GETS = {'/api/games': lambda d: list_games(), '/api/game': lambda d: read_game(d.get('id'))}
-FILE_POSTS = {'/api/game': write_game, '/api/game/delete': delete_game}
+FILE_POSTS = {'/api/game': write_game, '/api/game/delete': delete_game, '/api/results': save_results}
 HOST_PAGES = ('/', '/index.html', '/editor.html')
 
 
@@ -523,7 +594,7 @@ class Handler(SimpleHTTPRequestHandler):
             except Exception:  # a request the rules didn't expect: answer it instead of dropping the connection
                 traceback.print_exc()
                 out, status = {'error': 'Bad request'}, 400
-            if fn is host_view and status == 200:
+            if fn in (host_view, screen_view) and status == 200:
                 out['join'] = JOIN_URL
             body = json.dumps(out).encode()
         self.send_json(status, body)
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `cd trivia-night && python3 test_server.py`
Expected: `44 checks passed`

- [ ] **Step 5: Commit**

```bash
cd trivia-night && git add server.py test_server.py .gitignore && git commit -m "Server: TV view, Charades actor, phone results, saved results"
```

---

### Task 2: Game logic: TV view, per-team results, spreadsheet paste and export

**Files:**
- Modify: `trivia-night/game.js`
- Test: `trivia-night/test_game.js`

**Interfaces:**
- Produces:
  - `questionResults(Q, res, teams) -> [{parts: [bool], points, dd?}]`
  - `screenView(st, x) -> view`, with `x = {title, rounds, res, teams, scores, tb, players, actor, locked, media}`
  - `parseSheet(text) -> rows`
  - `sheetToQuestions(rows, kindOf, mediaOf) -> {items: [{category, question}], problems: [string]}`
  - `gameToSheet(game) -> csv text`
- Consumed by Task 3 (`screenView`, `questionResults`) and Task 5 (`parseSheet`, `sheetToQuestions`, `gameToSheet`).

- [ ] **Step 1: Write the failing tests**

Apply this patch to `trivia-night/test_game.js`:

```diff
diff --git a/test_game.js b/test_game.js
index 6916c3c..f3c7191 100644
--- a/test_game.js
+++ b/test_game.js
@@ -1,6 +1,6 @@
 // Checks for game.js. Run: node test_game.js
 const assert = require('assert');
-const { pointsFor, scoringText, youtubeId, youtubeStart, gameToRounds, scoreResults, migrateResults, newQuestionId } = require('./game.js');
+const { pointsFor, scoringText, youtubeId, youtubeStart, gameToRounds, scoreResults, migrateResults, newQuestionId, screenView, parseSheet, sheetToQuestions, gameToSheet } = require('./game.js');
 
 const tests = {
   'points follow the category rule unless a question overrides them'() {
@@ -88,6 +88,76 @@ const tests = {
     assert.strictEqual(ids.size, 500);
     for (const id of ids) assert.match(id, /^[0-9a-f]{8}$/);
   },
+  'the TV gets no answers, notes, results or prompts before Reveal'() {
+    const rounds = gameToRounds({ title: 'T', categories: [
+      { title: 'Songs', emoji: '🎵', kind: 'questions', points: { rule: 'same', value: 4 }, questions: [{ id: 's1', q: 'Name it', note: 'Secret note', parts: [{ label: 'Song', answer: 'Toxic' }, { label: 'Artist', answer: 'Britney' }] }] },
+      { title: 'Act', kind: 'act', points: { rule: 'same', value: 5 }, questions: [{ id: 'a1', q: 'Act it out!', tag: 'Movies', parts: [{ label: 'Guessed it', answer: 'Shrek' }] }] }] });
+    const x = res => ({ title: 'T', rounds, res, teams: ['Red', 'Blue'], scores: [4, 2], tb: {}, actor: { team: 'Red', name: 'Ann' }, locked: [['Toxic', 'Britney'], 'none'], media: { cmd: 'play', seq: 3 } });
+    for (const [st, words] of [[{ t: 'q', r: 0, q: 0 }, ['Toxic', 'Britney', 'Secret note']], [{ t: 'q', r: 1, q: 0 }, ['Shrek']]]) {
+      const hidden = JSON.stringify(screenView(st, x({ s1: { ticks: [[0], [0]] }, a1: { ticks: [[1]] } })));
+      for (const w of words) assert.ok(!hidden.includes(w), w);
+    }
+    const shown = screenView({ t: 'q', r: 0, q: 0 }, x({ s1: { rev: true, ticks: [[0], [0, 1]] } }));
+    assert.deepStrictEqual(shown.answers, ['Toxic', 'Britney']);
+    assert.strictEqual(shown.note, 'Secret note');
+    assert.deepStrictEqual(shown.result, { key: 's1', teams: [{ parts: [true, true], points: 4 }, { parts: [false, true], points: 2 }] });
+    assert.deepStrictEqual(shown.standings.map(s => s.rank), [1, 2]);
+    assert.deepStrictEqual(shown.question.parts, ['Song', 'Artist']);
+  },
+  'the TV shows the Daily Double wager screen without the question'() {
+    const rounds = [{ title: 'R', questions: [{ id: 'q', q: 'Hidden question', points: 4, parts: [{ label: 'A', answer: 'x' }] }] }];
+    const v = screenView({ t: 'q', r: 0, q: 0 }, { title: 'T', rounds, res: { q: { dd: { started: false, entries: { 1: { wager: 3 } } } } }, teams: ['Red', 'Blue'], scores: [0, 0] });
+    assert.strictEqual(v.step, 'dd');
+    assert.deepStrictEqual(v.dd, ['Blue']);
+    assert.ok(!JSON.stringify(v).includes('Hidden question'));
+  },
+  'sheets from Google Sheets, Excel or CSV are read into rows'() {
+    assert.deepStrictEqual(parseSheet('Question\tSong\n What is it? \tToxic\n\n'), [['Question', 'Song'], ['What is it?', 'Toxic']]);
+    assert.deepStrictEqual(parseSheet('Question,Answer\r\n"Hello, ""you""",42\n"Two\nlines",x'), [['Question', 'Answer'], ['Hello, "you"', '42'], ['Two\nlines', 'x']]);
+  },
+  'pasted rows become questions, with problems listed instead of added'() {
+    const rows = parseSheet([
+      'question\tSong\tArtist\tpoints\t TIER \tYouTube\tStart\tNote',
+      'Name it\tToxic\tBritney\t\teasy\thttps://youtu.be/dQw4w9WgXcQ?t=7\t\tA note',
+      'Only song\tChasing Cars\t\t3\t\t\t\t',
+      '\tNo question\t\t\t\t\t\t',
+      'Bad link\tx\t\t\t\thttps://vimeo.com/1\t\t',
+      'Bad tier\tx\t\t\tLegendary\t\t\t'].join('\n'));
+    const { items, problems } = sheetToQuestions(rows, () => 'questions', () => 'audio');
+    assert.strictEqual(items.length, 2);
+    const [a, b] = items.map(i => i.question);
+    assert.deepStrictEqual(a.parts, [{ label: 'Song', answer: 'Toxic' }, { label: 'Artist', answer: 'Britney' }]);
+    assert.strictEqual(a.tier, 'Easy');
+    assert.deepStrictEqual(a.media, { type: 'audio', youtube: ['dQw4w9WgXcQ'], start: 7 });
+    assert.strictEqual(a.note, 'A note');
+    assert.deepStrictEqual(b.parts, [{ label: 'Song', answer: 'Chasing Cars' }]); // the empty Artist cell is skipped
+    assert.strictEqual(b.points, 3);
+    assert.match(a.id, /^[0-9a-f]{8}$/);
+    assert.deepStrictEqual(problems, ['Row 4: no question', 'Row 5: "https://vimeo.com/1" isn\'t a YouTube link', 'Row 6: Tier must be Easy, Medium or Hard']);
+  },
+  'closest and act-it-out rows use one answer with the fixed label, and the Category column picks the category'() {
+    const rows = parseSheet('Category,Question,Price,Clue,Prompt\nPrices,How much? Milk,€1.20,,\nMime,,,Movies,Titanic');
+    const kinds = { Prices: 'closest', Mime: 'act' };
+    const { items, problems } = sheetToQuestions(rows, c => kinds[c]);
+    assert.deepStrictEqual(problems, []);
+    assert.deepStrictEqual(items.map(i => [i.category, i.question.q, i.question.parts]), [
+      ['Prices', 'How much? Milk', [{ label: 'Winner (closest without going over)', answer: '€1.20' }]],
+      ['Mime', 'Act it out!', [{ label: 'Guessed it', answer: 'Titanic' }]]]);
+    assert.strictEqual(items[1].question.tag, 'Movies');
+  },
+  'an exported game pastes back as the same questions'() {
+    const game = { title: 'G', categories: [
+      { title: 'Songs', kind: 'questions', points: { rule: 'tiers' }, questions: [
+        { id: 'x1', q: 'Name it, "quoted", ok', tier: 'Hard', points: 12, note: 'line1\nline2', parts: [{ label: 'Song', answer: 'Toxic' }, { label: 'Artist', answer: 'Britney' }],
+          media: { type: 'audio', youtube: ['dQw4w9WgXcQ', 'E2tMV96xULk'], start: 20, file: 'uploads/1a2b3c4d-x.mp3' } }] },
+      { title: 'Prices', kind: 'closest', points: { rule: 'ascending' }, questions: [{ id: 'x2', q: 'Milk?', parts: [{ label: 'Winner (closest without going over)', answer: '€1' }], media: { type: 'image', youtube: [], start: 0, file: 'price/milk' } }] },
+      { title: 'Mime', kind: 'act', points: { rule: 'same', value: 5 }, questions: [{ id: 'x3', q: 'Act it out!', tag: 'Movies', parts: [{ label: 'Guessed it', answer: 'Up' }] }] }] };
+    const kinds = Object.fromEntries(game.categories.map(c => [c.title, c.kind]));
+    const { items, problems } = sheetToQuestions(parseSheet(gameToSheet(game)), c => kinds[c]);
+    assert.deepStrictEqual(problems, []);
+    const strip = ({ id, ...q }) => q;
+    assert.deepStrictEqual(items.map(i => [i.category, strip(i.question)]), game.categories.flatMap(c => c.questions.map(q => [c.title, strip(q)])));
+  },
 };
 
 let n = 0;
```

- [ ] **Step 2: Run them to verify they fail**

Run: `cd trivia-night && node test_game.js`
Expected: six `FAIL:` lines (`screenView is not a function` / `parseSheet is not a function`).

- [ ] **Step 3: Write the logic**

Apply this patch to `trivia-night/game.js`:

```diff
diff --git a/game.js b/game.js
index e90c164..f21307c 100644
--- a/game.js
+++ b/game.js
@@ -82,4 +82,107 @@ function gameToRounds(game) {
   }));
 }
 
-if (typeof module !== 'undefined') module.exports = { TIERS, FIXED_PART, pointsFor, scoringText, youtubeId, youtubeStart, gameToRounds, scoreResults, migrateResults, newQuestionId };
+// Each team's outcome on one question: which answer parts it got, and its points (a Daily Double wager replaces normal points)
+function questionResults(Q, res, teams) {
+  const pp = Q.points / Q.parts.length, dd = (res.dd && res.dd.entries) || {};
+  return Array.from({ length: teams }, (_, t) => {
+    const parts = Q.parts.map((_, i) => ((res.ticks || [])[i] || []).includes(t)), e = dd[t];
+    return e ? { parts, dd: { wager: e.wager, outcome: e.outcome }, points: e.outcome ? (e.outcome === 'right' ? 1 : -1) * e.wager : 0 }
+      : { parts, points: parts.filter(Boolean).length * pp };
+  });
+}
+
+// ---------- TV screen ----------
+// What the TV shows for host step `st` ({t, r, q}). Answers, notes, Daily Double outcomes, locked answers and results
+// only go in once the question is revealed: the TV page may be open on any device, so it must never get them earlier.
+// x = { title, rounds, res, teams, scores, tb, players: [[name..] per team], actor: {team, name} | null, locked: [parts | 'none' | null per team], media: {cmd, seq} }
+function screenView(st, x) {
+  const v = { step: st.t, game: x.title, players: x.players || [],
+    standings: x.teams.map((name, t) => ({ team: t, name, score: x.scores[t], rank: 1 + x.scores.filter(s => s > x.scores[t]).length })) };
+  const R = x.rounds[st.r];
+  if (R && (st.t === 'intro' || st.t === 'q')) v.round = { title: R.title, emoji: R.emoji, blurb: R.blurb, scoring: R.scoring, n: st.r + 1, of: x.rounds.length, charades: !!R.charades };
+  if (st.t === 'q') {
+    const Q = R.questions[st.q], res = x.res[Q.id] || {}, dd = (res.dd && res.dd.entries) || {};
+    if (res.dd && !res.dd.started) return { ...v, step: 'dd', dd: Object.keys(dd).map(t => x.teams[t]) };
+    v.question = { key: Q.id, n: st.q + 1, of: R.questions.length, q: Q.q, tag: Q.tag || '', points: Q.points, tier: Q.tier || '', media: Q.media || null, parts: Q.parts.map(p => p.label) };
+    v.revealed = !!res.rev;
+    v.actor = x.actor || null;
+    v.media = x.media || null;
+    v.ddTeams = Object.keys(dd).map(t => x.teams[t]);
+    if (res.rev) {
+      v.answers = Q.parts.map(p => p.answer);
+      v.note = Q.note || '';
+      v.locked = x.locked || [];
+      v.result = { key: Q.id, teams: questionResults(Q, res, x.teams.length) };
+    }
+  }
+  if (st.t === 'tb') v.tb = { q: (x.tb && x.tb.q) || '' };
+  return v;
+}
+
+// ---------- spreadsheet paste and export ----------
+const SHEET_COLS = ['category', 'question', 'points', 'tier', 'media', 'youtube', 'start', 'file', 'note', 'clue'];
+const MEDIA_WORDS = { song: 'audio', audio: 'audio', video: 'video', clip: 'video', picture: 'image', image: 'image', photo: 'image' };
+
+// Text copied from Google Sheets / Excel (tabs) or a CSV file -> rows of trimmed cells; quoted cells may hold commas, tabs and line breaks
+function parseSheet(text) {
+  const s = String(text || '').replace(/\r\n?/g, '\n'), d = s.split('\n', 1)[0].includes('\t') ? '\t' : ',';
+  const rows = []; let row = [], cell = '', quoted = false;
+  for (let i = 0; i < s.length; i++) {
+    const ch = s[i];
+    if (quoted) { if (ch !== '"') cell += ch; else if (s[i + 1] === '"') { cell += '"'; i++; } else quoted = false; }
+    else if (ch === '"' && cell === '') quoted = true;
+    else if (ch === d) { row.push(cell); cell = ''; }
+    else if (ch === '\n') { row.push(cell); rows.push(row); row = []; cell = ''; }
+    else cell += ch;
+  }
+  if (cell !== '' || row.length) { row.push(cell); rows.push(row); }
+  return rows.map(r => r.map(c => c.trim())).filter(r => r.some(Boolean));
+}
+
+// rows (first = header) -> { items: [{ category, question }], problems: ['Row 3: …'] }
+// kindOf(category title or null) -> 'questions' | 'closest' | 'act'; mediaOf(category) -> the media type to use when a row doesn't say
+function sheetToQuestions(rows, kindOf, mediaOf = () => 'video') {
+  const [head = [], ...body] = rows, col = {}, answers = [], items = [], problems = [];
+  head.forEach((h, i) => { const k = h.toLowerCase().replace(/\s+/g, ''); if (SHEET_COLS.includes(k)) col[k] = i; else if (h) answers.push([h, i]); });
+  body.forEach((r, n) => {
+    const row = `Row ${n + 2}`, cell = k => (col[k] == null ? '' : r[col[k]] || ''), category = cell('category') || null, kind = kindOf(category);
+    const q = { id: newQuestionId(), q: cell('question') || (kind === 'act' ? 'Act it out!' : '') };
+    if (!q.q) return problems.push(`${row}: no question`);
+    const filled = answers.filter(([, i]) => r[i]).map(([label, i]) => ({ label, answer: r[i] }));
+    q.parts = FIXED_PART[kind] ? [{ label: FIXED_PART[kind], answer: filled.length ? filled[0].answer : '' }]
+      : filled.length ? filled : [{ label: answers.length ? answers[0][0] : 'Answer', answer: '' }];
+    if (cell('points')) { if (isNaN(+cell('points')) || +cell('points') < 0) return problems.push(`${row}: Points "${cell('points')}" isn't a number`); q.points = +cell('points'); }
+    if (cell('tier')) { const t = Object.keys(TIERS).find(t => t.toLowerCase() === cell('tier').toLowerCase()); if (!t) return problems.push(`${row}: Tier must be Easy, Medium or Hard`); q.tier = t; }
+    if (cell('note')) q.note = cell('note');
+    if (cell('clue')) q.tag = cell('clue');
+    const links = cell('youtube').split(/\s+/).filter(Boolean), ids = links.map(youtubeId), file = cell('file');
+    if (ids.includes(null)) return problems.push(`${row}: "${links[ids.indexOf(null)]}" isn't a YouTube link`);
+    if (file && (file.includes('..') || !/^[A-Za-z0-9]/.test(file))) return problems.push(`${row}: the file name "${file}" isn't allowed`);
+    if (cell('start') && (isNaN(+cell('start')) || +cell('start') < 0)) return problems.push(`${row}: Start "${cell('start')}" isn't a number of seconds`);
+    if (cell('media') && !MEDIA_WORDS[cell('media').toLowerCase()]) return problems.push(`${row}: Media must be song, video or picture`);
+    if (kind !== 'act' && (ids.length || file || cell('media'))) {
+      q.media = { type: MEDIA_WORDS[cell('media').toLowerCase()] || mediaOf(category), youtube: ids, start: cell('start') ? +cell('start') : youtubeStart(links[0]) || 0 };
+      if (file) q.media.file = file;
+    }
+    items.push({ category, question: q });
+  });
+  return { items, problems };
+}
+
+// The whole game as CSV text, in the same columns the paste understands (so an export can be pasted back in)
+function gameToSheet(game) {
+  const labels = [], words = { audio: 'song', video: 'video', image: 'picture' };
+  game.categories.forEach(c => c.questions.forEach(q => q.parts.forEach(p => { if (!labels.includes(p.label)) labels.push(p.label); })));
+  const csv = v => /[",\n\t]/.test(v = String(v ?? '')) ? `"${v.replace(/"/g, '""')}"` : v;
+  const rows = [['Category', 'Question', 'Points', 'Tier', 'Media', 'YouTube', 'Start', 'File', 'Note', 'Clue', ...labels]];
+  game.categories.forEach(c => c.questions.forEach(q => {
+    const m = q.media || {};
+    rows.push([c.title, q.q, q.points ?? '', q.tier || '', m.type ? words[m.type] : '', (m.youtube || []).join(' '), q.media ? m.start || 0 : '', m.file || '', q.note || '', q.tag || '',
+      ...labels.map(l => (q.parts.find(p => p.label === l) || {}).answer ?? '')]);
+  }));
+  return rows.map(r => r.map(csv).join(',')).join('\n') + '\n';
+}
+
+if (typeof module !== 'undefined') module.exports = { TIERS, FIXED_PART, pointsFor, scoringText, youtubeId, youtubeStart, gameToRounds, scoreResults, migrateResults, newQuestionId,
+  questionResults, screenView, parseSheet, sheetToQuestions, gameToSheet };
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `cd trivia-night && node test_game.js`
Expected: `19 checks passed`

- [ ] **Step 5: Commit**

```bash
cd trivia-night && git add game.js test_game.js && git commit -m "Game logic: TV view, per-team results, spreadsheet paste and export"
```

---

### Task 3: Shared `ui.js`, the TV page, and the host feeding it

**Files:**
- Create: `trivia-night/ui.js`, `trivia-night/screen.html`
- Modify: `trivia-night/index.html` (22 edits, applied by the script below)

**Interfaces:**
- Consumes: `screenView` and `questionResults` (Task 2); `GET /api/host` `screenSeen` and `actor`, plus `POST /api/screen`, `/api/actor` and `/api/results` (Task 1).
- Produces:
  - `ui.js` globals: `COLORS`, `CLIP_SECONDS`, `col`, `fmt`, `h`, `beep`, `EXTS`, `loadMedia`, `ytEl`, and `mediaEl(m, {controls, remote, send})`, which returns a box with `play()` and `pause()`.
  - Host globals: `pushView()`, `tvOn()`, `sendMedia(key, cmd)`, `nightResults()`, `saveResults()`, `downloadResults()`.
  - Host state gains `S.media {key, cmd, seq}` and `S.resultsFile`.

- [ ] **Step 1: Create `trivia-night/ui.js`**

```js
// Shared by the host screen (index.html), the TV screen (screen.html) and the editor (editor.html).
const COLORS = ['#ff4fa3', '#29d3ff', '#ffd23f', '#7cf29a', '#b388ff', '#ff8a4c'];
const CLIP_SECONDS = 30;
const col = i => COLORS[i % COLORS.length];
const fmt = n => String(Math.round(n * 10) / 10); // multi-part questions can give halves: at most one decimal place

const h = (tag, props = {}, ...kids) => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k === 'class') e.className = v;
    else if (k === 'style') e.style.cssText = v;
    else if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k.startsWith('data-')) e.setAttribute(k, v);
    else e[k] = v;
  }
  e.append(...kids.flat().filter(x => x != null && x !== false));
  return e;
};

function beep() { try { const c = new AudioContext(), o = c.createOscillator(); o.connect(c.destination); o.frequency.value = 880; o.start(); o.stop(c.currentTime + .6); } catch {} }

// ---------- media ----------
const EXTS = { audio: ['mp3', 'm4a', 'wav', 'ogg', 'mp4'], video: ['mp4', 'mov', 'webm', 'm4v'], image: ['jpg', 'jpeg', 'png', 'webp', 'gif'] };
function loadMedia(m, ok, fail) {
  const ex = /\.[a-z0-9]{2,4}$/i.test(m.name) ? [''] : EXTS[m.type]; let i = 0, done = false; // uploads keep their extension; older media names try mp3/m4a/...
  const el = document.createElement(m.type === 'image' ? 'img' : m.type);
  if (m.type !== 'image') el.preload = 'metadata';
  el.addEventListener(m.type === 'image' ? 'load' : 'loadedmetadata', () => { done = true; ok(el); });
  const next = () => { if (done) return; if (i < ex.length) { const e = ex[i++]; el.src = `media/${m.name}${e && '.' + e}`; } else fail(); };
  el.addEventListener('error', next);
  next();
}

// YouTube embed hidden behind a black cover until Reveal; plays CLIP_SECONDS from m.start, falls back through m.ids. Returns {play, pause}.
let ytApi;
const ytReady = () => ytApi ??= new Promise(res => { window.onYouTubeIframeAPIReady = res; document.head.append(h('script', { src: 'https://www.youtube.com/iframe_api' })); });
function ytEl(m, box) {
  const t0 = m.start || 0, ids = [...m.ids], frame = h('div', { class: 'ytframe' });
  const watch = m.type === 'video', cover = h('div', { class: 'ytcover' }, watch ? '▶' : '🎧'); // watch = picture visible once playing; otherwise hidden until Reveal
  let p, ready = false, iv, ct, wanted = false; // ct: keeps the cover on for YouTube's first ~3s of on-screen title/UI, and whenever paused; wanted: play once ready
  const play = () => {
    wanted = true; if (!ready) return;
    clearInterval(iv); p.seekTo(t0, true); p.playVideo();
    iv = setInterval(() => { if (!box.isConnected) clearInterval(iv); else if (p.getCurrentTime() >= Math.min(t0 + CLIP_SECONDS, p.getDuration() - 1.5)) { // stop before the end so YouTube's end screen never shows
      p.pauseVideo(); clearInterval(iv); } }, 250);
  };
  const pause = () => { wanted = false; if (ready) { clearInterval(iv); p.pauseVideo(); } };
  const make = () => {
    ready = false; if (p && p.destroy) p.destroy();
    if (!ids.length) return box.replaceChildren(h('div', { class: 'missing' }, '⚠ Could not load the YouTube clip (offline, or embedding blocked).'),
      h('a', { class: 'btn pink', href: `https://www.youtube.com/watch?v=${m.ids[0]}&t=${t0}`, target: '_blank' }, '▶ Open on YouTube'));
    const holder = h('div'); frame.replaceChildren(holder);
    p = new YT.Player(holder, { videoId: ids.shift(), playerVars: { controls: 0, disablekb: 1, rel: 0, modestbranding: 1, playsinline: 1, fs: 0, iv_load_policy: 3, start: t0 }, events: { onReady: () => { ready = true; if (wanted) play(); }, onStateChange: e => { if (!watch) return; clearTimeout(ct); if (e.data === 1) ct = setTimeout(() => cover.classList.add('off'), 3000); else if ([0, 2, 5].includes(e.data)) cover.classList.remove('off'); }, onError: make } });
  };
  box.replaceChildren(h('div', { class: 'ytbox' + (watch ? ' ytwatch' : '') }, frame, cover));
  ytReady().then(make);
  setTimeout(() => { if (!p) { ids.length = 0; make(); } }, 8000);
  return { play, pause };
}

// The media for a question. Returns a box with play() / pause().
// opts.controls === false: no buttons (the TV, driven by the host). opts.remote(): true when a TV is connected, then the buttons call opts.send('play' | 'pause') instead.
function mediaEl(m, opts = {}) {
  const box = h('div', { class: 'media' }), out = h('div');
  let player = { play() {}, pause() {} }, wanted = false;
  box.play = () => { wanted = true; player.play(); };
  box.pause = () => { wanted = false; player.pause(); };
  const press = cmd => () => (opts.remote && opts.remote() ? opts.send(cmd) : box[cmd]());
  box.append(out);
  if (m.type !== 'image' && opts.controls !== false) box.append(h('div', { class: 'row', style: 'margin-top:10px' },
    h('button', { class: 'btn', onclick: press('play') }, opts.remote && opts.remote() ? `▶ Play ${CLIP_SECONDS}s clip on the TV` : `▶ Play ${CLIP_SECONDS}s clip`),
    h('button', { class: 'btn ghost', onclick: press('pause') }, '⏸ Pause')));
  const fallback = () => {
    if (m.ids) { player = ytEl(m, out); if (wanted) player.play(); return; }
    out.replaceChildren(m.yt
      ? h('a', { class: 'btn pink', href: 'https://www.youtube.com/results?search_query=' + encodeURIComponent(m.yt), target: '_blank' }, '▶ Open on YouTube')
      : h('div', { class: 'missing' }, m.name ? `📁 media missing: media/${m.name}.(${EXTS[m.type].join('/')})` : '📁 No song, video or picture set for this question (✏️ Edit games)'));
  };
  if (!m.name) { fallback(); return box; }
  loadMedia(m, el => {
    if (m.type === 'image') return out.replaceChildren(el);
    const t0 = m.start || 0;
    el.currentTime = t0;
    el.addEventListener('timeupdate', () => { if (el.currentTime >= t0 + CLIP_SECONDS) { el.pause(); el.currentTime = t0; } });
    player = { play() { el.currentTime = t0; el.play().catch(() => {}); }, pause() { el.pause(); } };
    out.replaceChildren(m.type === 'audio' ? h('div', { class: 'blackscreen' }, h('div', { class: 'big' }, '🎧'), el) : el);
    if (wanted) player.play();
  }, fallback);
  return box;
}
```

- [ ] **Step 2: Create `trivia-night/screen.html`**

```html
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Trivia Night · TV</title>
<style>
:root{--line:#ffffff33;--card:#ffffff14;--txt:#fff;--dim:#c8c2e8;--pink:#ff4fa3;--cyan:#29d3ff;--gold:#ffd23f;--green:#7cf29a;--red:#ff6b6b}
*{box-sizing:border-box}
html,body{height:100%}
body{margin:0;color:var(--txt);font:22px/1.3 "Trebuchet MS",system-ui,sans-serif;overflow:hidden;background:radial-gradient(1200px 700px at 15% -10%,#6b2bd9 0,transparent 60%),radial-gradient(900px 600px at 100% 100%,#0a7bc4 0,transparent 55%),linear-gradient(135deg,#1b0a45,#08224f);background-attachment:fixed}
header{display:flex;align-items:center;gap:16px;padding:14px 28px;height:96px}
h1{margin:0;font-size:36px;background:linear-gradient(90deg,var(--pink),var(--cyan));-webkit-background-clip:text;background-clip:text;color:transparent}
h2{margin:0}
.sp{flex:1}
.corner{display:flex;align-items:center;gap:12px;color:var(--dim);font-size:16px;text-align:right}
.qr{background:#fff;padding:6px;border-radius:8px;line-height:0;flex:none}
.layout{display:grid;grid-template-columns:1fr 360px;gap:24px;padding:0 28px 28px;height:calc(100% - 96px)}
@media(max-width:900px){.layout{grid-template-columns:1fr;height:auto}body{overflow:auto}}
.card{background:var(--card);border:1px solid var(--line);border-radius:24px;padding:28px 34px;overflow:auto}
.chip-r{display:inline-block;padding:4px 16px;border-radius:99px;background:#ffffff22;font-weight:700;margin:0 8px 8px 0}
.badge{display:inline-block;padding:4px 16px;border-radius:99px;font-weight:800;color:#1b0a45;background:var(--gold);margin:0 8px 8px 0}
.badge.Easy{background:var(--green)}.badge.Hard{background:var(--red)}
.q{font-size:clamp(32px,4vw,60px);font-weight:800;margin:14px 0;line-height:1.15}
.tag{color:var(--cyan);font-weight:700;text-transform:uppercase;letter-spacing:1px}
.row{display:flex;align-items:center;gap:16px;flex-wrap:wrap}
.timer{font-size:72px;font-weight:900;color:var(--gold);min-width:140px}
.timer.low{color:var(--red);animation:pulse 1s infinite}
@keyframes pulse{50%{transform:scale(1.08)}}
.media{margin:14px 0}
.media img,.media video{max-width:100%;max-height:46vh;border-radius:16px;display:block}
.blackscreen{background:#000;border-radius:16px;height:34vh;display:flex;align-items:center;justify-content:center}.blackscreen .big{font-size:80px;opacity:.5}.blackscreen audio{display:none}
.ytbox{position:relative;width:100%;max-width:960px;aspect-ratio:16/9;max-height:50vh;background:#000;border-radius:16px;overflow:hidden}.ytframe,.ytframe iframe{position:absolute;inset:0;width:100%;height:100%}.ytcover{position:absolute;inset:0;z-index:2;background:#000;display:flex;align-items:center;justify-content:center;font-size:80px}.rev .ytcover,.ytcover.off{display:none}.ytframe iframe{pointer-events:none}.ytwatch .ytframe{inset:auto;width:125%;height:125%;left:-12.5%;top:-20%}
.missing{color:var(--dim)}
.rev .blackscreen,.rev #timer,.rev #status{display:none}
.rev .ytbox{max-width:480px;max-height:27vh}.rev .media img,.rev .media video{max-height:27vh}
.btn{display:inline-block;padding:10px 18px;border-radius:12px;background:var(--pink);color:#1b0a45;font-weight:800;text-decoration:none}
.part{display:grid;grid-template-columns:240px 1fr;gap:6px 18px;align-items:center;padding:12px 0;border-top:1px solid var(--line)}
.plabel{color:var(--dim);font-weight:700}
.ans{font-size:40px;font-weight:800;color:var(--green)}
.lans{grid-column:1/-1;display:flex;gap:8px;flex-wrap:wrap}
.intro{text-align:center;padding-top:5vh}.intro .big{font-size:120px}.intro h2{font-size:72px;margin:8px 0}.intro p{color:var(--dim);font-size:30px;max-width:900px;margin:10px auto}
.joinbig{display:flex;gap:48px;align-items:center;justify-content:center;min-height:100%;flex-wrap:wrap}
.joinbig .qr{padding:16px;border-radius:16px}
.joinbig h2{font-size:56px}
.team{display:flex;align-items:center;gap:12px;padding:12px 16px;border-radius:16px;background:var(--card);border:1px solid var(--line);border-left:10px solid var(--c);margin-bottom:10px;font-size:26px;font-weight:800}
.team .rk{color:var(--dim);width:30px}.team .nm{flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.podium .team{font-size:40px}.podium .team.first{font-size:56px;background:#ffd23f22;border-color:var(--gold)}
.big-center{text-align:center;margin-top:10vh}.big-center .huge{font-size:110px}
.note{color:var(--dim)}
#start{position:fixed;inset:0;z-index:10;display:flex;flex-direction:column;gap:18px;align-items:center;justify-content:center;background:#08122ef2}
#start button{font:inherit;font-size:40px;font-weight:800;padding:24px 48px;border:0;border-radius:24px;background:var(--pink);color:#1b0a45;cursor:pointer}
#net{position:fixed;right:16px;bottom:12px;color:var(--red);font-weight:700}
</style>
</head>
<body>
<div id="start"><button id="go">▶ Start TV screen</button><div class="note">One click lets the TV play sound and video.</div></div>
<header><h1 id="title">✨ Trivia Night ✨</h1><span class="sp"></span><div class="corner" id="corner"></div></header>
<div class="layout"><main class="card" id="main"></main><aside id="board"></aside></div>
<div id="net" hidden>Reconnecting…</div>
<script src="qrcode.js"></script>
<script src="ui.js"></script>
<script>
// The TV: shows what the host's laptop publishes (a "view", built by screenView in game.js) and never knows an answer before Reveal.
// Views arrive instantly over BroadcastChannel when this window is on the laptop, and from /api/screen twice a second otherwise.
const $ = id => document.getElementById(id);
let V = null, live = null, liveAt = 0, serverNow = 0, join = '', started = false;
let shownKey = null, media = null, mediaSeq = 0, beeped = null, cornerFor = '';

const qrBox = (text, cell) => { const c = qrcode(0, 'M'); c.addData(text); c.make(); const d = h('div', { class: 'qr' }); d.innerHTML = c.createSvgTag({ cellSize: cell, margin: 0 }); return d; }; // our own server's link

function take(v) {
  if (!v || typeof v !== 'object' || (V && (v.seq || 0) < (V.seq || 0))) return; // an older view arriving late
  const same = V && JSON.stringify(v) === JSON.stringify(V);
  V = v;
  if (!same) draw();
}
try { new BroadcastChannel('trivia-screen').onmessage = e => take(e.data); } catch {}

async function poll() {
  try {
    const d = await (await fetch('/api/screen', { cache: 'no-store' })).json();
    live = d.live; serverNow = d.now; liveAt = Date.now(); $('net').hidden = true;
    if (d.join && d.join !== join) { join = d.join; if (V) draw(); }
    take(d.view);
    drawLive();
  } catch { $('net').hidden = false; }
  setTimeout(poll, 500);
}

function draw() {
  if (!V || !V.step) return;
  $('title').textContent = `✨ ${V.game || 'Trivia Night'} ✨`;
  drawBoard(); drawCorner();
  if (V.step === 'q' && V.question) {
    if (shownKey !== V.question.key) buildQuestion(); // a new question: new media player; otherwise keep it playing
    return fillQuestion();
  }
  shownKey = null; media = null;
  $('main').className = 'card';
  $('main').replaceChildren(...({ setup: vSetup, intro: vIntro, dd: vDD, tb: vTb, final: vFinal }[V.step] || (() => []))());
}

function drawCorner() {
  const key = V.step === 'setup' ? '' : join; // the setup screen has the big QR code instead
  if (cornerFor === key) return;
  cornerFor = key;
  $('corner').replaceChildren(...(key ? [h('div', {}, '📱 Join the game', h('br'), join), qrBox(join, 2)] : []));
}

function drawBoard() {
  const s = [...(V.standings || [])].sort((a, b) => a.rank - b.rank || a.team - b.team);
  $('board').replaceChildren(h('h2', { style: 'margin-bottom:12px' }, '🏆 Leaderboard'),
    ...s.map(t => h('div', { class: 'team', style: `--c:${col(t.team)}` }, h('span', { class: 'rk' }, t.rank), h('span', { class: 'nm' }, t.name), h('span', {}, fmt(t.score)))));
}

const vSetup = () => [h('div', { class: 'joinbig' }, join && qrBox(join, 10),
  h('div', {}, h('h2', {}, '📱 Scan to join'), h('div', { class: 'tag', style: 'margin:10px 0 24px' }, join),
    ...(V.standings || []).map((t, i) => h('div', { style: 'margin:6px 0' }, h('b', { style: `color:${col(i)}` }, t.name), ' ', h('span', { class: 'note' }, ((V.players || [])[i] || []).join(', ') || '…')))))];
const vIntro = () => { const R = V.round; return [h('div', { class: 'intro' }, h('div', { class: 'big' }, R.emoji), h('div', { class: 'tag' }, `Round ${R.n} of ${R.of}`), h('h2', {}, R.title), h('p', {}, R.blurb), h('p', { class: 'tag' }, R.scoring))]; };
const vDD = () => [h('div', { class: 'big-center' }, h('div', { class: 'huge' }, '💥'), h('h2', { style: 'font-size:80px;color:var(--gold)' }, 'DAILY DOUBLE'),
  h('p', { class: 'note', style: 'font-size:32px' }, (V.dd || []).length ? `Wagering: ${V.dd.join(', ')}` : 'Teams are placing their wagers…'))];
const vTb = () => [h('div', { class: 'big-center' }, h('div', { class: 'huge' }, '⚔️'), h('h2', { style: 'font-size:64px' }, 'Tiebreaker'), V.tb && V.tb.q && h('p', { class: 'q' }, V.tb.q))];
const vFinal = () => { const s = [...(V.standings || [])].sort((a, b) => a.rank - b.rank || a.team - b.team);
  return [h('div', { class: 'big-center', style: 'margin-top:2vh' }, h('div', { class: 'huge' }, '🏆'), h('h2', { style: 'font-size:64px;margin-bottom:24px' }, s[0] ? `${s[0].name} wins!` : ''),
    h('div', { class: 'podium', style: 'text-align:left;max-width:900px;margin:auto' }, s.map((t, i) => h('div', { class: 'team' + (i === 0 ? ' first' : ''), style: `--c:${col(t.team)}` },
      h('span', {}, ['🥇', '🥈', '🥉'][i] || t.rank), h('span', { class: 'nm' }, t.name), h('span', {}, fmt(t.score))))))]; };

function buildQuestion() {
  const Q = V.question;
  shownKey = Q.key; beeped = null;
  media = Q.media ? mediaEl(Q.media, { controls: false }) : null;
  mediaSeq = started && V.media && V.media.key === Q.key ? V.media.seq : 0; // a TV opened mid-question doesn't replay an old Play
  $('main').replaceChildren(h('div', { id: 'qhead' }), h('div', { id: 'qmedia' }, media, h('div', { id: 'qreveal', class: 'media' })), h('div', { id: 'qbody' }));
  if (Q.media && Q.media.type === 'audio' && Q.media.name) loadMedia({ type: 'image', name: Q.media.name + '-reveal' }, el => { $('qreveal').dataset.img = 1; $('qreveal').replaceChildren(el); }, () => {});
}

function fillQuestion() {
  const Q = V.question, R = V.round || {};
  $('main').className = 'card' + (V.revealed ? ' rev' : '');
  $('qreveal').hidden = !V.revealed;
  $('qhead').replaceChildren(...[ // (replaceChildren would print null/false as text, so they're filtered out)
    h('div', {}, h('span', { class: 'chip-r' }, `${R.emoji || ''} ${R.title || ''}`), h('span', { class: 'chip-r' }, `Q ${Q.n}/${Q.of}`),
      Q.tier && h('span', { class: 'badge ' + Q.tier }, Q.tier), h('span', { class: 'badge' }, `${fmt(Q.points)} pts`),
      (V.ddTeams || []).length > 0 && h('span', { class: 'badge', style: 'background:var(--pink)' }, `💥 ${V.ddTeams.join(', ')}`)),
    h('div', { class: 'q' }, Q.q),
    Q.tag && h('div', { class: 'tag' }, Q.tag),
    V.actor && h('div', { class: 'tag', style: 'margin-top:8px;color:var(--gold)' }, `🎭 ${V.actor.team} is acting: ${V.actor.name}`),
    !R.charades && h('div', { class: 'row' }, h('div', { class: 'timer', id: 'timer' }), h('div', { class: 'row', id: 'status' }))].filter(Boolean));
  $('qbody').replaceChildren(...(V.revealed ? revealed() : []));
  drawLive();
  const m = V.media;
  if (media && started && m && m.key === Q.key && m.seq > mediaSeq) { mediaSeq = m.seq; media[m.cmd === 'pause' ? 'pause' : 'play'](); }
}

function revealed() {
  const Q = V.question, out = [], tag = (t, text) => h('span', { class: 'chip-r', style: `border-left:6px solid ${col(t)}` }, text);
  Q.parts.forEach((label, i) => out.push(h('div', { class: 'part' }, h('div', { class: 'plabel' }, label), h('div', { class: 'ans' }, (V.answers || [])[i] || ''),
    !(V.round || {}).charades && h('div', { class: 'lans' }, (V.standings || []).map((t, ti) => { const lk = (V.locked || [])[ti]; return tag(ti, `${t.name}: ${lk == null ? '…' : lk === 'none' ? '—' : lk[i] || '—'}`); })))));
  ((V.result || {}).teams || []).forEach((r, t) => { if (r.dd) out.push(h('div', { class: 'chip-r', style: `background:${col(t)};color:#1b0a45;margin-top:12px` },
    `💥 ${(V.standings[t] || {}).name}: ${r.dd.outcome === 'right' ? `✅ +${r.dd.wager}` : r.dd.outcome === 'wrong' ? `❌ −${r.dd.wager}` : `wagered ${r.dd.wager}`}`)); });
  if (V.note) out.push(h('p', { class: 'note' }, V.note));
  return out;
}

// timer and team status from the server: redrawn on every poll and four times a second
function drawLive() {
  const el = $('timer'); if (!el || !V || !V.question) return;
  const t = live || {}, now = serverNow + (Date.now() - liveAt) / 1000, left = t.deadline == null ? null : t.deadline - now;
  const voting = t.voteDeadline != null && left <= 0 && now < t.voteDeadline;
  el.textContent = left == null ? '' : left > 0 ? Math.ceil(left) + 's' : voting ? '🗳 ' + Math.ceil(t.voteDeadline - now) + 's' : '🔒';
  el.classList.toggle('low', left != null && left > 0 && left <= 10);
  if (left != null && left <= 0 && left > -2 && beeped !== V.question.key && started) { beeped = V.question.key; beep(); }
  const st = $('status');
  if (st) st.replaceChildren(...(V.standings || []).map((tm, i) => { const a = (t.teams || [])[i] || {};
    return h('span', { class: 'chip-r', style: `border-left:6px solid ${col(i)}` }, (a.locked ? '🔒 ' : voting ? '🗳 ' : a.n ? '✍️ ' : '— ') + tm.name); }));
}
setInterval(drawLive, 250);

$('go').onclick = () => {
  started = true; $('start').remove();
  try { new AudioContext().resume(); } catch {}
  if (!V) return;
  shownKey = null; draw(); // rebuild the media now that the browser allows sound
  const m = V.media;
  if (media && m && m.key === shownKey && m.cmd === 'play') { mediaSeq = m.seq; media.play(); } // a Play pressed before the click starts now
};
poll();
</script>
</body>
</html>
```

- [ ] **Step 3: Edit the host page**

Save this as `/tmp/extras_index_edits.py` and run `python3 /tmp/extras_index_edits.py trivia-night/index.html`. Every edit must match exactly once, or the script stops without writing anything. Expected: `22 edits applied`.

```python
"""Host screen (index.html) edits for the game night extras. Run: python3 extras_index_edits.py index.html"""
import sys

EDITS = [
# shared helpers and media now come from ui.js
("""<script src="game.js"></script>
""", """<script src="ui.js"></script>
<script src="game.js"></script>
"""),
("""const COLORS = ['#ff4fa3', '#29d3ff', '#ffd23f', '#7cf29a', '#b388ff', '#ff8a4c'];
const ROW = 66;
const CLIP_SECONDS = 30;
""", """const ROW = 66;
"""),
("""const h = (tag, props = {}, ...kids) => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k === 'class') e.className = v;
    else if (k === 'style') e.style.cssText = v;
    else if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k.startsWith('data-')) e.setAttribute(k, v);
    else e[k] = v;
  }
  e.append(...kids.flat().filter(x => x != null && x !== false));
  return e;
};
const $ = id => document.getElementById(id);
const qOf = (r, q) => ROUNDS[r].questions[q];
const col = i => COLORS[i % COLORS.length];
""", """const $ = id => document.getElementById(id);
const qOf = (r, q) => ROUNDS[r].questions[q];
"""),
("""// ---------- media ----------
const EXTS = { audio: ['mp3', 'm4a', 'wav', 'ogg', 'mp4'], video: ['mp4', 'mov', 'webm', 'm4v'], image: ['jpg', 'jpeg', 'png', 'webp', 'gif'] };
function loadMedia(m, ok, fail) {""", """// ---------- media: see ui.js ----------
function UNUSED_loadMedia(m, ok, fail) {"""),

# CSS: red countdown, TV link
(""".rev .lans{display:flex;gap:8px;flex-wrap:wrap}
""", """.rev .lans{display:flex;gap:8px;flex-wrap:wrap}
.timer.low{color:var(--red)}
"""),

# scores can have halves
("""    el.children[2].textContent = s[t];""", """    el.children[2].textContent = fmt(s[t]);"""),
("""h('span', { style: 'flex:1' }, S.teams[t]), h('span', {}, s[t]))))));""", """h('span', { style: 'flex:1' }, S.teams[t]), h('span', {}, fmt(s[t]))))),
    h('div', { class: 'row', style: 'justify-content:center;margin-top:10px' }, h('button', { class: 'btn', onclick: downloadResults }, '⬇ Download results'), h('span', { class: 'note', id: 'rmsg' }))));
  saveResults();"""),

# TV link on the join card, and the actor picker + TV redraws in liveDraw
("""      h('p', { class: 'note' }, 'Scan, type your name, pick your team. 👑 makes captain, ↪ moves to the next team, ✕ removes a player.'), h('div', { id: 'players' }))));""",
 """      h('p', { class: 'note' }, 'Scan, type your name, pick your team. 👑 makes captain, ↪ moves to the next team, ✕ removes a player.'), h('div', { id: 'players' }),
      h('p', { class: 'note' }, '📺 TV screen: drag this window\\'s ', h('a', { href: 'screen.html', target: 'trivia-tv', style: 'color:var(--cyan)' }, 'TV page'), ' onto the TV, or open ', h('b', { id: 'tvurl' }), ' on a smart TV or tablet.'))));"""),
("""  if (qr && qr.dataset.url !== L.join) { const c = qrcode(0, 'M'); c.addData(L.join); c.make(); qr.innerHTML = c.createSvgTag({ cellSize: 5, margin: 0 }); qr.dataset.url = L.join; $('joinurl').textContent = L.join; }""",
 """  if (qr && qr.dataset.url !== L.join) { const c = qrcode(0, 'M'); c.addData(L.join); c.make(); qr.innerHTML = c.createSvgTag({ cellSize: 5, margin: 0 }); qr.dataset.url = L.join; $('joinurl').textContent = L.join; $('tvurl').textContent = L.join.replace(/play\\.html$/, 'screen.html'); }"""),
("""  if (pl && pl.dataset.seen !== seen) { pl.dataset.seen = seen; pl.replaceChildren(...playerRows()); }
  const st = STEPS[S.step]; if (st.t !== 'q') return;""", """  if (pl && pl.dataset.seen !== seen) { pl.dataset.seen = seen; pl.replaceChildren(...playerRows()); }
  pushView();
  const st = STEPS[S.step]; if (st.t !== 'q') return;"""),
("""  document.querySelectorAll('.lans').forEach(el => el.replaceChildren(...S.teams.map((n, t) => { const lk = (A[t] || {}).locked; return tag(t, `${n}: ${lk == null ? '…' : lk === 'none' ? '—' : lk[+el.dataset.part] || '—'}`); })));
}""", """  document.querySelectorAll('.lans').forEach(el => el.replaceChildren(...S.teams.map((n, t) => { const lk = (A[t] || {}).locked; return tag(t, `${n}: ${lk == null ? '…' : lk === 'none' ? '—' : lk[+el.dataset.part] || '—'}`); })));
  const ac = $('actors'); // Charades: pick who acts; only their phone gets the prompt
  if (ac) {
    const t = +ac.dataset.team, cur = L.actor && L.actor.key === key ? L.actor.player : null, seenA = JSON.stringify([L.players, cur]);
    if (ac.dataset.seen !== seenA) {
      ac.dataset.seen = seenA;
      const team = Object.entries(L.players).filter(([, p]) => p.team === t);
      ac.replaceChildren(...(team.length ? team.map(([id, p]) => h('button', { class: 'chip' + (cur === id ? ' on' : ''), style: `--c:${col(t)}`,
        onclick: () => post('/api/actor', cur === id ? { player: null } : { key, player: id, prompt: qOf(st.r, st.q).parts[0].answer }).then(livePoll) }, p.name))
        : [h('span', { class: 'note' }, 'Nobody on this team has joined on a phone: use "Show prompt" below.')]));
    }
  }
}

// ---------- TV screen (screen.html) ----------
// The TV gets a "view" built by screenView (game.js), which leaves answers out until Reveal: instantly over BroadcastChannel
// when the TV window is on this laptop, and through /api/screen for a TV on the Wi-Fi.
let tvChan = null, lastView = '';
try { tvChan = new BroadcastChannel('trivia-screen'); } catch {}
const tvOn = () => !!L && L.now - (L.screenSeen || 0) < 5; // a TV checked in within the last 5 seconds
function pushView() {
  const st = STEPS[S.step]; if (!st || (st.t !== 'setup' && !ROUNDS.length)) return;
  const Q = st.t === 'q' && qOf(st.r, st.q), A = (L && Q && L.answers[Q.id]) || {}, act = L && Q && L.actor && L.actor.key === Q.id && L.players[L.actor.player];
  const v = screenView(st, { title: document.title, rounds: ROUNDS, res: S.res, teams: S.teams, scores: scores(), tb: S.tb,
    players: S.teams.map((_, t) => L ? Object.values(L.players).filter(p => p.team === t).map(p => p.name) : []),
    actor: act ? { team: S.teams[act.team], name: act.name } : null,
    locked: S.teams.map((_, t) => (A[t] || {}).locked ?? null),
    media: Q && S.media && S.media.key === Q.id ? S.media : null });
  const j = JSON.stringify(v); if (j === lastView) return; // nothing new for the TV
  lastView = j; v.seq = Date.now(); // lets the TV ignore an older view that arrives late
  if (tvChan) tvChan.postMessage(v);
  post('/api/screen', { view: v });
}
const sendMedia = (key, cmd) => { S.media = { key, cmd, seq: ((S.media && S.media.seq) || 0) + 1 }; save(); pushView(); };"""),

# countdown: red for the last 10 seconds, and a beep at 0 when no TV is connected (the TV beeps itself)
("""setInterval(() => {
  const el = $('ltimer'), st = STEPS[S.step]; if (!el || !L || st.t !== 'q') return;
  const t = L.times[qOf(st.r, st.q).id], now = liveNow(), ph = livePhase(t, now);
  el.textContent = !t || t.deadline == null ? (S.timer || 60) + 's' : ph === 'open' ? Math.ceil(t.deadline - now) + 's' : ph === 'voting' ? '🗳 ' + Math.ceil(t.voteDeadline - now) + 's' : '🔒';
}, 250);""", """let beeped = null;
setInterval(() => {
  const el = $('ltimer'), st = STEPS[S.step]; if (!el || !L || st.t !== 'q') return;
  const key = qOf(st.r, st.q).id, t = L.times[key], now = liveNow(), ph = livePhase(t, now);
  el.textContent = !t || t.deadline == null ? (S.timer || 60) + 's' : ph === 'open' ? Math.ceil(t.deadline - now) + 's' : ph === 'voting' ? '🗳 ' + Math.ceil(t.voteDeadline - now) + 's' : '🔒';
  el.classList.toggle('low', !!t && t.deadline != null && ph === 'open' && t.deadline - now <= 10);
  if (t && t.deadline != null && now >= t.deadline && now - t.deadline < 2 && beeped !== key) { beeped = key; if (!tvOn()) beep(); }
}, 250);"""),

# question screen: label for phones, media through the TV when one is connected, the actor picker
("""  post('/api/question', { key, pos: [r, q], q: Q.q, parts: Q.parts.map(p => p.label), numeric: Q.mode === 'one', oral: !!R.charades });
  if (Q.tag) card.append(h('div', { class: 'tag' }, Q.tag));
  if (Q.media) card.append(mediaEl(Q.media));""", """  post('/api/question', { key, pos: [r, q], q: Q.q, parts: Q.parts.map(p => p.label), numeric: Q.mode === 'one', oral: !!R.charades, label: `${R.title} · Question ${q + 1} of ${R.questions.length}` });
  if (Q.tag) card.append(h('div', { class: 'tag' }, Q.tag));
  if (Q.media) card.append(mediaEl(Q.media, { remote: tvOn, send: cmd => sendMedia(key, cmd) }));"""),
("""      h('button', { class: 'btn ghost', onclick: () => { clearInterval(timer); out.textContent = '--'; } }, 'Stop')));
  }""", """      h('button', { class: 'btn ghost', onclick: () => { clearInterval(timer); out.textContent = '--'; } }, 'Stop')));
    card.append(h('div', { class: 'row live', style: 'margin-top:10px' }, h('span', { class: 'note' }, '📱 Who is acting? Only their phone shows the prompt:'),
      h('div', { class: 'chips', id: 'actors', 'data-team': acting })));
  }"""),
("""    h('button', { class: 'btn pink', id: 'revbtn', onclick: reveal }, R.revealLabel || '👁 Reveal answer'),""",
 """    h('button', { class: 'btn pink', id: 'revbtn', onclick: reveal }, R.charades && tvOn() ? '👁 Reveal the prompt to everyone' : R.revealLabel || '👁 Reveal answer'),"""),
("""  const commit = () => { save(); updateBoard(); };""", """  const commit = () => { save(); updateBoard(); pushView(); };"""),
("""    const set = o => { e.outcome = e.outcome === o ? null : o; save(); updateBoard(); row.""", """    const set = o => { e.outcome = e.outcome === o ? null : o; save(); updateBoard(); pushView(); row."""),
("""  function reveal() { res.rev = true; card.classList.add('rev'); save(); }""", """  function reveal() { res.rev = true; card.classList.add('rev'); save(); pushView(); }"""),

# results: a new game starts a new results file
("""    S.game = pick.value; S.res = {}; S.tb = { q: '', a: '', winner: null }; S.last = 0; save();""",
 """    S.game = pick.value; S.res = {}; S.tb = { q: '', a: '', winner: null }; S.last = 0; S.resultsFile = null; save();"""),
("""// ---------- media checklist ----------""", """// ---------- results ----------
function nightResults() {
  const s = scores();
  return { game: S.game, title: document.title, savedAt: new Date().toISOString(),
    teams: S.teams.map((name, t) => ({ name, score: s[t], rank: 1 + s.filter(x => x > s[t]).length })),
    questions: ROUNDS.flatMap(R => R.questions.map((Q, qi) => { const res = S.res[Q.id], A = (L && L.answers[Q.id]) || {};
      return res && { key: Q.id, round: R.title, n: qi + 1, q: Q.q, points: Q.points, answers: Q.parts.map(p => p.answer), ticks: res.ticks, dd: res.dd,
        results: questionResults(Q, res, S.teams.length), locked: Object.fromEntries(Object.entries(A).map(([t, a]) => [t, a.locked])) }; })).filter(Boolean) };
}
// reaching Final saves the night on the laptop (results/<date>-<game>.json); the same night overwrites its own file
async function saveResults() {
  const r = await post('/api/results', { game: S.game, file: S.resultsFile, results: nightResults() }), d = r && r.ok ? await r.json() : null;
  if (d) { S.resultsFile = d.file; save(); }
  if ($('rmsg')) $('rmsg').textContent = d ? `Saved on the laptop as results/${d.file}.json` : "Couldn't save results on the laptop";
}
function downloadResults() {
  const R = nightResults(), csv = v => /[",\\n]/.test(v = String(v ?? '')) ? `"${v.replace(/"/g, '""')}"` : v;
  const rows = [['Round', 'Q', 'Question', ...R.teams.map(t => t.name)], ['', '', 'Total', ...R.teams.map(t => fmt(t.score))],
    ...R.questions.map(q => [q.round, q.n, q.q, ...q.results.map(x => fmt(x.points))])];
  const a = h('a', { href: URL.createObjectURL(new Blob([rows.map(r => r.map(csv).join(',')).join('\\n') + '\\n'], { type: 'text/csv' })), download: `${S.game || 'trivia'}-results.csv` });
  document.body.append(a); a.click(); a.remove();
}

// ---------- media checklist ----------"""),
("""function beep() { try { const c = new AudioContext(), o = c.createOscillator(); o.connect(c.destination); o.frequency.value = 880; o.start(); o.stop(c.currentTime + .6); } catch {} }
""", ""),
("""  updateBoard(); save();
  liveDraw();""", """  updateBoard(); save();
  liveDraw(); pushView();"""),
]


def remove_block(s, start, end):
    a, b = s.index(start), s.index(end)
    return s[:a] + s[b:]


if __name__ == '__main__':
    path = sys.argv[1]
    s = open(path).read()
    for old, new in EDITS:
        assert s.count(old) == 1, 'not found exactly once:\n' + old[:200]
        s = s.replace(old, new)
    # the old media code (now in ui.js) runs from the renamed loadMedia up to the steps section
    s = remove_block(s, 'function UNUSED_loadMedia(m, ok, fail) {', '// ---------- steps ----------')
    open(path, 'w').write(s)
    print(f'{len(EDITS)} edits applied')
```

Then check that the scripts parse:

```bash
cd trivia-night && for f in index.html screen.html; do node -e "const s=require('fs').readFileSync('$f','utf8'); new Function(s.slice(s.lastIndexOf('<script>')+8, s.lastIndexOf('</script>'))); console.log('$f parses')"; done
```

- [ ] **Step 4: Check it in the browser pane**

Start the `trivia` preview. Use tabs for the host (`localhost:8765`), the TV (`localhost:8765/screen.html`) and one phone (`<laptop ip>:8765/play.html`). Check each of these:
1. Before the click, the TV shows "▶ Start TV screen". After it, the TV follows the host on setup (big QR and players), the Round 1 intro, and the leaderboard. A small QR code and link sit in the corner after setup.
2. On Music Q1, the host's button reads "▶ Play 30s clip on the TV". Pressing it plays on the TV (`mediaSeq` goes to 1) while the laptop stays silent. ▶ Start timer: in the last 10 seconds the TV and the laptop turn red, and the TV beeps at 0.
3. Before Reveal, `JSON.stringify(V)` on the TV has no answer text. After Reveal and ticking Red's Song and Artist, the TV shows the answers and each team's locked answer.
4. Load a fresh TV, press Play on the host before clicking Start, then click Start: the clip plays.
5. On a Charades question, the host shows the acting team's players under "Who is acting?". Tapping one makes them the actor, and the TV shows "🎭 Red is acting: <name>" but never the prompt.
6. A Daily Double wager screen shows on the TV as "DAILY DOUBLE, Wagering: …" without the question.
7. The Final step shows the podium on the TV and "Saved on the laptop as results/<date>-<game>.json" on the host, and the file exists. Calling `downloadResults()` with `URL.createObjectURL` stubbed gives a CSV that starts `Round,Q,Question,<teams>` then `,,Total,…`.
8. Open the TV at `<laptop ip>:8765/screen.html` (Wi-Fi, so no BroadcastChannel). It follows the host within a second.
9. `read_console_messages` shows no uncaught errors on any tab.

- [ ] **Step 5: Commit**

```bash
cd trivia-night && git add ui.js screen.html index.html && git commit -m "TV screen: shared ui.js, screen.html, and the host publishing to it"
```

---

### Task 4: Phone page: Charades roles, results, standing, countdown

**Files:**
- Modify: `trivia-night/play.html` (7 edits, applied by the script below)

**Interfaces:**
- Consumes: from `/api/state`, `q.role`, `q.result`, `q.label` and `standing` (Task 1).

- [ ] **Step 1: Edit the phone page**

Save this as `/tmp/extras_play_edits.py` and run `python3 /tmp/extras_play_edits.py trivia-night/play.html`. Expected: `7 edits applied`.

```python
"""Phone page (play.html) edits for the game night extras. Run: python3 extras_play_edits.py play.html"""
import sys

EDITS = [
("""#msg{color:var(--red);min-height:1.4em;text-align:center}""", """#msg{color:var(--red);min-height:1.4em;text-align:center}
.timer.low{color:var(--red)}
.big{font-size:26px;font-weight:900;margin-bottom:6px}
.hold{font:inherit;font-weight:800;border:0;border-radius:14px;padding:22px;width:100%;margin-top:10px;color:#1b0a45;background:var(--gold);user-select:none;-webkit-user-select:none;touch-action:none}
.prompt{font-size:30px;font-weight:900;text-align:center;margin-top:12px;min-height:1.3em}"""),
("""  <div class="card hide" id="qcard"><div class="q" id="qtext"></div>""", """  <div class="card hide" id="role"></div>
  <div class="card hide" id="result"></div>
  <div class="card hide" id="qcard"><div class="q" id="qtext"></div>"""),
("""const COLORS = ['#ff4fa3', '#29d3ff', '#ffd23f', '#7cf29a', '#b388ff', '#ff8a4c']; // same order as index.html""",
 """const COLORS = ['#ff4fa3', '#29d3ff', '#ffd23f', '#7cf29a', '#b388ff', '#ff8a4c']; // same order as ui.js
const fmt = n => String(Math.round(n * 10) / 10);
const nth = n => n + (['th', 'st', 'nd', 'rd'][(n % 100 > 10 && n % 100 < 14) || n % 10 > 3 ? 0 : n % 10]);"""),
("""  $('me').textContent = `${st.me.name} · ${st.teams[t]}` + (st.me.captain ? ' · 👑 captain' : '');""",
 """  const sd = st.standing;
  $('me').replaceChildren(el('div', null, `${st.me.name} · ${st.teams[t]}` + (st.me.captain ? ' · 👑 captain' : '')),
    q && q.label ? el('div', 'dim', q.label) : '', sd ? el('div', 'dim', `${sd.name} · ${nth(sd.rank)} · ${fmt(sd.score)} pts`) : '');"""),
("""  show('wait', !live && !done); show('locked', done); show('qcard', live); show('props', live && q.proposals.length > 0);
  $('wait').textContent = q && q.oral ? 'Answer out loud 🎭' : 'Waiting for the next question…';""",
 """  show('wait', !live && !done && !(q && q.role)); show('locked', done); show('qcard', live); show('props', live && q.proposals.length > 0);
  $('wait').textContent = q && q.oral ? 'Answer out loud 🎭' : 'Waiting for the next question…';
  renderRole(q); renderResult(q);"""),
("""function renderJoin() {""", """// Charades: only the actor's phone gets the prompt, and only while the button is held
function renderRole(q) {
  const r = q && q.oral && q.role, card = $('role'), k = JSON.stringify([q && q.key, r]);
  card.classList.toggle('hide', !r);
  if (!r || card.dataset.k === k) return; // unchanged: keep a held button held
  card.dataset.k = k;
  if (r.role !== 'actor') return card.replaceChildren(el('div', 'big', r.role === 'guessing' ? '🗣 Your team is guessing!' : `👀 Watch ${r.team} act`),
    el('div', 'dim', r.role === 'guessing' ? `Shout out your guesses. ${r.actor} is acting.` : `${r.actor} is acting.`));
  const prompt = el('div', 'prompt'), hold = el('button', 'hold', '👆 Hold to see the prompt');
  const peek = on => e => { e.preventDefault(); prompt.textContent = on ? r.prompt : ''; };
  hold.addEventListener('pointerdown', peek(true));
  for (const ev of ['pointerup', 'pointerleave', 'pointercancel']) hold.addEventListener(ev, peek(false));
  hold.addEventListener('contextmenu', e => e.preventDefault());
  card.replaceChildren(el('div', 'big', "🎭 You're acting!"), el('div', 'dim', "Don't let anyone see your screen."), hold, prompt);
}

// after Reveal: how this team did on the question
function renderResult(q) {
  const r = q && q.result;
  $('result').classList.toggle('hide', !r);
  if (!r) return;
  const parts = r.parts.map((got, i) => `${q.parts[i]} ${got ? '✓' : '✗'}`).join(' · ');
  $('result').replaceChildren(r.dd
    ? el('div', 'big', `💥 Daily Double: ${r.dd.outcome === 'right' ? '+' + r.dd.wager : r.dd.outcome === 'wrong' ? '−' + r.dd.wager : 'waiting for the host'}`)
    : el('div', 'big', r.points > 0 ? `✅ +${fmt(r.points)}` : '❌ No points this time'), r.dd ? '' : el('div', 'dim', parts));
}

function renderJoin() {"""),
("""setInterval(() => {
  const q = st && st.q, end = q && (q.phase === 'voting' ? q.voteDeadline : q.deadline);
  $('timer').textContent = end == null ? '' : Math.max(0, Math.ceil(end - st.now - (Date.now() - at) / 1000)) + 's' + (q.phase === 'voting' ? ' to vote' : '');
}, 250);""", """const buzzed = new Set(); // phones vibrate once with 10 seconds left and once at 0, per question
setInterval(() => {
  const q = st && st.q, end = q && (q.phase === 'voting' ? q.voteDeadline : q.deadline);
  const left = end == null ? null : end - st.now - (Date.now() - at) / 1000;
  $('timer').textContent = left == null ? '' : Math.max(0, Math.ceil(left)) + 's' + (q.phase === 'voting' ? ' to vote' : '');
  $('timer').classList.toggle('low', left != null && left > 0 && left <= 10);
  if (left == null || q.phase === 'voting' || q.locked != null) return;
  for (const mark of [10, 0]) if (left <= mark && left > mark - 2 && !buzzed.has(q.key + mark)) {
    buzzed.add(q.key + mark);
    try { if (navigator.vibrate) navigator.vibrate(mark ? 200 : [200, 100, 400]); } catch {}
  }
}, 250);"""),
]

if __name__ == '__main__':
    path = sys.argv[1]
    s = open(path).read()
    for old, new in EDITS:
        assert s.count(old) == 1, 'not found exactly once:\n' + old[:200]
        s = s.replace(old, new)
    open(path, 'w').write(s)
    print(f'{len(EDITS)} edits applied')
```

- [ ] **Step 2: Check that the script parses**

Run: `cd trivia-night && node -e "const s=require('fs').readFileSync('play.html','utf8'); new Function(s.slice(s.lastIndexOf('<script>')+8, s.lastIndexOf('</script>'))); console.log('parses')"`
Expected: `parses`

- [ ] **Step 3: Check it in the browser pane**

Use two phone tabs on different teams (`<laptop ip>:8765/play.html` and `127.0.0.1:8765/play.html`) and check each of these:
1. Under the name, the phone shows "Music · Question 1 of 12" and "Red · 1st · 0 pts".
2. In the last 10 seconds the countdown turns red. Vibration can't be observed in the pane; it's covered by the code reading.
3. After Reveal and ticks, the team's phone shows "✅ +2" with "Song ✓ · Artist ✓ · Year ✗", the other phone shows "❌ No points this time", and the standing updates.
4. Charades with an actor:
   - The actor's phone shows "🎭 You're acting!", and the prompt appears only while the hold button is pressed (pointerdown shows it, pointerup hides it).
   - A teammate's phone shows "🗣 Your team is guessing!".
   - The other team's phone shows "👀 Watch Red act".

- [ ] **Step 4: Commit**

```bash
cd trivia-night && git add play.html && git commit -m "Phones: Charades roles, results after Reveal, standing, red countdown and vibration"
```

---

### Task 5: Editor: paste and export questions

**Files:**
- Modify: `trivia-night/editor.html` (7 edits, applied by the script below)

**Interfaces:**
- Consumes: `h` (Task 3's `ui.js`); `parseSheet`, `sheetToQuestions` and `gameToSheet` (Task 2).

- [ ] **Step 1: Edit the editor**

Save this as `/tmp/extras_editor_edits.py` and run `python3 /tmp/extras_editor_edits.py trivia-night/editor.html`. Expected: `7 edits applied`.

```python
"""Editor (editor.html) edits for the game night extras. Run: python3 extras_editor_edits.py editor.html"""
import sys

EDITS = [
(""".yt{width:320px;max-width:100%;aspect-ratio:16/9;border:0;border-radius:10px}""", """.yt{width:320px;max-width:100%;aspect-ratio:16/9;border:0;border-radius:10px}
dialog{max-width:820px;width:92vw;max-height:88vh;overflow:auto;border-radius:18px;border:1px solid var(--line);background:#150b38;color:#fff}
dialog::backdrop{background:#000a}
textarea{font:14px/1.4 ui-monospace,Menlo,monospace;width:100%;padding:10px;border-radius:10px;border:1px solid var(--line);background:#00000040;color:#fff;margin:8px 0}"""),
("""  <button class="btn ghost" id="del">Delete</button>""", """  <button class="btn ghost" id="del">Delete</button>
  <button class="btn ghost" id="paste" title="Paste rows from Google Sheets, Excel or a CSV file">📋 Paste</button>
  <button class="btn ghost" id="export" title="Download the whole game as a spreadsheet (CSV)">⬇ Export</button>"""),
("""<main id="main"></main>
<script src="game.js"></script>""", """<main id="main"></main>
<dialog id="pdlg"></dialog>
<script src="ui.js"></script>
<script src="game.js"></script>"""),
("""const h = (tag, props = {}, ...kids) => {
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
""", ""),
("""  $('dup').disabled = $('del').disabled = !G;""", """  $('dup').disabled = $('del').disabled = $('paste').disabled = $('export').disabled = !G;"""),
("""      h('span', { class: 'sp' }),
""", """      h('span', { class: 'sp' }),
      h('button', { class: 'btn ghost mini', title: 'Paste rows from Google Sheets, Excel or a CSV file', onclick: () => pasteDialog(c) }, '📋 Paste questions'),
"""),
("""$('pick').onchange = """, """// 📋 Paste: rows copied from Google Sheets / Excel, or a CSV file. cat = the category to fill, or null for the game bar (rows pick their category from a Category column)
function pasteDialog(cat) {
  const d = $('pdlg'), info = h('div', { class: 'note' }), probs = h('div', { class: 'err' });
  const box = h('textarea', { rows: 10, placeholder: 'Paste rows here. The first row names the columns, for example:\\nQuestion\\tSong\\tArtist\\tYear\\tYouTube' });
  const byTitle = t => G.categories.find(c => c.title.trim().toLowerCase() === String(t || '').trim().toLowerCase());
  const usual = c => { const n = {}; (c ? c.questions : []).forEach(q => { if (q.media) n[q.media.type] = (n[q.media.type] || 0) + 1; }); return Object.keys(n).sort((a, b) => n[b] - n[a])[0] || 'video'; };
  let found = { items: [], problems: [] };
  const add = h('button', { class: 'btn pink', disabled: true, onclick: () => {
    found.items.forEach(({ category, question }) => {
      let c = cat || byTitle(category);
      if (!c) { c = { ...blankCat(), title: category || 'Pasted questions' }; G.categories.push(c); }
      if (c.points.rule === 'tiers') question.tier = question.tier || 'Easy';
      c.questions.push(question); shown.add(c);
    });
    d.close(); draw();
  } }, 'Add questions');
  box.addEventListener('input', () => {
    found = sheetToQuestions(parseSheet(box.value), t => (cat || byTitle(t) || { kind: 'questions' }).kind, t => usual(cat || byTitle(t)));
    const n = found.items.length, where = cat ? cat.title : [...new Set(found.items.map(i => i.category || 'Pasted questions'))].join(', ');
    info.replaceChildren(n ? `${n} question${n === 1 ? '' : 's'} into ${where}` : 'Nothing to add yet.',
      ...found.items.slice(0, 3).map(i => h('div', {}, `• ${i.question.q} → ${i.question.parts.map(p => p.answer).filter(Boolean).join(' · ')}`)));
    probs.replaceChildren(...found.problems.map(p => h('div', {}, p + ' (not added)')));
    add.disabled = !n;
  });
  d.replaceChildren(h('h2', {}, cat ? `📋 Paste questions into ${cat.title}` : '📋 Paste questions'),
    h('p', { class: 'note' }, 'Copy rows from Google Sheets or Excel (or a CSV file) and paste them below. The first row names the columns: Question, then one column per answer (its header is the answer\\'s label). Optional: Points, Tier, Media (song, video or picture), YouTube, Start, File, Note, Clue' + (cat ? '.' : ', and Category (rows go to that category; a missing one is created).')),
    box, info, probs, h('div', { class: 'row', style: 'margin-top:12px' }, add, h('button', { class: 'btn ghost', onclick: () => d.close() }, 'Cancel')));
  d.showModal(); box.focus();
}
$('paste').onclick = () => pasteDialog(null);
$('export').onclick = () => { // the whole game in the same columns 📋 Paste reads, so it can go out to a spreadsheet and come back
  const a = h('a', { href: URL.createObjectURL(new Blob([gameToSheet(G)], { type: 'text/csv' })), download: (gid || 'game') + '.csv' });
  document.body.append(a); a.click(); a.remove();
};

$('pick').onchange = """),
]

if __name__ == '__main__':
    path = sys.argv[1]
    s = open(path).read()
    for old, new in EDITS:
        assert s.count(old) == 1, 'not found exactly once:\n' + old[:200]
        s = s.replace(old, new)
    open(path, 'w').write(s)
    print(f'{len(EDITS)} edits applied')
```

- [ ] **Step 2: Check that the script parses**

Run: `cd trivia-night && node -e "const s=require('fs').readFileSync('editor.html','utf8'); new Function(s.slice(s.lastIndexOf('<script>')+8, s.lastIndexOf('</script>'))); console.log('parses')"`
Expected: `parses`

- [ ] **Step 3: Check it in the browser pane**

1. **+ New game**, then **📋 Paste questions** on its category, with this text (tab-separated):
   ```
   Question	Song	Artist	YouTube	Media
   Name it	Toxic	Britney Spears	https://youtu.be/LOZuxwVk7TU?t=30	song
   And this one	Hey Ya!	OutKast
   	no question row
   Bad link	x		https://vimeo.com/5
   ```
   The preview reads "2 questions into New category" and lists "Row 4: no question (not added)" and "Row 5: … isn't a YouTube link (not added)". **Add questions** adds 2 questions, and the first is a song with `LOZuxwVk7TU` starting at 30.
2. **⬇ Export** (with `URL.createObjectURL` stubbed) gives `game.csv`, starting `Category,Question,Points,Tier,Media,YouTube,Start,File,Note,Clue,Song,Artist`.
3. A new game, **📋 Paste** in the game bar, the exported text pasted in, then **Add questions**: the categories and questions match the original, apart from the question IDs.
4. Existing editing still works: the editor now uses `h` from `ui.js`. `read_console_messages` shows no uncaught errors.

- [ ] **Step 4: Commit**

```bash
cd trivia-night && git add editor.html && git commit -m "Editor: paste questions from a spreadsheet, export a game as CSV"
```

---

### Task 6: End-to-end check

**Files:** none changed unless a check fails (then fix it in the file at fault and re-run).

- [ ] **Step 1: Run both suites**

Run: `cd trivia-night && python3 test_server.py && node test_game.js`
Expected: `44 checks passed` then `19 checks passed`

- [ ] **Step 2: Play a short night with every screen open**

Open the host, the TV (same laptop, started), and two phones on different teams. Play:
- a Music question: Play on the TV, a timer running into the red, a proposal, Reveal and ticks;
- a Daily Double;
- a Charades question with an actor;
- the Final step.

Confirm that every check in Tasks 3–5 still holds together, and that there are no uncaught errors on any tab.

- [ ] **Step 3: Clean up**

On the host, Reset everything. Delete `results/` from the test (it's ignored by git anyway). Confirm that `git status` is clean apart from ignored files.
