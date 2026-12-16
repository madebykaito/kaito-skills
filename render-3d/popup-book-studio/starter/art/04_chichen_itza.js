// 04_chichen_itza.js : the paper layers of spread 4, Chichen Itza, from the sky card at the back to the front layer.
// Every ART.<name>(p, C, L) draws ONE layer on its own sheet: p = the Paper, C = the spread's colours from book.json, L = the layer's entry.
import { E, curve, rectPts, ellPts, archPts, blobPts, cloudPts, leafPts, mix, lighten, darken } from 'paper';
import { ART, skyCard, band, along, crestY, stripAlong, wall, tower, facets, tinyFolk, stepPts } from 'artkit';

const DARK = '#3d2a20';

const PY = { tiers: 9, th: 1.45, base: 18, inset: 0.644, y0: 0.4 };
ART.ci_sky = (p, C) => { // after the rain: a paper rainbow behind the pyramid, no sun
  skyCard(p, C.sky); band(p, 17.6, 0.5, C.sky2); band(p, 11, 0.5, C.sky3); p.x.translate((p.w - 25.4) / 2, 0);
  const cx = 12.7, cy = 6.5, R0 = 15.6, bw = 0.66, cols = ['#E8554E', '#F39A3A', '#F7D24A', '#6CC070', '#4BA3D9', '#8A6CC0'];
  cols.forEach((c, i) => { const r1 = R0 - i * bw, r2 = r1 - bw - 0.04, pts = []; for (let a = 8; a <= 172; a += 4) pts.push([cx + Math.cos(a * Math.PI / 180) * r1, cy + Math.sin(a * Math.PI / 180) * r1]); for (let a = 172; a >= 8; a -= 4) pts.push([cx + Math.cos(a * Math.PI / 180) * r2, cy + Math.sin(a * Math.PI / 180) * r2]); p.poly(pts, c, { rim: 0.03, sh: i ? 0.12 : 0.26, jit: 0.006, grad: 0.05 }); });
  E.cloud(p, 0.2, 14.6, 5.6, 2.2, '#FFFDF2', { sh: 0.22, two: '#E6F4F1' }); E.cloud(p, 25.2, 15.0, 5.2, 2.0, '#FFFDF2', { sh: 0.22, two: '#E6F4F1' }); E.cloud(p, 20.6, 26.4, 3.4, 1.2, '#FFFDF2', { sh: 0.2 }); E.cloud(p, 4.4, 25.6, 2.8, 1.0, '#FFFDF2', { sh: 0.18 });
};
ART.ci_jungle = (p, C) => {
  p.ridge([[-0.6, 6.6], [2, 8.2], [4.5, 6.8], [7, 8.6], [9.5, 7.0], [12.5, 8.0], [15.5, 6.8], [18.5, 8.4], [21, 7.0], [23.5, 8.6], [26, 7.2]], C.jungle1, {});
  for (let i = 0; i < 22; i++) { const x = p.rnd(0, 25.4), y = p.rnd(3.4, 7.2); p.poly(blobPts(x, y, p.rnd(0.8, 1.4), p.rnd(0.6, 1.0), p.r), p.pick([C.jungle2, C.jungle1, mix(C.jungle2, C.jungle1, 0.5)]), { rim: 0.025, sh: 0.2 }); }
  E.palm(p, 2.8, 5.6, 4.0, C.jungle2, { lean: 0.3 }); E.palm(p, 22.2, 5.8, 3.8, C.jungle2, { lean: -0.3 });
};
ART.ci_shade = (p, C) => {
  const cx = p.w / 2; p.poly(stepPts(cx, PY.y0, PY.base, PY.tiers, PY.th, PY.inset), C.stoneD, { rim: 0.035, jit: 0.006 });
  for (let i = 1; i < PY.tiers; i++) { const w = PY.base - 2 * PY.inset * i; p.rect(cx - w / 2 - 0.5, PY.y0 + PY.th * i - 0.05, w + 1, 0.07, C.stoneDD, { rim: 0, sh: 0, jit: 0, grad: 0 }); }
  p.rect(cx - 2.5, 13.4, 5.0, 2.9, C.stoneDD, { rim: 0.03, sh: 0.2 }); p.rect(-0.2, -0.6, p.w + 0.4, 1.0, C.stoneD, { rim: 0.03, sh: 0.2 });
};
ART.ci_face = (p, C) => {
  const cx = p.w / 2; p.rect(cx - 9.5, -0.6, 19, 1.0, C.stone2, { rim: 0.03, sh: 0.25, jit: 0.006 });
  for (let i = 0; i < PY.tiers; i++) {
    const w = PY.base - 2 * PY.inset * i, y = PY.y0 + PY.th * i, col = i % 2 ? lighten(C.stone, 0.12) : C.stone;
    p.poly([[cx - w / 2, y], [cx + w / 2, y], [cx + w / 2 - 0.13, y + PY.th + 0.04], [cx - w / 2 + 0.13, y + PY.th + 0.04]], col, { rim: 0.035, sh: 0.34, jit: 0.006 });
    p.rect(cx - w / 2 + 0.1, y + PY.th - 0.26, w - 0.2, 0.2, lighten(col, 0.3), { rim: 0, sh: 0, jit: 0.004, grad: 0 });
    const n = Math.max(2, Math.floor((w - 4.6) / 2 / 1.25)); for (let k = 0; k < n; k++) for (const sgn of [-1, 1]) { const px = cx + sgn * (2.5 + k * 1.25) - 0.42; p.rect(px, y + 0.3, 0.84, 0.66, C.stone2, { rim: 0.012, sh: 0, jit: 0.004, grad: 0 }); }
  }
};
ART.ci_stairs = (p, C) => {
  const cx = p.w / 2, top = PY.y0 + PY.tiers * PY.th, S = { rim: 0.03, sh: 0.3, jit: 0.006 }, lt = lighten(C.stone, 0.3);
  p.poly([[cx - 2.05, -0.6], [cx + 2.05, -0.6], [cx + 1.72, top], [cx - 1.72, top]], lt, S);
  for (let y = 0.3; y < top - 0.1; y += 0.37) { const k = y / top, hw = 1.62 - 0.3 * k; p.rect(cx - hw, y, hw * 2, 0.11, C.stoneD, { rim: 0, sh: 0, jit: 0.004, grad: 0 }); }
  for (const s of [-1, 1]) { p.poly([[cx + s * 2.05, -0.6], [cx + s * 1.6, -0.6], [cx + s * 1.3, top], [cx + s * 1.72, top]], C.stone2, S); p.poly([[cx + s * 1.5, -0.2], [cx + s * 2.7, -0.2], [cx + s * 2.75, 0.5], [cx + s * 2.3, 0.62], [cx + s * 2.6, 0.95], [cx + s * 1.7, 1.15], [cx + s * 1.5, 0.8]], C.stone, S); p.circ(cx + s * 2.0, 0.78, 0.1, C.stoneDD, { rim: 0, sh: 0, n: 6 }); }
  p.rect(cx - 2.5, top, 5.0, 2.5, C.stone, S); p.rect(cx - 0.7, top, 1.4, 1.7, C.stoneDD, { rim: 0.02, sh: 0, grad: 0 }); p.rect(cx - 0.28, top, 0.16, 1.7, C.stone, { rim: 0, sh: 0.1, jit: 0 }); p.rect(cx + 0.12, top, 0.16, 1.7, C.stone, { rim: 0, sh: 0.1, jit: 0 });
  for (const sx of [-1.75, 1.75]) p.rect(cx + sx - 0.3, top + 0.5, 0.6, 0.8, C.stone2, { rim: 0.015, sh: 0, grad: 0 });
  p.rect(cx - 2.5, top + 1.85, 5.0, 0.3, C.stone2, { rim: 0, sh: 0, jit: 0.004 }); p.rect(cx - 2.66, top + 2.45, 5.32, 0.36, lt, S);
  for (let i = 0; i < 6; i++) p.rect(cx - 2.4 + i * 0.9, top + 2.78, 0.34, 0.38, lt, { rim: 0.02, sh: 0.15, jit: 0.004 });
};
ART.ci_lawn = (p, C) => {
  p.ridge([[-0.6, 1.5], [6, 1.8], [13, 1.4], [20, 1.8], [26, 1.5]], C.lawn, {}); p.ridge([[-0.6, 0.6], [8, 0.9], [17, 0.5], [26, 0.8]], darken(C.lawn, 0.1), { sh: 0.15 });
  p.rect(19.0, 1.3, 3.8, 1.1, C.stone, { rim: 0.03, sh: 0.25 }); p.rect(20.4, 1.3, 1.0, 1.1, C.stone2, { rim: 0.02, sh: 0.1 }); p.rect(18.8, 2.3, 4.2, 0.22, lighten(C.stone, 0.3), { rim: 0.02, sh: 0.15 });
  p.poly([[3.9, 1.5], [4.9, 1.5], [4.8, 3.5], [4.4, 3.8], [4.0, 3.5]], C.stone2, { rim: 0.03, sh: 0.25 });
  tinyFolk(p, [7.2, 7.9, 9.4, 15.4, 16.2, 17.6], 1.55, 1.6, [C.red, '#F7F1E1', C.orange, '#2E8C8A', '#F2C14A']);
};
ART.ci_sides = (p, C) => {
  const tr = '#7A5B40';
  p.poly([[0.6, -0.6], [3.0, -0.6], [2.5, 6], [3.4, 10.2], [1.2, 10.4], [1.3, 6]], tr, { rim: 0.03, jit: 0.03 }); p.line(2.6, 8.4, 4.6, 11.2, 0.4, tr, { sh: 0.2 });
  for (const [x, y, rx, ry, c] of [[0.6, 12.4, 2.6, 2.0, C.jungle1], [3.8, 13.2, 2.4, 1.9, C.jungle2], [1.6, 15.0, 2.6, 1.9, C.jungle2], [4.6, 11.2, 1.7, 1.3, C.jungle1], [2.8, 14.2, 1.4, 1.0, C.jungle3]]) p.poly(blobPts(x, y, rx, ry, p.r), c, { rim: 0.035 });
  E.palm(p, 22.8, 0, 12.4, C.jungle2, { lean: -1.0, col2: C.jungle3 }); E.palm(p, 24.8, 0, 8.4, C.jungle1, { lean: 0.5, col2: C.jungle2 }); E.palm(p, 4.6, 0, 7.2, C.jungle2, { lean: 0.9, col2: C.jungle3 });
  E.bush(p, 1.6, 0, 4.4, 2.6, C.jungle1, { two: C.jungle2 }); E.bush(p, 23.6, 0, 4.6, 2.4, C.jungle1, { two: C.jungle2 }); E.grass(p, 5.2, 0, 3.0, 1.0, C.jungle2); E.grass(p, 17.6, 0, 3.4, 1.0, C.jungle2);
};
ART.ci_people = (p, C) => {
  p.ridge([[-0.6, 2.4], [6, 2.7], [13, 2.4], [20, 2.7], [26, 2.4]], C.lawn2, {}); p.ridge([[-0.6, 1.2], [9, 1.5], [18, 1.1], [26, 1.4]], darken(C.lawn2, 0.1), { sh: 0.15 });
  for (let i = 0; i < 12; i++) E.flower(p, p.rnd(0.5, 25), p.rnd(0.3, 2.0), 0.14, p.pick(['#fff', '#FFD24A', C.red]), { n: 4, c2: '#F6B94A' });
  p.rect(7.95, 2.5, 0.1, 5.3, '#7A5B40', { rim: 0, sh: 0.2, jit: 0 }); E.person(p, 7.0, 2.5, 4.5, { top: '#F7F1E1', bot: '#5A4636', hat: 'brim', hatCol: '#E9D2A0' });
  E.person(p, 10.4, 2.6, 4.3, { top: '#D83F87', long: 1, hair: '#3A2A22' }); E.person(p, 11.9, 2.6, 2.9, { top: '#F4C542', bot: '#3B5B7A' }); E.person(p, 13.6, 2.5, 4.5, { top: '#2F6FA8', bot: '#4A3E36', arm: 'cam', hat: 'cap', hatCol: '#F7F1E1' });
  E.person(p, 19.2, 2.6, 4.4, { top: C.orange, long: 1, hat: 'brim', hatCol: '#E9D2A0', sash: C.red, flip: 1 });
};
ART.ci_front = (p, C) => {
  for (const [a, l, c] of [[1.3, 6.6, C.jungle3], [1.75, 5.8, C.jungle2], [0.85, 5.4, C.jungle1], [2.2, 4.4, C.jungle3]]) E.leaf(p, 1.4, -0.2, a, l, l * 0.34, c, { notch: 0.3, droop: l * 0.12 });
  for (const [a, l, c] of [[1.85, 6.4, C.jungle2], [1.4, 5.6, C.jungle3], [2.3, 5.2, C.jungle1], [0.95, 4.2, C.jungle2]]) E.leaf(p, 24.0, -0.2, a, l, l * 0.34, c, { notch: 0.3, droop: l * 0.12 });
  p.line(25.6, 3.7, 20.2, 4.3, 0.2, '#7A5B40', { sh: 0.2 });
  E.flower(p, 4.4, 2.6, 0.62, C.red, { c2: '#FFD24A' }); E.flower(p, 2.2, 1.4, 0.5, '#F2784B', { c2: '#FFD24A' }); E.flower(p, 21.4, 1.6, 0.56, C.red, { c2: '#FFD24A' });
  E.grass(p, 6, 0, 4.0, 1.1, C.jungle2); E.grass(p, 15.2, 0, 4.4, 1.1, C.jungle2); E.grass(p, 10.2, 0, 4.8, 0.7, C.jungle1);
};
