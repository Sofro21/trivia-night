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
