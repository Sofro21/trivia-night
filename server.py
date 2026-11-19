#!/usr/bin/env python3
"""Trivia night server: serves the game files plus a small JSON API so phones can answer.
Run: python3 server.py   (standard library only)"""
import json, os, secrets, socket, threading, time, traceback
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


def is_host(addr):
    """Only the laptop running the server may drive the game; phones on the Wi-Fi are players."""
    return addr in ('127.0.0.1', '::1', '::ffff:127.0.0.1')


def order(key):
    """'2.7' -> (2, 7), so question keys compare in game order."""
    try:
        return tuple(int(x) for x in str(key).split('.'))
    except ValueError:
        return ()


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
    if isinstance(d.get('teams'), list) and d['teams']:
        names = [str(n).strip()[:30] or f'Team {i + 1}' for i, n in enumerate(d['teams'])][:12]
        old = S['teams']
        S['teams'] = [{'name': n, 'captain': old[i]['captain'] if i < len(old) else None} for i, n in enumerate(names)]
        for pid, p in S['players'].items():
            if p['team'] >= len(names):  # their team was removed: move them to team 1
                p['team'] = 0
                if S['teams'][0]['captain'] is None:
                    S['teams'][0]['captain'] = pid
    if d.get('mode') in MODES:
        S['mode'] = d['mode']
    if isinstance(d.get('timer'), int):
        S['timer'] = min(600, max(10, d['timer']))
    return {}


def set_question(S, d, now):
    """The host sends the question on screen; an empty body means no question (intro, setup, final)."""
    c = S['current']
    t = c and S['times'].get(c['key'])
    if t and t.get('deadline') is not None and phase(t, now) != 'locked' and (not d.get('key') or order(d['key']) < order(c['key'])):
        return {}  # a timer is running: stepping back (e.g. to fix a score) leaves it on the phones
    if not d.get('key'):
        S['current'] = None
        return {}
    parts = d.get('parts') if isinstance(d.get('parts'), list) and d['parts'] else ['Answer']
    S['current'] = {'key': str(d['key']), 'q': str(d.get('q') or ''), 'parts': [str(x) for x in parts],
                    'numeric': bool(d.get('numeric')), 'oral': bool(d.get('oral'))}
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


# ---------- http ----------
GETS = {'/api/state': team_view, '/api/host': host_view}
POSTS = {'/api/join': join, '/api/propose': propose, '/api/vote': vote, '/api/setup': setup,
         '/api/question': set_question, '/api/timer': timer, '/api/player': move, '/api/reset': reset}
HOST_ONLY = {host_view, setup, set_question, timer, move, reset}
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
        if u.path in ('/', '/index.html') and not is_host(self.client_address[0]):  # a guest opened the main link
            self.send_response(302)
            self.send_header('Location', '/play.html')
            return self.end_headers()
        if os.path.basename(self.translate_path(self.path)).lower().startswith('live.json'):  # holds every player id
            return self.send_error(404)
        super().do_GET()

    def do_POST(self):
        path = urlparse(self.path).path
        if path not in POSTS:
            return self.send_error(404)
        try:
            d = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)) or b'{}')
        except (ValueError, RecursionError):
            d = None
        self.api(POSTS[path], d if isinstance(d, dict) else {}, write=True)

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
    ThreadingHTTPServer(('', PORT), partial(Handler, directory=HERE)).serve_forever()
