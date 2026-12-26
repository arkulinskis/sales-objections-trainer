/* so-tools.js: more of window.SOT (loads after sot-audio.js). Wrapped by client_code/tools.py; Python gets JSON text back.

   The pause meter (nothing is sent anywhere; the sound is read in this browser)
     SOT.analyse(samples, rate)        -> {heard, wait, talk, longest, pauses, gaps:[[start, length]], total, level}. Pure: tested in node.
     SOT.measureTake(oid, i)           -> Promise(JSON); measured once, then kept with the take
     SOT.hearThenRecord(oid, canvas, url, text, phone, lang) -> Promise(JSON {ok}): the microphone opens first, the clip
                                       plays, and recording starts the moment the buyer stops, so the wait is a real wait
     SOT.live()                        {on, since, wait, talk, quiet} while recording (drives the buyer scene)
   Sent recordings and the team's clips
     SOT.takeBlob(oid, i)              -> Promise(Blob)
     SOT.clip.load(bytes, type) -> Promise(JSON {ok, seconds}); .play(from), .stop(), .time(), .playing(), .draw(canvas, pinsJson), .free()
   Catalogue extras
     SOT.addItems(json)                teasers outside the 1,000 (French, the week's, your team's) so lists can show them
     SOT.callPack(json)                tomorrow's call: {industry, persona, band, open, ids} -> JSON of up to eight teasers with reasons
     SOT.industries()                  JSON [[key, label, how many]]
   Files
     SOT.save(name, text, type) · SOT.copy(text) -> Promise(bool) · SOT.weekCard(json) -> Promise(bool): a square picture
     SOT.weekVideo(json, onState) -> Promise('ok' | error text): the picture with the buyer's voice as a short video */
