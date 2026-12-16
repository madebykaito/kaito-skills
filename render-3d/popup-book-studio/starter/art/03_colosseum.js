// 03_colosseum.js : the paper layers of spread 3, the Colosseum, from the sky card at the back to the front layer.
// Every ART.<name>(p, C, L) draws ONE layer on its own sheet: p = the Paper, C = the spread's colours from book.json, L = the layer's entry.
import { E, curve, rectPts, ellPts, archPts, blobPts, cloudPts, leafPts, mix, lighten, darken } from 'paper';
import { ART, skyCard, band, along, crestY, stripAlong, wall, tower, facets, tinyFolk, stepPts } from 'artkit';

const DARK = '#3d2a20';

const CO = { cx: 12.7, R: 10.6 };
const cyl = th => CO.cx + CO.R * Math.sin(th * Math.PI / 180);
function arcade(p, th0, th1, dth, y, h, half, col) { for (let th = th0; th <= th1 + 0.01; th += dth) { const x1 = cyl(th - half), x2 = cyl(th + half); if (x2 - x1 > 0.18) p.cut(archPts(x1, y, x2 - x1, h, 1, 8), { rim: 0.04, rimCol: col }); } }
function pilasters(p, th0, th1, dth, y, h, col) { for (let th = th0; th <= th1 + 0.01; th += dth) { const x = cyl(th), w = 0.24 * Math.cos(th * Math.PI / 180); if (w > 0.07) p.rect(x - w / 2, y, w, h, col, { rim: 0.012, sh: 0.14, jit: 0.004 }); } }
ART.co_sky = (p, C) => {
  skyCard(p, C.sky); band(p, 19, 0.5, C.sky2); band(p, 12.6, 0.5, C.sky3); band(p, 7.4, 0.4, mix(C.sky3, C.terra, 0.25));
  p.x.translate((p.w - 25.4) / 2, 0);
  E.cloud(p, 20.6, 25.6, 3.4, 1.2, '#FFF7E4', { sh: 0.2 }); E.cloud(p, 11.8, 21.4, 2.6, 0.9, '#FFF7E4', { sh: 0.18 });
};
ART.co_city = (p, C) => {
  const A = C.cityA, B = C.cityB, S = { rim: 0.025, sh: 0.22, jit: 0.01 };
  const house = (x, w, h, c) => { p.rect(x, -0.6, w, h + 0.6, c, S); p.poly([[x - 0.12, h], [x + w + 0.12, h], [x + w - 0.1, h + 0.42], [x + 0.1, h + 0.42]], C.terra, S); for (let k = 0; k < 3; k++) for (let j = 0; j < Math.floor(w / 0.6); j++) p.rect(x + 0.22 + j * 0.6, h - 0.9 - k * 1.0, 0.2, 0.42, darken(c, 0.3), { rim: 0, sh: 0, jit: 0, grad: 0 }); };
  let x = -0.4, i = 0; while (x < 26) { const w = p.rnd(1.3, 2.4), h = x > 13 ? p.rnd(8.2, 11.4) : p.rnd(3.4, 6.2); house(x, w, h, i % 2 ? A : B); x += w + p.rnd(-0.1, 0.25); i++; }
  p.rect(18.5, 10.2, 3.4, 1.7, A, S); p.poly(ellPts(20.2, 11.9, 1.75, 2.5, 16, 0, Math.PI), B, S); for (const dx of [-0.9, 0, 0.9]) p.rect(20.17 + dx, 12.0, 0.06, 2.0 - Math.abs(dx) * 0.5, A, { rim: 0, sh: 0, jit: 0, grad: 0 }); p.rect(19.95, 14.3, 0.5, 0.7, A, S); p.circ(20.2, 15.2, 0.24, C.terra, { rim: 0.01, sh: 0.1 });
  p.rect(23.0, 8.0, 1.5, 6.0, A, S); p.poly([[22.9, 14.0], [24.6, 14.0], [23.75, 15.5]], C.terra, S); p.arch(23.45, 12.2, 0.6, 1.1, darken(A, 0.35), { rim: 0, sh: 0, grad: 0 }); p.arch(23.45, 10.2, 0.6, 1.1, darken(A, 0.35), { rim: 0, sh: 0, grad: 0 });
  E.umbrella(p, 16.4, 8.6, 4.8, mix(C.pine, C.cityB, 0.3)); E.umbrella(p, 11.6, 3.6, 4.6, mix(C.pine, C.cityB, 0.35));
};
ART.co_back = (p, C) => {
  const c = curve([[0, 9.4], [3, 11.5], [7, 12.3], [11, 12.2], [15, 11.2], [18.5, 9.9], [20.6, 8.8]], 6), col = mix(C.stone2, C.stoneD, 0.6);
  p.ridge(c, col, { raw: true }); stripAlong(p, c, 0.36, lighten(col, 0.3), { sh: 0.15 });
  for (let i = 0; i < 12; i++) { const x = 0.9 + i * 1.62; p.arch(x, crestY(c, x + 0.5) - 2.55, 0.98, 1.75, C.archD, { rim: 0.02, sh: 0, grad: 0 }); p.arch(x, crestY(c, x + 0.5) - 5.3, 0.98, 2.0, C.archD, { rim: 0.02, sh: 0, grad: 0 }); p.rect(x - 0.32, crestY(c, x + 0.5) - 5.4, 0.22, 4.9, lighten(col, 0.18), { rim: 0.01, sh: 0.1, jit: 0.004 }); }
};
ART.co_inner = (p, C) => {
  const col = C.stone2, top = th => 8.4 + 0.6 * Math.sin(th * 0.23) + (th > 8 && th < 26 ? 1.1 : 0) - 0.5 * (1 - Math.cos(th * Math.PI / 180)), pts = [];
  for (let th = -10; th <= 82; th += 4) pts.push([cyl(th), top(th)]);
  p.poly([[cyl(-10), -0.6], ...pts, [cyl(82), -0.6]], col, { rim: 0.04, jit: 0.04 });
  for (const y of [0.3, 4.2]) { pilasters(p, -3, 78, 10.4, y, 3.9, lighten(col, 0.18)); const st = []; for (let th = -10; th <= 82; th += 6) st.push([cyl(th), y + 3.9 + 0.32]); stripAlong(p, st, 0.32, lighten(col, 0.24), { sh: 0.2 }); }
  arcade(p, 2.2, 76, 10.4, 0.75, 2.6, 3.3, lighten(col, 0.4)); arcade(p, 2.2, 76, 10.4, 4.65, 2.5, 3.3, lighten(col, 0.4));
};
ART.co_outer = (p, C) => {
  const col = C.stone, lt = C.stoneL, rad = Math.PI / 180, yT = th => 16.2 - 0.9 * (1 - Math.cos(th * rad)), yB = th => 0.4 * (1 - Math.cos(th * rad)), top = [], bot = [];
  for (let th = -80; th <= 14; th += 3.6) { top.push([cyl(th), yT(th)]); bot.push([cyl(th), yB(th) - 0.6]); }
  // the brick buttress that props up the broken end; it sits behind the travertine edge
  const bx = y => (y > 8.6 ? 15.7 + (16.1 - y) / 7.5 * 2.5 : 18.2), bc = C.brick;
  p.poly([[cyl(13), -0.6], [cyl(13), 16.1], [15.7, 16.1], [18.2, 8.6], [18.2, -0.6]], bc, { rim: 0.035, jit: 0.02 });
  for (let y = 0.35; y < 15.6; y += 0.5) p.rect(15.25, y, bx(y) - 15.4, 0.04, darken(bc, 0.14), { rim: 0, sh: 0, jit: 0.004, grad: 0 });
  for (const [ay, ah] of [[0.9, 2.5], [4.75, 2.4], [8.6, 2.3]]) p.arch(15.75, ay, bx(ay + ah) - 16.2, ah, darken(bc, 0.26), { rim: 0.02, sh: 0, grad: 0.04 });
  p.poly(bot.slice().reverse().concat(top), col, { rim: 0.045, jit: 0.012 });
  const SH = 3.85, y0 = 0.5;
  for (let s = 0; s < 3; s++) {
    const st = []; for (let th = -80; th <= 14; th += 4) st.push([cyl(th), y0 + (s + 1) * SH + 0.34 - 0.6 * (s + 1) / 4 * (1 - Math.cos(th * rad))]);
    pilasters(p, -79.7, 14, 9.4, y0 + s * SH, SH, lt); stripAlong(p, st, 0.34, lt, { sh: 0.2 });
  }
  for (let s = 0; s < 3; s++) arcade(p, -75, 10, 9.4, y0 + s * SH + 0.5, 2.55, 2.9, lighten(col, 0.45));
  for (let th = -75; th <= 10; th += 9.4) { const x1 = cyl(th - 1.4), x2 = cyl(th + 1.4); if (x2 - x1 > 0.16 && Math.round((th + 75) / 9.4) % 2 === 0) p.rect(x1, 13.5, x2 - x1, 0.95, C.arch, { rim: 0.015, sh: 0, grad: 0, jit: 0.004 }); }
  pilasters(p, -79.7, 14, 9.4, 12.4, 3.4, lt);
};
ART.co_piazza = (p, C) => {
  p.ridge([[-0.6, 1.5], [6, 1.8], [13, 1.5], [20, 1.8], [26, 1.5]], C.pave, {});
  p.rect(-0.6, 1.0, 26.6, 0.34, lighten(C.pave, 0.25), { rim: 0.02, sh: 0.18, jit: 0.006 });
  E.tree(p, 1.4, 1.4, 2.6, C.pine2); E.tree(p, 24.2, 1.4, 2.4, C.pine2);
  for (const x of [5.6, 12.4, 18.2]) { p.rect(x, 1.5, 0.09, 2.2, DARK, { rim: 0, sh: 0.15, jit: 0 }); p.circ(x + 0.045, 3.85, 0.2, '#FFE9A8', { rim: 0.015, sh: 0.15, n: 8 }); }
  tinyFolk(p, [7.4, 8.1, 9.6, 14.6, 15.3, 16.6, 20.4], 1.6, 1.7, [C.terra, C.blue, '#F7F1E1', '#F2C14A', C.pine2]);
  p.rect(21.9, 1.5, 0.12, 5.6, '#7A6A5A', { rim: 0, sh: 0.2, jit: 0 }); p.circ(21.96, 7.2, 0.14, '#E8C06A', { rim: 0, sh: 0.1, n: 7 });
};
ART.co_pines = (p, C) => {
  E.umbrella(p, 1.2, 0, 12.6, C.pine, { lean: 0.4, wide: 0.42 }); E.umbrella(p, 24.2, 0, 13.4, C.pine, { lean: -0.4, wide: 0.44 });
  E.bush(p, 2.4, 0, 4.0, 1.5, C.pine2, { two: C.pine }); E.bush(p, 23.4, 0, 3.6, 1.4, C.pine2, { two: C.pine });
};
ART.co_street = (p, C) => {
  p.ridge([[-0.6, 2.4], [6, 2.6], [13, 2.4], [20, 2.6], [26, 2.4]], C.road, {}); p.rect(-0.6, 2.0, 26.6, 0.3, lighten(C.road, 0.22), { rim: 0.02, sh: 0.15, jit: 0.006 });
  for (let i = 0; i < 26; i++) p.ell(p.rnd(0.4, 25), p.rnd(0.2, 1.8), p.rnd(0.22, 0.4), 0.13, darken(C.road, 0.1), { rim: 0, sh: 0, grad: 0, n: 8 });
  E.person(p, 5.4, 2.5, 4.4, { top: C.terra, bot: '#4A3E36', hat: 'brim', hatCol: '#F3E3B8' }); E.person(p, 7.0, 2.5, 4.2, { top: '#F7F1E1', long: 1, sash: C.blue, hair: '#5B3A22', flip: 1 });
  p.poly([[6.0, 5.2], [6.5, 5.2], [6.25, 4.5]], '#D9A066', { rim: 0.01, sh: 0.1, jit: 0 }); p.circ(6.25, 5.4, 0.3, '#F7B7C8', { rim: 0.015, sh: 0.1, n: 8 });
  E.person(p, 19.4, 2.5, 4.4, { top: C.blue, bot: '#5A4636', arm: 'up', flip: 0 }); p.line(21.05, 6.6, 21.05, 7.5, 0.06, DARK, { sh: 0 }); p.poly(ellPts(21.05, 7.4, 1.5, 0.95, 12, 0, Math.PI), C.terra, { rim: 0.03, sh: 0.2, jit: 0.006 });
  E.pigeon(p, 12.2, 2.4, 0.9, '#8E97A6'); E.pigeon(p, 23.6, 2.5, 0.85, '#A7AFBC', { flip: 1 });
};
ART.co_front = (p, C) => {
  E.bush(p, 2.2, 0, 5.4, 5.2, C.pine, { two: C.pine2, n: 6 }); for (const [x, y] of [[0.9, 3.4], [2.3, 4.6], [3.6, 3.6], [1.6, 2.2], [3.0, 2.4], [4.2, 1.6]]) E.flower(p, x, y, 0.36, '#F29BB2', { c2: '#FFE08A' });
  p.rect(5.4, -0.6, 2.4, 3.6, C.stone, { rim: 0.035, sh: 0.3 }); for (let i = 0; i < 5; i++) p.rect(5.62 + i * 0.44, 0.1, 0.07, 2.7, C.stone2, { rim: 0, sh: 0, jit: 0, grad: 0 }); p.rect(5.2, 2.9, 2.8, 0.45, C.stoneL, { rim: 0.03, sh: 0.25 });
  E.cat(p, 6.5, 3.35, 2.0, '#E8963F');
  E.bush(p, 23.2, 0, 5.2, 4.6, C.pine, { two: C.pine2, n: 6 }); for (const [x, y] of [[21.8, 2.6], [23.0, 3.8], [24.4, 3.0], [22.6, 1.6], [24.8, 1.6]]) E.flower(p, x, y, 0.36, '#F29BB2', { c2: '#FFE08A' });
  E.grass(p, 8.4, 0, 3.2, 0.9, C.pine2); E.grass(p, 15.0, 0, 4.2, 1.0, C.pine2); p.poly([[11.6, -0.3], [14.2, -0.3], [14.0, 0.9], [11.9, 1.0]], C.stone2, { rim: 0.03, jit: 0.03 });
};
