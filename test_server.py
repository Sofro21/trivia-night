"""Checks for the phone-answer rules in server.py. Run: python3 test_server.py"""
import io, json, os, re, tempfile, zipfile
from server import Handler, MAX_UPLOAD, STARTERS, Nope, check_game, game_zip, give_ids, import_zip, mix_night, save_results, screen_view, set_actor, set_view, store_upload, delete_game, fresh, is_host, list_games, read_game, upload_name, write_game, handle, host_view, join, load, move, propose, save, set_question, setup, team_view, tick, timer, vote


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
    assert handle(S, host_view, {}, 2)['answers']['0.0']['0'] == {'n': 1, 'locked': None, 'at': None}


def test_save_and_load_round_trip():
    S = game(); add(S, 'Ann', 0)
    path = os.path.join(tempfile.mkdtemp(), 'live.json')
    save(S, path)
    assert load(path) == S
    assert load(path + '.missing') == fresh()


def test_going_back_keeps_a_running_question_on_phones():
    S = game(); a = add(S, 'Ann', 0)
    handle(S, set_question, {'key': '0.5', 'q': 'Q6', 'parts': ['Answer']}, 0)
    start(S)
    handle(S, set_question, {'key': '0.4', 'q': 'Q5', 'parts': ['Answer']}, 5)  # host steps back to fix a score
    handle(S, set_question, {}, 6)  # or opens the setup screen
    assert S['current']['key'] == '0.5'
    say(S, a, 'still open', now=7)
    handle(S, set_question, {'key': '0.6', 'q': 'Q7', 'parts': ['Answer']}, 8)  # moving on replaces it
    assert S['current']['key'] == '0.6'


def test_timer_buttons_act_on_the_question_the_host_sees():
    S = game()
    handle(S, set_question, {'key': '0.5', 'q': 'Q6', 'parts': ['Answer']}, 0)
    start(S)
    handle(S, set_question, {'key': '0.4', 'q': 'Q5', 'parts': ['Answer']}, 5)
    assert nope(lambda: handle(S, timer, {'action': 'lock', 'key': '0.4'}, 6)) == 'Phones are still on another question'
    assert S['times']['0.5']['deadline'] == 60


def test_shrinking_the_teams_moves_stranded_players_to_team_1():
    S = game(teams=('Red', 'Blue', 'Green')); a, c = add(S, 'Ann', 0), add(S, 'Cy', 2)
    handle(S, setup, {'teams': ['Red', 'Blue']}, 1)
    assert S['players'][c]['team'] == 0 and S['teams'][0]['captain'] == a
    assert handle(S, team_view, {'player': c}, 1)['me']['team'] == 0
    handle(S, setup, {'teams': 5}, 1)  # not a list: teams stay as they are
    assert [t['name'] for t in S['teams']] == ['Red', 'Blue']


def test_bad_question_parts_fall_back_to_one_answer():
    S = game()
    handle(S, set_question, {'key': '1.1', 'q': 'Q', 'parts': 3}, 0)
    assert S['current']['parts'] == ['Answer']


def test_host_can_remove_a_player():
    S = game(); a, b = add(S, 'Ann', 0), add(S, 'Bob', 0)
    handle(S, move, {'player': a, 'remove': True}, 0)
    assert a not in S['players'] and S['teams'][0]['captain'] == b
    assert nope(lambda: handle(S, team_view, {'player': a}, 0)) == 'Unknown player'


def test_only_the_laptop_counts_as_host():
    assert is_host('127.0.0.1') and is_host('::1') and is_host('::ffff:127.0.0.1')
    assert not is_host('192.168.1.23')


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
    assert without_ids(read_game(gid, folder)) == good_game()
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
    [g] = list_games(folder)
    assert (g['id'], g['title'], g['broken']) == ('oops', "⚠ oops (can't be read)", True) and g['error']
    assert nope(lambda: read_game('oops', folder)).startswith("This game file can't be read")


def test_upload_names_are_cleaned_and_limited_to_media():
    name = upload_name('../../My Song!.MP3')
    assert re.fullmatch(r'[0-9a-f]{8}-my-song\.mp3', name), name
    assert upload_name('photo.jpeg').endswith('-photo.jpeg')
    for bad_name in ('virus.exe', 'noext', '.mp3'):
        assert nope(lambda: upload_name(bad_name)).startswith('Only songs, videos and pictures')