(function () {
  'use strict';
  var SOT = window.SOT = window.SOT || {};

  /* ---------------------------------------------------------------- the pause meter */
  var PAUSE = 0.5, FRAME = 0.02;
  SOT.analyse = function (x, rate) {
    var n = Math.floor(rate * FRAME), frames = Math.floor(x.length / n), db = [], i, j;
    var out = { heard: false, wait: 0, talk: 0, longest: 0, pauses: 0, gaps: [], total: Math.round(x.length / rate * 10) / 10 };
    if (frames < 5) return out;
    for (i = 0; i < frames; i++) {
      var s = 0, m = 0, k = i * n;
      for (j = 0; j < n; j++) m += x[k + j];
      m /= n;
      for (j = 0; j < n; j++) { var v = x[k + j] - m; s += v * v; }
      db.push(10 * Math.log10(s / n + 1e-10));
    }
    var sorted = db.slice().sort(function (a, b) { return a - b; });
    var floor = sorted[Math.floor(frames * 0.08)], loud = sorted[Math.floor(frames * 0.95)];
    if (loud < -52 || loud - floor < 9) { if (loud < -42) return out; floor = loud - 40; }   // silence, or one unbroken stretch of talk
    var thr = Math.max(floor + 7, loud - 30, -58), segs = [], open = null, last = -1;
    for (i = 0; i < frames; i++) {
      if (db[i] > thr) { if (open === null) open = i; last = i; }
      else if (open !== null && i - last > 12) { segs.push([open, last + 1]); open = null; }   // under a quarter second: inside a word
    }
    if (open !== null) segs.push([open, last + 1]);
    segs = segs.filter(function (g) { return g[1] - g[0] >= 5; });   // a click or a tap is not speech
    if (!segs.length) return out;
    function t(f) { return Math.round(f * FRAME * 10) / 10; }
    var talk = 0, runStart = segs[0][0], longest = 0;
    segs.forEach(function (g, q) {
      talk += g[1] - g[0];
      var next = segs[q + 1], gap = next ? (next[0] - g[1]) * FRAME : 0;
      if (!next || gap >= PAUSE) { longest = Math.max(longest, g[1] - runStart); if (next) { out.gaps.push([t(g[1]), Math.round(gap * 10) / 10]); runStart = next[0]; } }
      else talk += next[0] - g[1];
    });
    out.heard = true; out.wait = t(segs[0][0]); out.talk = t(talk); out.longest = t(longest); out.pauses = out.gaps.length; out.end = t(segs[segs.length - 1][1]);
    return out;
  };
  function decode(blob) {
    return blob.arrayBuffer().then(function (b) { var c = SOT._ac(); return c.decodeAudioData(b); });
  }
  function mono(buf) {
    var a = buf.getChannelData(0); if (buf.numberOfChannels < 2) return a;
    var b = buf.getChannelData(1), o = new Float32Array(a.length); for (var i = 0; i < a.length; i++) o[i] = (a[i] + b[i]) / 2; return o;
  }
  SOT.measureTake = function (oid, i) {
    return SOT._list(oid).then(function (list) {
      var t = list[i];
      if (!t) return JSON.stringify({ heard: false, missing: true });
      if (t.m) return JSON.stringify(t.m);
      return decode(t.blob).then(function (buf) {
        t.m = SOT.analyse(mono(buf), buf.sampleRate); t.m.live = t.live || false;
        if (t.m.heard && t.live) try { localStorage.setItem('sot.pause', JSON.stringify({ wait: t.m.wait, talk: t.m.talk, when: t.when, oid: oid })); } catch (e) {}
        return SOT._put(oid, list).then(function () { return JSON.stringify(t.m); });
      }).catch(function () { return JSON.stringify({ heard: false, unreadable: true }); });
    });
  };
  SOT.urlOf = function (bytes, type) { return URL.createObjectURL(new Blob([bytes], { type: type || 'audio/webm' })); };
  SOT.lastPause = function () { return localStorage.getItem('sot.pause') || ''; };
  SOT.takeBlob = function (oid, i) { return SOT._list(oid).then(function (l) { return l[i] ? l[i].blob : null; }); };

  SOT.hearThenRecord = function (oid, canvas, url, text, phone, lang) {
    SOT.stop();
    return SOT.recStart(oid, canvas, { hold: true }).then(function (txt) {
      if (!JSON.parse(txt).ok) return txt;
      var say = url ? SOT.play(url, { phone: phone, keep: true }).then(function (w) { return w === 'error' ? SOT.speak(text, { lang: lang, keep: true }) : w; }) : SOT.speak(text, { lang: lang, keep: true });
      return say.then(function (why) {
        if (why === 'stopped' || !SOT.recGo()) { SOT.recCancel(); return JSON.stringify({ ok: false, stopped: true }); }
        return JSON.stringify({ ok: true });
      });
    });
  };

  /* ---------------------------------------------------------------- one recording on the page, to the exact second */
  var clip = { buf: null, src: null, t0: 0, from: 0, to: 0, peaks: null, raf: 0 };
  SOT.clip = {
    load: function (bytes, type) {
      SOT.clip.free();
      return decode(new Blob([bytes], { type: type || 'audio/webm' })).then(function (b) {
        clip.buf = b; var x = mono(b), n = 240, step = Math.max(1, Math.floor(x.length / n)); clip.peaks = [];
        for (var i = 0; i < n; i++) { var m = 0; for (var j = i * step; j < Math.min(x.length, (i + 1) * step); j += 4) m = Math.max(m, Math.abs(x[j])); clip.peaks.push(m); }
        return JSON.stringify({ ok: true, seconds: Math.round(b.duration * 10) / 10 });
      }).catch(function () { return JSON.stringify({ ok: false }); });
    },
    /* plays from this second to the end (or for `len` seconds); resolves when it stops */
    play: function (from, len) {
      SOT.stop(); SOT.clip.stop();
      if (!clip.buf) return Promise.resolve('error');
      var c = SOT._ac();
      return Promise.resolve(c.state === 'suspended' ? c.resume() : 0).then(function () {
        return new Promise(function (ok) {
          var s = c.createBufferSource(); s.buffer = clip.buf; s.connect(c.destination);
          clip.src = s; clip.from = Math.max(0, Math.min(from || 0, clip.buf.duration - 0.05)); clip.t0 = c.currentTime;
          s.onended = function () { if (clip.src === s) { clip.src = null; ok('ended'); } else ok('stopped'); };
          if (len) s.start(0, clip.from, len); else s.start(0, clip.from);
        });
      });
    },
    stop: function () { var s = clip.src; clip.src = null; if (s) try { s.stop(); } catch (e) {} },
    playing: function () { return !!clip.src; },
    time: function () { return clip.src ? Math.min(clip.buf.duration, clip.from + SOT._ac().currentTime - clip.t0) : clip.from; },
    seek: function (t) { clip.from = t; },
    free: function () { SOT.clip.stop(); cancelAnimationFrame(clip.raf); clip.buf = clip.peaks = null; clip.from = 0; },
    /* the waveform with numbered comment marks; onSeek(seconds) when it is pressed */
    draw: function (canvas, pinsJson, onSeek) {
      var pins = JSON.parse(pinsJson || '[]'), g = canvas.getContext('2d');
      cancelAnimationFrame(clip.raf);
      canvas.onclick = function (e) { if (!clip.buf) return; var r = canvas.getBoundingClientRect(); onSeek(Math.round((e.clientX - r.left) / r.width * clip.buf.duration * 10) / 10); };
      function css(n) { return getComputedStyle(canvas).getPropertyValue(n).trim(); }
      (function paint() {
        if (!canvas.isConnected || !clip.peaks) return;
        var w = canvas.clientWidth, h = canvas.clientHeight, d = window.devicePixelRatio || 1;
        if (canvas.width !== Math.round(w * d) || canvas.height !== Math.round(h * d)) { canvas.width = Math.round(w * d); canvas.height = Math.round(h * d); }
        g.setTransform(d, 0, 0, d, 0, 0); g.clearRect(0, 0, w, h);
        var now = SOT.clip.time() / clip.buf.duration, bw = w / clip.peaks.length, top = Math.max.apply(null, clip.peaks) || 1, mid = h / 2 + 8;
        clip.peaks.forEach(function (p, i) { var bh = Math.max(2, p / top * (h - 34)); g.fillStyle = css(i / clip.peaks.length <= now ? '--c-brand' : '--c-faint'); g.fillRect(i * bw, mid - bh / 2, Math.max(1, bw - 1), bh); });
        g.fillStyle = css('--c-ink'); g.fillRect(Math.min(w - 2, now * w), 18, 2, h - 18);
        g.font = '700 11px ' + css('--font-body'); g.textAlign = 'center';
        pins.forEach(function (t, i) { var px = Math.max(9, Math.min(w - 9, t / clip.buf.duration * w)); g.fillStyle = css('--c-ink'); g.fillRect(px - 8, 0, 16, 16); g.fillStyle = css('--c-bg'); g.fillText(String(i + 1), px, 12); });
        clip.raf = requestAnimationFrame(paint);
      })();
    }
  };

  /* ---------------------------------------------------------------- tomorrow's call pack: plain rules over the pack's own tags */
  var IND = [
    ['software', 'Software and tech', /\b(startup|fintech|(software|saas|tech|technology|cloud|gaming) (company|firm|vendor|maker|startup|scale-?up|group)|developer tools|game studio)\b/i], ['health', 'Healthcare', /\b(hospitals?|clinics?|health|healthcare|medical|pharma\w*|dental|patients?|care homes?)\b/i],
    ['finance', 'Banking and insurance', /\b(banks?|banking|insur\w+|credit union|wealth|payments (company|provider|processor|firm)|fintech|lender|accounting firm)\b/i], ['public', 'Government and education', /\b(city|council|municipal\w*|government|ministry|state agency|county|university|schools?|college|public sector)\b/i],
    ['make', 'Manufacturing', /\b(manufactur\w+|factory|factories|plants?|industrial|parts (maker|supplier)|packaging|steel|automotive)\b/i], ['logistics', 'Logistics and transport', /\b(logistics|freight|shipping|warehouse\w*|dispatch|fleet|trucking|carrier|courier|transport|airline|rail)\b/i],
    ['retail', 'Retail and e-commerce', /\b(retail\w*|e-commerce|stores|store chain|shops|grocery|fashion|marketplace)\b/i], ['services', 'Agencies and professional services', /\b(agency|consultanc\w+|consulting firm|law firm|architecture (firm|practice)|design studio|recruit\w+ (firm|agency)|staffing (firm|agency))\b/i],
    ['build', 'Construction and property', /\b(construction|property|real estate|builders?|housing|facilities (company|firm|group))\b/i], ['energy', 'Energy and utilities', /\b(energy|utility|utilities|solar|oil|gas|water (company|authority)|power (company|grid|plant)|mining)\b/i],
    ['travel', 'Hotels, travel and food', /\b(hotel\w*|travel|restaurant\w*|hospitality|resort|food|catering|tourism)\b/i], ['media', 'Media and nonprofits', /\b(media (company|group)|publish(er|ers|ing)|broadcaster|nonprofit|charity|museum|newspaper|foundation)\b/i]];
  SOT.industries = function () { return JSON.stringify(IND.map(function (d) { return [d[0], d[1], SOT._cat().items.filter(function (o) { return d[2].test(o.situation); }).length]; })); };
  /* the biggest yearly money amount named in a situation, or 0 */
  SOT.amount = function (s) {
    var best = 0, re = /(\$)?\s?(\d[\d,]*(?:\.\d+)?)(?:\s?(k|m|million|thousand)\b)?(\s?(?:dollars|usd))?(\s(?:a|per|each)\smonth|\smonthly|\/month)?/gi, m;
    while ((m = re.exec(s))) {
      if (!m[1] && !m[4] && !/^(k|m|million)$/i.test(m[3] || '') && !/^,000\b/.test(m[2].slice(-4))) continue;
      var v = parseFloat(m[2].replace(/,/g, '')) * ({ k: 1e3, thousand: 1e3, m: 1e6, million: 1e6 }[(m[3] || '').toLowerCase()] || 1) * (m[5] ? 12 : 1);
      if (v >= 1000 && v < 1e9) best = Math.max(best, v);
    }
    return best;
  };
  var BANDS = { a: [1e3, 25e3, 'a deal under $25,000'], b: [25e3, 100e3, 'a deal of $25,000 to $100,000'], c: [100e3, 400e3, 'a deal of $100,000 to $400,000'], d: [400e3, 1e9, 'a deal over $400,000'] };
  var FIRST = { a: ['PRC', 'NEE', 'TIM', 'AUT'], b: ['PRC', 'VAL', 'AUT', 'CMP'], c: ['VAL', 'AUT', 'RSK', 'PRO'], d: ['RSK', 'PRO', 'VAL', 'AUT'] };
  SOT.callPack = function (json) {
    var q = JSON.parse(json), ind = IND.find(function (d) { return d[0] === q.industry; }), band = BANDS[q.band], open = q.open ? {} : null;
    if (open) (q.ids || []).forEach(function (i) { open[i] = 1; });
    var scored = SOT._cat().items.filter(function (o) { return !open || o.free || q.all; }).map(function (o) {
      var why = [], s = 0, a = SOT.amount(o.situation);
      if (ind && ind[2].test(o.situation)) { s += 5; why.push(ind[1].toLowerCase()); }
      if (o.persona === q.persona) { s += 6; why.push('role'); }
      if (band && a >= band[0] && a < band[1]) { s += 4; why.push('size'); }
      if (band && FIRST[q.band].indexOf(o.cat) >= 0) s += 1.5;
      if (q.deal && o.deal === q.deal) { s += 3; why.push('deal'); }
      if (q.stage && o.stage === q.stage) s += 1;
      return { o: o, s: s, why: why, r: (parseInt(o.id.slice(4), 10) * 7919 + (q.salt || 0) * 131) % 997 };
    }).sort(function (a, b) { return b.s - a.s || a.r - b.r; });
    var used = {}, out = [];
    [2, 8].forEach(function (cap) { scored.forEach(function (x) { if (out.length < 8 && out.indexOf(x) < 0 && x.s > 0 && (used[x.o.cat] || 0) < cap) { used[x.o.cat] = (used[x.o.cat] || 0) + 1; out.push(x); } }); });
    if (out.length < 8) scored.forEach(function (x) { if (out.length < 8 && out.indexOf(x) < 0) out.push(x); });
    var order = ['prospecting', 'discovery', 'demo', 'proposal', 'negotiation', 'closing', 'renewal'];
    out.sort(function (a, b) { return order.indexOf(a.o.stage) - order.indexOf(b.o.stage); });
    return JSON.stringify(out.map(function (x) { var c = SOT._strip(x.o); c.why = x.why; return c; }));
  };

  /* ---------------------------------------------------------------- files */
  function saveBlob(name, blob) { var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 8000); }
  SOT.save = function (name, text, type) { saveBlob(name, new Blob([text], { type: type || 'text/plain;charset=utf-8' })); return true; };
  SOT.stamp = function () { return new Date().toISOString().replace(/[-:]|\.\d+/g, ''); };   // UTC, the way calendar files write it
  SOT.copy = function (text) {
    function old() { var t = document.createElement('textarea'); t.value = text; t.style.cssText = 'position:fixed;opacity:0'; document.body.appendChild(t); t.select(); var ok = false; try { ok = document.execCommand('copy'); } catch (e) {} t.remove(); return ok; }
    return navigator.clipboard && window.isSecureContext ? navigator.clipboard.writeText(text).then(function () { return true; }, old) : Promise.resolve(old());
  };
  function wrap(g, text, w) { var out = [], line = ''; text.split(/\s+/).forEach(function (p) { var n = line ? line + ' ' + p : p; if (g.measureText(n).width > w && line) { out.push(line); line = p; } else line = n; }); if (line) out.push(line); return out; }
  function card(c, d, k) {   // k = how much of the sound has played (0..1), or null for the picture
    var g = c.getContext('2d'), S = 1080, size = 96, lines;
    g.fillStyle = '#FFFDF8'; g.fillRect(0, 0, S, S); g.fillStyle = '#151515'; g.fillRect(72, 72, S - 144, 6);
    g.font = '700 30px "Space Grotesk", Arial, sans-serif'; g.textAlign = 'left'; g.fillText('Objection of the week', 72, 130); g.textAlign = 'right'; g.fillText(d.medium, S - 72, 130); g.textAlign = 'left';
    do { size -= 4; g.font = '400 ' + size + 'px "Archivo Black", Impact, sans-serif'; lines = wrap(g, '\u201c' + d.objection + '\u201d', S - 144); } while (lines.length * size * 1.08 > 600 && size > 36);
    lines.forEach(function (l, i) { g.fillText(l, 72, 230 + size * 0.8 + i * size * 1.08); });
    g.fillStyle = '#0047FF'; g.fillRect(72, 890, (S - 144) * (k == null ? 1 : k), 12);
    g.fillStyle = '#151515'; g.font = '700 34px "Space Grotesk", Arial, sans-serif'; g.fillText('What would you say?', 72, 960); g.font = '500 28px "Space Grotesk", Arial, sans-serif'; g.fillStyle = '#4A4740'; g.fillText(d.host, 72, 1008);
  }
  SOT.weekCard = function (json) {
    var c = document.createElement('canvas'); c.width = c.height = 1080;
    return document.fonts.ready.then(function () { card(c, JSON.parse(json), null); return new Promise(function (ok) { c.toBlob(function (b) { saveBlob('objection-of-the-week.png', b); ok(true); }, 'image/png'); }); });
  };
  SOT.weekVideo = function (json) {
    var d = JSON.parse(json), c = document.createElement('canvas'); c.width = c.height = 1080; SOT.stop();
    var mime = ['video/mp4;codecs=avc1.42E01E,mp4a.40.2', 'video/mp4', 'video/webm;codecs=vp9,opus', 'video/webm'].find(function (m) { return window.MediaRecorder && MediaRecorder.isTypeSupported(m); });
    if (!mime || !c.captureStream) return Promise.resolve('This browser cannot make the video. The picture works everywhere.');
    return Promise.all([fetch(d.url).then(function (r) { if (!r.ok) throw new Error('clip'); return r.arrayBuffer(); }), document.fonts.ready]).then(function (r) { return SOT._ac().decodeAudioData(r[0]); }).then(function (buf) {
      return new Promise(function (ok) {
        var a = SOT._ac(), dest = a.createMediaStreamDestination(), s = a.createBufferSource(); s.buffer = buf; s.connect(dest); s.connect(a.destination); card(c, d, 0);
        var st = c.captureStream(25); dest.stream.getAudioTracks().forEach(function (t) { st.addTrack(t); });
        var mr = new MediaRecorder(st, { mimeType: mime, videoBitsPerSecond: 4e6 }), parts = [], t0 = a.currentTime + 0.4, total = buf.duration + 1.6, timer;
        mr.ondataavailable = function (e) { if (e.data.size) parts.push(e.data); };
        mr.onstop = function () { saveBlob('objection-of-the-week.' + (mime.indexOf('mp4') > 0 ? 'mp4' : 'webm'), new Blob(parts, { type: mime.split(';')[0] })); ok('ok'); };
        mr.start(250); s.start(t0);
        timer = setInterval(function () { var t = a.currentTime - t0; card(c, d, Math.max(0, Math.min(1, t / buf.duration))); if (t > total) { clearInterval(timer); mr.stop(); st.getTracks().forEach(function (x) { x.stop(); }); } }, 40);
      });
    }).catch(function () { return 'The clip could not be loaded, so there is no video. Try again in a moment.'; });
  };
})();
