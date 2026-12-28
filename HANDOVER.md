# Heritage Quiz Show: handover (start here)

## TL;DR: what this is and how to ship a change

1. The Heritage Quiz Show is a family quiz game for Alex Bucur's "Heritage Explainer" videos, played on an iPad by his sons Avram (~14, Older tier) and Yohan (9, Younger tier).
2. It is **one self-contained file, index.html**: HTML, CSS, JavaScript, sounds and every question. There is no build step and no server code.
3. It is live at **https://lyceum2.org/quiz-show/**, served by the Cloudflare Pages project heritage-quiz-show behind the lyceum2-router Worker. This GitHub repo (albucur/heritage-quiz-show) is the source archive.
4. To ship a change: edit index.html, run the four QA scripts in tools/qa/, show Alex the result and **get his explicit approval**, deploy, check the live page is byte-identical, then commit the same index.html to main.
5. Never publish, deploy, push or upload anything without Alex's explicit approval.

## 1. What is in this repo

| Path | What it is |
|---|---|
| index.html | The whole show. This is the source of truth. |
| HANDOVER.md | This document. |
| README.md | Short pointer to this document. |
| tools/qa/qa.py, qa_persist.py, qa_layout.py, qa_sweep.py | Browser QA scripts (Python + Playwright). |
| tools/qa/fixtures/previous.html | The build that was live before Super Silicon Bros. and Mission: Falsifiable were added. qa_persist.py uses it as the "old" build. |
| tools/deploy/build_cf_deploy.py | Builds the script for a Cloudflare Pages direct upload through an authenticated Cloudflare API tool. Contains no secrets. |
| tools/requirements.txt | Python packages for the tools. |

Suggested .gitignore entries: tools/qa/shots/, __pycache__/, cf-deploy.js, dist/.

## 2. How the game plays

- **Title screen**, then **Pick an episode** (the hub), then three tiles: **Younger**, **Older**, **Both**.
  - Younger and Older are solo games. A "Who's playing?" screen follows (Yohan is suggested for Younger, Avram for Older). There is no "your turn" or pass-the-iPad step.
  - Both is head-to-head on one iPad. By default Yohan gets the Younger questions and Avram the Older ones, alternating. A switch on the title screen can flip this.
  - Default names are Avram and Yohan; they can be edited (16 characters).
- Each question has four answers. The show shuffles their order every time. After a pick it reveals the right answer with a short "why", and for a close pick also "why not".
- After the regular questions comes the **Bonus Round: Big Question** (the steelman), then a **Dinner-table challenge** (talk prompt, no points), an end screen and the **official scoresheet**, which the boys screenshot.
- The **Season scoreboard** shows each player's best score per episode (any mode), plays, and a season total. It keeps the last 200 games in history.
- Look: dark game-show stage, spotlights, gold and cyan. Sounds are synthesised with Web Audio (no sound files) and start after the first tap, as iPad Safari requires. Reduced-motion settings are respected.
- The page is set up for iPad Home Screen use (apple-mobile-web-app-capable, no-zoom viewport, safe-area insets). The boys open the link in Safari and use Share, Add to Home Screen.

### Scoring

| Item | Points |
|---|---|
| Regular correct answer | 100 |
| 🧩 Connect the dots correct answer | 150 |
| Bonus (Big Question) | 200 |
| Close, silly or wrong answer | 0 |

Three correct answers in a row shows "On fire!".

## 3. The data: the EPS array

All content lives in one line of JavaScript: const EPS=[...]; (near the top of the script block). It is plain JSON on a single line. To edit it safely, extract it, change it, and write it back with json.dumps(eps, ensure_ascii=False).replace("</", "<\\/") so no question text can close the script tag.

EPS has **20 entries, indexes 0 to 19**: 19 episodes plus the Playoffs Round.

