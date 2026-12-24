// Shared by the host screen (index.html), the TV screen (screen.html) and the editor (editor.html).
const COLORS = ['#ff4fa3', '#29d3ff', '#ffd23f', '#7cf29a', '#b388ff', '#ff8a4c'];
const CLIP_SECONDS = 30;
const col = i => +i < COLORS.length ? COLORS[+i] : `hsl(${Math.round(+i * 137.5) % 360} 85% 68%)`; // past 6 teams: new, well-spread colours
const fmt = n => String(Math.round(n * 10) / 10); // multi-part questions can give halves: at most one decimal place

const h = (tag, props = {}, ...kids) => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k === 'class') e.className = v;
    else if (k === 'style') e.style.cssText = v;
    else if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k.startsWith('data-')) e.setAttribute(k, v);
    else e[k] = v;
  }
  e.append(...kids.flat().filter(x => x != null && x !== false));
  return e;
};

// one sound player for the whole page; a click calls audioCtx().resume() so browsers (Safari especially) let it play later
let actx;
const audioCtx = () => actx ??= new (window.AudioContext || window.webkitAudioContext)();
addEventListener('pointerdown', () => { try { audioCtx().resume(); } catch {} }, { once: true });
function beep() { try { const c = audioCtx(), o = c.createOscillator(); c.resume(); o.connect(c.destination); o.frequency.value = 880; o.start(); o.stop(c.currentTime + .6); } catch {} }
// The TV's sound effects: a soft click each second of the last 10, and a rising chime on Reveal
function tone(freq, at, dur, vol) {
  try {
    const c = audioCtx(), o = c.createOscillator(), g = c.createGain(), t = c.currentTime + at;
    o.frequency.value = freq; g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(.001, t + dur);
    o.connect(g).connect(c.destination); o.start(t); o.stop(t + dur);
  } catch {}
}
const sfxTick = () => tone(1400, 0, .05, .12);
const sfxReveal = () => [523, 659, 784, 1047].forEach((f, i) => tone(f, i * .09, .45, .18));

// ---------- media ----------
const EXTS = { audio: ['mp3', 'm4a', 'wav', 'ogg', 'mp4'], video: ['mp4', 'mov', 'webm', 'm4v'], image: ['jpg', 'jpeg', 'png', 'webp', 'gif'] };
function loadMedia(m, ok, fail) {
  const ex = /\.[a-z0-9]{2,4}$/i.test(m.name) ? [''] : EXTS[m.type]; let i = 0, done = false; // uploads keep their extension; older media names try mp3/m4a/...
  const el = document.createElement(m.type === 'image' ? 'img' : m.type);
  if (m.type !== 'image') el.preload = 'metadata';
  el.addEventListener(m.type === 'image' ? 'load' : 'loadedmetadata', () => { done = true; ok(el); });
  const next = () => { if (done) return; if (i < ex.length) { const e = ex[i++]; el.src = `media/${m.name}${e && '.' + e}`; } else fail(); };
  el.addEventListener('error', next);
  next();
}

