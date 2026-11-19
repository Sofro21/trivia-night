# Phone Answers Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Players join a team by scanning a QR code, propose and agree on answers from their phones, and answers lock when the host's timer runs out.

**Architecture:** A standard-library Python server (`server.py`) replaces `python3 -m http.server`. It serves the existing files plus a JSON API, holds the live game in memory, and saves it to `live.json`. The rules are plain functions `fn(state, body, now) -> dict`, so they're tested without HTTP. Phones (`play.html`) and the host screen (`index.html`) poll once per second.

**Tech Stack:** Python 3 standard library, vanilla HTML/CSS/JS, vendored `qrcode-generator` 1.4.4 (MIT).

**Spec:** `docs/superpowers/specs/2026-11-19-phone-answers-design.md`

## Global Constraints

- No installs: Python standard library only, no npm, no pip.
- Port stays `8765`; `start.command` still opens `http://localhost:8765`.
- Team colours on phones use the same order as `index.html`: `['#ff4fa3', '#29d3ff', '#ffd23f', '#7cf29a', '#b388ff', '#ff8a4c']`.
- Phones never receive correct answers, other teams' answers, or any player id other than their own.
- The server's clock is the only clock that decides a deadline.
- Vote phase lasts 15 seconds; "+30s" adds 30 seconds; the default timer is 60 seconds (allowed 10–600).
- If the server can't be reached, `index.html` works exactly as before and hides every phone feature.
- Match the existing code style: the `h()` helper and dense one-line style in `index.html`; short functions and few comments in Python.

## Review Focus

- **Player-id leak:** the player id is the only thing that proves who a phone is. If another player's id reaches a phone, that phone can vote as them. Test: `test_team_view_hides_other_teams_and_player_ids` (Task 1).
- **Host leaves a question before its timer ends:** answers on that question must still lock on time, and must still be there when the host goes back. Test: `test_old_question_still_locks_after_host_moves_on` (Task 1).
- **Typing wiped by polling:** the phone page refreshes every second, and that must never clear what a player is typing. Check: manual step in Task 3; the fields are only rebuilt when the question changes.
- **Price answers with a comma ("2,50"):** many phones in Europe type a decimal comma, and `type="number"` silently empties such values on some phones. Fix: price inputs are `type="text"` with `inputmode="decimal"` (Task 3).
- **Malformed or hostile requests:** bad JSON, missing fields, unknown players, or `/live.json` fetched directly must give a clean error and never crash the server or expose saved state. Tests: `test_bad_input_is_refused_cleanly` (Task 1); curl checks in Task 2.

## Spec deviations

- Deadlines live in `times[key]`, not on `current`, so a question the host has left still locks on time.
- **Reset** saves an empty game rather than deleting `live.json`. The result is the same.
- The host page polls all the time, not only on question steps. This is simpler and the cost is negligible.

---

### Task 1: Game rules (server logic) with tests

**Files:**
- Create: `trivia-night/server.py` (rules and storage only; HTTP comes in Task 2)
- Test: `trivia-night/test_server.py`

**Interfaces:**
- Produces: `Nope(msg, status=409)`, `fresh()`, `phase(times, now)`, `tick(S, now)`, `handle(S, fn, d, now)`, `load(path)`, `save(S, path)`, and routes `join, propose, vote, setup, set_question, timer, move, reset, team_view, host_view`, each `fn(S, d, now) -> dict`.
- State shape: `{'mode', 'timer', 'teams': [{'name', 'captain'}], 'players': {pid: {'name', 'team'}}, 'current': {'key', 'q', 'parts', 'numeric', 'oral'} | None, 'times': {key: {'deadline', 'voteDeadline'}}, 'answers': {key: {'<team index as str>': {'proposals': [{'id', 'by', 'name', 'parts'}], 'votes': {pid: proposalId}, 'picked', 'locked'}}}}`.
- `locked` is `None` (still open), `'none'` (no answer), or a list of part strings.
- Note: the spec's per-question `deadline` moved from `current` to `times[key]`, so a question still locks after the host navigates away.

- [ ] **Step 1: Write the failing tests**

Create `trivia-night/test_server.py`:

```python
"""Checks for the phone-answer rules in server.py. Run: python3 test_server.py"""
import os, tempfile
from server import Nope, fresh, handle, host_view, join, load, move, propose, save, set_question, setup, team_view, tick, timer, vote


def game(mode='live', teams=('Red', 'Blue')):
    S = fresh()
    handle(S, setup, {'teams': list(teams), 'mode': mode, 'timer': 60}, 0)
    handle(S, set_question, {'key': '0.0', 'q': 'Name the song', 'parts': ['Song', 'Artist']}, 0)
    return S


def add(S, name, team):
    return handle(S, join, {'name': name, 'team': team}, 0)['player']


def start(S, now=0):
    handle(S, timer, {'action': 'start'}, now)  # deadline = now + 60


def say(S, pid, *parts, now=1):
    handle(S, propose, {'player': pid, 'parts': list(parts)}, now)


def vote_for(S, pid, who, now=2):
    """pid votes for (or, as captain, picks) the answer proposed by player `who`."""
    team = S['players'][who]['team']
    prop = next(p['id'] for p in S['answers']['0.0'][str(team)]['proposals'] if p['by'] == who)
    handle(S, vote, {'player': pid, 'proposal': prop}, now)


def locked(S, team, now=100):
    tick(S, now)
    return S['answers']['0.0'][str(team)]['locked']


def nope(f):
    try:
        f()
    except Nope as e:
        return str(e)
    raise AssertionError('expected the request to be refused')


def test_no_proposals_locks_none():
    S = game(); add(S, 'Ann', 0); start(S)
    assert locked(S, 0) == 'none'


def test_single_proposal_locks_in_every_mode():
    for mode in ('live', 'phase', 'captain'):
        S = game(mode); add(S, 'Ann', 0); b = add(S, 'Bob', 0); start(S)
        say(S, b, 'Toxic', 'Britney')
        assert locked(S, 0) == ['Toxic', 'Britney'], mode


def test_live_most_votes_wins():
    S = game(); a, b, c = add(S, 'Ann', 0), add(S, 'Bob', 0), add(S, 'Cy', 0); start(S)
    say(S, a, 'A', ''); say(S, b, 'B', '')
    vote_for(S, a, a); vote_for(S, b, b); vote_for(S, c, b)
    assert locked(S, 0) == ['B', '']


def test_live_tie_and_no_votes_go_to_earliest():
    S = game(); a, b = add(S, 'Ann', 0), add(S, 'Bob', 0); start(S)
    say(S, a, 'A', ''); say(S, b, 'B', '')
    assert locked(S, 0) == ['A', '']
    S = game(); a, b = add(S, 'Ann', 0), add(S, 'Bob', 0); start(S)
    say(S, a, 'A', ''); say(S, b, 'B', '')
    vote_for(S, a, b); vote_for(S, b, a)
    assert locked(S, 0) == ['A', '']


def test_replacing_a_proposal_keeps_its_votes():
    S = game(); a, b = add(S, 'Ann', 0), add(S, 'Bob', 0); start(S)
    say(S, a, 'A', ''); say(S, b, 'B', '')
    vote_for(S, a, b); vote_for(S, b, b)
    say(S, b, 'B2', 'x', now=3)
    assert len(S['answers']['0.0']['0']['proposals']) == 2
    assert locked(S, 0) == ['B2', 'x']


def test_late_answers_and_votes_are_refused():
    S = game(); a, b = add(S, 'Ann', 0), add(S, 'Bob', 0); start(S)
    say(S, a, 'A', '')
    assert nope(lambda: say(S, b, 'B', '', now=61)) == "Time's up"
    assert nope(lambda: vote_for(S, b, a, now=61)) == "Time's up"


def test_vote_phase():
    S = game('phase'); a, b, c = add(S, 'Ann', 0), add(S, 'Bob', 0), add(S, 'Cy', 1); start(S)
    say(S, a, 'A', ''); say(S, b, 'B', ''); say(S, c, 'C', '')
    tick(S, 61)
    assert S['answers']['0.0']['0']['locked'] is None       # two answers: team 0 is voting
    assert S['answers']['0.0']['1']['locked'] == ['C', '']  # one answer: team 1 locks straight away
    assert nope(lambda: say(S, a, 'A2', '', now=62)) == "Time's up"
    vote_for(S, a, b, now=62); vote_for(S, b, b, now=63)
    assert locked(S, 0, now=76) == ['B', '']


def test_lock_now_skips_the_vote_phase():
    S = game('phase'); a, b = add(S, 'Ann', 0), add(S, 'Bob', 0); start(S)
    say(S, a, 'A', ''); say(S, b, 'B', '')
    handle(S, timer, {'action': 'lock'}, 10)
    assert locked(S, 0, now=10) == ['A', '']


def test_captain_pick_locks():
    S = game('captain'); a, b, c = add(S, 'Ann', 0), add(S, 'Bob', 0), add(S, 'Cy', 0); start(S)  # Ann joined first: captain
    say(S, b, 'B', ''); say(S, c, 'C', '')
    assert nope(lambda: vote_for(S, b, c)) == 'Only the captain can pick'
    vote_for(S, a, c)
    assert locked(S, 0) == ['C', '']


def test_captain_fallbacks():
    S = game('captain'); a, b = add(S, 'Ann', 0), add(S, 'Bob', 0); start(S)
    say(S, b, 'B', ''); say(S, a, 'A', '')
    assert locked(S, 0) == ['A', '']  # no pick: the captain's own answer
    S = game('captain'); a, b, c = add(S, 'Ann', 0), add(S, 'Bob', 0), add(S, 'Cy', 0); start(S)
    say(S, b, 'B', ''); say(S, c, 'C', '')
    assert locked(S, 0) == ['B', '']  # captain proposed nothing: the earliest answer


def test_team_view_hides_other_teams_and_player_ids():
    S = game(); a, b = add(S, 'Ann', 0), add(S, 'Bob', 1); start(S)
    say(S, a, 'Secret', ''); say(S, b, 'Other', '')
    v = handle(S, team_view, {'player': a}, 2)
    assert [p['parts'] for p in v['q']['proposals']] == [['Secret', '']]
    assert a not in str(v) and b not in str(v)


def test_old_question_still_locks_after_host_moves_on():
    S = game(); a = add(S, 'Ann', 0); start(S); say(S, a, 'A', '')
    handle(S, set_question, {'key': '0.1', 'q': 'Next', 'parts': ['Answer']}, 5)
    assert locked(S, 0, now=61) == ['A', '']


def test_timer_start_and_add():
    S = game(); start(S, now=0); start(S, now=10)
    assert S['times']['0.0']['deadline'] == 60  # a second Start doesn't restart the clock
    handle(S, timer, {'action': 'add'}, 20)
    assert S['times']['0.0']['deadline'] == 90


def test_bad_input_is_refused_cleanly():
    S = game(); a = add(S, 'Ann', 0); start(S)
    assert nope(lambda: handle(S, propose, {'player': a, 'parts': 'oops'}, 1)) == 'Type an answer first'
    assert nope(lambda: say(S, a, '  ', '')) == 'Type an answer first'
    assert nope(lambda: handle(S, propose, {'player': 'nobody', 'parts': ['x']}, 1)) == 'Unknown player'
    assert nope(lambda: handle(S, join, {'name': '', 'team': 0}, 1)) == 'Pick a name and a team'
    assert nope(lambda: handle(S, join, {'name': 'Zed', 'team': 9}, 1)) == 'Pick a name and a team'
    say(S, a, 'One', 'Two', 'Three')  # extra parts are dropped
    assert S['answers']['0.0']['0']['proposals'][0]['parts'] == ['One', 'Two']


def test_charades_takes_no_phone_answers():
    S = game(); a = add(S, 'Ann', 0)
    handle(S, set_question, {'key': '6.0', 'q': 'Act it out!', 'parts': ['Guessed it'], 'oral': True}, 0)
    assert nope(lambda: say(S, a, 'x')) == 'No question is open'


def test_moving_players_and_captains():
    S = game(); a, b, c = add(S, 'Ann', 0), add(S, 'Bob', 0), add(S, 'Cy', 1)
    assert S['teams'][0]['captain'] == a and S['teams'][1]['captain'] == c
    handle(S, move, {'player': a, 'team': 1}, 0)
    assert S['players'][a]['team'] == 1 and S['teams'][0]['captain'] == b and S['teams'][1]['captain'] == c
    handle(S, move, {'player': a, 'captain': True}, 0)
    assert S['teams'][1]['captain'] == a


def test_host_view_shows_counts_not_answers_before_lock():
    S = game(); a = add(S, 'Ann', 0); start(S); say(S, a, 'A', '')
    assert handle(S, host_view, {}, 2)['answers']['0.0']['0'] == {'n': 1, 'locked': None}


def test_save_and_load_round_trip():
    S = game(); add(S, 'Ann', 0)
    path = os.path.join(tempfile.mkdtemp(), 'live.json')
    save(S, path)
    assert load(path) == S
    assert load(path + '.missing') == fresh()


if __name__ == '__main__':
    tests = [f for n, f in sorted(globals().items()) if n.startswith('test_')]
    for f in tests:
        f()
    print(f'{len(tests)} checks passed')
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `cd trivia-night && python3 test_server.py`
Expected: `ModuleNotFoundError: No module named 'server'`

- [ ] **Step 3: Write the rules**

Create `trivia-night/server.py`:

```python
#!/usr/bin/env python3
"""Trivia night server: serves the game files plus a small JSON API so phones can answer.
Run: python3 server.py   (standard library only)"""
import json, os, secrets, socket, threading, time
from collections import Counter
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

