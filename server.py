#!/usr/bin/env python3
"""Trivia night server: serves the game files plus a small JSON API so phones can answer.
Run: python3 server.py   (standard library only)"""
import io, json, os, random, re, secrets, socket, threading, time, traceback, zipfile
from collections import Counter
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

PORT = 8765
HERE = os.path.dirname(os.path.abspath(__file__))
SAVE = os.path.join(HERE, 'live.json')
MODES = ('live', 'phase', 'captain')
VOTE_SECONDS = 15  # vote-phase mode: extra time to vote after answers close
ADD_SECONDS = 30
MAX_TEAMS = 100


class Nope(Exception):
    """A request the rules refuse; becomes an HTTP error with {'error': message}."""
    def __init__(self, msg, status=409):
        super().__init__(msg)
        self.status = status


def fresh():
    return {'mode': 'live', 'timer': 60, 'teams': [], 'players': {}, 'current': None, 'times': {}, 'answers': {},
            'view': None, 'actor': None, 'screenSeen': 0, 'solo': False}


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
    """The proposal that becomes the team's answer, or None when it proposed nothing."""
    ps = a['proposals']
    if not ps:
        return None
    if S['mode'] == 'captain':
        cap = S['teams'][team]['captain'] if team < len(S['teams']) else None
        return next((p for p in ps if p['id'] == a['picked']), None) or next((p for p in ps if p['by'] == cap), None) or ps[0]
    n = Counter(a['votes'].values())
    return max(ps, key=lambda p: n[p['id']])  # max keeps the first of equals, i.e. the earliest proposal


def tick(S, now):
    """Lock every team answer whose time is up. Runs before every request, so no background thread is needed."""
    for key, t in S['times'].items():
        ph = phase(t, now)
        if ph == 'open':
            continue
        for team in range(len(S['teams'])):
            a = team_ans(S, key, team)
            if a['locked'] is None and (ph == 'locked' or len(a['proposals']) < 2):
                p = choose(S, a, team)
                a['locked'], a['at'] = (p['parts'], p.get('t')) if p else ('none', None)  # at: when the chosen answer was proposed


def is_host(addr):
    """Only the laptop running the server may drive the game; phones on the Wi-Fi are players."""
    return addr in ('127.0.0.1', '::1', '::ffff:127.0.0.1')


def order(key):
    """'2.7' -> (2, 7), so position-style question keys compare in game order."""
    try:
        return tuple(int(x) for x in str(key).split('.'))
    except ValueError:
        return ()


def position(d):
    """Where a question sits in the night, as [round, question]: sent by the host, since question ids say nothing about order."""
    p = d.get('pos')
    return tuple(p) if isinstance(p, list) and p and all(isinstance(x, int) for x in p) else order(d.get('key'))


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
    solo = S.get('solo')
    if not name or not solo and (not isinstance(team, int) or not 0 <= team < len(S['teams'])):
        raise Nope('Type your name' if solo else 'Pick a name and a team', 400)
    # a team is for the whole night: the same name rejoins its own team (lost phone, new browser) and can't switch
    pid, old = next(((k, p) for k, p in S['players'].items() if p['name'].casefold() == name.casefold()), (None, None))
    if old:
        if old['team'] != team and not solo:
            raise Nope(f"{old['name']} is already on {S['teams'][old['team']]['name']}. If that's you, tap that team; if not, add your initial.")
        return {'player': pid}
    pid = secrets.token_urlsafe(9)
    if solo:  # playing on your own: every new player gets a team of one, named after them
        if len(S['teams']) >= MAX_TEAMS:
            raise Nope('The game is full')
        S['teams'].append({'name': name, 'captain': None})
        team = len(S['teams']) - 1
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
        mine['parts'], mine['t'] = parts, now  # same id, so votes for it carry over
    else:
        a['proposals'].append({'id': secrets.token_hex(4), 'by': pid, 'name': p['name'], 'parts': parts, 't': now})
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
    drop = sorted({t for t in d.get('drop') or [] if isinstance(t, int) and 0 <= t < len(S['teams'])}, reverse=True)
    if drop:  # 🧹 remove empty teams: only teams nobody is on; players on later teams move down to keep their team
        if any(p['team'] in drop for p in S['players'].values()):
            raise Nope('Someone has joined that team')
        for t in drop:
            del S['teams'][t]
            for p in S['players'].values():
                if p['team'] > t:
                    p['team'] -= 1
            for key, by_team in S['answers'].items():  # answers are kept per team number: renumber them too
                S['answers'][key] = {str(int(k) - (int(k) > t)): a for k, a in by_team.items() if int(k) != t}
        return {}
    if isinstance(d.get('teams'), list) and d['teams']:
        names = [str(n).strip()[:30] or f'Team {i + 1}' for i, n in enumerate(d['teams'])][:MAX_TEAMS]
        old = S['teams']
        if S.get('solo') or d.get('solo'):  # solo teams are made by joining: the host's list may not know the newest ones yet
            names += [t['name'] for t in old[len(names):]]
        S['teams'] = [{'name': n, 'captain': old[i]['captain'] if i < len(old) else None} for i, n in enumerate(names)]
        for pid, p in S['players'].items():
            if p['team'] >= len(names):  # their team was removed: move them to team 1
                p['team'] = 0
                if S['teams'][0]['captain'] is None:
                    S['teams'][0]['captain'] = pid
    if isinstance(d.get('solo'), bool):
        S['solo'] = d['solo']
    if d.get('mode') in MODES:
        S['mode'] = d['mode']
    if isinstance(d.get('timer'), int):
        S['timer'] = min(600, max(10, d['timer']))
    return {}