// YouTube embed hidden behind a black cover until Reveal; plays CLIP_SECONDS from m.start, falls back through m.ids. Returns {play, pause, restart}:
// play resumes a clip paused part-way through, restart always goes back to m.start.
let ytApi;
const ytReady = () => ytApi ??= new Promise(res => { window.onYouTubeIframeAPIReady = res; document.head.append(h('script', { src: 'https://www.youtube.com/iframe_api' })); });
function ytEl(m, box) {
  const t0 = m.start || 0, ids = [...m.ids], frame = h('div', { class: 'ytframe' });
  const watch = m.type === 'video', cover = h('div', { class: 'ytcover' }, watch ? '▶' : '🎧'); // watch = picture visible once playing; otherwise hidden until Reveal
  let p, ready = false, iv, ct, wanted = false; // ct: keeps the cover on for YouTube's first ~3s of on-screen title/UI, and whenever paused; wanted: play once ready
  const play = (fromStart = false) => {
    wanted = true; if (!ready) return;
    const at = p.getCurrentTime();
    clearInterval(iv);
    if (fromStart || !(at > t0 + .5 && at < t0 + CLIP_SECONDS - 1)) p.seekTo(t0, true);
    p.playVideo();
    iv = setInterval(() => { if (!box.isConnected) clearInterval(iv); else if (p.getCurrentTime() >= Math.min(t0 + CLIP_SECONDS, p.getDuration() - 1.5)) { // stop before the end so YouTube's end screen never shows
      p.pauseVideo(); clearInterval(iv); } }, 250);
  };
  const pause = () => { wanted = false; if (ready) { clearInterval(iv); p.pauseVideo(); } };
  const make = () => {
    ready = false; if (p && p.destroy) p.destroy();
    if (!ids.length) return box.replaceChildren(h('div', { class: 'missing' }, '⚠ Could not load the YouTube clip (offline, or embedding blocked).'),
      h('a', { class: 'btn pink', href: `https://www.youtube.com/watch?v=${m.ids[0]}&t=${t0}`, target: '_blank' }, '▶ Open on YouTube'));
    const holder = h('div'); frame.replaceChildren(holder);
    p = new YT.Player(holder, { videoId: ids.shift(), playerVars: { controls: 0, disablekb: 1, rel: 0, modestbranding: 1, playsinline: 1, fs: 0, iv_load_policy: 3, start: t0 }, events: { onReady: () => { ready = true; if (wanted) play(); }, onStateChange: e => { if (!watch) return; clearTimeout(ct); if (e.data === 1) ct = setTimeout(() => cover.classList.add('off'), 3000); else if ([0, 2, 5].includes(e.data)) cover.classList.remove('off'); }, onError: make } });
  };
  box.replaceChildren(h('div', { class: 'ytbox' + (watch ? ' ytwatch' : '') }, frame, cover));
  ytReady().then(make);
  setTimeout(() => { if (!p) { ids.length = 0; make(); } }, 8000);
  return { play: () => play(), pause, restart: () => play(true) };
}

const playLabel = onTv => `▶ Play ${CLIP_SECONDS}s clip` + (onTv ? ' on the TV' : ''); // the host refreshes it as the TV comes and goes

// The media for a question. Returns a box with play() (resumes) / pause() / restart().
// opts.controls === false: no buttons (the TV, driven by the host). opts.remote(): true when a TV is connected, then the buttons call opts.send('play' | 'pause') instead.
function mediaEl(m, opts = {}) {
  const box = h('div', { class: 'media' }), out = h('div');
  let player = { play() {}, pause() {}, restart() {} }, wanted = false;
  box.play = () => { wanted = true; player.play(); };
  box.pause = () => { wanted = false; player.pause(); };
  box.restart = () => { wanted = true; player.restart(); };
  const press = cmd => () => (opts.remote && opts.remote() ? opts.send(cmd) : box[cmd]());
  box.append(out);
  if (m.type !== 'image' && opts.controls !== false) box.append(h('div', { class: 'row', style: 'margin-top:10px' },
    h('button', { class: 'btn playbtn', onclick: press('play') }, playLabel(opts.remote && opts.remote())),
    h('button', { class: 'btn ghost', onclick: press('pause') }, '⏸ Pause'),
    h('button', { class: 'btn ghost', onclick: press('restart') }, '⏮ Restart')));
  const fallback = () => {
    if (m.ids) { player = ytEl(m, out); if (wanted) player.play(); return; }
    out.replaceChildren(m.yt
      ? h('a', { class: 'btn pink', href: 'https://www.youtube.com/results?search_query=' + encodeURIComponent(m.yt), target: '_blank' }, '▶ Open on YouTube')
      : h('div', { class: 'missing' }, opts.controls === false ? '📁 Media missing' // the TV: a file name could give the answer away
        : m.name ? `📁 media missing: media/${m.name}.(${EXTS[m.type].join('/')})` : '📁 No song, video or picture set for this question (✏️ Edit games)'));
  };
  if (!m.name) { fallback(); return box; }
  loadMedia(m, el => {
    if (m.type === 'image') return out.replaceChildren(el);
    const t0 = m.start || 0;
    el.currentTime = t0;
    el.addEventListener('timeupdate', () => { if (el.currentTime >= t0 + CLIP_SECONDS) { el.pause(); el.currentTime = t0; } });
    const go = fromStart => { if (fromStart || !(el.currentTime > t0 + .5 && el.currentTime < t0 + CLIP_SECONDS - 1)) el.currentTime = t0; el.play().catch(() => {}); };
    player = { play: () => go(false), pause() { el.pause(); }, restart: () => go(true) };
    out.replaceChildren(m.type === 'audio' ? h('div', { class: 'blackscreen' }, h('div', { class: 'big' }, '🎧'), el) : el);
    if (wanted) player.play();
  }, fallback);
  return box;
}
