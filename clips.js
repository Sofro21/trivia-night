// YouTube sources for every song / clip / intro (all checked to allow embedding).
// ids = first is tried first, the rest are backups. start = second to begin at; plays CLIP_SECONDS (30) from there.
// A local file in media/<name>.* always wins if present.
const CLIPS = {
  'music/i-know-you-want-me-calle-ocho': { ids: ["E2tMV96xULk", "8F8nBXEYP2g"], start: 20 },
  'music/i-gotta-feeling': { ids: ["uSD4vsh1zDA"], start: 20 },
  'music/chasing-cars': { ids: ["GemKqzILV4w"], start: 20 },
  'music/girlfriend': { ids: ["Bg59q4puhmg"], start: 20 },
  'music/sexyback': { ids: ["3gOHvDP_vCs"], start: 20 },
  'music/dragostea-din-tei': { ids: ["YnopHCL1Jk8", "56TKq_qIb40"], start: 20 },
  'music/are-you-gonna-be-my-girl': { ids: ["tuK6n2Lkza0"], start: 20 },
  'music/take-me-out': { ids: ["Ijk4j-r7qPA", "GhCXAiNz9Jo"], start: 20 },
  'music/time-to-pretend': { ids: ["B9dSYgd5Elk"], start: 20 },
  'music/mr-saxobeat': { ids: ["nwsewSMWIas"], start: 20 },
  'music/around-the-world': { ids: ["Se237UXFKlQ", "4O86JJHoiRg"], start: 20 },
  'music/animal-i-have-become': { ids: ["xqds0B_meys"], start: 20 },
  'movies/the-office': { ids: ["dBUGfs9rwms", "ClzJkv3dpY8"], start: 0 },
  'movies/ratatouille': { ids: ["lsEPqUmHDTo", "4ld9EP5yAX4"], start: 0 },
  'movies/the-lord-of-the-rings-the-fellowship-of-the-ring': { ids: ["GwmJ76VjXaE", "3bReJswiMGM", "mJZZNHekEQw"], start: 0 },
  'movies/the-hangover': { ids: ["4VJCqtz-vBU", "rI3oRil4LHM"], start: 0 },
  'movies/how-i-met-your-mother': { ids: ["8Ijk3nepXmM", "Dqf1BmN4Dag"], start: 0 },
  'movies/school-of-rock': { ids: ["ctTSLWXE58o"], start: 0 },
  'movies/national-treasure': { ids: ["jCF3tb_8OL8", "AviSocVyEWI"], start: 0 },
  'movies/the-pursuit-of-happyness': { ids: ["5GYP-HSmtFY", "nGNHrq0ecxY"], start: 0 },
  'movies/zoolander': { ids: ["PfihDS0OCwg", "D519hT7-ytY"], start: 0 },
  'movies/american-psycho': { ids: ["6hShPRFSEpM", "cISYzA36-ZY"], start: 0 },
  'movies/idiocracy': { ids: ["kIZ9YuPm_Ls", "ZMHfBobgLSI"], start: 0 },
  'movies/superbad': { ids: ["2HTHPtoNJLk", "vqQmTyOHTsw"], start: 0 },
  'cartoons/intro-phineas-and-ferb': { ids: ["NkQrKxTFARM", "IQL3B4o5rLk"], start: 0 },
};
ROUNDS.forEach(R => R.questions.forEach(Q => { if (Q.media && CLIPS[Q.media.name]) Object.assign(Q.media, CLIPS[Q.media.name]); }));
