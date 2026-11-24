# Starter Games, Category Import and Polish Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship 20 ready-to-play starter games, plus:
- import categories between games;
- share whole games, media included, as `.zip` files;
- a practice question, a fastest-correct bonus and a TV text-size control;
- the remaining polish fixes;
- a README demo GIF.

**Architecture:**
- **Server:** starter games are read-only JSON templates in `starters/`, which the server lists and serves next to `games/`. Game zips are built and unpacked with the standard library `zipfile`, with strict path checks.
- **Bonus:** proposals carry the server's time, and a locked answer keeps its time (`at`). `game.js` `fastestTeam` picks the bonus team, and it's stored per question in the host's results.
- **Pages:** the practice question is a `practiceRound()` the host puts first.
- **Starter games:** written to a fixed JSON format, then tidied by `tools/finish_starter.py`, clip-checked by `tools/check_clips.py --strict`, and fact-checked by a separate review pass.

**Tech Stack:** Python 3 standard library, vanilla HTML/CSS/JS; Node only for `test_game.js`.

**Spec:** `docs/superpowers/specs/2026-11-24-starter-games-and-polish-design.md`

## Global Constraints

- No installs. The game must run with `python3 server.py` alone.
- Starter games can't be changed or deleted through the server. Saving one is refused with "Starter games can't be changed. Duplicate it to make your own copy."
- Zip import never writes outside `media/` and `games/`, never overwrites a different file, and accepts only the media extensions `UPLOAD_EXTS`.
- **Every starter game:**
  - has exactly 4 categories of 10 questions, each with an id;
  - passes `check_game`;
  - has every YouTube clip pass `tools/check_clips.py --strict`;
  - has been through an independent fact-check pass with all findings resolved.
- **Starter content** is family-friendly, factually stable, has one clear answer per question, and ships no image or audio files.
- Match the existing style: the `h()` helper and dense one-line JS; short Python functions.
- Branch: `starter-games-and-polish`.

## Review Focus

- **Wrong or ambiguous trivia answers** are the biggest risk to a real night. Each starter game gets an independent fact-check (Tasks 5–24, step 4). The final review spot-checks 10 random questions per game.
- **Zip paths** (`../`, absolute paths, odd extensions, clashing names) must stay inside `media/`. Test: `test_unsafe_or_broken_game_zips_are_refused`, and the clash case in `test_a_game_zip_carries_its_media_and_imports_as_a_new_game` (Task 1).
- **Bonus fairness:** it's based only on the server's clock. An updated answer counts from the update, captain mode uses the picked answer's time, and teams with no answer never win it. Tests: `test_proposals_and_locked_answers_carry_their_time` (Task 1) and `the fastest fully correct team gets the bonus` (Task 2).
- **Starter games stay read-only** even if the editor's disabled Save is bypassed. Test: `test_starter_games_are_listed_after_your_own_and_are_read_only` (Task 1).
- **Clips that stop working** after shipping: the README tells hosts to run `python3 tools/check_clips.py` before a night (Task 25), and Task 26 runs it.

## Spec deviations

- `tools/check_clips.py` checks by default only that a clip still plays (exists and can be embedded). `--strict` also requires the title to name the song or film, and is used when writing starter games. Scene clips such as "Barney Stinson - Legendary" are legitimate but don't name the show.
- `tools/finish_starter.py` (not in the spec) tidies a written starter game: it runs the editor's checks, requires 4 × 10, and adds question ids.
- The play button shows ▶ Play (resume), ⏸ Pause and ⏮ Restart. Restart is sent to the TV as its own command.
- Round numbers ("Round 1 of 7") don't count the practice question, on the host or the TV.

---

### Task 1: Server: starter games, game zips, answer times

**Files:**
- Modify: `trivia-night/server.py` (15 edits)
- Test: `trivia-night/test_server.py`

**Interfaces:**
- Produces:
  - `list_games(folder, starters=None)` returns your games, then `{id: 'starter-<slug>', starter: True, …}`. The route passes `STARTERS`.
  - `read_game(gid, folder, starters)`.
  - `write_game` and `delete_game` refuse `starter-` ids.
  - `new_game_id` never returns a `starter-` id.
  - `safe_media_path(p)`, `media_files(g, media)`, `game_zip(gid, folder, starters, media) -> bytes`, and `import_zip(data, folder, media) -> {id, media, skipped}`.
  - Routes: `GET /api/game/zip?id=` (download) and `POST /api/game/import` (raw zip body). Both are laptop-only.
  - Proposals gain `t`, and locked answers gain `at`, which `host_view` includes.
- Constants: `MEDIA`, `STARTERS`, `MAX_ZIP`, `SAFE_PART`.

- [ ] **Step 1: Write the failing tests**

Apply this patch (from `trivia-night/`: save it, then `git apply`):

```diff
diff --git a/test_server.py b/test_server.py
index 1bebea0..ac27f0b 100644
--- a/test_server.py
+++ b/test_server.py
@@ -1,6 +1,6 @@
 """Checks for the phone-answer rules in server.py. Run: python3 test_server.py"""
-import io, json, os, re, tempfile
-from server import MAX_UPLOAD, Nope, check_game, save_results, screen_view, set_actor, set_view, store_upload, delete_game, fresh, is_host, list_games, read_game, upload_name, write_game, handle, host_view, join, load, move, propose, save, set_question, setup, team_view, tick, timer, vote
+import io, json, os, re, tempfile, zipfile
+from server import MAX_UPLOAD, STARTERS, Nope, check_game, game_zip, import_zip, save_results, screen_view, set_actor, set_view, store_upload, delete_game, fresh, is_host, list_games, read_game, upload_name, write_game, handle, host_view, join, load, move, propose, save, set_question, setup, team_view, tick, timer, vote
 
 
 def game(mode='live', teams=('Red', 'Blue')):
@@ -171,7 +171,7 @@ def test_moving_players_and_captains():
 
 def test_host_view_shows_counts_not_answers_before_lock():
     S = game(); a = add(S, 'Ann', 0); start(S); say(S, a, 'A', '')
-    assert handle(S, host_view, {}, 2)['answers']['0.0']['0'] == {'n': 1, 'locked': None}
+    assert handle(S, host_view, {}, 2)['answers']['0.0']['0'] == {'n': 1, 'locked': None, 'at': None}
 
 
 def test_save_and_load_round_trip():
@@ -450,6 +450,86 @@ def test_results_are_saved_once_per_night():
     assert nope(lambda: save_results({'game': 'g', 'results': 'x' * (3 * 1024 * 1024)}, folder)) == 'The results are too big to save (over 2 MB)'
 
 
+# ---------- starter games, game zips, answer times ----------
+def test_proposals_and_locked_answers_carry_their_time():
+    S = game(); a, b = add(S, 'Ann', 0), add(S, 'Bob', 1); start(S)
+    say(S, a, 'A', '', now=5); say(S, a, 'A2', '', now=8)  # updating an answer counts from the update
+    say(S, b, 'B', '', now=7)
+    tick(S, 61)
+    assert S['answers']['0.0']['0']['at'] == 8 and S['answers']['0.0']['1']['at'] == 7
+    assert handle(S, host_view, {}, 62)['answers']['0.0']['1'] == {'n': 1, 'locked': ['B', ''], 'at': 7}
+
+
+def starter_folders():
+    games, starters = tempfile.mkdtemp(), tempfile.mkdtemp()
+    with open(os.path.join(starters, '80s-night.json'), 'w') as f:
+        json.dump({**good_game(), 'title': '80s Night'}, f)
+    write_game({'game': {**good_game(), 'title': 'Zebra Quiz'}}, games)
+    return games, starters
+
+
+def test_starter_games_are_listed_after_your_own_and_are_read_only():
+    games, starters = starter_folders()
+    listed = list_games(games, starters)
+    assert [(g['id'], g.get('starter', False)) for g in listed] == [('zebra-quiz', False), ('starter-80s-night', True)]
+    assert read_game('starter-80s-night', games, starters)['title'] == '80s Night'
+    assert nope(lambda: write_game({'id': 'starter-80s-night', 'game': good_game()}, games)) == "Starter games can't be changed. Duplicate it to make your own copy."
+    assert nope(lambda: delete_game({'id': 'starter-80s-night'}, games)) == "Starter games can't be deleted."
+    assert write_game({'game': {**good_game(), 'title': 'Starter quiz'}}, games)['id'] == 'my-starter-quiz'
+
+
+def test_a_game_zip_carries_its_media_and_imports_as_a_new_game():
+    games, starters = starter_folders()
+    media = tempfile.mkdtemp(); os.makedirs(os.path.join(media, 'uploads')); os.makedirs(os.path.join(media, 'price'))
+    for p, body in (('uploads/1a2b3c4d-up.mp4', b'video'), ('price/eggs.jpg', b'eggs'), ('price/eggs-reveal.png', b'reveal')):
+        with open(os.path.join(media, p), 'wb') as f:
+            f.write(body)
+    g = good_game(); g['categories'][1]['questions'][0]['media'] = {'type': 'image', 'youtube': [], 'start': 0, 'file': 'price/eggs'}
+    gid = write_game({'game': g}, games)['id']
+    data = game_zip(gid, games, starters, media)
+    assert sorted(zipfile.ZipFile(io.BytesIO(data)).namelist()) == ['game.json', 'media/price/eggs-reveal.png', 'media/price/eggs.jpg', 'media/uploads/1a2b3c4d-up.mp4']
+    other_games, other_media = tempfile.mkdtemp(), tempfile.mkdtemp()
+    os.makedirs(os.path.join(other_media, 'price'))
+    with open(os.path.join(other_media, 'price/eggs.jpg'), 'wb') as f:
+        f.write(b'different eggs')  # a clash: the imported picture gets its own name
+    out = import_zip(data, other_games, other_media)
+    assert out['media'] == 3 and out['skipped'] == 0
+    got = read_game(out['id'], other_games)
+    moved = got['categories'][1]['questions'][0]['media']['file']
+    assert re.fullmatch(r'uploads/[0-9a-f]{8}-eggs\.jpg', moved), moved
+    with open(os.path.join(other_media, moved), 'rb') as f:
+        assert f.read() == b'eggs'
+    with open(os.path.join(other_media, 'uploads/1a2b3c4d-up.mp4'), 'rb') as f:
+        assert f.read() == b'video'
+
+
+def test_unsafe_or_broken_game_zips_are_refused():
+    def zipped(files):
+        buf = io.BytesIO()
+        with zipfile.ZipFile(buf, 'w') as z:
+            for n, body in files.items():
+                z.writestr(n, body)
+        return buf.getvalue()
+    games, media = tempfile.mkdtemp(), tempfile.mkdtemp()
+    assert nope(lambda: import_zip(b'not a zip', games, media)) == "That isn't a game file (.zip)"
+    assert nope(lambda: import_zip(zipped({'media/x.mp3': 'x'}), games, media)) == 'The file has no readable game.json'
+    assert nope(lambda: import_zip(zipped({'game.json': '{"title": ""}'}), games, media)).startswith('The game needs a title')
+    out = import_zip(zipped({'game.json': json.dumps(good_game()), 'media/../../evil.mp3': 'x', '/abs.mp3': 'x', 'media/run.sh': 'x', 'media/ok.mp3': 'x'}), games, media)
+    assert (out['media'], out['skipped']) == (1, 3)
+    assert sorted(os.listdir(media)) == ['ok.mp3']
+
+
+def test_shipped_starter_games_are_complete():
+    for name in sorted(os.listdir(STARTERS)) if os.path.isdir(STARTERS) else []:
+        if name.endswith('.json'):
+            with open(os.path.join(STARTERS, name)) as f:
+                g = json.load(f)
+            check_game(g)
+            assert [len(c['questions']) for c in g['categories']] == [10, 10, 10, 10], name
+            ids = [q.get('id') for c in g['categories'] for q in c['questions']]
+            assert all(ids) and len(set(ids)) == 40, name
+
+
 if __name__ == '__main__':
     tests = [f for n, f in sorted(globals().items()) if n.startswith('test_')]
     for f in tests:
```

