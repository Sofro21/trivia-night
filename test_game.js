// Checks for game.js. Run: node test_game.js
const assert = require('assert');
const { pointsFor, scoringText, youtubeId, youtubeStart, gameToRounds, scoreResults, migrateResults, newQuestionId, screenView, parseSheet, sheetToQuestions, gameToSheet, questionResults, fastestTeam, looksRight, suggestTicks, nightRules } = require('./game.js');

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
    assert.deepStrictEqual(rounds[0].questions[0], { id: 'p1-0', q: 'How much?', points: 1, mode: 'one', parts: [{ label: 'Winner', answer: '€2' }], media: { type: 'image', name: 'price/eggs' } });
    assert.strictEqual(rounds[1].charades, true);
    assert.strictEqual(rounds[1].questions[0].tag, 'Movies');
    assert.deepStrictEqual(rounds[2].questions[0].media, { type: 'audio', name: '', ids: ['dQw4w9WgXcQ'], start: 20 });
    assert.strictEqual(rounds[2].questions[0].points, 3);
  },
  'scores skip questions that left the game and ticks for removed answer parts'() {
    const rounds = [{ questions: [{ id: 'q1', points: 6, parts: [{}, {}] }] }];
    const res = {
      q1: { ticks: [[0], [0, 1], [1]], dd: null },     // a third part was removed in the editor: its tick doesn't count
      gone: { ticks: [[1]], dd: null },                // that question was deleted, or its round switched off: ignored, no crash
    };
    assert.deepStrictEqual(scoreResults(res, rounds, 2), [6, 3]);
  },
  'daily double wagers replace the normal points for teams that wagered'() {
    const rounds = [{ questions: [{ id: 'q1', points: 4, parts: [{}] }] }];
    const res = { q1: { ticks: [[0, 1]], dd: { entries: { 0: { wager: 5, outcome: 'wrong' } } } } };
    assert.deepStrictEqual(scoreResults(res, rounds, 2), [-5, 4]);
  },
  'youtube parsing refuses typos and other sites'() {
    for (const bad of ['https://youtu.be/dQw4w9WgXcQQ', 'https://vimeo.com/watch?v=dQw4w9WgXcQ', 'https://example.com/embed/dQw4w9WgXcQ'])
      assert.strictEqual(youtubeId(bad), null, bad);
  },
  'the start time in a pasted link is read'() {
    assert.strictEqual(youtubeStart('https://youtu.be/dQw4w9WgXcQ?t=42'), 42);
    assert.strictEqual(youtubeStart('https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=1m30s'), 90);
    assert.strictEqual(youtubeStart('https://www.youtube.com/embed/dQw4w9WgXcQ?start=15'), 15);
    assert.strictEqual(youtubeStart('https://youtu.be/dQw4w9WgXcQ'), null);
  },
  'categories without questions are left out of the night'() {
    const rounds = gameToRounds({ title: 'T', categories: [
      { title: 'Empty', kind: 'questions', points: { rule: 'same', value: 1 }, questions: [] },
      { title: 'Full', kind: 'questions', points: { rule: 'same', value: 1 }, questions: [{ q: 'x', parts: [{ label: 'A', answer: 'a' }] }] }] });
    assert.deepStrictEqual(rounds.map(r => r.title), ['Full']);
  },
  'scores follow a question when questions are added or moved before it'() {
    const before = [{ questions: [{ id: 'a', points: 1, parts: [{}] }, { id: 'b', points: 2, parts: [{}] }] }];
    const after = [{ questions: [{ id: 'new', points: 1, parts: [{}] }, { id: 'b', points: 2, parts: [{}] }, { id: 'a', points: 3, parts: [{}] }] }];
    const res = { a: { ticks: [[0]] }, b: { ticks: [[1]] } };
    assert.deepStrictEqual(scoreResults(res, before, 2), [1, 2]);
    assert.deepStrictEqual(scoreResults(res, after, 2), [3, 2]); // 'a' moved to 3rd place (worth 3 now) and kept its tick
  },
  'rounds carry each question id, with a fallback for hand-written files'() {
    const [r] = gameToRounds({ title: 'T', categories: [{ title: 'C', kind: 'questions', points: { rule: 'same', value: 1 },
      questions: [{ id: 'abc12345', q: 'x', parts: [{ label: 'A' }] }, { q: 'y', parts: [{ label: 'A' }] }] }] });
    assert.deepStrictEqual(r.questions.map(q => q.id), ['abc12345', 'p0-1']);
  },
  'scores saved by position move to the question ids'() {
    const rounds = [{ questions: [{ id: 'a' }, { id: 'b' }] }];
    assert.deepStrictEqual(migrateResults({ '0.1': { ticks: [[2]] }, '5.0': { ticks: [] }, a: { ticks: [[0]] } }, rounds),
      { b: { ticks: [[2]] }, a: { ticks: [[0]] } }); // '5.0' no longer exists: dropped
  },
  'new question ids are short, plain and unique'() {
    const ids = new Set(Array.from({ length: 500 }, newQuestionId));
    assert.strictEqual(ids.size, 500);
    for (const id of ids) assert.match(id, /^[0-9a-f]{8}$/);
  },
  'the TV gets no answers, notes, results or prompts before Reveal'() {
    const rounds = gameToRounds({ title: 'T', categories: [
      { title: 'Songs', emoji: '🎵', kind: 'questions', points: { rule: 'same', value: 4 }, questions: [{ id: 's1', q: 'Name it', note: 'Secret note', parts: [{ label: 'Song', answer: 'Toxic' }, { label: 'Artist', answer: 'Britney' }] }] },
      { title: 'Act', kind: 'act', points: { rule: 'same', value: 5 }, questions: [{ id: 'a1', q: 'Act it out!', tag: 'Movies', parts: [{ label: 'Guessed it', answer: 'Shrek' }] }] }] });
    const x = res => ({ title: 'T', rounds, res, teams: ['Red', 'Blue'], scores: [4, 2], tb: {}, actor: { team: 'Red', name: 'Ann' }, locked: [['Toxic', 'Britney'], 'none'], media: { cmd: 'play', seq: 3 } });
    for (const [st, words] of [[{ t: 'q', r: 0, q: 0 }, ['Toxic', 'Britney', 'Secret note']], [{ t: 'q', r: 1, q: 0 }, ['Shrek']]]) {
      const hidden = JSON.stringify(screenView(st, x({ s1: { ticks: [[0], [0]] }, a1: { ticks: [[1]] } })));
      for (const w of words) assert.ok(!hidden.includes(w), w);
    }
    const shown = screenView({ t: 'q', r: 0, q: 0 }, x({ s1: { rev: true, ticks: [[0], [0, 1]] } }));
    assert.deepStrictEqual(shown.answers, ['Toxic', 'Britney']);
    assert.strictEqual(shown.note, 'Secret note');
    assert.deepStrictEqual(shown.result, { key: 's1', teams: [{ parts: [true, true], points: 4 }, { parts: [false, true], points: 2 }] });
    assert.deepStrictEqual(shown.standings.map(s => s.rank), [1, 2]);
    assert.deepStrictEqual(shown.question.parts, ['Song', 'Artist']);
  },
  'the TV shows the Daily Double wager screen without the question'() {
    const rounds = [{ title: 'R', questions: [{ id: 'q', q: 'Hidden question', points: 4, parts: [{ label: 'A', answer: 'x' }] }] }];
    const v = screenView({ t: 'q', r: 0, q: 0 }, { title: 'T', rounds, res: { q: { dd: { started: false, entries: { 1: { wager: 3 } } } } }, teams: ['Red', 'Blue'], scores: [0, 0] });
    assert.strictEqual(v.step, 'dd');
    assert.deepStrictEqual(v.dd, ['Blue']);
    assert.ok(!JSON.stringify(v).includes('Hidden question'));
  },
  'sheets from Google Sheets, Excel or CSV are read into rows'() {
    assert.deepStrictEqual(parseSheet('Question\tSong\n What is it? \tToxic\n\n'), [['Question', 'Song'], ['What is it?', 'Toxic']]);
    assert.deepStrictEqual(parseSheet('Question,Answer\r\n"Hello, ""you""",42\n"Two\nlines",x'), [['Question', 'Answer'], ['Hello, "you"', '42'], ['Two\nlines', 'x']]);
  },
  'pasted rows become questions, with problems listed instead of added'() {
    const rows = parseSheet([
      'question\tSong\tArtist\tpoints\t TIER \tYouTube\tStart\tNote',
      'Name it\tToxic\tBritney\t\teasy\thttps://youtu.be/dQw4w9WgXcQ?t=7\t\tA note',
      'Only song\tChasing Cars\t\t3\t\t\t\t',
      '\tNo question\t\t\t\t\t\t',
      'Bad link\tx\t\t\t\thttps://vimeo.com/1\t\t',
      'Bad tier\tx\t\t\tLegendary\t\t\t'].join('\n'));
    const { items, problems } = sheetToQuestions(rows, () => 'questions', () => 'audio');
    assert.strictEqual(items.length, 2);
    const [a, b] = items.map(i => i.question);
    assert.deepStrictEqual(a.parts, [{ label: 'Song', answer: 'Toxic' }, { label: 'Artist', answer: 'Britney' }]);
    assert.strictEqual(a.tier, 'Easy');
    assert.deepStrictEqual(a.media, { type: 'audio', youtube: ['dQw4w9WgXcQ'], start: 7 });
    assert.strictEqual(a.note, 'A note');
    assert.deepStrictEqual(b.parts, [{ label: 'Song', answer: 'Chasing Cars' }]); // the empty Artist cell is skipped
    assert.strictEqual(b.points, 3);
    assert.match(a.id, /^[0-9a-f]{8}$/);
    assert.deepStrictEqual(problems, ['Row 4: no question', 'Row 5: "https://vimeo.com/1" isn\'t a YouTube link', 'Row 6: Tier must be Easy, Medium or Hard']);
  },
  'closest and act-it-out rows use one answer with the fixed label, and the Category column picks the category'() {
    const rows = parseSheet('Category,Question,Price,Clue,Prompt\nPrices,How much? Milk,€1.20,,\nMime,,,Movies,Titanic');
    const kinds = { Prices: 'closest', Mime: 'act' };
    const { items, problems } = sheetToQuestions(rows, c => kinds[c]);
    assert.deepStrictEqual(problems, []);
    assert.deepStrictEqual(items.map(i => [i.category, i.question.q, i.question.parts]), [
      ['Prices', 'How much? Milk', [{ label: 'Winner (closest without going over)', answer: '€1.20' }]],
      ['Mime', 'Act it out!', [{ label: 'Guessed it', answer: 'Titanic' }]]]);
    assert.strictEqual(items[1].question.tag, 'Movies');
  },
  'an exported game pastes back as the same questions'() {
    const game = { title: 'G', categories: [
      { title: 'Songs', kind: 'questions', points: { rule: 'tiers' }, questions: [
        { id: 'x1', q: 'Name it, "quoted", ok', tier: 'Hard', points: 12, note: 'line1\nline2', parts: [{ label: 'Song', answer: 'Toxic' }, { label: 'Artist', answer: 'Britney' }],
          media: { type: 'audio', youtube: ['dQw4w9WgXcQ', 'E2tMV96xULk'], start: 20, file: 'uploads/1a2b3c4d-x.mp3' } }] },
      { title: 'Prices', kind: 'closest', points: { rule: 'ascending' }, questions: [{ id: 'x2', q: 'Milk?', parts: [{ label: 'Winner (closest without going over)', answer: '€1' }], media: { type: 'image', youtube: [], start: 0, file: 'price/milk' } }] },
      { title: 'Mime', kind: 'act', points: { rule: 'same', value: 5 }, questions: [{ id: 'x3', q: 'Act it out!', tag: 'Movies', parts: [{ label: 'Guessed it', answer: 'Up' }] }] }] };
    const kinds = Object.fromEntries(game.categories.map(c => [c.title, c.kind]));
    const { items, problems } = sheetToQuestions(parseSheet(gameToSheet(game)), c => kinds[c]);
    assert.deepStrictEqual(problems, []);
    const strip = ({ id, ...q }) => q;
    assert.deepStrictEqual(items.map(i => [i.category, strip(i.question)]), game.categories.flatMap(c => c.questions.map(q => [c.title, strip(q)])));
  },
  'the TV ranks ties like the host: the tiebreaker winner first, else a tie'() {
    const x = winner => ({ title: 'T', rounds: [], res: {}, teams: ['Red', 'Blue', 'Gold'], scores: [10, 12, 12], tb: { q: '', winner } });
    const order = v => [...v.standings].sort((a, b) => a.place - b.place).map(s => s.name);
    const won = screenView({ t: 'final' }, x(2));
    assert.deepStrictEqual(order(won), ['Gold', 'Blue', 'Red']);
    assert.strictEqual(won.tied, false);
    const tie = screenView({ t: 'final' }, x(null));
    assert.deepStrictEqual(order(tie), ['Blue', 'Gold', 'Red']);
    assert.strictEqual(tie.tied, true);
    assert.deepStrictEqual(tie.standings.map(s => s.rank), [3, 1, 1]); // tied teams share a rank number
  },
  'the fastest fully correct team gets the bonus'() {
    const Q = { points: 4, parts: [{}, {}] };
    const res = { ticks: [[0, 1, 2], [0, 1]], dd: { entries: { 1: { wager: 2 } } } }; // 0 and 1 got both parts, 1 wagered, 2 got one part
    assert.strictEqual(fastestTeam(Q, res, [30, 10, 5]), 0); // 1 was quicker but wagered; 2 was quickest but only half right
    assert.strictEqual(fastestTeam(Q, { ticks: [[0, 2], [0, 2]] }, [9, null, 9]), 0); // same time: the lower team number
    assert.strictEqual(fastestTeam(Q, { ticks: [[0], [0]] }, [null]), null); // no lock time, no bonus
    assert.strictEqual(fastestTeam({ ...Q, mode: 'one' }, { ticks: [[0], [0]] }, [1]), null); // closest-number questions never get it
    assert.strictEqual(fastestTeam({ ...Q, points: 0 }, { ticks: [[0], [0]] }, [1]), null); // nor the no-points practice question
  },
  'a Daily Double team never gets the bonus point'() {
    const rounds = [{ questions: [{ id: 'q', points: 4, parts: [{}] }] }];
    assert.deepStrictEqual(scoreResults({ q: { ticks: [[0]], bonus: 0, dd: { entries: { 0: { wager: 2, outcome: 'right' } } } } }, rounds, 1), [2]);
    assert.deepStrictEqual(scoreResults({ q: { ticks: [[0]], bonus: -1 } }, rounds, 1), [4]); // a broken bonus is ignored
  },
  'a team answer that looks right is spotted despite case, spaces, accents, articles and small typos'() {
    const yes = [['ghost busters', 'Ghostbusters'], ['Tchaikovski', 'Tchaikovsky'], ['7', 'Seven'], ['seven', '7'], ['the berlin wall', 'The Berlin Wall'],
      ['Berlin Wall', 'The Berlin Wall'], ['Pokémon GO', 'Pokemon Go'], ['Gotye', 'Gotye (ft. Kimbra)'], ['1440', '1,440'], ['Simon and Garfunkel', 'Simon & Garfunkel']];
    for (const [given, answer] of yes) assert.ok(looksRight(given, answer, ''), `${given} ~ ${answer}`);
    const no = [['1996', '1997'], ['26 December', '13 December'], ['Apollo 11', 'Apollo 13'], ['Berlin', 'The Berlin Wall'], ['Max', 'Mac'], ['Kimbra', 'Gotye (ft. Kimbra)'], ['', 'Paris'], ['Paris', '']];
    for (const [given, answer] of no) assert.ok(!looksRight(given, answer, ''), `${given} !~ ${answer}`);
  },
  'swapped letters count as one typo, and a short year counts'() {
    for (const [given, answer] of [['Itlay', 'Italy'], ['Pibtull', 'Pitbull'], ['Roayls', 'Royals'], ["'09", '2009'], ['09', '2009']]) assert.ok(looksRight(given, answer, ''), `${given} ~ ${answer}`);
    for (const [given, answer] of [["'08", '2009'], ['09', '9'], ['Itayl Spain', 'Italy']]) assert.ok(!looksRight(given, answer, ''), `${given} !~ ${answer}`);
  },
  'the note\'s "Accept:" alternatives count as right answers'() {
    assert.ok(looksRight('colt', 'Foal', 'Accept: Colt, Filly'));
    assert.ok(looksRight('T rex', 'Dinosaur', 'Accept: T. rex, Tyrannosaurus'));
    assert.ok(looksRight('blue surgeonfish', 'Blue tang', 'Accept: Regal blue tang, Blue surgeonfish. 2003'));
    assert.ok(looksRight('1943', '1942', 'Casablanca (1942). Accept: 1943 (general release)'));
    assert.ok(looksRight('24 ribs', '12 (24 ribs in total)', 'Accept: 12 pairs, or 24 ribs'));
    assert.ok(!looksRight('2003', 'Blue tang', 'Accept: Regal blue tang, Blue surgeonfish. 2003') && !looksRight('1985', 'Take On Me', '1985'));
  },
  'suggested ticks list the teams whose locked answer looks right, per answer part'() {
    const Q = { parts: [{ answer: 'Toxic' }, { answer: 'Britney Spears' }], note: 'Accept: Britney' };
    assert.deepStrictEqual(suggestTicks(Q, [['toxic', 'britney'], 'none', null, ['Toxik', 'Madonna']]), [[0, 3], [0]]);
    assert.deepStrictEqual(suggestTicks({ mode: 'one', parts: [{ answer: '500' }] }, [['500']]), [[]]); // closest-number: the host picks
  },
  'round intros carry each team\'s points from the round before, and the final carries every round'() {
    const rounds = [{ practice: true, title: 'P', questions: [{ id: 'p', points: 0, parts: [{}] }] },
      { title: 'One', emoji: '1️⃣', questions: [{ id: 'a', points: 3, parts: [{}] }] }, { title: 'Two', emoji: '2️⃣', questions: [{ id: 'b', points: 5, parts: [{}] }] }];
    const res = { p: { ticks: [[0, 1]] }, a: { ticks: [[1]] }, b: { ticks: [[0]] } };
    const x = { title: 'T', rounds, res, teams: ['Red', 'Blue'], scores: scoreResults(res, rounds, 2) };
    assert.strictEqual(screenView({ t: 'intro', r: 1 }, x).recap, undefined); // nothing before round one (the practice question doesn't count)
    const v = screenView({ t: 'intro', r: 2 }, x);
    assert.deepStrictEqual(v.recap, { n: 1, title: 'One' });
    assert.deepStrictEqual(v.standings.map(s => s.gained), [0, 3]);
    const f = screenView({ t: 'final' }, x);
    assert.deepStrictEqual(f.standings[0].rounds, [{ title: 'One', emoji: '1️⃣', points: 0 }, { title: 'Two', emoji: '2️⃣', points: 5 }]);
    assert.strictEqual(screenView({ t: 'q', r: 2, q: 0 }, x).standings[0].rounds, undefined); // only at the end
  },
  'the night rules follow the host\'s settings and reach the TV\'s join screen'() {
    const live = nightRules('live', false), captain = nightRules('captain', true), phase = nightRules('phase', false);
    assert.ok(live.some(r => /most votes/.test(r)) && !live.some(r => /fastest/i.test(r)));
    assert.ok(captain.some(r => /captain/.test(r)) && captain.some(r => /fastest/i.test(r)));
    assert.ok(phase.some(r => /15 seconds/.test(r)));
    const v = screenView({ t: 'setup' }, { title: 'T', rounds: [], res: {}, teams: ['Red'], scores: [0], mode: 'captain', bonus: true });
    assert.deepStrictEqual(v.rules, captain);
    assert.strictEqual(screenView({ t: 'q', r: 0, q: 0 }, { title: 'T', rounds: [{ title: 'R', questions: [{ id: 'q', q: '?', points: 1, parts: [{ label: 'A', answer: 'x' }] }] }], res: {}, teams: ['Red'], scores: [0] }).rules, undefined);
  },
  'the bonus adds a point and shows in the results'() {
    const rounds = [{ questions: [{ id: 'q', points: 4, parts: [{}, {}] }] }];
    const res = { q: { ticks: [[0, 1], [0]], bonus: 0 } };
    assert.deepStrictEqual(scoreResults(res, rounds, 2), [5, 2]);
    assert.deepStrictEqual(questionResults(rounds[0].questions[0], res.q, 2)[0], { parts: [true, true], points: 5, bonus: true });
  },
  'pasted text with semicolons or stray quote marks is read as people mean it'() {
    assert.deepStrictEqual(parseSheet('Question;Answer\nCapital of France?;Paris'), [['Question', 'Answer'], ['Capital of France?', 'Paris']]);
    assert.deepStrictEqual(parseSheet('Question\tAnswer\n"May the Force be with you" - which film?\tStar Wars\n"\tditto'),
      [['Question', 'Answer'], ['"May the Force be with you" - which film?', 'Star Wars'], ['"', 'ditto']]);
  },
  'the paste preview names the answer columns it found'() {
    const { answerColumns } = sheetToQuestions(parseSheet('Question,Song,Notes,Points\nQ,S,N,1'), () => 'questions');
    assert.deepStrictEqual(answerColumns, ['Song', 'Notes']);
  },
};

let n = 0;
for (const [name, t] of Object.entries(tests)) { try { t(); n++; } catch (e) { console.error('FAIL:', name, '\n', e.message); process.exitCode = 1; } }
if (!process.exitCode) console.log(`${n} checks passed`);