def set_question(S, d, now):
    """The host sends the question on screen; an empty body means no question (intro, setup, final)."""
    c = S['current']
    t = c and S['times'].get(c['key'])
    if t and t.get('deadline') is not None and phase(t, now) != 'locked' and (not d.get('key') or position(d) < position(c)):
        return {}  # a timer is running: stepping back (e.g. to fix a score) leaves it on the phones
    if not d.get('key'):
        S['current'] = None
        return {}
    parts = d.get('parts') if isinstance(d.get('parts'), list) and d['parts'] else ['Answer']
    S['current'] = {'key': str(d['key']), 'pos': list(position(d)), 'q': str(d.get('q') or ''), 'parts': [str(x) for x in parts],
                    'numeric': bool(d.get('numeric')), 'oral': bool(d.get('oral')), 'label': str(d.get('label') or '')[:80]}
    return {}


def timer(S, d, now):
    c = open_q(S)
    if d.get('key') not in (None, c['key']):
        raise Nope('Phones are still on another question')
    t, act = S['times'].setdefault(c['key'], {'deadline': None, 'voteDeadline': None}), d.get('action')
    if act == 'start' and t['deadline'] is None:
        t['deadline'] = now + S['timer']
    elif act == 'add' and t['deadline'] is not None and phase(t, now) == 'open':
        t['deadline'] += ADD_SECONDS
    elif act == 'lock':
        t['deadline'], t['voteDeadline'] = now, None
        return {}
    elif act == 'reopen' and t['deadline'] is not None and phase(t, now) != 'open':
        # host fix for "a phone died" moments: unlock every team for ADD_SECONDS more; proposals and votes are kept
        t['deadline'] = now + ADD_SECONDS
        for a in S['answers'].get(c['key'], {}).values():
            a['locked'] = None
            a.pop('at', None)
    else:
        return {}
    t['voteDeadline'] = t['deadline'] + VOTE_SECONDS if S['mode'] == 'phase' else None
    return {}


def move(S, d, now):
    """Host moves a player to another team, makes them captain of their team, or removes them."""
    p, pid, team = player(S, d), str(d.get('player')), d.get('team')
    if d.get('remove'):
        del S['players'][pid]  # their phone gets 'Unknown player' and goes back to the join screen
        if S['teams'][p['team']]['captain'] == pid:
            S['teams'][p['team']]['captain'] = next((k for k, q in S['players'].items() if q['team'] == p['team']), None)
        return {}
    if isinstance(team, int) and 0 <= team < len(S['teams']) and team != p['team']:
        old, p['team'] = p['team'], team
        if S['teams'][old]['captain'] == pid:
            S['teams'][old]['captain'] = next((k for k, q in S['players'].items() if q['team'] == old), None)
        if S['teams'][team]['captain'] is None:
            S['teams'][team]['captain'] = pid
    if d.get('captain'):
        S['teams'][p['team']]['captain'] = pid
    return {}