PORT = 8765
HERE = os.path.dirname(os.path.abspath(__file__))
SAVE = os.path.join(HERE, 'live.json')
MODES = ('live', 'phase', 'captain')
VOTE_SECONDS = 15  # vote-phase mode: extra time to vote after answers close
ADD_SECONDS = 30


class Nope(Exception):
    """A request the rules refuse; becomes an HTTP error with {'error': message}."""
    def __init__(self, msg, status=409):
        super().__init__(msg)
        self.status = status


def fresh():
    return {'mode': 'live', 'timer': 60, 'teams': [], 'players': {}, 'current': None, 'times': {}, 'answers': {}}


# ---------- rules ----------
def phase(t, now):
    """'open' (answering), 'voting' (vote-phase mode, answers closed) or 'locked'."""
    if not t or t.get('deadline') is None or now < t['deadline']:
        return 'open'
    if t.get('voteDeadline') is not None and now < t['voteDeadline']:
        return 'voting'
    return 'locked'


def team_ans(S, key, team):
    return S['answers'].setdefault(key, {}).setdefault(str(team), {'proposals': [], 'votes': {}, 'picked': None, 'locked': None})


def choose(S, a, team):
    ps = a['proposals']
    if not ps:
        return 'none'
    if S['mode'] == 'captain':
        cap = S['teams'][team]['captain'] if team < len(S['teams']) else None
        p = next((p for p in ps if p['id'] == a['picked']), None) or next((p for p in ps if p['by'] == cap), None) or ps[0]
    else:
        n = Counter(a['votes'].values())
        p = max(ps, key=lambda p: n[p['id']])  # max keeps the first of equals, i.e. the earliest proposal
    return p['parts']


def tick(S, now):
    """Lock every team answer whose time is up. Runs before every request, so no background thread is needed."""
    for key, t in S['times'].items():
        ph = phase(t, now)
        if ph == 'open':
            continue
        for team in range(len(S['teams'])):
            a = team_ans(S, key, team)
            if a['locked'] is None and (ph == 'locked' or len(a['proposals']) < 2):
                a['locked'] = choose(S, a, team)


def player(S, d):
    p = S['players'].get(str(d.get('player')))
    if not p:
        raise Nope('Unknown player', 404)
    return p


def open_q(S):
    c = S['current']
    if not c or c['oral']:
        raise Nope('No question is open')
    return c


# ---------- routes: each takes (state, request body or query, now) and returns a dict ----------
def join(S, d, now):
    name, team = str(d.get('name') or '').strip()[:30], d.get('team')
    if not name or not isinstance(team, int) or not 0 <= team < len(S['teams']):
        raise Nope('Pick a name and a team', 400)
    pid = secrets.token_urlsafe(9)
    S['players'][pid] = {'name': name, 'team': team}
    if S['teams'][team]['captain'] is None:
        S['teams'][team]['captain'] = pid
    return {'player': pid}


def propose(S, d, now):
    p, c = player(S, d), open_q(S)
    pid, a = str(d['player']), team_ans(S, c['key'], p['team'])
    if a['locked'] is not None or phase(S['times'].get(c['key']), now) != 'open':
        raise Nope("Time's up")
    raw = d.get('parts') if isinstance(d.get('parts'), list) else []
    parts = ['' if i >= len(raw) or raw[i] is None else str(raw[i]).strip()[:200] for i in range(len(c['parts']))]
    if not any(parts):
        raise Nope('Type an answer first', 400)
    mine = next((x for x in a['proposals'] if x['by'] == pid), None)
    if mine:
        mine['parts'] = parts  # same id, so votes for it carry over
    else:
        a['proposals'].append({'id': secrets.token_hex(4), 'by': pid, 'name': p['name'], 'parts': parts})
    return {}


def vote(S, d, now):
    p, c = player(S, d), open_q(S)
    pid, a = str(d['player']), team_ans(S, c['key'], p['team'])
    if a['locked'] is not None:
        raise Nope("Time's up")
    if not any(x['id'] == d.get('proposal') for x in a['proposals']):
        raise Nope('That answer is gone', 400)
    if S['mode'] == 'captain':
        if S['teams'][p['team']]['captain'] != pid:
            raise Nope('Only the captain can pick')
        a['picked'] = d['proposal']
    else:
        a['votes'][pid] = d['proposal']
    return {}


def setup(S, d, now):
    names = [str(n).strip()[:30] or f'Team {i + 1}' for i, n in enumerate(d.get('teams') or [])][:12]
    old = S['teams']
    S['teams'] = [{'name': n, 'captain': old[i]['captain'] if i < len(old) else None} for i, n in enumerate(names)]
    if d.get('mode') in MODES:
        S['mode'] = d['mode']
    if isinstance(d.get('timer'), int):
        S['timer'] = min(600, max(10, d['timer']))
    return {}


def set_question(S, d, now):
    """The host sends the question on screen; an empty body means no question (intro, setup, final)."""
    if not d.get('key'):
        S['current'] = None
        return {}
    S['current'] = {'key': str(d['key']), 'q': str(d.get('q') or ''), 'parts': [str(x) for x in d.get('parts') or ['Answer']],
                    'numeric': bool(d.get('numeric')), 'oral': bool(d.get('oral'))}
    return {}


