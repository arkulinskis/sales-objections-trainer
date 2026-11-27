/* Sales Objections Trainer engine (window.SOT): audio playback, recording, takes, and the catalogue filter.
   Wrapped by client_code/sound.py and client_code/catalog.py. Python gets JSON text back, never JS objects.

   Audio
     SOT.play(url, {phone, rate})      -> Promise('ended' | 'stopped' | 'error'); phone = a phone-line band-pass
     SOT.speak(text, {rate})           -> Promise: the browser's own voice (only when clips aren't set up)
     SOT.stop()                        stops playback, speech and any recording wait
     SOT.beep()                        a short tone ("your turn")
     SOT.playing()                     true while something plays
   Recording (takes never leave the browser: IndexedDB "sot-takes", last 3 per objection)
     SOT.recStart(oid, canvas)         -> Promise(JSON {ok, error}); draws a live level meter on canvas
     SOT.recStop()                     -> Promise(JSON {ok, seconds}); saves the take
     SOT.recUntilSilence(oid, canvas, maxSec, quietSec) -> Promise(JSON {ok, seconds, why}) for hands-free runs
     SOT.recording()                   true while recording
     SOT.takes(oid)                    -> Promise(JSON [{i, when, seconds}]) newest first
     SOT.playTake(oid, i)              -> Promise like play()
     SOT.deleteTakes(oid)              -> Promise
     SOT.typed(oid[, text])            the typed reply for written mediums (localStorage)
   Catalogue
     SOT.setCatalog(text)              the server's catalogue JSON (cached in localStorage by version)
     SOT.cached(version)               -> the cached text for this version, or ''
     SOT.query(filtersJson, offset, limit) -> JSON {count, items, ids, facets}
     SOT.item(id)                      -> JSON teaser or ''
     SOT.ids(filtersJson)              -> JSON [ids]
*/
(function () {
  'use strict';
  var SOT = window.SOT || {};
  window.SOT = SOT;
  var ctx = null, cur = null, curResolve = null, rec = null;

  function ac() {
    if (!ctx) {
      var C = window.AudioContext || window.webkitAudioContext;
      if (!C) return null;
      ctx = new C();
    }
    if (ctx.state === 'suspended') ctx.resume();
    return ctx;
  }

  function finish(why) {
    var r = curResolve;
    curResolve = null;
    if (cur) {
      try { cur.el.pause(); } catch (e) {}
      if (cur.node) try { cur.node.disconnect(); } catch (e) {}
    }
    cur = null;
    if (r) r(why);
  }

  SOT.playing = function () { return !!cur || (window.speechSynthesis && window.speechSynthesis.speaking); };

  SOT.stop = function () {
    finish('stopped');
    if (window.speechSynthesis) window.speechSynthesis.cancel();
    if (rec && rec.waiting) rec.waiting('stopped');
  };

  SOT.play = function (url, opts) {
    opts = opts || {};
    SOT.stop();
    return new Promise(function (resolve) {
      var el = new Audio();
      el.preload = 'auto';
      if (opts.phone) el.crossOrigin = 'anonymous';
      el.src = url;
      el.playbackRate = opts.rate || 1;
      cur = { el: el, node: null };
      curResolve = resolve;
      if (opts.phone) {
        try {
          var c = ac();
          var src = c.createMediaElementSource(el);
          var hp = c.createBiquadFilter(); hp.type = 'highpass'; hp.frequency.value = 380;
          var lp = c.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 3200;
          var comp = c.createDynamicsCompressor(); comp.threshold.value = -20; comp.ratio.value = 5;
          var g = c.createGain(); g.gain.value = 1.35;
          src.connect(hp); hp.connect(lp); lp.connect(comp); comp.connect(g); g.connect(c.destination);
          cur.node = src;
        } catch (e) { /* plain playback */ }
      }
      el.onended = function () { if (cur && cur.el === el) finish('ended'); };
      el.onerror = function () { if (cur && cur.el === el) finish('error'); };
      var p = el.play();
      if (p && p.catch) p.catch(function () { if (cur && cur.el === el) finish('error'); });
    });
  };

  function maleVoice() {
    var vs = (window.speechSynthesis && window.speechSynthesis.getVoices()) || [];
    var en = vs.filter(function (v) { return /^en/i.test(v.lang); });
    var pick = en.find(function (v) { return /guy|david|mark|daniel|george|male|james|ryan|christopher/i.test(v.name); });
    return pick || en[0] || null;
  }

  SOT.speak = function (text, opts) {
    opts = opts || {};
    SOT.stop();
    return new Promise(function (resolve) {
      if (!window.speechSynthesis) { resolve('error'); return; }
      var u = new SpeechSynthesisUtterance(text), done = false;
      function end(why) { if (!done) { done = true; clearTimeout(guard); resolve(why); } }
      /* some browsers (and headless Chrome) never fire onend: give up after the time the text needs */
      var guard = setTimeout(function () { end('ended'); }, 2500 + text.split(/\s+/).length * 450 / (opts.rate || 1));
      var v = maleVoice();
      if (v) u.voice = v;
      u.rate = opts.rate || 1;
      u.onend = function () { end('ended'); };
      u.onerror = function () { end('error'); };
      window.speechSynthesis.speak(u);
    });
  };

  SOT.beep = function () {
    var c = ac();
    if (!c) return;
    var o = c.createOscillator(), g = c.createGain(), t = c.currentTime;
    o.frequency.value = 880;
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(0.25, t + 0.02);
    g.gain.exponentialRampToValueAtTime(0.0001, t + 0.22);
    o.connect(g); g.connect(c.destination);
    o.start(t); o.stop(t + 0.25);
  };

  /* ---------------------------------------------------------------- takes in IndexedDB */
  var dbp = null;
  function db() {
    if (!dbp) dbp = new Promise(function (res, rej) {
      var r = indexedDB.open('sot-takes', 1);
      r.onupgradeneeded = function () { r.result.createObjectStore('takes'); };
      r.onsuccess = function () { res(r.result); };
      r.onerror = function () { rej(r.error); };
    });
    return dbp;
  }
  function getList(oid) {
    return db().then(function (d) {
      return new Promise(function (res) {
        var q = d.transaction('takes').objectStore('takes').get(oid);
        q.onsuccess = function () { res(q.result || []); };
        q.onerror = function () { res([]); };
      });
    }).catch(function () { return []; });
  }
  function putList(oid, list) {
    return db().then(function (d) {
      return new Promise(function (res) {
        var tx = d.transaction('takes', 'readwrite');
        tx.objectStore('takes').put(list, oid);
        tx.oncomplete = function () { res(true); };
        tx.onerror = function () { res(false); };
      });
    }).catch(function () { return false; });
  }
  var memTakes = {};  // fallback when IndexedDB is unavailable (private windows)

  SOT.takes = function (oid) {
    return getList(oid).then(function (list) {
      if (!list.length && memTakes[oid]) list = memTakes[oid];
      return JSON.stringify(list.map(function (t, i) { return { i: i, when: t.when, seconds: t.seconds }; }));
    });
  };
  SOT.playTake = function (oid, i) {
    return getList(oid).then(function (list) {
      if (!list.length && memTakes[oid]) list = memTakes[oid];
      var t = list[i];
      if (!t) return 'error';
      var url = URL.createObjectURL(t.blob);
      return SOT.play(url).then(function (why) { URL.revokeObjectURL(url); return why; });
    });
  };
  SOT.deleteTakes = function (oid) { delete memTakes[oid]; return putList(oid, []); };

  /* ---------------------------------------------------------------- recording */
  function pickMime() {
    var opts = ['audio/mp4;codecs=mp4a.40.2', 'audio/mp4', 'audio/webm;codecs=opus', 'audio/webm'];
    for (var i = 0; i < opts.length; i++) if (window.MediaRecorder && MediaRecorder.isTypeSupported(opts[i])) return opts[i];
    return '';
  }

  function css(name, fallback) {
    var v = getComputedStyle(document.documentElement).getPropertyValue(name);
    return (v && v.trim()) || fallback;
  }

  function meter(canvas, analyser, state) {
    var buf = new Uint8Array(analyser.fftSize), bars = [], g = canvas && canvas.getContext('2d');
    function frame() {
      if (!state.on) return;
      analyser.getByteTimeDomainData(buf);
      var sum = 0;
      for (var i = 0; i < buf.length; i++) { var x = (buf[i] - 128) / 128; sum += x * x; }
      var rms = Math.sqrt(sum / buf.length);
      state.level = rms;
      if (g) {
        var w = canvas.clientWidth || 300, h = canvas.clientHeight || 56, dpr = window.devicePixelRatio || 1;
        if (canvas.width !== Math.round(w * dpr)) { canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr); }
        g.setTransform(dpr, 0, 0, dpr, 0, 0);
        bars.push(Math.min(1, rms * 5));
        var n = Math.floor(w / 5);
        while (bars.length > n) bars.shift();
        g.clearRect(0, 0, w, h);
        g.fillStyle = css('--c-brand', '#d3122b');
        for (var j = 0; j < bars.length; j++) {
          var bh = Math.max(2, bars[j] * (h - 6));
          g.fillRect(w - (bars.length - j) * 5, (h - bh) / 2, 3, bh);
        }
      }
      state.raf = requestAnimationFrame(frame);
    }
    frame();
  }

  SOT.recording = function () { return !!(rec && rec.mr && rec.mr.state === 'recording'); };

  SOT.recStart = function (oid, canvas) {
    if (SOT.recording()) return Promise.resolve(JSON.stringify({ ok: false, error: 'Already recording.' }));
    SOT.stop();
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || !window.MediaRecorder)
      return Promise.resolve(JSON.stringify({ ok: false, error: 'This browser cannot record audio.' }));
    return navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } }).then(function (stream) {
      var mime = pickMime();
      var mr = mime ? new MediaRecorder(stream, { mimeType: mime }) : new MediaRecorder(stream);
      var chunks = [], c = ac(), state = { on: true, level: 0, raf: 0 };
      var analyser = c.createAnalyser();
      analyser.fftSize = 1024;
      var src = c.createMediaStreamSource(stream);
      src.connect(analyser);
      mr.ondataavailable = function (e) { if (e.data && e.data.size) chunks.push(e.data); };
      rec = { oid: oid, mr: mr, stream: stream, chunks: chunks, t0: performance.now(), state: state, src: src, mime: mr.mimeType || mime };
      mr.start(500);
      meter(canvas, analyser, state);
      return JSON.stringify({ ok: true });
    }).catch(function (e) {
      var msg = (e && e.name === 'NotAllowedError') ? 'Microphone access was blocked. Allow it in the browser bar and try again.'
        : 'No microphone found.';
      return JSON.stringify({ ok: false, error: msg });
    });
  };

  SOT.recStop = function () {
    if (!rec || !rec.mr) return Promise.resolve(JSON.stringify({ ok: false, error: 'Not recording.' }));
    var r = rec;
    rec = null;
    return new Promise(function (resolve) {
      r.mr.onstop = function () {
        r.state.on = false;
        cancelAnimationFrame(r.state.raf);
        try { r.src.disconnect(); } catch (e) {}
        r.stream.getTracks().forEach(function (t) { t.stop(); });
        var seconds = Math.round((performance.now() - r.t0) / 100) / 10;
        var blob = new Blob(r.chunks, { type: r.mime || 'audio/webm' });
        var take = { when: new Date().toISOString(), seconds: seconds, blob: blob };
        getList(r.oid).then(function (list) {
          list = [take].concat(list).slice(0, 3);
          memTakes[r.oid] = list;
          return putList(r.oid, list);
        }).then(function () { resolve(JSON.stringify({ ok: true, seconds: seconds })); });
      };
      try { r.mr.stop(); } catch (e) { resolve(JSON.stringify({ ok: false, error: 'Recording failed.' })); }
    });
  };

  SOT.recUntilSilence = function (oid, canvas, maxSec, quietSec) {
    maxSec = maxSec || 90; quietSec = quietSec || 2.2;
    return SOT.recStart(oid, canvas).then(function (txt) {
      var res = JSON.parse(txt);
      if (!res.ok) return txt;
      return new Promise(function (resolve) {
        var spoke = false, quietFor = 0, last = performance.now(), floor = 0.01, timer;
        function done(why) {
          clearInterval(timer);
          if (rec) rec.waiting = null;
          SOT.recStop().then(function (t) { var o = JSON.parse(t); o.why = why; resolve(JSON.stringify(o)); });
        }
        if (rec) rec.waiting = done;
        timer = setInterval(function () {
          if (!rec) { clearInterval(timer); return; }
          var now = performance.now(), dt = (now - last) / 1000, lv = rec.state.level;
          last = now;
          floor = Math.min(floor * 0.995 + lv * 0.005, 0.03);
          if (lv > Math.max(0.035, floor * 3)) { spoke = true; quietFor = 0; } else if (spoke) quietFor += dt;
          var elapsed = (now - rec.t0) / 1000;
          if (spoke && quietFor >= quietSec) done('silence');
          else if (elapsed >= maxSec) done('time');
          else if (!spoke && elapsed >= 15) done('nothing');
        }, 100);
      });
    });
  };

  SOT.typed = function (oid, text) {
    var k = 'sot.typed.' + oid;
    if (text === undefined) return localStorage.getItem(k) || '';
    if (text) localStorage.setItem(k, text); else localStorage.removeItem(k);
    return text;
  };

  /* ---------------------------------------------------------------- catalogue */
  var cat = { version: '', items: [], byId: {}, tax: {} };

  SOT.cached = function (version) {
    try {
      if (localStorage.getItem('sot.catalog.v') === version) {
        var t = localStorage.getItem('sot.catalog');
        if (t) return t;
      }
    } catch (e) {}
    return '';
  };

  SOT.setCatalog = function (text) {
    var d = JSON.parse(text);
    cat.version = d.version; cat.items = d.items; cat.tax = d.tax; cat.byId = {};
    d.items.forEach(function (o) { cat.byId[o.id] = o; o._s = (o.objection + ' ' + o.situation + ' ' + o.id).toLowerCase(); });
    try { localStorage.setItem('sot.catalog', text); localStorage.setItem('sot.catalog.v', d.version); } catch (e) {}
    return d.items.length;
  };

  SOT.taxJson = function () { return JSON.stringify(cat.tax); };

  function strip(o) {
    var c = {};
    for (var k in o) if (k !== '_s') c[k] = o[k];
    return c;
  }

  function match(o, f, skip) {
    if (f.cat && skip !== 'cat' && o.cat !== f.cat) return false;
    if (f.deal && skip !== 'deal' && o.deal !== f.deal) return false;
    if (f.medium && skip !== 'medium' && o.medium !== f.medium) return false;
    if (f.persona && skip !== 'persona' && o.persona !== f.persona) return false;
    if (f.stage && skip !== 'stage' && o.stage !== f.stage) return false;
    if (f.level && skip !== 'level' && String(o.level) !== String(f.level)) return false;
    if (f.tech && o.tech.indexOf(f.tech) < 0) return false;
    if (f.free && !o.free) return false;
    if (f.only && f.only.indexOf(o.id) < 0) return false;
    if (f.q) {
      var words = String(f.q).toLowerCase().split(/\s+/).filter(Boolean);
      for (var i = 0; i < words.length; i++) if (o._s.indexOf(words[i]) < 0) return false;
    }
    return true;
  }

  SOT.ids = function (filtersJson) {
    var f = JSON.parse(filtersJson || '{}');
    var out = cat.items.filter(function (o) { return match(o, f); });
    if (f.freeFirst) out = out.filter(function (o) { return o.free; }).concat(out.filter(function (o) { return !o.free; }));
    return JSON.stringify(out.map(function (o) { return o.id; }));
  };

  SOT.query = function (filtersJson, offset, limit) {
    var f = JSON.parse(filtersJson || '{}');
    var hits = cat.items.filter(function (o) { return match(o, f); });
    if (f.freeFirst) hits = hits.filter(function (o) { return o.free; }).concat(hits.filter(function (o) { return !o.free; }));
    var facets = {};
    ['cat', 'deal', 'medium', 'persona', 'level'].forEach(function (k) {
      var c = {};
      cat.items.forEach(function (o) { if (match(o, f, k)) { var v = String(o[k]); c[v] = (c[v] || 0) + 1; } });
      facets[k] = c;
    });
    offset = offset || 0; limit = limit || 24;
    return JSON.stringify({ count: hits.length, items: hits.slice(offset, offset + limit).map(strip),
                            facets: facets, free: hits.filter(function (o) { return o.free; }).length });
  };

  SOT.item = function (id) { var o = cat.byId[id]; return o ? JSON.stringify(strip(o)) : ''; };
})();
