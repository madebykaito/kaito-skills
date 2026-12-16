// 02_petra.js : the paper layers of spread 2, Petra, from the sky card at the back to the front layer.
// Every ART.<name>(p, C, L) draws ONE layer on its own sheet: p = the Paper, C = the spread's colours from book.json, L = the layer's entry.
import { E, curve, rectPts, ellPts, archPts, blobPts, cloudPts, leafPts, mix, lighten, darken } from 'paper';
import { ART, skyCard, band, along, crestY, stripAlong, wall, tower, facets, tinyFolk, stepPts } from 'artkit';

const DARK = '#3d2a20';

function strata(p, ys, cols, amp = 0.45) { ys.forEach((y, i) => band(p, y, amp, cols[i % cols.length], { sh: 0.16 })); }
function cliffSide(p, pts, col, C, ys) { p.poly(pts, col, { rim: 0.045, jit: 0.05 }); p.clip(pts, () => strata(p, ys, [darken(col, 0.12), lighten(col, 0.1), darken(col, 0.2), col])); }
ART.pt_sky = (p, C) => { // dusk: the slot of the Siq shows a moon and stars
  skyCard(p, C.sky); band(p, 24.6, 0.3, C.sky2); band(p, 21.2, 0.4, C.dusk); p.x.translate((p.w - 25.4) / 2, 0);
  for (const [x, y, r] of [[9.2, 28.4, 0.2], [16.4, 28.0, 0.17], [12.2, 26.2, 0.14], [14.6, 25.4, 0.16], [10.6, 25.6, 0.13], [13.6, 28.6, 0.13], [7.6, 27.2, 0.15], [18.0, 26.6, 0.14]]) p.poly([[x, y + r * 1.7], [x + r * 0.4, y + r * 0.4], [x + r * 1.7, y], [x + r * 0.4, y - r * 0.4], [x, y - r * 1.7], [x - r * 0.4, y - r * 0.4], [x - r * 1.7, y], [x - r * 0.4, y + r * 0.4]], '#FFF3C4', { rim: 0.012, sh: 0.2, jit: 0.004 });
};
ART.pt_cliff = (p, C) => { // the notch at the top lets the dusk sky and the moon show; it is low enough to be whole in the 7:8 frame
  p.ridge([[-0.6, 26.2], [3, 26.9], [6.5, 25.5], [8.6, 25.2], [10.2, 21.6], [11.2, 19.4], [12.9, 18.7], [14.6, 19.4], [15.6, 21.6], [17.2, 25.2], [19, 25.1], [22.5, 26.9], [26, 26.1]], C.rose2, { jit: 0.05, seg: 5 });
  strata(p, [16.4, 13.6, 10, 6.6, 3], [C.rose, C.rose2, C.roseL, mix(C.rose2, C.red, 0.5)]);
  p.poly([[6.4, -0.6], [19.0, -0.6], [19.2, 16.6], [17.6, 18.1], [8.0, 18.2], [6.3, 16.8]], C.maroon, { rim: 0.05, sh: 0.3, jit: 0.05 });
};
ART.pt_upper = (p, C) => {
  const L = C.roseL, M = C.rose, S = { rim: 0.03, sh: 0.26, jit: 0.008 };
  p.rect(0.3, -0.6, 10.2, 10.1, C.dark, { rim: 0.03, sh: 0.2 });
  p.rect(4.1, 0.9, 2.6, 5.0, '#2b0f0d', { rim: 0.03, sh: 0, grad: 0 }); p.rect(3.8, 5.9, 3.2, 0.4, C.red, S);
  for (let i = 0; i < 3; i++) p.rect(3.3 - i * 0.35, 0.6 - i * 0.3, 4.2 + i * 0.7, 0.3, mix(C.red, C.rose, i / 3), S);
  // side pavilions and the round tholos, each on the ledge
  for (const sx of [0.2, 8.1]) { p.rect(sx + 0.15, 9.9, 2.2, 3.7, M, S); p.arch(sx + 0.85, 10.5, 0.8, 2.2, C.maroon, { rim: 0.02, sh: 0, grad: 0 }); for (const cx of [sx + 0.2, sx + 1.85]) { p.rect(cx, 9.9, 0.46, 3.7, L, S); p.rect(cx - 0.08, 13.35, 0.62, 0.25, L, S); } p.rect(sx, 13.6, 2.5, 0.62, L, S); }
  p.poly([[0.2, 14.22], [2.7, 14.22], [2.7, 15.7]], L, S); p.poly([[8.1, 14.22], [10.6, 14.22], [8.1, 15.7]], L, S);
  p.rect(4.0, 9.9, 2.8, 3.5, M, S); for (const cx of [4.05, 5.17, 6.29]) { p.rect(cx, 9.9, 0.46, 3.5, L, S); p.rect(cx - 0.07, 13.18, 0.6, 0.22, L, S); }
  p.rect(3.8, 13.4, 3.2, 0.58, L, S); p.poly(curve([[3.85, 13.98], [4.25, 15.0], [5.0, 15.9], [5.4, 16.2], [5.8, 15.9], [6.55, 15.0], [6.95, 13.98]], 4), M, S);
  p.rect(5.22, 16.1, 0.36, 0.5, L, S); p.ell(5.4, 17.0, 0.5, 0.6, L, { rim: 0.025, sh: 0.2 }); p.rect(5.3, 17.5, 0.2, 0.5, L, S);
  p.rect(0, 9.35, 10.8, 0.58, L, { rim: 0.035, sh: 0.3, jit: 0.008 });
};
ART.pt_lower = (p, C) => {
  const L = C.roseL, M = C.rose, S = { rim: 0.03, sh: 0.28, jit: 0.008 };
  p.rect(0, -0.6, 11.6, 1.1, M, S); p.rect(0.25, 0.5, 11.1, 0.42, L, S);
  for (let i = 0; i < 6; i++) { const cx = 0.9 + i * 1.96; p.rect(cx - 0.33, 0.9, 0.66, 5.7, L, S); p.rect(cx - 0.44, 0.9, 0.88, 0.26, L, S); p.rect(cx - 0.46, 6.3, 0.92, 0.32, lighten(L, 0.2), S); for (const dx of [-0.13, 0.1]) p.rect(cx + dx, 1.3, 0.035, 4.8, mix(L, M, 0.8), { rim: 0, sh: 0, jit: 0, grad: 0 }); }
  p.rect(0.25, 6.55, 11.1, 1.0, L, S); p.rect(0.4, 6.92, 10.8, 0.2, M, { rim: 0, sh: 0, jit: 0.004 });
  p.rect(0.25, 7.55, 2.2, 0.95, M, S); p.rect(9.15, 7.55, 2.2, 0.95, M, S);
  p.poly([[2.3, 7.55], [9.3, 7.55], [5.8, 9.45]], L, S); p.poly([[3.3, 7.8], [8.3, 7.8], [5.8, 9.1]], M, { rim: 0.02, sh: 0.12, jit: 0.006 }); p.circ(5.8, 9.75, 0.3, L, { rim: 0.02, sh: 0.2 });
};
ART.pt_sides = (p, C) => {
  const ys = [22.5, 19, 15.6, 12, 8.6, 5.2, 2];
  cliffSide(p, [[-0.6, -0.6], [5.6, -0.6], ...curve([[5.6, 0], [6.3, 6], [5.7, 12], [6.6, 18], [5.4, 22.5], [3.6, 25.2], [-0.6, 24.6]], 5)], C.rose, C, ys);
  cliffSide(p, [[26, -0.6], [19.8, -0.6], ...curve([[19.8, 0], [19.2, 6], [19.9, 12], [18.9, 18], [20.3, 22.5], [22, 25.4], [26, 24.8]], 5)], C.rose, C, ys);
  facets(p, [[[5.0, 1], [6.1, 6], [5.5, 12], [6.3, 17.6], [5.4, 17], [4.6, 11], [5.1, 6]], [[20.3, 1], [19.5, 6], [20.2, 12], [19.2, 17.6], [20.1, 17], [21, 11], [20.5, 6]]], C.roseL, { sh: 0.08 });
  for (const [x, w, h] of [[1.6, 1.7, 2.6], [22.4, 1.5, 2.3]]) { p.rect(x - 0.18, 0.6, w + 0.36, h + 0.3, C.roseL, { rim: 0.02, sh: 0.2 }); p.rect(x, 0.6, w, h, C.maroon, { rim: 0.02, sh: 0, grad: 0 }); }
};
ART.pt_siq1 = (p, C) => {
  const ys = [24.5, 21, 17.4, 13.6, 10, 6.4, 3];
  cliffSide(p, [[-0.6, -0.6], [6.4, -0.6], ...curve([[6.4, 0], [7.2, 5], [6.2, 10], [7.8, 15], [8.9, 20], [9.6, 24], [8.6, 27.2], [-0.6, 27.6]], 5)], C.red, C, ys);
  cliffSide(p, [[26, -0.6], [19.3, -0.6], ...curve([[19.3, 0], [18.4, 5], [19.6, 10], [18.2, 15], [17.2, 20], [16.3, 24], [17.0, 27.4], [26, 27.6]], 5)], C.red, C, ys);
  facets(p, [[[5.8, 1], [6.9, 5], [5.9, 10], [7.5, 15], [8.6, 20], [7.8, 20], [6.6, 15], [5.2, 10], [6.0, 5]], [[19.9, 1], [18.7, 5], [19.9, 10], [18.5, 15], [17.5, 20], [18.3, 20], [19.4, 15], [20.6, 10], [19.6, 5]]], C.rose2, { sh: 0.08 });
};
ART.pt_siq2 = (p, C) => {
  const ys = [25, 21.4, 17.6, 13.8, 10, 6.2, 2.6];
  cliffSide(p, [[-0.6, -0.6], [4.4, -0.6], ...curve([[4.4, 0], [5.4, 6], [4.6, 12], [6.6, 18], [8.6, 23], [10.4, 27], [9.6, 28.6], [-0.6, 28.6]], 5)], C.maroon, C, ys);
  cliffSide(p, [[26, -0.6], [21.2, -0.6], ...curve([[21.2, 0], [20.2, 6], [21.4, 12], [19.4, 18], [17.6, 23], [15.6, 27], [16.2, 28.6], [26, 28.6]], 5)], C.maroon, C, ys);
  facets(p, [[[3.9, 1], [5.1, 6], [4.3, 12], [6.3, 18], [8.3, 23], [7.4, 23], [5.4, 18], [3.4, 12], [4.2, 6]], [[21.7, 1], [20.5, 6], [21.7, 12], [19.7, 18], [17.9, 23], [18.8, 23], [20.6, 18], [22.6, 12], [21.4, 6]]], C.red, { sh: 0.08 });
};
ART.pt_camels = (p, C) => {
  p.ridge([[-0.6, 2.4], [4, 3.0], [9, 2.5], [14, 3.0], [19, 2.4], [26, 2.9]], C.sand, {});
  p.ridge([[-0.6, 1.3], [6, 1.8], [13, 1.2], [20, 1.7], [26, 1.3]], C.sand2, { sh: 0.2 });
  for (let i = 0; i < 16; i++) p.ell(p.rnd(0.5, 25), p.rnd(0.3, 2.2), p.rnd(0.12, 0.3), 0.07, darken(C.sand2, 0.12), { rim: 0, sh: 0, grad: 0, n: 8 });
  E.person(p, 5.0, 2.8, 4.2, { top: '#F7F1E1', bot: '#3B5B7A', arm: 'cam', hat: 'brim' });
  p.line(17.9, 4.9, 16.3, 6.7, 0.05, DARK, { sh: 0 });
  E.person(p, 18.8, 2.5, 4.5, { top: C.teal, long: 1, hat: 'scarf', hatCol: '#F7F1E1', sash: C.sand2, flip: 1 });
};
ART.pt_front = (p, C) => {
  E.rock(p, 2.0, 0, 5.2, 5.0, C.dark); E.rock(p, 5.4, 0, 2.6, 2.2, C.maroon); E.rock(p, 23.5, 0, 4.8, 5.4, C.dark); E.rock(p, 20.4, 0, 2.6, 2.0, C.maroon);
  p.ridge([[-0.6, 0.9], [6, 1.2], [13, 0.8], [20, 1.2], [26, 0.9]], C.sand2, { sh: 0.2 });
  E.grass(p, 6.4, 0.6, 1.8, 1.5, '#8A8F4E'); E.grass(p, 18.0, 0.6, 1.6, 1.3, '#8A8F4E'); E.rock(p, 10.4, 0.5, 1.0, 0.5, C.red); E.rock(p, 15.2, 0.5, 0.8, 0.45, C.rose2);
};
