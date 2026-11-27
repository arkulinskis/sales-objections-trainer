/* For screenshots of member pages: sign up a fresh account and add one item. Resolves to window.SEED.
   Extend it so every member page has something to show (the app's own main objects). */
(async function () {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  async function until(fn, what, ms) {
    const end = Date.now() + (ms || 30000);
    while (Date.now() < end) { try { const v = fn(); if (v) return v; } catch (e) {} await sleep(150); }
    throw new Error('timed out waiting for: ' + what);
  }
  const $ = (s) => document.querySelector(s), $$ = (s) => Array.from(document.querySelectorAll(s));
  function type(input, value) {
    input.focus(); input.value = value;
    input.dispatchEvent(new Event('input', { bubbles: true })); input.dispatchEvent(new Event('change', { bubbles: true }));
  }
  try {
    if (location.hash !== '#auth/signup') window.UI_READY = false;
    location.hash = '#auth/signup';
    await until(() => window.UI_READY && $$('.au-card input').length >= 3, 'sign-up');
    const inputs = $$('.au-card input[type=text], .au-card input[type=email], .au-card input[type=password]');
    type(inputs[0], 'Sam Rivera'); type(inputs[1], 'shots' + Date.now() + '@example.com'); type(inputs[2], 'Hb-' + Math.random().toString(36).slice(2) + '-Kq7');
    const tick = $('.au-card input[type=checkbox]'); if (tick && !tick.checked) tick.click();
    $$('.anvil-role-btn-block button').find((b) => /Create account/.test(b.textContent)).click();
    await until(() => location.hash === '#home' && window.UI_READY, 'home', 60000);
    // window.sotCall is a Python function: it waits on the server, so JavaScript gets a Promise
    const call = async (n, a) => JSON.parse(await window.sotCall(n, JSON.stringify(a)));
    const free = (await call('pack_status', [])).free_ids;
    await call('practice_rate', [free[0], 'missed', 31]); await call('practice_rate', [free[1], 'close', 44]);
    await call('practice_rate', [free[2], 'nailed', 52]); await call('practice_rate', [free[3], 'missed', 12]);
    await call('note_save', [free[0], 'Ask for their churn number first. Then build the model together on screen, so it is their math, not mine.']);
    await call('note_save', [free[1], 'Procurement wants a logged result: offer two levers (term, team mix), never a plain discount. Supercalifragilisticexpialidociousnegotiationtacticsthatneverbreak']);
    await call('star_toggle', [free[1]]);
    window.UI_READY = false; location.hash = '#library';  // so the shots' #home draws again with the practice
    await until(() => window.UI_READY && location.hash === '#library', 'away from home', 30000);
    window.SEED = { home: '#home' };
    return window.SEED;
  } catch (e) {
    return { error: String(e && e.message || e) };
  }
})();
