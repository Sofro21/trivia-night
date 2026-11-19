// Songs/clips/intros play audio-only on a black screen (max 30s from `start`, default 0). After Reveal, media/<name>-reveal.(jpg|png) is shown if present.
// All questions live here. Edit freely. Media files go in media/<name>.<ext> (the app tries common extensions).
const slug = s => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
const TIER = { Easy: 3, Medium: 6, Hard: 9 };

// 10-question text rounds: points = order (1..10)
const text10 = rows => rows.map(([q, a], i) => ({ q, points: i + 1, parts: [{ label: 'Answer', answer: a }] }));

const song = (tier, [t, a, y]) => ({
  q: 'Name the song, artist and year', tier, points: TIER[tier],
  media: { type: 'audio', name: 'music/' + slug(t) },
  parts: [{ label: 'Song', answer: t }, { label: 'Artist', answer: a }, { label: 'Year', answer: y }],
});

const clip = (tier, [title, type, scene, who, year, yt]) => ({
  q: 'Name the ' + (type === 'YouTube' ? 'video' : type.toLowerCase()), tier, points: TIER[tier],
  media: { type: 'video', name: 'movies/' + slug(title), yt }, // picture is visible once playing (YouTube title/UI cropped out)
  note: 'Clip: ' + scene,
  parts: [{ label: type === 'YouTube' ? 'Video' : type, answer: title }, { label: 'Actor / creator', answer: who }, { label: 'Year', answer: year }],
});

const price = ([item, p, src, pic], i) => ({
  q: 'How much? ' + item, points: i + 1, mode: 'one',
  media: pic && { type: 'image', name: 'price/' + pic },
  note: 'Esselunga, Milan, June 2007 · closest WITHOUT going over wins · ' + src,
  parts: [{ label: 'Winner (closest without going over)', answer: p }],
});

const act = (tag, prompt) => ({
  q: 'Act it out!', tag, points: 5,
  parts: [{ label: 'Guessed it', answer: prompt }],
});