| Index | Title | Icon | Questions per tier | 🧩 per tier | Perfect score |
|---|---|---|---|---|---|
| 0 | Welcome to the Odeon | 🎭 | 5 | 1 | 750 |
| 1 | Appetite for Induction | 🎸 | 5 | 1 | 750 |
| 2 | How the West Lit the Screen | 🎬 | 5 | 1 | 750 |
| 3 | Lord of the Pings | 📦 | 5 | 1 | 750 |
| 4 | Honey, I Shrunk the Kings | 📱 | 5 | 1 | 750 |
| 5 | Corn to Be Wild | 🌽 | 5 | 1 | 750 |
| 6 | Franks for the Memories | 🦃 | 5 | 1 | 750 |
| 7 | Sweet Child o' Time | 🛰️ | 5 | 1 | 750 |
| 8 | **Playoffs Round** | 🏆 | 16 | 1 (last, Q16) | 1850 |
| 9 | Stop! In the Name of Trust | 🚌 | 5 | 1 | 750 |
| 10 | Knockin' on Heaven's Floor | 🛗 | 5 | 1 | 750 |
| 11 | Wingin' on a Prayer | ✈️ | 8 | 2 (Younger Q6, Q8; Older Q5, Q8) | 1100 |
| 12 | Another One Bites the Germ | 🦠 | 8 | 2 (Younger Q6, Q8; Older Q5, Q8) | 1100 |
| 13 | Flush Gordon | 🚽 | 5 | 1 | 750 |
| 14 | Licensed to Chill | ❄️ | 5 | 1 | 750 |
| 15 | Lead Zeppelin | 📰 | 5 | 1 | 750 |
| 16 | Box to the Future | 🚢 | 8 | 2 (Q5, Q8) | 1100 |
| 17 | Because It Is There | 🏔️ | 5 | 1 | 750 |
| 18 | Super Silicon Bros. | 🎮 | 8 | 2 (Q5, Q8) | 1100 |
| 19 | Mission: Falsifiable | 🔬 | 8 | 2 (Q5, Q8) | 1100 |

Total: 272 questions (252 regular plus 20 Bonus questions). Perfect score = (regular × 100) + (🧩 × 150) + 200.

**Playoffs stays at index 8 forever.** The hub and the season board show entries in index order but move the entry with "playoff": true to the end, so Playoffs is always the last tile.

### Shape of one entry

```json
{
  "title": "Super Silicon Bros.",
  "tag": "From a grain of sand to the game in your hands",   // hub tile subtitle
  "icon": "🎮",
  "young": [ question, ... ],   // Younger tier
  "old":   [ question, ... ],   // Older tier
  "steel": { question fields, "talk": "Dinner-table challenge text" },
  "dots": 2                     // how many 🧩 per tier; the tier tile says "two 🧩" when this is 2, otherwise "one 🧩"
}
```
Playoffs also has "playoff": true.

### Shape of one question

```json
{
  "stem": "Question text",
  "o": { "C": "correct answer", "N": "close but no cigar", "L": "silly joke answer", "W": "plain wrong answer" },
  "why":  "why the right answer is right",
  "nwhy": "why the close answer misses",
  "dots": true                  // only on 🧩 Connect the dots questions
}
```

Keep "why" and "nwhy" short so the reveal card fits a 4:3 iPad screen without scrolling.

## 4. Content rules

These are Alex's standing rules, collected from the earlier quiz handovers and his decisions of 27 Dec 2026.

- **Four options per question:** C correct, N close but no cigar (sounds right, partly true, wrong in an important way), L a silly joke, W plain wrong.
- **Test understanding, not trivia.** Ask about why, how, cause and effect and the big idea. A date or number is never the answer.
- **Never start a question with "What do you think?"** Alex calls it AI rhetoric, because every question already asks what you think. On 27 Dec 2026 he had that lead removed from all 19 earlier stems. Do not bring it back.
- **Tiers:** Younger (Yohan) questions are concrete; Older (Avram) questions can ask them to connect ideas.
- **Question counts:** "long" episodes get 8 questions per tier with two 🧩 (at Q5 and Q8 in the recent ones); other episodes get 5 per tier with one 🧩. Which episodes count as long has so far been decided case by case; the 8-question ones today are indexes 11, 12, 16, 18 and 19. Ask Alex if unsure.
- **🧩 Connect the dots** is not a memory test: the player has to connect or infer two ideas the narration does not say outright. The show marks it with a 🧩 pill and the host line "This one isn't a memory test. Connect two ideas, then lock it in."
- **Steelman Bonus:** asks whether the gift was all good. The best answer holds both sides: the gift is real, and there is a cost or caution. Put it softly. It is followed by one talk prompt.
- **Playoffs:** each new episode adds **one tie-in question per tier**, placed just before the final 🧩, which always stays last.
- **Voice:** the series voice, Socratic, witty and fair.
- **Option length:** the right answer should not be obviously the longest (the host jokes "Trust your brain, not the longest answer!").
- **Hub tile subtitles (EPS[].tag):** punchy, like the early taglines, **at most about 45 characters**. Two existing subtitles are longer: index 2 (54 characters) and index 18 (46). Leave them unless Alex asks.
- **Hub layout:** a **4×5 grid** of 20 tiles, with Playoffs as the 20th tile, styled gold.
- **Write questions after the video exists**, from its script and ideally a watch-through. Show drafts to Alex as .md files, with answers visible; drafts with answers are never for the boys.
- **Append only:** new episodes go at the next index. Never reorder, insert or renumber, because saved scores are stored by index.
- **Never rename or bump the localStorage key** heritageQuizShow.v1.
- **Approval:** draft, update locally, run all QA, then wait for Alex's explicit approval before publishing.

