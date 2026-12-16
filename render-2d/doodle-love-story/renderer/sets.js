// sets.js: the rooms and every prop, drawn in code. World units: the strip is 1080 x 740 at zoom 1,
// the wall meets the floor at y = 470, people stand at y = 640.
(function () {
  const DL = window.DL = window.DL || {};
  const WALL_BASE = 470, FLOOR = 640;
  DL.WALL_BASE = WALL_BASE; DL.FLOOR = FLOOR;
  // props are drawn softer than people: a lighter, thinner line and a soft top-to-bottom shade on every block
  let INK = '#111', SOFT = false;

  function rr(g, x, y, w, h, r) { DL.rr(g, x, y, w, h, r); }
  function box(g, x, y, w, h, fill, L, r) {
    rr(g, x, y, w, h, r || 0); g.fillStyle = fill; g.fill();
    if (SOFT && h > 14) { const gr = g.createLinearGradient(0, y, 0, y + h); gr.addColorStop(0, 'rgba(255,255,255,0.16)'); gr.addColorStop(1, 'rgba(40,30,20,0.13)'); g.fillStyle = gr; g.fill(); }
    g.strokeStyle = INK; g.lineWidth = L; g.stroke();
  }
  function line(g, pts, L, col) { g.strokeStyle = col || INK; g.lineWidth = L; g.beginPath(); pts.forEach((p, i) => i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.stroke(); }
  function vgrad(g, y0, y1, a, b) { const gr = g.createLinearGradient(0, y0, 0, y1); gr.addColorStop(0, a); gr.addColorStop(1, b); return gr; }

  // ---------------------------------------------------------------- rooms
  // each room: wall and floor colours (+ width when wider than 1080). Its default props are listed in scripts/plan.py.
  DL.SETS = {
    office:     {wall: ['#d0c3b8', '#b9aea3'], floor: ['#a1988e', '#8b847a']},
    copy_room:  {wall: ['#cec1b5', '#b5aba0'], floor: ['#9f978d', '#8a8379']},
    hallway:    {wall: ['#d1c5ba', '#bab0a5'], floor: ['#a0988e', '#8a8379'], width: 1800},
    break_room: {wall: ['#d2c5b8', '#bbafa3'], floor: ['#a39a90', '#8c857b']},
    lobby:      {wall: ['#cbbfb4', '#b3a99e'], floor: ['#9c948a', '#857e75']},
    elevator:   {wall: ['#cdc1b6', '#b6aca1'], floor: ['#9e968c', '#888178']},
    lift:       {wall: ['#d3d6d8', '#aeb3b7'], floor: ['#8f8a84', '#79746e']},
    street:     {sky: true, wall: ['#55607a', '#8a8fa0'], floor: ['#7e8087', '#66686e']},
    desk_top:   {wall: ['#cfc2b8', '#c5baaf'], floor: ['#c79f74', '#b08960'], base: 430},
    plain:      {wall: ['#d0c3b8', '#b9aea3'], floor: ['#a1988e', '#8b847a']},
  };

  DL.drawRoom = function (g, name, view, L) {
    const R = DL.SETS[name] || DL.SETS.plain;
    const base = R.base || WALL_BASE;
    const x0 = view.x0 - 20, x1 = view.x1 + 20, y0 = view.y0 - 20, y1 = view.y1 + 20;
    g.fillStyle = vgrad(g, 0, base, R.wall[0], R.wall[1]);
    g.fillRect(x0, Math.min(y0, 0), x1 - x0, base - Math.min(y0, 0));
    if (y0 < 0) { g.fillStyle = R.wall[0]; g.fillRect(x0, y0, x1 - x0, -y0 + 1); }
    g.fillStyle = vgrad(g, base, 740, R.floor[0], R.floor[1]);
    g.fillRect(x0, base, x1 - x0, Math.max(y1, 760) - base);
    // the floor line
    g.strokeStyle = 'rgba(70,62,55,0.85)'; g.lineWidth = L * 0.55;
    g.beginPath(); g.moveTo(x0, base); g.lineTo(x1, base); g.stroke();
    // a soft band of shade along the bottom of the wall
    g.fillStyle = vgrad(g, base - 60, base, 'rgba(60,50,40,0)', 'rgba(60,50,40,0.10)');
    g.fillRect(x0, base - 60, x1 - x0, 60);
  };

  // ---------------------------------------------------------------- props
  // (x, y) is the bottom centre of the prop in world units; s scales it; flip mirrors it.
  const P = {};
  DL.PROPS = P;
  DL.drawProp = function (g, pr, L, t) {
    const f = P[pr.type];
    if (!f) return;
    g.save();
    g.translate(pr.x, pr.y == null ? (f.y || FLOOR) : pr.y);
    const s = pr.s || 1;
    g.scale(s * (pr.flip ? -1 : 1), s);
    if (pr.rot) g.rotate(pr.rot * Math.PI / 180);
    g.lineJoin = 'round'; g.lineCap = 'round';
    INK = pr.ink || 'rgba(34,28,24,0.78)'; SOFT = pr.soft !== false;
    try { f(g, pr, L * 0.62 / s, t || 0); } finally { INK = '#111'; SOFT = false; }
    g.restore();
  };

  P.window = function (g, o, L) {
    const w = o.w || 600, h = o.h || 250;
    g.fillStyle = vgrad(g, -h, 0, '#a9d6ef', '#e5f4fa');
    rr(g, -w / 2, -h, w, h, 6); g.fill();
    g.save(); rr(g, -w / 2, -h, w, h, 6); g.clip();
    // far city
    g.fillStyle = '#c9dbe6';
    const bs = [[-0.48, 0.5], [-0.36, 0.72], [-0.25, 0.42], [-0.12, 0.62], [0.0, 0.8], [0.12, 0.5], [0.24, 0.68], [0.36, 0.45], [0.46, 0.6]];
    for (const [fx, fh] of bs) g.fillRect(fx * w, -h * fh * 0.62, w * 0.1, h * fh);
    g.fillStyle = '#b5cbd9';
    for (const [fx, fh] of bs) g.fillRect(fx * w + w * 0.05, -h * fh * 0.4, w * 0.08, h);
    // clouds
    g.fillStyle = 'rgba(255,255,255,0.9)';
    for (const [cx, cy, r] of [[-0.3, 0.75, 0.07], [-0.24, 0.72, 0.09], [-0.17, 0.76, 0.06], [0.22, 0.82, 0.06], [0.28, 0.8, 0.08]]) { g.beginPath(); g.arc(cx * w, -h * cy, r * w * 0.6, 0, 7); g.fill(); }
    // glass shine
    g.strokeStyle = 'rgba(255,255,255,0.55)'; g.lineWidth = 10;
    g.beginPath(); g.moveTo(-w * 0.1, -h); g.lineTo(-w * 0.3, 0); g.moveTo(-w * 0.02, -h); g.lineTo(-w * 0.22, 0); g.stroke();
    g.restore();
    // frame and mullions
    g.strokeStyle = INK; g.lineWidth = L * 0.8; rr(g, -w / 2, -h, w, h, 6); g.stroke();
    g.fillStyle = '#f2efe9';
    const n = Math.max(2, Math.round(w / 260));
    for (let i = 1; i < n; i++) { const x = -w / 2 + i * w / n; g.fillRect(x - 5, -h, 10, h); g.strokeRect(x - 5, -h, 10, h); }
    box(g, -w / 2 - 12, -8, w + 24, 16, '#f2efe9', L * 0.7, 3);
  };
  P.window.y = 400;

  P.desk = function (g, o, L) {
    // monitor
    box(g, -70, -228, 140, 92, '#3b3f48', L * 0.8, 8);
    g.fillStyle = '#6fa8c9'; rr(g, -60, -220, 120, 74, 4); g.fill();
    g.fillStyle = 'rgba(255,255,255,0.35)'; g.fillRect(-52, -210, 60, 8); g.fillRect(-52, -196, 86, 6); g.fillRect(-52, -184, 40, 6);
    box(g, -10, -138, 20, 24, '#4a4f59', L * 0.6);
    box(g, -34, -116, 68, 8, '#4a4f59', L * 0.6, 3);
    // top and legs
    box(g, -130, -108, 260, 18, '#c99f73', L * 0.8, 4);
    box(g, -118, -92, 14, 92, '#a9825b', L * 0.7);
    box(g, 104, -92, 14, 92, '#a9825b', L * 0.7);
    box(g, 50, -92, 64, 70, '#b88f66', L * 0.7, 3);
    line(g, [[56, -58], [108, -58]], L * 0.5);
    // keyboard and mug
    box(g, -50, -116, 80, 8, '#e8e8e8', L * 0.5, 2);
    P.mug(g, {}, L * 1.4, 0, 90, -108, 0.8);
  };
  P.desk.y = 560;

  P.monitor = function (g, o, L) {
    box(g, -110, -200, 220, 140, '#3b3f48', L * 0.8, 10);
    g.fillStyle = '#6fa8c9'; rr(g, -98, -188, 196, 116, 5); g.fill();
    g.fillStyle = 'rgba(255,255,255,0.35)'; g.fillRect(-84, -172, 100, 12); g.fillRect(-84, -150, 140, 9); g.fillRect(-84, -132, 70, 9);
    box(g, -14, -62, 28, 40, '#4a4f59', L * 0.6);
    box(g, -52, -24, 104, 12, '#4a4f59', L * 0.6, 4);
  };

  P.chair = function (g, o, L) {
    box(g, -38, -168, 76, 86, '#4b505c', L * 0.8, 14);
    box(g, -44, -86, 88, 18, '#4b505c', L * 0.8, 6);
    box(g, -6, -68, 12, 46, '#33363e', L * 0.6);
    line(g, [[-40, -10], [40, -10]], L * 0.9);
    for (const x of [-40, 0, 40]) { g.fillStyle = '#222'; g.beginPath(); g.arc(x, -5, 6, 0, 7); g.fill(); }
  };

  P.plant = function (g, o, L) {
    const lv = [[-38, -128, -0.6], [-14, -162, -0.15], [16, -150, 0.3], [38, -118, 0.75], [-30, -98, -1.0], [30, -95, 1.05], [0, -120, 0]];
    for (const [x, y, a] of lv) {
      g.save(); g.translate(x * 0.4, -70); g.rotate(a);
      g.beginPath(); g.ellipse(0, (y + 70) * 0.55, 15, Math.abs(y + 70) * 0.55, 0, 0, 7);
      g.fillStyle = a > 0.2 ? '#5fa463' : '#71b874'; g.fill(); g.strokeStyle = INK; g.lineWidth = L * 0.6; g.stroke();
      g.restore();
    }
    g.beginPath(); g.moveTo(-36, -72); g.lineTo(36, -72); g.lineTo(28, 0); g.lineTo(-28, 0); g.closePath();
    g.fillStyle = '#d17a52'; g.fill(); g.strokeStyle = INK; g.lineWidth = L * 0.8; g.stroke();
    box(g, -40, -80, 80, 14, '#c06b45', L * 0.7, 3);
  };
  P.plant.y = 580;

  P.clock = function (g, o, L, t) {
    g.beginPath(); g.arc(0, 0, 44, 0, 7); g.fillStyle = '#f7f5f0'; g.fill(); g.strokeStyle = INK; g.lineWidth = L * 0.8; g.stroke();
    g.lineWidth = 3; for (let i = 0; i < 12; i++) { const a = i * Math.PI / 6; g.beginPath(); g.moveTo(Math.cos(a) * 34, Math.sin(a) * 34); g.lineTo(Math.cos(a) * 39, Math.sin(a) * 39); g.stroke(); }
    const m = (o.time || 3) * Math.PI / 6 - Math.PI / 2, mm = t * 0.5 - Math.PI / 2;
    g.lineWidth = L * 0.6; line(g, [[0, 0], [Math.cos(m) * 20, Math.sin(m) * 20]], L * 0.6); line(g, [[0, 0], [Math.cos(mm) * 30, Math.sin(mm) * 30]], L * 0.45);
  };
  P.clock.y = 170;

  P.board = function (g, o, L) {
    box(g, -120, -90, 240, 180, '#c99a62', L * 0.8, 6);
    g.fillStyle = '#d9ad74'; rr(g, -108, -78, 216, 156, 4); g.fill();
    const notes = [[-80, -50, '#ffffff', -0.08], [-10, -55, '#fff1a8', 0.06], [60, -40, '#cfe9ff', -0.05], [-60, 25, '#ffd6dc', 0.07], [30, 30, '#ffffff', -0.04]];
    for (const [x, y, c, a] of notes) {
      g.save(); g.translate(x, y); g.rotate(a);
      box(g, -26, -22, 52, 48, c, L * 0.45, 2);
      g.fillStyle = 'rgba(0,0,0,0.25)'; g.fillRect(-18, -8, 36, 3); g.fillRect(-18, 0, 30, 3); g.fillRect(-18, 8, 24, 3);
      g.fillStyle = '#e0453a'; g.beginPath(); g.arc(0, -18, 4.5, 0, 7); g.fill();
      g.restore();
    }
  };
  P.board.y = 330;

  P.shelf = function (g, o, L) {
    box(g, -90, -300, 180, 300, '#d8cfc3', L * 0.8, 4);
    for (const y of [-200, -100]) box(g, -90, y - 6, 180, 12, '#c3b8aa', L * 0.6);
    const items = [[-70, -292, 30, 86, '#4f7bc4'], [-38, -284, 26, 78, '#e2a838'], [-10, -290, 30, 84, '#6aab6e'], [30, -262, 52, 56, '#f2efe8'],
                   [-72, -188, 56, 80, '#c7a06e'], [-10, -170, 70, 62, '#f2efe8'], [-70, -90, 140, 86, '#c7a06e']];
    for (const [x, y, w, h, c] of items) box(g, x, y + (86 - h) * 0, w, h, c, L * 0.55, 2);
    g.fillStyle = 'rgba(0,0,0,0.25)'; g.fillRect(-60, -60, 40, 6); g.fillRect(-60, -150, 30, 6);
  };
  P.shelf.y = 575;

  P.copier = function (g, o, L, t) {
    // body
    box(g, -125, -250, 250, 250, '#e6e4df', L * 0.9, 10);
    g.fillStyle = '#d4d1ca'; rr(g, 70, -246, 52, 244, 6); g.fill();
    // drawers
    box(g, -110, -150, 170, 60, '#dcd9d2', L * 0.6, 5); box(g, -110, -82, 170, 66, '#dcd9d2', L * 0.6, 5);
    box(g, -50, -128, 50, 10, '#9d9a93', L * 0.45, 4); box(g, -50, -56, 50, 10, '#9d9a93', L * 0.45, 4);
    // lid and scanner
    box(g, -130, -290, 260, 40, '#b9b6af', L * 0.9, 8);
    // control panel
    box(g, 40, -312, 96, 30, '#8d8a84', L * 0.8, 6);
    g.fillStyle = '#7fd6c8'; rr(g, 50, -306, 40, 18, 3); g.fill();
    const lit = o.state === 'printing' ? (Math.sin(t * 18) > 0) : true;
    g.fillStyle = lit ? '#3fcf6a' : '#1f7a3c'; g.beginPath(); g.arc(112, -297, 9, 0, 7); g.fill(); g.strokeStyle = INK; g.lineWidth = L * 0.45; g.stroke();
    // output tray with paper
    g.beginPath(); g.moveTo(-125, -205); g.lineTo(-190, -190); g.lineTo(-188, -178); g.lineTo(-125, -186); g.closePath();
    g.fillStyle = '#c8c5be'; g.fill(); g.strokeStyle = INK; g.lineWidth = L * 0.7; g.stroke();
    g.fillStyle = '#ffffff';
    g.beginPath(); g.moveTo(-128, -212); g.lineTo(-182, -198); g.lineTo(-180, -192); g.lineTo(-126, -205); g.closePath(); g.fill(); g.lineWidth = L * 0.4; g.stroke();
    // feet
    box(g, -112, -4, 28, 8, '#555', L * 0.5); box(g, 84, -4, 28, 8, '#555', L * 0.5);
  };
  P.copier.y = 600;

  // a wall sign with a word or two on it, so a wide shot says where we are (o.text, lowercase or Title Case)
  P.sign = function (g, o, L) {          // a framed chalk board on the wall
    const txt = String(o.text || 'office'), fs = o.size || 54;
    g.font = '400 ' + fs + 'px "Patrick Hand"';
    const tw = g.measureText(txt).width, w = tw + 90, h = fs + 56;
    box(g, -w / 2 + 7, -h + 7, w, h, 'rgba(60,50,40,0.16)', 0.001, 6);
    box(g, -w / 2, -h, w, h, o.frame || '#a9805a', L * 0.75, 6);
    box(g, -w / 2 + 13, -h + 13, w - 26, h - 26, o.color || '#4a5751', L * 0.45, 3);
    g.fillStyle = o.ink || '#f3efe6'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText(txt, 0, -h / 2 + 3);
    g.fillStyle = 'rgba(243,239,230,0.35)';
    g.fillRect(w / 2 - 58, -24, 26, 7);       // a bit of chalk on the ledge
  };
  P.sign.y = 340;

  P.door = function (g, o, L) {
    box(g, -78, -300, 156, 300, '#e9e4dc', L * 0.8, 4);
    box(g, -64, -288, 128, 288, o.color || '#b98a5e', L * 0.7, 3);
    box(g, -50, -270, 100, 110, '#a87b51', L * 0.5, 3);
    box(g, -50, -140, 100, 120, '#a87b51', L * 0.5, 3);
    g.fillStyle = '#e8c35a'; g.beginPath(); g.arc(44, -150, 8, 0, 7); g.fill(); g.strokeStyle = INK; g.lineWidth = L * 0.5; g.stroke();
  };
  P.door.y = 545;

  P.glass_door = function (g, o, L) {
    box(g, -150, -330, 300, 330, '#9aa1a8', L * 0.9, 4);
    for (const sx of [-1, 1]) {
      const x = sx < 0 ? -136 : 4;
      g.fillStyle = vgrad(g, -318, 0, '#cfe9f4', '#eef7fa'); g.fillRect(x, -318, 132, 318);
      g.save(); g.beginPath(); g.rect(x, -318, 132, 318); g.clip();
      g.fillStyle = '#c4d6e0'; g.fillRect(x, -120, 132, 40); g.fillStyle = '#b3c7d2'; g.fillRect(x + 20, -200, 40, 120); g.fillRect(x + 80, -170, 30, 90);
      g.fillStyle = 'rgba(255,255,255,0.75)'; g.beginPath(); g.moveTo(x + 30, -318); g.lineTo(x + 60, -318); g.lineTo(x - 10, 0); g.lineTo(x - 40, 0); g.fill();
      g.restore();
      g.strokeStyle = INK; g.lineWidth = L * 0.6; g.strokeRect(x, -318, 132, 318);
      box(g, sx < 0 ? -26 : 14, -190, 12, 70, '#7c838a', L * 0.5, 4);
    }
  };
  P.glass_door.y = 560;

  P.exit_sign = function (g, o, L) {
    box(g, -60, -24, 120, 48, '#3fbf6b', L * 0.7, 5);
    g.fillStyle = '#ffffff';
    g.beginPath(); g.moveTo(-34, -6); g.lineTo(6, -6); g.lineTo(6, -16); g.lineTo(34, 0); g.lineTo(6, 16); g.lineTo(6, 6); g.lineTo(-34, 6); g.closePath(); g.fill();
  };
  P.exit_sign.y = 150;

  P.cooler = function (g, o, L) {
    box(g, -40, -150, 80, 150, '#f2f0ec', L * 0.8, 6);
    box(g, -26, -120, 52, 20, '#d5d2cc', L * 0.5, 3);
    g.fillStyle = '#e04848'; g.fillRect(-16, -112, 10, 8); g.fillStyle = '#3b82d6'; g.fillRect(6, -112, 10, 8);
    g.beginPath(); g.moveTo(-34, -150); g.lineTo(-34, -232); g.quadraticCurveTo(-34, -250, -16, -252); g.lineTo(16, -252); g.quadraticCurveTo(34, -250, 34, -232); g.lineTo(34, -150); g.closePath();
    g.fillStyle = 'rgba(120,190,240,0.75)'; g.fill(); g.strokeStyle = INK; g.lineWidth = L * 0.8; g.stroke();
    g.strokeStyle = 'rgba(255,255,255,0.7)'; g.lineWidth = 6; line(g, [[-20, -235], [-20, -165]], 6, 'rgba(255,255,255,0.7)');
  };
  P.cooler.y = 560;

  P.counter = function (g, o, L) {
    const w = o.w || 500;
    box(g, -w / 2, -150, w, 150, '#e2d8cb', L * 0.85, 4);
    box(g, -w / 2 - 10, -162, w + 20, 18, '#9c8f82', L * 0.8, 4);
    const n = Math.max(2, Math.round(w / 140));
    for (let i = 0; i < n; i++) { const x = -w / 2 + 14 + i * (w - 28) / n; box(g, x, -130, (w - 28) / n - 10, 110, '#d8cdbf', L * 0.5, 4); box(g, x + ((w - 28) / n - 10) / 2 - 14, -120, 28, 7, '#8d8378', L * 0.4, 3); }
  };
  P.counter.y = 600;

  P.coffee_machine = function (g, o, L) {
    box(g, -55, -150, 110, 150, '#3e3a37', L * 0.85, 8);
    box(g, -42, -136, 84, 40, '#5b5652', L * 0.5, 5);
    g.fillStyle = '#ffb347'; g.beginPath(); g.arc(-22, -116, 6, 0, 7); g.fill(); g.fillStyle = '#7fd6c8'; g.fillRect(-6, -124, 36, 16);
    box(g, -20, -82, 40, 14, '#77716c', L * 0.5, 3);
    box(g, -40, -12, 80, 12, '#77716c', L * 0.5, 3);
  };
  P.coffee_machine.y = 450;

  P.fridge = function (g, o, L) {
    box(g, -70, -330, 140, 330, '#eef0f2', L * 0.85, 10);
    line(g, [[-70, -210], [70, -210]], L * 0.7);
    box(g, 44, -300, 10, 60, '#a9b0b8', L * 0.5, 4); box(g, 44, -190, 10, 90, '#a9b0b8', L * 0.5, 4);
    g.fillStyle = '#ffd6dc'; g.fillRect(-40, -290, 30, 26); g.fillStyle = '#fff1a8'; g.fillRect(-2, -280, 26, 24);
  };
  P.fridge.y = 575;

  P.elevator = function (g, o, L) {
    box(g, -170, -340, 340, 340, '#9ea3a8', L * 0.9, 4);
    const open = Math.max(0, Math.min(1, o.open || 0));
    g.fillStyle = '#4a4e55'; g.fillRect(-150, -320, 300, 320);
    for (const sx of [-1, 1]) {
      const w = 150 * (1 - open);
      const x = sx < 0 ? -150 : 150 - w;
      g.fillStyle = vgrad(g, -320, 0, '#d9dde1', '#b6bcc2'); g.fillRect(x, -320, w, 320);
      g.strokeStyle = INK; g.lineWidth = L * 0.6; g.strokeRect(x, -320, w, 320);
    }
    box(g, 190, -200, 34, 70, '#c9cdd1', L * 0.6, 4);
    g.fillStyle = '#ffcf4a'; g.beginPath(); g.arc(207, -178, 7, 0, 7); g.fill(); g.fillStyle = '#ddd'; g.beginPath(); g.arc(207, -152, 7, 0, 7); g.fill();
    box(g, -50, -390, 100, 34, '#2d2f33', L * 0.7, 5);
    g.fillStyle = '#ff8a3d'; g.beginPath(); g.moveTo(-30, -366); g.lineTo(-18, -382); g.lineTo(-6, -366); g.closePath(); g.fill();
    g.fillRect(8, -382, 6, 16); g.fillRect(20, -382, 14, 5); g.fillRect(20, -376, 14, 4); g.fillRect(20, -371, 14, 5);
  };
  P.elevator.y = 555;

  P.buttons = function (g, o, L) {        // the floor-button panel inside a lift; o.lit = the floor that glows
    const n = o.floors || 8, rows = Math.ceil(n / 2), h = 70 + rows * 44;
    box(g, -48, -h, 96, h, '#c3c8cc', L * 0.7, 8);
    box(g, -34, -h + 12, 68, 30, '#2d2f33', L * 0.5, 4);
    g.fillStyle = '#ff9a4a'; g.font = '400 24px "Patrick Hand"'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText(String(o.floor != null ? o.floor : (o.lit || 1)), 0, -h + 28);
    for (let i = 0; i < n; i++) {
      const col = i % 2, row = Math.floor(i / 2), fl = i + 1;
      const x = col ? 18 : -18, y = -24 - (rows - 1 - row) * 44 - 8;
      const on = (Array.isArray(o.lit) ? o.lit : [o.lit]).includes(fl);
      g.beginPath(); g.arc(x, y, 14, 0, 7); g.fillStyle = on ? '#ffd45c' : '#e9ecee'; g.fill();
      g.strokeStyle = INK; g.lineWidth = L * 0.5; g.stroke();
      g.fillStyle = '#3a3a3a'; g.font = '400 18px "Patrick Hand"'; g.fillText(String(fl), x, y + 1);
    }
  };
  P.buttons.y = 430;

  P.rail = function (g, o, L) {           // a handrail along the lift wall
    const w = o.w || 900;
    box(g, -w / 2, -12, w, 12, '#d7dbde', L * 0.6, 6);
    for (const x of [-w / 2 + 30, w / 2 - 30]) box(g, x - 5, 0, 10, 24, '#b9bec2', L * 0.5, 2);
  };
  P.rail.y = 420;

  P.lift_doors = function (g, o, L) {     // the doors seen from inside the lift
    const open = Math.max(0, Math.min(1, o.open || 0)), W2 = 170;
    g.fillStyle = '#4a4e55'; g.fillRect(-W2, -360, W2 * 2, 360);
    for (const sx of [-1, 1]) {
      const w = W2 * (1 - open), x = sx < 0 ? -W2 : W2 - w;
      g.fillStyle = vgrad(g, -360, 0, '#dfe3e6', '#b9bfc4'); g.fillRect(x, -360, w, 360);
      g.strokeStyle = INK; g.lineWidth = L * 0.6; g.strokeRect(x, -360, w, 360);
    }
    box(g, -W2 - 16, -376, W2 * 2 + 32, 16, '#a9aeb3', L * 0.6, 3);
  };
  P.lift_doors.y = 560;

  P.bench = function (g, o, L) {
    box(g, -110, -70, 220, 20, '#b98a5e', L * 0.75, 4);
    box(g, -110, -112, 220, 18, '#b98a5e', L * 0.75, 4);
    box(g, -96, -52, 12, 52, '#55585e', L * 0.6); box(g, 84, -52, 12, 52, '#55585e', L * 0.6);
  };
  P.bench.y = 590;

  P.lamp = function (g, o, L) {
    box(g, -8, -420, 16, 420, '#3d4049', L * 0.7);
    box(g, -46, -450, 92, 36, '#3d4049', L * 0.8, 8);
    g.fillStyle = 'rgba(255,226,150,0.25)'; g.beginPath(); g.moveTo(-40, -416); g.lineTo(40, -416); g.lineTo(140, 0); g.lineTo(-140, 0); g.fill();
    g.fillStyle = '#ffe9a6'; rr(g, -36, -420, 72, 10, 3); g.fill();
  };
  P.lamp.y = 600;

  P.buildings = function (g, o, L) {
    const blocks = [[-560, 300, 170], [-400, 380, 150], [-260, 260, 190], [-80, 420, 170], [90, 300, 160], [240, 360, 200], [430, 280, 180], [600, 340, 160]];
    for (const [x, h, w] of blocks) {
      box(g, x, -h, w, h, '#4b5468', L * 0.6);
      g.fillStyle = '#f3d98b';
      for (let yy = -h + 26; yy < -30; yy += 44) for (let xx = x + 18; xx < x + w - 24; xx += 36) if (((xx * 7 + yy * 3) & 5) !== 0) g.fillRect(xx, yy, 16, 20);
    }
  };
  P.buildings.y = 470;

  P.frame = function (g, o, L) {
    box(g, -70, -50, 140, 100, '#f1ece4', L * 0.75, 3);
    const c = o.hue ? ['#f4c7a1', '#9cc7b5'] : ['#a9c6e8', '#e9b8c3'];
    g.fillStyle = c[0]; g.fillRect(-58, -38, 116, 76);
    g.fillStyle = c[1]; g.beginPath(); g.moveTo(-58, 38); g.lineTo(-10, -10); g.lineTo(20, 18); g.lineTo(40, 0); g.lineTo(58, 20); g.lineTo(58, 38); g.fill();
    g.fillStyle = '#fff6d0'; g.beginPath(); g.arc(30, -18, 10, 0, 7); g.fill();
  };
  P.frame.y = 300;

  // ---------------------------------------------------------------- small things (also held in a hand)
  P.mug = function (g, o, L, t, x, y, s) {
    g.save(); if (x != null) { g.translate(x, y); g.scale(s, s); }
    box(g, -16, -34, 32, 34, o.color || '#f4f1ea', L * 0.6, 5);
    g.strokeStyle = INK; g.lineWidth = L * 0.6; g.beginPath(); g.arc(18, -18, 9, -1.2, 1.2); g.stroke();
    g.fillStyle = '#e06f5b'; g.fillRect(-16 + L * 0.3, -22, 32 - L * 0.6, 6);
    if (o.steam) { g.strokeStyle = 'rgba(255,255,255,0.8)'; g.lineWidth = 3; for (const dx of [-6, 6]) { g.beginPath(); g.moveTo(dx, -40); g.bezierCurveTo(dx - 8, -50, dx + 8, -58, dx, -68 - Math.sin(t * 6 + dx) * 3); g.stroke(); } }
    g.restore();
  };
  P.mug.y = 470;

  P.paper = function (g, o, L) {
    // a sheet seen face on; mark: heart | smiley | star | lines | note
    const w = o.w || 70, h = o.h || 92;
    g.save();
    g.fillStyle = 'rgba(0,0,0,0.12)'; g.fillRect(-w / 2 + 4, -h + 4, w, h);
    box(g, -w / 2, -h, w, h, '#ffffff', L * 0.55, 2);
    g.fillStyle = '#c9ccd2';
    for (let i = 0; i < 6; i++) g.fillRect(-w / 2 + w * 0.14, -h + h * 0.14 + i * h * 0.1, w * (i % 3 === 2 ? 0.45 : 0.72), Math.max(2, h * 0.035));
    const m = o.mark;
    if (m === 'heart') DL.heart(g, w * 0.18, -h * 0.2, w * 0.11, '#ef4d6a', L * 0.35);
    else if (m === 'star') DL.star(g, w * 0.18, -h * 0.2, w * 0.12, '#ffd23f', L * 0.35);
    else if (m === 'smiley') { g.strokeStyle = '#2b6cd4'; g.lineWidth = Math.max(1.5, w * 0.02); g.beginPath(); g.arc(w * 0.18, -h * 0.2, w * 0.1, 0, 7); g.stroke(); g.beginPath(); g.arc(w * 0.18, -h * 0.2, w * 0.06, 0.2, Math.PI - 0.2); g.stroke(); }
    g.restore();
  };
  P.paper.y = 600;

  P.paper_stack = function (g, o, L) {
    for (let i = 0; i < 6; i++) box(g, -46 + (i % 2) * 3, -12 - i * 10, 92, 10, '#ffffff', L * 0.45, 1);
  };

  P.sticky = function (g, o, L) {
    const w = o.w || 56;
    box(g, -w / 2, -w, w, w, o.color || '#ffe86b', L * 0.5, 2);
    if (o.mark === 'heart') DL.heart(g, 0, -w * 0.48, w * 0.22, '#ef4d6a', L * 0.35);
    else { g.fillStyle = 'rgba(0,0,0,0.3)'; g.fillRect(-w * 0.3, -w * 0.7, w * 0.6, 3); g.fillRect(-w * 0.3, -w * 0.55, w * 0.45, 3); }
  };

  P.umbrella = function (g, o, L) {
    if (o.open) {
      g.beginPath(); g.moveTo(-90, -150); g.quadraticCurveTo(0, -250, 90, -150);
      for (let i = 3; i >= 0; i--) g.quadraticCurveTo(-90 + (i + 0.5) * 45, -162, -90 + i * 45, -150);
      g.fillStyle = o.color || '#4f7bc4'; g.fill(); g.strokeStyle = INK; g.lineWidth = L * 0.7; g.stroke();
      line(g, [[0, -205], [0, -10]], L * 0.6); g.beginPath(); g.arc(-8, -10, 8, 0, Math.PI); g.stroke();
    } else {
      g.beginPath(); g.moveTo(0, -150); g.lineTo(12, -40); g.lineTo(-12, -40); g.closePath(); g.fillStyle = o.color || '#4f7bc4'; g.fill(); g.strokeStyle = INK; g.lineWidth = L * 0.6; g.stroke();
      line(g, [[0, -40], [0, 0]], L * 0.6); g.beginPath(); g.arc(-8, 0, 8, 0, Math.PI); g.stroke();
    }
  };

  P.phone = function (g, o, L) { box(g, -14, -50, 28, 50, '#2b2d33', L * 0.55, 5); g.fillStyle = '#7fb8e0'; rr(g, -10, -45, 20, 38, 3); g.fill(); };

  P.flower = function (g, o, L) {
    line(g, [[0, 0], [0, -60]], L * 0.6, '#3c7a3e');
    g.fillStyle = '#71b874'; g.beginPath(); g.ellipse(8, -26, 10, 5, -0.5, 0, 7); g.fill();
    for (let i = 0; i < 5; i++) { const a = i * Math.PI * 2 / 5; g.beginPath(); g.ellipse(Math.cos(a) * 11, -70 + Math.sin(a) * 11, 9, 9, 0, 0, 7); g.fillStyle = o.color || '#f07aa0'; g.fill(); g.strokeStyle = INK; g.lineWidth = L * 0.4; g.stroke(); }
    g.fillStyle = '#ffd23f'; g.beginPath(); g.arc(0, -70, 7, 0, 7); g.fill();
  };

  P.box = function (g, o, L) {
    box(g, -50, -70, 100, 70, '#c99f6b', L * 0.7, 3);
    g.fillStyle = '#e8cf9e'; g.fillRect(-12, -70, 24, 70);
    line(g, [[-50, -56], [50, -56]], L * 0.4);
  };

  P.cup = function (g, o, L) {
    g.beginPath(); g.moveTo(-16, -46); g.lineTo(16, -46); g.lineTo(12, 0); g.lineTo(-12, 0); g.closePath();
    g.fillStyle = '#f4f1ea'; g.fill(); g.strokeStyle = INK; g.lineWidth = L * 0.55; g.stroke();
    box(g, -19, -54, 38, 9, '#6b4a33', L * 0.5, 3);
    g.fillStyle = '#c8956b'; g.fillRect(-14, -30, 28, 12);
  };

  P.donut = function (g, o, L) {
    g.beginPath(); g.ellipse(0, -18, 30, 18, 0, 0, 7); g.fillStyle = '#d9a066'; g.fill(); g.strokeStyle = INK; g.lineWidth = L * 0.55; g.stroke();
    g.beginPath(); g.ellipse(0, -21, 25, 13, 0, 0, 7); g.fillStyle = '#f49ab5'; g.fill();
    g.beginPath(); g.ellipse(0, -20, 8, 4, 0, 0, 7); g.fillStyle = '#9c7a55'; g.fill(); g.stroke();
    for (const [x, y, c] of [[-14, -24, '#fff'], [10, -26, '#7fd6c8'], [16, -18, '#ffd23f'], [-8, -15, '#fff']]) { g.fillStyle = c; g.fillRect(x, y, 5, 2.5); }
  };

  P.table = function (g, o, L) {
    box(g, -90, -120, 180, 16, '#c99f73', L * 0.8, 5);
    box(g, -7, -104, 14, 96, '#7c6650', L * 0.6);
    box(g, -40, -10, 80, 10, '#7c6650', L * 0.6, 3);
  };

  // held items: drawn centred on the hand, upright
  DL.ITEMS = ['paper', 'mug', 'cup', 'umbrella', 'phone', 'flower', 'box', 'sticky', 'paper_stack', 'donut'];
  DL.drawItem = function (g, item, x, y, L, t, opts) {
    if (!item) return;
    const name = typeof item === 'string' ? item : item.type;
    const o = Object.assign({}, typeof item === 'string' ? {} : item, opts || {});
    const off = {paper: [0, 40, 0.8], mug: [0, 22, 1], cup: [0, 26, 1], umbrella: [0, 8, 1], phone: [0, 26, 1], flower: [0, 10, 1],
                 box: [0, 40, 1], sticky: [0, 28, 1], paper_stack: [0, 30, 1], donut: [0, 16, 1]}[name] || [0, 20, 1];
    g.save(); g.translate(x + off[0], y + off[1]); g.scale(off[2], off[2]);
    P[name] && P[name](g, o, L / off[2], t);
    g.restore();
  };
})();
