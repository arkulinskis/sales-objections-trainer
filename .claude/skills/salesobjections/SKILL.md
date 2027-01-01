---
name: salesobjections
description: Context, workflow and recipes for Sales Objections Trainer (folder sales-objections-trainer), the user's Anvil app built as native Anvil Forms (Python + HTML templates, a layout, custom components, RepeatingPanels). A sales-objection practice gym for software, SaaS, engineering-services and contract sellers: 1,000 voiced objections with model answers per situation and medium, record your answer, compare, rate (spaced repetition), notes; 10 free, 990 paid. Load this before any feature request, bug fix, restyle, content change or deploy for this app.
---

# Sales Objections Trainer: working on the app

**What it is:** sales people (AEs, SDRs, account managers doing renewals, services founders) practise handling objections. Core loop on `#drill/<id>`: hear the buyer (AI voice clip) -> record or type your answer -> hear the model answer + why it works -> rate (Leitner boxes) -> notes -> next. Areas: Library (filters in the address), Today, Review, Playbook (research), Pack (free 10 vs paid 990), Admin Pack tab. Content lives in the PRIVATE folder `Documents/CLAUDE/sales-objections-pack` (never in this public repo).

**Where it lives:**
- Folder `C:\Users\arkvi\Documents\CLAUDE\sales-objections-trainer\` = the git clone of **github.com/arkulinskis/sales-objections-trainer**, branch `master`.
  "git" layout: the folder *is* the Anvil app. Anvil pulls master; pushing is the deploy. Live: https://salesobjections.yourupskill.com (editor https://anvil.works/build/apps/GUE67NBSBYN37RSO).
- Made from `C:\Users\arkvi\Documents\CLAUDE\APP_MAKER\template-forms` (native Anvil Forms, Nov 2026). Anvil's own agent
  skills describe the same model: `client-forms`, `data-models`, `server-code`, `client-modules`, `anvil-yaml`
  (github.com/anvil-works/anvil-agent-references; see APP_MAKER/ANVIL_NOTES.md, "Native Anvil Forms").
- **README.md** lists every feature. Keep it up to date.

**What the user wants:** red and white "for sales" (their words): white paper, deal red #d0142c owns actions, ink #1b1416 as the second colour; dark mode = deep red-black #140d0f with #ff5a6b. Archivo (display, wide 108-112%, weight 800) + Hanken Grotesk (body); 10 px button corners (contract-like, not pills); loader "beat". Since 2026-12-26 (New Dawn) the look is Ink & cobalt and the landing hero = Components/DeskHero (the 3D buyer across the desk). B2B only (software, SaaS, services, contracts; never cars or houses). Most natural male voice, made locally. 10 free / 990 paid, to be sold later. Claude assumes
details and builds; Claude deploys. Mobile-first: every page must fit 390 px. Light and dark.

## Workflow for any change

1. `git pull --ff-only` (Anvil commits "Edited ..." when the user changes something in the IDE; read those commits).
2. Edit: a page's template and Python side by side (`client_code/Pages/X/form_template.html` + `__init__.py`).
3. `python tools/check.py` (no -I) -> **ALL CHECKS PASSED**: Anvil's validator (`anvil validate`, type-checks every
   template and Python file against Anvil's API), JS syntax, asset hashes (`tools/assets.py`), server tests.
   Needs the Anvil CLI once: `npm install -g @anvil-works/anvil-cli`.
4. `python -I tools/ui_test.py` (Docker Desktop running) -> **ALL UI TESTS PASSED**: the folder runs as-is in the
   open-source Anvil App Server (container `salesobjections-dev`) and headless Chrome walks tools/ui/flow.js, phone.js
   (true 390 px, no sideways scroll), admin.js and a11y.js (axe-core WCAG 2.2 AA on every page, light + dark, plus
   keyboard checks). Client edits show on reload; server edits need `--restart`. `--only a11y.js` runs one script.
   `--shots DIR` = screenshots of every page, desktop + phone, light + dark, guest + member: Read them.
5. Commit only your files as arkulinskis with the Co-Authored-By line; `git push origin master`.
   New tables/columns: tell the user to accept the **Schema Mismatch** alert ("The schema of the source code is correct").

## Architecture

```
anvil.yaml                 startup: module `startup`; db_schema; services; head_html (fonts, Prepsto, theme assets with ?v=)
client_code/
  startup.py               get_me, Privacy & Terms kit, router.start()
  session_guard.py         expired server session -> quiet reload at the same address (start() first in startup.py);
                           server_code/KeepAlive.py session_ping; test: python -I tools/session_test.py
  router.py                PAGES (who may open each page), NAV (main menu), _form (page -> Form), go/href/replace
  state.py                 me(), call() (expected {"ok": False} -> toast + None), toast(), store, set_attr, dates
  auth.py                  sign in / up / reset / Continue with Google / sign out
  legal.py                 Privacy & Terms (installed from APP_MAKER/legal-kit; don't edit here)
  Layouts/Shell            header + account menu + footer + phone tab bar; slot "content"; refresh(page)
  Pages/                   Landing, Auth, Home (EXAMPLE), Profile, Admin (overview, feedback, users, demo data)
  Components/              custom components (Initials = the example); wrap any JS engine here
  Items/                   RepeatingPanel item templates: NavLink, ItemCard (EXAMPLE), FeedbackRow, UserRow
  Dialogs/                 dialog Forms for alert(): AddItem (EXAMPLE)
server_code/               common.py (C.*), Accounts, Admin, DemoData, Feedback, ExampleItems (EXAMPLE), SchemaCheck
theme/assets/              app.css (tokens + pages + the role layer), icons.css (generated), app-kit.js, theme.css
                           (loading spinner), icon.svg + PNGs (tools/make_icons.py)
tools/                     check.py, assets.py, build_icons.py, make_icons.py, ui_test.py + ui/, live/drive.mjs, testing/
```

## How things are done here

- **Page** = `client_code/Pages/X/` with `<anvil-form layout="Sales_Objections_Trainer.Layouts.Shell"><anvil-block slot="content">`
  and `class X(XTemplate)` taking `args=()` (the URL parts after `#x/`). Register it in router.py: `PAGES`, `_form`,
  and `NAV` if it belongs in the menu (max 4). Add its address to tools/ui/phone.js and its journey to flow.js.
- **The layout is reused between pages** (open_form keeps the Shell when the layout matches): anything in the Shell
  that depends on the user or the page goes in `Shell.refresh(page)`.
- **Navigation** = plain `<a href="#page">`; in code `router.go("page", arg)`; build links with `router.href`.
- **Static copy** = plain HTML in the template. **Text that changes** = a `Label` (role for the look).
- **Actions** = Anvil `Button` + `@handle("name", "click")`, roles `["btn", "btn-primary", "ic-plus"]`. Button roles
  are aliases of `.ui-btn` in app.css: `btn-primary`, `btn-ghost`, `btn-danger` + `btn-solid`, `btn-sm`, `btn-lg`,
  `btn-icon`, `btn-block`. Icons: role `ic-<name>` on Buttons/Links, `<i class="ic ic-<name>">` in HTML
  (names in app-kit.js `UI.ICONS`; add one there and run tools/build_icons.py).
- **Inputs** = TextBox / TextArea / DropDown / CheckBox (styled by app.css through `.ui input`, `.ui textarea`).
  Read `.text` / `.selected_value` / `.checked`; `pressed_enter` for Enter.
- **Plain HTML that changes** = `anvil:name="x"`, then `self.x.visible`, `self.x.classes["on"] = ...`,
  `self.x.style[...]`; attributes with `state.set_attr(self.x, "href", ...)`. Native clicks:
  `anvil:on-dom:click="self.x_click"` + `def x_click(self, event)`.
- **Lists** = `RepeatingPanel` + an `Items/` Form; never build repeated HTML strings. Bind fields in the item template
  (`bind:text="self.item['title']"`). Grid/flex CSS goes on the panel's items container: `.anvil-role-<role> > div`.
  Item -> page: `self.parent.raise_event("x-something", ...)` + `panel.add_event_handler("x-something", ...)`.
  Role `contents` lets a panel's items join the surrounding grid.
- **Dialogs** = a Form in `Dialogs/`, `alert(Form(...), buttons=[], role="app-dialog")`; it closes itself with
  `self.raise_event("x-close-alert", value=...)`. Yes/no: `confirm(text, title=..., buttons=[("Cancel", False), ("Delete", True)])`.
- **Toasts** = `state.toast(msg, "ok" | "error")` (Anvil Notification with roles).
- **Server calls** = `state.call("fn", ...)` for normal flows (expected `{"ok": False, "error"}` -> toast, returns None);
  a page that shows a friendly state instead (not found, private) calls `anvil.server.call` and checks `ok` itself.
  Server functions: `@anvil.server.callable(require_user=True)`, `C.require_user()` / `C.require_admin()`, ownership
  checks, return plain dicts (`C.ok(...)` / `C.fail("...")`), never other people's emails. Tables are `client: none`.
- **JavaScript** only for engines Python is too slow for (canvas, SVG drawing, WebGL, audio, maps, PDF): put it in
  `theme/assets/<name>.js`, load it in head_html (then `python tools/assets.py`), wrap it in one Python module
  (`from anvil.js import window`) and/or a `Components/` custom component. Little Hero Books is the worked example.

- **Accessibility (WCAG 2.2 AA, the legal bar; 2026-11-04)**: tools/ui/a11y.js runs axe-core on every page (light +
  dark, guest + member) and fails on serious problems; add new pages to its PUBLIC/MEMBER lists. The rules:
  - Text colours reach 4.5:1 on every surface: check new tokens (`--c-faint`, `--c-accent` used as text, status
    colours on their `-soft` fills). Text on good/bad/warn fills is `var(--c-on-status)` (white light, ink dark).
  - Every field has a name: wrap it in `<label class="ui-field"><span>Caption</span>...</label>`, or
    `state.set_control_attr(box, "aria-label", "...")` when the caption isn't a label (set it AFTER `.items` on a
    DropDown: Anvil rebuilds the select). Name/email/phone/password get `autocomplete` (set_control_attr).
  - The page's title Label is a heading: `state.heading(label, 1)` (one per page; Labels render as divs).
  - Toggle buttons say they're on: `.ui-seg` buttons get aria-pressed from the "on" class automatically (app-kit.js);
    elsewhere `state.set_control_attr(btn, "aria-pressed", ...)`. Never `role="tablist"` without real tabs.
  - Messages that appear are read out: roles msg-error/msg-note get role alert/status automatically; other changing
    Labels: `state.live(label)`. Hidden text just for screen readers: Label role `sr`.
  - When a click redraws a RepeatingPanel, keep the keyboard's place: give the item's button a `data-key` and call
    `state.refocus(panel, key)` after the event (PlanPlate's Items/Chip). Buttons have no `.focus()`: `state.focus(btn)`.
  - Images: content images get real alt text (photos: their caption); decorative ones `alt=""`; a Button icon image
    is set to alt="" automatically. Hidden anti-spam fields: `tabindex=-1`, `autocomplete=off`.

- **Design kit (2026-11-05)**: `APP_MAKER/design/README.md` is the bar for every visual change (craft floor, the
  "AI-made" tells, motion rules, worst-case data). app.css carries its CSS between `design-kit:start/end` (easing and
  duration tokens, browser surfaces, text wrapping, press feedback, gentle reduced motion): every transition uses
  `--ease-*` / `--dur-*`, no `ease-in`, no `transition: all`, no eyebrow labels, no gradient text. Checks:
  `python -I APP_MAKER/tools/design_check.py salesobjections` (source; check.py prints its summary) and tools/ui/design.js
  (rendered, desktop + phone, inside ui_test.py; add new pages to its PUBLIC/MEMBER). Deliberate exceptions:
  `design-ok: <rule>` comment on the line.


## Sales Objections Trainer recipes

- **Content change (an objection's text, a new objection):** edit `sales-objections-pack/parts/<CAT>-<n>.json`
  (ids are stable: never renumber; append new ids at the end of a category), `python -I check.py --all`, then
  `python -I build.py` (regenerates `server_code/pack_public.py`, `playbook_data.py`, free clips, `pack.json`),
  re-render changed clips with `python voices/render.py <ids>` (it also re-renders any clip whose text changed),
  upload with `tools/upload_r2.py`, and re-import `pack.json` in Admin -> Pack on the live app. Deploy the app.
- **Change the free ten:** `sales-objections-pack/free.json`, then build.py (copies their clips into theme/assets/vo)
  and `python tools/assets.py`. Make sure their clips are rendered first.
- **Who may hear what:** `Pack.has_pack(user)` = admin, a lifetime purchase that counts (Lifetime.py's statuses,
  checked even when the Stripe gate is off), or the `pack_open` setting. `Pack.may_hear` = free or has_pack. Every
  callable that returns answers, clips, notes or ratings checks it on the server; the page check is only UX.
- **Audio:** free clips `_/theme/vo/<id>-q|a.mp3`; paid clips `Audio.paid_urls` = signed R2 links (App Secret
  `r2_url`) or the Admin test address (`audio_base` + `core/q|a/<id>.mp3`). No clips -> the page reads the text with
  the browser's voice (`sound.say`). Local tests: serve `sales-objections-pack/audio/mp3` with
  `python -m http.server` and put `http://localhost:<port>/` in Admin -> Pack (rename the folder layout to core/q, core/a
  or point at a folder that has it).
- **The engine:** `theme/assets/sot-audio.js` (window.SOT) does playback (+ phone-line filter), recording with a
  level meter and silence detection, takes in IndexedDB (3 per objection), the browser-voice fallback (with a timeout:
  headless Chrome never ends speech) and the catalogue filter. Python wraps it in `sound.py` and `catalog.py`; engines
  return JSON text. A Python function handed to JS returns a Promise when it blocks (`window.sotCall` in startup.py is
  awaited in tools/ui/seed.js).
- **Catalogue in the browser:** `catalog.ensure()` loads `get_catalog` once (cached in localStorage by VERSION), the JS
  filters 1,000 items per keystroke; Python only gets one page of results. `catalog.set_queue(ids, title)` = the run
  Drill walks with Next (Library, Today, Review set it).
- **Spaced repetition:** `Practice.schedule(box, rating, now)` (pure, tested): nailed +1 box (1,3,7,16,35 days), close
  same box at half the time, missed -> box 1 in 10 minutes.
- **Hands-free:** `Drill._auto_cycle` (hear -> beep -> `rec_until_silence` -> reveal -> wait for rating); the `auto`
  address part (`#drill/<id>/auto`) keeps it on across objections. `leave()` stops audio/recording on page change
  (router.show calls it).
- **New Dawn engines:** `so-tools.js` (more of window.SOT: pause meter, hearThenRecord, call pack, waveform player, picture and
  video of the week) and `so-nd.js` (window.SOND, the 3D buyer; `words()` is the plain sentence, French too). CSS in `so.css`,
  prefix `so-`.
- **Teams:** every rule lives in `Team.py` (who may hear, limits, purge). A recording reaches the server only through
  `take_send`, called by Dialogs/SendTake. Never show the manager practice that wasn't sent.
- **Selling:** the shared lifetime gate is the "full pack" (lifetime_config.py wording and price, $49; the team pack is $299 for 15 reps, TeamSales.py). Pack page: has_pack -> practise; gate on -> `lifetime.offer`; else waitlist (`join_waitlist`).
- **Tests:** server `tools/testing/test_server.py` (pack locks, import, R2 signing, practice maths, demo); UI flow covers
  library filters, hearing, recording with Chrome's fake mic (drive.mjs flags), model answer, note, rate, star, next,
  locked page, review, today, playbook, waitlist; admin.js checks the Pack tab.

## Recipes

- **New table or column:** `db_schema` in anvil.yaml (same shape as the existing tables, `client: none`), then add it
  to server tests. Deploy, then the Schema Mismatch step. Personal data -> the legal kit (below).
- **New server function:** in a server module + tests in tools/testing/test_server.py (happy path, bad input,
  someone not allowed; public ones in `PUBLIC`).
- **Demo content:** DemoData.py (`is_demo=True`, `DEMO_TABLES`, children first).
- **Restyle:** tokens at the top of app.css (light and dark blocks), fonts in head_html, the spinner in theme.css
  (`python -I APP_MAKER/tools/loaders.py apply salesobjections <preset>`), `LEGAL_THEME` in startup.py.
- **Icon:** edit theme/assets/icon.svg, `python -I tools/make_icons.py`, then `python tools/assets.py`.

## Gotchas

- The local App Server (1.18) lags hosted Anvil: no `HtmlComponent.attrs` (use state.set_attr), `Notification(role=)`
  raises (state.toast falls back), notifications are `.anvil-alert[data-notify]`, components are wrapped in
  `<anvil-dropzone>` (app.css: `display: contents`). app.css styles both. Test on hosted Anvil too for big changes.
- Anvil's alert() without `large=True` is a 300 px modal: our role `app-dialog` widens it.
- Headless Chrome: Anvil's service worker breaks reused profiles (drive.mjs bypasses it); phone width needs device
  emulation (`MOBILE=390,844`), windows can't go below ~500 px.
- `require_secure_passwords` rejects leaked passwords: tests use random ones.
- Heredocs in the Bash tool mangle quotes: write files with the Write tool.
- A script's `el.focus()` doesn't always match `:focus-visible`, so tests check focus rings through the CSS rules,
  not computed styles. Never put `outline: none` on `input:focus` without `:not([type=checkbox]):not([type=radio])`.
- Never write Anvil's theme-colour token pattern (percent, `color:`, name, percent) in theme.css.

## Privacy & Terms (legal kit)

From `C:/Users/arkvi/Documents/CLAUDE/APP_MAKER/legal-kit`: change `apps/salesobjections.json`, then there
`python -I build.py salesobjections && python -I install.py salesobjections` (writes theme/assets/legal-kit.js,
client_code/legal.py, server_code/legal_server.py and the head_html tag), then `python tools/assets.py` and deploy.
Sign-up keeps the tick box (`legal.consent_field()` in Pages/Auth). Feedback = Prepsto only ("Submit feedback").
- Client and server modules share ONE Python package: a server module can't have the same name as a client
  package or module (server `Items.py` + client `Items/` = "Cannot resolve imported module"). The template's example
  server module is `ExampleItems.py` for that reason.

## Gotchas found building this app

- The local App Server puts no role class on `<select>` (DropDown): tests find them by their wrapper (`.lb-selects select`).
- `router.href` keeps `=` readable (`#library/medium=phone`); everything else is URL-encoded.
- Anvil's server serialisation does not keep dict order: sort category dicts by `catalog.tax()` order on the page.
- Generated data modules need type annotations (`ITEMS: list = [...]`) or Anvil's validator infers literal types.
- Never put paid answers or paid clips in this repo (it is public): build.py writes only teasers + the free ten.
- Bash heredocs containing `$$(` trip the shell safety check: write patch scripts with the Write tool.

## Recorded lessons
`#audio` (Pages/Audio) and the bar on lesson pages (Components/RecordingBar) play the course read aloud, from the private Cloudflare bucket `yourupskill-voice`.
The paywall (server_code/Recordings.py) is ALWAYS up, also before a Stripe key exists: only the free sample plays without a purchase. App Secret `voice_key`.
Shared files: edit them in APP_MAKER/new-dawn/kit/voice and run `voice_rollout.py apply`, not here. `recordings_data.py` is generated. After changing course text: course-voice/run.py, media/voice/voice_r2.py upload, `voice_rollout.py data`.
Test: `python tools/testing/test_recordings.py`.

## First principles
`#principles` (Pages/Principles) and the strip on lesson pages (Components/PrincipleStrip): the few principles of this field, the rule sold in place of each, a sorting drill, and which principle every lesson trains.
Texts: APP_MAKER/principles/content/salesobjections.json, never `content_principles.py` (generated). Shared files: APP_MAKER/principles/kit. Every text there is also recorded, so after a change follow the steps at the top of APP_MAKER/principles/rollout.py.
A new lesson needs a line under `pages`. Test: `python tools/testing/test_principles.py`.