def set_actor(S, d, now):
    """Host picks who acts out a Charades prompt: only that player's phone gets the prompt. No player clears it."""
    if not d.get('player'):
        S['actor'] = None
        return {}
    player(S, d)
    S['actor'] = {'key': str(d.get('key') or ''), 'player': str(d['player']), 'prompt': str(d.get('prompt') or '')[:300]}
    return {}


def set_view(S, d, now):
    """The host publishes what the TV shows (built by screenView in game.js, which leaves answers out until Reveal)."""
    view = d.get('view')
    if not isinstance(view, dict) or len(json.dumps(view)) > MAX_VIEW:
        raise Nope('The screen view is missing or too big', 400)
    old = S.get('view') or {}
    if isinstance(view.get('seq'), (int, float)) and isinstance(old.get('seq'), (int, float)) and view['seq'] < old['seq']:
        return {}  # two posts sent close together can arrive in either order: keep the newest
    S['view'] = view
    return {}


def reset(S, d, now):
    S.clear()
    S.update(fresh())
    return {}


def team_view(S, d, now):
    """What a phone sees: only its own team's answers, never player ids or correct answers."""
    names = [t['name'] for t in S['teams']]
    if not d.get('player'):
        return {'now': now, 'teams': names, 'solo': bool(S.get('solo')), 'sizes': [sum(p['team'] == i for p in S['players'].values()) for i in range(len(names))]}
    p, pid = player(S, d), str(d['player'])
    v = {'now': now, 'mode': S['mode'], 'teams': names, 'q': None, 'solo': bool(S.get('solo')),
         'me': {'name': p['name'], 'team': p['team'], 'captain': S['teams'][p['team']]['captain'] == pid}}
    c = S['current']
    view = S.get('view') or {}
    if c:
        t, a = S['times'].get(c['key']) or {}, team_ans(S, c['key'], p['team'])
        n = Counter(a['votes'].values())
        v['q'] = {**c, 'deadline': t.get('deadline'), 'voteDeadline': t.get('voteDeadline'), 'phase': phase(t, now),
                  'proposals': [{'id': x['id'], 'name': x['name'], 'parts': x['parts'], 'votes': n[x['id']], 'mine': x['by'] == pid} for x in a['proposals']],
                  'myVote': a['votes'].get(pid), 'picked': a['picked'], 'locked': a['locked']}
        act = S.get('actor')
        if c['oral'] and act and act['key'] == c['key'] and act['player'] in S['players']:
            actor = S['players'][act['player']]
            v['q']['role'] = ({'role': 'actor', 'prompt': act['prompt']} if act['player'] == pid
                              else {'role': 'guessing', 'actor': actor['name']} if actor['team'] == p['team']
                              else {'role': 'watching', 'team': names[actor['team']], 'actor': actor['name']})
        r = view.get('result') or {}
        if r.get('key') == c['key'] and isinstance(r.get('teams'), list) and p['team'] < len(r['teams']):
            v['q']['result'] = r['teams'][p['team']]
    v['standing'] = next((s for s in view.get('standings') or [] if isinstance(s, dict) and s.get('team') == p['team']), None)
    return v


def host_view(S, d, now):
    """What the host screen sees: everything, but per team only a proposal count until the answer locks."""
    return {'now': now, 'mode': S['mode'], 'timer': S['timer'], 'teams': S['teams'], 'players': S['players'], 'solo': bool(S.get('solo')),
            'current': S['current'], 'times': S['times'], 'screenSeen': S.get('screenSeen', 0), 'screenStarted': S.get('screenStarted', 0),
            'actor': S['actor'] and {'key': S['actor']['key'], 'player': S['actor']['player']},
            'answers': {k: {t: {'n': len(a['proposals']), 'locked': a['locked'], 'at': a.get('at')} for t, a in v.items()} for k, v in S['answers'].items()}}