def test_wrongly_shaped_game_files_are_listed_as_broken():
    folder = tempfile.mkdtemp()
    for name, body in (('no-title', {'title': None, 'categories': []}), ('no-parts', {'title': 'Z', 'categories': [{'title': 'C', 'kind': 'questions', 'points': {'rule': 'same'}, 'questions': [{'q': 'x'}]}]})):
        with open(os.path.join(folder, name + '.json'), 'w') as f:
            json.dump(body, f)
    listed = {g['id']: g for g in list_games(folder)}
    assert listed['no-title']['broken'] and listed['no-parts']['broken']
    assert listed['no-parts']['error'] == 'Category "C", question 1 needs at least one answer with a label'
    assert nope(lambda: read_game('no-parts', folder)) == "This game file can't be read: Category \"C\", question 1 needs at least one answer with a label"


def test_an_answer_part_without_a_label_is_named_clearly():
    g = good_game(); g['categories'][0]['questions'][0]['parts'].append({'label': ' ', 'answer': 'x'})
    assert refused(g) == 'Category "Films", question 1: every answer part needs a label'


def test_uploads_are_stored_whole_or_not_at_all():
    folder = tempfile.mkdtemp()
    name = store_upload(io.BytesIO(b'abc'), 3, 'clip.mp3', folder)['file'].split('/')[1]
    with open(os.path.join(folder, name), 'rb') as f:
        assert f.read() == b'abc'
    assert nope(lambda: store_upload(io.BytesIO(b'ab'), 5, 'cut.mp3', folder)) == 'The upload was cut off'
    for size in (0, -1):  # also what a missing or chunked Content-Length becomes
        assert nope(lambda: store_upload(io.BytesIO(b''), size, 'empty.mp3', folder)) == 'The file is empty'
    assert nope(lambda: store_upload(io.BytesIO(b''), MAX_UPLOAD + 1, 'big.mp4', folder)) == 'That file is too big (over 200 MB)'
    assert os.listdir(folder) == [name]  # nothing half-written is left behind


def test_game_names_with_a_trailing_newline_are_refused():
    assert nope(lambda: read_game('abc\n', tempfile.mkdtemp())) == "That game name isn't allowed"


def test_a_category_without_a_title_is_named_by_number():
    g = good_game(); g['categories'][1]['title'] = ' '
    assert refused(g) == 'Category 2 needs a title'


def without_ids(g):
    for c in g['categories']:
        for q in c['questions']:
            q.pop('id', None)
    return g


def test_saving_gives_every_question_a_permanent_id():
    folder = tempfile.mkdtemp()
    g = good_game(); g['categories'][0]['questions'].append({'id': 'kept1234', 'q': 'Kept', 'parts': [{'label': 'A', 'answer': ''}]})
    gid = write_game({'game': g}, folder)['id']
    ids = [q['id'] for c in read_game(gid, folder)['categories'] for q in c['questions']]
    assert len(ids) == 3 and len(set(ids)) == 3 and ids[1] == 'kept1234'
    assert all(re.fullmatch(r'[0-9a-f]{8}', i) for i in (ids[0], ids[2]))
    write_game({'id': gid, 'game': read_game(gid, folder)}, folder)  # saving again keeps them
    assert [q['id'] for c in read_game(gid, folder)['categories'] for q in c['questions']] == ids


def test_question_ids_must_be_unique_and_plain():
    g = good_game(); g['categories'][0]['questions'][0]['id'] = 'same'; g['categories'][1]['questions'][0]['id'] = 'same'
    assert refused(g) == 'Two questions share the id "same"'
    g = good_game(); g['categories'][0]['questions'][0]['id'] = '../x'
    assert refused(g) == "Category \"Films\", question 1 has an id that isn't allowed"


def test_stepping_back_uses_the_question_position_not_its_id():
    S = game(); a = add(S, 'Ann', 0)
    handle(S, set_question, {'key': 'zz999999', 'pos': [0, 5], 'q': 'Q6', 'parts': ['Answer']}, 0)
    start(S)
    handle(S, set_question, {'key': 'aa000000', 'pos': [0, 4], 'q': 'Q5', 'parts': ['Answer']}, 5)  # earlier question, id sorts first anyway
    assert S['current']['key'] == 'zz999999'
    handle(S, set_question, {'key': 'aa111111', 'pos': [1, 0], 'q': 'Next round', 'parts': ['Answer']}, 8)  # later question: replaces it
    assert S['current']['key'] == 'aa111111'



