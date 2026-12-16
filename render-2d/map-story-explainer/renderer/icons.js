// icons.js : cut-out sticker icons, drawn in code in a 100 x 100 box, in greys only.
// engine.js adds the halftone dots, the white sticker border and the shadow.
// Each icon is fn(ctx, params, rand). Add your own the same way: plain shapes, no outside images.
(function () {
"use strict";
const K = "#1e1c19", D = "#46423c", M = "#7d7870", L = "#bdb8ae", P = "#ece8df";
const TAU = Math.PI * 2;
function rr(c, x, y, w, h, r) { c.beginPath(); c.moveTo(x + r, y); c.arcTo(x + w, y, x + w, y + h, r); c.arcTo(x + w, y + h, x, y + h, r); c.arcTo(x, y + h, x, y, r); c.arcTo(x, y, x + w, y, r); c.closePath(); }
function fillStroke(c, f, s, w) { if (f) { c.fillStyle = f; c.fill(); } if (s) { c.strokeStyle = s; c.lineWidth = w || 2.2; c.stroke(); } }
function lines(c, pts, w, col) { c.beginPath(); pts.forEach((p, i) => i ? c.lineTo(p[0], p[1]) : c.moveTo(p[0], p[1])); c.strokeStyle = col || K; c.lineWidth = w || 2; c.stroke(); }
function scribble(c, x, y, w, rand, col) { c.beginPath(); c.moveTo(x, y); for (let i = 0; i <= 12; i++) c.lineTo(x + w * i / 12, y + (rand() - 0.5) * 3.2); c.strokeStyle = col || M; c.lineWidth = 1.3; c.stroke(); }
function parseTime(p) {
  if (typeof p.minutes === "number") return p.minutes;
  const m = String(p.time || "10:10").match(/(\d+):(\d+)/); return m ? (+m[1] % 12) * 60 + +m[2] : 610;
}
function person(c, x, y, s, shade) {   // a simple head-and-shoulders silhouette
  c.fillStyle = shade; c.beginPath(); c.arc(x, y - 16 * s, 9 * s, 0, TAU); c.fill();
  c.beginPath(); c.moveTo(x - 17 * s, y + 22 * s); c.quadraticCurveTo(x - 17 * s, y - 4 * s, x, y - 5 * s); c.quadraticCurveTo(x + 17 * s, y - 4 * s, x + 17 * s, y + 22 * s); c.closePath(); c.fill();
}
// engraving helpers: parallel lines inside a shape; wf(d, x, y) can change the width of each line for shading
function hatch(c, shape, ang, sp, w, col, box, wf) {
  c.save(); shape(); c.clip(); c.strokeStyle = col; c.lineCap = "round";
  const [x0, y0, x1, y1] = box || [0, 0, 100, 100], ca = Math.cos(ang), sa = Math.sin(ang), cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, R = Math.hypot(x1 - x0, y1 - y0) / 2 + 2;
  for (let d = -R; d <= R; d += sp) {
    const ax = cx - ca * R - sa * d, ay = cy - sa * R + ca * d, bx = cx + ca * R - sa * d, by = cy + sa * R + ca * d;
    c.lineWidth = wf ? wf(d, (ax + bx) / 2, (ay + by) / 2) : w; if (c.lineWidth <= 0.02) continue;
    c.beginPath(); c.moveTo(ax, ay); c.lineTo(bx, by); c.stroke();
  }
  c.restore();
}
function clamp01(v) { return v < 0 ? 0 : v > 1 ? 1 : v; }
function ell(c, x, y, rx, ry, rot) { return () => { c.beginPath(); c.ellipse(x, y, rx, ry, rot || 0, 0, TAU); }; }
const ICONS = {
  // a page torn off a wall calendar: month band, big day number, weekday
  calendar(c, p, rand) {
    c.beginPath(); c.moveTo(14, 16); c.lineTo(86, 16); c.lineTo(86, 88);
    for (let x = 86; x > 14; x -= 6) c.lineTo(x - 3, 88 + (rand() - 0.5) * 5 + ((x / 6) % 2 ? 2 : -2));
    c.lineTo(14, 88); c.closePath(); fillStroke(c, P, K, 2.2);
    c.beginPath(); c.rect(14, 16, 72, 21); fillStroke(c, D, K, 2.2);
    for (const x of [32, 68]) { c.beginPath(); c.arc(x, 16, 4.5, 0, TAU); fillStroke(c, P, K, 1.8); lines(c, [[x, 7], [x, 16]], 2.2); }
    c.fillStyle = P; c.font = "700 13px Newsreader"; c.textAlign = "center"; c.textBaseline = "middle"; c.fillText(p.month || "NOV", 50, 29);
    c.fillStyle = K; c.font = "800 40px Newsreader"; c.fillText(String(p.day || "9"), 50, 61);
    c.font = "600 7.5px IBM Plex Mono"; c.fillText((p.weekday || "").toUpperCase(), 50, 81);
    if (p.year) { c.font = "600 7.5px IBM Plex Mono"; c.fillText(String(p.year), 50, 42); }
  },
  // an engraved print: a spokesman seen from behind at a press table, microphones pointing at him (no face, no real person)
  spokesman(c, p, rand) {
    const plate = () => rr(c, 3, 3, 94, 94, 6);
    plate(); fillStroke(c, P);
    hatch(c, plate, 0, 1.45, 0.32, "#6a655b");                                     // the wall behind: fine level lines
    hatch(c, () => { c.beginPath(); c.rect(3, 3, 94, 24); }, 0, 1.45, 0, "#4a463f", null, (d, x, y) => 0.42 * (1 - (y - 3) / 24));  // darker towards the top
    // the press table: a light top and a dark cross-hatched front
    const top = () => { c.beginPath(); c.moveTo(3, 56); c.lineTo(97, 56); c.lineTo(97, 61.5); c.lineTo(3, 61.5); c.closePath(); };
    top(); fillStroke(c, "#e4dfd4"); hatch(c, top, 0, 1.1, 0.25, M);
    const front = () => { c.beginPath(); c.rect(3, 61.5, 94, 16); };
    front(); fillStroke(c, M); hatch(c, front, 0.75, 1.5, 0.5, K); hatch(c, front, -0.75, 1.5, 0.42, K);
    lines(c, [[3, 56], [97, 56]], 1.1); lines(c, [[3, 61.5], [97, 61.5]], 0.9);
    // papers on the table
    c.beginPath(); c.moveTo(6, 55.5); c.lineTo(22, 53.4); c.lineTo(25, 57.8); c.lineTo(9, 60); c.closePath(); fillStroke(c, "#f7f4ec", K, 0.7);
    for (let i = 0; i < 4; i++) lines(c, [[9 + i * 0.7, 56.4 + i * 0.85], [21 + i * 0.7, 54.7 + i * 0.85]], 0.35, M);
    // microphones on stalks, pointing at him
    const mics = [[14, 43, -0.38, 0], [22, 37, -0.22, 1], [31, 45, -0.1, 0], [69, 45, 0.12, 1], [78, 38, 0.24, 0], [86, 44, 0.38, 0]];
    for (const [x, y, tl, cube] of mics) {
      lines(c, [[x - tl * 14, 56], [x, y + 4]], 1.1);
      c.save(); c.translate(x, y); c.rotate(tl);
      const head = ell(c, 0, 0, 3.6, 5.2); head(); fillStroke(c, D, K, 0.8);
      hatch(c, head, 0.7, 0.9, 0.28, L, [-4, -6, 4, 6]); hatch(c, head, -0.7, 0.9, 0.22, L, [-4, -6, 4, 6]);
      lines(c, [[-3.4, 2.4], [3.4, 2.4]], 0.7, K);
      if (cube) { c.beginPath(); c.rect(-3.6, 5.2, 7.2, 5.4); fillStroke(c, "#f2efe7", K, 0.7); lines(c, [[-2, 7.9], [2, 7.9]], 0.6, M); }
      c.restore();
    }
    // the man, from behind: jacket, collar, neck, ears, hair
    const coat = () => { c.beginPath(); c.moveTo(10, 98); c.bezierCurveTo(10, 77, 17, 63, 35, 58.5); c.quadraticCurveTo(50, 54.5, 65, 58.5); c.bezierCurveTo(83, 63, 90, 77, 90, 98); c.closePath(); };
    coat(); fillStroke(c, "#8a857c");
    // the back's roundness: curved lines that follow the shoulders, heavier towards the sides and the bottom
    c.save(); coat(); c.clip(); c.strokeStyle = K; c.lineCap = "round";
    for (let rad = 36; rad < 96; rad += 1.35) {
      for (let k = 0; k < 24; k++) { const a0 = Math.PI * (0.06 + 0.88 * k / 24), a1 = Math.PI * (0.06 + 0.88 * (k + 1) / 24), am = (a0 + a1) / 2;
        const side = Math.abs(Math.cos(am)), wgt = 0.16 + 0.62 * Math.pow(side, 1.6) + 0.22 * clamp01((rad - 55) / 40);
        c.lineWidth = wgt; c.beginPath(); c.arc(50, 22, rad, a0, a1); c.stroke(); }
    }
    hatch(c, coat, 1.52, 2.0, 0, K, [8, 52, 92, 98], (d, x) => Math.abs(x - 50) > 30 ? 0.38 * (Math.abs(x - 50) - 30) / 12 : 0);
    c.restore();
    coat(); fillStroke(c, null, K, 1.2);
    c.beginPath(); c.moveTo(31, 60.5); c.quadraticCurveTo(25, 68, 23, 80); c.moveTo(69, 60.5); c.quadraticCurveTo(75, 68, 77, 80); c.strokeStyle = K; c.lineWidth = 0.8; c.stroke();
    lines(c, [[50, 63], [50, 98]], 0.5, D);
    const neck = () => rr(c, 43.5, 44, 13, 13, 3);
    neck(); fillStroke(c, "#cfc9bd"); hatch(c, neck, 0.9, 1.1, 0.3, M);
    lines(c, [[44, 45], [44.5, 56]], 0.7); lines(c, [[56, 45], [55.5, 56]], 0.7);
    c.beginPath(); c.moveTo(39.5, 58.5); c.quadraticCurveTo(50, 53.2, 60.5, 58.5); c.lineTo(58.5, 55.6); c.quadraticCurveTo(50, 51.8, 41.5, 55.6); c.closePath(); fillStroke(c, "#f5f2ea", K, 0.8);
    c.beginPath(); c.moveTo(37, 59.6); c.quadraticCurveTo(50, 55.2, 63, 59.6); c.strokeStyle = D; c.lineWidth = 2.4; c.stroke();
    for (const sx of [-1, 1]) { const ear = ell(c, 50 + sx * 11.6, 35.5, 2.5, 4.3, sx * 0.15); ear(); fillStroke(c, "#d2ccc0", K, 0.8);
      c.beginPath(); c.arc(50 + sx * 11.4, 35.5, 1.6, sx > 0 ? -1.2 : 1.9, sx > 0 ? 1.2 : 4.4); c.strokeStyle = M; c.lineWidth = 0.5; c.stroke(); }
    const head = ell(c, 50, 33.5, 11.3, 13.4); head(); fillStroke(c, "#d6d0c4");
    hatch(c, head, 1.2, 1.0, 0.3, M, [38, 20, 62, 47]);
    // hair: a dark cap of short engraved strokes, combed down from the crown, with a soft hairline at the nape
    const hair = () => { c.beginPath(); c.ellipse(50, 32.8, 11.6, 13.2, 0, Math.PI * 0.94, Math.PI * 2.06); c.bezierCurveTo(61, 40.5, 56, 42.8, 50, 42.4); c.bezierCurveTo(44, 42.8, 39, 40.5, 38.4, 36.5); c.closePath(); };
    hair(); fillStroke(c, D);
    c.save(); hair(); c.clip(); c.lineCap = "round";
    for (let i = 0; i < 70; i++) { const a0 = Math.PI * (0.98 + 1.04 * i / 69), r0 = 2 + rand() * 2.5, x0 = 50 + Math.cos(a0) * r0, y0 = 24 + Math.sin(a0) * r0 * 0.6;
      const a1 = a0 + (rand() - 0.5) * 0.25, L1 = 15 + rand() * 6, x1 = 50 + Math.cos(a1) * 11.8, y1 = 33 + Math.abs(Math.sin(a1)) * 9 + L1 * 0.08;
      c.beginPath(); c.moveTo(x0, y0); c.quadraticCurveTo((x0 + x1) / 2 + (rand() - 0.5) * 2, (y0 + y1) / 2, x1, y1);
      c.strokeStyle = i % 5 === 0 ? "#a39d92" : K; c.lineWidth = i % 5 === 0 ? 0.3 : 0.42 + rand() * 0.2; c.stroke(); }
    c.restore();
    head(); fillStroke(c, null, K, 0.9);
    plate(); fillStroke(c, null, K, 1.6);
  },
  clock(c, p) {
    c.beginPath(); c.arc(50, 50, 44, 0, TAU); fillStroke(c, D);
    c.beginPath(); c.arc(50, 50, 38, 0, TAU); fillStroke(c, P, K, 2);
    for (let i = 0; i < 12; i++) { const a = i / 12 * TAU; lines(c, [[50 + Math.cos(a) * 31, 50 + Math.sin(a) * 31], [50 + Math.cos(a) * (i % 3 ? 35 : 37), 50 + Math.sin(a) * (i % 3 ? 35 : 37)]], i % 3 ? 1.6 : 3); }
    const m = parseTime(p), ha = (m / 720) * TAU - Math.PI / 2, ma = ((m % 60) / 60) * TAU - Math.PI / 2;
    c.lineCap = "round"; lines(c, [[50, 50], [50 + Math.cos(ha) * 20, 50 + Math.sin(ha) * 20]], 4.5); lines(c, [[50, 50], [50 + Math.cos(ma) * 30, 50 + Math.sin(ma) * 30]], 2.8);
    c.beginPath(); c.arc(50, 50, 3.5, 0, TAU); fillStroke(c, K);
  },
  tv(c, p, rand) {
    lines(c, [[42, 18], [30, 3]], 2.2); lines(c, [[58, 18], [72, 4]], 2.2);
    rr(c, 8, 18, 84, 66, 10); fillStroke(c, D, K, 2.5);
    rr(c, 15, 25, 56, 50, 9); fillStroke(c, L, K, 2);
    c.save(); rr(c, 15, 25, 56, 50, 9); c.clip();
    person(c, 43, 58, 0.95, M);
    c.fillStyle = D; c.fillRect(28, 62, 30, 13);            // the desk
    for (let y = 27; y < 76; y += 3) { c.fillStyle = "rgba(255,255,255,0.18)"; c.fillRect(15, y, 56, 1); }
    c.restore();
    for (const y of [36, 52]) { c.beginPath(); c.arc(82, y, 4.5, 0, TAU); fillStroke(c, L, K, 1.6); }
    rr(c, 77, 64, 10, 12, 2); fillStroke(c, M);
    lines(c, [[20, 84], [16, 94]], 3); lines(c, [[80, 84], [84, 94]], 3);
  },
  mic(c) {
    for (const [x, a, s] of [[34, -0.35, 0.85], [66, 0.35, 0.85], [50, 0, 1]]) {
      c.save(); c.translate(x, 92); c.rotate(a); c.scale(s, s);
      lines(c, [[0, 0], [0, -48]], 3.2, D);
      rr(c, -8, -78, 16, 32, 8); fillStroke(c, M, K, 2);
      for (let y = -74; y < -50; y += 5) lines(c, [[-7, y], [7, y]], 0.9, L);
      rr(c, -10, -56, 20, 8, 2); fillStroke(c, D);
      c.restore();
    }
  },
  papers(c, p, rand) {
    c.save(); c.translate(52, 52); c.rotate(0.12); rr(c, -30, -40, 62, 80, 2); fillStroke(c, L, K, 1.6); c.restore();
    c.save(); c.translate(48, 50); c.rotate(-0.06); rr(c, -31, -41, 62, 82, 2); fillStroke(c, P, K, 1.8);
    scribble(c, -22, -28, 34, rand, K);
    for (let y = -16; y < 30; y += 6) scribble(c, -22, y, 44 - (y > 20 ? 18 : 0), rand);
    c.restore();
  },
  crowd(c, p, rand) {
    const n = p.n || 9, shades = [K, D, M, D, K, M, D, K, M];
    for (let i = 0; i < n; i++) {
      const row = i < 4 ? 0 : 1, x = row ? 12 + (i - 4) * 19 : 20 + i * 20, y = row ? 74 : 52;
      person(c, x + (rand() - 0.5) * 5, y + (rand() - 0.5) * 4, row ? 0.95 : 0.8, shades[i % shades.length]);
    }
    if (p.arms) { lines(c, [[30, 40], [24, 22]], 3.5, D); lines(c, [[70, 40], [77, 20]], 3.5, D); }
  },
  gate(c, p) {
    const open = p.open || 0, ang = -open * 1.35;
    rr(c, 66, 30, 26, 58, 2); fillStroke(c, L, K, 2);        // booth
    rr(c, 70, 38, 18, 14, 1); fillStroke(c, M, K, 1.4);
    c.beginPath(); c.moveTo(62, 30); c.lineTo(79, 18); c.lineTo(96, 30); c.closePath(); fillStroke(c, D, K, 1.6);
    rr(c, 10, 50, 9, 40, 1); fillStroke(c, D, K, 1.8);       // post
    c.save(); c.translate(14.5, 56); c.rotate(ang);
    rr(c, -3, -5, 74, 10, 3); fillStroke(c, P, K, 1.8);
    for (let x = 6; x < 70; x += 16) { c.fillStyle = K; c.fillRect(x, -4, 8, 8); }
    c.restore();
    c.beginPath(); c.arc(14.5, 56, 4, 0, TAU); fillStroke(c, K);
    lines(c, [[4, 90], [96, 90]], 2.5);
  },
  wall(c, p, rand) {
    for (let i = 0; i < 3; i++) {
      const x = 8 + i * 29;
      rr(c, x, 20, 27, 66, 2); fillStroke(c, i === 1 ? L : "#a9a49a", K, 1.8);
      for (let k = 0; k < 4; k++) lines(c, [[x + 4 + rand() * 18, 30 + rand() * 50], [x + 4 + rand() * 18, 30 + rand() * 50]], 0.8, M);
    }
    rr(c, 4, 12, 92, 11, 5.5); fillStroke(c, "#a9a49a", K, 1.8);   // the round pipe on top
    rr(c, 2, 84, 96, 8, 1); fillStroke(c, D);
  },
  bust(c, p, rand) {
    const hat = p.hat || "none";
    c.beginPath(); c.moveTo(10, 100); c.quadraticCurveTo(12, 64, 50, 60); c.quadraticCurveTo(88, 64, 90, 100); c.closePath(); fillStroke(c, D, K, 2);
    c.beginPath(); c.moveTo(42, 62); c.lineTo(50, 82); c.lineTo(58, 62); c.closePath(); fillStroke(c, P, K, 1.4);
    if (p.medal) { c.beginPath(); c.arc(30, 80, 5, 0, TAU); fillStroke(c, L, K, 1.4); }
    rr(c, 43, 50, 14, 14, 3); fillStroke(c, L);
    c.beginPath(); c.ellipse(50, 38, 17, 21, 0, 0, TAU); fillStroke(c, L, K, 2);
    c.beginPath(); c.arc(43, 36, 1.8, 0, TAU); c.arc(57, 36, 1.8, 0, TAU); c.fillStyle = K; c.fill();
    lines(c, [[45, 50], [55, 50]], 1.6);
    if (p.beard) { c.beginPath(); c.moveTo(34, 42); c.quadraticCurveTo(50, 70, 66, 42); c.quadraticCurveTo(50, 56, 34, 42); fillStroke(c, D); }
    if (hat === "crown") { c.beginPath(); c.moveTo(33, 22); c.lineTo(36, 6); c.lineTo(43, 16); c.lineTo(50, 3); c.lineTo(57, 16); c.lineTo(64, 6); c.lineTo(67, 22); c.closePath(); fillStroke(c, L, K, 1.8); }
    else if (hat === "bicorne") { c.beginPath(); c.moveTo(16, 26); c.quadraticCurveTo(50, -4, 84, 26); c.quadraticCurveTo(50, 16, 16, 26); fillStroke(c, K); }
    else if (hat === "tophat") { rr(c, 37, 0, 26, 22, 2); fillStroke(c, K); rr(c, 28, 19, 44, 6, 3); fillStroke(c, K); }
    else if (hat === "cap") { c.beginPath(); c.moveTo(32, 26); c.quadraticCurveTo(50, 4, 68, 26); c.closePath(); fillStroke(c, D, K, 1.6); rr(c, 30, 24, 42, 5, 2); fillStroke(c, K); }
    else { c.beginPath(); c.moveTo(33, 30); c.quadraticCurveTo(50, 8, 67, 30); c.quadraticCurveTo(50, 22, 33, 30); fillStroke(c, D); }
  },
  coins(c, p) {
    for (let i = 0; i < 5; i++) { c.beginPath(); c.ellipse(36, 84 - i * 8, 24, 8, 0, 0, TAU); fillStroke(c, i % 2 ? M : L, K, 1.6); }
    for (const [x, y] of [[70, 40], [62, 70]]) { c.beginPath(); c.arc(x, y, 17, 0, TAU); fillStroke(c, L, K, 2); c.beginPath(); c.arc(x, y, 12, 0, TAU); fillStroke(c, null, M, 1.2);
      c.fillStyle = K; c.font = "700 16px Newsreader"; c.textAlign = "center"; c.textBaseline = "middle"; c.fillText(p.label || "1", x, y + 1); }
  },
  moneybag(c) {
    c.beginPath(); c.moveTo(38, 26); c.quadraticCurveTo(10, 60, 22, 88); c.quadraticCurveTo(50, 98, 78, 88); c.quadraticCurveTo(90, 60, 62, 26); c.closePath(); fillStroke(c, L, K, 2.2);
    c.beginPath(); c.moveTo(36, 14); c.lineTo(42, 26); c.lineTo(58, 26); c.lineTo(64, 14); c.lineTo(50, 20); c.closePath(); fillStroke(c, M, K, 1.8);
    rr(c, 36, 24, 28, 6, 3); fillStroke(c, K);
    c.fillStyle = K; c.font = "800 36px Fraunces"; c.textAlign = "center"; c.textBaseline = "middle"; c.fillText("$", 50, 64);
  },
  ship(c) {
    c.beginPath(); c.moveTo(6, 66); c.lineTo(94, 66); c.lineTo(82, 86); c.lineTo(16, 86); c.closePath(); fillStroke(c, D, K, 2);
    for (const x of [30, 52, 72]) lines(c, [[x, 66], [x, 10]], 2.4);
    for (const [x, w, top] of [[30, 16, 16], [52, 19, 10], [72, 15, 18]]) { c.beginPath(); c.moveTo(x - w, top + 4); c.quadraticCurveTo(x, top - 2, x + w, top + 4); c.lineTo(x + w - 2, top + 44); c.quadraticCurveTo(x, top + 38, x - w + 2, top + 44); c.closePath(); fillStroke(c, P, K, 1.6); }
    lines(c, [[4, 92], [96, 92]], 1.6, M);
  },
  flag(c, p) {
    lines(c, [[18, 6], [18, 98]], 3.2);
    const cols = p.stripes || [P, M, K], vert = p.vertical;
    c.save(); c.beginPath(); c.moveTo(19, 10); c.quadraticCurveTo(50, 4, 90, 12); c.lineTo(90, 56); c.quadraticCurveTo(50, 48, 19, 54); c.closePath(); c.clip();
    cols.forEach((col, i) => { c.fillStyle = col; if (vert) c.fillRect(19 + i * 71 / cols.length, 0, 71 / cols.length + 1, 60); else c.fillRect(19, 4 + i * 52 / cols.length, 72, 52 / cols.length + 1); });
    c.restore();
    c.beginPath(); c.moveTo(19, 10); c.quadraticCurveTo(50, 4, 90, 12); c.lineTo(90, 56); c.quadraticCurveTo(50, 48, 19, 54); fillStroke(c, null, K, 1.6);
  },
  treaty(c, p, rand) {
    rr(c, 14, 8, 72, 86, 3); fillStroke(c, P, K, 1.8);
    lines(c, [[24, 20], [76, 20]], 2.5);
    for (let y = 30; y < 70; y += 6) scribble(c, 22, y, 56, rand);
    scribble(c, 48, 82, 30, rand, K);
    c.beginPath(); c.arc(32, 80, 9, 0, TAU); fillStroke(c, D, K, 1.4);
    lines(c, [[28, 88], [24, 98]], 3, D); lines(c, [[36, 88], [40, 98]], 3, D);
  },
  quill(c) {
    c.beginPath(); c.moveTo(20, 92); c.quadraticCurveTo(40, 40, 88, 6); c.quadraticCurveTo(76, 48, 30, 82); c.closePath(); fillStroke(c, L, K, 1.8);
    lines(c, [[20, 92], [70, 30]], 1.4, M);
    rr(c, 8, 86, 26, 12, 3); fillStroke(c, D, K, 1.4);
  },
  pin(c) {
    c.beginPath(); c.moveTo(50, 96); c.quadraticCurveTo(18, 56, 20, 36); c.arc(50, 36, 30, Math.PI, 0); c.quadraticCurveTo(82, 56, 50, 96); c.closePath(); fillStroke(c, D, K, 2);
    c.beginPath(); c.arc(50, 36, 12, 0, TAU); fillStroke(c, P);
  },
  house(c) {
    c.beginPath(); c.moveTo(10, 48); c.lineTo(50, 12); c.lineTo(90, 48); c.closePath(); fillStroke(c, D, K, 2);
    rr(c, 18, 46, 64, 46, 1); fillStroke(c, L, K, 2); rr(c, 42, 64, 16, 28, 1); fillStroke(c, D);
    rr(c, 24, 54, 13, 12, 1); fillStroke(c, P, K, 1.2); rr(c, 63, 54, 13, 12, 1); fillStroke(c, P, K, 1.2);
  },
  car(c) {
    c.beginPath(); c.moveTo(8, 70); c.lineTo(12, 52); c.lineTo(30, 48); c.lineTo(38, 30); c.lineTo(70, 30); c.lineTo(80, 48); c.lineTo(92, 54); c.lineTo(92, 70); c.closePath(); fillStroke(c, L, K, 2);
    c.beginPath(); c.moveTo(41, 34); c.lineTo(36, 48); c.lineTo(74, 48); c.lineTo(67, 34); c.closePath(); fillStroke(c, P, K, 1.4); lines(c, [[54, 34], [54, 48]], 1.6);
    for (const x of [28, 74]) { c.beginPath(); c.arc(x, 72, 10, 0, TAU); fillStroke(c, K); c.beginPath(); c.arc(x, 72, 4, 0, TAU); fillStroke(c, M); }
  },
  train(c) {
    rr(c, 8, 30, 70, 46, 4); fillStroke(c, D, K, 2); rr(c, 60, 14, 24, 62, 3); fillStroke(c, M, K, 2);
    rr(c, 14, 18, 12, 14, 2); fillStroke(c, K);
    for (const x of [22, 44, 66]) { c.beginPath(); c.arc(x, 80, 10, 0, TAU); fillStroke(c, L, K, 2); }
    rr(c, 64, 20, 16, 14, 1); fillStroke(c, P, K, 1.2);
  },
  stamp(c, p) {
    c.beginPath(); c.arc(50, 50, 42, 0, TAU); fillStroke(c, null, K, 4); c.beginPath(); c.arc(50, 50, 33, 0, TAU); fillStroke(c, null, K, 2);
    c.fillStyle = K; c.font = "700 20px \"IBM Plex Mono\""; c.textAlign = "center"; c.textBaseline = "middle"; c.fillText(String(p.text || "OK").slice(0, 6), 50, 51);
  },
};
ICONS.spokesman.engraved = true;      // drawn with its own line shading: no halftone dots on top
window.ICONS = ICONS;
})();