def timer(S, d, now):
    c = open_q(S)
    t, act = S['times'].setdefault(c['key'], {'deadline': None, 'voteDeadline': None}), d.get('action')
    if act == 'start' and t['deadline'] is None:
        t['deadline'] = now + S['timer']
    elif act == 'add' and t['deadline'] is not None and phase(t, now) == 'open':
        t['deadline'] += ADD_SECONDS
    elif act == 'lock':
        t['deadline'], t['voteDeadline'] = now, None
        return {}
    else:
        return {}
    t['voteDeadline'] = t['deadline'] + VOTE_SECONDS if S['mode'] == 'phase' else None
    return {}


def move(S, d, now):
    """Host moves a player to another team and/or makes them captain of their team."""
    p, pid, team = player(S, d), str(d.get('player')), d.get('team')
    if isinstance(team, int) and 0 <= team < len(S['teams']) and team != p['team']:
        old, p['team'] = p['team'], team
        if S['teams'][old]['captain'] == pid:
            S['teams'][old]['captain'] = next((k for k, q in S['players'].items() if q['team'] == old), None)
        if S['teams'][team]['captain'] is None:
            S['teams'][team]['captain'] = pid
    if d.get('captain'):
        S['teams'][p['team']]['captain'] = pid
    return {}


def reset(S, d, now):
    S.clear()
    S.update(fresh())
    return {}


def team_view(S, d, now):
    """What a phone sees: only its own team's answers, never player ids or correct answers."""
    names = [t['name'] for t in S['teams']]
    if not d.get('player'):
        return {'now': now, 'teams': names}
    p, pid = player(S, d), str(d['player'])
    v = {'now': now, 'mode': S['mode'], 'teams': names, 'q': None,
         'me': {'name': p['name'], 'team': p['team'], 'captain': S['teams'][p['team']]['captain'] == pid}}
    c = S['current']
    if c:
        t, a = S['times'].get(c['key']) or {}, team_ans(S, c['key'], p['team'])
        n = Counter(a['votes'].values())
        v['q'] = {**c, 'deadline': t.get('deadline'), 'voteDeadline': t.get('voteDeadline'), 'phase': phase(t, now),
                  'proposals': [{'id': x['id'], 'name': x['name'], 'parts': x['parts'], 'votes': n[x['id']], 'mine': x['by'] == pid} for x in a['proposals']],
                  'myVote': a['votes'].get(pid), 'picked': a['picked'], 'locked': a['locked']}
    return v


def host_view(S, d, now):
    """What the host screen sees: everything, but per team only a proposal count until the answer locks."""
    return {'now': now, 'mode': S['mode'], 'timer': S['timer'], 'teams': S['teams'], 'players': S['players'],
            'current': S['current'], 'times': S['times'],
            'answers': {k: {t: {'n': len(a['proposals']), 'locked': a['locked']} for t, a in v.items()} for k, v in S['answers'].items()}}


def handle(S, fn, d, now):
    """Every request goes through here: lock whatever's due, then run the route."""
    tick(S, now)
    return fn(S, d, now)


# ---------- storage ----------
def load(path=SAVE):
    try:
        with open(path) as f:
            return {**fresh(), **json.load(f)}
    except (OSError, ValueError):
        return fresh()


def save(S, path=SAVE):
    tmp = path + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(S, f)
    os.replace(tmp, path)  # a crash mid-write never leaves a half-written live.json
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `cd trivia-night && python3 test_server.py`
Expected: `18 checks passed`

- [ ] **Step 5: Commit**

```bash
cd trivia-night && git add server.py test_server.py && git commit -m "Add phone-answer game rules with tests"
```

---

### Task 2: HTTP server and launcher

**Files:**
- Modify: `trivia-night/server.py` (append the HTTP layer)
- Modify: `trivia-night/start.command`
- Create: `.claude/launch.json` in the session folder (`/Users/delicloud/Desktop/Claude Test/.claude/launch.json`) for the browser-pane checks in Tasks 3–5

**Interfaces:**
- Consumes: every route and `handle`, `load`, `save`, `Nope` from Task 1.
- Produces the HTTP API used by Tasks 3 and 4:
  - `GET /api/state?player=ID` → `team_view` (without `player`: `{now, teams}`; unknown player: 404).
  - `GET /api/host` → `host_view` plus `join` (the phone URL, e.g. `http://192.168.1.20:8765/play.html`).
  - `POST /api/join | propose | vote | setup | question | timer | player | reset` with a JSON body → `{}` or `{player}`; refusals → status 4xx with `{error}`.

- [ ] **Step 1: Append the HTTP layer to `server.py`**

Add at the end of `trivia-night/server.py`:

```python
# ---------- http ----------
GETS = {'/api/state': team_view, '/api/host': host_view}
POSTS = {'/api/join': join, '/api/propose': propose, '/api/vote': vote, '/api/setup': setup,
         '/api/question': set_question, '/api/timer': timer, '/api/player': move, '/api/reset': reset}
STATE, LOCK = load(), threading.Lock()


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('10.255.255.255', 1))  # no packet is sent; this just picks the Wi-Fi interface's address
        return s.getsockname()[0]
    except OSError:
        return '127.0.0.1'
    finally:
        s.close()


JOIN_URL = f'http://{lan_ip()}:{PORT}/play.html'


class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        u = urlparse(self.path)
        if u.path in GETS:
            return self.api(GETS[u.path], {k: v[0] for k, v in parse_qs(u.query).items()})
        if os.path.basename(self.translate_path(self.path)).startswith('live.json'):  # holds every player id
            return self.send_error(404)
        super().do_GET()

    def do_POST(self):
        path = urlparse(self.path).path
        if path not in POSTS:
            return self.send_error(404)
        try:
            d = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)) or b'{}')
        except ValueError:
            d = None
        self.api(POSTS[path], d if isinstance(d, dict) else {}, write=True)

    def api(self, fn, d, write=False):
        with LOCK:
            try:
                out, status = handle(STATE, fn, d, time.time()), 200
                if write:
                    save(STATE)
            except Nope as e:
                out, status = {'error': str(e)}, e.status
            if fn is host_view and status == 200:
                out['join'] = JOIN_URL
            body = json.dumps(out).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):  # every phone polls once a second; keep the terminal readable
        pass


if __name__ == '__main__':
    print(f'Host screen: http://localhost:{PORT}\nPhones join: {JOIN_URL}\n(Ctrl-C to stop)')
    ThreadingHTTPServer(('', PORT), partial(Handler, directory=HERE)).serve_forever()
```