# ---------- TV screen, Charades actor, phone results ----------
def test_the_tv_gets_the_view_and_live_status_but_no_answers():
    S = game(); a = add(S, 'Ann', 0)
    handle(S, set_question, {'key': 'q1', 'q': 'Name the song', 'parts': ['Song']}, 0)
    handle(S, set_view, {'view': {'step': 'q', 'question': {'key': 'q1', 'q': 'Name the song'}}}, 0)
    start(S); say(S, a, 'Secret answer')
    tv = handle(S, screen_view, {}, 5)
    assert tv['view']['question']['key'] == 'q1' and tv['live']['deadline'] == 60
    assert tv['live']['teams'] == [{'n': 1, 'locked': False}, {'n': 0, 'locked': False}]
    assert 'Secret answer' not in str(tv) and a not in str(tv)
    assert handle(S, host_view, {}, 6)['screenSeen'] == 5


def test_the_tv_view_has_a_size_limit():
    S = game()
    assert nope(lambda: handle(S, set_view, {'view': {'x': 'y' * 300000}}, 0)) == 'The screen view is missing or too big'
    assert nope(lambda: handle(S, set_view, {'view': 'not a dict'}, 0)) == 'The screen view is missing or too big'


def test_an_older_tv_view_arriving_late_is_ignored():
    S = game()
    handle(S, set_view, {'view': {'seq': 2, 'step': 'q'}}, 0)
    handle(S, set_view, {'view': {'seq': 1, 'step': 'intro'}}, 0)  # sent earlier, arrived later
    assert S['view']['seq'] == 2
    handle(S, set_view, {'view': {'seq': 3, 'step': 'final'}}, 0)
    assert S['view']['step'] == 'final'


def test_only_the_actor_sees_the_charades_prompt():
    S = game(); a, b, c = add(S, 'Ann', 0), add(S, 'Bob', 0), add(S, 'Cy', 1)
    handle(S, set_question, {'key': 'act1', 'q': 'Act it out!', 'parts': ['Guessed it'], 'oral': True}, 0)
    handle(S, set_actor, {'key': 'act1', 'player': a, 'prompt': 'Shrek'}, 0)
    view = lambda p: handle(S, team_view, {'player': p}, 1)
    assert view(a)['q']['role'] == {'role': 'actor', 'prompt': 'Shrek'}
    assert view(b)['q']['role'] == {'role': 'guessing', 'actor': 'Ann'}
    assert view(c)['q']['role'] == {'role': 'watching', 'team': 'Red', 'actor': 'Ann'}
    for v in (view(b), view(c), handle(S, host_view, {}, 1), handle(S, screen_view, {}, 1)):
        assert 'Shrek' not in str(v)
    handle(S, set_question, {'key': 'act2', 'q': 'Act it out!', 'parts': ['Guessed it'], 'oral': True}, 2)
    assert 'role' not in view(a)['q']  # the next prompt needs its own actor
    handle(S, set_actor, {'player': None}, 3)
    assert S['actor'] is None


def test_phones_get_their_own_result_standing_and_position():
    S = game(); a, c = add(S, 'Ann', 0), add(S, 'Cy', 1)
    handle(S, set_question, {'key': 'q1', 'q': 'Q', 'parts': ['Song', 'Artist'], 'label': 'Music · Question 4 of 12'}, 0)
    handle(S, set_view, {'view': {'result': {'key': 'q1', 'teams': [{'points': 3, 'parts': [True, False]}, {'points': 0, 'parts': [False, False]}]},
                                  'standings': [{'team': 0, 'name': 'Red', 'score': 31, 'rank': 1}, {'team': 1, 'name': 'Blue', 'score': 12, 'rank': 2}]}}, 0)
    vc = handle(S, team_view, {'player': c}, 1)
    assert vc['q']['label'] == 'Music · Question 4 of 12'
    assert vc['q']['result'] == {'points': 0, 'parts': [False, False]} and vc['standing']['rank'] == 2
    assert handle(S, team_view, {'player': a}, 1)['q']['result']['points'] == 3
    handle(S, set_question, {'key': 'q2', 'q': 'Next', 'parts': ['Answer']}, 2)
    assert 'result' not in handle(S, team_view, {'player': a}, 2)['q']  # results belong to their own question


