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

// Included categories with questions become the rounds index.html plays (same shape the old questions.js produced)
function gameToRounds(game) {
  return (game.categories || []).map((c, ci) => [c, ci]).filter(([c]) => c.included !== false && (c.questions || []).length).map(([c, ci]) => ({
    title: c.title, emoji: c.emoji || '❓', blurb: c.blurb || '', scoring: scoringText(c),
    ...(c.kind === 'act' ? { charades: true, revealLabel: 'Show prompt (actor only!)' } : {}),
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

if (typeof module !== 'undefined') module.exports = { TIERS, FIXED_PART, pointsFor, scoringText, youtubeId, youtubeStart, gameToRounds, scoreResults, migrateResults, newQuestionId };
