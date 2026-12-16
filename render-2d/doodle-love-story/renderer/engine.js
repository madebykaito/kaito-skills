// engine.js: draws one frame of the story at time t (setT(t)). Loaded after sets.js and cast.js.
// The frame is 1080x1920: black, a 1080x740 picture strip at y = 590, the series card above it, the handle below,
// speech bubbles on top. Everything is drawn in code.
(function () {
  const DL = window.DL;
  const S = window.STORY;
  const W = S.format.w, H = S.format.h, SY = 590, SH = 740, SCX = 540, SCY = 370;
  const FLOOR = DL.FLOOR;
  const cv = document.getElementById('c');
  cv.width = W; cv.height = H;
  const g = cv.getContext('2d');

  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const ease = t => t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
  const easeOut = t => 1 - Math.pow(1 - t, 3);
  const easeIn = t => t * t * t;
  const back = t => { const c1 = 1.9, c3 = c1 + 1; return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2); };
  function rng(seed) { let a = seed >>> 0; return function () { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  const lineW = zoom => 6.2 / Math.pow(zoom, 0.72);   // world units: thicker on screen in close shots, like a real doodle redraw

  // ---------------------------------------------------------------- cast
  const CAST = {};
  for (const id in S.cast) {
    const c = S.cast[id];
    CAST[id] = Object.assign({}, DL.TYPES[c.type] || DL.TYPES.extra, c, {type: c.type || 'extra', id});
  }

  // ---------------------------------------------------------------- actor state at local time
  const DEF_DUR = {walk: null, move: 0.5, pose: 0.16, fly: 0.6, fall: 0.42, hop: 0.34, shake: 0.6, fade: 0.3, scale: 0.4, spin: 0.5, lean: 0.25, slump: 0.4};
  function actorState(a, lt) {
    const st = {x: a.x, y: a.y == null ? FLOOR : a.y, s: a.s || 1, facing: a.facing === 'left' ? -1 : 1,
                pose: a.pose || 'stand', poseFrom: null, poseT: 1, face: a.face || '', hold: a.hold || null, back: !!a.back,
                rot: a.lying ? -Math.PI / 2 * (a.lying === 'forward' ? -1 : 1) : 0, pivot: 'feet', alpha: a.hidden ? 0 : 1,
                walkDist: 0, walking: false, hopY: 0, shakeX: 0, sq: 1, flying: false, lean: 0, lying: !!a.lying};
    const acts = (a.do || []);
    for (const ac of acts) {
      if (lt < ac.at) break;
      const dur = ac.dur != null ? ac.dur : (DEF_DUR[ac.do] || 0.3);
      const p = dur > 0 ? clamp((lt - ac.at) / dur, 0, 1) : 1;
      switch (ac.do) {
        case 'walk': {
          const x0 = st.x, d = ac.to - x0, wd = ac.dur || Math.max(0.3, Math.abs(d) / (ac.speed || 230));
          const q = clamp((lt - ac.at) / wd, 0, 1);
          st.x = x0 + d * q;
          if (ac.facing) st.facing = ac.facing === 'left' ? -1 : 1; else if (!ac.back && d) st.facing = d > 0 ? 1 : -1;
          if (ac.back) st.back = q < 1 || ac.stay_back !== false ? true : st.back;
          st.walking = q < 1; st.walkDist = Math.abs(d) * q;
          if (ac.y != null) st.y = lerp(st.y, ac.y, q);
          if (ac.s != null) st.s = lerp(st.s, ac.s, q);
          break;
        }
        case 'move': {
          const e = ac.ease === 'linear' ? p : ease(p);
          if (ac.to) { st.x = lerp(st.x, ac.to[0], e); st.y = lerp(st.y, ac.to[1] == null ? st.y : ac.to[1], e); }
          if (ac.s != null) st.s = lerp(st.s, ac.s, e);
          break;
        }
        case 'pose': st.poseFrom = st.pose; st.pose = ac.pose; st.poseT = ease(p); if (p >= 1) st.poseFrom = null; break;
        case 'face': st.face = ac.face; break;
        case 'turn': st.facing = ac.facing ? (ac.facing === 'left' ? -1 : 1) : -st.facing; break;
        case 'back': st.back = ac.back !== false; break;
        case 'hold': st.hold = ac.item || null; break;
        case 'hide': st.alpha = 1 - p; break;
        case 'show': st.alpha = p; break;
        case 'fly': {
          const to = ac.to || [st.x + 900 * st.facing, st.y - 300];
          const x0 = st.x, y0 = st.y;
          st.x = lerp(x0, to[0], p); st.y = lerp(y0, to[1], p) - Math.sin(p * Math.PI) * (ac.arc == null ? 120 : ac.arc);
          st.rot = (ac.spin == null ? 1.25 : ac.spin) * Math.PI * 2 * p * (to[0] < x0 ? -1 : 1);
          st.pivot = 'center'; st.flying = p < 1; st.flyDir = to[0] < x0 ? -1 : 1;
          if (p < 1) { st.poseFrom = null; st.pose = 'flail'; }
          if (!ac.face) st.face = st.face || ''; else st.face = ac.face;
          break;
        }
        case 'fall': {
          const dir = ac.dir === 'forward' ? -1 : 1;
          const e = p < 0.78 ? easeIn(p / 0.78) : 1 - Math.sin((p - 0.78) / 0.22 * Math.PI) * 0.06;
          st.rot = -Math.PI / 2 * dir * e; st.pivot = 'feet'; st.lying = p >= 0.78;
          if (st.pose !== 'stand' && p > 0.1) { st.poseFrom = null; st.pose = ac.pose || 'stand'; }
          break;
        }
        case 'getup': st.rot = st.rot * (1 - ease(p)); st.lying = p < 1; break;
        case 'hop': st.hopY = -Math.sin(p * Math.PI) * (ac.h || 40); st.sq = p < 1 ? 1 + Math.sin(p * Math.PI * 2) * 0.05 : 1; break;
        case 'shake': st.shakeX = p < 1 ? Math.sin((lt - ac.at) * 70) * (ac.amp || 4) : 0; break;
        case 'scale': st.s = lerp(st.s, ac.to, ease(p)); break;
        case 'spin': st.rot = Math.PI * 2 * (ac.turns || 1) * ease(p); st.pivot = 'center'; break;
        case 'lean': st.lean = lerp(st.lean, (ac.angle || 8) * Math.PI / 180, ease(p)); break;
        case 'slump': st.sq = lerp(1, 0.93, ease(p)); break;
      }
    }
    return st;
  }

  // walking legs and arm swing
  function walkLegs(st) {
    const ph = st.walkDist / 26;
    const sF = Math.sin(ph), sB = Math.sin(ph + Math.PI);
    const leg = s => ({k: [0.02 + s * 0.045, 0.16], f: [0.012 + s * 0.085, 0.34 - Math.max(0, -Math.cos(Math.asin(clamp(s, -1, 1)))) * 0]});
    const lift = s => Math.max(0, s) * 0.03;
    const F = leg(sF), B = leg(sB);
    F.f[1] -= lift(Math.cos(ph)); B.f[1] -= lift(Math.cos(ph + Math.PI));
    return {legs: {F, B}, bob: Math.abs(Math.sin(ph)) * 4, swing: sF};
  }

  function resolvePose(st, walk) {
    const p = DL.blendPose(st.poseFrom || st.pose, st.pose, st.poseFrom ? st.poseT : 1);
    if (walk && (st.pose === 'stand' || st.pose === 'relaxed')) {
      p.F = {e: [p.F.e[0] - walk.swing * 0.03, p.F.e[1]], h: [p.F.h[0] - walk.swing * 0.07, p.F.h[1] - Math.abs(walk.swing) * 0.01]};
      p.B = {e: [p.B.e[0] + walk.swing * 0.03, p.B.e[1]], h: [p.B.h[0] + walk.swing * 0.07, p.B.h[1] - Math.abs(walk.swing) * 0.01]};
    }
    return p;
  }

  // a quick blink every 2.6 to 3.6 s on open eyes, so held shots never look frozen
  const BLINKS = {lead: ['', 'normal', 'glance', 'look_up'], crush: ['', 'stare', 'side'], extra: ['', 'normal', 'glance']};
  function blinkFace(c, face, lt, a) {
    if (a.blink === false || !BLINKS[c.type]) return face;
    const parts = String(face || '').split('+'), base = parts[0];
    if (!BLINKS[c.type].includes(base)) return face;
    let h = 0; for (const ch of c.id) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
    const period = 2.6 + (h % 10) / 10, off = (h % 7) / 7 * period, T = window.__T || 0;
    if (lt > 0.35 && (T + off) % period < 0.11) { parts[0] = 'shut'; return parts.join('+'); }
    return face;
  }

  function drawActor(a, st, cam, lt, alphaMul) {
    const c = CAST[a.who];
    if (!c || st.alpha <= 0.001) return;
    const walk = st.walking ? walkLegs(st) : null;
    const pose = resolvePose(st, walk);
    g.save();
    g.globalAlpha = st.alpha * (alphaMul == null ? 1 : alphaMul);
    const s = st.s;
    g.translate(st.x + st.shakeX, placeY(c, st, walk));
    if (st.pivot === 'center') { g.translate(0, -c.H * s * 0.5); g.rotate(st.rot); g.translate(0, c.H * s * 0.5); }
    else if (st.rot) g.rotate(st.rot);
    if (st.lean) g.rotate(st.lean * st.facing);
    g.scale(s * st.facing * (2 - st.sq), s * st.sq);
    const L = lineW(cam.zoom) / s;
    const k = DL.drawPerson(g, c, {pose, legs: walk ? walk.legs : null, face: blinkFace(c, st.face, lt, a), back: st.back, L, t: lt});
    if (st.hold) {
      const an = DL.anchors(c, {pose});
      const spot = pose.item === 'mid' ? [(an.handF[0] + an.handB[0]) / 2, (an.handF[1] + an.handB[1]) / 2] : pose.item === 'B' ? an.handB : an.handF;
      DL.drawItem(g, st.hold, spot[0], spot[1] - 6, L, lt);
    }
    g.restore();
  }

  // the actor's placement: the same transform drawActor uses, as a function of a local point
  function placeY(c, st, walk) {
    let y = st.y + st.hopY - (walk ? walk.bob : 0);
    if (st.lying || Math.abs(st.rot) > 0.6 && st.pivot === 'feet') y -= 24 * st.s * Math.min(1, Math.abs(Math.sin(st.rot)));
    return y;
  }
  function toWorld(c, st, lx, ly) {
    const s = st.s, y0 = placeY(c, st, null);
    let px = lx * s * st.facing, py = ly * s;
    const rot = st.rot + (st.lean ? st.lean * st.facing : 0);
    if (st.pivot === 'center') { const cy = -c.H * s * 0.5; const dx = px, dy = py - cy;
      return [st.x + st.shakeX + dx * Math.cos(rot) - dy * Math.sin(rot), y0 + cy + dx * Math.sin(rot) + dy * Math.cos(rot)]; }
    return [st.x + st.shakeX + px * Math.cos(rot) - py * Math.sin(rot), y0 + px * Math.sin(rot) + py * Math.cos(rot)];
  }
  // world position of an actor's head (for the camera and bubbles)
  function headOf(a, st) {
    const c = CAST[a.who], an = DL.anchors(c, {pose: DL.blendPose(st.pose, st.pose, 1)});
    const hp = toWorld(c, st, an.head[0], an.head[1]);
    const r = c.hr * st.s;
    const upright = Math.abs(st.rot) < 0.6;
    const top = upright ? toWorld(c, st, an.top[0], an.top[1])[1] : hp[1] - r * 1.1;
    return {x: hp[0], y: hp[1], r, topY: top, H: c.H * st.s};
  }

  // ---------------------------------------------------------------- camera
  function findActor(shot, who) { return (shot.actors || []).find(a => a.who === who); }
  function framing(shot, spec, lt) {
    const size = spec.size || 'wide';
    if (spec.zoom && spec.at) return {cx: spec.at[0], cy: spec.at[1], zoom: spec.zoom};
    if (size === 'wide') {
      // a wide shot frames the people in it: the tallest stands about 55% of the strip, the floor sits low in frame
      const acts = (shot.actors || []).filter(a => !a.hidden || (a.do || []).some(d => d.do === 'show'));
      const roomW = (DL.SETS[shot.set] || {}).width || 1080;
      if (spec.full || !acts.length) return {cx: spec.x == null ? roomW / 2 : spec.x, cy: spec.y == null ? SCY : spec.y, zoom: spec.zoom || 1};
      let x0 = 1e9, x1 = -1e9, hmax = 0;
      for (const a of acts) for (const tt of [0, shot.dur * 0.5, shot.dur]) {
        if ((a.do || []).some(d => d.do === 'fly' && d.at <= tt)) continue;   // someone thrown out of the shot doesn't widen it
        const st = actorState(a, tt), h = headOf(a, st), Hh = CAST[a.who].H * st.s;
        x0 = Math.min(x0, st.x - 70 * st.s, h.x - h.r * 1.3); x1 = Math.max(x1, st.x + 70 * st.s, h.x + h.r * 1.3); hmax = Math.max(hmax, Hh);
      }
      if (spec.include) { x0 = Math.min(x0, spec.include[0]); x1 = Math.max(x1, spec.include[1]); }
      let zoom = spec.zoom || clamp(Math.min(0.68 * SH / hmax, W * 0.94 / (x1 - x0 + 160)), 1, 2.0);
      const half = SCX / zoom;
      let cx = spec.x == null ? (x0 + x1) / 2 : spec.x;
      cx = clamp(cx, half, Math.max(half, roomW - half));
      const cy = spec.y == null ? FLOOR - (0.86 * SH - SCY) / zoom : spec.y;
      return {cx, cy, zoom};
    }
    if (size === 'two') {
      const ws = (spec.on || []).map(w => findActor(shot, w)).filter(Boolean);
      if (ws.length < 2) return {cx: SCX, cy: SCY, zoom: 1};
      const hs = ws.map(a => headOf(a, actorState(a, spec.follow ? lt : 0)));
      const minx = Math.min(...hs.map(h => h.x - h.r * 2.6)), maxx = Math.max(...hs.map(h => h.x + h.r * 2.6));
      const zoom = spec.zoom || clamp(Math.min(W / (maxx - minx), SH / (Math.max(...hs.map(h => h.r)) * 2 * 2.7)), 1, 2.6);
      const cy = Math.min(...hs.map(h => h.topY)) + (SH / zoom) * 0.24;   // room above the heads for two bubbles
      return {cx: (minx + maxx) / 2 + (spec.offset || 0) * (SCX / zoom), cy: cy + (spec.dy || 0), zoom};
    }
    const a = findActor(shot, spec.on);
    if (!a) return {cx: SCX, cy: SCY, zoom: 1};
    const st = actorState(a, spec.follow ? lt : (spec.from || 0));
    const h = headOf(a, st), HH = CAST[a.who].H * st.s;
    let z, cy;
    if (size === 'full') { z = SH / (HH * 1.32); cy = st.y - HH * 0.5; }
    else if (size === 'medium') { const hip = st.y - HH * 0.33; z = SH / ((hip - h.topY) * 1.42); cy = (h.topY + hip) / 2 + (SH / z) * 0.04; }
    else if (size === 'close') { z = SH / (h.r * 3.5); cy = h.topY + 255 / z; }
    else { z = SH / (h.r * 2.3); cy = h.y + h.r * 0.36; }   // xclose: the face fills the width, the top of the head is cut
    z = spec.zoom || z;
    const off = (spec.offset || 0) * (SCX / z);
    return {cx: h.x + off, cy: cy + (spec.dy || 0), zoom: z};
  }
  function camAt(shot, lt) {
    const spec = shot.cam || {size: 'wide'};
    const f = framing(shot, spec, lt);
    const p = clamp(lt / Math.max(0.01, shot.dur), 0, 1);
    if (spec.push) f.zoom *= lerp(1, spec.push, ease(p));
    if (spec.pan) { f.cx += spec.pan[0] * ease(p); f.cy += (spec.pan[1] || 0) * ease(p); }
    let sx = 0, sy = 0;
    for (const sh of shot.shake || []) {
      const q = (lt - sh.at) / (sh.dur || 0.35);
      if (q >= 0 && q < 1) { const amp = (sh.amp || 14) * (1 - q); sx += Math.sin(lt * 83) * amp; sy += Math.cos(lt * 67) * amp * 0.7; }
    }
    return {cx: f.cx, cy: f.cy, zoom: f.zoom, sx, sy};
  }

  // ---------------------------------------------------------------- effects (world space unless noted)
  function fxPos(shot, fx, lt) {
    if (fx.on) {
      const a = findActor(shot, fx.on);
      if (a) {
        const st = actorState(a, lt), h = headOf(a, st);
        return {x: h.x, y: h.y, r: h.r, top: h.topY, feet: [st.x, st.y], st};
      }
    }
    const p = fx.pos || [SCX, SCY];
    return {x: p[0], y: p[1], r: 50, top: p[1] - 50, feet: p};
  }
  function drawFx(shot, fx, lt, cam, layer) {
    const t = lt - fx.at;
    const dur = fx.dur || ({burst: 0.4, dust: 0.6, papers: 1.2, throw: 0.6}[fx.fx] || (shot.dur - fx.at));
    if (t < 0 || t > dur) return;
    const L = lineW(cam.zoom), q = t / dur;
    if ((fx.fx === 'rays' || fx.fx === 'speed') !== (layer === 'back')) return;   // rays and speed lines sit behind people
    const P = fxPos(shot, fx, lt);
    const R = rng(fx.seed || Math.round(fx.at * 1000) + 7);
    g.save(); g.lineJoin = 'round'; g.lineCap = 'round';
    switch (fx.fx) {
      case 'stars': {
        for (let i = 0; i < 3; i++) {
          const a = t * 6 + i * Math.PI * 2 / 3;
          DL.star(g, P.x + Math.cos(a) * P.r * 1.0, P.top - P.r * 0.15 + Math.sin(a) * P.r * 0.28, P.r * 0.22, '#ffd23f', L * 0.6, a);
        }
        break;
      }
      case 'burst': {
        const s = back(clamp(q * 2.2, 0, 1)) * (fx.size || 1) * 90 * (1 - Math.max(0, q - 0.7) / 0.3 * 0.4);
        g.globalAlpha = q > 0.75 ? 1 - (q - 0.75) / 0.25 : 1;
        g.beginPath();
        for (let i = 0; i < 16; i++) { const a = i * Math.PI / 8, r = i % 2 ? s * 0.5 : s * (0.9 + R() * 0.3); g.lineTo(P.x + Math.cos(a) * r, P.y + Math.sin(a) * r); }
        g.closePath(); g.fillStyle = '#fff7c2'; g.fill(); g.strokeStyle = '#111'; g.lineWidth = L * 0.8; g.stroke();
        g.beginPath();
        for (let i = 0; i < 16; i++) { const a = i * Math.PI / 8 + 0.2, r = i % 2 ? s * 0.25 : s * 0.5; g.lineTo(P.x + Math.cos(a) * r, P.y + Math.sin(a) * r); }
        g.closePath(); g.fillStyle = '#ffd23f'; g.fill();
        break;
      }
      case 'hearts': {
        for (let i = 0; i < (fx.n || 5); i++) {
          const life = (t * 0.8 + i / (fx.n || 5)) % 1;
          const x = P.x + (R() - 0.5) * P.r * 3 + Math.sin(t * 3 + i) * 10, y = P.top - life * P.r * 2.4;
          g.globalAlpha = Math.sin(life * Math.PI);
          DL.heart(g, x, y, P.r * (0.14 + R() * 0.08), '#ef5a78', L * 0.5);
        }
        break;
      }
      case 'sparkle': {
        for (let i = 0; i < (fx.n || 6); i++) {
          const a = R() * Math.PI * 2, d = P.r * (1.2 + R() * 1.3), tw = Math.max(0, Math.sin(t * 7 + i * 1.7));
          const x = P.x + Math.cos(a) * d, y = P.y + Math.sin(a) * d * 0.8, r = P.r * 0.18 * tw;
          if (r < 1) continue;
          g.fillStyle = fx.color || '#fff6b0'; g.strokeStyle = '#111'; g.lineWidth = L * 0.4;
          g.beginPath(); g.moveTo(x, y - r); g.quadraticCurveTo(x, y, x + r, y); g.quadraticCurveTo(x, y, x, y + r); g.quadraticCurveTo(x, y, x - r, y); g.quadraticCurveTo(x, y, x, y - r);
          g.fill(); g.stroke();
        }
        break;
      }
      case 'papers': {
        const n = fx.n || 14, dir = fx.dir || -1;
        for (let i = 0; i < n; i++) {
          const delay = i / n * 0.5, u = clamp((q - delay) / (1 - delay * 0.6), 0, 1);
          if (u <= 0) continue;
          const vx = dir * (320 + R() * 520), vy = -(120 + R() * 260), spin = (R() - 0.5) * 10;
          const x = P.x + vx * u * 1.2, y = P.y + vy * u + 520 * u * u;
          g.save(); g.translate(x, y); g.rotate(spin * u); g.scale(0.55, 0.55);
          DL.PROPS.paper(g, {}, L / 0.55, t);
          g.restore();
        }
        break;
      }
      case 'throw': {
        const from = fx.from || [P.x, P.y], to = fx.to || [from[0] + 400, from[1]];
        const u = clamp(q, 0, 1), x = lerp(from[0], to[0], u), y = lerp(from[1], to[1], u) - Math.sin(u * Math.PI) * (fx.arc || 60);
        for (let k = 3; k >= 1; k--) {
          const u2 = Math.max(0, u - k * 0.06), x2 = lerp(from[0], to[0], u2), y2 = lerp(from[1], to[1], u2) - Math.sin(u2 * Math.PI) * (fx.arc || 60);
          g.globalAlpha = 0.18; DL.drawItem(g, fx.item || 'paper_stack', x2, y2, L, t, {});
        }
        g.globalAlpha = 1; g.translate(x, y); g.rotate((fx.spin || 0) * u * Math.PI * 2); DL.drawItem(g, fx.item || 'paper_stack', 0, 0, L, t, {});
        break;
      }
      case 'dust': {
        const cx0 = fx.pos ? fx.pos[0] : P.feet[0] - (fx.back === false ? 0 : 120), cy0 = fx.pos ? fx.pos[1] : P.feet[1];
        for (let i = 0; i < 5; i++) {
          const a = Math.PI + (i / 4) * Math.PI, d = 20 + q * 110;
          g.globalAlpha = Math.max(0, 0.85 - q); g.fillStyle = '#efebe4'; g.strokeStyle = 'rgba(17,17,17,0.6)'; g.lineWidth = L * 0.3;
          g.beginPath(); g.arc(cx0 + Math.cos(a) * d * 1.6, cy0 - 6 + Math.sin(a) * d * 0.22, 7 + 9 * q, 0, 7); g.fill(); g.stroke();
        }
        break;
      }
      case 'nervous': {
        g.strokeStyle = '#111'; g.lineWidth = L * 0.6;
        for (let i = 0; i < 3; i++) { g.beginPath(); g.arc(P.x - P.r * 1.05 - i * 8, P.y - P.r * 0.1, P.r * (0.18 + i * 0.1), -0.55, 0.55); g.stroke(); }
        break;
      }
      case 'exclaim': case 'question': {
        const s = back(clamp(q * 5, 0, 1));
        g.translate(P.x + P.r * 0.9, P.top - P.r * 0.1); g.scale(s, s);
        g.font = '700 ' + Math.round(P.r * 1.1) + 'px "Patrick Hand"'; g.textAlign = 'center';
        g.lineWidth = L * 1.2; g.strokeStyle = '#111'; g.fillStyle = fx.fx === 'exclaim' ? '#ff5a4a' : '#ffffff';
        const ch = fx.fx === 'exclaim' ? '!' : '?';
        g.strokeText(ch, 0, 0); g.fillText(ch, 0, 0);
        break;
      }
      case 'rays': {
        g.setTransform(1, 0, 0, 1, 0, 0);
        const sp = worldToScreen(cam, P.x, P.y);
        g.translate(sp[0], sp[1]); g.rotate(t * 0.15);
        g.fillStyle = fx.color || 'rgba(255,247,220,0.55)';
        for (let i = 0; i < 12; i++) { g.beginPath(); g.moveTo(0, 0); g.arc(0, 0, 1400, i * Math.PI / 6, i * Math.PI / 6 + Math.PI / 14); g.closePath(); g.fill(); }
        break;
      }
      case 'speed': {
        g.setTransform(1, 0, 0, 1, 0, 0);
        const r2 = rng(Math.floor(t * 12) + 3);
        g.strokeStyle = 'rgba(255,255,255,0.8)';
        for (let i = 0; i < 18; i++) { const y = SY + r2() * SH, x = r2() * W, l = 120 + r2() * 260; g.lineWidth = 2 + r2() * 4; g.beginPath(); g.moveTo(x, y); g.lineTo(x + l * (fx.dir || 1), y); g.stroke(); }
        break;
      }
      case 'rain': {
        g.setTransform(1, 0, 0, 1, 0, 0);
        const r2 = rng(99);
        g.strokeStyle = 'rgba(220,230,255,0.55)'; g.lineWidth = 2.5;
        for (let i = 0; i < 70; i++) { const x = (r2() * W + t * 120) % W, y = SY + ((r2() * SH + t * 1400 * (0.8 + r2() * 0.4)) % SH); g.beginPath(); g.moveTo(x, y); g.lineTo(x - 10, y + 34); g.stroke(); }
        break;
      }
    }
    g.restore();
  }

  function worldToScreen(cam, x, y) { return [(x - cam.cx) * cam.zoom + SCX + cam.sx, (y - cam.cy) * cam.zoom + SY + SCY + cam.sy]; }

  // ---------------------------------------------------------------- bubbles (screen space)
  function wrap(text, maxw) {
    const out = [];
    for (const para of String(text).split('\n')) {
      let cur = '';
      for (const w of para.split(' ')) {
        const tryS = cur ? cur + ' ' + w : w;
        if (g.measureText(tryS).width > maxw && cur) { out.push(cur); cur = w; } else cur = tryS;
      }
      out.push(cur);
    }
    return out;
  }
  function bubbleGeom(shot, b, cam) {
    const a = findActor(shot, b.who), c = CAST[b.who] || {};
    g.font = '600 ' + (b.size || 52) + 'px "Fira Sans SemiBold", "Fira Sans", sans-serif';
    const lines = wrap(b.text, b.wrap || 430);
    const lh = (b.size || 52) * 1.12;
    const tw = Math.max(...lines.map(l => g.measureText(l).width)), th = lines.length * lh;
    const ra = Math.max(tw / 2 + 68, 150), rb = Math.max(th / 2 + 46, ra * 0.5, 84);
    let hx = SCX, hy = SY + 200, hr = 40, htop = SY + 150;
    if (a) {
      const st = actorState(a, b.at), h = headOf(a, st);
      [hx, hy] = worldToScreen(cam, h.x, h.y); hr = h.r * cam.zoom; htop = worldToScreen(cam, h.x, h.topY)[1];
    }
    const pref = b.side === 'left' ? -1 : b.side === 'right' ? 1 : (hx < SCX ? 1 : -1);
    const others = (shot.say || []).filter(o => o !== b && o.at <= b.at && (o.end == null ? shot.dur : o.end) > b.at && o.__geom).map(o => o.__geom);
    const cands = [];
    for (const side of [pref, -pref]) {
      cands.push({bx: hx + side * ra * 0.5, by: htop - rb - 28, tx: hx + side * hr * 0.15, ty: htop + 6, side, kind: 'above'});
      cands.push({bx: hx + side * ra * 1.05, by: htop - rb * 0.7, tx: hx + side * hr * 0.35, ty: htop + 10, side, kind: 'above_out'});
      cands.push({bx: hx + side * (hr * 1.05 + ra * 0.92), by: hy - hr * 0.45, tx: hx + side * hr * 0.85, ty: hy - hr * 0.2, side, kind: 'beside'});
      cands.push({bx: hx + side * (hr * 0.9 + ra * 0.95), by: hy + hr * 0.35, tx: hx + side * hr * 0.9, ty: hy + hr * 0.1, side, kind: 'low'});
    }
    let best = null;
    cands.forEach((c, i) => {
      const cx = clamp(c.bx, ra + 14, W - ra - 14), cy = clamp(c.by, SY - 105 + rb, SY + SH - rb - 12);
      let cost = i * 0.6 + Math.abs(cx - c.bx) / 40 + Math.abs(cy - c.by) / 25;
      for (const o of others) { const ox = Math.max(0, Math.min(cx + ra, o.bx + o.ra) - Math.max(cx - ra, o.bx - o.ra)), oy = Math.max(0, Math.min(cy + rb, o.by + o.rb) - Math.max(cy - rb, o.by - o.rb)); cost += ox * oy / 2500;
        // never over the words of an earlier bubble (its edge may be overlapped, like the format does)
        const wx = Math.max(0, Math.min(cx + ra * 0.92, o.bx + o.tw / 2 + 10) - Math.max(cx - ra * 0.92, o.bx - o.tw / 2 - 10)), wy = Math.max(0, Math.min(cy + rb * 0.85, o.by + o.th / 2 + 8) - Math.max(cy - rb * 0.85, o.by - o.th / 2 - 8)); cost += wx * wy / 90; }
      const tEnd = titleEnd(), tx = Math.max(0, Math.min(cx + ra, tEnd) - Math.max(cx - ra, 100)), ty = Math.max(0, Math.min(cy + rb, 582) - Math.max(cy - rb, 505));
      cost += tx * ty / 60;   // keep off the series card unless there is no other place
      if (a) { const fx2 = Math.max(0, Math.min(cx + ra, hx + hr) - Math.max(cx - ra, hx - hr)), fy2 = Math.max(0, Math.min(cy + rb, hy + hr * 0.6) - Math.max(cy - rb, hy - hr * 0.7)); cost += fx2 * fy2 / 250; }
      for (const o of shot.actors || []) { if (o === a) continue; const so = actorState(o, b.at), ho = headOf(o, so), op = worldToScreen(cam, ho.x, ho.y), orr = ho.r * cam.zoom;
        const qx = Math.max(0, Math.min(cx + ra, op[0] + orr) - Math.max(cx - ra, op[0] - orr)), qy = Math.max(0, Math.min(cy + rb, op[1] + orr * 0.6) - Math.max(cy - rb, op[1] - orr * 0.7)); cost += qx * qy / 400; }
      if (!best || cost < best.cost) best = Object.assign({}, c, {bx: cx, by: cy, cost});
    });
    let bx = best.bx, by = best.by, tx = best.tx, ty = best.ty;
    if (b.pos) { bx = b.pos[0]; by = b.pos[1]; }
    if (!a && !b.pos) {   // the speaker is off screen: the bubble sits at that edge, its tail points out of frame
      const sd = b.side === 'left' ? -1 : 1;
      bx = sd > 0 ? W - ra - 18 : ra + 18; by = SY + rb + 40; tx = sd > 0 ? W + 60 : -60; ty = by + rb * 0.6;
    }
    const G = {bx, by, ra, rb, tw, th, lines, lh, tx, ty, fill: b.color || c.bubble || '#ffffff', ink: b.ink || '#111'};
    b.__geom = G;
    return G;
  }
  function drawBubble(shot, b, lt, cam) {
    const end = b.end == null ? shot.dur : b.end;
    if (lt < b.at || lt >= end) return;
    // place every bubble of the shot in order, so later ones avoid earlier ones
    for (const o of shot.say || []) { if (o === b) break; if (!o.__geom) bubbleGeom(shot, o, camAt(shot, o.at)); }
    const G = b.__geom || bubbleGeom(shot, b, camAt(shot, b.at));
    const q = clamp((lt - b.at) / 0.17, 0, 1), s = 0.45 + 0.55 * back(q);
    g.save();
    g.translate(G.bx, G.by); g.scale(s, s); g.translate(-G.bx, -G.by);
    // tail toward the speaker
    const ang = Math.atan2(G.ty - G.by, G.tx - G.bx);
    const ex = G.bx + Math.cos(ang) * G.ra * 0.86, ey = G.by + Math.sin(ang) * G.rb * 0.86;
    const dist = Math.hypot(G.tx - ex, G.ty - ey), len = clamp(dist * 0.55, 26, 58);
    const tipx = ex + Math.cos(ang) * len, tipy = ey + Math.sin(ang) * len;
    const nx = -Math.sin(ang), ny = Math.cos(ang), bw = 20;
    const tail = new Path2D();
    tail.moveTo(ex + nx * bw - Math.cos(ang) * 20, ey + ny * bw - Math.sin(ang) * 20);
    tail.quadraticCurveTo(ex + nx * bw * 0.3, ey + ny * bw * 0.3, tipx, tipy);
    tail.quadraticCurveTo(ex - nx * bw * 0.1, ey - ny * bw * 0.1, ex - nx * bw - Math.cos(ang) * 20, ey - ny * bw - Math.sin(ang) * 20);
    tail.closePath();
    const body = new Path2D();
    if (b.style === 'think') {
      const n = 11;
      for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2; body.moveTo(G.bx + Math.cos(a) * G.ra * 0.86 + G.rb * 0.34, G.by + Math.sin(a) * G.rb * 0.8); body.arc(G.bx + Math.cos(a) * G.ra * 0.86, G.by + Math.sin(a) * G.rb * 0.8, G.rb * 0.34, 0, 7); }
      body.ellipse(G.bx, G.by, G.ra * 0.92, G.rb * 0.88, 0, 0, 7);
    } else body.ellipse(G.bx, G.by, G.ra, G.rb, 0, 0, Math.PI * 2);
    g.lineJoin = 'round';
    g.strokeStyle = '#111'; g.lineWidth = 16; g.fillStyle = '#111';
    if (b.style === 'think') {
      for (let i = 0; i < 2; i++) { const u = 0.45 + i * 0.3, r = 12 - i * 4; g.beginPath(); g.arc(lerp(ex, G.tx, u), lerp(ey, G.ty, u), r, 0, 7); g.lineWidth = 6; g.fillStyle = G.fill; g.fill(); g.stroke(); }
      g.lineWidth = 16;
    } else g.stroke(tail);
    g.stroke(body);
    g.fillStyle = G.fill;
    if (b.style !== 'think') g.fill(tail);
    g.fill(body);
    g.fillStyle = G.ink; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.font = '600 ' + (b.size || 52) + 'px "Fira Sans SemiBold", "Fira Sans", sans-serif';
    G.lines.forEach((l, i) => g.fillText(l, G.bx, G.by + (i - (G.lines.length - 1) / 2) * G.lh + 2));
    g.restore();
  }

  // ---------------------------------------------------------------- the fixed text
  let TITLE_END = null;
  function titleEnd() {
    if (TITLE_END != null) return TITLE_END;
    const ser = S.series || {};
    if (ser.hide) return (TITLE_END = 0);
    g.save(); g.font = '400 58px "Patrick Hand"';
    const txt = (ser.number != null ? ser.number + '. ' : '') + (ser.word1 || '') + (ser.word2 || '');
    TITLE_END = 118 + g.measureText(txt).width + 24; g.restore();
    return TITLE_END;
  }
  function drawCard() {
    const ser = S.series || {};
    if (ser.hide) return;
    g.save();
    g.textBaseline = 'alphabetic'; g.textAlign = 'left';
    g.font = '400 58px "Patrick Hand"';
    let x = 118;
    const parts = [[(ser.number != null ? ser.number + '. ' : ''), '#ffffff'], [ser.word1 || '', '#ffffff'], [ser.word2 || '', ser.color2 || '#f3a6b8']];
    for (const [txt, col] of parts) {
      if (!txt) continue;
      g.fillStyle = col; g.strokeStyle = col; g.lineWidth = 3.2; g.lineJoin = 'round';
      g.fillText(txt, x, 560); g.strokeText(txt, x, 560);
      x += g.measureText(txt).width + (txt.endsWith(' ') ? 6 : 0);
    }
    if (S.handle) {
      g.font = '400 40px "Patrick Hand"'; g.textAlign = 'right'; g.fillStyle = '#ffffff'; g.strokeStyle = '#ffffff'; g.lineWidth = 2.2;
      g.save(); g.translate(962, 1390); g.transform(1, 0, -0.18, 1, 0, 0);
      g.fillText(S.handle, 0, 0); g.strokeText(S.handle, 0, 0);
      g.restore();
    }
    g.restore();
  }

  // ---------------------------------------------------------------- one frame
  function shotAt(t) {
    const sh = S.shots;
    for (let i = sh.length - 1; i >= 0; i--) if (t >= sh[i].t0 - 1e-6) return sh[i];
    return sh[0];
  }
  window.__shotAt = shotAt;

  window.setT = function (t) {
    t = clamp(t, 0, S.duration - 1e-4);
    window.__T = t;
    const shot = shotAt(t), lt = t - shot.t0;
    const cam = camAt(shot, lt);
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.globalAlpha = 1;
    g.fillStyle = '#000'; g.fillRect(0, 0, W, H);
    g.save();
    g.beginPath(); g.rect(0, SY, W, SH); g.clip();
    g.translate(SCX + cam.sx, SY + SCY + cam.sy); g.scale(cam.zoom, cam.zoom); g.translate(-cam.cx, -cam.cy);
    const view = {x0: cam.cx - SCX / cam.zoom, x1: cam.cx + SCX / cam.zoom, y0: cam.cy - SCY / cam.zoom, y1: cam.cy + SCY / cam.zoom};
    const L = lineW(cam.zoom);
    DL.drawRoom(g, shot.set || 'plain', view, L);
    const m = g.getTransform();
    for (const fx of shot.fx || []) { drawFx(shot, fx, lt, cam, 'back'); g.setTransform(m); }
    const plainBg = ['medium', 'close', 'xclose', 'two'].includes((shot.cam || {}).size) && !shot.keep_props;
    const props = (shot.props_all || []).filter(p => !(plainBg && p.from_set && !p.keep));
    for (const pr of props) if (!pr.front) DL.drawProp(g, pr, L, lt);
    const acts = (shot.actors || []).map(a => ({a, st: actorState(a, lt)}));
    acts.sort((p, q) => (p.a.z || 0) - (q.a.z || 0) || p.st.y - q.st.y);
    for (const {a, st} of acts) {
      if (st.flying) {
        g.save(); g.strokeStyle = 'rgba(255,255,255,0.85)'; g.lineCap = 'round';
        const h = headOf(a, st);
        for (let i = 0; i < 5; i++) { g.lineWidth = 6 / cam.zoom; g.beginPath(); const yy = h.y - 40 + i * 38; g.moveTo(st.x - st.flyDir * 60, yy); g.lineTo(st.x - st.flyDir * (220 + i * 30), yy); g.stroke(); }
        g.restore();
      }
      drawActor(a, st, cam, lt);
    }
    for (const pr of props) if (pr.front) DL.drawProp(g, pr, L, lt);
    for (const fx of shot.fx || []) { drawFx(shot, fx, lt, cam, 'front'); g.setTransform(m); }
    g.restore();
    // vignette over the strip
    g.save();
    const vg = g.createRadialGradient(SCX, SY + SCY, SH * 0.42, SCX, SY + SCY, W * 0.78);
    vg.addColorStop(0, 'rgba(40,30,25,0)'); vg.addColorStop(1, 'rgba(40,30,25,' + (S.vignette == null ? 0.18 : S.vignette) + ')');
    g.fillStyle = vg; g.fillRect(0, SY, W, SH);
    g.restore();
    for (const b of shot.say || []) drawBubble(shot, b, lt, cam);
    drawCard();
  };

  // used by plan checks: where things sit on screen at a time
  window.__probe = function (t) {
    const shot = shotAt(t), lt = t - shot.t0, cam = camAt(shot, lt);
    const out = {shot: shot.i, cam, actors: [], bubbles: []};
    for (const a of shot.actors || []) {
      const st = actorState(a, lt), h = headOf(a, st), sp = worldToScreen(cam, h.x, h.y);
      out.actors.push({who: a.who, head: sp, r: h.r * cam.zoom, alpha: st.alpha});
    }
    for (const b of shot.say || []) {
      const end = b.end == null ? shot.dur : b.end;
      if (lt >= b.at && lt < end) { const G = bubbleGeom(shot, b, cam); out.bubbles.push({who: b.who, x: G.bx, y: G.by, ra: G.ra, rb: G.rb}); }
    }
    return out;
  };
})();