## 5. Saved scores

- Scores, names, settings, history and any unfinished game are saved in the browser's **localStorage** under the key **heritageQuizShow.v1**.
- Storage belongs to one browser on one device **and one origin** (scheme + domain). Changing the key, or moving to a different domain or URL, starts the scores from scratch. Scores do not sync between iPads. Alex said on 27 Dec 2026 not to worry about preserving saved scores for the move to lyceum2.org.
- An unfinished game is dropped on load if its question count no longer matches the episode (for example after Playoffs grows). Saved scores are never touched by that.
- **Back up / Restore scores** (link on the episode screen and the Season scoreboard):
  - It shows a backup code starting with HQS1. (base64url of the standings: names, the Both-mode Younger setting, results and history). **Copy code** copies it; **Download file** saves heritage-quiz-standings.txt.
  - To restore, paste the code (or the file's text) or use **Choose a backup file**, then tap **Restore scores**. It asks for confirmation, then **replaces** the scores on that device. A raw JSON dump of the saved object is also accepted.
  - Use it to keep a spare copy, to copy standings to another iPad, or to carry a season to a new URL.

## 6. QA

Install once: pip install -r tools/requirements.txt && python -m playwright install chromium. Run everything **from the repo root**. Each script takes an optional file argument and defaults to ./index.html. Screenshots go to tools/qa/shots/.

| Script | What it checks | Passing output |
|---|---|---|
| tools/qa/qa.py | Plays full games in headless Chromium at 1024×768, 768×1024 and 1024×768 with reduced motion: Silicon and Mission in both tiers, Playoffs in both tiers, a Both game, and older episodes. Checks 20 tiles in a 4×5 grid with Playoffs last, no clipped tiles, question counts, 🧩 pill counts, perfect scores (750 / 1100 / 1850), one player on solo scoreboards and sheets, two in Both, no pass-the-iPad step in solo, the resume button, and overflow on every screen. Took about 16 minutes on a busy machine. | No line containing ERROR, no OVERFLOW except the season board (see Notes), and a final ERRORS: [] |
| tools/qa/qa_persist.py [new] [previous] | Serves the previous build (default tools/qa/fixtures/previous.html, 18 tiles) and the new build from one local origin. Plays games on the old build, loads the new one and checks the saved scores, names and history are unchanged, new rows are blank, Playoffs is last, 20 tiles in order. Then tests backup and restore (HQS1. code and raw JSON), that an unfinished game on an unchanged episode resumes, that a stale Playoffs game is dropped without touching scores, new perfect scores, and that half-played 8-question games resume. | Final line ERRORS: [] and exit code 0 |
| tools/qa/qa_layout.py [file] [tiles] | Loads a fully played season with a resumable game at 1024×768, 768×1024, 820×1180 and 1180×820. Checks the hub: 20 tiles, none clipped, no overflow, resume button present, 4 columns × 5 rows, Playoffs in the last cell. Checks the season board has 21 rows (20 + total). | LAYOUT FAILS: 0 |
| tools/qa/qa_sweep.py [file] | Jumps straight to every question of every episode and tier, plus every talk card, at 1024×768 and 768×1024, and measures overflow. | 1024 768 {'n': 292, 'out': []} and 768 1024 {'n': 292, 'out': []} |

Notes:
- qa.py and qa_sweep.py do not exit with an error code when they find problems, so read their output. For qa.py also search the log for ERROR and OVERFLOW.
- qa.py prints OVERFLOW season [143, 0] at 1024×768 for the same reason. It is not added to the error list.
- qa_layout.py prints NOTE season scrolls 143 (1024×768) and NOTE season scrolls 104 (1180×820). That is expected: the 21-row season board scrolls on short landscape screens and is not counted as a failure.
- The scripts contain fixed expectations for today's show (20 tiles, 8-question episodes 11, 12, 16, 18, 19, Playoffs 16 per tier). When you add an episode, update those expectations (see section 9).
- qa_persist.py compares against the fixture. Before a future update you can pass the currently published index.html as the second argument, but then its "old episode tiles" expectation (18) must be changed to match.
- Look at the screenshots in tools/qa/shots/ as well, especially the hub.

## 7. Hosting

- **Public URL:** https://lyceum2.org/quiz-show/ (note the trailing slash; /quiz-show redirects to it with a 301).
- **Router:** a Cloudflare Worker named **lyceum2-router** (Cloudflare account 9b3829ff38e9811ba6bd2427d3609217, zone lyceum2.org). Its ROUTES array maps the path prefix /quiz-show to the origin https://heritage-quiz-show.pages.dev, and a zone Worker route lyceum2.org/quiz-show* sends those requests to the Worker. The router strips the prefix and proxies to the origin. The same router serves the sibling apps /the-lyceum, /war-room (alias /the-war-room), /multiverse-drop and /forgers-eye. Changing the router affects all of them, so do not touch it for a normal quiz update.
- **Origin:** the Cloudflare **Pages** project **heritage-quiz-show**, deployed by **direct upload**. It is not connected to Git and it is not GitHub Pages. Pushing to GitHub does not deploy anything.
- **Source archive:** GitHub repo albucur/heritage-quiz-show. After each deploy, commit the same index.html to main.
- The page carries <meta name="robots" content="noindex,nofollow">. Keep it.
- **History:** the show used to be hosted on deed.page (the hq-show-v12 link). That hosting is retired as of 27 Dec 2026.

### Deploy options

Both need Cloudflare access to the account above, and **nothing is deployed without Alex's explicit approval**. Upload only index.html: never upload tools/, docs or other files.

**(a) Wrangler, simplest for a human.** Put the approved index.html alone in an empty folder (for example dist/), then:

    npx wrangler login
    cd dist
    npx wrangler pages deploy . --project-name heritage-quiz-show --branch main

**(b) API direct upload, how it was first deployed.** Build the upload script, then run it inside an authenticated Cloudflare tool that offers cloudflare.request(...) and accountId:

    python3 tools/deploy/build_cf_deploy.py index.html -o /tmp/cf-deploy.js --message "what changed"

The generated script gets an upload token for the project, checks which hashes are missing, uploads the file (base64) if needed, confirms the hashes, and creates a deployment with manifest {"/index.html": hash} on branch main. The hash is blake3(base64(file) + "html") in hex, first 32 characters. The script holds no credentials. Delete it afterwards and do not commit it.

## 8. Update workflow, step by step

1. Start from the index.html on main (the live version). Keep a copy of it; it is the "previous" build for qa_persist.py.
2. Edit index.html (questions in EPS, or layout/logic elsewhere in the file). Keep the robots meta tag and the key heritageQuizShow.v1.
3. Run all four QA scripts from the repo root and read the output and screenshots:

       python tools/qa/qa_layout.py
       python tools/qa/qa_sweep.py
       python tools/qa/qa_persist.py
       python tools/qa/qa.py

4. Show Alex the change (for questions, an .md draft; for layout, screenshots). **Wait for his explicit approval to publish.**
5. Deploy with option (a) or (b) above.
6. Verify the live page:

       curl -s -o /tmp/live.html -w "%{http_code}\n" https://lyceum2.org/quiz-show/
       cmp /tmp/live.html index.html && echo IDENTICAL

   Expect 200 and IDENTICAL. Also check that https://lyceum2.org/quiz-show redirects (301) to /quiz-show/. If the iPad still shows the old game, close and reopen the tab or Home Screen app.
7. Commit the same index.html (and any changed docs or tools) to main in albucur/heritage-quiz-show, with Alex's approval for the push.

## 9. Adding a new episode

1. Confirm with Alex that the episode should be added, and whether it is a "long" episode (8 questions per tier, two 🧩) or a regular one (5 per tier, one 🧩).
2. Draft the questions from the finished video: Younger list, Older list, shared steelman Bonus and talk prompt, following section 4. Mark 🧩 questions with "dots": true. Get Alex's approval of the draft.
3. Append a new entry at the end of EPS, which becomes **index 20**. Fields: title, tag (punchy, about 45 characters or fewer), icon (one emoji), young, old, steel (with talk), dots (1 or 2). Do not move any existing entry; Playoffs stays at index 8.
4. Add Playoffs tie-ins: one new 100-point question per tier in EPS[8], inserted just before the final 🧩. Playoffs would go from 16 to 17 questions per tier, and its perfect score from 1850 to 1950.
5. Update the hard-coded text "Nineteen episodes + Playoffs" on the title screen and "nineteen episodes" in the host's title-screen lines.
6. **Layout decision needed:** 20 tiles fill the 4×5 hub exactly. A 21st tile needs a new layout (for example 5 columns, or 4 columns with 6 rows) that still fits 1024×768 and 768×1024 without scrolling. Ask Alex before choosing, then update the grid checks in qa.py and qa_layout.py.
7. Tile colours: each tile gets the class epN where N = index + 1; only ep1 to ep13 have their own border colour, and the rest use the default. A new colour is optional.
8. Update QA expectations: tile counts (20 → 21), the season row count, the tile order checks, the list of 8-question episodes and perfect scores in qa.py, qa_layout.py and qa_persist.py, and the sweep count (292 screens today).
9. Run all QA, show Alex, and follow the update workflow in section 8.
