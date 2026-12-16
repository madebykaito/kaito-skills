// 05_machu_picchu.js : the paper layers of spread 5, Machu Picchu, from the sky card at the back to the front layer.
// Every ART.<name>(p, C, L) draws ONE layer on its own sheet: p = the Paper, C = the spread's colours from book.json, L = the layer's entry.
import { E, curve, rectPts, ellPts, archPts, blobPts, cloudPts, leafPts, mix, lighten, darken } from 'paper';
import { ART, skyCard, band, along, crestY, stripAlong, wall, tower, facets, tinyFolk, stepPts } from 'artkit';

const DARK = '#3d2a20';

function hut(p, x, y, w, h, col, o = {}) {
  const S = { rim: 0.025, sh: 0.26, jit: 0.012 };
  p.poly([[x, y], [x + w, y], [x + w, y + h * 0.62], [x + w / 2, y + h], [x, y + h * 0.62]], col, S);
  if (o.roof) p.poly([[x - 0.25, y + h * 0.56], [x + w + 0.25, y + h * 0.56], [x + w / 2 + 0.1, y + h * 1.12], [x + w / 2 - 0.1, y + h * 1.12]], o.roof, S);
  const ww = Math.min(0.42, w * 0.2); p.poly([[x + w / 2 - ww / 2, y + h * 0.1], [x + w / 2 + ww / 2, y + h * 0.1], [x + w / 2 + ww * 0.36, y + h * 0.5], [x + w / 2 - ww * 0.36, y + h * 0.5]], o.dark ?? '#4a4338', { rim: 0.012, sh: 0, grad: 0, jit: 0.004 });
}
function incaWall(p, x0, x1, h0, h1, cols) { // fitted polygonal blocks, no mortar
  const rows = Math.ceil(Math.max(h0, h1) / 0.95);
  for (let r = 0; r < rows; r++) { let x = x0 - p.rnd(0, 0.8); const y = -0.3 + r * 0.95; while (x < x1) { const w = p.rnd(1.0, 1.9), t = Math.max(0, Math.min(1, (x + w / 2 - x0) / (x1 - x0))), top = h0 + (h1 - h0) * t; if (y < top - 0.3) { const hh = Math.min(0.93, top - y); p.poly([[x + 0.02, y + p.rnd(0, 0.05)], [x + w - 0.02, y + p.rnd(0, 0.05)], [x + w - p.rnd(0.02, 0.1), y + hh], [x + p.rnd(0.02, 0.1), y + hh - p.rnd(0, 0.06)]], p.pick(cols), { rim: 0.028, sh: 0.2, jit: 0.02, sb: 0.06, sx: 0.02, sy: 0.03 }); } x += w; } }
}
ART.mp_sky = (p, C) => { // mist and no sun
  skyCard(p, C.sky); band(p, 22.6, 0.6, C.sky2); band(p, 17.2, 0.6, C.mist); band(p, 13.0, 0.5, lighten(C.sky2, 0.3)); p.x.translate((p.w - 25.4) / 2, 0);
  E.cloud(p, 5.0, 26.6, 4.6, 1.3, '#fff', { sh: 0.16, two: '#E4EEF0' }); E.cloud(p, 21.0, 24.4, 5.2, 1.5, '#fff', { sh: 0.16, two: '#E4EEF0' }); E.cloud(p, 13.6, 27.6, 3.2, 0.9, '#fff', { sh: 0.14 }); E.cloud(p, 2.4, 19.6, 3.6, 1.0, '#F7FAF9', { sh: 0.14 }); E.cloud(p, 23.4, 18.2, 3.4, 1.0, '#F7FAF9', { sh: 0.14 });
};
ART.mp_andes = (p, C) => {
  p.poly([[-0.6, -0.6], [-0.6, 9], [2, 12.5], [3.6, 10.6], [6.2, 15.6], [8.4, 12], [10, 13.4], [12.6, 10], [15, 12.8], [17.2, 11], [19.6, 16.2], [21.8, 12.4], [23.4, 13.6], [26, 10.5], [26, -0.6]], C.slate, { rim: 0.045, jit: 0.05 });
  facets(p, [[[4.3, 11.6], [6.2, 15.4], [6.4, 12.6], [5.4, 9.8]], [[17.8, 11.6], [19.6, 16], [19.8, 12.8], [18.8, 9.8]], [[0.2, 9.6], [2, 12.3], [2.2, 10], [1.2, 8]], [[13.6, 10.8], [15, 12.6], [15.2, 10.6], [14.2, 9]]], C.slate2, { sh: 0.1 });
  for (const [x, y, s] of [[6.2, 15.6, 1], [19.6, 16.2, 1.1], [2, 12.5, 0.6], [15, 12.8, 0.6], [10, 13.4, 0.5], [23.4, 13.6, 0.5]]) p.poly([[x - 1.0 * s, y - 1.8 * s], [x, y], [x + 1.05 * s, y - 1.7 * s], [x + 0.45 * s, y - 1.35 * s], [x - 0.05 * s, y - 2.0 * s], [x - 0.5 * s, y - 1.4 * s]], '#FDFEFB', { rim: 0.03, sh: 0.2, jit: 0.02 });
  band(p, 5.2, 0.5, mix(C.slate, C.mist, 0.45), { sh: 0.15 });
};
ART.mp_green = (p, C) => {
  const col = mix(C.peak, C.slate, 0.45);
  p.ridge([[-0.6, 11], [2.2, 13.8], [4.6, 11.2], [7, 7.4], [10, 6.2], [13.5, 6.6], [17, 7.2], [19.6, 10.6], [22, 12.6], [24.2, 10.8], [26, 11.6]], col, {});
  facets(p, [[[0.4, 10.6], [2.2, 13.5], [2.8, 10.6], [1.6, 8]], [[19.4, 9.6], [22, 12.3], [22.4, 9.6], [21, 7.4]]], lighten(col, 0.16));
  band(p, 4.0, 0.5, mix(col, C.mist, 0.4), { sh: 0.15 });
};
ART.mp_huayna = (p, C) => {
  p.ridge([[-0.6, 5.6], [3, 6.4], [5.4, 8.6], [7.4, 11.0], [8.6, 10.4], [9.6, 8.2], [10.6, 7.6], [11.6, 9.0], [12.6, 13.2], [13.6, 17.0], [14.5, 18.9], [15.4, 17.6], [16.4, 14.2], [17.8, 10.6], [19.8, 8.0], [22.5, 6.6], [26, 5.8]], C.peak, { seg: 5, jit: 0.045 });
  facets(p, [[[12.0, 9.4], [12.7, 13.2], [13.7, 17], [14.4, 18.6], [14.2, 15], [13.6, 11.5], [13.0, 8.8]], [[5.6, 8.0], [7.4, 10.8], [7.6, 9.0], [6.8, 7.2]], [[2.4, 5.4], [5.2, 8.0], [5.6, 6.4], [3.6, 4.6]]], C.peak2, { sh: 0.1 });
  facets(p, [[[15.0, 16.6], [15.6, 14.8], [15.9, 13.4], [15.4, 13.6], [14.9, 15.2]], [[16.6, 11.2], [17.5, 9.8], [17.0, 9.6]], [[8.8, 9.8], [9.4, 8.6], [9.0, 8.2]]], darken(C.peak, 0.14), { sh: 0.08, jit: 0.02 });
  for (const [x, y, w] of [[13.6, 16.3, 1.7], [13.9, 17.2, 1.3], [14.15, 18.0, 0.8]]) p.rect(x, y, w, 0.1, C.stone, { rim: 0, sh: 0.1, jit: 0.004, grad: 0 });
  for (let i = 0; i < 9; i++) p.poly(blobPts(p.rnd(1, 24.5), p.rnd(1.5, 5.4), p.rnd(0.9, 1.6), p.rnd(0.6, 1.0), p.r), p.pick([C.peak, C.peak2, darken(C.peak, 0.1)]), { rim: 0.025, sh: 0.18 });
};
ART.mp_ruins = (p, C) => {
  const c = curve([[-0.6, 5.6], [4, 6.6], [8, 7.6], [12.5, 7.0], [17, 7.8], [21, 6.6], [26, 5.4]], 6);
  p.ridge(c, C.terrace2, { raw: true }); p.ridge([[-0.6, 3.8], [6, 4.6], [12.5, 5.0], [19, 4.4], [26, 3.6]], C.terrace, { sh: 0.2 });
  const S = [C.stone, C.stone2, lighten(C.stone, 0.15)];
  for (const [x, w, h] of [[1.4, 1.5, 1.3], [3.2, 2.0, 1.6], [5.6, 1.4, 1.3], [9.4, 1.7, 1.5], [11.4, 1.3, 1.2], [13.4, 2.1, 1.6], [18.2, 1.6, 1.4], [20.2, 1.9, 1.5], [22.6, 1.4, 1.2]]) hut(p, x, crestY(c, x + w / 2) - 0.25, w, h, p.pick(S));
  for (let i = 0; i < 3; i++) p.rect(6.6 + i * 0.25, crestY(c, 7.5) - 0.3 + i * 0.42, 2.1 - i * 0.5, 0.44, i % 2 ? C.terrace : C.stone2, { rim: 0.02, sh: 0.2 });
  p.poly(curve([[15.6, 7.2], [15.5, 8.6], [16.0, 9.2], [16.8, 9.2], [17.3, 8.6], [17.2, 7.2]], 3), C.stone, { rim: 0.03, sh: 0.25 }); p.rect(16.2, 8.0, 0.4, 0.5, '#4a4338', { rim: 0, sh: 0, grad: 0 });
  for (const [x, w, y] of [[0.4, 4.2, 4.8], [7.6, 5.6, 5.4], [15.6, 6.4, 5.0], [21.0, 4.4, 4.2]]) { p.rect(x, y, w, 0.42, C.stone2, { rim: 0.02, sh: 0.2, jit: 0.008 }); for (let k = 0; k < Math.floor(w / 0.8); k++) p.poly([[x + 0.3 + k * 0.8, y + 0.08], [x + 0.56 + k * 0.8, y + 0.08], [x + 0.52 + k * 0.8, y + 0.34], [x + 0.34 + k * 0.8, y + 0.34]], '#5d5547', { rim: 0, sh: 0, jit: 0, grad: 0 }); }
  for (let i = 0; i < 7; i++) p.rect(11.9 + i * 0.16, 4.5 - i * 0.42, 0.7, 0.3, lighten(C.stone, 0.2), { rim: 0.01, sh: 0.12, jit: 0.004 });
};
ART.mp_terraces = (p, C) => {
  for (let i = 0; i < 5; i++) {
    const y = 5.3 - i * 1.02, c = curve([[-0.6, y + 0.3], [5, y + 0.45 - i * 0.05], [11, y + 0.1], [17, y - 0.5 - i * 0.12], [22, y - 1.2 - i * 0.16], [26, y - 1.6 - i * 0.2]], 6);
    p.ridge(c, i % 2 ? C.terrace : C.terrace2, { raw: true, sh: 0.3 }); stripAlong(p, c.map(q => [q[0], q[1] - 0.34]), 0.36, i % 2 ? C.stone : C.stone2, { sh: 0.12 });
  }
  hut(p, 20.6, 3.5, 1.8, 1.4, C.stone, { roof: C.thatch }); hut(p, 23.0, 2.8, 1.5, 1.2, C.stone2);
  for (let i = 0; i < 10; i++) p.rect(8.0 + i * 0.3, 5.2 - i * 0.5, 0.9, 0.2, lighten(C.stone, 0.25), { rim: 0.008, sh: 0.1, jit: 0.004 });
};
ART.mp_guard = (p, C) => {
  const c = curve([[-0.6, 4.6], [2.5, 5.3], [5.5, 4.9], [8.5, 3.4], [12, 2.2], [17, 1.8], [22, 2.6], [26, 3.4]], 6);
  p.ridge(c, C.terrace, { raw: true }); p.ridge([[-0.6, 2.2], [5, 2.8], [10, 1.6], [16, 1.0], [22, 1.4], [26, 2.0]], C.terrace2, { sh: 0.2 });
  p.rect(2.2, 4.9, 3.4, 1.8, C.stone, { rim: 0.03, sh: 0.28 }); for (let i = 0; i < 9; i++) p.rect(p.rnd(2.3, 5.0), p.rnd(5.0, 6.4), 0.5, 0.045, C.stone2, { rim: 0, sh: 0, jit: 0, grad: 0 });
  p.poly([[3.0, 4.9], [3.7, 4.9], [3.6, 6.1], [3.1, 6.1]], '#4a4338', { rim: 0.012, sh: 0, grad: 0 }); p.poly([[4.5, 5.5], [5.0, 5.5], [4.94, 6.1], [4.56, 6.1]], '#4a4338', { rim: 0.012, sh: 0, grad: 0 });
  p.poly([[1.7, 6.6], [6.1, 6.6], [5.1, 8.5], [2.7, 8.5]], C.thatch, { rim: 0.035, sh: 0.3, jit: 0.02 }); for (let i = 0; i < 7; i++) p.line(2.3 + i * 0.52, 6.75, 2.9 + i * 0.36, 8.35, 0.04, darken(C.thatch, 0.2), { sh: 0 });
  p.rect(2.6, 8.4, 2.6, 0.2, darken(C.thatch, 0.25), { rim: 0, sh: 0.15, jit: 0.006 });
  for (const [x, w, y] of [[12.6, 6.6, 1.9], [18.4, 7.6, 2.6]]) p.rect(x, y, w, 0.4, C.stone2, { rim: 0.02, sh: 0.2, jit: 0.008 });
  E.grass(p, 7.2, 3.6, 2.2, 0.9, C.terrace2); E.grass(p, 20.8, 2.9, 2.6, 0.9, C.terrace2); E.rock(p, 10.6, 2.4, 1.4, 0.8, C.stone2);
};
ART.mp_llamas = (p, C) => {
  p.ridge([[-0.6, 2.4], [5, 2.9], [11, 2.5], [17, 3.0], [22, 2.5], [26, 2.8]], C.terrace, {}); p.ridge([[-0.6, 1.2], [8, 1.6], [17, 1.1], [26, 1.5]], C.terrace2, { sh: 0.2 });
  for (let i = 0; i < 9; i++) E.grass(p, p.rnd(0.5, 23.5), p.rnd(0.3, 1.8), p.rnd(0.9, 1.5), 0.6, darken(C.terrace2, 0.14), { sh: 0.1 });
  E.llama(p, 14.6, 2.75, 4.8, C.llama2, { graze: 1, flip: 1 }); E.llama(p, 11.2, 2.55, 2.9, C.llama, {});
  p.line(20.6, 2.7, 21.0, 6.5, 0.08, '#7A5B40', { sh: 0.15 }); E.person(p, 19.2, 2.7, 4.6, { top: C.red, long: 1, hat: 'chullo', hatCol: C.orange, sash: '#F2C14A', flip: 0 });
};
ART.mp_front = (p, C) => {
  incaWall(p, -0.6, 6.4, 3.9, 2.1, [C.stone, C.stone2, lighten(C.stone, 0.14), mix(C.stone, C.stoneD, 0.3)]);
  incaWall(p, 19.4, 26, 2.3, 4.4, [C.stone, C.stone2, lighten(C.stone, 0.14), mix(C.stone, C.stoneD, 0.3)]);
  E.grass(p, 0, 3.4, 3.4, 1.6, C.terrace2); E.grass(p, 22.4, 3.8, 3.4, 1.7, C.terrace2); E.grass(p, 6.6, 0, 4.4, 1.1, C.terrace2); E.grass(p, 14.6, 0, 4.6, 1.1, C.terrace2); E.grass(p, 10.6, 0, 4.2, 0.7, C.peak2);
  for (const [x, y] of [[1.0, 4.9], [2.4, 4.5], [23.4, 5.4], [24.8, 4.9], [8.0, 1.0], [16.8, 1.0]]) E.flower(p, x, y, 0.3, C.orange, { c2: '#FFE08A' });
};
