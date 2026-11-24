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
