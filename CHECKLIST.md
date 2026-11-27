# Sales Objections Trainer: build checklist (2026-11-27)

Request: research sales techniques, write ~1,000 B2B objections (software, SaaS, engineering services, contracts)
with the best answer per situation and medium, wrap a practice website around them (hear the objection, record your
answer, hear the model answer, take notes), voice everything with a local AI model (most natural male voice), 10 free +
990 paid, video and reels, graphify + app map. Red and white.

## Content (private folder `Documents/CLAUDE/sales-objections-pack`, never in the public repo)
- [x] Taxonomy: 10 categories, 7 deal types, 6 mediums, 9 personas, 7 stages, 36 techniques (`taxonomy.json`)
- [x] Writing brief + checker (`BRIEF.md`, `check.py`)
- [x] Research: 43 sources read; `RESEARCH.md` + `playbook.json` (8 principles, 36 techniques, 6 mediums)
- [x] 1,000 objections written (10 writers x 100), `check.py --all`: 1000 items, 0 problems, no near-duplicates
- [x] The free ten (one per category, mixed mediums): `free.json`
- [x] Build: `pack.json` (private) + `server_code/pack_public.py` (teasers + the free ten) + `playbook_data.py`

## Voice
- [x] A/B of 12 Kokoro male voices + 6 Chatterbox clones, scored with UTMOS + Whisper: Chatterbox imitating am_puck wins (4.52)
- [x] Free ten voiced (20 clips) and shipped in the app (`theme/assets/vo`)
- [ ] All 2,000 clips: rendering in the background (`voices/render.py`, resumable, every chunk Whisper-checked; 261 of 2,000 done when it crashed on a Chatterbox leak on 2026-11-27; fixed in render.py and resumed, several hours to go)
- [x] Upload script for the private Cloudflare R2 bucket (`tools/upload_r2.py`); the user creates the bucket + key

## App (native Anvil Forms)
- [x] Look: red and white tokens, Archivo + Hanken Grotesk, dark mode, icon, "beat" loader, CallHero landing hero
- [x] Data: pack_items, notes, practice, attempts, waitlist (+ lifetime_purchases, app_settings)
- [x] Server: catalogue, unlock rule, signed audio links, notes, practice + spaced repetition, stats, admin import
- [x] Pages: Landing, Library, Drill (+ hands-free), Today, Review, Playbook, Pack, Profile, Admin Pack tab
- [x] Audio engine `sot-audio.js` (play + phone-line sound, record + meter + silence detection, takes in IndexedDB)
- [x] Legal facts (EN + FR), README, SKILL.md, APP_MAP.md + CLAUDE.md, SEO facts + share image
- [x] check.py ALL CHECKS PASSED (38 server functions tested), ui_test.py ALL UI TESTS PASSED, design check clean
- [x] Screenshots read and fixed (layout gaps, centred buttons, category order, numbers, contrast)

## Ship
- [x] GitHub repo + push, SEO push, App Board sync
- [x] Prepsto feedback link `zp7q4xj` (arkulinskis@gmail.com invited)
- [x] graphify code graph (graphify-out/, 1,261 nodes)
- [x] Pitch video (1:30, salesobjections-video/) + 5 reels (app-reels/salesobjections-1..5), not uploaded
- [x] Hand-over: Anvil steps, R2 + Stripe steps, assumptions