def screen_view(S, d, now):
    """What the TV gets: the host's view plus the live timer and team status. Anyone may ask, so nothing secret is in it."""
    S['screenSeen'] = now
    if d.get('started'):  # the TV's ▶ Start was clicked (browsers need it before sound plays)
        S['screenStarted'] = now
    c, view, live = S['current'], S.get('view') or {}, None
    if c and (view.get('question') or {}).get('key') == c['key']:
        t = S['times'].get(c['key']) or {}
        live = {'deadline': t.get('deadline'), 'voteDeadline': t.get('voteDeadline'), 'phase': phase(t, now),
                'teams': [{'n': len(a['proposals']), 'locked': a['locked'] is not None} for a in (team_ans(S, c['key'], i) for i in range(len(S['teams'])))]}
    return {'now': now, 'view': view, 'live': live}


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


# ---------- saved games (games/<id>.json) and uploads (media/uploads/) ----------
GAMES = os.path.join(HERE, 'games')
UPLOADS = os.path.join(HERE, 'media', 'uploads')
MEDIA = os.path.join(HERE, 'media')
STARTERS = os.path.join(HERE, 'starters')
MAX_ZIP = 300 * 1024 * 1024
SAFE_PART = re.compile(r'[A-Za-z0-9._-]+')
RESULTS = os.path.join(HERE, 'results')
MAX_RESULTS = 2 * 1024 * 1024
MAX_VIEW = 200 * 1024
KINDS = ('questions', 'closest', 'act')
RULES = ('same', 'ascending', 'tiers')
LEVELS = ('Easy', 'Medium', 'Hard')  # a game's optional difficulty, shown on its card in the game picker
MEDIA_TYPES = ('audio', 'video', 'image')
UPLOAD_EXTS = ('mp3', 'm4a', 'wav', 'ogg', 'mp4', 'mov', 'webm', 'm4v', 'jpg', 'jpeg', 'png', 'webp', 'gif')
MAX_GAME = 2 * 1024 * 1024
MAX_UPLOAD = 200 * 1024 * 1024
GAME_ID = re.compile(r'^[a-z0-9-]{1,60}$')
YOUTUBE_ID = re.compile(r'^[A-Za-z0-9_-]{11}$')
QUESTION_ID = re.compile(r'[A-Za-z0-9_-]{1,40}')


def check_game(g):
    """Refuse a game file the host screen couldn't play, saying what's wrong."""
    def bad(msg):
        raise Nope(msg, 400)
    if not isinstance(g, dict) or not isinstance(g.get('title'), str) or not g['title'].strip() or len(g['title']) > 80:
        bad('The game needs a title (at most 80 characters)')
    if g.get('level') not in (None, *LEVELS):
        bad('The difficulty must be Easy, Medium or Hard')
    if not isinstance(g.get('categories'), list):
        bad('The game has no category list')
    ids = set()
    for n, c in enumerate(g['categories'], 1):
        if not isinstance(c, dict) or not isinstance(c.get('title'), str) or not c['title'].strip():
            bad(f'Category {n} needs a title')
        name = f'Category "{c["title"]}"'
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
            if 'id' in q:
                if not isinstance(q['id'], str) or not QUESTION_ID.fullmatch(q['id']):
                    bad(f'{where} has an id that isn\'t allowed')
                if q['id'] in ids:
                    bad(f'Two questions share the id "{q["id"]}"')
                ids.add(q['id'])
            parts = q.get('parts')
            if not isinstance(parts, list) or not parts:
                bad(f'{where} needs at least one answer with a label')
            if not all(isinstance(p, dict) and isinstance(p.get('label'), str) and p['label'].strip() for p in parts):
                bad(f'{where}: every answer part needs a label')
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


def give_ids(g):
    """Every question gets a permanent id, so scores and phone answers stay with it when questions are added or moved."""
    taken = {q['id'] for c in g['categories'] for q in c['questions'] if 'id' in q}
    for c in g['categories']:
        for q in c['questions']:
            while 'id' not in q:
                i = secrets.token_hex(4)
                if i not in taken:
                    q['id'] = i
                    taken.add(i)


