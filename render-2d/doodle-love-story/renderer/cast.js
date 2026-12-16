// cast.js: the doodle people. Every character is drawn here in code: thick black outline, flat fills,
// rubber-hose arms and legs, a big round head. Four built-in types (lead, crush, rival, extra); story.json can
// change their colours. Coordinates are local: feet at (0,0), up is negative y, facing right. The engine mirrors
// for facing left.
(function () {
  const DL = window.DL = window.DL || {};

  // ---------------------------------------------------------------- types and their default look
  DL.TYPES = {
    lead:  {H: 300, hr: 55, body: '#ffffff', shade: '#dcdcdc', tie: '#3557c9', tieDark: '#24409e', lanyard: '#21a597',
            glasses: false, tuft: true, eyes: 'dash', bubble: '#ffffff'},
    crush: {H: 262, hr: 60, skin: '#f7f1eb', skinShade: '#eadfd6', hair: '#a898d4', hairDark: '#8a79bd',
            top: '#e2a838', topDark: '#c48a22', skirt: '#4a4d5a', legs: '#3a3c47', shoes: '#22232a', clip: '#ffd23f',
            lanyard: '#21a597', eyes: 'lid', bubble: '#f2cbd0'},
    rival: {H: 312, hr: 51, body: '#ee6a4e', shade: '#cf5236', hair: '#24242a', eyes: 'smug', bubble: '#f2846a'},
    extra: {H: 286, hr: 52, body: '#8db9e0', shade: '#6f9dc6', eyes: 'dash', bubble: '#dff0ff'},
  };

  // ---------------------------------------------------------------- poses
  // Each arm: e = elbow, h = hand, in units of height H, relative to that arm's shoulder.
  // x > 0 points the way the character faces (for both arms). F = the arm on the facing side, B = the other.
  // front: arms drawn over the body with their own outline. legs: k = knee, f = foot, relative to the hip.
  const S = (e, h) => ({e, h});
  const STAND_F = S([0.022, 0.135], [0.034, 0.27]), STAND_B = S([-0.022, 0.135], [-0.034, 0.27]);
  DL.POSES = {
    stand:        {F: STAND_F, B: STAND_B},
    relaxed:      {F: S([0.03, 0.13], [0.05, 0.26]), B: S([-0.03, 0.13], [-0.05, 0.26])},
    wave:         {F: S([0.12, -0.01], [0.15, -0.15]), B: STAND_B},
    point:        {F: S([0.14, 0.03], [0.285, 0.0]), B: STAND_B},
    hand_mouth:   {F: S([0.07, 0.12], [-0.075, -0.045]), B: STAND_B, front: ['F']},
    hands_cheeks: {F: S([0.085, 0.1], [-0.06, -0.12]), B: S([-0.085, 0.1], [0.06, -0.12]), front: ['F', 'B']},
    arms_crossed: {F: S([0.045, 0.12], [-0.13, 0.075]), B: S([-0.045, 0.12], [0.13, 0.065]), front: ['F', 'B']},
    hold:         {F: S([0.05, 0.13], [-0.03, 0.115]), B: S([-0.05, 0.13], [0.03, 0.115]), front: ['F', 'B'], item: 'mid'},
    give:         {F: S([0.1, 0.1], [0.215, 0.085]), B: S([0.06, 0.13], [0.2, 0.1]), front: ['B'], item: 'F'},
    reach:        {F: S([0.15, 0.04], [0.3, 0.015]), B: STAND_B},
    press:        {F: S([0.12, 0.1], [0.235, 0.13]), B: STAND_B},
    hands_up:     {F: S([0.085, -0.09], [0.06, -0.26]), B: S([-0.085, -0.09], [-0.06, -0.26])},
    cheer:        {F: S([0.1, -0.06], [0.13, -0.2]), B: STAND_B},
    shrug:        {F: S([0.1, 0.07], [0.17, -0.01]), B: S([-0.1, 0.07], [-0.17, -0.01])},
    finger_guns:  {F: S([0.13, 0.05], [0.27, 0.0]), B: S([-0.02, 0.12], [0.1, 0.06]), front: ['B']},
    chin_hand:    {F: S([0.1, 0.16], [0.02, -0.04]), B: S([-0.05, 0.13], [0.1, 0.19]), front: ['F', 'B']},
    flail:        {F: S([0.12, -0.04], [0.2, -0.13]), B: S([-0.12, -0.04], [-0.2, -0.13])},
    lean:         {F: S([0.08, 0.1], [0.17, 0.17]), B: STAND_B},
    phone:        {F: S([0.08, 0.1], [0.02, -0.08]), B: STAND_B, front: ['F'], item: 'F'},
    hug_self:     {F: S([0.05, 0.12], [-0.11, 0.03]), B: S([-0.05, 0.12], [0.11, 0.03]), front: ['F', 'B']},
  };
  DL.FACES = {
    lead: ['normal', 'glance', 'look_up', 'wide', 'happy', 'shut', 'heart', 'dizzy', 'sleepy', 'sad'],
    crush: ['stare', 'side', 'soft', 'wide', 'shut', 'sleepy', 'sad', 'heart'],
    rival: ['smug', 'grin', 'shock', 'dizzy', 'sad', 'normal'],
    extra: ['normal', 'glance', 'wide', 'happy', 'heart', 'dizzy', 'shut', 'sad'],
  };
  DL.FACE_EXTRAS = ['blush', 'nervous', 'sweat', 'smile', 'gasp', 'frown'];

  function lerp(a, b, t) { return a + (b - a) * t; }
  function lp(p, q, t) { return [lerp(p[0], q[0], t), lerp(p[1], q[1], t)]; }
  DL.blendPose = function (a, b, t) {
    const A = DL.POSES[a] || DL.POSES.stand, B = DL.POSES[b] || DL.POSES.stand;
    const arm = (x, y) => ({e: lp(x.e, y.e, t), h: lp(x.h, y.h, t)});
    const fr = t < 0.5 ? (A.front || []) : (B.front || []);
    return {F: arm(A.F, B.F), B: arm(A.B, B.B), front: fr, item: t < 0.5 ? A.item : B.item};
  };

  // ---------------------------------------------------------------- skeleton
  function skel(c) {
    const H = c.H, hr = c.hr;
    const k = {H, hr, head: [0, -H + hr]};
    if (c.type === 'crush') {
      Object.assign(k, {shY: -H + 2 * hr + 4, hipY: -78, sw: 29, hw: 31, armW: 17, legW: 18, legX: 12, handR: 11, footR: 11});
    } else if (c.type === 'rival') {
      Object.assign(k, {shY: -H + 2 * hr + 6, hipY: -104, sw: 42, hw: 33, armW: 22, legW: 23, legX: 16, handR: 13.5, footR: 13});
    } else {
      Object.assign(k, {shY: -H + 2 * hr + 6, hipY: -102, sw: 33, hw: 30, armW: 19, legW: 21, legX: 14, handR: 12, footR: 12});
    }
    k.shF = [k.sw - 5, k.shY + 11];
    k.shB = [-(k.sw - 5), k.shY + 11];
    return k;
  }

  // a rubber-hose limb: start -> through mid -> end
  function hose(p, a, m, b) {
    const cx = 2 * m[0] - (a[0] + b[0]) / 2, cy = 2 * m[1] - (a[1] + b[1]) / 2;
    p.moveTo(a[0], a[1]);
    p.quadraticCurveTo(cx, cy, b[0], b[1]);
  }

  function torsoPath(k, c) {
    const p = new Path2D(), t = k.shY, b = k.hipY + 6, sw = k.sw, hw = k.hw, r = 15;
    p.moveTo(-sw + r, t);
    p.lineTo(sw - r, t);
    p.quadraticCurveTo(sw, t, sw, t + r);
    p.bezierCurveTo(sw + 2, t + 40, hw + 2, b - 30, hw, b - 6);
    p.quadraticCurveTo(hw, b, hw - 8, b);
    p.lineTo(-hw + 8, b);
    p.quadraticCurveTo(-hw, b, -hw, b - 6);
    p.bezierCurveTo(-hw - 2, b - 30, -sw - 2, t + 40, -sw, t + r);
    p.quadraticCurveTo(-sw, t, -sw + r, t);
    p.closePath();
    return p;
  }

  function circle(x, y, r) { const p = new Path2D(); p.arc(x, y, r, 0, Math.PI * 2); return p; }
  function ell(x, y, rx, ry, rot) { const p = new Path2D(); p.ellipse(x, y, rx, ry, rot || 0, 0, Math.PI * 2); return p; }

  // ---------------------------------------------------------------- main draw
  // st: {pose (resolved), legs: {F:{k,f},B:{k,f}} or null, face, back, item, lying, L (line width, local units), t}
  DL.drawPerson = function (g, c, st) {
    const k = skel(c), H = k.H, L = st.L;
    const pose = st.pose;
    const fill = c.type === 'crush' ? c.top : c.body;
    const limbFill = fill;

    // limbs
    const armPts = side => {
      const sh = side === 'F' ? k.shF : k.shB, a = pose[side];
      return {s: sh, e: [sh[0] + a.e[0] * H, sh[1] + a.e[1] * H], h: [sh[0] + a.h[0] * H, sh[1] + a.h[1] * H]};
    };
    const AF = armPts('F'), AB = armPts('B');
    const legs = st.legs || {F: {k: [0.004, 0.17], f: [0.01, 0.34]}, B: {k: [-0.004, 0.17], f: [-0.01, 0.34]}};
    const legLen = -k.hipY - 8;
    const legPts = side => {
      const hip = [side === 'F' ? k.legX : -k.legX, k.hipY], l = legs[side];
      const sc = legLen / (0.34 * H);
      return {s: hip, e: [hip[0] + l.k[0] * H * sc, hip[1] + l.k[1] * H * sc], h: [hip[0] + l.f[0] * H * sc, hip[1] + l.f[1] * H * sc]};
    };
    const LF = legPts('F'), LB = legPts('B');
    const front = st.back ? [] : (pose.front || []);

    const limbPath = P => { const p = new Path2D(); hose(p, P.s, P.e, P.h); return p; };
    const parts = []; // {path, kind:'shape'|'tube', w, fill}
    const legFill = c.type === 'crush' ? c.legs : limbFill;
    const handFill = c.type === 'crush' ? c.skin : limbFill;
    const footFill = c.type === 'crush' ? c.shoes : limbFill;
    parts.push({path: limbPath(LB), tube: true, w: k.legW, fill: legFill});
    parts.push({path: limbPath(LF), tube: true, w: k.legW, fill: legFill});
    parts.push({path: ell(LB.h[0] + 4, LB.h[1] - 2, k.footR * 1.15, k.footR * 0.85), fill: footFill});
    parts.push({path: ell(LF.h[0] + 4, LF.h[1] - 2, k.footR * 1.15, k.footR * 0.85), fill: footFill});
    const backArms = ['B', 'F'].filter(s => front.indexOf(s) < 0);
    const frontArms = ['B', 'F'].filter(s => front.indexOf(s) >= 0);
    const armParts = s => {
      const A = s === 'F' ? AF : AB;
      return [{path: limbPath(A), tube: true, w: k.armW, fill: limbFill, arm: s},
              {path: circle(A.h[0], A.h[1], k.handR), fill: handFill, arm: s, hand: true}];
    };
    backArms.forEach(s => parts.push(...armParts(s)));
    const torso = torsoPath(k, c);
    parts.push({path: torso, fill: fill, torso: true});
    if (c.type === 'crush') {
      const sk = new Path2D();
      sk.moveTo(-k.hw - 1, k.hipY - 14); sk.lineTo(k.hw + 1, k.hipY - 14); sk.lineTo(k.hw + 7, k.hipY + 34);
      sk.quadraticCurveTo(0, k.hipY + 40, -k.hw - 7, k.hipY + 34); sk.closePath();
      parts.push({path: sk, fill: c.skirt, skirt: true});
    }
    // neck + head
    const hd = k.head, hr = k.hr;
    const neck = new Path2D(); neck.rect(-10, hd[1] + hr * 0.6, 20, k.shY - (hd[1] + hr * 0.6) + 8);
    const skin = c.type === 'crush' ? c.skin : c.body;
    parts.push({path: neck, fill: skin});
    const headP = c.type === 'crush' ? ell(hd[0], hd[1], hr * 0.98, hr * 0.94) : ell(hd[0], hd[1], hr * 1.02, hr * 0.96);
    let hairBack = null;
    if (c.type === 'crush') {
      hairBack = new Path2D();
      const top = hd[1] - hr * 1.08, bot = hd[1] + hr * (st.back ? 1.0 : 0.92), w = hr * 1.13;
      hairBack.moveTo(-w, bot);
      hairBack.lineTo(-w, hd[1] - hr * 0.1);
      hairBack.bezierCurveTo(-w, top - hr * 0.05, w, top - hr * 0.05, w, hd[1] - hr * 0.1);
      hairBack.lineTo(w, bot);
      hairBack.quadraticCurveTo(0, bot + hr * 0.08, -w, bot);
      hairBack.closePath();
      parts.push({path: hairBack, fill: c.hairDark, hair: true});
    }
    parts.push({path: headP, fill: skin, head: true});

    // pass 1: silhouette outline
    g.lineJoin = 'round'; g.lineCap = 'round';
    g.strokeStyle = '#111'; g.fillStyle = '#111';
    for (const p of parts) {
      if (p.tube) { g.lineWidth = p.w + 2 * L; g.stroke(p.path); }
      else { g.lineWidth = 2 * L; g.stroke(p.path); g.fill(p.path); }
    }
    // pass 2: fills (with a soft fade at the bottom for plain bodies)
    const grad = g.createLinearGradient(0, -H * 0.55, 0, 0);
    if (c.type !== 'crush') { grad.addColorStop(0, c.body); grad.addColorStop(1, c.shade); }
    const pf = col => (c.type !== 'crush' && col === c.body) ? grad : col;
    for (const p of parts) {
      if (p.tube) { g.strokeStyle = pf(p.fill); g.lineWidth = p.w; g.stroke(p.path); }
      else { g.fillStyle = pf(p.fill); g.fill(p.path); }
    }
    // clothes and body details under the front arms
    detailsBody(g, c, k, L, st);
    // front arms: outline where they cross the body, then fill
    for (const s of frontArms) {
      const ap = armParts(s), A = s === 'F' ? AF : AB;
      g.save();
      const clip = new Path2D(); clip.addPath(torso); clip.addPath(headP);
      clip.addPath(circle(A.s[0], A.s[1], k.armW * 0.95));
      g.clip(clip, 'evenodd');
      g.strokeStyle = '#111'; g.fillStyle = '#111';
      g.lineWidth = k.armW + 2 * L; g.stroke(ap[0].path);
      g.lineWidth = 2 * L; g.stroke(ap[1].path);
      g.restore();
      g.strokeStyle = '#111'; g.lineWidth = 2 * L; g.stroke(ap[1].path);
      g.strokeStyle = pf(ap[0].fill); g.lineWidth = k.armW; g.stroke(ap[0].path);
      g.fillStyle = pf(ap[1].fill); g.fill(ap[1].path);
      if (c.type === 'crush') cuff(g, c, A, k, L);
    }
    for (const s of backArms) if (c.type === 'crush') cuff(g, c, s === 'F' ? AF : AB, k, L);
    // head details
    detailsHead(g, c, k, L, st);
    return k;
  };

  function cuff(g, c, A, k, L) {
    // a sleeve edge just before the white hand
    const dx = A.h[0] - A.e[0], dy = A.h[1] - A.e[1], d = Math.hypot(dx, dy) || 1;
    const ux = dx / d, uy = dy / d, px = -uy, py = ux;
    const cx = A.h[0] - ux * (k.handR + 1), cy = A.h[1] - uy * (k.handR + 1);
    g.strokeStyle = '#111'; g.lineWidth = L * 0.8;
    g.beginPath(); g.moveTo(cx + px * k.armW * 0.55, cy + py * k.armW * 0.55); g.lineTo(cx - px * k.armW * 0.55, cy - py * k.armW * 0.55); g.stroke();
  }

  function detailsBody(g, c, k, L, st) {
    if (st.back) return;
    const y0 = k.shY;
    if (c.type === 'lead') {
      // lanyard and badge
      if (c.lanyard) {
        g.strokeStyle = c.lanyard; g.lineWidth = 3.2;
        g.beginPath(); g.moveTo(-12, y0 + 1); g.lineTo(-17, y0 + 44); g.moveTo(12, y0 + 1); g.lineTo(-9, y0 + 44); g.stroke();
        g.fillStyle = '#ffffff'; g.strokeStyle = '#111'; g.lineWidth = L * 0.55;
        rr(g, -27, y0 + 43, 20, 25, 3); g.fill(); g.stroke();
        g.fillStyle = c.lanyard; g.fillRect(-27 + L * 0.3, y0 + 46, 20 - L * 0.6, 5);
        g.fillStyle = '#9aa3ad'; g.fillRect(-23, y0 + 56, 12, 2.5); g.fillRect(-23, y0 + 61, 8, 2.5);
      }
      // tie
      if (c.tie) {
        g.lineWidth = L * 0.65; g.strokeStyle = '#111';
        const tx = 6;
        g.fillStyle = c.tie;
        g.beginPath(); g.moveTo(tx - 7, y0 + 1); g.lineTo(tx + 7, y0 + 1); g.lineTo(tx + 5, y0 + 11); g.lineTo(tx - 5, y0 + 11); g.closePath(); g.fill(); g.stroke();
        g.beginPath(); g.moveTo(tx - 5, y0 + 11); g.lineTo(tx + 5, y0 + 11); g.lineTo(tx + 9, y0 + 52); g.lineTo(tx, y0 + 62); g.lineTo(tx - 9, y0 + 52); g.closePath(); g.fill(); g.stroke();
        g.strokeStyle = c.tieDark; g.lineWidth = 2.2;
        g.beginPath(); g.moveTo(tx - 4, y0 + 24); g.lineTo(tx + 6, y0 + 18); g.moveTo(tx - 6, y0 + 38); g.lineTo(tx + 7, y0 + 31); g.stroke();
      }
    } else if (c.type === 'crush') {
      // blouse collar, cardigan opening, buttons, lanyard
      g.fillStyle = '#ffffff'; g.strokeStyle = '#111'; g.lineWidth = L * 0.6;
      g.beginPath(); g.moveTo(-12, y0 - 1); g.lineTo(0, y0 + 13); g.lineTo(12, y0 - 1); g.lineTo(5, y0 + 26); g.lineTo(-5, y0 + 26); g.closePath(); g.fill();
      g.beginPath(); g.moveTo(-12, y0 - 1); g.lineTo(-3, y0 + 14); g.lineTo(-15, y0 + 12); g.closePath(); g.fill(); g.stroke();
      g.beginPath(); g.moveTo(12, y0 - 1); g.lineTo(3, y0 + 14); g.lineTo(15, y0 + 12); g.closePath(); g.fill(); g.stroke();
      g.strokeStyle = c.topDark; g.lineWidth = 2.4;
      g.beginPath(); g.moveTo(-5, y0 + 26); g.lineTo(-2, k.hipY - 14); g.moveTo(5, y0 + 26); g.lineTo(2, k.hipY - 14); g.stroke();
      g.fillStyle = '#fff6e0';
      for (const yy of [y0 + 34, y0 + 46]) { g.beginPath(); g.arc(4.5, yy, 2.4, 0, 7); g.fill(); }
      if (c.lanyard) {
        g.strokeStyle = c.lanyard; g.lineWidth = 2.8;
        g.beginPath(); g.moveTo(-11, y0 + 1); g.lineTo(-17, y0 + 36); g.moveTo(11, y0 + 1); g.lineTo(-10, y0 + 36); g.stroke();
        g.fillStyle = '#ffffff'; g.strokeStyle = '#111'; g.lineWidth = L * 0.5;
        rr(g, -25, y0 + 35, 17, 21, 3); g.fill(); g.stroke();
        g.fillStyle = c.lanyard; g.fillRect(-25 + L * 0.25, y0 + 38, 17 - L * 0.5, 4);
      }
    } else if (c.type === 'rival') {
      // open collar
      g.strokeStyle = 'rgba(0,0,0,0.35)'; g.lineWidth = 2.5;
      g.beginPath(); g.moveTo(-14, y0 + 2); g.lineTo(0, y0 + 20); g.lineTo(14, y0 + 2); g.stroke();
    }
  }

  function rr(g, x, y, w, h, r) {
    g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r);
    g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath();
  }
  DL.rr = rr;

  // ---------------------------------------------------------------- heads and faces
  function detailsHead(g, c, k, L, st) {
    const [hx, hy] = k.head, hr = k.hr;
    const toks = String(st.face || '').split('+').map(s => s.trim()).filter(Boolean);
    const eyes = toks.find(t => DL.FACE_EXTRAS.indexOf(t) < 0) || (c.type === 'crush' ? 'stare' : c.type === 'rival' ? 'smug' : 'normal');
    const has = t => toks.indexOf(t) >= 0;
    const look = eyes === 'glance' || eyes === 'side' ? 0.28 : 0.13;
    g.lineCap = 'round'; g.lineJoin = 'round';
    if (c.type === 'crush') {
      if (st.back) { hairDetailsBack(g, c, k, L); return; }
      const ex = hx + hr * look * 0.8, ey = hy + hr * 0.16, sp = hr * 0.5;
      if (has('blush')) blush(g, ex, ey + hr * 0.3, sp - hr * 0.06, hr, true);
      crushEyes(g, eyes, ex, ey, sp, hr, L);
      // mouth
      const my = hy + hr * 0.6, mx = hx + hr * look * 0.9;
      g.strokeStyle = '#111'; g.lineWidth = L * 0.7;
      if (has('smile') || eyes === 'soft') { g.beginPath(); g.arc(mx, my - hr * 0.08, hr * 0.1, 0.25 * Math.PI, 0.75 * Math.PI); g.stroke(); }
      else if (has('gasp')) { g.fillStyle = '#4a1f24'; g.beginPath(); g.ellipse(mx, my, hr * 0.06, hr * 0.08, 0, 0, 7); g.fill(); g.stroke(); }
      else if (has('frown') || eyes === 'sad') { g.beginPath(); g.arc(mx, my + hr * 0.1, hr * 0.08, 1.2 * Math.PI, 1.8 * Math.PI); g.stroke(); }
      else { g.beginPath(); g.moveTo(mx - hr * 0.06, my); g.lineTo(mx + hr * 0.06, my); g.stroke(); }
      hairFront(g, c, k, L);
    } else {
      if (st.back) {
        if (c.tuft) tuft(g, hx, hy, hr, L);
        if (c.type === 'rival') pomp(g, c, hx, hy, hr, L, true);
        return;
      }
      const ex = hx + hr * look, ey = hy - hr * 0.02, sp = hr * 0.34;
      if (has('blush')) blush(g, ex, ey + hr * 0.34, sp + hr * 0.06, hr, false);
      if (c.type === 'rival') rivalFace(g, eyes, ex, ey, sp, hr, L, toks);
      else dashEyes(g, eyes, ex, ey, sp, hr, L);
      if (c.type !== 'rival') {
        const mx = ex, my = hy + hr * 0.5;
        g.strokeStyle = '#111'; g.lineWidth = L * 0.7;
        if (has('smile') || eyes === 'happy') { g.beginPath(); g.arc(mx, my - hr * 0.1, hr * 0.12, 0.2 * Math.PI, 0.8 * Math.PI); g.stroke(); }
        else if (has('gasp')) { g.fillStyle = '#3a1a1a'; g.beginPath(); g.ellipse(mx, my, hr * 0.07, hr * 0.09, 0, 0, 7); g.fill(); g.stroke(); }
        else if (has('frown') || eyes === 'sad') { g.beginPath(); g.arc(mx, my + hr * 0.1, hr * 0.09, 1.2 * Math.PI, 1.8 * Math.PI); g.stroke(); }
      }
      if (c.glasses) glasses(g, ex, ey, sp, hr, L);
      if (c.tuft) tuft(g, hx, hy, hr, L);
      if (c.type === 'rival') pomp(g, c, hx, hy, hr, L, false);
    }
    if (has('nervous')) nervous(g, hx, hy, hr, L, st.t || 0);
    if (has('sweat')) sweat(g, hx, hy, hr, L);
  }

  function dashEyes(g, eyes, ex, ey, sp, hr, L) {
    g.fillStyle = '#111'; g.strokeStyle = '#111';
    const w = hr * 0.1, h = hr * 0.3;
    for (const sx of [-1, 1]) {
      const x = ex + sx * sp / 2;
      if (eyes === 'happy') { g.lineWidth = L * 0.9; g.beginPath(); g.arc(x, ey + h * 0.15, hr * 0.1, 1.15 * Math.PI, 1.85 * Math.PI); g.stroke(); }
      else if (eyes === 'shut' || eyes === 'sleepy') { g.lineWidth = L * 0.9; g.beginPath(); g.moveTo(x - hr * 0.09, ey + h * 0.1); g.lineTo(x + hr * 0.09, ey + h * 0.1); g.stroke(); }
      else if (eyes === 'heart') heart(g, x, ey, hr * 0.15, '#e8344e', L * 0.6);
      else if (eyes === 'dizzy') spiral(g, x, ey, hr * 0.12, L * 0.6);
      else if (eyes === 'wide') { g.beginPath(); g.ellipse(x, ey, w * 0.95, h * 0.68, 0, 0, 7); g.fill(); g.fillStyle = '#fff'; g.beginPath(); g.arc(x - w * 0.2, ey - h * 0.3, w * 0.32, 0, 7); g.fill(); g.fillStyle = '#111'; }
      else if (eyes === 'look_up') { capsule(g, x + hr * 0.03, ey - h * 0.35, w, h * 0.85); }
      else if (eyes === 'sad') { capsule(g, x, ey + h * 0.1, w, h * 0.7); g.lineWidth = L * 0.6; g.beginPath(); g.moveTo(x + sx * hr * 0.1, ey - h * 0.5); g.lineTo(x - sx * hr * 0.04, ey - h * 0.72); g.stroke(); }
      else capsule(g, x, ey, w, h);
    }
  }
  function capsule(g, x, y, w, h) {
    g.beginPath(); g.moveTo(x - w / 2, y - h / 2 + w / 2); g.arc(x, y - h / 2 + w / 2, w / 2, Math.PI, 0);
    g.lineTo(x + w / 2, y + h / 2 - w / 2); g.arc(x, y + h / 2 - w / 2, w / 2, 0, Math.PI); g.closePath(); g.fill();
  }
  function glasses(g, ex, ey, sp, hr, L) {
    g.strokeStyle = '#111'; g.lineWidth = L * 0.55;
    const r = hr * 0.24;
    for (const sx of [-1, 1]) { g.beginPath(); g.arc(ex + sx * sp / 2, ey, r, 0, 7); g.stroke(); }
    g.beginPath(); g.moveTo(ex - sp / 2 + r, ey - r * 0.15); g.quadraticCurveTo(ex, ey - r * 0.45, ex + sp / 2 - r, ey - r * 0.15); g.stroke();
    g.strokeStyle = 'rgba(255,255,255,0.0)';
  }
  function tuft(g, hx, hy, hr, L) {
    g.strokeStyle = '#111'; g.lineWidth = L * 0.75;
    const top = hy - hr * 0.95;
    g.beginPath();
    g.moveTo(hx - hr * 0.12, top + 2); g.quadraticCurveTo(hx - hr * 0.2, top - hr * 0.22, hx - hr * 0.02, top - hr * 0.3);
    g.moveTo(hx + hr * 0.02, top); g.quadraticCurveTo(hx + hr * 0.02, top - hr * 0.26, hx + hr * 0.2, top - hr * 0.3);
    g.moveTo(hx + hr * 0.14, top + 3); g.quadraticCurveTo(hx + hr * 0.24, top - hr * 0.1, hx + hr * 0.34, top - hr * 0.12);
    g.stroke();
  }
  function crushEyes(g, eyes, ex, ey, sp, hr, L) {
    g.fillStyle = '#111'; g.strokeStyle = '#111';
    const w = hr * 0.135, h = hr * 0.2;
    for (const sx of [-1, 1]) {
      const x = ex + sx * sp / 2;
      if (false) {
      } else if (eyes === 'shut' || eyes === 'sleepy') {
        g.lineWidth = L * 0.95; g.beginPath(); g.arc(x, ey - h * 0.2, w * 0.95, 0.15 * Math.PI, 0.85 * Math.PI); g.stroke();
        g.lineWidth = L * 0.5; g.beginPath(); g.moveTo(x + sx * w * 0.85, ey + h * 0.1); g.lineTo(x + sx * w * 1.2, ey + h * 0.28); g.stroke();
      } else if (eyes === 'heart') { heart(g, x, ey, hr * 0.17, '#e8344e', L * 0.6); }
      else if (eyes === 'wide') {
        g.beginPath(); g.ellipse(x, ey, w, h * 1.05, 0, 0, 7); g.fill();
        g.fillStyle = '#fff'; g.beginPath(); g.arc(x - w * 0.3, ey - h * 0.35, w * 0.32, 0, 7); g.fill();
        g.beginPath(); g.arc(x + w * 0.3, ey + h * 0.35, w * 0.14, 0, 7); g.fill(); g.fillStyle = '#111';
        g.lineWidth = L * 0.6; g.beginPath(); g.moveTo(x + sx * w * 0.9, ey - h * 0.85); g.lineTo(x + sx * w * 1.3, ey - h * 1.05); g.stroke();
      } else {
        // the deadpan stare: solid black eyes cut flat by a heavy upper lid, no brows. 'soft' drops the lid a little.
        const lidY = ey - h * (eyes === 'soft' ? 0.22 : eyes === 'sad' ? 0.3 : 0.42), px = eyes === 'side' ? w * 0.35 : 0;
        const tilt = eyes === 'sad' ? -sx * hr * 0.035 : 0;
        g.save();
        g.beginPath(); g.moveTo(x - w * 1.6, lidY - tilt); g.lineTo(x + w * 1.6, lidY + tilt); g.lineTo(x + w * 1.6, ey + h * 2); g.lineTo(x - w * 1.6, ey + h * 2); g.closePath(); g.clip();
        g.beginPath(); g.ellipse(x + px, ey + h * 0.12, w, h * 0.98, 0, 0, 7); g.fill();
        g.fillStyle = 'rgba(255,255,255,0.85)'; g.beginPath(); g.arc(x + px - w * 0.4, ey + h * 0.55, w * 0.16, 0, 7); g.fill(); g.fillStyle = '#111';
        g.restore();
        g.lineWidth = L * 1.05; g.beginPath(); g.moveTo(x - w * 1.15, lidY - tilt * 1.4); g.lineTo(x + w * 1.15, lidY + tilt * 1.4); g.stroke();
      }
    }
  }
  function hairFront(g, c, k, L) {
    const [hx, hy] = k.head, hr = k.hr;
    const p = new Path2D();
    const bang = hy - hr * 0.16, w = hr * 1.04;
    p.moveTo(-w, hy + hr * 0.1);
    p.bezierCurveTo(-w * 1.02, hy - hr * 1.2, w * 1.02, hy - hr * 1.2, w, hy + hr * 0.1);
    p.lineTo(w * 0.86, hy + hr * 0.1);
    p.lineTo(w * 0.8, bang - hr * 0.04);
    // a blunt fringe with two small notches
    p.lineTo(w * 0.42, bang + hr * 0.02); p.lineTo(w * 0.34, bang - hr * 0.1); p.lineTo(w * 0.24, bang + hr * 0.03);
    p.lineTo(-w * 0.22, bang + hr * 0.03); p.lineTo(-w * 0.3, bang - hr * 0.09); p.lineTo(-w * 0.4, bang + hr * 0.02);
    p.lineTo(-w * 0.8, bang - hr * 0.04);
    p.lineTo(-w * 0.86, hy + hr * 0.1);
    p.closePath();
    const lock = sx => { const q = new Path2D();
      q.moveTo(sx * w * 0.98, hy - hr * 0.3); q.lineTo(sx * w * 1.03, hy + hr * 0.9);
      q.quadraticCurveTo(sx * w * 0.94, hy + hr * 0.96, sx * w * 0.84, hy + hr * 0.84); q.lineTo(sx * w * 0.86, hy - hr * 0.3); q.closePath(); return q; };
    const parts = [p, lock(-1), lock(1)];
    g.strokeStyle = '#111'; g.lineWidth = 2 * L * 0.85;
    for (const q of parts) g.stroke(q);
    g.fillStyle = c.hair;
    for (const q of parts) g.fill(q);
    g.strokeStyle = c.hairDark; g.lineWidth = 2.6;
    g.beginPath();
    g.moveTo(-hr * 0.55, bang - hr * 0.02); g.lineTo(-hr * 0.45, bang - hr * 0.34);
    g.moveTo(hr * 0.06, bang + hr * 0.02); g.lineTo(hr * 0.12, bang - hr * 0.3);
    g.moveTo(hr * 0.62, bang - hr * 0.02); g.lineTo(hr * 0.7, bang - hr * 0.28);
    g.moveTo(-w * 0.93, hy + hr * 0.45); g.lineTo(-w * 0.93, hy + hr * 0.8);
    g.moveTo(w * 0.93, hy + hr * 0.45); g.lineTo(w * 0.93, hy + hr * 0.8);
    g.stroke();
    g.strokeStyle = 'rgba(255,255,255,0.55)'; g.lineWidth = 4;
    g.beginPath(); g.arc(hx - hr * 0.05, hy - hr * 0.1, hr * 0.8, 1.2 * Math.PI, 1.42 * Math.PI); g.stroke();
    if (c.clip) star(g, hx + hr * 0.66, hy - hr * 0.55, hr * 0.17, c.clip, L * 0.55);
  }
  function hairDetailsBack(g, c, k, L) {
    const [hx, hy] = k.head, hr = k.hr;
    g.strokeStyle = c.hairDark; g.lineWidth = 2.6;
    g.beginPath(); g.moveTo(hx, hy - hr * 0.9); g.lineTo(hx, hy + hr * 0.85);
    g.moveTo(hx - hr * 0.5, hy - hr * 0.6); g.lineTo(hx - hr * 0.6, hy + hr * 0.85); g.moveTo(hx + hr * 0.5, hy - hr * 0.6); g.lineTo(hx + hr * 0.6, hy + hr * 0.85); g.stroke();
    if (c.clip) star(g, hx + hr * 0.7, hy - hr * 0.5, hr * 0.17, c.clip, L * 0.55);
  }
  function pomp(g, c, hx, hy, hr, L, back) {
    const p = new Path2D();
    p.moveTo(hx - hr * 0.95, hy - hr * 0.25);
    p.bezierCurveTo(hx - hr * 1.1, hy - hr * 1.3, hx + hr * 0.2, hy - hr * 1.55, hx + hr * 1.25, hy - hr * 1.05);
    p.bezierCurveTo(hx + hr * 0.9, hy - hr * 0.95, hx + hr * 0.95, hy - hr * 0.7, hx + hr * 0.6, hy - hr * 0.62);
    p.bezierCurveTo(hx + hr * 0.1, hy - hr * 0.75, hx - hr * 0.6, hy - hr * 0.6, hx - hr * 0.95, hy - hr * 0.25);
    p.closePath();
    g.strokeStyle = '#111'; g.lineWidth = 2 * L * 0.8; g.stroke(p);
    g.fillStyle = c.hair; g.fill(p);
    g.strokeStyle = 'rgba(255,255,255,0.45)'; g.lineWidth = 3.5;
    g.beginPath(); g.moveTo(hx - hr * 0.5, hy - hr * 0.85); g.quadraticCurveTo(hx + hr * 0.1, hy - hr * 1.25, hx + hr * 0.8, hy - hr * 1.05); g.stroke();
  }
  function rivalFace(g, eyes, ex, ey, sp, hr, L, toks) {
    g.strokeStyle = '#111'; g.fillStyle = '#111';
    for (const sx of [-1, 1]) {
      const x = ex + sx * sp / 2;
      if (eyes === 'shock') { g.fillStyle = '#fff'; g.beginPath(); g.arc(x, ey, hr * 0.15, 0, 7); g.fill(); g.lineWidth = L * 0.6; g.stroke(); g.fillStyle = '#111'; g.beginPath(); g.arc(x, ey, hr * 0.05, 0, 7); g.fill(); }
      else if (eyes === 'dizzy') spiral(g, x, ey, hr * 0.13, L * 0.6);
      else if (eyes === 'sad') { g.lineWidth = L * 0.8; g.beginPath(); g.arc(x, ey + hr * 0.08, hr * 0.1, 1.15 * Math.PI, 1.85 * Math.PI); g.stroke(); }
      else if (eyes === 'normal') capsule(g, x, ey, hr * 0.1, hr * 0.28);
      else {
        // smug half-lidded eyes: level, droopy lids
        g.save(); g.beginPath(); g.rect(x - hr * 0.2, ey + hr * 0.0, hr * 0.4, hr * 0.3); g.clip();
        g.beginPath(); g.ellipse(x, ey + hr * 0.03, hr * 0.095, hr * 0.13, 0, 0, 7); g.fill(); g.restore();
        g.lineWidth = L * 0.85; g.beginPath(); g.moveTo(x - hr * 0.14, ey + hr * 0.0 - sx * 1.2); g.quadraticCurveTo(x, ey - hr * 0.05, x + hr * 0.14, ey + hr * 0.0 + sx * 1.2); g.stroke();
      }
    }
    const mx = ex + hr * 0.05, my = ey + hr * 0.45;
    if (eyes === 'smug' || eyes === 'grin') {
      const p = new Path2D(); p.moveTo(mx - hr * 0.24, my - hr * 0.02); p.quadraticCurveTo(mx, my + hr * 0.26, mx + hr * 0.28, my - hr * 0.1);
      p.quadraticCurveTo(mx + hr * 0.02, my + hr * 0.06, mx - hr * 0.24, my - hr * 0.02); p.closePath();
      g.fillStyle = '#fff'; g.fill(p); g.lineWidth = L * 0.6; g.stroke(p);
      g.lineWidth = 1.4; g.beginPath(); for (const f of [-0.06, 0.08]) { g.moveTo(mx + hr * f, my + hr * 0.02); g.lineTo(mx + hr * f, my + hr * 0.1); } g.stroke();
    } else if (eyes === 'shock') { g.fillStyle = '#5a1a1a'; g.beginPath(); g.ellipse(mx, my + hr * 0.05, hr * 0.11, hr * 0.15, 0, 0, 7); g.fill(); g.lineWidth = L * 0.6; g.stroke(); }
    else if (eyes === 'dizzy') { g.lineWidth = L * 0.6; g.beginPath(); g.moveTo(mx - hr * 0.2, my); for (let i = 1; i <= 4; i++) g.lineTo(mx - hr * 0.2 + i * hr * 0.1, my + (i % 2 ? 6 : -6)); g.stroke(); }
    else { g.lineWidth = L * 0.6; g.beginPath(); g.moveTo(mx - hr * 0.12, my); g.lineTo(mx + hr * 0.12, my); g.stroke(); }
  }
  function blush(g, ex, y, sp, hr, crush) {
    for (const sx of [-1, 1]) {
      const x = ex + sx * (sp / 2 + hr * 0.08);
      g.fillStyle = 'rgba(255,120,140,0.35)';
      g.beginPath(); g.ellipse(x, y, hr * 0.17, hr * 0.08, 0, 0, 7); g.fill();
      g.strokeStyle = '#f06a85'; g.lineWidth = 2.2;
      g.beginPath();
      for (let i = -1; i <= 1; i++) { g.moveTo(x + i * hr * 0.09 - hr * 0.035, y + hr * 0.05); g.lineTo(x + i * hr * 0.09 + hr * 0.035, y - hr * 0.05); }
      g.stroke();
    }
  }
  function nervous(g, hx, hy, hr, L, t) {
    g.strokeStyle = '#111'; g.lineWidth = L * 0.6;
    const wob = Math.sin(t * 30) * 2;
    for (let i = 0; i < 3; i++) {
      g.beginPath(); g.arc(hx - hr * 1.0 - i * 9 + wob, hy - hr * 0.1 + i * 4, hr * 0.16 + i * 5, -0.5, 0.5); g.stroke();
    }
  }
  function sweat(g, hx, hy, hr, L) {
    const x = hx + hr * 0.95, y = hy - hr * 0.5;
    g.fillStyle = '#9fd3ff'; g.strokeStyle = '#111'; g.lineWidth = L * 0.5;
    g.beginPath(); g.moveTo(x, y - hr * 0.22); g.bezierCurveTo(x + hr * 0.14, y, x + hr * 0.12, y + hr * 0.12, x, y + hr * 0.12);
    g.bezierCurveTo(x - hr * 0.12, y + hr * 0.12, x - hr * 0.14, y, x, y - hr * 0.22); g.fill(); g.stroke();
  }
  function heart(g, x, y, r, col, lw) {
    g.save(); g.fillStyle = col; g.strokeStyle = '#111'; g.lineWidth = lw;
    g.beginPath(); g.moveTo(x, y + r * 0.9);
    g.bezierCurveTo(x - r * 1.5, y - r * 0.1, x - r * 0.7, y - r * 1.2, x, y - r * 0.35);
    g.bezierCurveTo(x + r * 0.7, y - r * 1.2, x + r * 1.5, y - r * 0.1, x, y + r * 0.9);
    g.fill(); g.stroke(); g.restore();
  }
  function spiral(g, x, y, r, lw) {
    g.strokeStyle = '#111'; g.lineWidth = lw; g.beginPath();
    for (let a = 0; a < Math.PI * 5; a += 0.2) { const rr2 = r * a / (Math.PI * 5); const px = x + Math.cos(a) * rr2, py = y + Math.sin(a) * rr2; if (a === 0) g.moveTo(px, py); else g.lineTo(px, py); }
    g.stroke();
  }
  function star(g, x, y, r, col, lw, rot) {
    g.save(); g.translate(x, y); g.rotate(rot || 0);
    g.beginPath();
    for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, rr2 = i % 2 ? r * 0.48 : r; g.lineTo(Math.cos(a) * rr2, Math.sin(a) * rr2); }
    g.closePath(); g.fillStyle = col; g.fill(); g.strokeStyle = '#111'; g.lineWidth = lw; g.lineJoin = 'round'; g.stroke(); g.restore();
  }
  DL.heart = heart; DL.star = star; DL.spiral = spiral;

  // where a held item sits (local coords) for a pose, and the head top / centre for bubbles and the camera
  DL.anchors = function (c, st) {
    const k = skel(c), H = k.H, pose = st.pose;
    const hand = s => { const sh = s === 'F' ? k.shF : k.shB; return [sh[0] + pose[s].h[0] * H, sh[1] + pose[s].h[1] * H]; };
    return {head: k.head, hr: k.hr, top: [k.head[0], k.head[1] - k.hr * (c.type === 'rival' ? 1.45 : 1.15)], chest: [0, k.shY + 30],
            handF: hand('F'), handB: hand('B'), H: H};
  };
})();
