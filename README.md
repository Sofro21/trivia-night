<div align="center">

# 🧠 Know-It-All

### find out who the real know-it-all is

**The free trivia night & pub quiz game for your friends: questions on your TV, everyone answers on their phone.**

</div>

So… I wanted to host a 2000s trivia night for my friends. Like a proper one, with 6 teams, music clips, movie scenes, Price Is Right, charades, everything. Every quiz app I tried either made everyone sign up, cost money, or just didn't feel like a real pub quiz night. So I made my own.

Basically: you run it on your laptop, the questions show up on your TV, and everyone answers from their phone by scanning a QR code (no app, no account, nothing to pay). You pick one of the 20 ready-made quizzes or make your own, set up the teams and that's it… you're hosting a trivia night.

![Know-It-All trivia game demo: a phone answers, the TV shows the question and the reveal, the host scores](docs/images/demo.gif)

It comes with **20 ready-made quizzes** (800 fact-checked trivia questions on music, movies, TV, history, science, geography, sports, food and more), the **2000s trivia night** I made for my friends, and a **quiz maker** so you can build your own trivia game with YouTube clips, songs and pictures.

![MIT license](https://img.shields.io/badge/license-MIT-green) ![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue) ![No dependencies](https://img.shields.io/badge/dependencies-none-brightgreen) ![Works offline](https://img.shields.io/badge/works-offline-orange) ![Players answer on their phones](https://img.shields.io/badge/players-answer%20on%20phones-ff4fa3)

---

## Contents

- [Why Know-It-All](#why-know-it-all)
- [Your first trivia night in 4 steps](#your-first-trivia-night-in-4-steps)
- [Screenshots](#screenshots)
- [How to host a trivia night, step by step](#how-to-host-a-trivia-night-step-by-step)
- [How players answer on their phones](#how-players-answer-on-their-phones)
- [Putting the quiz on your TV](#putting-the-quiz-on-your-tv)
- [Make your own quiz](#make-your-own-quiz)
- [20 ready-made trivia games](#20-ready-made-trivia-games)
- [Trivia night rules to read out](#trivia-night-rules-to-read-out)
- [Scoring, Daily Doubles and tiebreakers](#scoring-daily-doubles-and-tiebreakers)
- [Tips for a great trivia night](#tips-for-a-great-trivia-night)
- [Troubleshooting](#troubleshooting)
- [FAQ](#faq)
- [Files, tests and contributing](#files-tests-and-contributing)

---

## Why Know-It-All

- 📱 **Everyone plays from their phone.** Scan the QR code, type your name, pick a team. Your team suggests answers and votes on the best one (or the captain decides).
- 📺 **It looks like a real quiz show on the TV.** Countdown, live leaderboard, a little chime on every reveal and a podium at the end. Nobody sees the answer until you reveal it, not even on their phone.
- 🎤 **Hosting is actually easy.** Start the timer, reveal, tick who got it right (it already spots the right answers for you, even with typos), next. That's like 5 clicks a question.
- 👥 **Any group size.** 2 teams, 6 teams, 20 teams… or everyone plays on their own.
- 🎵 **Music and movie rounds.** Songs play on a black screen so nobody can read the title, and movie clips show just the video.
- 🎭 **Charades, Price Is Right, Daily Doubles and a tiebreaker** are all in there.
- ✏️ **Make your own quiz** in a few minutes, or paste your questions from Google Sheets or Excel.
- 🔒 **Free and private.** No accounts, no ads, no subscriptions. Everything stays on your laptop.

Works for a **trivia night at home**, a **pub quiz**, a **family quiz**, a **Christmas party**, a **birthday**, a **classroom quiz** or an **office game night**.

---

## Your first trivia night in 4 steps

**You need:** a laptop (Mac, Windows or Linux) with **Python 3.8 or newer**, and players' phones on **the same Wi-Fi**. A TV is optional.

**1. Download it.** Click **Code → Download ZIP** at the top of this page and unzip it, or:

```bash
git clone https://github.com/Sofro21/trivia-night.git
```

**2. Start it.**
- **Mac:** double-click `start.command`. If macOS blocks it the first time, right-click it, choose **Open**, then **Open** again.
- **Windows:** open the folder, type `cmd` in the address bar, press Enter, then run `py server.py`.
- **Linux or any terminal:** run `python3 server.py` in the folder.

If your computer asks whether Python may accept incoming connections, click **Allow**, or phones can't join.

**3. Open the host screen** at **http://localhost:8765** on the laptop (the Mac start file opens it for you).

**4. Pick a quiz, set your teams and press Let's go →.** Players scan the QR code on the screen to join. That's it.

> Everything below explains each screen in detail, but you don't need it to play your first game.

---

## Screenshots

| Host laptop | Player's phone |
|---|---|
| ![Trivia host screen with the question, timer controls, team answers and a live leaderboard](docs/images/host-screen.jpg) | ![Phone view of a trivia question with an answer box, team suggestions and voting](docs/images/phone.jpg) |

| TV screen | TV after the reveal |
|---|---|
| ![Big-screen trivia display with a countdown and leaderboard for a pub quiz](docs/images/tv-screen.jpg) | ![Trivia TV screen after the reveal with the answer and every team's answer](docs/images/tv-reveal.jpg) |

| Game picker | Quiz maker |
|---|---|
| ![Trivia game picker with a card for each ready-made quiz](docs/images/game-picker.jpg) | ![Quiz maker with rounds, questions, multi-part answers and YouTube clips](docs/images/editor.jpg) |

---

## How to host a trivia night, step by step

### 1. Setup screen (before anyone joins)

1. **Pick a quiz.** Click a game card: your own quizzes first, then the [20 ready-made games](#20-ready-made-trivia-games). Each card shows its rounds, whether it has 🎵 music or 🎬 film clips, its difficulty and roughly how long it takes. **🎲 Mix a night** builds a random 40-question quiz from four different games.
2. **Choose who plays** (👥 Who plays):
   - **Teams:** type **how many teams** (any number from 1) and name them, or leave a name blank for "Team 1", "Team 2"… Remove a team with ✕.
   - **Everyone for themselves:** nobody picks a team. Each player who joins becomes their own team, named after them.
3. **Choose how a team agrees on its answer** (📱 Phone answers):
   - **Live vote:** the suggestion with the most votes when time runs out.
   - **Vote phase:** suggestions close, then the team gets 15 seconds to vote.
   - **Captain:** the team captain 👑 picks. If they don't, their own suggestion (or the first one) is sent.
4. **Set the timer** (60 seconds by default) and the extras: a **🧪 practice question** (on by default, no points), **⚡ +1 for the fastest correct team**, and **🔊 TV sound effects**.
5. **Read the rules out loud.** The 📜 How to play list follows your settings, and the TV shows it next to the QR code.
6. **Press Let's go →.** Players scan the QR code, type their name and tap their team. They can join at any point in the night.

On the join card you can make someone captain (👑), move them to another team (↪) or remove them (✕).

### 2. During each question

1. **Read the question** and play the clip if there is one (**▶ Play**, **⏸ Pause**, **⏮ Restart**).
2. **Press ▶ Start timer.** Add **+30s** if needed, or **🔒 Lock now**. Team chips show ✍️ typing, 🗳 voting or 🔒 locked.
3. **Press 👁 Reveal answer.** Every team's locked answer appears under the right one.
4. **Tick who got it right.** Answers that look right have a dashed gold outline (capitals, "The", small typos and swapped letters don't matter): press **✨ Tick suggested** to tick them all, then fix any by hand. Phones show each team its result.
5. **Press Next →.** Shortcuts: `→` next, `←` back, `Space` reveal, then next.

**Closed the laptop or refreshed the page?** The host screen always opens on the setup screen. Press **▶ Continue the night** to go straight back to the question you were on, with every score kept.

**Something went wrong?** If a phone died or the timer ran out mid-typing, press **🔓 Reopen answers**: every team gets 30 more seconds and keeps what it had typed. Ticks can be changed at any time, and the leaderboard updates instantly.

### 3. Changing teams during the night

- **➕ Add team** under the leaderboard adds a team on 0 points (name it straight away).
- **Click a team's name** on the leaderboard to rename it.
- **🧹 Remove N empty teams** appears under the leaderboard when some teams have no players and no points.
- Back on the setup screen, ✕ removes any team. Every other team keeps its points, and the removed team's points go with it.

### 4. Special rounds

- **Price Is Right / closest number:** players type a number, and you pick the single winner (closest without going over).
- **Charades / act it out:** tap who's acting. Only their phone shows the secret prompt, while they hold the button. Use the 60 s or 90 s timer, then tick the team that guessed it.
- **💥 Daily Double:** on any question, press **Make Daily Double** before showing it. Pick which teams wager (up to half their points each), then **Lock in & show question**. After the reveal, mark each wager ✅ or ❌. Teams that didn't wager play for normal points.

### 5. Ending the night

- **⚔️ Tiebreaker:** if teams are tied at the top, ask your tiebreaker question and pick the winner.
- **🏆 Final:** the podium appears on the laptop and the TV, every phone shows its place and points per round, and the results are saved in `results/`. **⬇ Download results** gives you a spreadsheet.
- **🗑 Reset everything** on the setup screen (click it twice) clears teams, scores and players for a fresh night.

---

## How players answer on their phones

1. **Join:** scan the QR code (or type the address under it), enter a name, and tap a team. **A team is for the whole night.** Joining again with the same name (new phone, closed browser) puts you back on your team.
2. **Answer:** type the answer (song, artist, year…) and tap **Propose**. You can change it until time runs out.
3. **Agree:** your teammates' suggestions appear on everyone's phone. Tap one to vote, or let the captain pick.
4. **Lock:** at zero your team's answer locks, and late answers are refused.
5. **See the result:** after the reveal, your phone shows your team's points and its place on the leaderboard.

No app to install: it's a web page. If a phone sleeps or refreshes, it rejoins by itself.

---

## Putting the quiz on your TV

The TV page shows only what the room should see. Answers appear there **only after you press Reveal**.

**Option A: laptop plugged into the TV (best)**
1. Connect with HDMI and set the TV as a **second screen** (extended, not mirrored).
2. On the setup screen's join card, click **TV page**, drag that window onto the TV and make it full screen.
3. Click **▶ Start TV screen** once, so the browser allows sound. The host screen reminds you if you forget.

**Option B: a smart TV, tablet or second computer on the same Wi-Fi**
Open the TV address shown on the join card (for example `http://192.168.1.20:8765/screen.html`) and click **▶ Start TV screen**.

With a TV connected, clips play **on the TV** and the laptop stays silent. The TV leaderboard shows the **top 10** teams; the laptop shows everyone. **TV text A− / A+** on the laptop resizes the TV's text from 70% to 160%.

---

## Make your own quiz

Press **✏️ Edit games** on the setup screen (it opens on the laptop only).

1. **Press + New quiz** and type its name.
2. **Name the first round** (for example "Music") and choose:
   - **Answers:** *typed answers* (one or more parts, like Song + Artist + Year), *closest number wins* (prices, years…) or *act it out* (charades, no phone answers).
   - **Points:** the same for every question, *rising* (question 1 = 1 pt … question N = N pts), or *by difficulty* (Easy 3 · Medium 6 · Hard 9). Any question can override its own points.
3. **Press + Question**, type the question, press **Enter**, type the answer, press **Enter** again for the next question. You can type a whole round without touching the mouse. **+ Answer part** adds a second part (each part scores on its own).
4. **Add a clip or picture** (optional): choose *Song* (plays on a black screen), *Video clip* or *Picture*, then paste a **YouTube link** (a `?t=` start time is picked up) or **⬆ Upload** your own file (mp3, m4a, wav, ogg, mp4, mov, webm, jpg, png, webp or gif, up to 200 MB). **▶ Preview** plays the 30-second clip.
5. **Press ▶ Play this quiz.** The host screen opens with your quiz picked.

**It saves by itself** as you type ("✓ Saved" at the top). Blank questions and answers are outlined in red, and "⚠ 2 blanks to fill" jumps to them. Deleting a question, round or answer can be **undone** for a few seconds. The ready-made games are read-only: **📄 Make my own copy** turns one into a quiz you can change.

### More tools (⋯ More)

- **📄 Duplicate this quiz:** a copy to change.
- **📥 Add a round from another quiz:** copy whole rounds from your quizzes or the ready-made games. They become your own copies.
- **📋 Paste questions from a spreadsheet:** see below.
- **⬇ Download as a spreadsheet:** the whole quiz as a CSV file, in the same columns Paste reads, so you can edit it in a spreadsheet and paste it back.
- **⬇ Export quiz (to share)** and **⬆ Import a shared quiz:** one `.zip` file with the questions *and* your uploaded songs and pictures, to back up or send to a friend. Importing never overwrites one of your quizzes.
- **🗑 Delete this quiz** (click twice).

### Paste questions from Google Sheets or Excel

Copy rows from Google Sheets, Excel or a CSV file and paste them in (**📋 Paste questions** on a round, or ⋯ More for the whole quiz). The first row names the columns:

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

Comma-, tab- and semicolon-separated rows all work. You see a preview first, and rows with problems are listed instead of added.

### Using your own media files

Put files in the `media/` folder and refer to them by name without the extension: `media/music/hey-ya.mp3` is `music/hey-ya`. For a song, a picture named `<name>-reveal.jpg` is shown after the reveal.

---

## 20 ready-made trivia games

Free and ready to play: click a game card and press **Let's go →**. Each has **4 rounds of 10 questions** (about an hour with a 60-second timer), ordered from easy to hard, and every answer has been fact-checked. Clip rounds play songs, TV themes or movie scenes from YouTube, so they need internet.

| Game | Difficulty | Rounds | Clip round |
|---|---|---|---|
| General Knowledge: Family Edition | Easy | 🏠 Around the House · 🌳 Animals & Nature · 🍎 Food · 🎉 Fun Facts | — |
| General Knowledge: Brain Busters | Hard | 🔬 Science · 📜 History · 🗺️ Geography · 🎨 Art & Words | — |
| Kids & Family Night | Easy | 📺 Cartoons · 📚 Fairy Tales & Books · 🐶 Animals for Kids · 🔭 Easy Science | — |
| 80s Night | Medium | 🎵 80s Hits · 🎬 80s Movies · 🌍 80s World Events · 📼 80s Pop Culture | 🎵 songs |
| 90s Night | Medium | 🎵 90s Hits · 🎬 90s Movies · 🌍 90s World Events · 💾 90s Pop Culture & Tech | 🎵 songs |
| 2010s Night | Medium | 🎵 2010s Hits · 🎬 2010s Movies & TV · 🌍 2010s World Events · 📱 2010s Internet & Tech | 🎵 songs |
| Music Legends (60s–70s) | Medium | 🎸 Name That Tune · 🇬🇧 The Beatles & the British Invasion · 🕺 Soul, Funk & Disco · 🤘 Rock Legends | 🎵 songs |
| Movie Night | Medium | 🎞️ Movie Clips · 💬 Famous Movie Quotes · 🎬 Directors & Actors · 🏆 Oscar Winners | 🎬 film clips |
| TV Theme Tunes | Medium | 📺 Theme Tunes · 😂 Sitcoms · 🧑‍🤝‍🧑 TV Characters · 🐭 Cartoons on TV | 🎵 TV themes |
| Disney & Pixar | Easy | 🎶 Disney Songs · 🤖 Pixar · 🏰 Disney Characters · ✨ Disney Classics | 🎵 songs |
| Christmas & Holidays | Easy | 🎄 Christmas Songs · 🎅 Christmas Movies · 🌍 Traditions Around the World · ❄️ Winter & Holiday Trivia | 🎵 songs |
| Around the World | Medium | 🏛️ Capital Cities · 🏔️ Rivers, Mountains & Seas · 🗺️ Countries & Borders · 🗽 Famous Landmarks | — |
| Through the Ages | Medium | 🏺 The Ancient World · 🏰 Middle Ages & Renaissance · 🚂 The 1800s · 📻 The 20th Century | — |
| Science & Nature | Medium | 🫀 The Human Body · ⚗️ Chemistry & Physics · 🌿 Plants & Animals · 💡 Inventions | — |
| Space & Astronomy | Medium | 🪐 The Planets · 🌌 Stars & Galaxies · 🚀 Space Missions · 👩‍🚀 Astronauts & Firsts | — |
| Animal Kingdom | Easy | 🐘 Mammals · 🦜 Birds · 🐙 Sea Life · 🦎 Insects & Reptiles | — |
| Sports Night | Medium | ⚽ Football (Soccer) · 🥇 The Olympics · 🎾 Tennis, Golf & More · 📏 Rules & Records | — |
| Food & Drink | Medium | 🍜 World Cuisines · 🧄 Ingredients · 🥤 Drinks · 🧪 Food Science & Fun Facts | — |
| Video Games | Medium | 🕹️ Arcade & Classic Consoles · 🍄 Nintendo · 🎮 Modern Hits · 👾 Game Characters | — |
| Myths & Books | Medium | ⚡ Greek & Roman Myths · 🐉 Norse & World Myths · 📖 Classic Novels · 🎭 Poets & Playwrights | — |

Can't choose? **🎲 Mix a night** builds a random quiz from 4 rounds of different games (at most one clip round).

---

## Trivia night rules to read out

The game shows these on the setup screen and on the TV while players join, worded for your settings.

1. 📱 **Join your team.** Scan the QR code, type your name and tap your team. You stay on that team all night.
2. ✍️ **One answer per team.** Anyone can suggest an answer. Then it's the most votes, a 15-second vote, or the captain's pick, depending on the host's setting.
3. ⏱️ **Beat the clock.** When the timer hits zero, answers lock. Late answers don't count.
4. 🤫 **Talk quietly.** The other teams can hear you!
5. 🚫 **No looking answers up.** Phones are for answering only.
6. 🏆 **Scoring.** Right answers score points, and harder questions score more. If a question asks for two things (like song and artist), each one scores.
7. ⚡ **Speed bonus** (if the host switched it on): the fastest team to lock in a fully correct answer gets 1 extra point.
8. ⚖️ **The host has the final say.**

---

## Scoring, Daily Doubles and tiebreakers

- **Multi-part questions split their points** across the parts: a 6-point Song/Artist/Year question gives 2 points per correct part.
- **The fastest-correct bonus** goes to the fully correct team whose answer was typed first (the time the winning suggestion was sent or last edited; votes don't change it).
- **Daily Double:** a wagering team scores only its wager (plus if right, minus if wrong), up to half its points. Other teams play for normal points.
- **The tiebreaker winner** is placed first among tied teams on the podium.
- **Scores are kept by question,** so editing a quiz mid-night never moves points onto the wrong question.

---

## Tips for a great trivia night

- **40 questions is the classic pub quiz length:** 4 rounds of 10, about an hour. For a longer night, play two games or add rounds.
- **Teams of 3 to 5** make the best discussions. For a small group, try **everyone for themselves**.
- **Start with the practice question**, so everyone learns the phone flow before it counts.
- **Mix round types:** a music or movie clip round, a picture round, a closest-number round and charades keep the energy up.
- **Take a short break between rounds 2 and 3.** The next round's intro shows how every team did.
- **Run through the night once beforehand** to check that every clip plays (`python3 tools/check_clips.py` checks all YouTube clips for you).
- **Have a silly prize** and a tiebreaker question ready.

---

## Troubleshooting

**Phones can't connect or the QR code doesn't load**
- Phones must be on **the same Wi-Fi** as the laptop, not mobile data.
- **Guest networks** and some office or hotel Wi-Fi block devices from seeing each other ("AP isolation"). Use a home network, or turn the laptop into a hotspot.
- **Allow Python through the firewall.** On macOS: System Settings → Network → Firewall. On Windows, allow `python.exe` on private networks.

**The TV doesn't play sound or clips:** click **▶ Start TV screen** on the TV page. Browsers block sound until someone clicks.

**YouTube clips don't play:** YouTube needs internet, and some videos don't allow embedding. Add a backup link in the quiz maker, or upload the file instead. `python3 tools/check_clips.py` lists any clip that's gone.

**The host page sends me to the player page:** open the host screen on the laptop at `http://localhost:8765`, not at the Wi-Fi address.

**I see an old version after updating:** refresh the page once.

**Port 8765 is already in use:** another copy is running. Close that terminal window, or change `PORT` near the top of `server.py`.

---

## FAQ

**How do I host a trivia night at home?**
Download Know-It-All, start it on your laptop, plug the laptop into your TV and let everyone join from their phone. Pick one of the 20 ready-made quizzes or make your own. The [4-step guide](#your-first-trivia-night-in-4-steps) takes about five minutes.

**Is there a free trivia game where everyone answers on their phone?**
Yes, this one. Players answer in their phone's browser by scanning a QR code: no app, account or payment.

**Do players need to download an app?**
No. Joining is one QR scan.

**How many people can play?**
Any number of teams from 1 up, with as many players as your Wi-Fi handles (tested with 60 phones at once). In *everyone for themselves* mode, each player is their own team.

**How long does a trivia night take?**
About an hour for 40 questions with a 60-second timer. Every game card shows an estimate for your timer.

**Can I make my own quiz with music and movie clips?**
Yes. Paste a YouTube link (with a start time) or upload your own songs, videos and pictures. Song clips play on a black screen, so nobody can read the title.

**Can it make a random quiz for me?**
Yes: **🎲 Mix a night** builds a 40-question quiz from 4 rounds of different ready-made games.

**Does it work without internet?**
Yes. Everything runs on your laptop over your Wi-Fi. Only YouTube clips need internet; upload the files instead to be fully offline.

**Can I play with pen and paper, without phones?**
Yes. Just don't start the timer: you still get the TV screen, the clips and the scoring.

**Can I use it for a pub quiz, classroom, fundraiser or team building?**
Yes. Make your own quiz, or paste your questions in from a spreadsheet.

**Is my data sent anywhere?**
No. Quizzes are saved in `games/`, uploads in `media/uploads/` and results in `results/`, all on your laptop.

---

## Files, tests and contributing

| Path | What it is |
|---|---|
| `start.command` | Double-click to start on a Mac |
| `server.py` | The game server (Python standard library only) |
| `index.html` | Host screen (laptop only) |
| `screen.html` | TV screen |
| `play.html` | Player page for phones |
| `editor.html` | Quiz maker (laptop only) |
| `game.js`, `ui.js`, `qrcode.js` | Shared game logic, page helpers, QR codes |
| `games/` | Your quizzes (JSON) |
| `starters/` | The 20 ready-made games (read-only in the quiz maker) |
| `media/` | Songs, clips and pictures; `media/uploads/` holds files uploaded in the quiz maker |
| `results/` | Saved results of each night |
| `tools/` | `check_clips.py` checks every YouTube clip |
| `live.json` | The night in progress, so a restart loses nothing |

**Tests:**

```bash
python3 test_server.py   # game rules, phone answers, teams, TV view, saved quizzes, uploads
node test_game.js        # scoring, answer matching, TV secrecy, YouTube links, spreadsheet paste
```

No build step and no dependencies: plain HTML, CSS and JavaScript, and Python's standard library. Node is only needed for `test_game.js`.

**Contributing:** issues and pull requests are welcome, whether it's a bug, an idea or a new ready-made quiz. If Know-It-All made your game night, a ⭐ star helps other people find it.

---

## License

[MIT](LICENSE): free to use, change and share, for parties, pubs, classrooms or anything else.