def game_path(folder, gid):
    if not isinstance(gid, str) or not GAME_ID.fullmatch(gid):
        raise Nope('That game name isn\'t allowed', 400)
    return os.path.join(folder, gid + '.json')


def new_game_id(folder, title):
    base = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')[:55] or 'game'
    if base.startswith('starter-'):  # that prefix names the read-only starter games
        base = 'my-' + base
    gid, n = base, 2
    while os.path.exists(os.path.join(folder, gid + '.json')):
        gid, n = f'{base}-{n}', n + 1
    return gid


def list_games(folder=GAMES, starters=None):
    """The host's own games (sorted by title), then the starter games when a starters folder is given."""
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
                played = [c for c in g['categories'] if c.get('included') is not False and c['questions']]  # what the card shows
                out.append({'id': gid, 'title': g['title'], 'categories': len(g['categories']),
                            'questions': sum(len(c['questions']) for c in g['categories']), 'level': g.get('level'),
                            'emojis': [c.get('emoji') or '❓' for c in played],
                            'media': sorted({q['media']['type'] for c in played for q in c['questions'] if isinstance(q.get('media'), dict) and q['media'].get('type')}),
                            **({'starter': True} if prefix else {})})
            except (OSError, ValueError, Nope) as e:
                out.append({'id': gid, 'title': f'⚠ {gid} (can\'t be read)', 'broken': True, 'error': str(e)})
        return sorted(out, key=lambda g: str(g['title']).lower())
    return scan(folder, '') + scan(starters, 'starter-')


def read_game(gid, folder=GAMES, starters=STARTERS):
    path = game_path(folder, gid)
    if gid.startswith('starter-'):
        path = os.path.join(starters, gid[len('starter-'):] + '.json')
    if not os.path.isfile(path):
        raise Nope('No game with that name', 404)
    try:
        with open(path) as f:
            g = json.load(f)
    except ValueError:
        raise Nope('This game file can\'t be read (was it edited by hand?)', 500)
    try:
        check_game(g)
    except Nope as e:
        raise Nope(f'This game file can\'t be read: {e}', 500)
    return g


def write_game(d, folder=GAMES):
    g = d.get('game')
    if str(d.get('id') or '').startswith('starter-'):
        raise Nope("Starter games can't be changed. Duplicate it to make your own copy.", 400)
    check_game(g)
    give_ids(g)
    os.makedirs(folder, exist_ok=True)
    gid = d.get('id') or new_game_id(folder, g['title'])
    path = game_path(folder, gid)
    data = json.dumps(g, ensure_ascii=False, indent=1)
    if len(data.encode()) > MAX_GAME:
        raise Nope('The game is too big to save (over 2 MB)', 400)
    tmp = f'{path}.{secrets.token_hex(4)}.tmp'  # its own temporary name, so two saves at once can't trip over each other
    with open(tmp, 'w') as f:
        f.write(data)
    os.replace(tmp, path)
    return {'id': gid}


def delete_game(d, folder=GAMES):
    path = game_path(folder, d.get('id'))
    if d['id'].startswith('starter-'):
        raise Nope("Starter games can't be deleted.", 400)
    if os.path.isfile(path):
        os.remove(path)
    return {}


def mix_night(d, folder=GAMES, starters=STARTERS, rng=random):
    """🎲 A ready night of 4 rounds, each from a different starter game, with at most one clip round (YouTube needs internet).
    It's saved as an ordinary game, games/mixed-night.json, so each new mix replaces the last; Duplicate one to keep it."""
    picks = [read_game(g['id'], folder, starters) for g in list_games(None, starters) if not g.get('broken')]
    if len(picks) < 4:
        raise Nope('Mixing a night needs at least 4 starter games', 400)
    rng.shuffle(picks)
    clip = lambda c: any(q.get('media') for q in c['questions'])
    rounds = []
    for g in picks:
        options = [c for c in g['categories'] if not (clip(c) and any(map(clip, rounds)))]
        if options:
            rounds.append(rng.choice(options))
        if len(rounds) == 4:
            break
    for c in rounds:
        for q in c['questions']:
            q.pop('id', None)  # fresh ids: two starter games could (rarely) share one
    return write_game({'id': 'mixed-night', 'game': {'title': 'Mixed Night', 'categories': rounds}}, folder)