def test_results_are_saved_once_per_night():
    folder = tempfile.mkdtemp()
    name = save_results({'game': '2000s-trivia-night', 'results': {'teams': [1]}}, folder)['file']
    assert re.fullmatch(r'\d{4}-\d{2}-\d{2}-\d{4}-2000s-trivia-night', name)
    save_results({'file': name, 'results': {'teams': [2]}}, folder)  # reaching Final again overwrites the same file
    assert os.listdir(folder) == [name + '.json']
    with open(os.path.join(folder, name + '.json')) as f:
        assert json.load(f) == {'teams': [2]}
    assert nope(lambda: save_results({'game': '../x', 'results': {}}, folder)) == "That game name isn't allowed"
    assert nope(lambda: save_results({'file': '../../server', 'results': {}}, folder)) == "That results file name isn't allowed"
    assert nope(lambda: save_results({'game': 'g', 'results': 'x' * (3 * 1024 * 1024)}, folder)) == 'The results are too big to save (over 2 MB)'


# ---------- starter games, game zips, answer times ----------
def test_proposals_and_locked_answers_carry_their_time():
    S = game(); a, b = add(S, 'Ann', 0), add(S, 'Bob', 1); start(S)
    say(S, a, 'A', '', now=5); say(S, a, 'A2', '', now=8)  # updating an answer counts from the update
    say(S, b, 'B', '', now=7)
    tick(S, 61)
    assert S['answers']['0.0']['0']['at'] == 8 and S['answers']['0.0']['1']['at'] == 7
    assert handle(S, host_view, {}, 62)['answers']['0.0']['1'] == {'n': 1, 'locked': ['B', ''], 'at': 7}


def starter_folders():
    games, starters = tempfile.mkdtemp(), tempfile.mkdtemp()
    with open(os.path.join(starters, '80s-night.json'), 'w') as f:
        json.dump({**good_game(), 'title': '80s Night'}, f)
    write_game({'game': {**good_game(), 'title': 'Zebra Quiz'}}, games)
    return games, starters


def test_starter_games_are_listed_after_your_own_and_are_read_only():
    games, starters = starter_folders()
    listed = list_games(games, starters)
    assert [(g['id'], g.get('starter', False)) for g in listed] == [('zebra-quiz', False), ('starter-80s-night', True)]
    assert read_game('starter-80s-night', games, starters)['title'] == '80s Night'
    assert nope(lambda: write_game({'id': 'starter-80s-night', 'game': good_game()}, games)) == "Starter games can't be changed. Duplicate it to make your own copy."
    assert nope(lambda: delete_game({'id': 'starter-80s-night'}, games)) == "Starter games can't be deleted."
    assert write_game({'game': {**good_game(), 'title': 'Starter quiz'}}, games)['id'] == 'my-starter-quiz'


def test_the_game_list_tells_the_picker_each_games_rounds_media_and_level():
    games, starters = starter_folders()
    write_game({'game': {**good_game(), 'title': 'Hard Quiz', 'level': 'Hard'}}, games)
    listed = {g['id']: g for g in list_games(games, starters)}
    assert listed['hard-quiz']['level'] == 'Hard' and listed['zebra-quiz']['level'] is None
    assert listed['starter-80s-night']['emojis'] == ['🎬', '❓'] and listed['starter-80s-night']['media'] == ['video']
    assert refused({**good_game(), 'level': 'Impossible'}) == 'The difficulty must be Easy, Medium or Hard'


def mix_starters(n):
    """n small starter games of 2 rounds each; the first round of every game is a clip round."""
    starters = tempfile.mkdtemp()
    for i in range(n):
        clip, text = good_game()['categories']
        g = {'title': f'Game {i}', 'categories': [{**clip, 'title': f'Clips {i}'}, {**text, 'title': f'Words {i}'}]}
        give_ids(g)
        with open(os.path.join(starters, f'game-{i}.json'), 'w') as f:
            json.dump(g, f)
    return starters


