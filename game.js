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

// Accepts youtu.be/ID, watch?v=ID, shorts/ID, embed/ID or a bare id; null if it isn't one
function youtubeId(text) {
  const s = String(text || '').trim();
  if (/^[\w-]{11}$/.test(s)) return s;
  const m = s.match(/(?:youtu\.be\/|[?&]v=|\/shorts\/|\/embed\/)([\w-]{11})/);
  return m ? m[1] : null;
}

// Included categories become the rounds index.html plays (same shape the old questions.js produced)
function gameToRounds(game) {
  return (game.categories || []).filter(c => c.included !== false).map(c => ({
    title: c.title, emoji: c.emoji || '❓', blurb: c.blurb || '', scoring: scoringText(c),
    ...(c.kind === 'act' ? { charades: true, revealLabel: 'Show prompt (actor only!)' } : {}),
    questions: c.questions.map((q, i) => ({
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

if (typeof module !== 'undefined') module.exports = { TIERS, FIXED_PART, pointsFor, scoringText, youtubeId, gameToRounds };
