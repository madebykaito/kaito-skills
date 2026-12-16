// engine.js: draws one frame of a mindset-race Short at time t from window.STORY (written by plan.py).
// Layout: a question title on top, 3 to 5 stacked lanes (one stick figure each), an empty band at the bottom
// where the phone's buttons sit. window.setT(t) draws the frame.
(function () {
  "use strict";
  var S = window.STORY, F = window.FIG, K = window.SETS;
  var W = S.format.w, H = S.format.h;
  var cv = document.getElementById("c");
  cv.width = W; cv.height = H;
  var ctx = cv.getContext("2d");
  var RED = "#d0303f", ACC = S.accent || "#d8a95b";
  var hasLS = ctx.letterSpacing !== undefined;

  // ------------------------------------------------------------------ layout
  var LAY = S.layout;
  var lanes = S.lanes.map(function (ln, i) {
    var r = { x: LAY.x, y: LAY.top + i * (LAY.lane_h + LAY.gap), w: LAY.w, h: LAY.lane_h };
    var oc = document.createElement("canvas"); oc.width = r.w; oc.height = r.h;
    var acts = ln.events.filter(function (e) { return e["do"]; });
    return { d: ln, i: i, r: r, oc: oc, octx: oc.getContext("2d"), acts: acts, seed: ln.seed || (i * 17 + 5), labelRight: 260 };
  });

  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
  function ease(k) { k = clamp(k, 0, 1); return k * k * (3 - 2 * k); }
  function ramp(t, t0, d) { return d <= 0 ? (t >= t0 ? 1 : 0) : clamp((t - t0) / d, 0, 1); }
  function font(px, wt) { return (wt || 600) + " " + px + "px Oswald"; }
  function spacing(px) { if (hasLS) ctx.letterSpacing = px + "px"; }

  // ------------------------------------------------------------------ course geometry (lane px at zoom 1)
  var LW = LAY.w, LH = LAY.lane_h, GY = Math.round(LH * S.set.ground_y);
  var COURSE = S.set.length * LW, X0 = S.set.start * LW, X1 = COURSE - S.set.end * LW;
  function X(f) { return X0 + f * (X1 - X0); }
  var FH = Math.round(LH * S.figure_size);

  // ------------------------------------------------------------------ lane state at time t (replays the events)
  function actionAt(L, t) {
    var a = null, prev = null;
    for (var i = 0; i < L.acts.length; i++) { if (L.acts[i].t <= t) { prev = a; a = L.acts[i]; } else break; }
    return { a: a, prev: prev };
  }
  function nextActT(L, e) {
    var k = L.acts.indexOf(e);
    return k >= 0 && k + 1 < L.acts.length ? L.acts[k + 1].t : S.duration + 10;
  }
  // x (course fraction) and y (figure heights above ground, for free poses) at time t
  function posAt(L, t) {
    var x = L.d.start != null ? L.d.start : 0, y = 0, face = 1, moving = false, dist = 0;
    for (var i = 0; i < L.acts.length; i++) {
      var e = L.acts[i];
      if (e.t > t) break;
      if (e.at != null) x = e.at;
      var end = nextActT(L, e), dur = e.dur != null ? e.dur : Math.max(0.01, end - e.t);
      var k = ramp(t, e.t, dur);
      if (e.to != null) {
        var x0 = x; x = x0 + (e.to - x0) * k;
        if (e.to < x0) face = -1; else if (e.to > x0) face = 1;
        if (t < e.t + dur && t >= e.t) { moving = true; dist = Math.abs(x - x0); }
      }
      if (e.y != null) { var y0 = y; y = y0 + (e.y - y0) * (e["do"] === "fall_through" ? k * k : ease(k)); }
      if (e.face) face = e.face === "left" ? -1 : 1;
    }
    return { x: x, y: y, face: face, moving: moving, dist: dist };
  }

  function laneState(L, t) {
    var st = { grey: 0, dim: 0, glow: 0, glowT: -9, name: L.d.name, rank: null, rankT: 0, held: L.d.held || "none", hat: L.d.hat || "none",
               block: false, blockT: -9, evolve: null, says: [], fx: [], holes: [], drops: [], props: {}, zoom: 1, zoomT: 0, zoom0: 1, zoomD: 0.6,
               shake: null, tint: null };
    var greyOn = null, dimOn = null, glowOn = null;
    L.d.events.forEach(function (e) {
      if (e.t > t) return;
      if (e.grey != null) greyOn = e.grey ? { t: e.t, v: e.grey === true ? 1 : e.grey } : null;
      if (e.dim != null) dimOn = e.dim ? { t: e.t, v: e.dim === true ? 0.62 : e.dim } : null;
      if (e.glow != null) { glowOn = e.glow ? e.t : null; }
      if (e.evolve) st.evolve = { t: e.t, name: e.evolve };
      if (e.rank) { st.rank = e.rank; st.rankT = e.t; }
      if (e.held != null) st.held = e.held;
      if (e.hat != null) st.hat = e.hat;
      if (e.block != null) { st.block = e.block; st.blockT = e.t; }
      if (e.say) st.says.push(e);
      if (e.fx) st.fx.push(e);
      if (e.hole != null) st.holes.push(e);
      if (e.drop) st.drops.push(e);
      if (e.prop) { var p = st.props[e.prop] || (st.props[e.prop] = []); p.push(e); }
      if (e.zoom != null) { st.zoom0 = st.zoom; st.zoom = e.zoom; st.zoomT = e.t; st.zoomD = e.dur || 0.6; }
      if (e.shake) st.shake = e;
      if (e.tint != null) st.tint = e.tint;
    });
    if (greyOn != null) st.grey = ease((t - greyOn.t) / 0.8) * greyOn.v;
    if (dimOn) st.dim = ease((t - dimOn.t) / 0.8) * dimOn.v;
    if (glowOn != null) { st.glow = ease((t - glowOn) / 0.3); st.glowT = glowOn; }
    if (st.evolve) { st.name = t >= st.evolve.t + 0.55 ? st.evolve.name : st.name; if (t >= st.evolve.t + 0.55) { st.glow = Math.max(st.glow, 1); st.tint = st.tint || "red"; } }
    st.z = st.zoom0 + (st.zoom - st.zoom0) * ease((t - st.zoomT) / st.zoomD);
    return st;
  }

  // ------------------------------------------------------------------ pose at time t
  function poseAt(L, t, pos) {
    var aa = actionAt(L, t), e = aa.a;
    function eval1(ev, tt, p) {
      var name = ev ? ev["do"] : "idle", A = F.ACT[name] || F.ACT.idle, lt = ev ? tt - ev.t : tt, ph;
      if (A.once) ph = clamp(lt / A.once, 0, 1);
      else if (A.stride && p && p.moving) ph = (p.dist * (X1 - X0)) / (FH * A.stride) + (ev ? ev.t * 0.37 : 0);
      else ph = lt / (A.period || 1);
      if (!A.once) ph = ph - Math.floor(ph);
      var pose = A.f(ph, lt);
      pose.anchor = A.anchor || "feet"; pose.name = name; pose.ph = ph; pose.lt = lt;
      return pose;
    }
    var cur = eval1(e, t, pos);
    var blend = 0.22;
    if (e && t - e.t < blend) {
      var pp = posAt(L, e.t - 0.0001), prev = eval1(aa.prev, e.t - 0.0001, pp);
      var k = ease((t - e.t) / blend), m = F.mix(prev, cur, k);
      m.anchor = cur.anchor; m.name = cur.name; m.ph = cur.ph; m.lt = cur.lt; m.prevAnchor = prev.anchor; m.k = k;
      m.toolAng = cur.toolAng;
      return m;
    }
    return cur;
  }

  // ------------------------------------------------------------------ the figure
  var ITEMS = {
    pickaxe: function (c, hx, hy, ang, s, col) {
      var dx = Math.sin(ang), dy = Math.cos(ang), L1 = s * 0.30;
      var ex = hx + dx * L1, ey = hy + dy * L1;
      c.strokeStyle = "#9a7a52"; c.lineWidth = s * 0.028; c.beginPath(); c.moveTo(hx - dx * s * 0.05, hy - dy * s * 0.05); c.lineTo(ex, ey); c.stroke();
      c.strokeStyle = "#c8ccd4"; c.lineWidth = s * 0.03; c.beginPath();
      var px = -dy, py = dx;
      c.moveTo(ex - px * s * 0.13 - dx * s * 0.04, ey - py * s * 0.13 - dy * s * 0.04);
      c.quadraticCurveTo(ex + dx * s * 0.03, ey + dy * s * 0.03, ex + px * s * 0.13 - dx * s * 0.04, ey + py * s * 0.13 - dy * s * 0.04); c.stroke();
      return [ex + px * s * 0.13, ey + py * s * 0.13];
    },
    pole: function (c, hx, hy, ang, s) {
      var dx = Math.sin(ang), dy = Math.cos(ang);
      c.strokeStyle = "#b08a5a"; c.lineWidth = s * 0.022; c.beginPath(); c.moveTo(hx - dx * s * 0.12, hy - dy * s * 0.12); c.lineTo(hx + dx * s * 0.62, hy + dy * s * 0.62); c.stroke();
      return [hx + dx * s * 0.62, hy + dy * s * 0.62];
    },
    torch: function (c, hx, hy, ang, s, col, t) {
      c.strokeStyle = "#7a5a3a"; c.lineWidth = s * 0.03; c.beginPath(); c.moveTo(hx, hy + s * 0.05); c.lineTo(hx, hy - s * 0.16); c.stroke();
      K.glow(c, hx, hy - s * 0.22, s * 0.7, "#ffa040", 0.28); K.flames(c, hx, hy - s * 0.16, s * 0.12, t, 2); return [hx, hy - s * 0.2];
    },
    lantern: function (c, hx, hy, ang, s, col, t) {
      K.glow(c, hx, hy + s * 0.08, s * 0.8, "#ffc060", 0.3);
      c.strokeStyle = "#555"; c.lineWidth = 2; c.beginPath(); c.moveTo(hx, hy); c.lineTo(hx, hy + s * 0.04); c.stroke();
      c.fillStyle = "#ffd690"; c.fillRect(hx - s * 0.03, hy + s * 0.04, s * 0.06, s * 0.08); return [hx, hy];
    },
    hammer: function (c, hx, hy, ang, s) {
      var dx = Math.sin(ang), dy = Math.cos(ang), ex = hx + dx * s * 0.26, ey = hy + dy * s * 0.26;
      c.strokeStyle = "#9a7a52"; c.lineWidth = s * 0.026; c.beginPath(); c.moveTo(hx, hy); c.lineTo(ex, ey); c.stroke();
      c.strokeStyle = "#9aa0a8"; c.lineWidth = s * 0.07; c.beginPath(); c.moveTo(ex - dy * s * 0.06, ey + dx * s * 0.06); c.lineTo(ex + dy * s * 0.06, ey - dx * s * 0.06); c.stroke(); return [ex, ey];
    },
    shovel: function (c, hx, hy, ang, s) {
      var dx = Math.sin(ang), dy = Math.cos(ang), ex = hx + dx * s * 0.42, ey = hy + dy * s * 0.42;
      c.strokeStyle = "#9a7a52"; c.lineWidth = s * 0.024; c.beginPath(); c.moveTo(hx - dx * s * 0.08, hy - dy * s * 0.08); c.lineTo(ex, ey); c.stroke();
      c.fillStyle = "#9aa0a8"; c.beginPath(); c.ellipse(ex + dx * s * 0.05, ey + dy * s * 0.05, s * 0.05, s * 0.08, -ang, 0, 7); c.fill(); return [ex, ey];
    },
    phone: function (c, hx, hy, ang, s) { c.fillStyle = "#222"; c.fillRect(hx - s * 0.025, hy - s * 0.07, s * 0.05, s * 0.09); c.fillStyle = "rgba(140,190,255,0.8)"; c.fillRect(hx - s * 0.018, hy - s * 0.062, s * 0.036, s * 0.07); return [hx, hy]; },
    none: function () { return null; }
  };

  function limb(c, a, b, cc) { c.moveTo(a[0], a[1]); c.lineTo(b[0], b[1]); c.lineTo(cc[0], cc[1]); }

  // draws the figure with its hips at (x, y) in the current transform. Returns head and tool-tip positions.
  function drawFigure(c, pose, x, y, face, opt) {
    var J = F.joints(pose, FH), lw = FH * 0.048;
    var dy;
    if (pose.anchor === "free") dy = y;
    else if (pose.anchor === "hands") dy = opt.handsY - J.ha[1];
    else dy = F.plant(J, FH, pose.lift) + y;
    if (pose.prevAnchor && pose.prevAnchor !== pose.anchor && pose.k < 1) {
      var pdy = pose.prevAnchor === "free" ? y : pose.prevAnchor === "hands" ? opt.handsY - J.ha[1] : F.plant(J, FH, pose.lift) + y;
      dy = pdy + (dy - pdy) * pose.k;
    }
    function T(p) { return [x + p[0] * face, dy + p[1]]; }
    var P = {}; for (var k in J) if (J[k] && J[k].length === 2) P[k] = T(J[k]);
    var col = opt.color, far = opt.far;
    c.lineCap = "round"; c.lineJoin = "round";
    function body(stroke, extra, alpha) {
      c.globalAlpha = alpha == null ? 1 : alpha;
      c.strokeStyle = stroke === "far" ? far : stroke; c.lineWidth = lw + (extra || 0);
      c.beginPath(); limb(c, P.sh, P.eb, P.hb); limb(c, P.hip, P.kb, P.fb); c.stroke();
      c.strokeStyle = stroke === "far" ? col : stroke;
      c.beginPath(); c.moveTo(P.hip[0], P.hip[1]); c.lineTo(P.sh[0], P.sh[1]); c.lineTo(P.nk[0], P.nk[1]);
      limb(c, P.hip, P.ka, P.fa); limb(c, P.sh, P.ea, P.ha); c.stroke();
      c.fillStyle = stroke === "far" ? col : stroke; c.beginPath(); c.arc(P.hd[0], P.hd[1], J.hr + (extra || 0) / 2, 0, 7); c.fill();
      c.globalAlpha = 1;
    }
    // red electric aura
    if (opt.glow > 0) {
      c.save(); c.shadowColor = "rgba(255,40,60,0.95)"; c.shadowBlur = 22; body("rgba(230,40,60," + (0.85 * opt.glow) + ")", lw * 0.9); c.restore();
      var tk = Math.floor(opt.t * 14);
      c.strokeStyle = "rgba(255,90,100," + (0.9 * opt.glow) + ")"; c.lineWidth = 2; c.beginPath();
      for (var s = 0; s < 7; s++) {
        var pts = [P.hd, P.sh, P.ha, P.hb, P.fa, P.fb, P.ka][s], ox = (K.rnd(tk, s) - 0.5) * FH * 0.25, oy = (K.rnd(tk, s + 9) - 0.5) * FH * 0.25;
        c.moveTo(pts[0] + ox, pts[1] + oy); c.lineTo(pts[0] + ox + (K.rnd(tk, s + 20) - 0.5) * 22, pts[1] + oy - 10); c.lineTo(pts[0] + ox + (K.rnd(tk, s + 30) - 0.5) * 22, pts[1] + oy - 22);
      }
      c.stroke();
    }
    c.save(); c.shadowColor = opt.shadow; c.shadowBlur = opt.blur;
    body("far", 0, opt.alpha); c.restore();
    // held item in the near hand
    var tip = null;
    if (opt.held && ITEMS[opt.held]) {
      var ang;
      if (opt.held === "pole") ang = (pose.toolAng != null ? pose.toolAng : 22) * Math.PI / 180;
      else if (opt.held === "pickaxe" || opt.held === "hammer" || opt.held === "shovel") ang = J.farmA * Math.PI / 180 + Math.PI * 0.08;
      else ang = J.farmA * Math.PI / 180;
      c.save(); if (face < 0) { c.translate(P.ha[0], 0); c.scale(-1, 1); c.translate(-P.ha[0], 0); }
      tip = ITEMS[opt.held](c, P.ha[0], P.ha[1], ang, FH, col, opt.t);
      if (tip && face < 0) tip = [2 * P.ha[0] - tip[0], tip[1]];
      c.restore();
    }
    // hats
    var hx = P.hd[0], hy = P.hd[1], hr = J.hr;
    if (opt.hat === "helmet") {
      c.fillStyle = "#e8d6a0"; c.beginPath(); c.arc(hx, hy - hr * 0.15, hr * 1.08, Math.PI, 0); c.fill(); c.fillRect(hx - hr * 1.25, hy - hr * 0.2, hr * 2.5, hr * 0.22);
      c.fillStyle = "#fff6c8"; c.beginPath(); c.arc(hx + hr * 0.9 * face, hy - hr * 0.55, hr * 0.28, 0, 7); c.fill();
    } else if (opt.hat === "beanie") {
      c.fillStyle = opt.hatColor || "#b8323e"; c.beginPath(); c.arc(hx, hy - hr * 0.1, hr * 1.06, Math.PI * 1.05, Math.PI * 1.95); c.fill();
      c.fillRect(hx - hr * 1.08, hy - hr * 0.38, hr * 2.16, hr * 0.36);
      c.fillStyle = "#e8e8e8"; c.beginPath(); c.arc(hx, hy - hr * 1.2, hr * 0.3, 0, 7); c.fill();
    } else if (opt.hat === "cap") {
      c.fillStyle = opt.hatColor || "#333a48"; c.beginPath(); c.arc(hx, hy - hr * 0.2, hr * 1.02, Math.PI, 0); c.fill(); c.fillRect(hx, hy - hr * 0.32, hr * 1.5 * face, hr * 0.2);
    } else if (opt.hat === "headband") {
      c.fillStyle = opt.hatColor || RED; c.fillRect(hx - hr * 1.05, hy - hr * 0.55, hr * 2.1, hr * 0.32);
      c.strokeStyle = opt.hatColor || RED; c.lineWidth = 3; c.beginPath(); c.moveTo(hx - hr * face, hy - hr * 0.4); c.lineTo(hx - hr * 1.9 * face, hy - hr * 0.1 + Math.sin(opt.t * 12) * 4); c.stroke();
    }
    var lo = Math.max(P.fa[1], P.fb[1], P.hd[1] + hr), hi = P.hd[1] - hr;
    var xs = [P.fa[0], P.fb[0], P.ha[0], P.hb[0], P.hd[0] - hr, P.hd[0] + hr, P.ka[0], P.kb[0]];
    return { head: P.hd, hr: hr, tip: tip, hand: P.ha, low: lo, high: hi, left: Math.min.apply(null, xs), right: Math.max.apply(null, xs), feet: [P.fa, P.fb] };
  }

  // ------------------------------------------------------------------ effects
  function particles(c, n, seed, x, y, age, spd, grav, size, col, life) {
    if (age < 0 || age > life) return;
    var a = 1 - age / life;
    for (var i = 0; i < n; i++) {
      var ang = -Math.PI / 2 + (K.rnd(seed, i) - 0.5) * Math.PI * 1.3, v = spd * (0.5 + K.rnd(seed, i + 50));
      var px = x + Math.cos(ang) * v * age, py = y + Math.sin(ang) * v * age + 0.5 * grav * age * age;
      c.fillStyle = col.replace("A", (a * (0.6 + 0.4 * K.rnd(seed, i + 9))).toFixed(3));
      var s = size * (0.6 + K.rnd(seed, i + 3));
      c.fillRect(px - s / 2, py - s / 2, s, s);
    }
  }
  function star(c, x, y, r, col) {
    c.fillStyle = col; c.beginPath();
    for (var i = 0; i < 10; i++) { var a = i / 10 * Math.PI * 2 - Math.PI / 2, rr = i % 2 ? r * 0.45 : r; c.lineTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr); }
    c.closePath(); c.fill();
  }
  function crackPath(seed, x, size) {
    var lines = [], n = 2;
    for (var s = -1; s <= 1; s += 2) {
      var px = x, py = -8, len = size * (0.7 + 0.4 * K.rnd(seed, s + 3));
      var main = [[px, py]];
      for (var k = 1; k <= 9; k++) { px = x + s * len * k / 9; py = -12 + 22 * K.rnd(seed, k * 3 + s + 10); main.push([px, py]); if (K.rnd(seed, k + 40 + s) < 0.45) lines.push({ pts: [[px, py], [px + s * 16, py + 14 * (K.rnd(seed, k + 70) - 0.3)], [px + s * 30, py + 24 * K.rnd(seed, k + 90)]], at: k / 9 }); }
      lines.push({ pts: main, at: 0, main: true });
    }
    lines.push({ pts: [[x, -10], [x + 6, 6], [x - 4, 18], [x + 5, 34]], at: 0.1 });
    return lines;
  }
  function drawFx(c, e, t, L, fig, front) {
    var age = t - e.t, x = e.fxX, kind = e.fx, s = e.size || 1;
    if (kind === "crack" && !front) {
      var g = ease(age / (e.dur || 0.6)), ls = crackPath(L.seed * 13 + Math.round(e.t * 10), x, 150 * s);
      c.save(); if (e.fxY) { c.translate(x, e.fxY); c.rotate(Math.PI / 2); c.translate(-x, 0); } c.shadowColor = "rgba(220,240,255,0.9)"; c.shadowBlur = 8; c.strokeStyle = "rgba(240,250,255,0.95)"; c.lineCap = "round";
      ls.forEach(function (ln) {
        var k = clamp((g - ln.at) / (1 - ln.at + 0.001), 0, 1); if (k <= 0) return;
        c.lineWidth = ln.main ? 3 : 2; c.beginPath();
        var n = ln.pts.length - 1, upto = k * n;
        for (var i = 0; i <= Math.floor(upto); i++) { if (i) c.lineTo(ln.pts[i][0], ln.pts[i][1]); else c.moveTo(ln.pts[i][0], ln.pts[i][1]); }
        if (Math.floor(upto) < n) { var j = Math.floor(upto), f = upto - j; c.lineTo(ln.pts[j][0] + (ln.pts[j + 1][0] - ln.pts[j][0]) * f, ln.pts[j][1] + (ln.pts[j + 1][1] - ln.pts[j][1]) * f); }
        c.stroke();
      });
      c.restore();
      particles(c, 10, 77 + Math.round(e.t * 10), x, -6, age, 160, 600, 5, "rgba(220,240,255,A)", 0.6);
    } else if (kind === "splash" && front) {
      particles(c, 26, 31 + Math.round(e.t * 10), x, -2, age, 420 * s, 1300, 7, "rgba(190,225,245,A)", 1.0);
      if (age < 1.2) { c.strokeStyle = "rgba(210,235,250," + (1 - age / 1.2) + ")"; c.lineWidth = 3; c.beginPath(); c.ellipse(x, 2, 30 + age * 140, 6 + age * 10, 0, Math.PI, 0); c.stroke(); }
    } else if ((kind === "poof" || kind === "shatter") && front) {
      if (age < 0.9) {
        for (var i = 0; i < 8; i++) {
          var a = i / 8 * Math.PI * 2, r = (20 + age * 120) * s, cy = (e.fxY || -FH * 0.45);
          c.fillStyle = "rgba(215,215,225," + (0.75 * (1 - age / 0.9)) + ")"; c.beginPath(); c.arc(x + Math.cos(a) * r * 0.9, cy + Math.sin(a) * r * 0.5, (26 + age * 30) * s, 0, 7); c.fill();
        }
      }
      if (kind === "shatter") {
        for (var q = 0; q < 14; q++) {
          if (age > 1) break;
          var an = K.rnd(e.t * 10 | 0, q) * Math.PI * 2, v = 260 + 200 * K.rnd(q, 3), px = x + Math.cos(an) * v * age, py = -FH * 0.5 + Math.sin(an) * v * age + 700 * age * age;
          c.fillStyle = "rgba(200,232,250," + (1 - age) + ")"; c.beginPath(); c.moveTo(px, py); c.lineTo(px + 12, py + 4); c.lineTo(px + 3, py + 14); c.fill();
        }
      }
    } else if (kind === "bubbles" && front) {
      var bd = e.dur || 2.5;
      if (age < bd) for (var bb = 0; bb < 7; bb++) {
        var q4 = ((age * 1.3 + K.rnd(bb, 7)) % 1), bx2 = x + (K.rnd(bb, 3) - 0.5) * 90 * s + Math.sin(age * 4 + bb) * 4;
        c.strokeStyle = "rgba(215,240,255," + (0.95 * (1 - q4 * 0.7) * Math.min(1, (bd - age) / 0.4)) + ")"; c.lineWidth = 3;
        c.beginPath(); c.arc(bx2, 4 - q4 * 46, 6 + 7 * K.rnd(bb, 5) + q4 * 4, 0, 7); c.stroke();
      }
    } else if (kind === "dust" && front) {
      particles(c, 14, 5 + Math.round(e.t * 10), x, -4, age, 120, 120, 6, "rgba(200,190,175,A)", 0.8);
    } else if (kind === "chips" && front) {
      particles(c, 12, 9 + Math.round(e.t * 10), x, e.fxY || -70, age, 280, 900, 5, "rgba(170,150,130,A)", 0.6);
    } else if (kind === "sparks" && front) {
      particles(c, 16, 15 + Math.round(e.t * 10), x, e.fxY || -60, age, 380, 700, 4, "rgba(255,200,90,A)", 0.5);
    } else if (kind === "impact" && front) {
      if (age < 0.3) { c.save(); c.globalAlpha = 1 - age / 0.3; star(c, x, e.fxY || -FH * 0.6, (30 + age * 200) * s, "#fff4c8"); c.restore(); }
    } else if (kind === "flash" && front) {
      var cy2 = e.fxY || -FH * 0.6;
      var lv = age < 0.15 ? age / 0.15 : Math.max(0.35, 1 - (age - 0.15) / 1.2);
      K.glow(c, x, cy2, 340 * s, "#ffffff", 0.75 * lv);
      K.glow(c, x, cy2, 120 * s, e.color || "#fff2c0", 0.9 * lv);
      c.save(); c.globalAlpha = 0.85 * lv; var gr = c.createLinearGradient(x - 520, 0, x + 520, 0);
      gr.addColorStop(0, "rgba(200,230,255,0)"); gr.addColorStop(0.5, "rgba(235,245,255,0.95)"); gr.addColorStop(1, "rgba(200,230,255,0)");
      c.fillStyle = gr; c.fillRect(x - 520, cy2 - 2.5, 1040, 5); c.restore();
      for (var rr = 0; rr < 8; rr++) {
        var ra = rr / 8 * Math.PI * 2 + t * 0.6; c.strokeStyle = "rgba(255,248,220," + (0.22 * lv) + ")"; c.lineWidth = 10; c.beginPath();
        c.moveTo(x + Math.cos(ra) * 40, cy2 + Math.sin(ra) * 40); c.lineTo(x + Math.cos(ra) * 260 * s, cy2 + Math.sin(ra) * 260 * s); c.stroke();
      }
    } else if (kind === "rays" && !front) {
      var cy3 = e.fxY || -FH * 0.6, lv2 = ease(age / 0.6);
      var rg = c.createRadialGradient(x, cy3, 10, x, cy3, 430);
      rg.addColorStop(0, "rgba(255,236,170," + (0.30 * lv2) + ")"); rg.addColorStop(1, "rgba(255,236,170,0)");
      c.fillStyle = rg;
      for (var r2 = 0; r2 < 10; r2++) {
        var a2 = r2 / 10 * Math.PI * 2 + t * 0.35; c.beginPath();
        c.moveTo(x, cy3); c.lineTo(x + Math.cos(a2 - 0.07) * 430, cy3 + Math.sin(a2 - 0.07) * 430); c.lineTo(x + Math.cos(a2 + 0.07) * 430, cy3 + Math.sin(a2 + 0.07) * 430); c.fill();
      }
      K.glow(c, x, cy3, 240, "#ffe7a0", 0.30 * lv2);
    }
    // attached to the figure's head
    if (fig && front) {
      var hx = fig.head[0], hy = fig.head[1] - fig.hr;
      var dur = e.dur || 1.5;
      if (kind === "stars" && age < dur) for (var j = 0; j < 3; j++) { var aa = t * 5 + j * 2.1; star(c, hx + Math.cos(aa) * fig.hr * 1.8, hy - 10 + Math.sin(aa) * fig.hr * 0.5, 9, "#ffd84a"); }
      if (kind === "sweat" && age < dur) for (var j2 = 0; j2 < 4; j2++) { var q2 = ((t * 1.8 + j2 * 0.25) % 1); c.fillStyle = "rgba(160,210,255," + (1 - q2) + ")"; c.beginPath(); c.arc(hx + (j2 % 2 ? 1 : -1) * (fig.hr + q2 * 40), hy + fig.hr * 0.6 - Math.sin(q2 * Math.PI) * 30 + q2 * 30, 4.5, 0, 7); c.fill(); }
      if (kind === "zzz" && age < dur) { c.fillStyle = "rgba(230,230,240,0.85)"; c.font = font(26, 600); for (var z = 0; z < 3; z++) { var q3 = ((t * 0.7 + z / 3) % 1); c.globalAlpha = 1 - q3; c.fillText("z", hx + 20 + q3 * 30, hy - q3 * 60); } c.globalAlpha = 1; }
      if (kind === "exclaim" && age < (e.dur || 0.8)) { var pop = Math.min(1, age / 0.12); c.fillStyle = "#ffffff"; c.font = font(Math.round(44 * pop), 700); c.textAlign = "center"; c.fillText("!", hx + 26, hy - 18); }
      if (kind === "question" && age < (e.dur || 1.2)) { c.fillStyle = "#ffffff"; c.font = font(40, 700); c.textAlign = "center"; c.fillText("?", hx + 26, hy - 18); }
    }
  }

  // ------------------------------------------------------------------ text
  // "*word*" = red, "^word^" = the accent colour
  function runs(text) {
    var out = [], re = /(\*[^*]+\*|\^[^^]+\^)/g, last = 0, m;
    while ((m = re.exec(text))) {
      if (m.index > last) out.push({ s: text.slice(last, m.index), c: null });
      out.push({ s: m[0].slice(1, -1), c: m[0][0] === "*" ? "red" : "acc" });
      last = m.index + m[0].length;
    }
    if (last < text.length) out.push({ s: text.slice(last), c: null });
    return out;
  }
  function plainLen(text) { return runs(text).reduce(function (n, r) { return n + r.s.length; }, 0); }
  // draws runs centred at (x, y); shows only the first `count` characters
  function drawRuns(c, rs, x, y, px, wt, spc, base, count, glowOn, acc) {
    c.font = font(px, wt); if (hasLS) c.letterSpacing = spc + "px";
    var widths = rs.map(function (r) { return c.measureText(r.s).width; }), total = widths.reduce(function (a, b) { return a + b; }, 0);
    var cx = x - total / 2, left = count == null ? 1e9 : count;
    c.textAlign = "left"; c.textBaseline = "alphabetic";
    rs.forEach(function (r, i) {
      if (left <= 0) return;
      var s = r.s.slice(0, Math.max(0, left)); left -= r.s.length;
      var col = r.c === "red" ? RED : r.c === "acc" ? (acc || ACC) : base;
      c.save();
      if (glowOn) { c.shadowColor = r.c ? col : "rgba(255,255,255,0.35)"; c.shadowBlur = r.c ? 18 : 12; }
      c.fillStyle = col; c.fillText(s, cx, y); c.restore();
      cx += widths[i];
    });
    if (hasLS) c.letterSpacing = "0px";
    return total;
  }
  function fitPx(c, rs, maxW, px, wt, spc) {
    for (var p = px; p > 20; p -= 2) {
      c.font = font(p, wt); if (hasLS) c.letterSpacing = (spc * p / px) + "px";
      var w = rs.reduce(function (a, r) { return a + c.measureText(r.s).width; }, 0);
      if (w <= maxW) { if (hasLS) c.letterSpacing = "0px"; return p; }
    }
    if (hasLS) c.letterSpacing = "0px";
    return 20;
  }

  function drawTitle(t) {
    var T = S.title_style;
    function one(text, alpha, scale, acc) {
      if (alpha <= 0) return;
      ctx.save(); ctx.globalAlpha = alpha;
      var lines = text.split("|");
      var px0 = lines.length > 1 ? T.px2 : T.px1;
      var sizes = lines.map(function (ln) { return fitPx(ctx, runs(ln), W - 110, Math.round(px0 * scale), T.weight, T.spacing * scale); });
      var px = Math.min.apply(null, sizes);
      var y = lines.length > 1 ? T.y - px * 0.55 : T.y + px * 0.36;
      lines.forEach(function (ln, i) { drawRuns(ctx, runs(ln), W / 2, y + i * px * 1.12, px, T.weight, T.spacing * px / px0 * scale, "#dedede", null, true, acc); });
      ctx.restore();
    }
    var e0 = S.end_at, a = ramp(t, S.title_in, 0.45), b = e0 != null ? ramp(t, e0, 0.45) : 0;
    one(S.title, a * (1 - b), 1);
    if (S.end_title && b > 0) one(S.end_title, b, 1.06, S.end_accent);
    // subtitle (a "DAY 30" line under the title), if the story uses one
    var sub = null; (S.events || []).forEach(function (e) { if (e.subtitle != null && e.t <= t) sub = e; });
    if (sub && sub.subtitle && (e0 == null || t < e0)) {
      ctx.save(); ctx.globalAlpha = ramp(t, sub.t, 0.25);
      drawRuns(ctx, runs(sub.subtitle), W / 2, T.y + 92, 40, 600, 5, "#bdbdbd", null, false); ctx.restore();
    }
  }

  // ------------------------------------------------------------------ one lane
  function rr(c, x, y, w, h, r) { c.beginPath(); c.moveTo(x + r, y); c.arcTo(x + w, y, x + w, y + h, r); c.arcTo(x + w, y + h, x, y + h, r); c.arcTo(x, y + h, x, y, r); c.arcTo(x, y, x + w, y, r); c.closePath(); }

  function figX(L, t) { return X(posAt(L, t).x); }

  function drawLane(L, t) {
    var c = L.octx, r = L.r, st = laneState(L, t), pos = posAt(L, t), pose = poseAt(L, t, pos);
    var z = st.z, VW = LW / z;
    var fx = X(pos.x);
    var camX = 0;
    if (S.set.camera !== "fixed") {
      var acc = 0, n = 0;
      for (var k = 0; k < 8; k++) { acc += figX(L, Math.max(0, t - k * 0.09)); n++; }
      camX = clamp(acc / n - VW * S.set.follow, 0, Math.max(0, COURSE - VW));
    } else camX = clamp((fx - VW / 2) * (z > 1.001 ? 1 : 0), 0, Math.max(0, COURSE - VW));
    var lc = { w: LW, h: LH, gy: GY, camX: camX, z: z, t: t, seed: L.seed, set: S.set, accent: ACC, X: X, below: LH, x0: camX - 40, x1: camX + VW + 40,
               holes: st.holes.map(function (e) { return { x: X(e.hole === true ? posAt(L, e.t).x : e.hole), w: (e.w || 150) * ease((t - e.t) / 0.2), age: t - e.t }; }) };
    c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, LW, LH);
    // shake
    var shx = 0, shy = 0;
    if (st.shake && t - st.shake.t < (st.shake.dur || 0.5)) { var amp = (st.shake.amp || 7) * (1 - (t - st.shake.t) / (st.shake.dur || 0.5)); shx = (K.rnd(Math.floor(t * 40), 1) - 0.5) * 2 * amp; shy = (K.rnd(Math.floor(t * 40), 2) - 0.5) * 2 * amp; }
    c.save(); c.translate(shx, shy);
    (K.BACK[S.set.backdrop] || K.BACK.void)(c, lc);
    c.save(); c.translate(0, GY); c.scale(z, z); c.translate(-camX, 0);
    // props: set props + this lane's props, with their events
    var props = (S.set.props || []).concat(L.d.props || []);
    props.forEach(function (p0) {
      var p = {}; for (var kk in p0) p[kk] = p0[kk];
      var evs = p.id ? st.props[p.id] : null, xf = p.x;
      p.openK = p0.open ? 1 : 0; p.breakK = 0; p.hits = 0;
      if (evs) evs.forEach(function (e) {
        if (e.to != null) { var k2 = ease((t - e.t) / (e.dur || 1)); xf = xf + (e.to - xf) * k2; }
        if (e.open) p.openK = ease((t - e.t) / 0.6);
        if (e.hit) p.hits += 1;
        if (e["break"]) { p.breakK = clamp((t - e.t) / 0.9, 0, 1); p.breakT = t - e.t; }
        if (e.hide) p.hidden = true; if (e.show) p.hidden = false;
      });
      if (p.hidden || p.front) return;
      p.x = X(xf); if (p.x2 != null) p.x2 = X(p.x2);
      if (K.PROP[p.type]) K.PROP[p.type](c, p, lc);
    });
    (K.GROUND[S.set.ground] || K.GROUND.none)(c, lc);
    st.fx.forEach(function (e) { e.fxX = X(e.x != null ? e.x : posAt(L, e.t).x); if (e.h != null) e.fxY = -e.h * FH; drawFx(c, e, t, L, null, false); });
    if (S.set.ground === "ice" || S.set.ground === "water") K.HOLES(c, lc);
    // dropped items lie on the ground where they fell
    st.drops.forEach(function (e) {
      var item = e.item || L.d.held || "pickaxe", dx = X(posAt(L, e.t).x) + 40 * pos.face;
      var k3 = ease((t - e.t) / 0.25);
      if (ITEMS[item]) { c.save(); c.translate(dx, -60 * (1 - k3) - 4); ITEMS[item](c, 0, 0, Math.PI / 2 * (0.3 + 0.7 * k3) * (e.face || 1), FH, "#ddd", t); c.restore(); }
    });
    var grey = st.grey, yPx = -pos.y * FH;
    // one light at the action: the scene falls off into darkness away from the figure, a soft pool at its feet
    if (S.set.light !== "none") {
      var lyy = -FH * 0.45, rg = c.createRadialGradient(fx, lyy, FH * 0.7, fx, lyy, LW * 0.7 / z);
      rg.addColorStop(0, "rgba(0,0,0,0)"); rg.addColorStop(1, "rgba(0,0,0," + (S.set.light_falloff != null ? S.set.light_falloff : 0.6) + ")");
      c.fillStyle = rg; c.fillRect(camX - 60, -LH * 1.5, VW + 120, LH * 3);
      K.glow(c, fx, -FH * 0.35, FH * 1.25, S.set.light_color || "#ffb878", 0.12);
    }
    // breath in the cold: a small puff from the mouth every 1.6 s
    if ((S.set.ground === "ice" || S.set.ground === "snow") && S.set.breath !== false && pose.anchor !== "free" && !st.block && grey < 0.5) {
      var bph = ((t + L.seed * 0.37) % 1.6) / 1.6;
      if (bph < 0.5) {
        var bJ = F.joints(pose, FH), bhd = bJ.hd, bdy = pose.anchor === "feet" ? F.plant(bJ, FH, pose.lift) + yPx : 0;
        var bx = fx + (bhd[0] + bJ.hr * 1.1) * pos.face + pos.face * bph * 50, by = bdy + bhd[1] + bJ.hr * 0.3 - bph * 14;
        c.fillStyle = "rgba(225,235,245," + (0.32 * (1 - bph * 2)).toFixed(3) + ")";
        c.beginPath(); c.arc(bx, by, 5 + bph * 22, 0, 7); c.arc(bx + pos.face * 10, by - 3, 4 + bph * 16, 0, 7); c.fill();
      }
    }
    // the figure
    var base = S.palette === "colour" ? L.d.color : "#f2f2f2";
    if (st.tint === "red") base = S.palette === "colour" ? L.d.color : "#ff9aa3";
    var col = base, far = S.palette === "colour" ? L.d.far : "#d4d4d4";
    if (st.tint === "red" && S.palette !== "colour") far = "#e07a84";
    var heldNow = st.held;
    st.drops.forEach(function (e) { if (e.t <= t) heldNow = "none"; });
    var fig = null;
    var under = (S.set.ground === "ice" || S.set.ground === "water") && pose.anchor === "free" && pos.y < 0;
    if (!(st.evolve && t >= st.evolve.t && t < st.evolve.t + 0.55)) {
      var opt = { color: col, far: far, shadow: S.palette === "colour" ? K.rgba(L.d.color, 0.5) : "rgba(255,255,255,0.45)", blur: 10, glow: st.glow, t: t,
                  held: heldNow, hat: st.hat, hatColor: L.d.hat_color, handsY: -(pos.y || L.d.hands_at || 1.3) * FH, alpha: 1 };
      if (pose.anchor === "hands") opt.handsY = -(L.d.hands_at || 1.3) * FH;
      if (under) {
        c.save(); c.beginPath(); c.rect(camX - 100, -LH * 2, VW + 200, LH * 2 + 4); c.clip(); fig = drawFigure(c, pose, fx, yPx, pos.face, opt); c.restore();
        c.save(); c.beginPath(); c.rect(camX - 100, 4, VW + 200, LH * 2); c.clip(); opt.alpha = 0.25; opt.glow = 0; drawFigure(c, pose, fx, yPx, pos.face, opt); c.restore();
      } else fig = drawFigure(c, pose, fx, yPx, pos.face, opt);
      // ice block around the figure
      if (st.block && fig) {
        var k4 = ease((t - st.blockT) / 0.3), pad = 18, bx = fig.left - pad, by = fig.high - pad, bw = fig.right - fig.left + 2 * pad, bh = fig.low - fig.high + 2 * pad;
        c.save(); c.globalAlpha = k4; rr(c, bx, by, bw, bh, 10);
        c.fillStyle = "rgba(160,210,235,0.30)"; c.fill(); c.strokeStyle = "rgba(235,248,255,0.9)"; c.lineWidth = 3; c.stroke();
        c.save(); c.clip(); c.strokeStyle = "rgba(240,250,255,0.55)"; c.lineWidth = 1.5; c.beginPath();
        for (var fr = 0; fr < 6; fr++) { var fx0 = bx + bw * K.rnd(L.seed, fr), fy0 = by + bh * K.rnd(L.seed, fr + 9); c.moveTo(fx0, fy0); c.lineTo(fx0 + (K.rnd(fr, 1) - 0.5) * 30, fy0 + 16); c.lineTo(fx0 + (K.rnd(fr, 2) - 0.5) * 40, fy0 + 34); }
        c.stroke(); c.fillStyle = "rgba(255,255,255,0.45)";
        for (var fs = 0; fs < 22; fs++) c.fillRect(bx + bw * K.rnd(L.seed + 3, fs), by + bh * K.rnd(L.seed + 4, fs), 2, 2);
        var fg = c.createLinearGradient(0, by, 0, by + bh); fg.addColorStop(0, "rgba(255,255,255,0.18)"); fg.addColorStop(0.4, "rgba(255,255,255,0)"); fg.addColorStop(1, "rgba(220,240,255,0.22)");
        c.fillStyle = fg; c.fillRect(bx, by, bw, bh); c.restore();
        c.strokeStyle = "rgba(255,255,255,0.55)"; c.lineWidth = 4; c.beginPath(); c.moveTo(bx + 14, by + 16); c.lineTo(bx + 14, by + bh * 0.45); c.moveTo(bx + 26, by + 14); c.lineTo(bx + 44, by + 14); c.stroke();
        c.restore();
      }
      // kicked up by the feet: every step on the move, a spray while sliding
      var GRAIN = { ice: "rgba(225,240,250,A)", snow: "rgba(235,240,248,A)", sand: "rgba(210,185,140,A)", water: "rgba(190,225,245,A)", grass: "rgba(120,150,90,A)" };
      var gcol = GRAIN[S.set.ground] || "rgba(175,165,150,A)";
      if (fig && pos.moving && Math.abs(pos.y) < 0.01) {
        var A1 = F.ACT[pose.name] || {};
        if (pose.name === "slide") {
          var back = fig.feet[0][0] < fig.feet[1][0] === (pos.face > 0) ? fig.feet[0] : fig.feet[1];
          for (var sp = 0; sp < 4; sp++) { var sa = (t * 9 + sp * 0.25) % 1; particles(c, 5, Math.floor(t * 9) * 7 + sp, back[0] - pos.face * 6, -3, sa * 0.5, 130, 500, 4, gcol, 0.5); }
        } else if (A1.stride && A1.period) {
          var hp = (pose.ph * 2) % 1, sinceStep = hp * A1.period / 2;
          var foot = fig.feet[0][1] > fig.feet[1][1] ? fig.feet[0] : fig.feet[1];
          var kick = pose.name === "run" || pose.name === "stumble" ? 1 : 0.55;
          if (sinceStep < 0.35) particles(c, Math.round(7 * kick), Math.floor((t - sinceStep) * 30), foot[0] - pos.face * 8, -2, sinceStep, 150 * kick, 700, 4, gcol, 0.35);
        }
        if (st.glow > 0.5 && (pose.name === "run" || pose.name === "leap" || pose.name === "slide")) {
          c.save(); c.strokeStyle = "rgba(255,70,90,0.45)"; c.lineWidth = 3; c.lineCap = "round";
          for (var sl = 0; sl < 5; sl++) {
            var yy = fig.high + (fig.low - fig.high) * (0.15 + sl * 0.17) + (K.rnd(Math.floor(t * 12), sl) - 0.5) * 8, ln = 40 + 60 * K.rnd(Math.floor(t * 12), sl + 5);
            var x0s = (pos.face > 0 ? fig.left : fig.right) - pos.face * 10;
            c.beginPath(); c.moveTo(x0s, yy); c.lineTo(x0s - pos.face * ln, yy); c.stroke();
          }
          c.restore();
        }
      }
      // auto chips while digging or punching
      if (fig && (pose.name === "dig" || pose.name === "punch") && fig.tip !== undefined) {
        var per = (F.ACT[pose.name].period), strike = pose.name === "dig" ? 0.55 : 0.25;
        var since = ((pose.ph - strike + 1) % 1) * per;
        var at = fig.tip || fig.hand;
        if (since < 0.5) particles(c, 9, Math.floor((t - since) * 10), at[0], at[1], since, 240, 900, 5, S.set.backdrop === "cave" ? "rgba(185,160,135,A)" : "rgba(220,220,230,A)", 0.5);
      }
    }
    st.fx.forEach(function (e) { drawFx(c, e, t, L, fig, true); });
    props.forEach(function (p0) { if (p0.front && K.PROP[p0.type]) { var p = {}; for (var kk in p0) p[kk] = p0[kk]; p.x = X(p.x); K.PROP[p.type](c, p, lc); } });
    c.restore();
    var wth = S.set.weather; (S.events || []).forEach(function (e) { if (e.weather && e.t <= t) wth = e.weather; });
    if (K.WEATHER[wth]) K.WEATHER[wth](c, lc, S.set.weather_amount || 1);
    // going extreme washes the whole lane red: a flash when it starts, then a faint pulse
    if (st.glow > 0 && S.set.red_wash !== false) {
      var since2 = t - (st.evolve ? Math.max(st.evolve.t + 0.55, st.glowT) : st.glowT);
      var wash = 0.07 + 0.03 * Math.sin(t * 6) + (since2 >= 0 && since2 < 0.8 ? 0.22 * (1 - since2 / 0.8) : 0);
      c.fillStyle = "rgba(210,20,45," + (wash * st.glow).toFixed(3) + ")"; c.fillRect(0, 0, LW, LH);
    }
    // lighting: a soft vignette inside the lane
    var vg = c.createRadialGradient(LW * 0.5, LH * 0.55, LH * 0.3, LW * 0.5, LH * 0.55, LW * 0.62);
    vg.addColorStop(0, "rgba(0,0,0,0)"); vg.addColorStop(1, "rgba(0,0,0,0.55)");
    c.fillStyle = vg; c.fillRect(0, 0, LW, LH);
    c.restore();
    // evolve card: black lane, the new name in a glowing outline, the figure in outline
    if (st.evolve && t >= st.evolve.t && t < st.evolve.t + 1.1) {
      var ea = t - st.evolve.t, ca = ea < 0.12 ? ea / 0.12 : ea > 0.85 ? 1 - (ea - 0.85) / 0.25 : 1;
      c.save(); c.globalAlpha = ca; c.fillStyle = "#020202"; c.fillRect(0, 0, LW, LH);
      var ecol = S.palette === "colour" ? L.d.color : RED;
      c.font = font(110, 700); c.textAlign = "center"; c.textBaseline = "middle"; if (hasLS) c.letterSpacing = "8px";
      c.shadowColor = ecol; c.shadowBlur = 26; c.strokeStyle = ecol; c.lineWidth = 3; c.strokeText(st.evolve.name, LW * 0.4, LH * 0.46);
      if (hasLS) c.letterSpacing = "0px"; c.shadowBlur = 0;
      c.translate(0, 0);
      var op = poseAt(L, t, pos); op.anchor = "feet";
      c.save(); c.translate(0, GY);
      var oo = { color: "rgba(0,0,0,0)", far: "rgba(0,0,0,0)", shadow: ecol, blur: 0, glow: 0, t: t, held: "none", hat: "none", alpha: 1 };
      var Jf = F.joints(op, FH); c.strokeStyle = ecol; c.lineWidth = 3; c.lineCap = "round"; c.shadowColor = ecol; c.shadowBlur = 14;
      var dy = F.plant(Jf, FH, 0), ox = LW * 0.78;
      function TT(p) { return [ox + p[0], dy + p[1]]; }
      c.beginPath(); [["hip", "sh"], ["sh", "nk"], ["sh", "ea"], ["ea", "ha"], ["sh", "eb"], ["eb", "hb"], ["hip", "ka"], ["ka", "fa"], ["hip", "kb"], ["kb", "fb"]].forEach(function (s) { var a = TT(Jf[s[0]]), b = TT(Jf[s[1]]); c.moveTo(a[0], a[1]); c.lineTo(b[0], b[1]); });
      var hd = TT(Jf.hd); c.moveTo(hd[0] + Jf.hr, hd[1]); c.arc(hd[0], hd[1], Jf.hr, 0, 7); c.stroke();
      c.restore(); c.restore();
    }
    // speech (screen space, above the speaker)
    st.says.forEach(function (e) {
      var len = plainLen(e.say), typed = Math.floor((t - e.t) * (e.speed || 20)), hold = e.hold != null ? e.hold : 1.4;
      var endT = e.t + len / (e.speed || 20) + hold;
      if (t > endT + 0.25) return;
      var a = t > endT ? 1 - (t - endT) / 0.25 : 1;
      var sx = fig ? (fig.head[0] - camX) * z : LW / 2, sy = S.speech_y;
      if (e.x != null) sx = e.x * LW; if (e.y != null) sy = e.y * LH;
      c.font = font(38, 600); if (hasLS) c.letterSpacing = "2px";
      var tw = runs(e.say).reduce(function (s, r) { return s + c.measureText(r.s).width; }, 0); if (hasLS) c.letterSpacing = "0px";
      sx = clamp(sx, tw / 2 + 24, LW - tw / 2 - 24);
      if (sy < 100 && sx - tw / 2 < L.labelRight + 24) sx = L.labelRight + 24 + tw / 2;
      var base = (L.d.label_red || st.tint === "red") && S.palette !== "colour" ? RED : "#f4f4f4";
      if (st.glow > 0.5 && typed > 0) {
        var gk = Math.floor(t * 24), jx = (K.rnd(gk, 1) - 0.5) * 10, jy = (K.rnd(gk, 2) - 0.5) * 4;
        c.save(); c.globalAlpha = a * 0.55; c.globalCompositeOperation = "lighter";
        drawRuns(c, runs(e.say.replace(/[*^]/g, "")), sx + jx - 4, sy + jy, 38, 600, 2, "#ff2040", typed, false);
        drawRuns(c, runs(e.say.replace(/[*^]/g, "")), sx - jx + 4, sy - jy, 38, 600, 2, "#30d0ff", typed, false);
        c.restore();
        if (K.rnd(gk, 3) < 0.3) { c.save(); c.globalAlpha = a * 0.5; c.fillStyle = "#ff3048"; c.fillRect(sx - tw / 2 - 10, sy - 18 + (K.rnd(gk, 4) - 0.5) * 20, tw + 20, 2); c.restore(); }
      }
      c.save(); c.globalAlpha = a; c.shadowColor = "rgba(0,0,0,0.9)"; c.shadowBlur = 8;
      drawRuns(c, runs(e.say), sx, sy, 38, 600, 2, base, typed, false); c.restore();
    });
    // grey-out (a quitter) and dim (the end) on the scene
    return { st: st, fig: fig, camX: camX };
  }

  function compositeLane(L, t, info) {
    var r = L.r, st = info.st;
    ctx.save(); rr(ctx, r.x, r.y, r.w, r.h, 14); ctx.clip();
    var f = [];
    if (st.grey > 0) f.push("grayscale(" + st.grey.toFixed(3) + ")", "brightness(" + (1 - 0.3 * st.grey).toFixed(3) + ")");
    if (st.dim > 0) f.push("brightness(" + (1 - st.dim).toFixed(3) + ")", "saturate(" + (1 - st.dim * 0.8).toFixed(3) + ")");
    ctx.filter = f.length ? f.join(" ") : "none";
    ctx.drawImage(L.oc, r.x, r.y);
    ctx.filter = "none";
    ctx.restore();
    // frame
    var red = L.d.label_red;
    ctx.save(); rr(ctx, r.x + 0.75, r.y + 0.75, r.w - 1.5, r.h - 1.5, 14);
    ctx.strokeStyle = red ? "rgba(200,40,60," + (0.55 * (1 - st.dim)) + ")" : "rgba(255,255,255," + (0.14 * (1 - st.dim)) + ")"; ctx.lineWidth = 1.5; ctx.stroke(); ctx.restore();
    // label: dot + name (+ rank)
    var lx = r.x + 31, ly = r.y + 30, la = 1 - st.dim * 0.55;
    var lcol = S.palette === "colour" ? L.d.color : (red || st.tint === "red" ? RED : "#ececec");
    var dcol = S.palette === "colour" ? L.d.color : (red || st.tint === "red" ? RED : "#e8892c");
    ctx.save(); ctx.globalAlpha = la;
    ctx.fillStyle = dcol; ctx.shadowColor = dcol; ctx.shadowBlur = 8; ctx.beginPath(); ctx.arc(lx, ly, 7, 0, 7); ctx.fill(); ctx.shadowBlur = 0;
    ctx.font = font(31, 700); spacing(4); ctx.textAlign = "left"; ctx.textBaseline = "middle"; ctx.fillStyle = lcol;
    ctx.fillText(st.name, lx + 20, ly + 1);
    var nw = ctx.measureText(st.name).width; spacing(0); L.labelRight = 31 + 20 + nw + (st.rank ? 110 : 0);
    if (st.rank) {
      var rk = ease((t - st.rankT) / 0.25);
      ctx.globalAlpha = la * rk; ctx.font = font(31, 700); spacing(3); ctx.fillStyle = ACC; ctx.shadowColor = ACC; ctx.shadowBlur = 12;
      ctx.fillText("• " + st.rank, lx + 34 + nw, ly + 1); spacing(0);
    }
    ctx.restore();
  }

  function drawCard(t) {
    (S.events || []).forEach(function (e) {
      if (!e.card) return;
      var d = e.dur || 1.5, a = t - e.t;
      if (a < 0 || a > d) return;
      var al = a < 0.2 ? a / 0.2 : a > d - 0.3 ? (d - a) / 0.3 : 1;
      ctx.save(); ctx.globalAlpha = al; ctx.fillStyle = "#030303"; ctx.fillRect(0, 0, W, H);
      drawRuns(ctx, runs(e.card), W / 2, H * 0.47, 62, 600, 8, "#e6e6e6", null, true);
      ctx.restore();
    });
  }

  window.setT = function (t) {
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.fillStyle = "#050505"; ctx.fillRect(0, 0, W, H);
    var bg = ctx.createRadialGradient(W / 2, H * 0.45, 100, W / 2, H * 0.45, H * 0.75);
    bg.addColorStop(0, "rgba(28,24,22,0.55)"); bg.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H);
    lanes.forEach(function (L) { var info = drawLane(L, t); compositeLane(L, t, info); });
    drawTitle(t);
    drawCard(t);
    if (S.fade_in > 0 && t < S.fade_in) { ctx.fillStyle = "rgba(0,0,0," + (1 - t / S.fade_in).toFixed(3) + ")"; ctx.fillRect(0, 0, W, H); }
    if (S.fade_out > 0 && t > S.duration - S.fade_out) { ctx.fillStyle = "rgba(0,0,0," + ((t - (S.duration - S.fade_out)) / S.fade_out * 0.85).toFixed(3) + ")"; ctx.fillRect(0, 0, W, H); }
    return true;
  };
  // for plan.py / check.py: where each figure is (course fraction) at time t
  window.__where = function (t) { return lanes.map(function (L) { var p = posAt(L, t); return { x: p.x, y: p.y, act: (actionAt(L, t).a || {})["do"] || "idle" }; }); };
})();