def safe_media_path(p):
    """A path under media/ that can't escape it and has a media file extension."""
    parts = str(p).split('/')
    return all(SAFE_PART.fullmatch(x) and x not in ('.', '..') for x in parts) and os.path.splitext(p)[1][1:].lower() in UPLOAD_EXTS


def media_files(g, media=MEDIA):
    """The files under media/ that a game uses: names with an extension as they are; names without one in any media
    extension, plus their -reveal pictures."""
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
    """Unpack a shared game: check game.json, copy its media in (a clash with a different file gets a new name in
    uploads/), save the game under a new id. Unsafe or unknown members are skipped and counted."""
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
        files, added, skipped = {}, 0, 0
        for info in z.infolist():
            if info.filename == 'game.json' or info.is_dir():
                continue
            p = info.filename[len('media/'):] if info.filename.startswith('media/') else ''
            if not safe_media_path(p) or info.file_size > MAX_UPLOAD:
                skipped += 1
                continue
            files[p] = info

        def stem(p):  # a picture and its reveal (stem-reveal.ext) are one family
            s = os.path.splitext(p)[0]
            return s[:-len('-reveal')] if s.endswith('-reveal') else s

        def clashes(p):  # a file already in media/ with different bytes
            if not os.path.exists(os.path.join(media, p)):
                return False
            with open(os.path.join(media, p), 'rb') as f:
                return f.read() != z.read(files[p])

        clash = {stem(p) for p in files if clashes(p)}
        tokens = {s: secrets.token_hex(4) for s in clash}  # a clash moves the whole family under one token
        moved, stems = {}, {}
        for p, info in files.items():
            s = stem(p)
            if s in tokens:
                moved[p] = f'uploads/{tokens[s]}-{os.path.basename(p)}'
                stems[s] = f'uploads/{tokens[s]}-{os.path.basename(s)}'
                new = moved[p]
            elif os.path.exists(os.path.join(media, p)):
                continue  # already here
            else:
                new = p
            dest = os.path.join(media, new)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, 'wb') as f:
                f.write(z.read(info))
            added += 1
    for c in g['categories']:
        for q in c['questions']:
            m = q.get('media') or {}
            f = m.get('file')
            if f in moved:  # a reference with an extension
                m['file'] = moved[f]
            elif f in stems:  # a reference by stem: the app finds .jpg and -reveal.png from it
                m['file'] = stems[f]
    return {'id': write_game({'game': g}, folder)['id'], 'media': added, 'skipped': skipped}


def store_upload(stream, size, name, folder=UPLOADS):
    """Copy exactly `size` bytes from `stream` into folder; a cut-off upload leaves nothing behind."""
    if size <= 0:
        raise Nope('The file is empty', 400)
    if size > MAX_UPLOAD:
        raise Nope('That file is too big (over 200 MB)', 413)
    name = upload_name(name)
    os.makedirs(folder, exist_ok=True)
    path, left = os.path.join(folder, name), size
    try:
        with open(path + '.tmp', 'wb') as f:
            while left > 0:
                chunk = stream.read(min(left, 1 << 20))
                if not chunk:
                    raise Nope('The upload was cut off', 400)
                f.write(chunk)
                left -= len(chunk)
        os.replace(path + '.tmp', path)
    finally:
        if os.path.exists(path + '.tmp'):
            os.remove(path + '.tmp')
    return {'file': 'uploads/' + name}


