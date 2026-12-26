/* so-nd.js: the buyer across the desk (Landing, Drill, Chain, Today). An example that makes timing visible, not a forecast.
   var b = SOND.buyer(el, { who: 'cfo', state }); b.set(state); b.dispose();
   state = { phase: 'idle'|'speaking'|'wait'|'talk'|'done', wait: seconds before you spoke, talk: seconds you spoke }
     wait   the ring on the desk fills, a mark for every tenth of a second (24 marks); they lean in as you leave them room
     talk   the longer you talk, the further back they sit; an answer in the first half second starts them off closed
     paper  the order form slides towards you while they lean in and back to them while they lean away; NO tips over with it
   SOND.words(state) says the same thing in one sentence. SOND.follow(b, cb) feeds it from the live microphone (SOT.live). */
(function () {
  'use strict';
  var KEYS = ['lean', 'pitch', 'yaw', 'twist', 'fold', 'hx', 'hy', 'hz', 'back', 'deal'];
  var POSE = {
    neutral: { lean: 0.05, pitch: 0.05, yaw: 0, twist: 0, fold: 0, hx: 0.19, hy: 0.9, hz: 0.5, back: 0, deal: 0.4 },
    near: { lean: 0.44, pitch: -0.1, yaw: 0, twist: 0, fold: 0, hx: 0.23, hy: 0.9, hz: 0.72, back: -0.1, deal: 1 },
    closed: { lean: -0.2, pitch: -0.02, yaw: 0.3, twist: 0.2, fold: 1, hx: -0.12, hy: 0.93, hz: 0.24, back: 0.3, deal: 0 },
    done: { lean: -0.24, pitch: 0.02, yaw: 0.62, twist: 0.42, fold: 1, hx: -0.12, hy: 0.93, hz: 0.24, back: 0.55, deal: 0 } };
  var LOOK = { cfo: ['#c08a66', '#6d675f', 'short', 1], ceo: ['#8a5a3c', '#1d1815', 'bun', 0], champion: ['#e2b595', '#6b3d22', 'long', 0], cto: ['#b97a56', '#241c18', 'short', 1],
    procurement: ['#dfb08c', '#2f241d', 'bob', 1], legal: ['#efc7a9', '#8d8579', 'bob', 1], security: ['#7a4c31', '#1a1512', 'short', 0], manager: ['#d09a73', '#3a261b', 'bun', 0], user: ['#e7bd9d', '#a9a29a', 'bob', 1] };

  function mix(a, b, k) { var o = {}; KEYS.forEach(function (q) { o[q] = a[q] + (b[q] - a[q]) * k; }); return o; }
  function clamp(x) { return Math.max(0, Math.min(1, x)); }
  /* the one rule the picture follows; SOND.words reads the same numbers */
  function pose(s) {
    if (s.phase === 'idle') return POSE.neutral;
    if (s.phase === 'speaking') return mix(POSE.neutral, POSE.near, 0.25);
    var room = clamp((s.wait - 0.5) / 1.5), start = s.wait < 0.5 ? mix(POSE.neutral, POSE.closed, 0.8) : mix(POSE.neutral, POSE.near, room);
    if (s.phase === 'wait') return s.wait < 0.5 ? POSE.neutral : s.wait > 6 ? mix(start, POSE.neutral, clamp((s.wait - 6) / 3)) : start;
    if (s.talk <= 20) return start;
    return s.talk <= 45 ? mix(start, POSE.closed, (s.talk - 20) / 25) : mix(POSE.closed, POSE.done, clamp((s.talk - 45) / 20));
  }
  function mots(s) {
    if (s.phase === 'idle') return 'L\u2019acheteur attend que vous appuyiez sur lecture.';
    if (s.phase === 'speaking') return 'L\u2019acheteur parle. Le bon de commande est de son c\u00f4t\u00e9 du bureau.';
    if (s.phase === 'wait') return s.wait < 0.5 ? 'Il vient de se taire.' : s.wait < 1.5 ? 'Vous laissez de la place. Il l\u00e8ve les yeux.' : s.wait <= 6 ? 'Il se penche vers vous. Le bon de commande s\u2019approche.' : 'Le silence est long. Il se redresse.';
    if (s.talk > 45) return 'Plus de 45 secondes. Il a recul\u00e9 sa chaise.';
    if (s.talk > 20) return 'Vous parlez depuis un moment. Il s\u2019\u00e9loigne.';
    return s.wait < 0.5 ? 'Vous avez r\u00e9pondu tout de suite. Il a crois\u00e9 les bras.' : 'Vous avez attendu, puis parl\u00e9. Il est encore pench\u00e9 vers vous.';
  }
  function words(s, fr) {
    if (fr) return mots(s);
    if (s.phase === 'idle') return 'The buyer is waiting for you to press play.';
    if (s.phase === 'speaking') return 'The buyer is speaking. The order form is on their side of the desk.';
    if (s.phase === 'wait') return s.wait < 0.5 ? 'They have just stopped.' : s.wait < 1.5 ? 'You are leaving room. They look up.' : s.wait <= 6 ? 'They lean in. The order form comes your way.' : 'That is a long silence. They sit up again.';
    if (s.talk > 45) return 'More than 45 seconds. They have pushed their chair back.';
    if (s.talk > 20) return 'You have talked for a while. They are leaning away.';
    return s.wait < 0.5 ? 'You answered at once. They folded their arms.' : 'You waited, then spoke. They are still leaning in.';
  }

  function still(s) {
    var d = pose(s), x = 320, y = 118 - d.lean * 40, px = 300 + 60 * d.deal, py = 236 + 34 * d.deal, on = Math.min(24, Math.round((s.phase === 'idle' || s.phase === 'speaking' ? 0 : s.wait) * 10)), ring = '';
    for (var i = 0; i < 24; i++) { var a = i * Math.PI / 12 - Math.PI / 2; ring += '<circle cx="' + (490 + Math.cos(a) * 42).toFixed(1) + '" cy="' + (262 + Math.sin(a) * 15).toFixed(1) + '" r="3.4" fill="var(' + (i < on ? '--c-brand' : '--c-line') + ')"/>'; }
    var arms = d.fold > 0.5 ? '<path d="M' + (x - 44) + ' ' + (y + 86) + 'h88M' + (x - 40) + ' ' + (y + 100) + 'h80"/>' : '<path d="M' + (x - 52) + ' ' + (y + 66) + 'L' + (x - 74) + ' 226L' + (x - 34) + ' 236M' + (x + 52) + ' ' + (y + 66) + 'L' + (x + 74) + ' 226L' + (x + 34) + ' 236"/>';
    return '<svg viewBox="0 0 640 360" preserveAspectRatio="xMidYMid meet" aria-hidden="true"><g fill="var(--c-brand)" font-family="Archivo Black,Impact,sans-serif" font-size="230"><text x="28" y="222">N</text><text x="422" y="222">O</text></g>' +
      '<g fill="var(--c-surface)" stroke="var(--c-ink)" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"><path d="M' + (x - 56) + ' 236V' + (y + 72) + 'q0-28 30-28h52q30 0 30 28V236z"/><circle cx="' + x + '" cy="' + y + '" r="34"/>' + arms + '</g>' +
      '<path d="M96 222H544L632 330H8z" fill="var(--c-surface-2)" stroke="var(--c-ink)" stroke-width="4" stroke-linejoin="round"/><path d="M' + px + ' ' + py + 'h84l14 44h-90z" fill="var(--c-surface)" stroke="var(--c-ink)" stroke-width="3" stroke-linejoin="round"/>' + ring + '</svg>';
  }

  function buyer(el, opt) {
    opt = opt || {};
    var st = Object.assign({ phase: 'idle', wait: 0, talk: 0 }, opt.state || {}), api = null, box = el.querySelector('.nd-still');
    if (!box) { box = document.createElement('div'); box.className = 'nd-still'; el.appendChild(box); }
    box.innerHTML = still(st);
    if (!window.ND) return { set: function (s) { st = s; box.innerHTML = still(s); }, dispose: function () {} };
    var stage = ND.stage(el, {
      fov: 30, camera: [0, 1.9, 4], look: [0, 1, 0],
      build: function (ctx) {
        var T = ctx.THREE, S = ctx.scene, mats = {}, ball = new T.SphereGeometry(1, 28, 20), tube = new T.CylinderGeometry(1, 1, 1, 18), cube = new T.BoxGeometry(1, 1, 1);
        function mat(hex, rough) { var k = hex + rough; return mats[k] || (mats[k] = new T.MeshStandardMaterial({ color: hex, roughness: rough == null ? 0.85 : rough })); }
        function mesh(geo, m, parent, x, y, z, sx, sy, sz) { var o = new T.Mesh(geo, m); o.position.set(x || 0, y || 0, z || 0); if (sx) o.scale.set(sx, sy, sz); o.castShadow = o.receiveShadow = !m.isMeshBasicMaterial; (parent || S).add(o); return o; }
        function round(s, w, h, r) { var x = w / 2, y = h / 2; r = Math.min(r, x, y); s.moveTo(-x + r, -y); s.lineTo(x - r, -y); s.quadraticCurveTo(x, -y, x, -y + r); s.lineTo(x, y - r); s.quadraticCurveTo(x, y, x - r, y); s.lineTo(-x + r, y); s.quadraticCurveTo(-x, y, -x, y - r); s.lineTo(-x, -y + r); s.quadraticCurveTo(-x, -y, -x + r, -y); return s; }
        function solid(shape, d, bev) { var g = new T.ExtrudeGeometry(shape, { depth: Math.max(0.001, d - bev * 2), bevelEnabled: true, bevelThickness: bev, bevelSize: bev, bevelSegments: 3, curveSegments: 24 }); g.translate(0, 0, -(d - bev * 2) / 2); return g; }
        function slab(w, h, d, r, bev) { return solid(round(new T.Shape(), w - bev * 2, h - bev * 2, r), d, bev); }
        function fade(inner) { var c = document.createElement('canvas'), g = c.getContext('2d'); c.width = c.height = 256; var q = g.createRadialGradient(128, 128, 0, 128, 128, 128); q.addColorStop(0, '#fff'); q.addColorStop(inner, '#fff'); q.addColorStop(1, '#000'); g.fillStyle = q; g.fillRect(0, 0, 256, 256); return new T.CanvasTexture(c); }
        var M = { desk: new T.MeshStandardMaterial({ roughness: 0.55 }), edge: new T.MeshStandardMaterial({ roughness: 0.6 }), suit: new T.MeshStandardMaterial({ roughness: 0.9 }), word: new T.MeshStandardMaterial({ roughness: 0.55 }),
          on: new T.MeshStandardMaterial({ roughness: 0.4 }), off: new T.MeshStandardMaterial({ roughness: 0.8 }), chair: new T.MeshStandardMaterial({ roughness: 0.85 }), shade: new T.MeshBasicMaterial({ color: 0, transparent: true, opacity: 0.2, depthWrite: false, alphaMap: fade(0.1) }) };
        ctx.renderer.shadowMap.enabled = true; ctx.renderer.shadowMap.type = T.PCFSoftShadowMap;
        var sky = new T.HemisphereLight(0xffffff, 0xb9b2a4, 1.3), sun = new T.DirectionalLight(0xfff1dc, 2.6), fill = new T.DirectionalLight(0xdfe6ff, 0.8);
        sun.position.set(-2.8, 4.4, 3.2); sun.target.position.set(0, 0.8, -0.2); fill.position.set(3.5, 2.4, 3); S.add(sky, sun, sun.target, fill);
        sun.castShadow = true; sun.shadow.mapSize.setScalar(ctx.small ? 1024 : 2048); sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.02; sun.shadow.radius = 5;
        var sc = sun.shadow.camera; sc.left = sc.bottom = -2.6; sc.right = sc.top = 2.6; sc.near = 1; sc.far = 11;
        function theme() {
          var c = ctx.color('--c-surface', '#fff'), dark = c.r + c.g + c.b < 1, brand = ctx.color('--c-brand', '#0047FF');
          M.desk.color.set(dark ? '#cfc7b6' : '#e9e2d3'); M.edge.color.set(dark ? '#77706500'.slice(0, 7) : '#2a2825'); M.suit.color.set(dark ? '#454a5c' : '#23252d'); M.chair.color.set(dark ? '#6b665d' : '#8d8778');
          M.word.color.copy(brand); M.on.color.copy(dark ? new T.Color('#2f5bff') : brand); M.off.color.set(dark ? '#8e8778' : '#b8b0a0'); sky.intensity = dark ? 0.95 : 1.35; sun.intensity = dark ? 2.3 : 2.5; M.shade.opacity = dark ? 0.5 : 0.22;
        }
        theme();
        function contact(x, z, w, d) { var m = mesh(new T.CircleGeometry(1, 32), M.shade, S, x, 0.004, z, w, d, 1); m.rotation.x = -Math.PI / 2; m.renderOrder = -1; }
        contact(0, 0.32, 1.7, 0.75); contact(0, -0.62, 0.7, 0.55);
        // NO, standing behind them: two heavy letters
        var n = new T.Shape(); n.moveTo(-0.5, -0.7); n.lineTo(-0.16, -0.7); n.lineTo(-0.16, -0.02); n.lineTo(0.2, -0.7); n.lineTo(0.5, -0.7); n.lineTo(0.5, 0.7); n.lineTo(0.16, 0.7); n.lineTo(0.16, 0.05); n.lineTo(-0.2, 0.7); n.lineTo(-0.5, 0.7); n.closePath();
        var o = new T.Shape(); o.absellipse(0, 0, 0.62, 0.72, -Math.PI / 2, Math.PI * 1.5); var hole = new T.Path(); hole.absellipse(0, 0, 0.24, 0.38, -Math.PI / 2, Math.PI * 1.5, false); o.holes.push(hole);
        var letters = [[n, -1.24, 0.16], [o, 1.24, -0.16]].map(function (d) { var g = new T.Group(); g.position.set(d[1], 0, -1.25); g.rotation.y = d[2]; S.add(g); var tip = new T.Group(); g.add(tip); mesh(solid(d[0], 0.3, 0.025), M.word, tip, 0, 0.74, 0); contact(d[1], -1.2, 0.8, 0.34); return tip; });
        // the desk
        mesh(slab(2.9, 1.16, 0.075, 0.08, 0.02), M.desk, S, 0, 0.76, 0.34).rotation.x = -Math.PI / 2;
        [-1.2, 1.2].forEach(function (x) { [-0.08, 0.78].forEach(function (z) { mesh(tube, M.edge, S, x, 0.36, z, 0.035, 0.72, 0.035); }); });
        mesh(slab(2.3, 0.42, 0.03, 0.03, 0.008), M.edge, S, 0, 0.5, -0.05);
        // the order form, a pen, a cup
        var form = new T.Group(); S.add(form); mesh(slab(0.4, 0.54, 0.012, 0.015, 0.003), mat('#ffffff', 0.9), form, 0, 0, 0).rotation.x = -Math.PI / 2;
        var c = document.createElement('canvas'), g2 = c.getContext('2d'); c.width = 296; c.height = 400; g2.fillStyle = '#fff'; g2.fillRect(0, 0, 296, 400); g2.fillStyle = '#151515'; g2.font = '900 30px "Archivo Black", Impact, sans-serif'; g2.fillText('ORDER FORM', 24, 52); g2.fillStyle = '#bbb5a8'; [92, 116, 140, 176, 200, 224].forEach(function (y, i) { g2.fillRect(24, y, i % 3 === 2 ? 150 : 248, 9); }); g2.fillStyle = '#151515'; g2.fillRect(24, 338, 180, 4); g2.font = '600 20px Arial, sans-serif'; g2.fillText('Signature', 24, 366);
        var tex = new T.CanvasTexture(c); tex.colorSpace = T.SRGBColorSpace; tex.anisotropy = 4; var top = mesh(new T.PlaneGeometry(0.385, 0.52), new T.MeshStandardMaterial({ map: tex, roughness: 0.9 }), form, 0, 0.0075, 0); top.rotation.x = -Math.PI / 2; top.castShadow = false;
        var pen = mesh(tube, M.on, form, 0.27, 0.014, 0.08, 0.012, 0.28, 0.012); pen.rotation.set(Math.PI / 2, 0, 0.12); mesh(tube, mat('#1d1c1a', 0.4), form, 0.253, 0.014, 0.225, 0.009, 0.03, 0.009).rotation.set(Math.PI / 2, 0, 0.12);
        mesh(tube, mat('#fffdf8', 0.4), S, -0.92, 0.86, 0.16, 0.055, 0.13, 0.055); mesh(tube, mat('#3d2a1c', 0.4), S, -0.92, 0.922, 0.16, 0.047, 0.008, 0.047); mesh(new T.TorusGeometry(0.038, 0.01, 8, 20), mat('#fffdf8', 0.4), S, -0.985, 0.86, 0.16);
        // the ring: 24 marks, one for every tenth of a second you wait
        var marks = []; for (var i = 0; i < 24; i++) { var a = i / 24 * Math.PI * 2, k = mesh(slab(0.034, 0.085, 0.022, 0.01, 0.005), M.off, S, 0.9 + Math.sin(a) * 0.235, 0.81, 0.42 - Math.cos(a) * 0.235); k.rotation.set(-Math.PI / 2, 0, -a); marks.push(k); }
        var hub = mesh(tube, M.edge, S, 0.9, 0.806, 0.42, 0.1, 0.02, 0.1);
        // the buyer
        var L = LOOK[opt.who] || LOOK.cfo, skin = mat(L[0], 0.7), hair = mat(L[1], 0.9), P = new T.Group(), up = new T.Vector3(0, 1, 0), v = new T.Vector3(); S.add(P);
        function limb(m, a, b, r) { v.subVectors(b, a); var d = v.length(); m.position.addVectors(a, b).multiplyScalar(0.5); m.scale.set(r, d, r); m.quaternion.setFromUnitVectors(up, v.divideScalar(d || 1)); }
        mesh(slab(0.54, 0.52, 0.08, 0.14, 0.03), M.chair, P, 0, 0.45, 0).rotation.x = -Math.PI / 2; mesh(slab(0.54, 0.66, 0.08, 0.16, 0.03), M.chair, P, 0, 0.94, -0.32).rotation.x = -0.1; mesh(tube, M.edge, P, 0, 0.24, 0, 0.035, 0.4, 0.035);
        for (var q = 0; q < 5; q++) { var an = q * 1.2566; limb(mesh(tube, M.edge, P), new T.Vector3(0, 0.07, 0), new T.Vector3(Math.sin(an) * 0.29, 0.03, Math.cos(an) * 0.29), 0.022); }
        [-0.1, 0.1].forEach(function (x) { limb(mesh(tube, M.suit, P), new T.Vector3(x, 0.55, 0), new T.Vector3(x * 1.2, 0.54, 0.38), 0.08); limb(mesh(tube, M.suit, P), new T.Vector3(x * 1.2, 0.53, 0.38), new T.Vector3(x * 1.2, 0.08, 0.34), 0.06); mesh(ball, mat('#1f1c18', 0.5), P, x * 1.2, 0.05, 0.4, 0.055, 0.045, 0.12); });
        var body = new T.Group(); body.position.set(0, 0.5, -0.03); P.add(body);
        mesh(ball, M.suit, body, 0, 0.08, 0, 0.195, 0.15, 0.15); mesh(new T.CylinderGeometry(0.212, 0.175, 0.42, 28), M.suit, body, 0, 0.26, 0, 1, 1, 0.68); mesh(ball, M.suit, body, 0, 0.46, 0, 0.228, 0.09, 0.14);
        var shirt = new T.Shape(); shirt.moveTo(-0.062, 0.56); shirt.lineTo(0.062, 0.56); shirt.lineTo(0, 0.3); shirt.closePath(); var sh2 = mesh(solid(shirt, 0.02, 0.004), mat('#fffdf8', 0.9), body, 0, 0, 0.133); sh2.rotation.x = -0.05; mesh(tube, skin, body, 0, 0.565, 0.005, 0.054, 0.12, 0.054);
        var head = new T.Group(); head.position.set(0, 0.725, 0.02); head.scale.setScalar(1.16); body.add(head);
        mesh(ball, skin, head, 0, 0.02, 0, 0.108, 0.137, 0.118); mesh(ball, skin, head, 0, -0.002, 0.115, 0.017, 0.026, 0.022);
        [-1, 1].forEach(function (s) { mesh(ball, mat('#1d1815', 0.4), head, s * 0.041, 0.03, 0.107, 0.0115, 0.0145, 0.008); mesh(ball, skin, head, s * 0.108, 0.01, 0, 0.016, 0.03, 0.022); var br = mesh(ball, hair, head, s * 0.042, 0.062, 0.104, 0.024, 0.0055, 0.01); br.rotation.z = -s * 0.08; });
        if (L[3]) { var gl = mat('#26231f', 0.4); [-1, 1].forEach(function (s) { mesh(new T.TorusGeometry(0.031, 0.0038, 8, 28), gl, head, s * 0.041, 0.028, 0.12); limb(mesh(tube, gl, head), new T.Vector3(s * 0.07, 0.034, 0.115), new T.Vector3(s * 0.108, 0.036, 0), 0.0035); }); limb(mesh(tube, gl, head), new T.Vector3(-0.012, 0.032, 0.125), new T.Vector3(0.012, 0.032, 0.125), 0.0035); }
        var mouth = mesh(ball, mat('#7a4436', 0.7), head, 0, -0.052, 0.104, 0.024, 0.004, 0.008);
        mesh(new T.SphereGeometry(1, 28, 16, 0, Math.PI * 2, 0, Math.PI * 0.52), hair, head, 0, 0.045, -0.016, 0.121, 0.125, 0.127).rotation.x = -0.3;
        if (L[2] !== 'short') mesh(ball, hair, head, 0, L[2] === 'long' ? -0.07 : 0, -0.062, 0.122, L[2] === 'long' ? 0.19 : 0.14, 0.082);
        if (L[2] === 'bun') mesh(ball, hair, head, 0, 0.15, -0.09, 0.055, 0.055, 0.055);
        var arms = [-1, 1].map(function (s) { return { s: s, upper: mesh(tube, M.suit, P), fore: mesh(tube, M.suit, P), elbow: mesh(ball, M.suit, P, 0, 0, 0, 0.052, 0.052, 0.052), cuff: mesh(tube, mat('#fffdf8', 0.9), P), hand: mesh(ball, skin, P, 0, 0, 0, 0.042, 0.06, 0.03) }; });
        var now = Object.assign({}, pose(st)), sh = new T.Vector3(), hd = new T.Vector3(), eb = new T.Vector3(), tmp = new T.Vector3(), out = new T.Vector3();
        function draw(t) {
          var breath = t == null ? 0 : Math.sin(t * 1.5) * 0.006, talk = st.phase === 'speaking' && t != null ? 1 : 0;
          P.position.z = -0.52 - now.back;
          body.rotation.set(now.lean + breath, now.twist, 0); body.updateMatrix();
          head.rotation.set(now.pitch - now.lean * 0.6 + talk * Math.sin(t * 3.1) * 0.03, now.yaw * 0.9 + talk * Math.sin(t * 1.3) * 0.05, 0);
          mouth.scale.y = 0.004 + talk * Math.abs(Math.sin(t * 9) * Math.sin(t * 3.7)) * 0.011;
          arms.forEach(function (a) {
            var fold = now.fold > 0.5; sh.set(a.s * 0.215, 0.44, 0).applyMatrix4(body.matrix);
            if (fold) { hd.set(-a.s * 0.08, now.hy + a.s * 0.035, now.hz + a.s * 0.02 + now.lean * 0.3).applyAxisAngle(up, now.twist); } else hd.set(a.s * now.hx, now.hy + talk * Math.max(0, Math.sin(t * 2.4 + a.s)) * 0.06, now.hz);
            var U = 0.28, F = 0.27; tmp.subVectors(hd, sh); var d = Math.min(tmp.length(), U + F - 0.005); tmp.normalize(); hd.copy(sh).addScaledVector(tmp, d);
            var along = (U * U - F * F + d * d) / (2 * d), h = Math.sqrt(Math.max(0, U * U - along * along));
            out.set(a.s * 0.5, -1, fold ? 0.25 : -0.35); out.addScaledVector(tmp, -out.dot(tmp)).normalize(); eb.copy(sh).addScaledVector(tmp, along).addScaledVector(out, h);
            limb(a.upper, sh, eb, 0.053); limb(a.fore, eb, hd, 0.043); a.elbow.position.copy(eb); a.hand.quaternion.copy(a.fore.quaternion); tmp.subVectors(hd, eb).normalize(); a.hand.position.copy(hd).addScaledVector(tmp, 0.05);   // the hand goes on in line with the forearm
            a.cuff.quaternion.copy(a.fore.quaternion); a.cuff.position.copy(hd).addScaledVector(tmp, 0.004); a.cuff.scale.set(0.038, 0.02, 0.038);
          });
          form.position.set(0.06, 0.806, 0.08 + now.deal * 0.42); form.rotation.y = 0.06 - now.deal * 0.1;
          letters.forEach(function (l, i) { l.rotation.x = -Math.max(0, now.deal - 0.4) * (i ? 0.62 : 0.5); });
          var n = st.phase === 'idle' || st.phase === 'speaking' ? 0 : Math.min(24, Math.round(st.wait * 10));
          marks.forEach(function (m, i) { m.material = i < n ? M.on : M.off; m.position.y = i < n ? 0.818 : 0.81; });
        }
        function settle(k, t) { var goal = pose(st); KEYS.forEach(function (q) { now[q] += (goal[q] - now[q]) * k; }); draw(t); }
        settle(1, null); void hub;
        api = { theme: theme, snap: function () { settle(1, null); } };
        return {
          frame: function (t, dt) { if (!ctx.still) settle(1 - Math.exp(-dt * 4.2), t); },
          resize: function (w, h) { var r = w / h, z = 3.62 * Math.max(1, Math.min(1.75, 1.74 / r)); ctx.camera.position.set(0.1, 1.86 + (z - 3.6) * 0.25, z); ctx.camera.lookAt(0, 0.98 - (z - 3.6) * 0.06, -0.1); },
          pick: function () { if (opt.onPick) opt.onPick(); },
          dispose: function () { api = null; }
        };
      }
    });
    var watch = new MutationObserver(function () { if (api) { api.theme(); stage.redraw(); } });
    watch.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
    var drawn = 0;
    return {
      set: function (s) {
        st = Object.assign({ phase: 'idle', wait: 0, talk: 0 }, s);
        var t = performance.now();
        if (!api || t - drawn > 400) { drawn = t; box.innerHTML = still(st); }
        if (api && stage.ctx && stage.ctx.still) { api.snap(); stage.redraw(); }
      },
      state: function () { return st; },
      dispose: function () { watch.disconnect(); stage.dispose(); }
    };
  }

  /* the live microphone moves the buyer; cb(json) gets the same numbers for the words beside it, about ten times a second */
  function follow(b, cb, fr) {
    var timer = setInterval(function () {
      var l = window.SOT.live();
      if (!l.on) return;
      var s = { phase: l.spoke ? 'talk' : 'wait', wait: l.wait, talk: l.talk };
      b.set(s); if (cb) cb(JSON.stringify({ phase: s.phase, wait: s.wait, talk: s.talk, words: words(s, fr) }));
    }, 100);
    return function () { clearInterval(timer); };
  }
  window.SOND = { buyer: buyer, words: words, wordsJson: function (j) { return words(JSON.parse(j)); }, follow: follow };
})();