const ROUNDS = [
  {
    title: 'Music', emoji: '🎵', scoring: 'Easy 3 · Medium 6 · Hard 9 points — split across song, artist and year',
    blurb: 'Listen to the clip. Write the song title, artist and year.',
    questions: [
      ...[['I Know You Want Me (Calle Ocho)', 'Pitbull', '2009'], ['I Gotta Feeling', 'Black Eyed Peas', '2009'], ['Chasing Cars', 'Snow Patrol', '2006'], ['Girlfriend', 'Avril Lavigne', '2007']].map(r => song('Easy', r)),
      ...[['SexyBack', 'Justin Timberlake', '2006'], ['Dragostea Din Tei', 'O-Zone', '2004'], ['Are You Gonna Be My Girl', 'Jet', '2003'], ['Take Me Out', 'Franz Ferdinand', '2004']].map(r => song('Medium', r)),
      ...[['Time to Pretend', 'MGMT', '2007'], ['Mr. Saxobeat', 'Alexandra Stan', '2010'], ['Around the World', 'ATC', '2000'], ['Animal I Have Become', 'Three Days Grace', '2006']].map(r => song('Hard', r)),
    ],
  },
  {
    title: 'World & Historical Events', emoji: '🌍', scoring: 'Question 1 = 1 point … question 10 = 10 points',
    blurb: 'Read the question. Write your answer (country / person / place).',
    questions: text10([
      ['Which country won the 2006 FIFA World Cup?', 'Italy'],
      ['In what year was Barack Obama elected as the first African American U.S. President?', '2008'],
      ['Who became President of Russia in 2000, succeeding Boris Yeltsin?', 'Vladimir Putin'],
      ["Which country's entire banking system collapsed in 2008, one of the most dramatic casualties of the global financial crisis?", 'Iceland'],
      ['Which Balkan country gained independence from Serbia in 2006 following a referendum?', 'Montenegro'],
      ['Which country conducted its first nuclear weapons test in 2006, drawing sharp international condemnation?', 'North Korea'],
      ['Which country began formal EU accession negotiations in 2005, a process still ongoing today?', 'Turkey'],
      ["Which country's president, Viktor Yushchenko, was poisoned with dioxin during a highly controversial 2004 election campaign?", 'Ukraine'],
      ['Lebanon\'s 2005 "Cedar Revolution" led to the withdrawal of troops from which neighboring country?', 'Syria'],
      ["Which African nation's civil war — one of the deadliest conflicts since World War II — formally ended with a 2002 peace accord?", 'Democratic Republic of the Congo'],
    ]),
  },
  {
    title: "Cartoons / Kids' TV", emoji: '📺', scoring: 'Question 1 = 1 point … question 10 = 10 points',
    blurb: 'Mostly text questions. Question 3: recognise the show by its intro.',
    questions: text10([
      ['In "Avatar: The Last Airbender," what is the name of the young Avatar who must master all four elements?', 'Aang'],
      ['In "The Fairly OddParents," what are the names of Timmy Turner\'s two fairy godparents?', 'Cosmo and Wanda'],
      ['Recognize the show by the intro', 'Phineas and Ferb'],
      ["What is the name of SpongeBob SquarePants' pet snail?", 'Gary'],
      ['What is the name of Alex\'s older brother, who becomes the family wizard, in "Wizards of Waverly Place"?', 'Justin Russo'],
      ['What is the name of Carly\'s older brother and legal guardian in "iCarly"?', 'Spencer Shay'],
      ['What is the name of Ben\'s cousin who joins him on his summer roadtrip adventures in "Ben 10"?', 'Gwen Tennyson'],
      ['In "Samurai Jack," what is the name of the evil shape-shifting demon who sends Jack into the future?', 'Aku'],
      ['What is the name of the hotel where the twins live in "The Suite Life of Zack & Cody"?', 'The Tipton Hotel'],
      ['What is the name of the eccentric record producer who discovers and manages the band in "Big Time Rush"?', 'Gustavo Rocque'],
    ]).map((q, i) => i === 2 ? { ...q, media: { type: 'audio', name: 'cartoons/intro-phineas-and-ferb' } } : q),
  },
  {
    title: 'General Knowledge', emoji: '🧠', scoring: 'Question 1 = 1 point … question 10 = 10 points',
    blurb: 'Read the question. Write your answer.',
    questions: text10([
      ['Which planet was controversially reclassified as a "dwarf planet" in 2006?', 'Pluto'],
      ['Which F1 driver won five consecutive World Championships with Ferrari in the 2000s?', 'Michael Schumacher'],
      ['Which web browser, launched by Mozilla in 2004, became the first serious rival to Internet Explorer?', 'Firefox'],
      ["Which country opened the world's first commercial high-speed maglev train in 2004?", 'China'],
      ['Which country became the first in the world to legalize same-sex marriage nationally, in 2001?', 'The Netherlands'],
      ['Which European head of government sparked controversy in 2008 by calling Obama "tanned"?', 'Silvio Berlusconi'],
      ['Which massive scientific project, aimed at mapping all human DNA, was declared essentially complete in 2003?', 'The Human Genome Project'],
      ['Which Chinese basketball player was the number one overall pick in the 2002 NBA Draft?', 'Yao Ming'],
      ['Which country successfully cloned the first dog (named Snuppy) in 2005?', 'South Korea'],
      ['Which country became the first former Eastern Bloc nation to adopt the Euro, in 2007?', 'Slovenia'],
    ]),
  },
  {
    title: 'Movies / Sitcoms / YouTube', emoji: '🎬', scoring: 'Easy 3 · Medium 6 · Hard 9 points — split across title, actor/creator and year',
    blurb: 'Watch the 10–20 second clip. Name it, then name the actor/creator and the year.',
    questions: [
      ...[
        ['The Office', 'Sitcom', '"That\'s what she said" cold open (or any classic moment)', 'Steve Carell', '2005'],
        ['Ratatouille', 'Movie', 'The cooking/tasting scene', 'Patton Oswalt (voice)', '2007'],
        ['The Lord of the Rings: The Fellowship of the Ring', 'Movie', 'Gandalf\'s "You shall not pass!" at the bridge', 'Ian McKellen', '2001'],
        ['The Hangover', 'Movie', 'Waking up with the tiger in the room', 'Bradley Cooper / Zach Galifianakis', '2009'],
        ['How I Met Your Mother', 'Sitcom', 'Barney\'s "Legen—wait for it—dary!" moment', 'Neil Patrick Harris', '2005']].map(r => clip('Easy', r)),
      ...[
        ['School of Rock', 'Movie', 'The "Stick It to the Man" performance', 'Jack Black', '2003'],
        ['National Treasure', 'Movie', 'The Declaration of Independence theft scene', 'Nicolas Cage', '2004'],
        ['The Pursuit of Happyness', 'Movie', 'Any emotional father-son scene', 'Will Smith', '2006'],
        ['Zoolander', 'Movie', 'The "Blue Steel" mirror scene', 'Ben Stiller', '2001'],
        ['American Psycho', 'Movie', 'The business card comparison scene', 'Christian Bale', '2000']].map(r => clip('Medium', r)),
      ...[
        ['Idiocracy', 'Movie', '"Brawndo\'s got electrolytes" or "Ow, my balls!"', 'Luke Wilson / Terry Crews', '2006'],
        ['Superbad', 'Movie', "McLovin's fake ID reveal scene", 'Christopher Mintz-Plasse', '2007']].map(r => clip('Hard', r)),
    ],
  },
  {
    title: 'Price Is Right: 2000s Edition', emoji: '🛒', scoring: 'Closest WITHOUT going over wins · item 1 = 1 point … item 10 = 10 points',
    blurb: 'Prices are from an Esselunga supermarket in Milan, June 2007. Closest without going over wins the points.',
    questions: [
      ['Peroni beer (66cl bottle)', '€1.10', 'estimate', 'peroni'], ['Pasta (Barilla, 1kg)', '€1.46', 'VERIFIED (ISTAT, Milan avg)', 'barilla-pasta'],
      ['Dozen eggs', '€2.20', 'estimate', 'eggs'], ['Nutella (400g jar)', '€2.70', 'estimate'], ['Ground coffee, Lavazza (250g)', '€2.80', 'estimate'],
      ['Extra virgin olive oil (1L)', '€4.50', 'estimate', 'olive-oil'], ['Laundry detergent, Dash (~20 washes)', '€6.00', 'estimate', 'dash-detergent'],
      ['Parmigiano Reggiano (1kg)', '€13.50', 'estimate', 'parmigiano'], ['Fresh eel (anguilla, per kg)', '€18.00', 'estimate', 'eel'], ['Fresh lobster (aragosta, per kg)', '€40.00', 'estimate', 'lobster'],
    ].map(price),
  },
  {
    title: 'Charades / Pictionary', emoji: '🎭', scoring: '5 points per correct guess · 60–90 seconds per clue',
    revealLabel: 'Show prompt (actor only!)', charades: true,
    blurb: 'One team member acts out (or draws) the prompt; teammates guess. Rotate actors through each team.',
    questions: [
      ...['Shrek', 'High School Musical', 'Pirates of the Caribbean', 'Finding Nemo', 'Mean Girls (bonus)'].map(p => act('Movies', p)),
      ...['Texting on a flip phone', 'Rolling down a car window manually (hand-crank gesture)', 'Looking away from a download bar so it moves faster', 'Blowing on a CD before putting it in a radio', 'Forwarding a chain email "or something bad will happen" (bonus)'].map(p => act('Daily 2000s activities', p)),
      ...['"That\'s what she said" (Michael Scott, The Office)', '"Bazinga!" (Sheldon Cooper, The Big Bang Theory)', '"With great power comes great responsibility" (Spider-Man)', '"My precious" (Gollum, The Lord of the Rings)', '"This is Sparta!" (300) (bonus)'].map(p => act('Catchphrases', p)),
      ...['Passing a folded note in class', 'Trading cards at recess', 'Making friendship bracelets', 'Downloading a polyphonic ringtone via SMS and showing it off', 'Playing Bloody Mary in the school bathroom'].map(p => act('School life in the 2000s', p)),
    ],
  },
];