- [ ] **Step 2: Point the launcher at it**

Replace the last line of `trivia-night/start.command` (`python3 -m http.server 8765`) with:

```bash
python3 server.py
```

- [ ] **Step 3: Add the browser-pane launch config**

Create `/Users/delicloud/Desktop/Claude Test/.claude/launch.json` (merge into `configurations` if the file already exists):

```json
{
  "version": "0.0.1",
  "configurations": [
    { "name": "trivia", "runtimeExecutable": "python3", "runtimeArgs": ["trivia-night/server.py"], "port": 8765 }
  ]
}
```

- [ ] **Step 4: Check the API by hand**

Run the server in the background (`cd trivia-night && python3 server.py`), then:

```bash
curl -s -X POST localhost:8765/api/setup -d '{"teams":["Red","Blue"],"mode":"live","timer":60}'
curl -s localhost:8765/api/state
curl -s -X POST localhost:8765/api/join -d '{"name":"Ann","team":0}'
curl -s -o /dev/null -w '%{http_code}\n' localhost:8765/live.json
curl -s -o /dev/null -w '%{http_code}\n' localhost:8765/%6Cive.json
curl -s -X POST localhost:8765/api/propose -d 'not json'
curl -s -o /dev/null -w '%{http_code}\n' localhost:8765/index.html
curl -s -X POST localhost:8765/api/reset -d '{}'
```

Expected, in order: `{}`; `{"now": …, "teams": ["Red", "Blue"]}`; `{"player": "…"}`; `404`; `404`; `{"error": "Unknown player"}`; `200`; `{}`. Then confirm the tests still pass with `python3 test_server.py` (expect `18 checks passed`) and stop the server.

- [ ] **Step 5: Commit**

```bash
cd trivia-night && git add server.py start.command && git commit -m "Serve the game and phone API from server.py"
```

---

### Task 3: Phone page

**Files:**
- Create: `trivia-night/play.html`

**Interfaces:**
- Consumes: `GET /api/state?player=ID`, `POST /api/join {name, team}` → `{player}`, `POST /api/propose {player, parts}`, `POST /api/vote {player, proposal}` (Task 2).
- Stores the player id in `localStorage['trivia-player']`.

- [ ] **Step 1: Create `trivia-night/play.html`**

