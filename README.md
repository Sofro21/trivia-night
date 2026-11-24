# Trivia Night: free, self-hosted trivia and pub quiz game you run from your laptop

**Host a trivia night, pub quiz or family quiz game where everyone answers on their phone, the questions play on your TV, and you run the whole thing from a laptop.** No accounts, no subscriptions, no app to install. Start one small Python program, players scan a QR code, and the game begins.

![Trivia Night demo: a phone answers, the TV shows the question and the reveal, the host scores](docs/images/demo.gif)

Trivia Night is an open-source quiz game host for parties, bars, classrooms, team building and family game nights. It comes with **20 ready-to-play starter games** (800 fact-checked questions on music, movies, TV, history, science, geography, sports, food and more, several with music or movie clip rounds), a **2000s trivia night** (84 questions with music clips, movie clips, Price Is Right and charades), and a built-in **question editor** so you can create your own quiz games, reuse rounds from other games, paste questions in from a spreadsheet, and add YouTube clips or your own pictures and songs.

---

## Contents

- [Features](#features)
- [Starter games](#starter-games)
- [Screenshots](#screenshots)
- [Quick start (5 minutes)](#quick-start-5-minutes)
- [How to host a trivia night, step by step](#how-to-host-a-trivia-night-step-by-step)
- [Putting the quiz on a TV](#putting-the-quiz-on-a-tv)
- [How players answer on their phones](#how-players-answer-on-their-phones)
- [Creating your own trivia games](#creating-your-own-trivia-games)
- [Scoring, Daily Doubles and tiebreakers](#scoring-daily-doubles-and-tiebreakers)
- [Troubleshooting](#troubleshooting)
- [FAQ](#faq)
- [Files and folders](#files-and-folders)
- [For developers](#for-developers)

---

## Features

**For the host**
- 🎤 **One laptop runs everything.** Step through rounds and questions, start the answer timer, reveal answers and tick who got them right. The leaderboard updates live.
- ✨ **Suggested ticks.** After the reveal, teams whose answer looks right are outlined (typos, capitals and "the" don't matter, and the question's accepted alternatives count). One click ticks them all, and you can still change any tick.
- ⭐ **20 starter games, ready to play.** Pick one and go, or copy its rounds into your own game (see [Starter games](#starter-games)).
- ✏️ **Question editor.** Build as many quiz games as you like: categories, questions, multi-part answers (song, artist, year), points and media.
- 📥 **Reuse rounds.** Import any category from your other games or the starter games into the one you're building.
- 📦 **Share games as one file.** **⬇ Export game** saves a game with its songs and pictures as a .zip, and **⬆ Import game** adds one a friend sent you.
- 📋 **Paste questions from Google Sheets or Excel**, and export any game back to a spreadsheet (CSV).
- 🎵 **Music and movie clip rounds.** Paste a YouTube link (with a start time) or upload your own MP3, MP4 or picture. **▶ Play**, **⏸ Pause** (Play carries on from there) and **⏮ Restart**. Song rounds keep the screen black, so nobody can read the title.
- 🧪 **A practice question** opens the night (no points), so everyone learns the phone flow before it counts.
- ⚡ **Fastest-correct bonus (optional):** +1 point for the team that locked in a fully correct answer first.
- 💥 **Daily Double** wagers, a ⚔️ **tiebreaker**, and a 🏆 **final podium**.
- 💾 **Results are saved** at the end of the night, with a spreadsheet download of every team's points.

**For the room**
- 📺 **TV screen (audience view).** Shows the question, the countdown, which teams have answered, the leaderboard and a join QR code, but never the answer until you reveal it. Plug the laptop into the TV, or open the TV page on a smart TV or tablet over Wi-Fi. **A− / A+** on the laptop makes the TV's text smaller or bigger to suit the room.
- 📱 **Answer on your phone.** Scan the QR code, pick a team, type answers. Teammates see each other's suggestions and **vote**, or let a **team captain** decide. Answers **lock when the timer runs out**.
- ✅ **Instant feedback.** After each reveal, every phone shows its team's result ("✅ +4: Song ✓ · Artist ✓ · Year ✗") and its place on the leaderboard.
- 📊 **Round recaps.** Each new round opens with "After Round 1": what every team scored in it, on the TV and on each phone. At the end, every phone shows its team's place and points per round.
- 🎭 **Charades / act-it-out rounds.** Only the actor's phone shows the secret prompt (hold to peek). Their team sees "Your team is guessing!", and other teams see who is acting.
- ⏱️ **A countdown you can't miss.** It turns red for the last 10 seconds, phones buzz (where supported), and the TV beeps at zero.

**Under the hood**
- 🔌 **Works on your own Wi-Fi.** No cloud service, no sign-up, and your questions never leave your laptop. Only YouTube clips need internet.
- 🐍 **No installs.** It needs only Python 3, which macOS and Linux already have. No npm, no pip, no database.
- 🔒 **Phones can't cheat.** Only the laptop can run the game or open the editor, phones never receive answers before the reveal, and late answers are refused by the server.

---

## Starter games

Twenty ready-made trivia nights come with the game: pick one from the **Game** list on the setup screen and press **Let's go →**. Each has 4 rounds of 10 questions, ordered from easy to hard, and every answer has been fact-checked. Clip rounds play songs, TV themes or movie scenes from YouTube, so they need internet.

| Game | Rounds | Clip round |
|---|---|---|
| General Knowledge: Family Edition | 🏠 Around the House · 🌳 Animals & Nature · 🍎 Food · 🎉 Fun Facts | — |
| General Knowledge: Brain Busters | 🔬 Science · 📜 History · 🗺️ Geography · 🎨 Art & Words | — |
| Kids & Family Night | 📺 Cartoons · 📚 Fairy Tales & Books · 🐶 Animals for Kids · 🔭 Easy Science | — |
| 80s Night | 🎵 80s Hits · 🎬 80s Movies · 🌍 80s World Events · 📼 80s Pop Culture | 🎵 songs |
| 90s Night | 🎵 90s Hits · 🎬 90s Movies · 🌍 90s World Events · 💾 90s Pop Culture & Tech | 🎵 songs |
| 2010s Night | 🎵 2010s Hits · 🎬 2010s Movies & TV · 🌍 2010s World Events · 📱 2010s Internet & Tech | 🎵 songs |
| Music Legends (60s–70s) | 🎸 Name That Tune · 🇬🇧 The Beatles & the British Invasion · 🕺 Soul, Funk & Disco · 🤘 Rock Legends | 🎵 songs |
| Movie Night | 🎞️ Movie Clips · 💬 Famous Movie Quotes · 🎬 Directors & Actors · 🏆 Oscar Winners | 🎬 film clips |
| TV Theme Tunes | 📺 Theme Tunes · 😂 Sitcoms · 🧑‍🤝‍🧑 TV Characters · 🐭 Cartoons on TV | 🎵 TV themes |
| Disney & Pixar | 🎶 Disney Songs · 🤖 Pixar · 🏰 Disney Characters · ✨ Disney Classics | 🎵 songs |
| Christmas & Holidays | 🎄 Christmas Songs · 🎅 Christmas Movies · 🌍 Traditions Around the World · ❄️ Winter & Holiday Trivia | 🎵 songs |
| Around the World | 🏛️ Capital Cities · 🏔️ Rivers, Mountains & Seas · 🗺️ Countries & Borders · 🗽 Famous Landmarks | — |
| Through the Ages | 🏺 The Ancient World · 🏰 Middle Ages & Renaissance · 🚂 The 1800s · 📻 The 20th Century | — |
| Science & Nature | 🫀 The Human Body · ⚗️ Chemistry & Physics · 🌿 Plants & Animals · 💡 Inventions | — |
| Space & Astronomy | 🪐 The Planets · 🌌 Stars & Galaxies · 🚀 Space Missions · 👩‍🚀 Astronauts & Firsts | — |
| Animal Kingdom | 🐘 Mammals · 🦜 Birds · 🐙 Sea Life · 🦎 Insects & Reptiles | — |
| Sports Night | ⚽ Football (Soccer) · 🥇 The Olympics · 🎾 Tennis, Golf & More · 📏 Rules & Records | — |
| Food & Drink | 🍜 World Cuisines · 🧄 Ingredients · 🥤 Drinks · 🧪 Food Science & Fun Facts | — |
| Video Games | 🕹️ Arcade & Classic Consoles · 🍄 Nintendo · 🎮 Modern Hits · 👾 Game Characters | — |
| Myths & Books | ⚡ Greek & Roman Myths · 🐉 Norse & World Myths · 📖 Classic Novels · 🎭 Poets & Playwrights | — |

Starter games are read-only. Press **Duplicate** in ✏️ Edit games to make your own copy, or **📥 Import category** to reuse their rounds in your own games.

---

## Screenshots

| Host laptop | Player's phone |
|---|---|
| ![Trivia host screen with question, timer controls, team answer status and live leaderboard](docs/images/host-screen.jpg) | ![Phone view of a trivia question with answer box, team proposals and voting](docs/images/phone.jpg) |

| TV / audience screen | Question editor |
|---|---|
| ![Big-screen trivia display with countdown and leaderboard for a pub quiz](docs/images/tv-screen.jpg) | ![Trivia question editor with categories, answer parts, points and YouTube media](docs/images/editor.jpg) |

| TV after the reveal | Phone after the reveal |
|---|---|
| ![Trivia TV screen after the reveal: the answer, every team's locked answer and the fastest-correct bonus](docs/images/tv-reveal.jpg) | ![Phone showing the team's points for the question and the fastest-correct bonus](docs/images/phone-result.jpg) |

---

## Quick start (5 minutes)

**You need:**
- a laptop (Mac, Windows or Linux) with **Python 3.8 or newer**;
- players' phones on **the same Wi-Fi** as the laptop;
- optionally, a TV (HDMI cable, or a smart TV / tablet with a web browser).

**1. Download the game.** Click **Code → Download ZIP** on this page and unzip it, or clone it:

```bash
git clone https://github.com/Sofro21/trivia-night.git
```

**2. Start it.**
- **Mac:** double-click `start.command`. If macOS blocks it the first time, right-click it, choose **Open**, then **Open** again. If it still won't start, open Terminal in the folder and run `python3 server.py`.
- **Windows:** open the folder, type `cmd` in the address bar, press Enter, then run `py server.py`.
- **Linux (or any terminal):** run `python3 server.py` inside the folder.

The terminal shows two addresses:

```
Host screen: http://localhost:8765
Phones join: http://192.168.1.20:8765/play.html
```

**3. Open the host screen** at **http://localhost:8765** on the laptop (on a Mac, `start.command` opens it for you). If your computer asks whether Python may accept incoming network connections, click **Allow**. Otherwise phones can't connect.

That's it. Name your teams and press **Let's go →**.

> The host screen must be opened on the laptop itself (`localhost`). Anyone opening the main address from another device is sent to the player page instead.

---

## How to host a trivia night, step by step

### Before the night
1. **Pick or build a game.** On the setup screen, choose a game from the **Game** list (it includes the [starter games](#starter-games)), or press **✏️ Edit games** to make your own (see [Creating your own trivia games](#creating-your-own-trivia-games)).
2. **Check your media.** Press **📁 Check media files** to see which songs and pictures were found. Clips with a YouTube link play from YouTube if no file is present, which needs internet.
3. **Do a quick test** with one phone, so you've seen the flow once.

### Setting up
1. **Name up to 6 teams.** You can rename a team later by clicking its name on the leaderboard.
2. **Choose how teams agree on an answer** (under 📱 Phone answers):
   - **Live vote:** the most-voted suggestion when time runs out.
   - **Vote phase:** suggestions close, then teams get 15 seconds to vote.
   - **Captain:** the team captain picks the answer.
3. **Set the answer timer.** The default is 60 seconds.
4. **Choose the two extras** (also under 📱 Phone answers):
   - **🧪 Start with a practice question (no points):** on by default. A warm-up question ("what colour is a ripe banana?") so everyone tries the phone flow once.
   - **⚡ Fastest correct team gets +1:** off by default. After you tick the answers, the team that locked in a fully correct answer first gets a bonus point. Closest-number, act-it-out and Daily Double answers don't count.
5. **Press Let's go →.** The first screen (the practice question, or the first round's intro) shows a **QR code**. Everyone scans it, types their name and taps their team.

The join card lists who's on each team: **👑** makes someone captain, **↪** moves them to another team, and **✕** removes them.

### During each question
1. **Read the question,** and play the clip if there is one: **▶ Play**, **⏸ Pause** (Play then carries on from there), or **⏮ Restart** to hear it again from the start.
2. **Press ▶ Start timer.** Phones can answer until it hits zero, and you can add **+30s** or **🔒 Lock now**. The chips show each team's status: ✍️ typing, 🗳 voting, 🔒 locked.
3. **Press 👁 Reveal answer.** The answer appears, with each team's locked answer underneath.
4. **Tick the teams that got it right** for each answer part. Teams whose locked answer looks right have a dashed gold outline: check them and press **✨ Tick N suggested** to tick them all at once. Points are added automatically, and phones show each team its result.
5. **Press Next →.**

**Keyboard shortcuts:** `→` next, `←` back, `Space` reveal, then next.

### Special rounds
- **Price Is Right / closest number:** players type a number, and you pick the single winning team (closest without going over).
- **Charades / act it out:**
  1. Tap who's acting under "Who is acting?". Only their phone shows the prompt, while they hold the button.
  2. If the actor has no phone, use **👀 Show on the laptop only** and turn the laptop towards them.
  3. Use the 60s or 90s timer, then tick the team that guessed it.
- **Daily Double:** on any question, press **💥 Make Daily Double** *before* showing it. Pick which teams wager, up to half their points each, and then press **Lock in & show question**. After the reveal, mark each wager ✅ or ❌.

### Ending the night
- **⚔️ Tiebreaker:** if teams are tied at the top, ask a tiebreaker question and pick the winner.
- **🏆 Final:** the podium appears on the laptop and the TV, and the night's results are saved in `results/`. Press **⬇ Download results** for a spreadsheet.
- **🗑 Reset everything** (on the setup screen) clears teams, scores and players for a fresh night.

---

## Putting the quiz on a TV

The TV page shows only what the room should see. Answers appear on it **only after you press Reveal**.

**Option A: laptop plugged into the TV (best)**
1. Connect the laptop with HDMI and set the TV as a **second screen** (extended display), not a mirror.
2. On the setup screen's join card, click **TV page**. Drag that browser window onto the TV and make it full screen.
3. Click **▶ Start TV screen** once, so the browser allows sound and video.

**Option B: smart TV, tablet or second computer on the same Wi-Fi**
1. Open the address shown on the join card, for example `http://192.168.1.20:8765/screen.html`, in the TV's web browser.
2. Click **▶ Start TV screen** once.

When a TV is connected, **▶ Play** on the laptop plays the clip **on the TV**, through the TV's speakers, and the laptop stays silent (the button says "on the TV"). With no TV open, clips play on the laptop.

**Text too small or too big?** Use **TV text A− / A+** on the laptop (on the join card and on every question) to size the TV's text between 70% and 160%.

---

## How players answer on their phones

1. **Join:** scan the QR code (or type the join address), enter a name, and tap a team.
2. **Answer:** when a question opens, type the answer (song, artist, year…) and tap **Propose**.
3. **Agree:** teammates' suggestions appear on everyone's phone. Tap one to vote for it, or wait for the captain in Captain mode.
4. **Lock:** at zero, the team's answer locks, and late answers are refused.
5. **See the result:** after the reveal, the phone shows the team's points and its place on the leaderboard.

Phones show where you are in the game ("Music · Question 4 of 12"). If a phone sleeps or refreshes, it rejoins automatically.

---

## Creating your own trivia games

Open **✏️ Edit games** from the setup screen. It opens on the laptop only.

- **Games:** **+ New game** (from scratch), **Duplicate**, **Delete**, and **💾 Save**. Games are saved as files in `games/`. The [starter games](#starter-games) are listed separately and are read-only: Duplicate one to change it.
- **Categories (rounds):** title, emoji, instructions, and the switch **In tonight's game**, which skips a round without deleting it. There are three types:
  - **Questions:** one or more answer parts (for example Song / Artist / Year).
  - **Closest number:** one numeric answer, closest without going over wins.
  - **Act it out:** charades or pictionary, answered out loud.
- **Points:** the same for every question, *Question 1 = 1 … Question N = N*, or *Easy 3 · Medium 6 · Hard 9*. Any question can override its own points.
- **Media:** choose **Song** (plays on a black screen), **Video clip** or **Picture**. Then either paste a **YouTube link** (any format, and a `?t=` start time is picked up) or **⬆ Upload** a file from your computer (mp3, m4a, wav, ogg, mp4, mov, webm, jpg, png, webp or gif, up to 200 MB). **▶ Preview** plays the 30-second clip.

### Reusing categories and sharing games

- **📥 Import category** copies whole rounds from your other games or the starter games into the game you're editing. Tick the categories you want: they become your own copies, so changing them never changes the game they came from.
- **⬇ Export game** downloads the game as one `.zip` file, **including the songs, clips and pictures you uploaded**, to keep as a backup or send to a friend.
- **⬆ Import game** adds a game from such a `.zip`. It never overwrites one of your games: if the name is taken, it's saved as a copy (`my-game-2`), and media files with clashing names are renamed.
- **⬇ Spreadsheet** downloads the questions as a CSV file (see below). It doesn't include media files.

### Paste questions from a spreadsheet

Press **📋 Paste questions** on a category, or **📋 Paste** in the top bar for a whole game. Then copy rows from **Google Sheets**, **Excel** or a **CSV** file and paste them in. The first row names the columns:

| Column | Required? | What it does |
|---|---|---|
| `Question` | yes, except in Act-it-out rounds | The question text |
| *any other name*, e.g. `Song`, `Artist`, `Year`, `Answer` | at least one | Each becomes an answer part, labelled with the column name |
| `Category` | top-bar paste only | Puts the row in that category, which is created if missing |
| `Points` | no | Overrides the category's points for this question |
| `Tier` | no | `Easy`, `Medium` or `Hard` |
| `Media` | no | `song`, `video` or `picture` |
| `YouTube` | no | A YouTube link or ID; add more links, separated by spaces, as backups |
| `Start` | no | The second the clip starts at |
| `File` | no | A file in `media/`, e.g. `uploads/1a2b3c4d-song.mp3` or `music/my-song` |
| `Note` | no | Shown after the reveal |
| `Clue` | no | For Act-it-out: the clue type everyone sees (e.g. "Movies") |

Example (tab-separated, as Google Sheets copies it):

```
Question	Song	Artist	Year	YouTube
Name the song, artist and year	Hey Ya!	OutKast	2003	https://youtu.be/PWgvGjAhvIw?t=40
```

Comma- and tab-separated rows both work, and so do the semicolon-separated CSV files that Excel makes in many European countries.

You see a preview ("12 questions into Music") that lists the answer columns it found ("Answer columns: Song, Artist, Year"), and rows with problems are listed instead of added. **⬇ Spreadsheet** downloads the whole game in the same format, so you can edit it in a spreadsheet and paste it back.

### Using your own media files

Put files in the `media/` folder and refer to them by name without the extension: `media/music/hey-ya.mp3` is `music/hey-ya`. The game tries mp3, m4a, wav, ogg and mp4 for songs, and jpg, png, webp and gif for pictures. For a song, a picture named `<name>-reveal.jpg` is shown after the reveal.

---

## Scoring, Daily Doubles and tiebreakers

- **Multi-part questions split their points** across the parts. A 6-point Song/Artist/Year question gives 2 points per correct part.
- **Ticks can be changed at any time.** The leaderboard and the phones update straight away.
- **Daily Double:** a wagering team scores only its wager (plus if right, minus if wrong). Other teams play for normal points.
- **The tiebreaker winner** is placed first among tied teams on the podium.
- **Scores are kept by question,** so editing a game mid-night (adding or reordering questions) never moves points onto the wrong question.

---

## Troubleshooting

**Phones can't connect or the QR code doesn't load**
- Phones must be on **the same Wi-Fi** as the laptop, not mobile data.
- **Guest networks** and some office or hotel Wi-Fi block devices from seeing each other ("AP isolation"). Use a home network, or turn the laptop into a hotspot.
- **Allow Python through the firewall.** On macOS: System Settings → Network → Firewall. On Windows, allow `python.exe` on private networks.

**The TV doesn't play sound or clips:** click **▶ Start TV screen** on the TV page. Browsers block sound until someone clicks.

**YouTube clips don't play:** YouTube needs internet, and some videos don't allow embedding. Add a backup link in the editor, or upload the file instead.

**A clip stopped playing?** Run `python3 tools/check_clips.py` before the night. It checks every YouTube clip in your games and the starter games, and lists any that are gone or can't be embedded.

**The host page sends me to the player page:** open the host screen on the laptop at `http://localhost:8765`, not at the Wi-Fi address.

**I see an old version after updating:** refresh the page once. The game tells browsers not to cache it, but a page opened before the update can be stale.

**Port 8765 is already in use:** another copy is running. Close that terminal window, or change `PORT` near the top of `server.py`.

---

## FAQ

**Is Trivia Night free?**
Yes. There are no accounts, subscriptions, ads or player limits.

**Are there ready-made quizzes?**
Yes: 20 [starter games](#starter-games) with 40 questions each, on general knowledge (a family edition and a hard one), kids' trivia, the 80s, 90s and 2010s, music legends, movies, TV, Disney & Pixar, Christmas, geography, history, science, space, animals, sports, food & drink, video games, and myths & books. Play one as it is, or copy its rounds into your own game.

**Does it work without internet?**
Yes. Everything runs on your laptop over your Wi-Fi. Only YouTube clips need internet; upload the files instead to be fully offline.

**How many players and teams?**
Up to 6 teams, with as many players per team as your Wi-Fi handles comfortably (a typical home router is fine for a big party).

**Do players need to install an app?**
No. Players use their phone's browser, and joining is one QR scan.

**Can I play without phones, with pen and paper?**
Yes. Just don't start the timer. You still get the host screen, the TV screen, media and scoring.

**Is this like Kahoot or other quiz apps?**
It's built for hosting a **live trivia night or pub quiz in one room**, with team answers, a host who marks answers, a TV screen, music and movie clip rounds, and charades. It's not a hosted online service: it runs entirely on your own laptop.

**Can I use it for a classroom, a fundraiser, a bar quiz or a team-building event?**
Yes. Build your own game in the editor, or paste your questions in from a spreadsheet.

**Where are my games and results stored?**
On your laptop: games in `games/`, uploads in `media/uploads/`, and results in `results/`. Nothing is sent anywhere.

---

## Files and folders

| Path | What it is |
|---|---|
| `start.command` | Double-click to start on a Mac |
| `server.py` | The game server (Python standard library only) |
| `index.html` | Host screen (laptop only) |
| `screen.html` | TV / audience screen |
| `play.html` | Player page for phones |
| `editor.html` | Question editor (laptop only) |
| `game.js`, `ui.js`, `qrcode.js` | Shared game logic, page helpers, QR codes |
| `games/` | Your saved trivia games (JSON) |
| `starters/` | The 20 starter games (read-only in the editor) |
| `tools/` | `check_clips.py` checks every YouTube clip; `finish_starter.py` tidies a new starter game |
| `media/` | Songs, clips and pictures; `media/uploads/` holds files uploaded in the editor |
| `results/` | Saved results of each night (not tracked by git) |
| `live.json` | The live game in progress, so a restart loses nothing (not tracked by git) |

---

## For developers

**Tests:**

```bash
python3 test_server.py   # game rules, phone answers, TV view, saved games, uploads, results
node test_game.js        # scoring, TV view secrecy, YouTube links, spreadsheet paste/export
```

- **No build step and no dependencies.** The server is Python's standard library; the pages are plain HTML, CSS and JavaScript. Node is only needed to run `test_game.js`.
- **Design notes and plans** for each feature are in `docs/superpowers/`.

---

## License

No license has been chosen yet, so all rights are reserved by the author until one is added.

---

*Keywords: trivia night app, pub quiz software, ready-made trivia questions, 80s trivia, 90s trivia, kids trivia, Christmas quiz, host a trivia game, quiz night host, trivia game with phones, family game night quiz, party quiz game, music trivia, movie trivia, charades game, self-hosted quiz, offline quiz app, free trivia software, team trivia, quiz buzzer alternative.*