def test_mix_a_night_takes_four_rounds_from_different_starter_games_with_at_most_one_clip_round():
    import random
    games, starters = tempfile.mkdtemp(), mix_starters(6)
    for seed in range(20):
        out = mix_night({}, games, starters, random.Random(seed))
        assert out == {'id': 'mixed-night'}
        g = read_game('mixed-night', games, starters)
        titles = [c['title'] for c in g['categories']]
        assert len(titles) == 4 and len({t.split()[-1] for t in titles}) == 4, titles  # 4 rounds, 4 different games
        assert sum(t.startswith('Clips') for t in titles) <= 1, titles
    assert [x['id'] for x in list_games(games)] == ['mixed-night']  # each mix replaces the last
    assert nope(lambda: mix_night({}, games, mix_starters(3))) == 'Mixing a night needs at least 4 starter games'


def test_a_game_zip_carries_its_media_and_imports_as_a_new_game():
    games, starters = starter_folders()
    media = tempfile.mkdtemp(); os.makedirs(os.path.join(media, 'uploads')); os.makedirs(os.path.join(media, 'price'))
    for p, body in (('uploads/1a2b3c4d-up.mp4', b'video'), ('price/eggs.jpg', b'eggs'), ('price/eggs-reveal.png', b'reveal')):
        with open(os.path.join(media, p), 'wb') as f:
            f.write(body)
    g = good_game(); g['categories'][1]['questions'][0]['media'] = {'type': 'image', 'youtube': [], 'start': 0, 'file': 'price/eggs'}
    gid = write_game({'game': g}, games)['id']
    data = game_zip(gid, games, starters, media)
    assert sorted(zipfile.ZipFile(io.BytesIO(data)).namelist()) == ['game.json', 'media/price/eggs-reveal.png', 'media/price/eggs.jpg', 'media/uploads/1a2b3c4d-up.mp4']
    other_games, other_media = tempfile.mkdtemp(), tempfile.mkdtemp()
    os.makedirs(os.path.join(other_media, 'price'))
    with open(os.path.join(other_media, 'price/eggs.jpg'), 'wb') as f:
        f.write(b'different eggs')  # a clash: the imported picture gets its own name
    out = import_zip(data, other_games, other_media)
    assert out['media'] == 3 and out['skipped'] == 0
    got = read_game(out['id'], other_games)
    moved = got['categories'][1]['questions'][0]['media']['file']
    assert re.fullmatch(r'uploads/[0-9a-f]{8}-eggs', moved), moved  # the picture's stem: the app finds .jpg and -reveal.png by it
    with open(os.path.join(other_media, moved + '.jpg'), 'rb') as f:
        assert f.read() == b'eggs'
    with open(os.path.join(other_media, moved + '-reveal.png'), 'rb') as f:
        assert f.read() == b'reveal'  # the reveal moved with its picture under the same token
    with open(os.path.join(other_media, 'uploads/1a2b3c4d-up.mp4'), 'rb') as f:
        assert f.read() == b'video'


def test_unsafe_or_broken_game_zips_are_refused():
    def zipped(files):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w') as z:
            for n, body in files.items():
                z.writestr(n, body)
        return buf.getvalue()
    games, media = tempfile.mkdtemp(), tempfile.mkdtemp()
    assert nope(lambda: import_zip(b'not a zip', games, media)) == "That isn't a game file (.zip)"
    assert nope(lambda: import_zip(zipped({'media/x.mp3': 'x'}), games, media)) == 'The file has no readable game.json'
    assert nope(lambda: import_zip(zipped({'game.json': '{"title": ""}'}), games, media)).startswith('The game needs a title')
    out = import_zip(zipped({'game.json': json.dumps(good_game()), 'media/../../evil.mp3': 'x', '/abs.mp3': 'x', 'media/run.sh': 'x', 'media/ok.mp3': 'x'}), games, media)
    assert (out['media'], out['skipped']) == (1, 3)
    assert sorted(os.listdir(media)) == ['ok.mp3']


def test_shipped_starter_games_are_complete():
    for name in sorted(os.listdir(STARTERS)) if os.path.isdir(STARTERS) else []:
        if name.endswith('.json'):
            with open(os.path.join(STARTERS, name)) as f:
                g = json.load(f)
            check_game(g)
            assert [len(c['questions']) for c in g['categories']] == [10, 10, 10, 10], name
            ids = [q.get('id') for c in g['categories'] for q in c['questions']]
            assert all(ids) and len(set(ids)) == 40, name