```html
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>2000s Trivia Night · Play</title>
<style>
:root{--txt:#fff;--dim:#c8c2e8;--line:#ffffff33;--card:#ffffff14;--cyan:#29d3ff;--gold:#ffd23f;--red:#ff6b6b}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;padding:16px;color:var(--txt);font:18px/1.35 "Trebuchet MS",system-ui,sans-serif;background:linear-gradient(135deg,#1b0a45,#08224f);background-attachment:fixed}
.card{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:18px;margin-bottom:14px}
h1{font-size:20px;margin:0 0 10px}
label{display:block;color:var(--dim);font-weight:700}
input{font:inherit;width:100%;padding:12px 14px;border-radius:12px;border:1px solid var(--line);background:#00000040;color:#fff;margin:6px 0 12px}
input:disabled{opacity:.5}
.btn{font:inherit;font-weight:800;border:0;border-radius:14px;padding:14px;width:100%;margin-top:8px;color:#1b0a45;background:var(--c,var(--cyan));cursor:pointer}
.btn:disabled{opacity:.4}
.q{font-size:22px;font-weight:800;margin-bottom:8px}
.timer{font-size:44px;font-weight:900;color:var(--gold);text-align:center}
.prop{display:flex;gap:10px;align-items:center;width:100%;padding:12px;margin-top:8px;border:2px solid var(--line);border-radius:14px;font:inherit;color:#fff;background:transparent;text-align:left}
.prop.on{border-color:var(--gold);background:#ffd23f22}
.prop:disabled{opacity:1}
.who{color:var(--dim);font-size:14px}
.n{margin-left:auto;font-weight:900}
#msg{color:var(--red);min-height:1.4em;text-align:center}
.dim{color:var(--dim)}
.hide{display:none}
</style>
</head>
<body>
<div id="join" class="card hide"><h1>✨ Join the trivia</h1><label>Your name<input id="name" maxlength="30" autocomplete="off"></label><div id="teams"></div></div>
<div id="game" class="hide">
  <div class="card" id="me"></div>
  <div class="card" id="wait"></div>
  <div class="card hide" id="qcard"><div class="q" id="qtext"></div><div class="timer" id="timer"></div><div id="fields"></div><button class="btn" id="propose">Propose</button></div>
  <div class="card hide" id="props"></div>
  <div class="card hide" id="locked"></div>
</div>
<div id="msg"></div>
<script>
const COLORS = ['#ff4fa3', '#29d3ff', '#ffd23f', '#7cf29a', '#b388ff', '#ff8a4c']; // same order as index.html
const KEY = 'trivia-player';
const $ = id => document.getElementById(id);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
let me = null, st = null, at = 0, qkey = null;
try { me = localStorage.getItem(KEY); } catch {}

async function api(path, body) {
  const r = await fetch(path, body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : { cache: 'no-store' });
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw Object.assign(new Error(d.error || 'Something went wrong'), { status: r.status });
  return d;
}
function flash(t) { $('msg').textContent = t; clearTimeout(flash.t); flash.t = setTimeout(() => { $('msg').textContent = ''; }, 4000); }
function forget() { me = null; qkey = null; try { localStorage.removeItem(KEY); } catch {} }

async function refresh() {
  try { st = await api('/api/state' + (me ? '?player=' + encodeURIComponent(me) : '')); at = Date.now(); render(); }
  catch (e) { if (e.status === 404) forget(); else flash('Reconnecting…'); }
}
async function poll() { await refresh(); setTimeout(poll, 1000); }

function render() {
  $('join').classList.toggle('hide', !!me);
  $('game').classList.toggle('hide', !me);
  if (!me) return renderJoin();
  const t = st.me.team, q = st.q, c = COLORS[t % COLORS.length], show = (id, on) => $(id).classList.toggle('hide', !on);
  document.body.style.setProperty('--c', c);
  $('me').textContent = `${st.me.name} · ${st.teams[t]}` + (st.me.captain ? ' · 👑 captain' : '');
  $('me').style.borderLeft = `10px solid ${c}`;
  const done = !!q && !q.oral && q.locked != null, live = !!q && !q.oral && !done;
  show('wait', !live && !done); show('locked', done); show('qcard', live); show('props', live && q.proposals.length > 0);
  $('wait').textContent = q && q.oral ? 'Answer out loud 🎭' : 'Waiting for the next question…';
  if (done) $('locked').textContent = q.locked === 'none' ? '🔒 No answer from your team' : '🔒 Locked: ' + q.locked.filter(Boolean).join(' · ');
  if (!live) return;
  if (q.key !== qkey) buildFields(q); // only on a new question, so polling never wipes what someone is typing
  const open = q.phase === 'open';
  $('fields').querySelectorAll('input').forEach(i => { i.disabled = !open; });
  $('propose').disabled = !open;
  $('propose').textContent = q.proposals.some(p => p.mine) ? 'Update my answer' : 'Propose';
  renderProps(q);
}

function buildFields(q) {
  qkey = q.key;
  $('qtext').textContent = q.q;
  const mine = q.proposals.find(p => p.mine);
  $('fields').replaceChildren(...q.parts.map((label, i) => {
    const lab = el('label', null, q.numeric ? 'Your price' : label), inp = el('input');
    inp.type = 'text'; inp.inputMode = q.numeric ? 'decimal' : 'text'; inp.autocomplete = 'off'; // text, not number: keeps "2,50"
    inp.value = mine ? mine.parts[i] : '';
    lab.append(inp); return lab;
  }));
}

function renderProps(q) {
  const cap = st.mode === 'captain', canPick = !cap || st.me.captain;
  const title = cap ? (st.me.captain ? 'Tap the answer your team submits' : '👑 Captain decides') : q.phase === 'voting' ? '🗳 Vote now!' : 'Team answers · tap to vote';
  const k = JSON.stringify([title, q.proposals, q.myVote, q.picked]);
  if ($('props').dataset.k === k) return; // unchanged: don't swap buttons out from under a finger
  $('props').dataset.k = k;
  $('props').replaceChildren(el('h1', null, title), ...q.proposals.map(p => {
    const b = el('button', 'prop' + ((cap ? q.picked : q.myVote) === p.id ? ' on' : '')), txt = el('div');
    txt.append(el('div', null, p.parts.filter(Boolean).join(' · ')), el('div', 'who', p.name + (p.mine ? ' (you)' : '')));
    b.append(txt);
    if (!cap) b.append(el('span', 'n', p.votes + ' 🗳'));
    b.disabled = !canPick;
    b.onclick = () => api('/api/vote', { player: me, proposal: p.id }).then(refresh).catch(e => flash(e.message));
    return b;
  }));
}

function renderJoin() {
  const k = st.teams.join('|');
  if ($('teams').dataset.k === k) return;
  $('teams').dataset.k = k;
  if (!st.teams.length) return $('teams').replaceChildren(el('p', 'dim', 'Waiting for the host to set up the teams…'));
  $('teams').replaceChildren(el('label', null, 'Your team'), ...st.teams.map((n, i) => {
    const b = el('button', 'btn', n);
    b.style.setProperty('--c', COLORS[i % COLORS.length]);
    b.onclick = async () => {
      const name = $('name').value.trim();
      if (!name) return flash('Type your name first');
      try { me = (await api('/api/join', { name, team: i })).player; try { localStorage.setItem(KEY, me); } catch {} refresh(); }
      catch (e) { flash(e.message); }
    };
    return b;
  }));
}

$('propose').onclick = async () => {
  const parts = [...$('fields').querySelectorAll('input')].map(i => i.value.trim());
  if (!parts.some(Boolean)) return flash('Type an answer first');
  try { await api('/api/propose', { player: me, parts }); refresh(); } catch (e) { flash(e.message); }
};

setInterval(() => {
  const q = st && st.q, end = q && (q.phase === 'voting' ? q.voteDeadline : q.deadline);
  $('timer').textContent = end == null ? '' : Math.max(0, Math.ceil(end - st.now - (Date.now() - at) / 1000)) + 's' + (q.phase === 'voting' ? ' to vote' : '');
}, 250);
poll();
</script>
</body>
</html>
```

- [ ] **Step 2: Check it in the browser pane**

Start the `trivia` preview. Seed teams and a question, then open `http://localhost:8765/play.html` at the mobile preset:

```bash
curl -s -X POST localhost:8765/api/setup -d '{"teams":["Red","Blue"],"mode":"live","timer":60}'
curl -s -X POST localhost:8765/api/question -d '{"key":"0.0","q":"Name the song, artist and year","parts":["Song","Artist","Year"]}'
```

