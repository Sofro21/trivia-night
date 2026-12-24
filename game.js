// Shared by the host screen (index.html) and the editor (editor.html): turns a saved game (games/<id>.json) into rounds.
const TIERS = { Easy: 3, Medium: 6, Hard: 9 };
const FIXED_PART = { closest: 'Winner (closest without going over)', act: 'Guessed it' };

// A question's own points win; otherwise the category rule decides (i = 0-based position in the category)
function pointsFor(cat, q, i) {
  if (q.points != null && q.points !== '') return +q.points;
  const r = cat.points || {};
  return r.rule === 'ascending' ? i + 1 : r.rule === 'tiers' ? TIERS[q.tier] || 0 : +r.value || 0;
}

function scoringText(cat) {
  const r = cat.points || {}, n = (cat.questions || []).length, v = +r.value || 0;
  const rule = r.rule === 'ascending' ? `Question 1 = 1 point … question ${n} = ${n} points`
    : r.rule === 'tiers' ? 'Easy 3 · Medium 6 · Hard 9 points'
    : `${v} point${v === 1 ? '' : 's'} per question`;
  return cat.kind === 'closest' ? 'Closest WITHOUT going over wins · ' + rule : rule;
}

// Accepts youtu.be/ID, watch?v=ID, shorts/ID, embed/ID or a bare id; null if it isn't one (other sites, typos)
function youtubeId(text) {
  const s = String(text || '').trim();
  if (/^[\w-]{11}$/.test(s)) return s;
  if (!/^(?:https?:\/\/)?(?:[\w-]+\.)*(?:youtube\.com|youtu\.be)\//i.test(s)) return null;
  const m = s.match(/(?:youtu\.be\/|[?&]v=|\/shorts\/|\/embed\/)([\w-]{11})(?![\w-])/);
  return m ? m[1] : null;
}

// The start second in a pasted link (t=42, t=1m30s, start=15); null if there isn't one
function youtubeStart(text) {
  const m = String(text || '').match(/[?&#](?:t|start)=([\dhms]+)/);
  if (!m) return null;
  if (/^\d+$/.test(m[1])) return +m[1];
  const unit = u => +((m[1].match(new RegExp('(\\d+)' + u)) || [])[1] || 0);
  return unit('h') * 3600 + unit('m') * 60 + unit('s');
}

// A new question's permanent id: scores and phone answers stay with it when questions are added, moved or deleted
const newQuestionId = () => Array.from(crypto.getRandomValues(new Uint8Array(4)), b => b.toString(16).padStart(2, '0')).join('');

// Points per team from the host's results (S.res: question id -> ticks per answer part, plus Daily Double wagers).
// Results for questions that have since left the game (edited mid-night) are skipped, and so are ticks for removed answer parts.
function scoreResults(res, rounds, teams) {
  const s = Array.from({ length: teams }, () => 0), byId = {};
  rounds.forEach(R => R.questions.forEach(Q => { byId[Q.id] = Q; }));
  for (const [k, r] of Object.entries(res)) {
    const Q = byId[k];
    if (!Q) continue;
    const dd = (r.dd && r.dd.entries) || {};
    if (Number.isInteger(r.bonus) && r.bonus >= 0 && r.bonus < teams && !(r.bonus in dd)) s[r.bonus] += 1; // fastest-correct bonus (never on top of a wager)
    for (const [t, e] of Object.entries(dd)) if (e.outcome) s[t] += (e.outcome === 'right' ? 1 : -1) * e.wager;
    (r.ticks || []).slice(0, Q.parts.length).forEach(ts => ts.forEach(t => { if (!(t in dd)) s[t] += Q.points / Q.parts.length; })); // teams that wagered are scored only by their wager
  }
  return s;
}

// Results saved by position ("round.question", before questions had ids) move to the ids of the questions now there
function migrateResults(res, rounds) {
  const out = {};
  for (const [k, v] of Object.entries(res || {})) {
    const m = /^(\d+)\.(\d+)$/.exec(k), Q = m && rounds[+m[1]] && rounds[+m[1]].questions[+m[2]];
    if (!m) out[k] = v; else if (Q) out[Q.id] = v;
  }
  return out;
}

// The warm-up before Round 1: the full phone flow, worth nothing
const practiceRound = () => ({ practice: true, title: 'Practice', emoji: '🧪', blurb: 'A warm-up: try answering on your phone. No points.', scoring: 'No points',
  questions: [{ id: 'practice', q: 'Practice: what colour is a ripe banana?', points: 0, parts: [{ label: 'Answer', answer: 'Yellow' }] }] });

// Included categories with questions become the rounds index.html plays (same shape the old questions.js produced)
function gameToRounds(game) {
  return (game.categories || []).map((c, ci) => [c, ci]).filter(([c]) => c.included !== false && (c.questions || []).length).map(([c, ci]) => ({
    title: c.title, emoji: c.emoji || '❓', blurb: c.blurb || '', scoring: scoringText(c),
    ...(c.kind === 'act' ? { charades: true, revealLabel: '👁 Reveal the prompt to everyone' } : {}),
    questions: c.questions.map((q, i) => ({
      id: q.id || `p${ci}-${i}`, // hand-written files may lack ids; editor saves always have them
      q: q.q, points: pointsFor(c, q, i),
      ...(c.points.rule === 'tiers' && q.tier ? { tier: q.tier } : {}),
      ...(q.tag ? { tag: q.tag } : {}),
      ...(q.note ? { note: q.note } : {}),
      ...(c.kind === 'closest' ? { mode: 'one' } : {}),
      parts: q.parts.map(p => ({ label: p.label, answer: p.answer || '' })),
      ...(q.media ? { media: { type: q.media.type, name: q.media.file || '',
        ...((q.media.youtube || []).length ? { ids: q.media.youtube, start: q.media.start || 0 } : {}) } } : {}),
    })),
  }));
}

// Each team's outcome on one question: which answer parts it got, and its points (a Daily Double wager replaces normal points)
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
  if (Q.mode === 'one' || !Q.points) return null; // closest-number questions and the no-points practice question
  const dd = (res.dd && res.dd.entries) || {};
  let best = null;
  (at || []).forEach((t0, t) => {
    const right = Q.parts.every((_, i) => ((res.ticks || [])[i] || []).includes(t));
    if (t0 != null && right && !(t in dd) && (best == null || t0 < at[best])) best = t;
  });
  return best;
}

// ---------- suggested ticks ----------
// The host's hint after Reveal: does a team's answer look like the right one? Case, accents, spacing, punctuation, a leading
// "The", "&" vs "and", number words up to twelve and a small typo don't matter; numbers (years, counts) must match exactly.
// The answer's own (brackets) are optional, and the note's "Accept: X, Y or Z" alternatives count too. The host still decides.
const NUMBER_WORDS = 'zero one two three four five six seven eight nine ten eleven twelve'.split(' ');
function squash(s, keepArticle) {
  const t = String(s ?? '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/&/g, ' and ').trim()
    .replace(keepArticle ? /$^/ : /^(the|a|an)\s+/, '').replace(/[^a-z0-9]/g, '');
  return NUMBER_WORDS.includes(t) ? String(NUMBER_WORDS.indexOf(t)) : t;
}
function rightAnswers(answer, note) {
  const accept = /accept:?\s*(.*)$/i.exec(note || ''); // "...Accept: Colt, Filly" or "Accept: T. rex, Tyrannosaurus. 2003"
  const alts = accept ? accept[1].split(/,|;|\bor\b/).map(a => a.split(/\.\s+(?=[A-Z0-9])/)[0]) : []; // a sentence after an alternative isn't one
  return [answer, ...alts].flatMap(a => [a, String(a).replace(/\([^)]*\)/g, '')]).flatMap(a => [squash(a), squash(a, true)]).filter(Boolean); // "TheNetherlands" keeps its "The"
}
function typos(a, b) { // edit distance, where two swapped neighbours ("Itlay") count as one typo
  let prev = null, row = Array.from({ length: b.length + 1 }, (_, j) => j);
  for (let i = 1; i <= a.length; i++) {
    const next = [i];
    for (let j = 1; j <= b.length; j++) {
      next[j] = Math.min(row[j] + 1, next[j - 1] + 1, row[j - 1] + (a[i - 1] !== b[j - 1]));
      if (prev && i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) next[j] = Math.min(next[j], prev[j - 2] + 1);
    }
    prev = row; row = next;
  }
  return row[b.length];
}
function looksRight(given, answer, note) {
  const g = squash(given), digits = s => (s.match(/\d+/g) || []).join(' '); // "13 December" is never a typo of "26 December"
  if (/^\d\d$/.test(g) && /^(19|20)\d\d$/.test(squash(answer))) return squash(answer).slice(2) === g; // "'09" or "09" for 2009
  const close = (a, g) => a === g || (digits(a) === digits(g) && a.length > 3 && typos(a, g) <= (a.length > 7 ? 2 : 1));
  return !!g && rightAnswers(answer, note).some(a => close(a, g) || close(a, squash(given, true)));
}
// Per answer part, the teams whose locked answer (locked[t]: parts | 'none' | null) looks right. Closest-number: the host picks.
const suggestTicks = (Q, locked) => Q.parts.map((p, i) => Q.mode === 'one' ? []
  : (locked || []).flatMap((lk, t) => Array.isArray(lk) && looksRight(lk[i], p.answer, Q.note) ? [t] : []));

// ---------- night rules ----------
// The rules read out at the start, in plain words, for the host's team-agreement mode and bonus switch (host and TV show them)
const AGREE = {
  live: 'Anyone on your team can suggest an answer on their phone. Tap a suggestion to vote for it: the one with the most votes when time runs out is your team\'s answer.',
  phase: 'Anyone on your team can suggest an answer on their phone. When time runs out, you get 15 seconds to vote for your team\'s answer (a team with only one suggestion locks it straight away).',
  captain: 'Anyone on your team can suggest an answer on their phone, and your captain 👑 picks the team\'s answer. If the captain doesn\'t pick, the captain\'s own suggestion is sent (or the first one).',
};
const nightRules = (mode, bonus, solo) => [solo ? '📱 Scan the QR code and type your name: everyone plays on their own.' : '📱 Scan the QR code, type your name and tap your team. You stay on that team all night.',
  ...(solo ? [] : ['✍️ ' + (AGREE[mode] || AGREE.live)]),
  '⏱️ When the timer hits zero, answers lock. Late answers don\'t count.', solo ? '🤫 Keep your answers to yourself!' : '🤫 Talk quietly: the other teams can hear you!',
  '🚫 No looking answers up: phones are for answering only.',
  '🏆 Right answers score points, and harder questions score more. If a question asks for two things (like song and artist), each one scores.',
  ...(bonus ? [`⚡ The fastest ${solo ? 'player' : 'team'} to lock in a fully correct answer gets 1 extra point.`] : []), '⚖️ The host has the final say.'];

// ---------- TV screen ----------
// What the TV shows for host step `st` ({t, r, q}). Answers, notes, Daily Double outcomes, locked answers and results
// only go in once the question is revealed: the TV page may be open on any device, so it must never get them earlier.
// x = { title, rounds, res, teams, scores, tb, players: [[name..] per team], actor: {team, name} | null, locked: [parts | 'none' | null per team], media: {cmd, seq} }
function screenView(st, x) {
  const s = x.scores, w = x.tb && x.tb.winner != null ? x.tb.winner : null;
  const order = x.teams.map((_, i) => i).sort((a, b) => s[b] - s[a] || (w === b) - (w === a) || a - b); // same order as the host's leaderboard
  const v = { step: st.t, game: x.title, players: x.players || [], tied: order.length > 1 && s[order[0]] === s[order[1]] && w == null,
    standings: x.teams.map((name, t) => ({ team: t, name, score: s[t], rank: 1 + s.filter(y => y > s[t]).length, place: order.indexOf(t) })) };
  const R = x.rounds[st.r];
  const real = x.rounds.filter(r => !r.practice); // round numbers don't count the practice question
  if (R && (st.t === 'intro' || st.t === 'q')) v.round = { title: R.title, emoji: R.emoji, blurb: R.blurb, scoring: R.scoring, n: real.indexOf(R) + 1, of: real.length, charades: !!R.charades, practice: !!R.practice };
  v.scale = x.scale || 1; // TV text size, set with A- / A+ on the host
  v.sounds = x.sounds !== false; // TV sound effects (setup switch)
  if (st.t === 'setup') v.rules = nightRules(x.mode, x.bonus, x.solo); // shown under the join QR code
  const i = real.indexOf(R), perRound = r => scoreResults(x.res, [r], x.teams.length);
  if (st.t === 'intro' && i > 0) { // "After Round 1": what each team scored in the round before this one
    const got = perRound(real[i - 1]);
    v.recap = { n: i, title: real[i - 1].title };
    v.standings.forEach((s, t) => { s.gained = got[t]; });
  }
  if (st.t === 'final') { // every round's points, for each team's recap on its phone
    const per = real.map(perRound);
    v.standings.forEach((s, t) => { s.rounds = real.map((r, ri) => ({ title: r.title, emoji: r.emoji, points: per[ri][t] })); });
  }
  if (st.t === 'q') {
    const Q = R.questions[st.q], res = x.res[Q.id] || {}, dd = (res.dd && res.dd.entries) || {};
    if (res.dd && !res.dd.started) return { ...v, step: 'dd', dd: Object.keys(dd).map(t => x.teams[t]) };
    v.question = { key: Q.id, n: st.q + 1, of: R.questions.length, q: Q.q, tag: Q.tag || '', points: Q.points, tier: Q.tier || '', media: Q.media || null, parts: Q.parts.map(p => p.label) };
    v.revealed = !!res.rev;
    v.actor = x.actor || null;
    v.media = x.media || null;
    v.ddTeams = Object.keys(dd).map(t => x.teams[t]);
    if (res.rev) {
      v.answers = Q.parts.map(p => p.answer);
      v.note = Q.note || '';
      v.locked = x.locked || [];
      v.result = { key: Q.id, teams: questionResults(Q, res, x.teams.length) };
    }
  }
  if (st.t === 'tb') v.tb = { q: (x.tb && x.tb.q) || '' };
  return v;
}

// ---------- spreadsheet paste and export ----------
const SHEET_COLS = ['category', 'question', 'points', 'tier', 'media', 'youtube', 'start', 'file', 'note', 'clue'];
const MEDIA_WORDS = { song: 'audio', audio: 'audio', video: 'video', clip: 'video', picture: 'image', image: 'image', photo: 'image' };

// Text copied from Google Sheets / Excel (tabs) or a CSV file -> rows of trimmed cells; quoted cells may hold commas, tabs and line breaks
function parseSheet(text) {
  const s = String(text || '').replace(/\r\n?/g, '\n'), first = s.split('\n', 1)[0];
  const d = first.includes('\t') ? '\t' : first.split(';').length > first.split(',').length ? ';' : ','; // European Excel saves CSV with ;
  const closes = i => { // a quote opens a quoted cell only if a closing quote ends that cell; otherwise it's just text
    for (let j = i + 1; j < s.length; j++) if (s[j] === '"') { if (s[j + 1] === '"') j++; else return j + 1 === s.length || s[j + 1] === d || s[j + 1] === '\n'; }
    return false;
  };
  const rows = []; let row = [], cell = '', quoted = false;
  for (let i = 0; i < s.length; i++) {
    const ch = s[i];
    if (quoted) { if (ch !== '"') cell += ch; else if (s[i + 1] === '"') { cell += '"'; i++; } else quoted = false; }
    else if (ch === '"' && cell === '' && closes(i)) quoted = true;
    else if (ch === d) { row.push(cell); cell = ''; }
    else if (ch === '\n') { row.push(cell); rows.push(row); row = []; cell = ''; }
    else cell += ch;
  }
  if (cell !== '' || row.length) { row.push(cell); rows.push(row); }
  return rows.map(r => r.map(c => c.trim())).filter(r => r.some(Boolean));
}

// rows (first = header) -> { items: [{ category, question }], problems: ['Row 3: …'], answerColumns: ['Song', …] }
// kindOf(category title or null) -> 'questions' | 'closest' | 'act'; mediaOf(category) -> the media type to use when a row doesn't say
function sheetToQuestions(rows, kindOf, mediaOf = () => 'video') {
  const [head = [], ...body] = rows, col = {}, answers = [], items = [], problems = [];
  head.forEach((h, i) => { const k = h.toLowerCase().replace(/\s+/g, ''); if (SHEET_COLS.includes(k)) col[k] = i; else if (h) answers.push([h, i]); });
  body.forEach((r, n) => {
    const row = `Row ${n + 2}`, cell = k => (col[k] == null ? '' : r[col[k]] || ''), category = cell('category') || null, kind = kindOf(category);
    const q = { id: newQuestionId(), q: cell('question') || (kind === 'act' ? 'Act it out!' : '') };
    if (!q.q) return problems.push(`${row}: no question`);
    const filled = answers.filter(([, i]) => r[i]).map(([label, i]) => ({ label, answer: r[i] }));
    q.parts = FIXED_PART[kind] ? [{ label: FIXED_PART[kind], answer: filled.length ? filled[0].answer : '' }]
      : filled.length ? filled : [{ label: answers.length ? answers[0][0] : 'Answer', answer: '' }];
    if (cell('points')) { if (isNaN(+cell('points')) || +cell('points') < 0) return problems.push(`${row}: Points "${cell('points')}" isn't a number`); q.points = +cell('points'); }
    if (cell('tier')) { const t = Object.keys(TIERS).find(t => t.toLowerCase() === cell('tier').toLowerCase()); if (!t) return problems.push(`${row}: Tier must be Easy, Medium or Hard`); q.tier = t; }
    if (cell('note')) q.note = cell('note');
    if (cell('clue')) q.tag = cell('clue');
    const links = cell('youtube').split(/\s+/).filter(Boolean), ids = links.map(youtubeId), file = cell('file');
    if (ids.includes(null)) return problems.push(`${row}: "${links[ids.indexOf(null)]}" isn't a YouTube link`);
    if (file && (file.includes('..') || !/^[A-Za-z0-9]/.test(file))) return problems.push(`${row}: the file name "${file}" isn't allowed`);
    if (cell('start') && (isNaN(+cell('start')) || +cell('start') < 0)) return problems.push(`${row}: Start "${cell('start')}" isn't a number of seconds`);
    if (cell('media') && !MEDIA_WORDS[cell('media').toLowerCase()]) return problems.push(`${row}: Media must be song, video or picture`);
    if (kind !== 'act' && (ids.length || file || cell('media'))) {
      q.media = { type: MEDIA_WORDS[cell('media').toLowerCase()] || mediaOf(category), youtube: ids, start: cell('start') ? +cell('start') : youtubeStart(links[0]) || 0 };
      if (file) q.media.file = file;
    }
    items.push({ category, question: q });
  });
  return { items, problems, answerColumns: answers.map(([label]) => label) };
}

// The whole game as CSV text, in the same columns the paste understands (so an export can be pasted back in)
function gameToSheet(game) {
  const labels = [], words = { audio: 'song', video: 'video', image: 'picture' };
  game.categories.forEach(c => c.questions.forEach(q => q.parts.forEach(p => { if (!labels.includes(p.label)) labels.push(p.label); })));
  const csv = v => /[",\n\t]/.test(v = String(v ?? '')) ? `"${v.replace(/"/g, '""')}"` : v;
  const rows = [['Category', 'Question', 'Points', 'Tier', 'Media', 'YouTube', 'Start', 'File', 'Note', 'Clue', ...labels]];
  game.categories.forEach(c => c.questions.forEach(q => {
    const m = q.media || {};
    rows.push([c.title, q.q, q.points ?? '', q.tier || '', m.type ? words[m.type] : '', (m.youtube || []).join(' '), q.media ? m.start || 0 : '', m.file || '', q.note || '', q.tag || '',
      ...labels.map(l => (q.parts.find(p => p.label === l) || {}).answer ?? '')]);
  }));
  return rows.map(r => r.map(csv).join(',')).join('\n') + '\n';
}

if (typeof module !== 'undefined') module.exports = { TIERS, FIXED_PART, pointsFor, scoringText, youtubeId, youtubeStart, gameToRounds, scoreResults, migrateResults, newQuestionId,
  questionResults, fastestTeam, looksRight, suggestTicks, nightRules, practiceRound, screenView, parseSheet, sheetToQuestions, gameToSheet };