def test_guests_cannot_fetch_saved_games_results_or_starter_games():
    class Guest(Handler):  # built without a socket: only the path, the address and the error reply are used
        def __init__(self, path):
            self.path, self.client_address, self.codes = path, ('192.168.1.23', 0), []
        def send_error(self, code, *a, **k):
            self.codes.append(code)
    for path in ('/games/zebra-quiz.json', '/results/night.json', '/starters/80s-night.json', '/Starters/80s-night.json'):
        g = Guest(path)
        g.do_GET()
        assert g.codes == [403], (path, g.codes)


def test_host_can_reopen_locked_answers():
    S = game(); a, b = add(S, 'Ann', 0), add(S, 'Bob', 1); start(S)
    say(S, a, 'Hey Ya', 'OutKast', now=5)
    assert locked(S, 0, now=61) == ['Hey Ya', 'OutKast'] and locked(S, 1, now=61) == 'none'
    handle(S, timer, {'action': 'reopen'}, 70)
    assert S['times']['0.0']['deadline'] == 100 and S['answers']['0.0']['0']['locked'] is None
    say(S, b, 'Roses', 'OutKast', now=80)  # the team whose phone died answers now; Ann's answer was kept
    assert locked(S, 0, now=101) == ['Hey Ya', 'OutKast'] and locked(S, 1, now=101) == ['Roses', 'OutKast']
    handle(S, timer, {'action': 'reopen'}, 50)  # never while answers are still open
    assert S['times']['0.0']['deadline'] == 100


def test_a_player_keeps_their_team_for_the_night():
    S = game(); a = add(S, 'Ann', 0)
    assert add(S, 'ann ', 0) == a  # same name rejoins as the same player (new phone, cleared browser)
    assert 'already on Red' in nope(lambda: add(S, 'Ann', 1))
    assert add(S, 'Bob', 1) != a  # joining later, any time, still works
    assert team_view(S, {}, 0)['sizes'] == [1, 1]


def test_any_number_of_teams():
    S = fresh(); handle(S, setup, {'teams': [f'T{i}' for i in range(30)]}, 0)
    assert len(S['teams']) == 30


def test_solo_players_each_get_a_team_of_one():
    S = fresh(); handle(S, setup, {'solo': True, 'teams': []}, 0)
    assert team_view(S, {}, 0)['solo'] is True
    a, b = add(S, 'Ann', None), add(S, 'Bob', None)
    assert [t['name'] for t in S['teams']] == ['Ann', 'Bob'] and S['players'][b]['team'] == 1
    assert add(S, 'ann', None) == a and len(S['teams']) == 2  # rejoining doesn't make a second team
    handle(S, setup, {'teams': ['Ann the Great'], 'solo': True}, 0)  # the host renames before it knows about Bob
    assert [t['name'] for t in S['teams']] == ['Ann the Great', 'Bob'] and S['players'][b]['team'] == 1
    assert 'name' in nope(lambda: add(S, ' ', None))


def test_removing_empty_teams_keeps_everyone_on_their_team():
    S = fresh(); handle(S, setup, {'teams': ['A', 'B', 'C', 'D', 'E']}, 0)
    b, d = add(S, 'Bo', 1), add(S, 'Di', 3)
    assert 'joined' in nope(lambda: handle(S, setup, {'drop': [1]}, 0))
    handle(S, set_question, {'key': '0.0', 'q': 'Q', 'parts': ['A']}, 0); start(S); say(S, d, 'Paris')
    handle(S, setup, {'drop': [0, 2, 4]}, 0)
    assert [t['name'] for t in S['teams']] == ['B', 'D'] and S['players'][b]['team'] == 0 and S['players'][d]['team'] == 1
    assert S['answers']['0.0']['1']['proposals'][0]['parts'] == ['Paris'] and set(S['answers']['0.0']) == {'1'}  # D's answer moved with D


def test_the_host_learns_when_the_tv_was_started():
    S = fresh()
    screen_view(S, {}, 5)
    assert host_view(S, {}, 5)['screenStarted'] == 0
    screen_view(S, {'started': '1'}, 9)
    assert host_view(S, {}, 9)['screenStarted'] == 9


if __name__ == '__main__':
    tests = [f for n, f in sorted(globals().items()) if n.startswith('test_')]
    for f in tests:
        f()
    print(f'{len(tests)} checks passed')
