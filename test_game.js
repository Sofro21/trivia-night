// Checks for game.js. Run: node test_game.js
const assert = require('assert');
const { pointsFor, scoringText, youtubeId, youtubeStart, gameToRounds, scoreResults, migrateResults, newQuestionId } = require('./game.js');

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
};

let n = 0;
for (const [name, t] of Object.entries(tests)) { try { t(); n++; } catch (e) { console.error('FAIL:', name, '\n', e.message); process.exitCode = 1; } }
if (!process.exitCode) console.log(`${n} checks passed`);