- [ ] **Step 2: Run them to verify they fail**

Run: `cd trivia-night && python3 test_server.py`
Expected: `ImportError: cannot import name 'STARTERS' from 'server'`

- [ ] **Step 3: Edit the server**

Save as `/tmp/sg_server_edits.py` and run `python3 /tmp/sg_server_edits.py trivia-night/server.py`. Expected: `15 edits applied`.

```python
"""server.py edits: starter games, game zips, proposal/lock times. Run: python3 sg_server_edits.py server.py"""
import sys

EDITS = [
("""import json, os, re, secrets, socket, threading, time, traceback""",
 """import io, json, os, re, secrets, socket, threading, time, traceback, zipfile"""),

# proposal and lock times (for the fastest-correct bonus)
("""def choose(S, a, team):
    ps = a['proposals']
    if not ps:
        return 'none'
    if S['mode'] == 'captain':
        cap = S['teams'][team]['captain'] if team < len(S['teams']) else None
        p = next((p for p in ps if p['id'] == a['picked']), None) or next((p for p in ps if p['by'] == cap), None) or ps[0]
    else:
        n = Counter(a['votes'].values())
        p = max(ps, key=lambda p: n[p['id']])  # max keeps the first of equals, i.e. the earliest proposal
    return p['parts']""", """def choose(S, a, team):
    \"\"\"The proposal that becomes the team's answer, or None when it proposed nothing.\"\"\"
    ps = a['proposals']
    if not ps:
        return None
    if S['mode'] == 'captain':
        cap = S['teams'][team]['captain'] if team < len(S['teams']) else None
        return next((p for p in ps if p['id'] == a['picked']), None) or next((p for p in ps if p['by'] == cap), None) or ps[0]
    n = Counter(a['votes'].values())
    return max(ps, key=lambda p: n[p['id']])  # max keeps the first of equals, i.e. the earliest proposal"""),
("""            if a['locked'] is None and (ph == 'locked' or len(a['proposals']) < 2):
                a['locked'] = choose(S, a, team)""", """            if a['locked'] is None and (ph == 'locked' or len(a['proposals']) < 2):
                p = choose(S, a, team)
                a['locked'], a['at'] = (p['parts'], p.get('t')) if p else ('none', None)  # at: when the chosen answer was proposed"""),
("""    if mine:
        mine['parts'] = parts  # same id, so votes for it carry over
    else:
        a['proposals'].append({'id': secrets.token_hex(4), 'by': pid, 'name': p['name'], 'parts': parts})""",
 """    if mine:
        mine['parts'], mine['t'] = parts, now  # same id, so votes for it carry over
    else:
        a['proposals'].append({'id': secrets.token_hex(4), 'by': pid, 'name': p['name'], 'parts': parts, 't': now})"""),
("""            'answers': {k: {t: {'n': len(a['proposals']), 'locked': a['locked']} for t, a in v.items()} for k, v in S['answers'].items()}}""",
 """            'answers': {k: {t: {'n': len(a['proposals']), 'locked': a['locked'], 'at': a.get('at')} for t, a in v.items()} for k, v in S['answers'].items()}}"""),

# starter games: read-only templates in starters/, listed after the host's own games
("""UPLOADS = os.path.join(HERE, 'media', 'uploads')""", """UPLOADS = os.path.join(HERE, 'media', 'uploads')
MEDIA = os.path.join(HERE, 'media')
STARTERS = os.path.join(HERE, 'starters')
MAX_ZIP = 300 * 1024 * 1024
SAFE_PART = re.compile(r'[A-Za-z0-9._-]+')"""),
("""def new_game_id(folder, title):
    base = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')[:55] or 'game'""",
 """def new_game_id(folder, title):
    base = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')[:55] or 'game'
    if base.startswith('starter-'):  # that prefix names the read-only starter games
        base = 'my-' + base"""),
("""def list_games(folder=GAMES):
    out = []
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        gid = name[:-5]
        if not name.endswith('.json') or not GAME_ID.fullmatch(gid):
            continue
        try:
            with open(os.path.join(folder, name)) as f:
                g = json.load(f)
            check_game(g)  # a file edited by hand into a shape the host can't play counts as broken too
            out.append({'id': gid, 'title': g['title'], 'categories': len(g['categories']),
                        'questions': sum(len(c['questions']) for c in g['categories'])})
        except (OSError, ValueError, Nope) as e:
            out.append({'id': gid, 'title': f'⚠ {gid} (can\\'t be read)', 'broken': True, 'error': str(e)})
    return sorted(out, key=lambda g: str(g['title']).lower())""", """def list_games(folder=GAMES, starters=None):
    \"\"\"The host's own games (sorted by title), then the starter games when a starters folder is given.\"\"\"
    def scan(where, prefix):
        out = []
        for name in sorted(os.listdir(where)) if where and os.path.isdir(where) else []:
            gid = prefix + name[:-5]
            if not name.endswith('.json') or not GAME_ID.fullmatch(gid):
                continue
            try:
                with open(os.path.join(where, name)) as f:
                    g = json.load(f)
                check_game(g)  # a file edited by hand into a shape the host can't play counts as broken too
                out.append({'id': gid, 'title': g['title'], 'categories': len(g['categories']),
                            'questions': sum(len(c['questions']) for c in g['categories']), **({'starter': True} if prefix else {})})
            except (OSError, ValueError, Nope) as e:
                out.append({'id': gid, 'title': f'⚠ {gid} (can\\'t be read)', 'broken': True, 'error': str(e)})
        return sorted(out, key=lambda g: str(g['title']).lower())
    return scan(folder, '') + scan(starters, 'starter-')"""),
("""def read_game(gid, folder=GAMES):
    path = game_path(folder, gid)""", """def read_game(gid, folder=GAMES, starters=STARTERS):
    path = game_path(folder, gid)
    if gid.startswith('starter-'):
        path = os.path.join(starters, gid[len('starter-'):] + '.json')"""),
("""    g = d.get('game')
    check_game(g)
    give_ids(g)""", """    g = d.get('game')
    if str(d.get('id') or '').startswith('starter-'):
        raise Nope("Starter games can't be changed. Duplicate it to make your own copy.", 400)
    check_game(g)
    give_ids(g)"""),
("""def delete_game(d, folder=GAMES):
    path = game_path(folder, d.get('id'))""", """def delete_game(d, folder=GAMES):
    path = game_path(folder, d.get('id'))
    if d['id'].startswith('starter-'):
        raise Nope("Starter games can't be deleted.", 400)"""),

# a whole game as one .zip: game.json plus the media files it uses
("""def store_upload(stream, size, name, folder=UPLOADS):""", """def safe_media_path(p):
    \"\"\"A path under media/ that can't escape it and has a media file extension.\"\"\"
    parts = str(p).split('/')
    return all(SAFE_PART.fullmatch(x) and x not in ('.', '..') for x in parts) and os.path.splitext(p)[1][1:].lower() in UPLOAD_EXTS


def media_files(g, media=MEDIA):
    \"\"\"The files under media/ that a game uses: names with an extension as they are; names without one in any media
    extension, plus their -reveal pictures.\"\"\"
    out = set()
    for c in g['categories']:
        for q in c['questions']:
            name = (q.get('media') or {}).get('file')
            if not name:
                continue
            tries = [name] if os.path.splitext(name)[1] else [f'{n}.{e}' for n in (name, name + '-reveal') for e in UPLOAD_EXTS]
            out.update(p for p in tries if safe_media_path(p) and os.path.isfile(os.path.join(media, p)))
    return sorted(out)


def game_zip(gid, folder=GAMES, starters=STARTERS, media=MEDIA):
    g = read_game(gid, folder, starters)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('game.json', json.dumps(g, ensure_ascii=False, indent=1))
        for p in media_files(g, media):
            z.write(os.path.join(media, p), 'media/' + p)
    return buf.getvalue()


def import_zip(data, folder=GAMES, media=MEDIA):
    \"\"\"Unpack a shared game: check game.json, copy its media in (a clash with a different file gets a new name in
    uploads/), save the game under a new id. Unsafe or unknown members are skipped and counted.\"\"\"
    if len(data) > MAX_ZIP:
        raise Nope('That file is too big (over 300 MB)', 413)
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise Nope("That isn't a game file (.zip)", 400)
    with z:
        try:
            g = json.loads(z.read('game.json'))
        except (KeyError, ValueError):
            raise Nope('The file has no readable game.json', 400)
        check_game(g)
        renamed, added, skipped = {}, 0, 0
        for info in z.infolist():
            if info.filename == 'game.json' or info.is_dir():
                continue
            p = info.filename[len('media/'):] if info.filename.startswith('media/') else ''
            if not safe_media_path(p) or info.file_size > MAX_UPLOAD:
                skipped += 1
                continue
            body, dest = z.read(info), os.path.join(media, p)
            if os.path.exists(dest):
                with open(dest, 'rb') as f:
                    if f.read() == body:
                        continue  # already here
                renamed[p] = f'uploads/{secrets.token_hex(4)}-{os.path.basename(p)}'
                dest = os.path.join(media, renamed[p])
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, 'wb') as f:
                f.write(body)
            added += 1
    for c in g['categories']:
        for q in c['questions']:
            m = q.get('media') or {}
            hit = m.get('file') and (renamed.get(m['file']) or next((v for k, v in renamed.items() if os.path.splitext(k)[0] == m['file']), None))
            if hit:
                m['file'] = hit
    return {'id': write_game({'game': g}, folder)['id'], 'media': added, 'skipped': skipped}


def store_upload(stream, size, name, folder=UPLOADS):"""),

# routes
("""FILE_GETS = {'/api/games': lambda d: list_games(), '/api/game': lambda d: read_game(d.get('id'))}""",
 """FILE_GETS = {'/api/games': lambda d: list_games(GAMES, STARTERS), '/api/game': lambda d: read_game(str(d.get('id'))),
             '/api/game/zip': lambda d: (game_zip(str(d.get('id'))), str(d.get('id')) + '.zip')}"""),
("""        if u.path == '/api/upload':
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            return self.files(lambda: store_upload(self.rfile, int(self.headers.get('Content-Length') or 0), q.get('name', '')))""",
 """        if u.path == '/api/upload':
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            return self.files(lambda: store_upload(self.rfile, int(self.headers.get('Content-Length') or 0), q.get('name', '')))
        if u.path == '/api/game/import':
            return self.files(lambda: import_zip(self.read_body(MAX_ZIP)))"""),
("""            out, status = fn(), 200
        except Nope as e:
            out, status = {'error': str(e)}, e.status
        except Exception:
            traceback.print_exc()
            out, status = {'error': 'Bad request'}, 400
        self.send_json(status, json.dumps(out, ensure_ascii=False).encode())""",
 """            out, status = fn(), 200
        except Nope as e:
            out, status = {'error': str(e)}, e.status
        except Exception:
            traceback.print_exc()
            out, status = {'error': 'Bad request'}, 400
        if isinstance(out, tuple):  # (bytes, file name): a download, not JSON
            body, name = out
            self.send_response(200)
            self.send_header('Content-Type', 'application/zip')
            self.send_header('Content-Disposition', f'attachment; filename="{name}"')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            return self.wfile.write(body)
        self.send_json(status, json.dumps(out, ensure_ascii=False).encode())

    def read_body(self, limit):
        size = int(self.headers.get('Content-Length') or 0)
        if size <= 0:
            raise Nope('The file is empty', 400)
        if size > limit:
            raise Nope(f'That file is too big (over {limit // 1024 // 1024} MB)', 413)
        data = self.rfile.read(size)
        if len(data) < size:
            raise Nope('The upload was cut off', 400)
        return data"""),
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

- [ ] **Step 4: Run the tests to verify they pass**

Run: `cd trivia-night && python3 test_server.py`
Expected: `49 checks passed`

- [ ] **Step 5: Commit**

```bash
cd trivia-night && git add server.py test_server.py && git commit -m "Server: starter games, game zips, answer times"
```

---

### Task 2: Game logic: fastest bonus, practice round, TV scale, paste fixes

**Files:**
- Modify: `trivia-night/game.js` (9 edits)
- Test: `trivia-night/test_game.js`

**Interfaces:**
- Produces:
  - `fastestTeam(Q, res, at) -> team | null`.
  - `scoreResults` adds +1 for `res.bonus`.
  - `questionResults` gives the bonus team `{points: …+1, bonus: true}`.
  - `practiceRound()`.
  - `screenView` gains `scale` and `round.practice`, and round `n`/`of` ignore the practice round.
  - `parseSheet` understands `;` CSVs and stray quotes.
  - `sheetToQuestions` also returns `answerColumns`.

- [ ] **Step 1: Write the failing tests**

Apply this patch:

```diff
diff --git a/test_game.js b/test_game.js
index c44541b..ac82f8a 100644
--- a/test_game.js
+++ b/test_game.js
@@ -1,6 +1,6 @@
 // Checks for game.js. Run: node test_game.js
 const assert = require('assert');