def save_results(d, folder=RESULTS):
    """Final step: keep the night's scores and answers on the laptop. A night re-saving passes its file name back to overwrite it."""
    name = d.get('file')
    if not name:
        gid = d.get('game')
        game_path(folder, gid)  # same rules as game ids
        name = time.strftime('%Y-%m-%d-%H%M') + '-' + gid
    if not isinstance(name, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}-\d{4}-[a-z0-9-]{1,60}', name):
        raise Nope('That results file name isn\'t allowed', 400)
    data = json.dumps(d.get('results'), ensure_ascii=False, indent=1)
    if len(data.encode()) > MAX_RESULTS:
        raise Nope('The results are too big to save (over 2 MB)', 400)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name + '.json')
    tmp = f'{path}.{secrets.token_hex(4)}.tmp'
    with open(tmp, 'w') as f:
        f.write(data)
    os.replace(tmp, path)
    return {'file': name}


def upload_name(name):
    """'My Song!.MP3' -> '1a2b3c4d-my-song.mp3'; refuses file types the game can't play."""
    base, _, ext = os.path.basename(str(name)).rpartition('.')
    ext = ext.lower()
    if not base or ext not in UPLOAD_EXTS:
        raise Nope('Only songs, videos and pictures can be uploaded (' + ', '.join(UPLOAD_EXTS) + ')', 400)
    clean = re.sub(r'[^a-z0-9]+', '-', base.lower()).strip('-')[:60] or 'file'
    return f'{secrets.token_hex(4)}-{clean}.{ext}'


# ---------- http ----------
GETS = {'/api/state': team_view, '/api/host': host_view, '/api/screen': screen_view}
POSTS = {'/api/join': join, '/api/propose': propose, '/api/vote': vote, '/api/setup': setup,
         '/api/question': set_question, '/api/timer': timer, '/api/player': move, '/api/reset': reset,
         '/api/actor': set_actor, '/api/screen': set_view}
HOST_ONLY = {host_view, setup, set_question, timer, move, reset, set_actor, set_view}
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


FILE_GETS = {'/api/games': lambda d: list_games(GAMES, STARTERS), '/api/game': lambda d: read_game(str(d.get('id'))),
             '/api/game/zip': lambda d: (game_zip(str(d.get('id'))), str(d.get('id')) + '.zip')}
FILE_POSTS = {'/api/game': write_game, '/api/game/delete': delete_game, '/api/game/mix': mix_night, '/api/results': save_results}
HOST_PAGES = ('/', '/index.html', '/editor.html')
GUEST_BLOCKED = ('/games', '/results', '/starters')


class Handler(SimpleHTTPRequestHandler):
    timeout = 60  # a phone or upload that stalls frees its thread after a minute

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path in GETS:
            return self.api(GETS[u.path], q)
        if u.path in FILE_GETS:
            return self.files(lambda: FILE_GETS[u.path](q))
        path = unquote(u.path).lower()  # macOS file names ignore case, so /Editor.html and /%65ditor.html are the same file
        if not is_host(self.client_address[0]):
            if path in HOST_PAGES:  # a guest opened a host page
                self.send_response(302)
                self.send_header('Location', '/play.html')
                return self.end_headers()
            if path.startswith(GUEST_BLOCKED):  # saved games, results and starter games hold every answer
                return self.send_error(403)
        if os.path.basename(self.translate_path(self.path)).lower().startswith('live.json'):  # holds every player id
            return self.send_error(404)
        super().do_GET()

    def do_POST(self):
        u = urlparse(self.path)
        if u.path == '/api/upload':
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            return self.files(lambda: store_upload(self.rfile, int(self.headers.get('Content-Length') or 0), q.get('name', '')))
        if u.path == '/api/game/import':
            return self.files(lambda: import_zip(self.read_body(MAX_ZIP)))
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
            if fn in (host_view, screen_view) and status == 200:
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
        return data

    def send_json(self, status, body):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def end_headers(self):
        self.send_header('Cache-Control', 'no-cache')  # always revalidate, so phones and the host never run an old copy of the game
        super().end_headers()

    def log_message(self, *a):  # every phone polls once a second; keep the terminal readable
        pass


if __name__ == '__main__':
    print(f'Host screen: http://localhost:{PORT}\nPhones join: {JOIN_URL}\n(Ctrl-C to stop)')
    ThreadingHTTPServer.request_queue_size = 128  # the default 5 drops phones when a room joins at once
    ThreadingHTTPServer(('', PORT), partial(Handler, directory=HERE)).serve_forever()
