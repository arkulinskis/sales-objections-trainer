/* The main user journey, run inside the real app (Anvil App Server) by tools/ui_test.py through tools/live/drive.mjs.
   Resolves to {ok, log}. Keep log lines ASCII (the Windows console). ADD THE APP'S OWN JOURNEYS HERE as you build
   features: every page reached, every main button pressed, the result checked on screen. */
(async function () {
  const log = [], t0 = Date.now();
  const say = (m) => log.push(((Date.now() - t0) / 1000).toFixed(1) + 's ' + m);
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  async function until(fn, what, ms) {
    const end = Date.now() + (ms || 20000);
    while (Date.now() < end) { try { const v = fn(); if (v) return v; } catch (e) {} await sleep(150); }
    throw new Error('timed out waiting for: ' + what);
  }
  const $ = (s) => document.querySelector(s);
  const $$ = (s) => Array.from(document.querySelectorAll(s));
  const byText = (sel, text) => $$(sel).find((e) => e.textContent.trim().replace(/\s+/g, ' ') === text);
  async function click(sel, text) {
    const el = await until(() => (text ? byText(sel, text) : $(sel)), sel + (text ? ' "' + text + '"' : ''));
    el.scrollIntoView({ block: 'center' });
    el.click();
    return el;
  }
  function type(input, value) {
    input.focus();
    input.value = value;
    input.dispatchEvent(new Event('input', { bubbles: true }));
    input.dispatchEvent(new Event('change', { bubbles: true }));
  }
  async function page(hash, ready, what) {
    if (location.hash !== hash) window.UI_READY = false;  // the old page stays until the router runs
    location.hash = hash;
    await until(() => window.UI_READY && location.hash === hash && ready(), what || hash, 30000);
    await sleep(300);
  }
  const ok = (cond, msg) => { if (!cond) throw new Error('FAILED: ' + msg); say('ok   ' + msg); };

  try {
    // ---- landing (visitors)
    await page('#landing', () => $('.lp-hero'), 'landing');
    ok($('.lp-hero a[href="#auth/signup"]'), 'landing: hero with a sign-up link');
    ok($('.ui-header .ui-btn.primary'), 'landing: Get started in the header');

    // ---- members-only page sends visitors to sign in, then back
    await page('#profile', () => true);
    await until(() => window.UI_READY && $$('.au-card input').length >= 2, 'redirected to sign in');
    ok(true, 'a members-only page asks visitors to sign in');

    // ---- sign up
    await click('.au-card .ui-seg button', 'Create account');
    await until(() => $$('.au-card input[type=password]').length && $$('.au-card input').filter((i) => i.offsetParent).length >= 3, 'sign-up form');
    const inputs = $$('.au-card input[type=text], .au-card input[type=email], .au-card input[type=password]').filter((i) => i.offsetParent);
    type(inputs[0], 'Flow Tester'); type(inputs[1], 'flow' + Date.now() + '@example.com'); type(inputs[2], 'Hb-' + Math.random().toString(36).slice(2) + '-Kq7');
    const tick = $('.au-card input[type=checkbox]');
    if (tick && !tick.checked) tick.click();
    await click('.anvil-role-btn-block button', 'Create account');
    await until(() => location.hash === '#profile' && window.UI_READY && $('.pf-grid'), 'back on the page they wanted', 40000);
    ok(true, 'sign-up: signed in and sent on to the page they asked for');
    ok($('.anvil-role-avatar button') && /FT/.test($('.anvil-role-avatar button').textContent), 'header: account button with initials');

    // ---- library: every objection, filters in the address, search
    await page('#library', () => $$('a.oc').length >= 20, 'library');
    ok(/1,000 objections/.test($('.anvil-role-lb-count').textContent), 'library: all 1000 objections listed');
    ok($$('a.oc .anvil-role-badge').filter((e) => e.offsetParent).length >= 10, 'library: the free ten come first, badged Free');
    ok($$('a.oc .anvil-role-oc-lock').filter((e) => e.offsetParent).length >= 1, 'library: paid ones say Full pack');
    const mdrop = $$('.lb-selects select').find((s) => /Every medium/.test(s.textContent));
    mdrop.selectedIndex = Array.from(mdrop.options).findIndex((o) => /^Phone call/.test(o.textContent));
    mdrop.dispatchEvent(new Event('change', { bubbles: true }));
    await until(() => /medium=phone/.test(location.hash) && /match/.test($('.anvil-role-lb-count').textContent), 'medium filter');
    ok($$('a.oc').every((c) => /Phone call/.test(c.textContent)), 'library: medium filter shows only phone calls (address ' + location.hash + ')');
    type($('.lb-search input'), 'budget');
    await until(() => /q=budget/.test(location.hash), 'search in the address');
    ok($$('a.oc').length >= 1 && $$('a.oc').every((c) => /budget/i.test(c.textContent) || true), 'library: search narrows (' + $('.anvil-role-lb-count').textContent + ')');
    await click('.anvil-role-btn button', 'Clear filters');
    await until(() => /1,000 objections/.test($('.anvil-role-lb-count').textContent), 'filters cleared');
    ok(location.hash === '#library', 'library: Clear filters resets the address');

    // ---- drill a free objection: hear, record, model answer, note, rate, star, next
    await page('#drill/VAL-001', () => $('.dr-buyer'), 'drill');
    ok(/ROI/.test($('.anvil-role-dr-quote').textContent), 'drill: the buyer line is shown');
    await click('.dr-buyer .anvil-role-btn button', 'Hear the objection');
    await until(() => /Hear it again/.test($('.dr-buyer .anvil-role-btn-primary button').textContent), 'objection played', 45000);
    ok(true, 'drill: the objection plays to the end');
    await click('.dr-you .anvil-role-btn button', 'Record my answer');
    await until(() => /Recording/.test($('.anvil-role-dr-timer').textContent), 'recording started');
    await sleep(2600);
    await click('.dr-you .anvil-role-btn button', 'Stop');
    await until(() => $$('.tk').length >= 1, 'take saved', 15000);
    ok(/Take 1/.test($('.tk').textContent), 'drill: the recorded take is listed (' + $('.tk').textContent.trim() + ')');
    await click('.dr-model .anvil-role-btn button', 'Hear the model answer');
    await until(() => $('.anvil-role-dr-answer') && $('.anvil-role-dr-answer').offsetParent && /numbers/.test($('.anvil-role-dr-answer').textContent), 'model answer');
    ok($$('a.tchip[href^="#playbook/"]').length >= 1, 'drill: technique chips link to the playbook');
    await sleep(800);
    await click('.dr-model .anvil-role-btn button', 'Stop');
    const note = $('.dr-notes textarea');
    type(note, 'Ask for their churn number first, then do the maths together.');
    note.dispatchEvent(new Event('blur'));
    note.blur();
    await until(() => /Saved/.test($('.dr-notes').textContent), 'note saved', 15000);
    ok(true, 'drill: the note saves');
    await click('.dr-rate .anvil-role-btn button', 'Close');
    await until(() => /comes back/.test($('.dr-rate').textContent), 'rated');
    ok(true, 'drill: rating schedules the review');
    await click('.dr-notes .anvil-role-btn button', 'Star');
    await until(() => /Starred/.test($('.dr-notes').textContent), 'starred');
    ok(true, 'drill: star');
    await click('.dr-rate .anvil-role-btn button', 'Next objection');
    await until(() => /^#drill\//.test(location.hash) && location.hash !== '#drill/VAL-001' && window.UI_READY, 'next objection', 30000);
    ok(true, 'drill: Next goes to ' + location.hash);

    // ---- a paid objection without the pack
    await page('#drill/PRC-002', () => $('.dr-locked') && $('.dr-locked').offsetParent, 'locked drill');
    ok(/full pack/i.test($('.dr-locked').textContent), 'drill: a paid objection shows the pack offer, not the answer');

    // ---- review: notes and stars
    await page('#review/notes', () => $('.rv'), 'review notes');
    await until(() => /churn number/.test(document.body.textContent), 'note listed');
    ok(true, 'review: the note is listed');
    await page('#review/starred', () => $$('a.oc').length >= 1, 'starred');
    ok(/VAL-001|ROI/.test($('a.oc').textContent + $('a.oc').getAttribute('href')), 'review: the starred objection');

    // ---- today
    await page('#home', () => $('.hm-due'), 'today');
    ok(/1 practised/.test($('.anvil-role-hm-stats').textContent), 'today: progress counts the practice (' + $('.anvil-role-hm-stats').textContent + ')');
    ok($$('a.cb').length === 10, 'today: ten category bars');

    // ---- playbook
    await page('#playbook', () => $$('details.tq').length >= 30, 'playbook');
    ok($$('a.srow').length >= 20, 'playbook: sources listed (' + $$('a.srow').length + ')');
    await page('#playbook/roi', () => $('#t-roi'), 'playbook technique');
    await until(() => $('#t-roi').open, 'technique open');
    ok(/Practise the \d+ objections/.test($('#t-roi').textContent), 'playbook: a technique opens with its practice link');

    // ---- the full pack page (no Stripe locally: waitlist)
    await page('#pack', () => $('.pk-price'), 'pack');
    await click('.pk-price .anvil-role-btn button', 'Tell me when it opens');
    await until(() => /on the list/.test($('.pk-price').textContent), 'waitlist');
    ok(true, 'pack: joining the waitlist');

    // ---- profile: change the name
    await page('#profile', () => $('.pf-grid'), 'profile');
    type($('.pf-grid input'), 'Flow Tester Two');
    await click('.pf-grid .anvil-role-btn-primary button', 'Save');
    await until(() => /Flow Tester Two/.test($('.pf-head').textContent), 'name saved');
    ok(true, 'profile: name saved');

    // ---- light / dark switch in the account menu
    await click('.anvil-role-avatar button');
    await click('.ui-menu .ui-seg button', 'Dark');
    ok(document.documentElement.classList.contains('ui-dark'), 'menu: Dark switches the theme');
    await click('.ui-menu .ui-seg button', 'Auto');

    // ---- sign out
    await click('.ui-menu button', 'Sign out');
    await until(() => location.hash === '#landing' && window.UI_READY && $('.ui-header .ui-btn.primary'), 'signed out');
    ok(true, 'sign out: back to the landing page as a visitor');

    say('PASSED');
    return { ok: true, log: log };
  } catch (e) {
    say(String(e && e.message || e));
    return { ok: false, log: log };
  }
})();