-const { pointsFor, scoringText, youtubeId, youtubeStart, gameToRounds, scoreResults, migrateResults, newQuestionId, screenView, parseSheet, sheetToQuestions, gameToSheet } = require('./game.js');
+const { pointsFor, scoringText, youtubeId, youtubeStart, gameToRounds, scoreResults, migrateResults, newQuestionId, screenView, parseSheet, sheetToQuestions, gameToSheet, questionResults, fastestTeam } = require('./game.js');
 
 const tests = {
   'points follow the category rule unless a question overrides them'() {
@@ -169,6 +169,29 @@ const tests = {
     assert.strictEqual(tie.tied, true);
     assert.deepStrictEqual(tie.standings.map(s => s.rank), [3, 1, 1]); // tied teams share a rank number
   },
+  'the fastest fully correct team gets the bonus'() {
+    const Q = { points: 4, parts: [{}, {}] };
+    const res = { ticks: [[0, 1, 2], [0, 1]], dd: { entries: { 1: { wager: 2 } } } }; // 0 and 1 got both parts, 1 wagered, 2 got one part
+    assert.strictEqual(fastestTeam(Q, res, [30, 10, 5]), 0); // 1 was quicker but wagered; 2 was quickest but only half right
+    assert.strictEqual(fastestTeam(Q, { ticks: [[0, 2], [0, 2]] }, [9, null, 9]), 0); // same time: the lower team number
+    assert.strictEqual(fastestTeam(Q, { ticks: [[0], [0]] }, [null]), null); // no lock time, no bonus
+    assert.strictEqual(fastestTeam({ ...Q, mode: 'one' }, { ticks: [[0], [0]] }, [1]), null); // closest-number questions never get it
+  },
+  'the bonus adds a point and shows in the results'() {
+    const rounds = [{ questions: [{ id: 'q', points: 4, parts: [{}, {}] }] }];
+    const res = { q: { ticks: [[0, 1], [0]], bonus: 0 } };
+    assert.deepStrictEqual(scoreResults(res, rounds, 2), [5, 2]);
+    assert.deepStrictEqual(questionResults(rounds[0].questions[0], res.q, 2)[0], { parts: [true, true], points: 5, bonus: true });
+  },
+  'pasted text with semicolons or stray quote marks is read as people mean it'() {
+    assert.deepStrictEqual(parseSheet('Question;Answer\nCapital of France?;Paris'), [['Question', 'Answer'], ['Capital of France?', 'Paris']]);
+    assert.deepStrictEqual(parseSheet('Question\tAnswer\n"May the Force be with you" - which film?\tStar Wars\n"\tditto'),
+      [['Question', 'Answer'], ['"May the Force be with you" - which film?', 'Star Wars'], ['"', 'ditto']]);
+  },
+  'the paste preview names the answer columns it found'() {
+    const { answerColumns } = sheetToQuestions(parseSheet('Question,Song,Notes,Points\nQ,S,N,1'), () => 'questions');
+    assert.deepStrictEqual(answerColumns, ['Song', 'Notes']);
+  },
 };
 
 let n = 0;
```

- [ ] **Step 2: Run them to verify they fail**

Run: `cd trivia-night && node test_game.js`
Expected: four `FAIL:` lines (`fastestTeam is not a function`, …).

- [ ] **Step 3: Edit `game.js`**

Save as `/tmp/sg_game_edits.py` and run `python3 /tmp/sg_game_edits.py trivia-night/game.js`. Expected: `9 edits applied`.

```python
"""game.js edits: fastest-correct bonus, paste fixes. Run: python3 sg_game_edits.py game.js"""
import sys

EDITS = [
("""  for (const [k, r] of Object.entries(res)) {
    const Q = byId[k];
    if (!Q) continue;""", """  for (const [k, r] of Object.entries(res)) {
    const Q = byId[k];
    if (!Q) continue;
    if (Number.isInteger(r.bonus) && r.bonus < teams) s[r.bonus] += 1; // fastest-correct bonus"""),
("""// Each team's outcome on one question: which answer parts it got, and its points (a Daily Double wager replaces normal points)
function questionResults(Q, res, teams) {
  const pp = Q.points / Q.parts.length, dd = (res.dd && res.dd.entries) || {};
  return Array.from({ length: teams }, (_, t) => {
    const parts = Q.parts.map((_, i) => ((res.ticks || [])[i] || []).includes(t)), e = dd[t];
    return e ? { parts, dd: { wager: e.wager, outcome: e.outcome }, points: e.outcome ? (e.outcome === 'right' ? 1 : -1) * e.wager : 0 }
      : { parts, points: parts.filter(Boolean).length * pp };
  });
}""", """// Each team's outcome on one question: which answer parts it got, and its points (a Daily Double wager replaces normal points)
function questionResults(Q, res, teams) {
  const pp = Q.points / Q.parts.length, dd = (res.dd && res.dd.entries) || {};
  return Array.from({ length: teams }, (_, t) => {
    const parts = Q.parts.map((_, i) => ((res.ticks || [])[i] || []).includes(t)), e = dd[t];
    return e ? { parts, dd: { wager: e.wager, outcome: e.outcome }, points: e.outcome ? (e.outcome === 'right' ? 1 : -1) * e.wager : 0 }
      : res.bonus === t ? { parts, points: parts.filter(Boolean).length * pp + 1, bonus: true }
      : { parts, points: parts.filter(Boolean).length * pp };
  });
}

// Fastest-correct bonus: among teams the host marked right on every answer part (Daily Double wagerers excluded), the one
// whose locked answer was proposed first; at = each team's lock time from the server. Closest-number questions never get it.
function fastestTeam(Q, res, at) {
  if (Q.mode === 'one') return null;
  const dd = (res.dd && res.dd.entries) || {};
  let best = null;
  (at || []).forEach((t0, t) => {
    const right = Q.parts.every((_, i) => ((res.ticks || [])[i] || []).includes(t));
    if (t0 != null && right && !(t in dd) && (best == null || t0 < at[best])) best = t;
  });
  return best;
}"""),
("""function parseSheet(text) {
  const s = String(text || '').replace(/\\r\\n?/g, '\\n'), d = s.split('\\n', 1)[0].includes('\\t') ? '\\t' : ',';
  const rows = []; let row = [], cell = '', quoted = false;
  for (let i = 0; i < s.length; i++) {
    const ch = s[i];
    if (quoted) { if (ch !== '"') cell += ch; else if (s[i + 1] === '"') { cell += '"'; i++; } else quoted = false; }
    else if (ch === '"' && cell === '') quoted = true;""", """function parseSheet(text) {
  const s = String(text || '').replace(/\\r\\n?/g, '\\n'), first = s.split('\\n', 1)[0];
  const d = first.includes('\\t') ? '\\t' : first.split(';').length > first.split(',').length ? ';' : ','; // European Excel saves CSV with ;
  const closes = i => { // a quote opens a quoted cell only if a closing quote ends that cell; otherwise it's just text
    for (let j = i + 1; j < s.length; j++) if (s[j] === '"') { if (s[j + 1] === '"') j++; else return j + 1 === s.length || s[j + 1] === d || s[j + 1] === '\\n'; }
    return false;
  };
  const rows = []; let row = [], cell = '', quoted = false;
  for (let i = 0; i < s.length; i++) {
    const ch = s[i];
    if (quoted) { if (ch !== '"') cell += ch; else if (s[i + 1] === '"') { cell += '"'; i++; } else quoted = false; }
    else if (ch === '"' && cell === '' && closes(i)) quoted = true;"""),
("""// rows (first = header) -> { items: [{ category, question }], problems: ['Row 3: …'] }""",
 """// rows (first = header) -> { items: [{ category, question }], problems: ['Row 3: …'], answerColumns: ['Song', …] }"""),
("""    items.push({ category, question: q });
  });
  return { items, problems };""", """    items.push({ category, question: q });
  });
  return { items, problems, answerColumns: answers.map(([label]) => label) };"""),
("""  questionResults, screenView, parseSheet, sheetToQuestions, gameToSheet };""",
 """  questionResults, fastestTeam, screenView, parseSheet, sheetToQuestions, gameToSheet };"""),
("""  if (R && (st.t === 'intro' || st.t === 'q')) v.round = { title: R.title, emoji: R.emoji, blurb: R.blurb, scoring: R.scoring, n: st.r + 1, of: x.rounds.length, charades: !!R.charades };""",
 """  const real = x.rounds.filter(r => !r.practice); // round numbers don't count the practice question
  if (R && (st.t === 'intro' || st.t === 'q')) v.round = { title: R.title, emoji: R.emoji, blurb: R.blurb, scoring: R.scoring, n: real.indexOf(R) + 1, of: real.length, charades: !!R.charades, practice: !!R.practice };
  v.scale = x.scale || 1; // TV text size, set with A- / A+ on the host"""),
("""// Included categories with questions become the rounds""", """// The warm-up before Round 1: the full phone flow, worth nothing
const practiceRound = () => ({ practice: true, title: 'Practice', emoji: '🧪', blurb: 'A warm-up: try answering on your phone. No points.', scoring: 'No points',
  questions: [{ id: 'practice', q: 'Practice: what colour is a ripe banana?', points: 0, parts: [{ label: 'Answer', answer: 'Yellow' }] }] });

// Included categories with questions become the rounds"""),
("""  questionResults, fastestTeam, screenView, parseSheet, sheetToQuestions, gameToSheet };""",
 """  questionResults, fastestTeam, practiceRound, screenView, parseSheet, sheetToQuestions, gameToSheet };"""),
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

- [ ] **Step 4: Run the tests to verify they pass**

Run: `cd trivia-night && node test_game.js`
Expected: `24 checks passed`

- [ ] **Step 5: Commit**

```bash
cd trivia-night && git add game.js test_game.js && git commit -m "Game logic: fastest bonus, practice round, TV scale, paste fixes"
```

---

### Task 3: Tools: clip checker and starter-game tidier

**Files:**
- Create: `trivia-night/tools/check_clips.py`, `trivia-night/tools/finish_starter.py`

**Interfaces:**
- Produces:
  - `python3 tools/check_clips.py [--strict] [files…]` exits 1 when there are problems.
  - `python3 tools/check_clips.py --find "<search>"` lists candidate YouTube ids with their titles and whether they embed.
  - `python3 tools/finish_starter.py <file>` checks the game, requires 4 × 10, adds ids and rewrites the file.

- [ ] **Step 1: Create `trivia-night/tools/check_clips.py`**

```python
#!/usr/bin/env python3
"""Check every YouTube clip in the games: it must exist, allow embedding, and (for song and film questions) its title must
name the answer. Run before a night to catch clips that have been taken down.

    python3 tools/check_clips.py                  # all games in starters/ and games/: do the clips still play?
    python3 tools/check_clips.py --strict starters/80s-night.json   # also: does each title name the song or film?
    python3 tools/check_clips.py --find "a-ha take on me official video"   # candidate ids for a song or film
"""
import json, os, re, sys, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = {'User-Agent': 'Mozilla/5.0 (trivia-night clip checker)'}


def norm(s):
    return re.sub(r'[^a-z0-9]+', ' ', str(s).lower()).strip()


def oembed(vid):
    """(ok, title or reason) for one YouTube id: 404 = gone, 401/403 = embedding not allowed."""
    url = 'https://www.youtube.com/oembed?format=json&url=' + urllib.parse.quote(f'https://www.youtube.com/watch?v={vid}')
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=15) as r:
            return True, json.load(r).get('title', '')
    except urllib.error.HTTPError as e:
        return False, {404: 'video not found', 401: 'embedding not allowed', 403: 'embedding not allowed'}.get(e.code, f'HTTP {e.code}')
    except OSError as e:
        return False, f'no answer from YouTube ({e})'


def find(query, n=6):
    """Candidate ids for a search, with their titles and whether they embed."""
    url = 'https://www.youtube.com/results?search_query=' + urllib.parse.quote(query)
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=15) as r:
        page = r.read().decode('utf-8', 'replace')
    seen = []
    for vid in re.findall(r'"videoId":"([A-Za-z0-9_-]{11})"', page):
        if vid not in seen:
            seen.append(vid)
    return [(vid, *oembed(vid)) for vid in seen[:n]]


def names(title, answer):
    """Does a clip title name the answer? Ignores case, punctuation, a leading "The" and any subtitle after a colon."""
    t, a = norm(title), norm(answer)
    short = norm(str(answer).split(':')[0])
    return any(w and w in t for w in {a, short, re.sub(r'^the ', '', a), re.sub(r'^the ', '', short)})


def check_file(path, strict=False):
    """Problems found in one game file, as printable lines."""
    with open(path) as f:
        g = json.load(f)
    problems = []
    for c in g['categories']:
        for i, q in enumerate(c['questions'], 1):
            m = q.get('media') or {}
            ids = m.get('youtube') or []
            if not ids:
                continue
            where = f'{os.path.basename(path)} · {c["title"]} · Q{i}'
            want = q['parts'][0].get('answer', '') if strict and m.get('type') in ('audio', 'video') else ''
            good = 0
            for vid in ids:
                ok, title = oembed(vid)
                if not ok:
                    problems.append(f'{where}: {vid} {title}')
                elif want and not names(title, want):
                    problems.append(f'{where}: {vid} title "{title}" doesn\'t name "{q["parts"][0]["answer"]}"')
                else:
                    good += 1
            if not good:
                problems.append(f'{where}: no working clip')
    return problems


def main(args):
    if args[:1] == ['--find']:
        for vid, ok, title in find(' '.join(args[1:])):
            print(vid, 'OK ' if ok else 'NO ', title)
        return 0
    strict = '--strict' in args
    args = [a for a in args if a != '--strict']
    files = args or [os.path.join(d, n) for d in (os.path.join(HERE, 'starters'), os.path.join(HERE, 'games')) if os.path.isdir(d)
                     for n in sorted(os.listdir(d)) if n.endswith('.json')]
    problems = [p for f in files for p in check_file(f, strict)]
    print('\n'.join(problems) if problems else f'All clips OK in {len(files)} game(s)')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
```

- [ ] **Step 2: Create `trivia-night/tools/finish_starter.py`**

```python
#!/usr/bin/env python3
"""Tidy a hand-written starter game: check it like the editor's Save does, require 4 categories of 10 questions, give every
question a permanent id, and write it back in the same format the editor saves.

    python3 tools/finish_starter.py starters/80s-night.json
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from server import Nope, check_game, give_ids  # noqa: E402


def finish(path):
    with open(path) as f:
        g = json.load(f)
    check_game(g)
    sizes = [len(c['questions']) for c in g['categories']]
    if sizes != [10, 10, 10, 10]:
        raise Nope(f'A starter game has 4 categories of 10 questions; this one has {sizes}')
    give_ids(g)
    with open(path, 'w') as f:
        f.write(json.dumps(g, ensure_ascii=False, indent=1) + '\n')
    return sum(sizes)


if __name__ == '__main__':
    try:
        for p in sys.argv[1:]:
            print(f'{p}: OK, {finish(p)} questions')
    except Nope as e:
        sys.exit(f'{p}: {e}')
```

- [ ] **Step 3: Check them**

Run:
```bash
cd trivia-night && python3 tools/check_clips.py games/2000s-trivia-night.json; python3 tools/check_clips.py --find "a-ha take on me official video"
```

Expected: `All clips OK in 1 game(s)`, then several lines of `<id> OK  <title>` that include a-ha. These need internet. If YouTube can't be reached, note it in the ledger, and check the tools again before Task 5.

- [ ] **Step 4: Commit**

```bash
cd trivia-night && git add tools && git commit -m "Tools: YouTube clip checker and starter-game tidier"
```

---

### Task 4: Pages: practice question, bonus, TV size, import/share, polish

**Files:**
- Modify: `trivia-night/ui.js` (8 edits), `trivia-night/index.html` (20), `trivia-night/screen.html` (7), `trivia-night/play.html` (4), `trivia-night/editor.html` (6)

**Interfaces:**
- Consumes: `practiceRound`, `fastestTeam` and `screenView` `scale` (Task 2); `/api/games` `starter`, `/api/game/zip`, `/api/game/import` and answer `at` (Task 1).
- Produces:
  - Host state gains `S.practice`, `S.fastBonus` and `S.tvScale`.
  - Media commands gain `restart`.
  - `ui.js` gains `audioCtx()` and `playLabel(onTv)`.

- [ ] **Step 1: Apply the five edit scripts**

Save each script below as `/tmp/<name>.py`, then run:

```bash
cd trivia-night && python3 /tmp/sg_ui_edits.py ui.js && python3 /tmp/sg_index_edits.py index.html && python3 /tmp/sg_screen_edits.py screen.html && python3 /tmp/sg_play_edits.py play.html && python3 /tmp/sg_editor_edits.py editor.html
```

Expected: `8`, `20`, `7`, `4` and `6 edits applied`.

`sg_ui_edits.py`:
```python
"""ui.js edits: one shared sound player, Play resumes, Restart, refreshable play label. Run: python3 sg_ui_edits.py ui.js"""
import sys

EDITS = [
("""function beep() { try { const c = new AudioContext(), o = c.createOscillator(); o.connect(c.destination); o.frequency.value = 880; o.start(); o.stop(c.currentTime + .6); } catch {} }""",
 """// one sound player for the whole page; a click calls audioCtx().resume() so browsers (Safari especially) let it play later
let actx;
const audioCtx = () => actx ??= new (window.AudioContext || window.webkitAudioContext)();
addEventListener('pointerdown', () => { try { audioCtx().resume(); } catch {} }, { once: true });
function beep() { try { const c = audioCtx(), o = c.createOscillator(); c.resume(); o.connect(c.destination); o.frequency.value = 880; o.start(); o.stop(c.currentTime + .6); } catch {} }"""),
("""// YouTube embed hidden behind a black cover until Reveal; plays CLIP_SECONDS from m.start, falls back through m.ids. Returns {play, pause}.""",
 """// YouTube embed hidden behind a black cover until Reveal; plays CLIP_SECONDS from m.start, falls back through m.ids. Returns {play, pause, restart}:
// play resumes a clip paused part-way through, restart always goes back to m.start."""),
("""  const play = () => {
    wanted = true; if (!ready) return;
    clearInterval(iv); p.seekTo(t0, true); p.playVideo();""", """  const play = (fromStart = false) => {
    wanted = true; if (!ready) return;
    const at = p.getCurrentTime();
    clearInterval(iv);
    if (fromStart || !(at > t0 + .5 && at < t0 + CLIP_SECONDS - 1)) p.seekTo(t0, true);
    p.playVideo();"""),
("""  return { play, pause };
}""", """  return { play: () => play(), pause, restart: () => play(true) };
}"""),
("""// The media for a question. Returns a box with play() / pause().""", """// The media for a question. Returns a box with play() (resumes) / pause() / restart()."""),
("""  let player = { play() {}, pause() {} }, wanted = false;
  box.play = () => { wanted = true; player.play(); };
  box.pause = () => { wanted = false; player.pause(); };
  const press = cmd => () => (opts.remote && opts.remote() ? opts.send(cmd) : box[cmd]());
  box.append(out);
  if (m.type !== 'image' && opts.controls !== false) box.append(h('div', { class: 'row', style: 'margin-top:10px' },
    h('button', { class: 'btn', onclick: press('play') }, opts.remote && opts.remote() ? `▶ Play ${CLIP_SECONDS}s clip on the TV` : `▶ Play ${CLIP_SECONDS}s clip`),
    h('button', { class: 'btn ghost', onclick: press('pause') }, '⏸ Pause')));""",
 """  let player = { play() {}, pause() {}, restart() {} }, wanted = false;
  box.play = () => { wanted = true; player.play(); };
  box.pause = () => { wanted = false; player.pause(); };
  box.restart = () => { wanted = true; player.restart(); };
  const press = cmd => () => (opts.remote && opts.remote() ? opts.send(cmd) : box[cmd]());
  box.append(out);
  if (m.type !== 'image' && opts.controls !== false) box.append(h('div', { class: 'row', style: 'margin-top:10px' },
    h('button', { class: 'btn playbtn', onclick: press('play') }, playLabel(opts.remote && opts.remote())),
    h('button', { class: 'btn ghost', onclick: press('pause') }, '⏸ Pause'),
    h('button', { class: 'btn ghost', onclick: press('restart') }, '⏮ Restart')));"""),
("""    player = { play() { el.currentTime = t0; el.play().catch(() => {}); }, pause() { el.pause(); } };""",
 """    const go = fromStart => { if (fromStart || !(el.currentTime > t0 + .5 && el.currentTime < t0 + CLIP_SECONDS - 1)) el.currentTime = t0; el.play().catch(() => {}); };
    player = { play: () => go(false), pause() { el.pause(); }, restart: () => go(true) };"""),
("""// The media for a question.""", """const playLabel = onTv => `▶ Play ${CLIP_SECONDS}s clip` + (onTv ? ' on the TV' : ''); // the host refreshes it as the TV comes and goes

// The media for a question."""),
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

`sg_index_edits.py`:
```python
"""index.html edits: practice question, fastest bonus, TV text size, live play label, results-file fixes. Run: python3 sg_index_edits.py index.html"""
import sys

EDITS = [
# practice question: an extra first round, without an intro step
("""  ROUNDS.forEach((r, ri) => { STEPS.push({ t: 'intro', r: ri }); r.questions.forEach((_, qi) => STEPS.push({ t: 'q', r: ri, q: qi })); });""",
 """  ROUNDS.forEach((r, ri) => { if (!r.practice) STEPS.push({ t: 'intro', r: ri }); r.questions.forEach((_, qi) => STEPS.push({ t: 'q', r: ri, q: qi })); });"""),
("""    ROUNDS = g.categories ? gameToRounds(g) : [];
""", """    ROUNDS = g.categories ? gameToRounds(g) : [];
    if (ROUNDS.length && S.practice !== false) ROUNDS.unshift(practiceRound()); // the warm-up question (game.js)
"""),
("""      if (S.game) { S.res = {}; S.tb = { q: '', a: '', winner: null }; S.step = S.last = 0; } // its scores don't fit another game""",
 """      if (S.game) { S.res = {}; S.tb = { q: '', a: '', winner: null }; S.step = S.last = 0; S.resultsFile = null; } // its scores don't fit another game"""),
("""function rIntro({ r }) {
  const R = ROUNDS[r];
  $('main').append(h('div', { class: 'card intro' },
    h('div', { class: 'big' }, R.emoji), h('div', { class: 'tag' }, `Round ${r + 1} of ${ROUNDS.length}`),
    h('h2', {}, R.title), h('p', {}, R.blurb), h('p', { class: 'tag' }, `${R.questions.length} questions · ${R.scoring}`)));
  if (r === 0) $('main').append(joinCard());
}""", """function rIntro({ r }) {
  const R = ROUNDS[r], real = ROUNDS.filter(x => !x.practice); // round numbers don't count the practice question
  $('main').append(h('div', { class: 'card intro' },
    h('div', { class: 'big' }, R.emoji), h('div', { class: 'tag' }, `Round ${real.indexOf(R) + 1} of ${real.length}`),
    h('h2', {}, R.title), h('p', {}, R.blurb), h('p', { class: 'tag' }, `${R.questions.length} questions · ${R.scoring}`)));
  if (R === real[0] && !ROUNDS[0].practice) $('main').append(joinCard()); // the first screen after setup shows how to join
}"""),
("""    h('span', { class: 'chip-r' }, `${R.emoji} ${R.title}`), h('span', { class: 'chip-r' }, `Q ${q + 1}/${R.questions.length}`),
    Q.tier && h('span', { class: 'badge ' + Q.tier }, Q.tier), h('span', { class: 'badge' }, Q.points + ' pts'),
    h('span', { class: 'sp' }),
    !res.dd && h('button',""", """    h('span', { class: 'chip-r' }, `${R.emoji} ${R.title}`), !R.practice && h('span', { class: 'chip-r' }, `Q ${q + 1}/${R.questions.length}`),
    Q.tier && h('span', { class: 'badge ' + Q.tier }, Q.tier), h('span', { class: 'badge' }, R.practice ? 'no points' : Q.points + ' pts'),
    h('span', { class: 'sp' }),
    !res.dd && !R.practice && h('button',"""),
("""label: `${R.title} · Question ${q + 1} of ${R.questions.length}` });""",
 """label: R.practice ? '🧪 Practice: no points' : `${R.title} · Question ${q + 1} of ${R.questions.length}` });"""),
("""  if (Q.note) card.append(h('div', { class: 'note after' }, Q.note));""", """  if (Q.note) card.append(h('div', { class: 'note after' }, Q.note));
  card.append(h('div', { class: 'note after', id: 'fastnote', style: 'color:var(--gold);font-weight:700' }));
  if (R.practice) card.append(joinCard());"""),

# fastest-correct bonus: worked out from the server's lock times whenever ticks change on a revealed question
("""  const commit = () => { save(); updateBoard(); pushView(); };""", """  const fast = () => { // ⚡ the fastest fully correct team gets +1 (setup switch); never for closest-number or act-it-out
    const at = S.teams.map((_, t) => (((L && L.answers[key]) || {})[t] || {}).at ?? null);
    res.bonus = S.fastBonus && res.rev && !R.charades ? fastestTeam(Q, res, at) : null;
    if ($('fastnote')) $('fastnote').textContent = res.bonus != null ? `⚡ Fastest correct: ${S.teams[res.bonus]} +1` : '';
  };
  const commit = () => { fast(); save(); updateBoard(); pushView(); };"""),
("""  function reveal() { res.rev = true; card.classList.add('rev'); save(); pushView(); }""",
 """  function reveal() { res.rev = true; card.classList.add('rev'); fast(); save(); pushView(); }
  fast();"""),

# setup: practice and bonus switches
("""  const secs = h('input', { type: 'number', min: 10, max: 600, value: S.timer || 60 });""",
 """  const secs = h('input', { type: 'number', min: 10, max: 600, value: S.timer || 60 });
  const practice = h('input', { type: 'checkbox', checked: S.practice !== false }), bonus = h('input', { type: 'checkbox', checked: !!S.fastBonus });"""),
("""    S.mode = mode.value; S.timer = Math.min(600, Math.max(10, Math.round(+secs.value) || 60));""",
 """    S.mode = mode.value; S.timer = Math.min(600, Math.max(10, Math.round(+secs.value) || 60));
    S.fastBonus = bonus.checked;"""),
("""    h('div', { class: 'live' }, h('h3', {}, '📱 Phone answers'), h('div', { class: 'row' }, h('label', {}, 'Team agreement ', mode), h('label', {}, 'Timer (seconds) ', secs))),""",
 """    h('div', { class: 'live' }, h('h3', {}, '📱 Phone answers'), h('div', { class: 'row' }, h('label', {}, 'Team agreement ', mode), h('label', {}, 'Timer (seconds) ', secs)),
      h('div', { class: 'row', style: 'margin-top:10px' },
        h('label', { class: 'row' }, practice, '🧪 Start with a practice question (no points)'),
        h('label', { class: 'row' }, bonus, '⚡ Fastest correct team gets +1'))),"""),
("""  const go = () => loadGame().then(() => { // picks up edits made in ✏️ Edit games since the page loaded""",
 """  const go = () => { S.practice = practice.checked; return loadGame().then(() => { // picks up edits made in ✏️ Edit games since the page loaded"""),
("""    buildBoard(); S.step = stepOf(S.lastQ) > 0 ? stepOf(S.lastQ) : Math.min(S.last || 1, STEPS.length - 1); render();
  });""", """    buildBoard(); S.step = stepOf(S.lastQ) > 0 ? stepOf(S.lastQ) : Math.min(S.last || 1, STEPS.length - 1); render();
  }); };"""),

# TV text size: A- / A+ on the join card and on every question
("""      h('p', { class: 'note' }, '📺 TV screen: drag this window\\'s ', h('a', { href: 'screen.html', target: 'trivia-tv', style: 'color:var(--cyan)' }, 'TV page'), ' onto the TV, or open ', h('b', { id: 'tvurl' }), ' on a smart TV or tablet.'))));""",
 """      h('p', { class: 'note' }, '📺 TV screen: drag this window\\'s ', h('a', { href: 'screen.html', target: 'trivia-tv', style: 'color:var(--cyan)' }, 'TV page'), ' onto the TV, or open ', h('b', { id: 'tvurl' }), ' on a smart TV or tablet. ', tvSize()))));
// A- / A+: text size on the TV, for small TVs in big rooms (or the other way round)
function tvSize() {
  const show = h('span', { class: 'note' }, Math.round((S.tvScale || 1) * 100) + '%');
  const step = d => () => { S.tvScale = Math.min(1.6, Math.max(.7, Math.round(((S.tvScale || 1) + d) * 10) / 10)); show.textContent = Math.round(S.tvScale * 100) + '%'; save(); pushView(); };
  return h('span', { class: 'row', style: 'display:inline-flex;gap:6px' }, 'TV text', h('button', { class: 'btn ghost', style: 'padding:4px 10px', onclick: step(-.1) }, 'A−'), show, h('button', { class: 'btn ghost', style: 'padding:4px 10px', onclick: step(.1) }, 'A+'));
}"""),
("""    h('div', { class: 'chips', id: 'lstatus' }), h('span', { class: 'note', id: 'lmsg', style: 'color:var(--red)' })));""",
 """    h('div', { class: 'chips', id: 'lstatus' }), h('span', { class: 'note', id: 'lmsg', style: 'color:var(--red)' }), h('span', { class: 'sp' }), tvSize()));"""),
("""    actor: act ? { team: S.teams[act.team], name: act.name } : null,""", """    actor: act ? { team: S.teams[act.team], name: act.name } : null, scale: S.tvScale || 1,"""),

# the play button's "on the TV" label follows the TV coming and going
("""  pushView();
  const st = STEPS[S.step]; if (st.t !== 'q') return;""", """  pushView();
  document.querySelectorAll('.playbtn').forEach(b => { b.textContent = playLabel(tvOn()); });
  const st = STEPS[S.step]; if (st.t !== 'q') return;"""),

# results: the practice question isn't part of the night; one save at a time
("""    questions: ROUNDS.flatMap(R => R.questions.map((Q, qi) => {""", """    questions: ROUNDS.filter(R => !R.practice).flatMap(R => R.questions.map((Q, qi) => {"""),
("""async function saveResults() {
  const r = await post('/api/results', { game: S.game, file: S.resultsFile, results: nightResults() }), d = r && r.ok ? await r.json() : null;
  if (d) { S.resultsFile = d.file; save(); }""", """async function saveResults() {
  if (saveResults.busy) return; // Final drawn twice quickly: the first save names the file, the second would make another
  saveResults.busy = true;
  const r = await post('/api/results', { game: S.game, file: S.resultsFile, results: nightResults() }), d = r && r.ok ? await r.json() : null;
  saveResults.busy = false;
  if (d) { S.resultsFile = d.file; save(); }"""),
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

`sg_screen_edits.py`:
```python
"""screen.html edits: text size, no replay after reload, restart, shared sound, practice, bonus. Run: python3 sg_screen_edits.py screen.html"""
import sys

EDITS = [
("""let shownKey = null, media = null, mediaSeq = 0, beeped = null, cornerFor = '';""",
 """let shownKey = null, media = null, mediaSeq = 0, beeped = null, cornerFor = '', loadSeq = null; // loadSeq: the clip command already sent before this page loaded"""),
("""  const same = V && JSON.stringify(v) === JSON.stringify(V);
  V = v;""", """  const same = V && JSON.stringify(v) === JSON.stringify(V);
  if (loadSeq === null) loadSeq = (v.media && v.media.seq) || 0;
  V = v;"""),
("""  $('title').textContent = `✨ ${V.game || 'Trivia Night'} ✨`;""", """  $('title').textContent = `✨ ${V.game || 'Trivia Night'} ✨`;
  document.body.style.zoom = V.scale || 1; // A- / A+ on the host"""),
("""    h('div', {}, h('span', { class: 'chip-r' }, `${R.emoji || ''} ${R.title || ''}`), h('span', { class: 'chip-r' }, `Q ${Q.n}/${Q.of}`),
      Q.tier && h('span', { class: 'badge ' + Q.tier }, Q.tier), h('span', { class: 'badge' }, `${fmt(Q.points)} pts`),""",
 """    h('div', {}, h('span', { class: 'chip-r' }, `${R.emoji || ''} ${R.title || ''}`), !R.practice && h('span', { class: 'chip-r' }, `Q ${Q.n}/${Q.of}`),
      Q.tier && h('span', { class: 'badge ' + Q.tier }, Q.tier), h('span', { class: 'badge' }, R.practice ? 'Practice: no points' : `${fmt(Q.points)} pts`),"""),
("""  if (media && started && m && m.key === Q.key && m.seq > mediaSeq) { mediaSeq = m.seq; media[m.cmd === 'pause' ? 'pause' : 'play'](); }""",
 """  if (media && started && m && m.key === Q.key && m.seq > mediaSeq) { mediaSeq = m.seq; media[['pause', 'restart'].includes(m.cmd) ? m.cmd : 'play'](); }"""),
("""  if (V.note) out.push(h('p', { class: 'note' }, V.note));""", """  const fast = ((V.result || {}).teams || []).findIndex(r => r.bonus);
  if (fast >= 0) out.push(h('div', { class: 'chip-r', style: 'background:var(--gold);color:#1b0a45;margin-top:12px' }, `⚡ Fastest correct: ${(V.standings[fast] || {}).name} +1`));
  if (V.note) out.push(h('p', { class: 'note' }, V.note));"""),
("""  try { new AudioContext().resume(); } catch {}
  if (!V) return;
  shownKey = null; draw(); // rebuild the media now that the browser allows sound
  const m = V.media;
  if (media && m && m.key === shownKey && m.cmd === 'play') { mediaSeq = m.seq; media.play(); } // a Play pressed before the click starts now""",
 """  try { audioCtx().resume(); } catch {} // ui.js: the one sound player, now allowed to play
  if (!V) return;
  shownKey = null; draw(); // rebuild the media now that the browser allows sound
  const m = V.media;
  if (media && m && m.key === shownKey && m.cmd !== 'pause' && m.seq > loadSeq) { mediaSeq = m.seq; media.play(); } // a Play pressed before the click starts now; one from before a reload doesn't"""),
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

`sg_play_edits.py`:
```python
"""play.html edits: bonus in the result, safer hold-to-see. Run: python3 sg_play_edits.py play.html"""
import sys

EDITS = [
(""".hold{font:inherit;font-weight:800;border:0;border-radius:14px;padding:22px;width:100%;margin-top:10px;color:#1b0a45;background:var(--gold);user-select:none;-webkit-user-select:none;touch-action:none}""",
 """.hold{font:inherit;font-weight:800;border:0;border-radius:14px;padding:22px;width:100%;margin-top:10px;color:#1b0a45;background:var(--gold);user-select:none;-webkit-user-select:none;-webkit-touch-callout:none;touch-action:none}"""),
("""  hold.addEventListener('contextmenu', e => e.preventDefault());""", """  hold.addEventListener('contextmenu', e => e.preventDefault());
  hidePrompt = () => { prompt.textContent = ''; }; // switching apps or locking the phone mid-hold hides it too"""),
("""// Charades: only the actor's phone gets the prompt, and only while the button is held
function renderRole(q) {""", """// Charades: only the actor's phone gets the prompt, and only while the button is held
let hidePrompt = () => {};
document.addEventListener('visibilitychange', () => hidePrompt());
addEventListener('blur', () => hidePrompt());
function renderRole(q) {"""),
("""    : el('div', 'big', r.points > 0 ? `✅ +${fmt(r.points)}` : '❌ No points this time'), r.dd ? '' : el('div', 'dim', parts));""",
 """    : el('div', 'big', r.points > 0 ? `✅ +${fmt(r.points)}` : '❌ No points this time'), r.dd ? '' : el('div', 'dim', parts),
    r.bonus ? el('div', 'dim', '⚡ +1 for the fastest correct answer') : '');"""),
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

`sg_editor_edits.py`:
```python
"""editor.html edits: starter games read-only, category import, game zips, paste preview. Run: python3 sg_editor_edits.py editor.html"""
import sys

EDITS = [
("""  <button class="btn ghost" id="export" title="Download the whole game as a spreadsheet (CSV)">⬇ Export</button>""",
 """  <button class="btn ghost" id="export" title="Download the whole game as a spreadsheet (CSV)">⬇ Spreadsheet</button>
  <button class="btn ghost" id="import" title="Copy categories from your other games or the starter games into this one">📥 Import category</button>
  <button class="btn ghost" id="zip" title="Download the game with its songs and pictures as one file, to share or keep">⬇ Export game</button>
  <label class="btn ghost" title="Add a game someone shared with you (.zip)">⬆ Import game<input type="file" id="zipin" accept=".zip" hidden></label>"""),
("""<dialog id="pdlg"></dialog>""", """<dialog id="pdlg"></dialog>
<dialog id="idlg"></dialog>"""),
("""  games = await api('/api/games');
  $('pick').replaceChildren(h('option', { value: '', disabled: true, selected: !select }, G && !gid ? 'New game (not saved yet)' : 'Choose a game'),
    ...games.map(g => h('option', { value: g.id, disabled: !!g.broken, selected: g.id === select }, g.title)));""",
 """  games = await api('/api/games');
  const opt = g => h('option', { value: g.id, disabled: !!g.broken, selected: g.id === select }, g.title);
  $('pick').replaceChildren(h('option', { value: '', disabled: true, selected: !select }, G && !gid ? 'New game (not saved yet)' : 'Choose a game'),
    ...games.filter(g => !g.starter).map(opt), h('optgroup', { label: 'Starter games' }, games.filter(g => g.starter).map(opt)));"""),
("""function draw() {
  mark();
  $('dup').disabled = $('del').disabled = $('paste').disabled = $('export').disabled = !G;
  $('save').disabled = !G || saving;
  if (!G) return $('main').replaceChildren(h('div', { class: 'card' }, games.length ? 'Pick a game above, or press + New game.' : 'No games yet. Press + New game.'));
  $('main').replaceChildren(""", """const starter = () => !!gid && gid.startsWith('starter-'); // starter games are read-only: Duplicate makes your own copy
function draw() {
  mark();
  $('dup').disabled = $('paste').disabled = $('export').disabled = $('import').disabled = !G;
  $('zip').disabled = !gid;
  $('del').disabled = !G || starter();
  $('save').disabled = !G || saving || starter();
  if (!G) return $('main').replaceChildren(h('div', { class: 'card' }, games.length ? 'Pick a game above, or press + New game.' : 'No games yet. Press + New game.'));
  $('main').replaceChildren(
    starter() && h('div', { class: 'card note', style: 'border-color:var(--gold)' }, '⭐ Starter game: press Duplicate to make your own copy you can change. You can also import its categories into another game.'),"""),
("""    info.replaceChildren(n ? `${n} question${n === 1 ? '' : 's'} into ${where}` : 'Nothing to add yet.',""",
 """    info.replaceChildren(n ? `${n} question${n === 1 ? '' : 's'} into ${where}` : 'Nothing to add yet.',
      found.answerColumns.length ? h('div', {}, 'Answer columns: ' + found.answerColumns.join(', ')) : '',"""),
("""$('paste').onclick = () => pasteDialog(null);""", """// 📥 Import category: copy categories from any game (yours or a starter) into this one, as new questions
async function importDialog() {
  const d = $('idlg'), list = h('div'), picked = new Map(), others = games.filter(g => !g.broken && g.id !== gid);
  const go = h('button', { class: 'btn pink', disabled: true, onclick: () => {
    for (const c of picked.values()) {
      const copy = JSON.parse(JSON.stringify(c));
      copy.included = true;
      copy.questions.forEach(q => { q.id = newQuestionId(); });
      G.categories.push(copy); shown.delete(copy);
    }
    d.close(); draw();
  } }, 'Import');
  d.replaceChildren(h('h2', {}, '📥 Import categories'), h('p', { class: 'note' }, 'Tick the categories to copy into this game. They become your own copies: changing them never changes the game they came from.'),
    list, h('div', { class: 'row', style: 'margin-top:12px' }, go, h('button', { class: 'btn ghost', onclick: () => d.close() }, 'Cancel')));
  list.textContent = 'Loading…';
  d.showModal();
  const loaded = await Promise.all(others.map(g => api('/api/game?id=' + encodeURIComponent(g.id)).then(game => [g, game]).catch(() => null)));
  list.replaceChildren(...loaded.filter(Boolean).map(([g, game]) => h('div', { style: 'margin-top:10px' }, h('b', {}, (g.starter ? '⭐ ' : '') + g.title),
    game.categories.map((c, ci) => h('label', { class: 'row', style: 'margin:4px 0 0 12px' },
      h('input', { type: 'checkbox', onchange: e => { const k = g.id + '/' + ci; if (e.target.checked) picked.set(k, c); else picked.delete(k); go.disabled = !picked.size; go.textContent = picked.size ? `Import ${picked.size}` : 'Import'; } }),
      `${c.emoji || ''} ${c.title} · ${c.questions.length} question${c.questions.length === 1 ? '' : 's'} · ${scoringText(c)}`)))));
}
$('import').onclick = importDialog;
$('zip').onclick = () => { location.href = '/api/game/zip?id=' + encodeURIComponent(gid); }; // the server sends it as a download
$('zipin').onchange = async e => {
  const f = e.target.files[0]; e.target.value = '';
  if (!f || !leaveOk()) return;
  flash('Importing…');
  try {
    const r = await fetch('/api/game/import', { method: 'POST', body: f }), d = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(d.error || 'Import failed');
    await refreshList(d.id); await open(d.id);
    flash(`Imported with ${d.media} media file${d.media === 1 ? '' : 's'}` + (d.skipped ? ` (${d.skipped} unsafe file${d.skipped === 1 ? '' : 's'} skipped)` : ''));
  } catch (err) { flash(err.message); }
};
$('paste').onclick = () => pasteDialog(null);"""),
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

- [ ] **Step 2: Check that the scripts parse**

Run:
```bash
cd trivia-night && node -e "new Function(require('fs').readFileSync('ui.js','utf8'))" && for f in index.html screen.html play.html editor.html; do node -e "const s=require('fs').readFileSync('$f','utf8'); new Function(s.slice(s.lastIndexOf('<script>')+8, s.lastIndexOf('</script>'))); console.log('$f parses')"; done
```

Expected: four `parses` lines and no errors.

- [ ] **Step 3: Check it in the browser pane**

Add a temporary 4 × 10 starter game to test with: `starters/sample-starter.json`, made with the snippet below, which you then delete in step 4. Start the `trivia` preview. Use tabs for the host, the TV (`/screen.html`) and two phones on different teams (`<ip>:8765/play.html` and `127.0.0.1:8765/play.html`).

```bash
cd trivia-night && mkdir -p starters && python3 -c "
import json; cats=[{'title':t,'emoji':'❓','blurb':'','kind':'questions','included':True,'points':{'rule':'ascending'},'questions':[{'id':f's{c}{i}','q':f'{t} question {i+1}?','parts':[{'label':'Answer','answer':f'A{i+1}'}]} for i in range(10)]} for c,t in enumerate(['Capitals','Science','Sports','Food'])]
json.dump({'title':'Sample Starter','categories':cats}, open('starters/sample-starter.json','w'))"
```

Check each of these:
1. **Setup:** two switches, "🧪 Start with a practice question" (on) and "⚡ Fastest correct team gets +1" (off). Turn the bonus on and press Let's go. The first step is the practice question, with the join card. The TV shows "🧪 Practice … Practice: no points", and phones show "🧪 Practice: no points".
2. **Fastest bonus:** on a normal question, start the timer. The Blue phone proposes the right answer, then the Red phone does. Lock, Reveal, and tick both teams.
   - The host shows "⚡ Fastest correct: Blue +1".
   - Scores go up by 1 plus the question's points.
   - The Blue phone shows "⚡ +1 for the fastest correct answer".
   - The TV shows "⚡ Fastest correct: Blue +1".
3. **TV text size:** press A+ twice on the host. `S.tvScale` is 1.2, and the TV's `document.body.style.zoom` is `'1.2'`.
4. **Media buttons:** the clip shows ▶ Play (with "on the TV" while the TV is connected), ⏸ Pause and ⏮ Restart.
   - Press Play, reload the TV, and click Start: the TV doesn't replay (`loadSeq` equals the command's seq).
   - With a local audio file (put any mp3 at `media/music/test.mp3` and point a question at `music/test`), Play, Pause, Play continues from where it stopped, and Restart starts from the start second.
5. **Editor, starter game:** opening `editor.html?id=starter-sample-starter` shows the ⭐ note, Save and Delete are disabled, and the picker lists it under "Starter games". The button reads "⬇ Spreadsheet".
6. **Editor, import:** + New game, then 📥 Import category. Tick one category from the 2000s game and one from Sample Starter, then Import: both are copied in with new question ids.
7. **Editor, zip round trip:** save the game. `fetch('/api/game/zip?id=<id>')` returns `application/zip`. POSTing that blob to `/api/game/import` returns `{"id":"<id>-2","media":0,"skipped":0}`. The zip of `2000s-trivia-night` contains `game.json` and 8 `media/price/*.jpg`.
8. **Paste preview:** in 📋 Paste, `Category;Question;Song;Notes` then `Music;Name it;Toxic;remember` shows "1 question into Music" and "Answer columns: Song, Notes".
9. `read_console_messages` shows no uncaught errors on any tab.

- [ ] **Step 4: Clean up and commit**

```bash
cd trivia-night && rm -rf starters media/music/test.mp3 && rm -f games/*-2.json && git status --short
git add ui.js index.html screen.html play.html editor.html && git commit -m "Practice question, fastest bonus, TV text size, category import, game zips, media resume, polish"
```

(Delete any games created in step 3 by hand or with the editor's Delete, not by deleting real games.)

---

## Starter games: shared rules (Tasks 5–24)

**File:** `trivia-night/starters/<slug>.json`. One game per task, in this format (the same one the editor saves, before ids):

```json
{
 "title": "80s Night",
 "categories": [
  {"title": "80s Hits", "emoji": "🎵", "blurb": "Listen to the clip. Name the song and the artist.", "kind": "questions", "included": true,
   "points": {"rule": "tiers"},
   "questions": [
    {"q": "Name the song and the artist", "tier": "Easy",
     "parts": [{"label": "Song", "answer": "Take On Me"}, {"label": "Artist", "answer": "a-ha"}],
     "media": {"type": "audio", "youtube": ["djV11Xbc914", "<backup id>"], "start": 40},
     "note": "1985"}
   ]},
  {"title": "80s Movies", "emoji": "🎬", "blurb": "Write your answer.", "kind": "questions", "included": true,
   "points": {"rule": "ascending"},
   "questions": [
    {"q": "Which 1985 film follows Marty McFly back in time in a DeLorean?",
     "parts": [{"label": "Answer", "answer": "Back to the Future"}]}
   ]}
 ]
}
```

**Text categories:**
- `kind: "questions"`, `points.rule: "ascending"`, 10 questions ordered from easiest (Q1, 1 point) to hardest (Q10, 10 points).
- One part, labelled "Answer".
- Questions are self-contained, so they need no picture.
- If a common alternative should be accepted, say so in `note` ("Accept: Holland").

**Clip categories:**
- `kind: "questions"`, `points.rule: "tiers"`, ordered 4 Easy, then 3 Medium, then 3 Hard.
- `q` is the same instruction for every question ("Name the song and the artist").
- `media.type` is `"audio"` for songs and TV themes (black screen), or `"video"` for film clips.
- `media.youtube` holds 1–2 ids. Prefer official uploads (the artist's VEVO or official channel for songs; Movieclips or the studio for films).
- `media.start` is a recognisable moment, usually 30–60 s into a song, that doesn't open on the title being sung.
- **Every clip** comes from `python3 tools/check_clips.py --find "<song> <artist> official"` (or `"<film> <scene> movieclips"`), choosing a result marked `OK` whose title names the song or film.

**Content rules:**
- **Family-friendly.**
- **Stable facts:** nothing that changes yearly (no "current champion", "latest", "most recent" or populations).
- **One clear answer:** avoid "name a…" questions with several right answers unless the question narrows it to one.
- **No trick questions.**
- **No question repeated across the 20 games.**
- **No fact you can't confirm with confidence.** Drop it rather than guess.
- **Spelling:** answers use their common English spelling.
- **Years:** put the year in the note for songs and films (handy for hosts).

**Each starter-game task has these steps:**

- [ ] **Step 1: Write the game.** Create `starters/<slug>.json` with the categories listed for the task, following the format and rules above.
- [ ] **Step 2: Tidy and check the structure.** Run `cd trivia-night && python3 tools/finish_starter.py starters/<slug>.json`. Expected: `starters/<slug>.json: OK, 40 questions`.
- [ ] **Step 3: Check the clips** (clip games only). Run `python3 tools/check_clips.py --strict starters/<slug>.json`. Expected: `All clips OK in 1 game(s)`. Replace any failing id with another `--find` result and re-run.
- [ ] **Step 4: Fact-check.** Have an independent reviewer (a fresh subagent that didn't write the game) read the file and check every question against what it knows. It returns a list of: wrong answers; questions that are ambiguous or have more than one valid answer; time-sensitive facts; questions that are too obscure, or out of order for their points; and anything not family-friendly. Fix or replace every item it lists, then repeat steps 2 and 3.
- [ ] **Step 5: Run the suites.** Run `python3 test_server.py && node test_game.js`. Expected: `49 checks passed`, then `24 checks passed`. `test_shipped_starter_games_are_complete` now covers this game too.
- [ ] **Step 6: Commit.** `git add starters/<slug>.json && git commit -m "Starter game: <title>"`

### Task 5: Starter game: 80s Night

**Files:** Create `trivia-night/starters/80s-night.json` (id `starter-80s-night`), title **"80s Night"**, with these 4 categories in this order:

| Category | Kind | Points | Answers |
|---|---|---|---|
| 🎵 80s Hits | clips (`media.type: "audio"`) | tiers: 4 Easy · 3 Medium · 3 Hard | parts: Song · Artist; `q`: "Name the song and the artist" |
| 🎬 80s Movies | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🌍 80s World Events | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 📼 80s Pop Culture | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |

Follow the shared rules and steps above (write it, tidy it, check clips if any, fact-check, run the suites, commit with the message `Starter game: 80s Night`).

---

### Task 6: Starter game: 90s Night

**Files:** Create `trivia-night/starters/90s-night.json` (id `starter-90s-night`), title **"90s Night"**, with these 4 categories in this order:

| Category | Kind | Points | Answers |
|---|---|---|---|
| 🎵 90s Hits | clips (`media.type: "audio"`) | tiers: 4 Easy · 3 Medium · 3 Hard | parts: Song · Artist; `q`: "Name the song and the artist" |
| 🎬 90s Movies | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🌍 90s World Events | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 💾 90s Pop Culture & Tech | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |

Follow the shared rules and steps above (write it, tidy it, check clips if any, fact-check, run the suites, commit with the message `Starter game: 90s Night`).

---

### Task 7: Starter game: 2010s Night

**Files:** Create `trivia-night/starters/2010s-night.json` (id `starter-2010s-night`), title **"2010s Night"**, with these 4 categories in this order:

| Category | Kind | Points | Answers |
|---|---|---|---|
| 🎵 2010s Hits | clips (`media.type: "audio"`) | tiers: 4 Easy · 3 Medium · 3 Hard | parts: Song · Artist; `q`: "Name the song and the artist" |
| 🎬 2010s Movies & TV | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🌍 2010s World Events | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 📱 2010s Internet & Tech | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |

Follow the shared rules and steps above (write it, tidy it, check clips if any, fact-check, run the suites, commit with the message `Starter game: 2010s Night`).

---

### Task 8: Starter game: Music Legends (60s–70s)

**Files:** Create `trivia-night/starters/music-legends.json` (id `starter-music-legends`), title **"Music Legends (60s–70s)"**, with these 4 categories in this order:

| Category | Kind | Points | Answers |
|---|---|---|---|
| 🎸 Name That Tune | clips (`media.type: "audio"`) | tiers: 4 Easy · 3 Medium · 3 Hard | parts: Song · Artist; `q`: "Name the song and the artist" |
| 🇬🇧 The Beatles & the British Invasion | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🕺 Soul, Funk & Disco | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🤘 Rock Legends | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |

Follow the shared rules and steps above (write it, tidy it, check clips if any, fact-check, run the suites, commit with the message `Starter game: Music Legends (60s–70s)`).

---

### Task 9: Starter game: Movie Night

**Files:** Create `trivia-night/starters/movie-night.json` (id `starter-movie-night`), title **"Movie Night"**, with these 4 categories in this order:

| Category | Kind | Points | Answers |
|---|---|---|---|
| 🎞️ Movie Clips | clips (`media.type: "video"`) | tiers: 4 Easy · 3 Medium · 3 Hard | parts: Film · Year; `q`: "Name the film and the year it came out" |
| 💬 Famous Movie Quotes | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🎬 Directors & Actors | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🏆 Oscar Winners | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |

Follow the shared rules and steps above (write it, tidy it, check clips if any, fact-check, run the suites, commit with the message `Starter game: Movie Night`).

---

### Task 10: Starter game: TV Theme Tunes

**Files:** Create `trivia-night/starters/tv-night.json` (id `starter-tv-night`), title **"TV Theme Tunes"**, with these 4 categories in this order:

| Category | Kind | Points | Answers |
|---|---|---|---|
| 📺 Theme Tunes | clips (`media.type: "audio"`) | tiers: 4 Easy · 3 Medium · 3 Hard | parts: Show; `q`: "Name the TV show" |
| 😂 Sitcoms | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🧑‍🤝‍🧑 TV Characters | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🐭 Cartoons on TV | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |

Follow the shared rules and steps above (write it, tidy it, check clips if any, fact-check, run the suites, commit with the message `Starter game: TV Theme Tunes`).

---

### Task 11: Starter game: Disney & Pixar

**Files:** Create `trivia-night/starters/disney-pixar.json` (id `starter-disney-pixar`), title **"Disney & Pixar"**, with these 4 categories in this order:

| Category | Kind | Points | Answers |
|---|---|---|---|
| 🎶 Disney Songs | clips (`media.type: "audio"`) | tiers: 4 Easy · 3 Medium · 3 Hard | parts: Song · Film; `q`: "Name the song and the film it comes from" |
| 🤖 Pixar | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🏰 Disney Characters | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| ✨ Disney Classics | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |

Follow the shared rules and steps above (write it, tidy it, check clips if any, fact-check, run the suites, commit with the message `Starter game: Disney & Pixar`).

---

### Task 12: Starter game: Christmas & Holidays

**Files:** Create `trivia-night/starters/christmas.json` (id `starter-christmas`), title **"Christmas & Holidays"**, with these 4 categories in this order:

| Category | Kind | Points | Answers |
|---|---|---|---|
| 🎄 Christmas Songs | clips (`media.type: "audio"`) | tiers: 4 Easy · 3 Medium · 3 Hard | parts: Song · Artist; `q`: "Name the song and the artist" |
| 🎅 Christmas Movies | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🌍 Traditions Around the World | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| ❄️ Winter & Holiday Trivia | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |

Follow the shared rules and steps above (write it, tidy it, check clips if any, fact-check, run the suites, commit with the message `Starter game: Christmas & Holidays`).

---

### Task 13: Starter game: General Knowledge: Family Edition

**Files:** Create `trivia-night/starters/general-knowledge-family.json` (id `starter-general-knowledge-family`), title **"General Knowledge: Family Edition"**, with these 4 categories in this order:

| Category | Kind | Points | Answers |
|---|---|---|---|
| 🏠 Around the House | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🌳 Animals & Nature | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🍎 Food | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🎉 Fun Facts | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |

Follow the shared rules and steps above (write it, tidy it, check clips if any, fact-check, run the suites, commit with the message `Starter game: General Knowledge: Family Edition`).

---

### Task 14: Starter game: General Knowledge: Brain Busters

**Files:** Create `trivia-night/starters/general-knowledge-hard.json` (id `starter-general-knowledge-hard`), title **"General Knowledge: Brain Busters"**, with these 4 categories in this order:

| Category | Kind | Points | Answers |
|---|---|---|---|
| 🔬 Science | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 📜 History | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🗺️ Geography | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🎨 Art & Words | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |

Follow the shared rules and steps above (write it, tidy it, check clips if any, fact-check, run the suites, commit with the message `Starter game: General Knowledge: Brain Busters`).

---

### Task 15: Starter game: Around the World

**Files:** Create `trivia-night/starters/geography.json` (id `starter-geography`), title **"Around the World"**, with these 4 categories in this order:

| Category | Kind | Points | Answers |
|---|---|---|---|
| 🏛️ Capital Cities | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🏔️ Rivers, Mountains & Seas | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🗺️ Countries & Borders | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🗽 Famous Landmarks | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |

Follow the shared rules and steps above (write it, tidy it, check clips if any, fact-check, run the suites, commit with the message `Starter game: Around the World`).

---

### Task 16: Starter game: Through the Ages

**Files:** Create `trivia-night/starters/history.json` (id `starter-history`), title **"Through the Ages"**, with these 4 categories in this order:

| Category | Kind | Points | Answers |
|---|---|---|---|
| 🏺 The Ancient World | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🏰 Middle Ages & Renaissance | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🚂 The 1800s | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 📻 The 20th Century | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |

Follow the shared rules and steps above (write it, tidy it, check clips if any, fact-check, run the suites, commit with the message `Starter game: Through the Ages`).

---

### Task 17: Starter game: Science & Nature

**Files:** Create `trivia-night/starters/science-nature.json` (id `starter-science-nature`), title **"Science & Nature"**, with these 4 categories in this order:

| Category | Kind | Points | Answers |
|---|---|---|---|
| 🫀 The Human Body | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| ⚗️ Chemistry & Physics | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🌿 Plants & Animals | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 💡 Inventions | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |

Follow the shared rules and steps above (write it, tidy it, check clips if any, fact-check, run the suites, commit with the message `Starter game: Science & Nature`).

---

### Task 18: Starter game: Space & Astronomy

**Files:** Create `trivia-night/starters/space.json` (id `starter-space`), title **"Space & Astronomy"**, with these 4 categories in this order:

| Category | Kind | Points | Answers |
|---|---|---|---|
| 🪐 The Planets | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🌌 Stars & Galaxies | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🚀 Space Missions | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 👩‍🚀 Astronauts & Firsts | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |

Follow the shared rules and steps above (write it, tidy it, check clips if any, fact-check, run the suites, commit with the message `Starter game: Space & Astronomy`).

---

### Task 19: Starter game: Sports Night

**Files:** Create `trivia-night/starters/sports.json` (id `starter-sports`), title **"Sports Night"**, with these 4 categories in this order:

| Category | Kind | Points | Answers |
|---|---|---|---|
| ⚽ Football (Soccer) | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🥇 The Olympics | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🎾 Tennis, Golf & More | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 📏 Rules & Records | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |

Follow the shared rules and steps above (write it, tidy it, check clips if any, fact-check, run the suites, commit with the message `Starter game: Sports Night`).

---

### Task 20: Starter game: Food & Drink

**Files:** Create `trivia-night/starters/food-drink.json` (id `starter-food-drink`), title **"Food & Drink"**, with these 4 categories in this order:

| Category | Kind | Points | Answers |
|---|---|---|---|
| 🍜 World Cuisines | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🧄 Ingredients | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🥤 Drinks | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🧪 Food Science & Fun Facts | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |

Follow the shared rules and steps above (write it, tidy it, check clips if any, fact-check, run the suites, commit with the message `Starter game: Food & Drink`).

---

### Task 21: Starter game: Animal Kingdom

**Files:** Create `trivia-night/starters/animals.json` (id `starter-animals`), title **"Animal Kingdom"**, with these 4 categories in this order:

| Category | Kind | Points | Answers |
|---|---|---|---|
| 🐘 Mammals | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🦜 Birds | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🐙 Sea Life | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🦎 Insects & Reptiles | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |

Follow the shared rules and steps above (write it, tidy it, check clips if any, fact-check, run the suites, commit with the message `Starter game: Animal Kingdom`).

---

### Task 22: Starter game: Kids & Family Night

**Files:** Create `trivia-night/starters/kids-family.json` (id `starter-kids-family`), title **"Kids & Family Night"**, with these 4 categories in this order:

| Category | Kind | Points | Answers |
|---|---|---|---|
| 📺 Cartoons | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 📚 Fairy Tales & Books | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🐶 Animals for Kids | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🔭 Easy Science | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |

Follow the shared rules and steps above (write it, tidy it, check clips if any, fact-check, run the suites, commit with the message `Starter game: Kids & Family Night`).

---

### Task 23: Starter game: Video Games

**Files:** Create `trivia-night/starters/video-games.json` (id `starter-video-games`), title **"Video Games"**, with these 4 categories in this order:

| Category | Kind | Points | Answers |
|---|---|---|---|
| 🕹️ Arcade & Classic Consoles | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🍄 Nintendo | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🎮 Modern Hits | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 👾 Game Characters | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |

Follow the shared rules and steps above (write it, tidy it, check clips if any, fact-check, run the suites, commit with the message `Starter game: Video Games`).

---

### Task 24: Starter game: Myths & Books

**Files:** Create `trivia-night/starters/myths-books.json` (id `starter-myths-books`), title **"Myths & Books"**, with these 4 categories in this order:

| Category | Kind | Points | Answers |
|---|---|---|---|
| ⚡ Greek & Roman Myths | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🐉 Norse & World Myths | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 📖 Classic Novels | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |
| 🎭 Poets & Playwrights | text | ascending: Q1 easiest … Q10 hardest | one part, "Answer" |

Follow the shared rules and steps above (write it, tidy it, check clips if any, fact-check, run the suites, commit with the message `Starter game: Myths & Books`).

---

---

### Task 25: README: demo GIF, starter games, new features

**Files:**
- Create: `trivia-night/docs/images/demo.gif`, plus `trivia-night/docs/images/tv-reveal.jpg` and `trivia-night/docs/images/phone-result.jpg` (new screenshots)
- Modify: `trivia-night/README.md`

- [ ] **Step 1: Capture two more screenshots**

Play one question of a starter game with a phone joined, as in Task 4. After Reveal and ticks:
- screenshot the TV (1440×900 viewport) as `docs/images/tv-reveal.jpg`;
- screenshot the team's phone (mobile viewport) as `docs/images/phone-result.jpg`.

Use the browser pane's screenshot files (they're saved as JPEGs in the tool-results folder) and copy them in.

- [ ] **Step 2: Make the GIF**

With the server running, open `http://localhost:8765/screen.html` in the browser pane. Paste this encoder into the page (with `javascript_tool`) and run:

```js
await makeGif(['docs/images/tv-screen.jpg', 'docs/images/phone.jpg', 'docs/images/host-screen.jpg', 'docs/images/tv-reveal.jpg', 'docs/images/phone-result.jpg'], 800, 500, 220)
```

Save the returned base64 as `docs/images/demo.gif`: hand it back in chunks, or POST it to a temporary local endpoint and decode it with Python. The result must be under 2 MB and must decode as an image.

```js
// One-off: turn screenshots into an animated GIF in the browser (no image tools needed). Paste into the console of any page
// served by the game, then: await makeGif(['docs/images/a.jpg', ...], 800, 500, 180)  -> base64 GIF
async function makeGif(urls, w, h, delayCs) {
  const cv = Object.assign(document.createElement('canvas'), { width: w, height: h }), cx = cv.getContext('2d');
  const bayer = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map(v => (v + .5) / 16 - .5); // ordered dither against banding
  const lv = [6, 7, 6], pal = []; // 6x7x6 colour cube = 252 colours, padded to 256
  for (let r = 0; r < 6; r++) for (let g = 0; g < 7; g++) for (let b = 0; b < 6; b++) pal.push(r * 51, Math.round(g * 255 / 6), b * 51);
  while (pal.length < 768) pal.push(0);
  const bytes = [];
  const put = (...a) => bytes.push(...a), word = n => put(n & 255, n >> 8);
  put(...[...'GIF89a'].map(c => c.charCodeAt(0))); word(w); word(h); put(0xF7, 0, 0, ...pal);
  put(0x21, 0xFF, 11, ...[...'NETSCAPE2.0'].map(c => c.charCodeAt(0)), 3, 1, 0, 0, 0); // loop forever
  for (const url of urls) {
    const img = new Image(); img.src = url; await img.decode();
    cx.fillStyle = '#120a35'; cx.fillRect(0, 0, w, h);
    const s = Math.min(w / img.width, h / img.height), iw = img.width * s, ih = img.height * s;
    cx.drawImage(img, (w - iw) / 2, (h - ih) / 2, iw, ih); // fit and centre (a tall phone shot gets dark sides)
    const px = cx.getImageData(0, 0, w, h).data, idx = new Uint8Array(w * h);
    for (let i = 0; i < w * h; i++) {
      const d = .6 * bayer[(i % w & 3) + ((Math.floor(i / w) & 3) << 2)], q = (v, n) => Math.max(0, Math.min(n - 1, Math.round(v / 255 * (n - 1) + d)));
      idx[i] = q(px[i * 4], 6) * 42 + q(px[i * 4 + 1], 7) * 6 + q(px[i * 4 + 2], 6);
    }
    put(0x21, 0xF9, 4, 0, delayCs & 255, delayCs >> 8, 0, 0); // frame delay
    put(0x2C); word(0); word(0); word(w); word(h); put(0, 8);
    const data = lzw(idx, 8);
    for (let i = 0; i < data.length; i += 255) put(Math.min(255, data.length - i), ...data.slice(i, i + 255));
    put(0);
  }
  put(0x3B);
  let s = ''; for (let i = 0; i < bytes.length; i += 8192) s += String.fromCharCode(...bytes.slice(i, i + 8192));
  return btoa(s);
}

// GIF's LZW: variable-width codes from 9 to 12 bits, cleared when the table is full
function lzw(px, min) {
  const clear = 1 << min, eoi = clear + 1, out = [];
  let dict = new Map(), next = eoi + 1, size = min + 1, cur = 0, bits = 0;
  const emit = c => {
    cur |= c << bits; bits += size;
    while (bits >= 8) { out.push(cur & 255); cur >>>= 8; bits -= 8; }
    if (next > (1 << size) - 1 && size < 12) size++;
  };
  emit(clear);
  let prefix = px[0];
  for (let i = 1; i < px.length; i++) {
    const k = px[i], key = prefix * 256 + k;
    if (dict.has(key)) { prefix = dict.get(key); continue; }
    emit(prefix);
    if (next < 4096) dict.set(key, next++);
    else { emit(clear); dict = new Map(); next = eoi + 1; size = min + 1; }
    prefix = k;
  }
  emit(prefix); emit(eoi);
  if (bits > 0) out.push(cur & 255);
  return out;
}
```

- [ ] **Step 3: Update the README**

1. **The GIF** goes under the first paragraph: `![Trivia Night demo: a phone answers, the TV shows the question and the reveal, the host scores](docs/images/demo.gif)`. Keep the TV screenshot further down, in Screenshots.
2. **A new section, "Starter games"** (after Features, and in the Contents list): a table of the 20 games (title · rounds · clip round yes/no), plus one sentence: "Starter games are read-only. Press **Duplicate** in ✏️ Edit games to make your own copy, or **📥 Import category** to reuse their rounds in your own games."
3. **The features list** adds:
   - 🧪 the practice question;
   - ⚡ the fastest-correct bonus;
   - TV text size (A− / A+);
   - 📥 Import category and ⬇/⬆ game sharing (.zip);
   - ▶ / ⏸ / ⏮ clip controls.
4. **How to host:** the Setup list gains the two new switches; "During each question" mentions Restart.
5. **Creating your own games** gains a subsection, "Reusing categories and sharing games", covering 📥 Import category, ⬇ Export game, ⬆ Import game, and that zips include uploaded media.
6. **Paste columns:** add `Media` and `File` if missing, and say that `;`-separated CSVs from European Excel work and that the preview lists the answer columns it found.
7. **Troubleshooting** gains: "A clip stopped playing? Run `python3 tools/check_clips.py` before the night. It checks every YouTube clip in your games and the starter games."
8. **FAQ:** "Are there ready-made quizzes?", answered with the starter games.
9. **Files and folders** gains `starters/` and `tools/`.

- [ ] **Step 4: Commit**

```bash
cd trivia-night && git add README.md docs/images && git commit -m "README: demo GIF, starter games, new features"
```

---

### Task 26: End-to-end check

**Files:** none changed unless a check fails (then fix it in the file at fault and re-run).

- [ ] **Step 1: Run the suites and checks**

```bash
cd trivia-night && python3 test_server.py && node test_game.js && python3 tools/check_clips.py
```

Expected: `49 checks passed`, `24 checks passed`, `All clips OK in 21 game(s)`.

- [ ] **Step 2: Play a short night from a starter game**

Use the host, the TV and two phones. Pick "80s Night":
1. the practice question;
2. one clip question (Play on the TV, then Pause, Play to resume, Restart);
3. one text question with the fastest bonus;
4. a Daily Double;
5. the Final step (results saved).

Confirm there are no uncaught errors on any tab.

- [ ] **Step 3: Check that starter games are read-only through the server**

Run:
```bash
curl -s -X POST localhost:8765/api/game -d '{"id":"starter-80s-night","game":{"title":"x","categories":[]}}'
```

Expected: `{"error": "Starter games can't be changed. Duplicate it to make your own copy."}`

- [ ] **Step 4: Clean up**

Reset everything on the host, delete `results/`, and confirm `git status` is clean.
