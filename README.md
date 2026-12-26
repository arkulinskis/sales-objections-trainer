# Sales Objections Trainer

A practice gym for people who sell software, SaaS, engineering services and contracts. 1,000 researched buyer
objections, each with a model answer written for its situation and medium (phone, video, in person, email, RFP and
redlines, chat). You hear the buyer say it, record your answer, hear the answer that moves the deal toward a signature,
rate yourself and keep notes. 10 objections are free; the other 990 are the paid full pack. Built on
[Anvil](https://anvil.works) as native Anvil Forms (Python + HTML templates, a layout, custom components, RepeatingPanels).

- **App repo:** github.com/arkulinskis/sales-objections-trainer (branch `master`). Anvil pulls `master`.
- **Live:** https://salesobjections.yourupskill.com (Anvil editor: https://anvil.works/build/apps/GUE67NBSBYN37RSO).
- **Content (private, NOT in this repo):** `C:\Users\arkvi\Documents\CLAUDE\sales-objections-pack` (the 1,000
  objections, research, voice clips, build and upload scripts). See "The pack" below.

## What it does

**Practise (Drill, `#drill/<id>`)** in four steps:
1. **The buyer says**: a natural male AI voice plays the objection (phone objections can sound like a phone line);
   the words can be hidden for realism.
2. **Your answer**: record yourself (MediaRecorder, live level meter; the last 3 takes stay in the browser, and one
   reaches the server only when a team member presses Send on it), or type the reply for email, RFP and chat objections.
3. **What works**: the model answer plays and shows, with why it works, the next step it asks for, the trap to avoid,
   a tip for that medium, and the techniques used (linking to the playbook).
4. **Rate it**: Nailed it / Close / Missed it feeds spaced repetition (Leitner boxes 1-5: missed comes back in 10
   minutes, close in hours, nailed in days to weeks). Then Next.
- **Notes** save as you type, **stars** keep favourites close.
- **Hands-free run**: buyer speaks, beep, you answer, it detects when you stop talking, plays the model answer, you
  rate, the next one starts. Made for headphones and a commute.
- **Locked** objections show the teaser (situation + buyer line) and the way to the full pack.

**Library (`#library/<key=value...>`)**: all 1,000, filtered in the browser by category (10), deal type (7), medium
(6), buyer (9), level (3), technique (36), free only, and search; filters live in the address. "Practise these" turns
the results into a run; "Surprise me" shuffles it.

**Today (`#home`)**: streak, practised / mastered / minutes, what's due for review, the next new objections, progress
per category, recent notes, the pack offer for free users.

**Review (`#review/<due|starred|notes>`)**: due list and run, starred list, every note (searchable, download as
Markdown with the model answers you own).

**Playbook (`#playbook[/<technique>]`)**: the research: 8 principles, 36 techniques (what, when, steps, example, trap,
sources, and the objections that use each), 6 mediums (do / don't), 43 sources read.

**Full pack (`#pack`)**: what's inside (counts by category, medium, deal), the free ten, FAQ, and the button: buy (when
Stripe is on), "tell me when it opens" (waitlist) before that, or "you own it".

**The buyer across the desk** (`theme/assets/so-nd.js`, `Components/BuyerStage`): a 3D buyer whose pose follows your real wait
and talk time, on the front page, the Drill, Chain, Week and Today, with one sentence that says the same. "Hear it, then
answer" starts recording when the buyer stops; the **pause meter** (`Components/PauseMeter`, `SOT.analyse`) shows the wait,
talk, longest stretch and pauses of 0.5 s or more.

**Before a call**: `#warmup` (three hands-free + a weekly calendar file), `#tomorrow` (eight picked by industry, role, size and
deal; stays on the device, printable), `#chain[/<id>]` (three turns; `server_code/chain_data.py`), `#week` (a free objection every
Monday, with picture, short video and words to share), `#francais` (Québec French: 5 free in the code, the rest imported).

**Team (`#team`, `#join/<code>`, `#take/<id>`, `#plan`)**: a manager and 2 reps free, 15 with the team pack. A list of up to ten to
practise, recordings a rep sends (3 MB, 2 minutes, 30 at a time, 60 days), comments that play from their second, the best answers
shelf (both must agree, one vote each), the company's own objections, the four-week plan only the manager can sign. The manager
never sees practice that wasn't sent. Server: `Team.py`, `TeamSales.py`; rules are tested with a manager, two reps, a stranger and
another team in `tools/testing/test_server.py`.

**Landing (`#landing`)**: the promise and the buyer across the desk to try, by button or with the microphone.

**Admin**: overview, feedback inbox (old), users, demo data, **Pack** (import the paid answers, audio test address,
open the whole pack to everyone, waitlist), Lifetime sales.

## The pack (content, voices, selling it)

- `sales-objections-pack/parts/<CAT>-<n>.json`: the 1,000 objections (written by 10 parallel writers from
  `BRIEF.md` + `taxonomy.json`, all passing `python -I check.py --all`). `RESEARCH.md` + `playbook.json`: the research.
- `python -I build.py` writes `pack.json` (PRIVATE: every answer), `server_code/pack_public.py` (teasers of all 1,000 +
  the free ten's answers), `server_code/playbook_data.py`, and copies the free clips to `theme/assets/vo/`.
  The free ten are in `free.json` (one per category).
- Voices: `python voices/render.py` (Chatterbox imitating Kokoro am_puck, the A/B winner: UTMOS 4.52, see
  `voices/ab.py`; every chunk checked with Whisper). Clips: `audio/mp3/q/<id>.mp3` (buyer) and `a/<id>.mp3` (answer).
- **Paid answers** reach the app by Admin → Pack → Import `pack.json` (table `pack_items`). They are never in the repo. The Québec French ones: import
  `french/french-pack.json` the same way (table `pack_extra`); clips go to `core/q/FR-xxx.mp3` and `core/a/FR-xxx.mp3`.
- **Paid clips** live in a private Cloudflare R2 bucket under `core/q/` and `core/a/`
  (`python tools/upload_r2.py` in the pack folder); the app signs short-lived links when the App Secret
  `r2_url = r2://<access key id>:<secret>@<account id>/<bucket>` is set (Audio.py, same code as Spoken Miles).
- **Selling**: the shared lifetime gate (Lifetime.py, $49, `server_code/lifetime_config.py`) is
  "the full pack" here. Unlike other apps, the pack stays LOCKED while Stripe isn't set up (visitors join the waitlist).
  Add the App Secret `stripe_secret_key` to sell (`APP_MAKER/money/lifetime/STRIPE_SETUP.md`).

## Setting it up in Anvil (once)

1. Anvil editor: **Create app → Clone from GitHub**, paste `https://github.com/arkulinskis/sales-objections-trainer`.
2. Check the **Users** service (email + password, Continue with Google, sign-up on).
3. Accept the **Schema Mismatch** alert with **"The schema of the source code is correct"**.
4. **App Secrets**: create `admin_emails` = your email (never written in the code). Run it, sign in with **Continue with
   Google** using that email (it becomes the admin), then **Publish**.
5. Admin → Pack → **Import pack.json** (from the private pack folder) so owners get the paid answers.
6. For the paid voice clips: create the R2 bucket, upload, add the App Secret `r2_url` (see "The pack").
7. To sell: App Secret `stripe_secret_key` (+ optional webhook `stripe_webhook_secret`).
8. Admin status report (users, rows, errors): `/_/api/admin/status` while signed in as an admin.

<!-- libraries:start -->
## Libraries and outside services

What this project uses besides its own code. Generated by `APP_MAKER/tools/libraries.py`; to change it, edit `APP_MAKER/libraries/catalog.py` and re-run the script.

| Name | How it gets in | Used here for |
|---|---|---|
| [Stripe Payment Links](https://stripe.com/payments/payment-links) | Outside web service | A ready-made Stripe checkout page for one product or price, shared as a link. |
| [Cloudflare R2](https://developers.cloudflare.com/r2/) | Outside web service | Cloudflare's file storage with an S3-compatible API and no charge for downloads. |
| [Google Fonts](https://fonts.google.com) | Loaded from a CDN | Archivo, Hanken Grotesk |

**Built into the browser:** Canvas 2D, Speech synthesis, Web Audio API, Camera, microphone and screen, MediaRecorder, localStorage, File downloads (Blob), IndexedDB.

**Anvil platform:** Anvil, Anvil Data Tables, Anvil Email, Anvil JS bridge (anvil.js), Anvil Secrets, Anvil Users, Anvil Google service, Anvil HTTP, Anvil timezones (anvil.tz), Anvil Media.

**Build and test tools (not shipped):** axe-core, Node.js, Headless Chrome (DevTools Protocol), PyYAML.

<!-- libraries:end -->

## Working on it

See `.claude/skills/salesobjections/SKILL.md`, `APP_MAP.md` and the code graph (`graphify-out/`). In short:

```
python tools/check.py                    # Anvil's validator, JS syntax, asset hashes, server tests -> ALL CHECKS PASSED
python -I tools/ui_test.py               # the real app in the Anvil App Server (Docker) driven by headless Chrome
python -I tools/ui_test.py --shots DIR   # + screenshots of every page (desktop/phone, light/dark, guest/member)
git push origin master                   # deploy
```

## Project layout

```
client_code/    startup.py, router.py, state.py, catalog.py (catalogue + queue), sound.py (audio), auth.py, legal.py, lifetime.py
                Layouts/Shell; Pages/ Landing Home Library Drill Review Playbook Pack Profile Admin Auth
                Components/CallHero; Items/ ObjectionCard TakeRow TechChip CatBar NoteRow TechniqueCard Bullet MediumCard
                Principle SourceRow CountRow WaitRow ...; Dialogs/ LifetimeOffer LifetimeSales
server_code/    Pack.py (catalogue, unlock, admin import), Practice.py (ratings, notes, stars, Today, Review), Audio.py (R2
                signed links), pack_public.py + playbook_data.py (GENERATED), DemoData.py, Lifetime.py, common.py ...
theme/assets/   sot-audio.js (audio + recording + catalogue filter engine), app.css, vo/ (free clips), icon.svg
tools/          check.py, assets.py, ui_test.py + ui/ (flow, phone, admin, a11y, design, seed), live/drive.mjs, testing/
```