Verify each of these:
1. Join with a name and Red: the header shows the name and team, and buttons are pink.
2. Three labelled boxes appear. Type into "Song", wait 3 seconds: the text is still there (polling doesn't wipe it).
3. Propose: the proposal appears in the list with "(you)".
4. Reload the page: you're still joined and the box is pre-filled.
5. `curl -s -X POST localhost:8765/api/timer -d '{"action":"start"}'`: a countdown appears. Then `-d '{"action":"lock"}'`: the page shows "🔒 Locked: …".
6. `curl -s -X POST localhost:8765/api/question -d '{"key":"5.0","q":"How much? Bread","parts":["Winner"],"numeric":true}'`: one box labelled "Your price" that accepts `2,50`.
7. `read_console_messages` shows no errors.

Reset afterwards with `curl -s -X POST localhost:8765/api/reset -d '{}'`.

- [ ] **Step 3: Commit**

```bash
cd trivia-night && git add play.html && git commit -m "Add phone page for joining, proposing and voting"
```

---

### Task 4: Host screen

**Files:**
- Create: `trivia-night/qrcode.js` (vendored)
- Modify: `trivia-night/index.html`

**Interfaces:**
- Consumes: `GET /api/host` (`{now, mode, timer, teams, players, current, times, answers: {key: {team: {n, locked}}}, join}`), `POST /api/setup | question | timer | player | reset` (Task 2); global `qrcode(type, level)` from `qrcode.js`.
- Adds `S.mode` and `S.timer` to the host's saved state (`localStorage['trivia-night-v1']`).

- [ ] **Step 1: Vendor the QR library**

```bash
cd trivia-night && curl -fsSL https://cdn.jsdelivr.net/npm/qrcode-generator@1.4.4/qrcode.js -o qrcode.js && head -12 qrcode.js && grep -c "createSvgTag" qrcode.js
```

Expected: the header names `QR Code Generator for JavaScript` and the MIT licence, and the count is at least 1.

- [ ] **Step 2: Load it**

In `index.html`, change:

```html
<script src="questions.js"></script>
```

to:

```html
<script src="qrcode.js"></script>
<script src="questions.js"></script>
```

- [ ] **Step 3: Add CSS**

After the line `.ck{font-size:15px;padding:3px 0}.ok{color:var(--green)}.no{color:var(--red)}` add:

```css
select{font:inherit;padding:10px 14px;border-radius:12px;border:1px solid var(--line);background:#00000040;color:#fff}
body:not(.live-on) .live{display:none!important}
.rev .lans{display:flex;gap:8px;flex-wrap:wrap}
```

- [ ] **Step 4: Drop the "no phones" rule**

Change:

```js
const NIGHT_RULES = ['No phones / internet', "One answer per question, no changes after time's called", ...
```

so the array starts at `"One answer per question, no changes after time's called"` (delete only the first item).

- [ ] **Step 5: Add the live section**

Insert this block just before the line `// ---------- media ----------`:

```js
// ---------- live (phones answer through server.py) ----------
// L = last /api/host reply; null when there's no server (e.g. index.html opened as a file), which hides every .live element
let L = null, liveAt = 0;
const post = (path, body) => fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }).catch(() => {});
const pushSetup = () => post('/api/setup', { teams: S.teams, mode: S.mode || 'live', timer: S.timer || 60 });
const liveTimer = action => post('/api/timer', { action }).then(livePoll);
const liveNow = () => L.now + (Date.now() - liveAt) / 1000;
const livePhase = (t, now) => !t || t.deadline == null || now < t.deadline ? 'open' : t.voteDeadline != null && now < t.voteDeadline ? 'voting' : 'locked';
async function livePoll() {
  try { L = await (await fetch('/api/host', { cache: 'no-store' })).json(); liveAt = Date.now(); } catch { L = null; }
  document.body.classList.toggle('live-on', !!L);
  liveDraw();
}
function liveDraw() {
  if (!L) return;
  const qr = $('qr'), pl = $('players'), seen = JSON.stringify([L.teams, L.players]);
  if (qr && qr.dataset.url !== L.join) { const c = qrcode(0, 'M'); c.addData(L.join); c.make(); qr.innerHTML = c.createSvgTag({ cellSize: 5, margin: 0 }); qr.dataset.url = L.join; $('joinurl').textContent = L.join; }
  if (pl && pl.dataset.seen !== seen) { pl.dataset.seen = seen; pl.replaceChildren(...playerRows()); }
  const st = STEPS[S.step]; if (st.t !== 'q') return;
  const key = st.r + '.' + st.q, A = L.answers[key] || {}, ph = livePhase(L.times[key], liveNow());
  const tag = (t, text) => h('span', { class: 'chip-r', style: `border-left:6px solid ${col(t)}` }, text);
  if ($('lstatus')) $('lstatus').replaceChildren(...S.teams.map((n, t) => { const a = A[t] || {}; return tag(t, (a.locked != null ? '🔒 ' : ph === 'voting' ? '🗳 ' : a.n ? '✍️ ' : '— ') + n); }));
  document.querySelectorAll('.lans').forEach(el => el.replaceChildren(...S.teams.map((n, t) => { const lk = (A[t] || {}).locked; return tag(t, `${n}: ${lk == null ? '…' : lk === 'none' ? '—' : lk[+el.dataset.part] || '—'}`); })));
}
function playerRows() {
  const btn = (t, title, onclick, text) => h('button', { class: 'chip', style: `--c:${col(t)};padding:0 8px`, title, onclick }, text);
  return L.teams.map((tm, t) => h('div', { style: 'margin-top:8px' }, h('b', { style: `color:${col(t)}` }, tm.name), ' ',
    Object.entries(L.players).filter(([, p]) => p.team === t).map(([id, p]) => h('span', { class: 'chip-r', style: 'display:inline-flex;gap:6px;margin:4px' },
      (tm.captain === id ? '👑 ' : '') + p.name,
      btn(t, 'Make captain', () => post('/api/player', { player: id, captain: true }).then(livePoll), '👑'),
      btn(t, 'Move to the next team', () => post('/api/player', { player: id, team: (t + 1) % L.teams.length }).then(livePoll), '↪')))));
}
const joinCard = () => h('div', { class: 'card live', style: 'margin-top:16px' }, h('h2', {}, '📱 Answer from your phone'),
  h('div', { class: 'row', style: 'align-items:flex-start' },
    h('div', { id: 'qr', style: 'background:#fff;padding:10px;border-radius:12px;line-height:0' }),
    h('div', { style: 'flex:1;min-width:220px' }, h('div', { class: 'tag', id: 'joinurl' }),
      h('p', { class: 'note' }, 'Scan, type your name, pick your team. 👑 makes captain, ↪ moves to the next team.'), h('div', { id: 'players' }))));
setInterval(() => {
  const el = $('ltimer'), st = STEPS[S.step]; if (!el || !L || st.t !== 'q') return;
  const t = L.times[st.r + '.' + st.q], now = liveNow(), ph = livePhase(t, now);
  el.textContent = !t || t.deadline == null ? (S.timer || 60) + 's' : ph === 'open' ? Math.ceil(t.deadline - now) + 's' : ph === 'voting' ? '🗳 ' + Math.ceil(t.voteDeadline - now) + 's' : '🔒';
}, 250);
```

- [ ] **Step 6: Push team-name changes**

In `rename(i)`, change:

```js
  const fin = ok => { if (done) return; done = true; if (ok && inp.value.trim()) S.teams[i] = inp.value.trim(); render(); };
```

to:

```js
  const fin = ok => { if (done) return; done = true; if (ok && inp.value.trim()) { S.teams[i] = inp.value.trim(); pushSetup(); } render(); };
```

In `resetAll()`, after `try { localStorage.removeItem(KEY); } catch {}` add:

```js
  post('/api/reset', {});
```

- [ ] **Step 7: Setup screen: voting mode, timer, join card**

In `rSetup()`, replace:

```js
  const go = () => {
    S.teams = inputs.map((x, i) => x.value.trim() || 'Team ' + (i + 1));
    buildBoard(); S.step = S.last || 1; render();
  };
```

with:

```js
  const mode = h('select', {}, [['live', 'Live vote: most votes when time runs out'], ['phase', 'Vote phase: 15s team vote after time runs out'], ['captain', 'Captain picks the answer']].map(([v, t]) => h('option', { value: v, selected: (S.mode || 'live') === v }, t)));
  const secs = h('input', { type: 'number', min: 10, max: 600, value: S.timer || 60 });
  const go = () => {
    S.teams = inputs.map((x, i) => x.value.trim() || 'Team ' + (i + 1));
    S.mode = mode.value; S.timer = Math.min(600, Math.max(10, Math.round(+secs.value) || 60));
    pushSetup(); buildBoard(); S.step = S.last || 1; render();
  };
```

In the same function, after `h('h3', {}, 'Night rules'), h('ul', { class: 'rules' }, NIGHT_RULES.map(r => h('li', {}, r))),` add:

```js
    h('div', { class: 'live' }, h('h3', {}, '📱 Phone answers'), h('div', { class: 'row' }, h('label', {}, 'Team agreement ', mode), h('label', {}, 'Timer (seconds) ', secs))),
```

At the end of `rSetup()`, after the closing `))));` of `$('main').append(...)`, add:

```js
  $('main').append(joinCard());
```

- [ ] **Step 8: Join card on the first round intro**

At the end of `rIntro({ r })` add:

```js
  if (r === 0) $('main').append(joinCard());
```

- [ ] **Step 9: Question screen: send the question, timer controls, locked answers**

In `rQ`, inside the Daily Double wager block, change:

```js
    draw(); $('main').append(card); return;
```

to:

```js
    post('/api/question', {}); draw(); $('main').append(card); return;
```

After `card.append(h('div', { class: 'q' }, Q.q));` add:

```js
  post('/api/question', { key, q: Q.q, parts: Q.parts.map(p => p.label), numeric: Q.mode === 'one', oral: !!R.charades });
```

After the reveal row (the `card.append(h('div', { class: 'row', style: 'margin:14px 0' }, ... '👁 Reveal answer' ...)));` statement) add:

```js
  if (!R.charades) card.append(h('div', { class: 'row live', style: 'margin:0 0 14px' },
    h('div', { class: 'timer', id: 'ltimer' }),
    h('button', { class: 'btn', onclick: () => liveTimer('start') }, '▶ Start timer'),
    h('button', { class: 'btn ghost', onclick: () => liveTimer('add') }, '+30s'),
    h('button', { class: 'btn ghost', onclick: () => liveTimer('lock') }, '🔒 Lock now'),
    h('div', { class: 'chips', id: 'lstatus' })));
```

In the `Q.parts.forEach((p, i) => card.append(h('div', { class: 'part' }, ...` block, change:

```js
    h('div', { class: 'ans' }, p.answer),
```

to:

```js
    h('div', { class: 'ans' }, p.answer),
    !R.charades && h('div', { class: 'after lans live', 'data-part': i, style: 'grid-column:1/-1' }),
```

- [ ] **Step 10: Clear the question on other steps, and start polling**

In `render()`, after `const st = STEPS[S.step];` add:

```js
  if (st.t !== 'q') post('/api/question', {});
```

and after `updateBoard(); save();` add:

```js
  liveDraw();
```

Replace the last two lines of the script:

```js
if (S.teams.length) buildBoard();
render();
```

with:

```js
if (S.teams.length) { buildBoard(); pushSetup(); }
render();
livePoll(); setInterval(livePoll, 1000);
```

- [ ] **Step 11: Check it in the browser pane**

Start the `trivia` preview at `http://localhost:8765` (desktop size). Verify each of these:
1. The setup screen shows "📱 Phone answers" with the mode select and timer input, and a join card with a QR code and a `http://<ip>:8765/play.html` link.
2. Name the teams and press "Let's go": the round 1 intro shows the join card. In a second tab, join `play.html` as "Ann" on team 1: Ann appears under team 1 within a second, with 👑.
3. On the first question, the phone shows the question text and three boxes. Press **▶ Start timer**: both screens count down, and the status chip goes from "—" to "✍️" once Ann proposes.
4. **🔒 Lock now**: the chip shows 🔒, and the phone shows "🔒 Locked: …". **Reveal** shows `Team 1: <Ann's answer>` under each part, and the existing tick chips still score.
5. Go to the Music round's Daily Double wager screen (💥 Make Daily Double): the phone goes back to "Waiting…".
6. Open `index.html` directly from disk (`file://…`): no phone features show and no errors appear.
7. `read_console_messages` on both tabs shows no errors.

- [ ] **Step 12: Commit**

```bash
cd trivia-night && git add qrcode.js index.html && git commit -m "Host screen: join QR, timer controls, locked answers"
```

---

### Task 5: End-to-end run in all three modes

**Files:** none changed unless a check fails (then fix it in the file at fault and re-run).

- [ ] **Step 1: Run the rule tests**

Run: `cd trivia-night && python3 test_server.py`
Expected: `18 checks passed`

- [ ] **Step 2: Live vote**

Open the host and three phone tabs at the mobile preset (Ann and Bob on team 1, Cy on team 2), with mode **Live vote** and timer 20. On a music question, Ann and Bob propose different answers, and Cy votes for Bob's. Start the timer and wait for zero. Expect: Bob's answer locks for team 1, Cy's answer locks for team 2, and a proposal attempt after zero shows "Time's up".

- [ ] **Step 3: Vote phase**

Switch the mode to **Vote phase** in setup and go to the next question. Ann and Bob propose, the timer runs out, and the phones show "🗳 Vote now!" with a 15s countdown, while the host shows 🗳. Bob votes for Ann's. Expect: Ann's answer locks after the vote countdown.

- [ ] **Step 4: Captain**

Switch to **Captain**. Bob sees "👑 Captain decides" and his buttons are disabled; Ann (captain) taps Bob's answer. Expect: Bob's answer locks. Then press 👑 next to Bob on the setup screen: Bob's phone shows "👑 captain" within a second.

- [ ] **Step 5: Restart safety**

Stop and restart the server mid-question. Expect: phones reconnect on their own, and proposals and locked answers are still there.

- [ ] **Step 6: Clean up and commit**

Reset everything from the host screen, stop the server, and confirm `git status` shows no `live.json` (it's in `.gitignore`). If any fixes were made:

```bash
cd trivia-night && git add -A && git commit -m "Fix issues found in end-to-end run"
```
