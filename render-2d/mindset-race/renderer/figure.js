// figure.js: the stick figure. Poses are joint angles; actions turn time into poses.
// Angles are in degrees, measured from straight DOWN, positive = toward the way the figure faces.
// torso: lean from upright (positive = forward). rot: the whole body tipped forward around the hip (90 = lying on the front).
// aU/bU: upper arm (near/far), aL/bL: elbow bend added to the upper arm. lU/mU: thigh (near/far), lL/mL: knee (negative bends back).
(function () {
  "use strict";
  var R = Math.PI / 180;
  var LEN = { thigh: 0.25, shin: 0.25, torso: 0.29, neck: 0.045, head: 0.095, uarm: 0.18, farm: 0.17 };
  var KEYS = ["rot", "torso", "neck", "aU", "aL", "bU", "bL", "lU", "lL", "mU", "mL", "lift"];

  function P(o) {
    var p = { rot: 0, torso: 4, neck: 0, aU: 10, aL: 12, bU: -8, bL: 12, lU: 6, lL: -4, mU: -6, mL: -6, lift: 0 };
    for (var k in o) p[k] = o[k];
    return p;
  }
  var STAND = P({});

  function lerp(a, b, k) { return a + (b - a) * k; }
  function mix(p, q, k) {
    var o = {};
    for (var i = 0; i < KEYS.length; i++) o[KEYS[i]] = lerp(p[KEYS[i]], q[KEYS[i]], k);
    o.tool = k < 0.5 ? p.tool : q.tool;
    o.toolAng = k < 0.5 ? p.toolAng : q.toolAng;
    return o;
  }
  function ease(k) { k = Math.max(0, Math.min(1, k)); return k * k * (3 - 2 * k); }
  function S(x) { return Math.sin(x); }
  function C(x) { return Math.cos(x); }
  var TAU = Math.PI * 2;

  // gait: phase p in cycles; amp = thigh swing, knee = knee lift, arm = arm swing, elbow = elbow bend, lean = torso
  function gait(p, amp, knee, arm, elbow, lean) {
    var a = p * TAU, b = a + Math.PI;
    return P({
      torso: lean, neck: -lean * 0.3,
      lU: amp * S(a), lL: -6 - knee * Math.max(0, C(a)), mU: amp * S(b), mL: -6 - knee * Math.max(0, C(b)),
      aU: -arm * S(a), aL: elbow, bU: -arm * S(b), bL: elbow
    });
  }

  // every action: f(phase, localTime, dur) -> pose. "stride" = px moved per cycle (as a share of the height) when it moves.
  var ACT = {
    idle: { f: function (p, t) { var b = S(t * 2.2); return P({ torso: 4 + b, aU: 8 + b, bU: -8 - b }); } },
    walk: { stride: 0.95, period: 0.9, f: function (p) { return gait(p, 24, 38, 24, 18, 6); } },
    run: { stride: 1.7, period: 0.52, f: function (p) { return gait(p, 46, 78, 48, 85, 18); } },
    sneak: { stride: 0.55, period: 1.2, f: function (p) { var g = gait(p, 15, 30, 6, 40, 12); g.aU = 40 + 6 * S(p * TAU); g.bU = 25; return g; } },
    walk_back: { stride: 0.8, period: 1.0, f: function (p) { var g = gait(p, 20, 30, 16, 20, 2); g.neck = -10; return g; } },
    test: { f: function (p, t) { var k = Math.max(0, S(t * 5)); return P({ torso: 14, aU: 55 + 18 * k, aL: 10, bU: 20, bL: 30, lU: 16, lL: -10, mU: -14, mL: -6, toolAng: 30 + 25 * k }); } },
    slide: { f: function (p, t) { var w = S(t * 4); return P({ torso: 20 + 4 * w, neck: -12, aU: 70 + 12 * w, aL: 20, bU: -55 + 10 * w, bL: 25, lU: 42, lL: -40, mU: -32, mL: -6 }); } },
    balance: { f: function (p, t) { var w = S(t * 3.3); return P({ torso: 6 * w, aU: 85 + 12 * w, aL: 0, bU: -85 + 12 * w, bL: 0, lU: 8, mU: -8 }); } },
    jump: { period: 0.62, f: function (p) { var h = Math.abs(S(p * Math.PI)); return P({ torso: 2, aU: 150 * h + 20, aL: 10, bU: -150 * h - 20, bL: 10, lU: 30 * (1 - h), lL: -60 * (1 - h), mU: 22 * (1 - h), mL: -55 * (1 - h), lift: h * 0.28 }); } },
    leap: { stride: 2.2, period: 0.8, f: function (p) { var h = S(Math.min(1, p) * Math.PI); return P({ torso: 20, aU: 120, aL: 20, bU: -40, bL: 30, lU: 55, lL: -70, mU: -35, mL: -50, lift: h * 0.45 }); } },
    stumble: { stride: 0.5, period: 0.9, f: function (p) { var g = gait(p, 30, 40, 50, 30, 30); g.torso = 26 + 10 * S(p * TAU); return g; } },
    fall: { once: 0.45, f: function (p) { var k = ease(p); return P({ rot: 88 * k, torso: 0, aU: 120 + 60 * k, aL: 10, bU: 150 + 30 * k, bL: 10, lU: 10 - 10 * k, lL: -20 * (1 - k), mU: -8, mL: -10, lift: 0.18 * S(p * Math.PI) }); } },
    lie: { f: function (p, t) { return P({ rot: 88, torso: 0, neck: -12, aU: 175, aL: 5, bU: 160, bL: 20, lU: 0, lL: -2, mU: -4, mL: -10 }); } },
    lie_back: { f: function () { return P({ rot: -86, torso: 0, neck: 8, aU: -170, aL: -5, bU: -150, bL: 10, lU: 6, lL: -4, mU: -2, mL: -10 }); } },
    knocked: { once: 0.5, f: function (p) { var k = ease(p); return P({ rot: -86 * k, aU: -60 - 100 * k, aL: 10, bU: -40 - 100 * k, lU: 20 * (1 - k), lL: -30 * (1 - k), mU: -10, mL: -8, lift: 0.15 * S(p * Math.PI) }); } },
    crawl: { stride: 0.45, period: 1.0, f: function (p) { var a = p * TAU; return P({ rot: 80, torso: 0, neck: -25, aU: 150 + 25 * S(a), aL: 30, bU: 150 - 25 * S(a), bL: 30, lU: 10 - 18 * S(a), lL: -40, mU: 10 + 18 * S(a), mL: -40 }); } },
    getup: { once: 0.6, f: function (p) { return P({}); } },
    sit: { f: function (p, t) { var b = S(t * 1.6) * 2; return P({ torso: 34 + b, neck: 28, aU: 96, aL: 52, bU: 88, bL: 60, lU: 122, lL: -64, mU: 116, mL: -60 }); } },
    sit_back: { f: function (p, t) { return P({ torso: -18, neck: 5, aU: -40, aL: 10, bU: -55, bL: 10, lU: 90, lL: -20, mU: 85, mL: -40 }); } },
    dizzy: { f: function (p, t) { var w = S(t * 4); return P({ torso: 10 + 8 * w, neck: 12 * w, aU: -30, aL: 20, bU: -50, bL: 10, lU: 85, lL: -15, mU: 80, mL: -35 }); } },
    kneel: { f: function (p, t) { var b = S(t * 2) * 2; return P({ torso: 18 + b, neck: 15, aU: 40, aL: 60, bU: 30, bL: 70, lU: 88, lL: -88, mU: 5, mL: -95 }); } },
    celebrate: { period: 0.7, f: function (p) { var h = Math.abs(S(p * Math.PI)); return P({ torso: -4, neck: -14, aU: 160, aL: 8, bU: 200, bL: -8, lU: 8, mU: -8, lift: h * 0.05 }); } },
    point: { f: function (p, t) { return P({ torso: 4, aU: 95, aL: 0, bU: -10, bL: 15 }); } },
    look: { f: function (p, t) { var w = S(t * 1.5) * 3; return P({ torso: 8, neck: -6 + w, aU: 150, aL: 128, bU: -6, bL: 12 }); } },
    shiver: { f: function (p, t) { var j = S(t * 55) * 2.5; return P({ torso: 10 + j, neck: 10, aU: 60 + j, aL: 118, bU: 55 - j, bL: 122, lU: 4 + j, mU: -4 }); } },
    laugh: { f: function (p, t) { var j = S(t * 22) * 5; return P({ torso: -16 + j, neck: -18, aU: 40, aL: 95, bU: 30, bL: 100, lU: 12, mU: -10, lift: Math.abs(S(t * 11)) * 0.02 }); } },
    yell: { f: function (p, t) { var j = S(t * 30) * 3; return P({ torso: -10 + j, neck: -22, aU: 30, aL: 120, bU: 20, bL: 125, lU: 18, lL: -8, mU: -16 }); } },
    stomp: { period: 0.5, f: function (p) { var h = Math.max(0, S(p * TAU)); return P({ torso: 12, aU: 30, aL: 100, bU: 25, bL: 105, lU: 55 * h, lL: -70 * h, mU: -6, mL: -8 }); } },
    dig: { period: 0.8, f: function (p) {
      var k = p < 0.55 ? ease(p / 0.55) : 1 - ease((p - 0.55) / 0.45);  // 0 = raised, 1 = struck
      return P({ torso: 6 + 26 * k, neck: -6, aU: 200 - 125 * k, aL: 10 + 10 * k, bU: 190 - 110 * k, bL: 20, lU: 26, lL: -16, mU: -20, mL: -6, toolAng: 0 });
    } },
    punch: { period: 0.42, f: function (p) {
      var k = Math.max(0, S(p * TAU)), m = Math.max(0, -S(p * TAU));
      return P({ torso: 16, aU: 40 + 50 * k, aL: 110 - 105 * k, bU: 30 + 55 * m, bL: 110 - 100 * m, lU: 24, lL: -14, mU: -24, mL: -8 });
    } },
    push: { stride: 0.35, period: 1.3, f: function (p) { var a = p * TAU; return P({ torso: 46, neck: -20, aU: 78, aL: 8, bU: 72, bL: 12, lU: 18 + 16 * S(a), lL: -30, mU: -30 - 12 * S(a), mL: -12 }); } },
    pull: { stride: 0.3, period: 1.2, f: function (p) { var a = p * TAU; return P({ torso: -28 + 4 * S(a), neck: 10, aU: 70, aL: 10, bU: 64, bL: 14, lU: 30, lL: -20, mU: -6, mL: -10 }); } },
    hang: { anchor: "hands", f: function (p, t) { var s = S(t * 2.4) * 6; return P({ rot: s * 0.4, torso: 0, aU: 172, aL: 0, bU: 186, bL: 0, lU: 6 + s, lL: -6, mU: -2 + s, mL: -10 }); } },
    hang_tired: { anchor: "hands", f: function (p, t) { var s = S(t * 9) * 3; return P({ torso: 0, neck: 14, aU: 176 + s * 0.4, aL: 0, bU: 184, bL: 0, lU: 2 + s, lL: -4, mU: -2, mL: -6 }); } },
    climb: { anchor: "free", period: 1.0, f: function (p) { var a = p * TAU; return P({ torso: -4, neck: -10, aU: 160 + 22 * S(a), aL: 30 - 20 * S(a), bU: 160 - 22 * S(a), bL: 30 + 20 * S(a), lU: 40 + 30 * S(a), lL: -80, mU: 40 - 30 * S(a), mL: -80 }); } },
    fall_through: { anchor: "free", once: 0.9, f: function (p) { return P({ torso: 0, neck: -20, aU: 165, aL: 15, bU: 195, bL: -15, lU: 10, lL: -20, mU: -10, mL: -30 }); } },
    frozen: { f: function () { return P({ torso: -4, neck: -10, aU: 150, aL: 30, bU: 210, bL: -30, lU: 14, lL: -6, mU: -12, mL: -6 }); } },
    carry: { stride: 0.8, period: 1.0, f: function (p) { var g = gait(p, 18, 30, 0, 0, 8); g.aU = 165; g.aL = 25; g.bU = 195; g.bL = -25; return g; } },
    flex: { f: function (p, t) { return P({ torso: -6, neck: -10, aU: 95, aL: 120, bU: 265, bL: -120, lU: 16, mU: -16 }); } },
    carry_friend: { stride: 0.6, period: 1.1, f: function (p) { var g = gait(p, 20, 30, 0, 0, 22); g.aU = 120; g.aL = 40; g.bU = 110; g.bL = 50; return g; } }
  };

  function joints(pose, H) {
    var r = pose.rot;
    function d(a, len) { a = (a - r) * R; return [Math.sin(a) * len * H, Math.cos(a) * len * H]; }
    function add(p, v) { return [p[0] + v[0], p[1] + v[1]]; }
    var hip = [0, 0];
    var torsoA = 180 - pose.torso;
    var sh = add(hip, d(torsoA, LEN.torso));
    var nk = add(sh, d(torsoA - pose.neck, LEN.neck));
    var hd = add(nk, d(torsoA - pose.neck, LEN.head));
    var ea = add(sh, d(pose.aU, LEN.uarm)), ha = add(ea, d(pose.aU + pose.aL, LEN.farm));
    var eb = add(sh, d(pose.bU, LEN.uarm)), hb = add(eb, d(pose.bU + pose.bL, LEN.farm));
    var ka = add(hip, d(pose.lU, LEN.thigh)), fa = add(ka, d(pose.lU + pose.lL, LEN.shin));
    var kb = add(hip, d(pose.mU, LEN.thigh)), fb = add(kb, d(pose.mU + pose.mL, LEN.shin));
    return { hip: hip, sh: sh, nk: nk, hd: hd, ea: ea, ha: ha, eb: eb, hb: hb, ka: ka, fa: fa, kb: kb, fb: fb, hr: LEN.head * H,
             farmA: pose.aU + pose.aL - r, farmB: pose.bU + pose.bL - r };
  }

  // plant: shift so the lowest point sits on the ground (y = 0), minus the lift
  function plant(J, H, lift) {
    var pts = [J.fa, J.fb, J.ka, J.kb, J.hip, J.ha, J.hb, J.sh, J.eb, J.ea];
    var low = J.hd[1] + J.hr;
    for (var i = 0; i < pts.length; i++) low = Math.max(low, pts[i][1]);
    return -low - (lift || 0) * H;
  }

  window.FIG = { ACT: ACT, P: P, STAND: STAND, mix: mix, ease: ease, joints: joints, plant: plant, LEN: LEN };
})();
