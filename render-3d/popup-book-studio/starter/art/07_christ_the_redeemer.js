// 07_christ_the_redeemer.js : the paper layers of spread 7, Christ the Redeemer, from the sky card at the back to the front layer.
// Every ART.<name>(p, C, L) draws ONE layer on its own sheet: p = the Paper, C = the spread's colours from book.json, L = the layer's entry.
import { E, curve, rectPts, ellPts, archPts, blobPts, cloudPts, leafPts, mix, lighten, darken } from 'paper';
import { ART, skyCard, band, along, crestY, stripAlong, wall, tower, facets, tinyFolk, stepPts } from 'artkit';

const DARK = '#3d2a20';

ART.cr_sky = (p, C) => { // a storm is coming in: no sun
  skyCard(p, C.sky); band(p, 19.4, 0.5, C.sky2); band(p, 12.4, 0.5, C.sky3); p.x.translate((p.w - 25.4) / 2, 0);
  E.cloud(p, 9.6, 27.4, 3.4, 1.1, '#fff', { sh: 0.16 }); E.cloud(p, 2.6, 20.4, 3.0, 1.0, '#fff', { sh: 0.16 }); E.cloud(p, 24.2, 21.2, 3.6, 1.2, '#93A0B5', { sh: 0.18, two: '#AEB9CA' }); E.cloud(p, 23.6, 27.2, 3.2, 1.1, '#7C8AA0', { sh: 0.18 });
};
ART.cr_bay = (p, C) => {
  p.ridge([[-0.6, 9.0], [3, 9.8], [12, 9.2], [16, 10.4], [19, 9.4], [22.5, 11], [26, 9.8]], C.hillFar, {});
  p.line(5.8, 13.2, 9.9, 10.1, 0.05, DARK, { sh: 0 });
  const sl = mix(C.hillFar, C.green1, 0.5);
  p.poly(curve([[7.4, 7.6], [8.6, 9.9], [10, 10.2], [11.2, 9.1], [11.9, 7.6]], 4), sl, { rim: 0.035 });
  p.poly(curve([[3.0, 7.6], [3.5, 10.7], [4.4, 12.7], [5.6, 13.4], [6.8, 12.7], [7.6, 10.7], [8.0, 7.6]], 5), sl, { rim: 0.04 });
  facets(p, [[[3.6, 10.1], [4.5, 12.5], [5.5, 13.2], [5.2, 11.1], [4.6, 8.9]]], lighten(sl, 0.2), { sh: 0.08, jit: 0.02 });
  band(p, 8.4, 0.14, C.sea, { n: 10, sh: 0.2 }); band(p, 6.6, 0.2, C.sea2, { n: 10, sh: 0.18 }); band(p, 4.8, 0.2, C.sea, { n: 10, sh: 0.18 }); band(p, 2.8, 0.2, C.sea2, { n: 10, sh: 0.18 });
  for (let i = 0; i < 16; i++) p.rect(p.rnd(0.5, 24), p.rnd(0.8, 7.9), p.rnd(0.5, 1.0), 0.07, '#EAF7FA', { rim: 0, sh: 0, jit: 0.004, grad: 0 });
};
ART.cr_city = (p, C) => {
  p.ridge([[-0.6, 4.4], [8, 4.7], [17, 4.3], [26, 4.6]], C.sand, {});
  let x = 0.4; while (x < 24.4) { const w = p.rnd(0.7, 1.25), h = p.rnd(1.5, 3.3), c = p.pick(['#FFFFFF', '#F7EFE2', '#F6D9C8', '#DCEBF2', '#FBE8B8']); p.rect(x, 4.1, w, h, c, { rim: 0.02, sh: 0.22, jit: 0.006 }); for (let k = 0; k < Math.floor(h / 0.55) - 1; k++) for (let j = 0; j < Math.floor(w / 0.36); j++) p.rect(x + 0.12 + j * 0.36, 4.5 + k * 0.55, 0.16, 0.26, '#7FA6BD', { rim: 0, sh: 0, jit: 0, grad: 0 }); x += w + p.rnd(0, 0.18); }
  band(p, 3.6, 0.12, lighten(C.sand, 0.3), { sh: 0.15, n: 9 });
};
ART.cr_hills = (p, C) => {
  const col = mix(C.green1, C.hillFar, 0.35);
  p.ridge([[-0.6, 5.2], [3, 5.8], [6.5, 5.3], [9.5, 5.9], [12.7, 5.6], [16.5, 6.6], [19.5, 9.6], [22.4, 11.8], [26, 10.2]], col, {});
  facets(p, [[[19.8, 8.6], [22.4, 11.6], [22.8, 8.8], [21.4, 6.6]]], lighten(col, 0.16));
  for (let i = 0; i < 14; i++) p.poly(blobPts(p.rnd(0.5, 25), p.rnd(1.5, 4.6), p.rnd(0.8, 1.4), p.rnd(0.5, 0.9), p.r), p.pick([col, lighten(col, 0.1), darken(col, 0.1)]), { rim: 0.02, sh: 0.15 });
  for (const tx of [1.6, 4.4, 7.2]) E.palm(p, tx, 4.6, 2.6, C.green3, { lean: 0.2 });
};
ART.cr_peak = (p, C) => {
  p.ridge([[-0.6, 3.0], [3.5, 3.8], [7, 5.6], [9.4, 8.0], [10.8, 10.2], [11.6, 10.9], [13.8, 10.9], [14.5, 10.2], [15.4, 7.8], [16.6, 6.2], [19.5, 4.6], [23, 3.6], [26, 3.2]], C.green1, { seg: 5 });
  p.poly([[13.9, 10.8], [14.5, 10.2], [15.4, 7.8], [16.4, 6.4], [15.3, 5.9], [14.5, 7.6], [13.7, 9.6]], C.rock, { rim: 0.03, sh: 0.15, jit: 0.04 }); p.poly([[14.2, 9.8], [14.9, 8.0], [15.5, 6.9], [15.0, 6.7], [14.4, 8.0]], lighten(C.rock, 0.25), { rim: 0.02, sh: 0.08, jit: 0.03 });
  facets(p, [[[7.6, 5.8], [9.6, 8.0], [10.9, 10.0], [10.6, 7.8], [9.4, 5.6]], [[3.0, 3.2], [6.6, 5.2], [7.0, 3.8], [4.6, 2.6]]], C.green2, { sh: 0.1 });
  for (let i = 0; i < 10; i++) p.poly(blobPts(p.rnd(1, 24.5), p.rnd(0.8, 3.0), p.rnd(0.9, 1.5), p.rnd(0.6, 0.9), p.r), p.pick([C.green1, C.green2, darken(C.green1, 0.1)]), { rim: 0.02, sh: 0.15 });
};
ART.cr_statue = (p, C) => {
  const cx = p.w / 2, S = { rim: 0.03, sh: 0.28, jit: 0.006 }, A = C.statue, B = C.statue2, D = C.statue3, py = 10.8, by = 13.2, k = 1.55, N0 = { rim: 0, sh: 0, jit: 0, grad: 0 };
  const F = (dx, dy) => [cx + dx * k, by + (dy - 14.9) * k], FP = a => a.map(q => F(q[0], q[1]));
  p.poly(curve([[cx - 4.8, -0.6], [cx - 3.5, 4], [cx - 2.4, 7.6], [cx - 1.7, 10.2], [cx - 1.4, py], [cx + 1.4, py], [cx + 1.7, 10.2], [cx + 2.4, 7.6], [cx + 3.5, 4], [cx + 4.8, -0.6]], 4), C.green2, { rim: 0.04, jit: 0.04 });
  facets(p, [[[cx - 3.0, 4.6], [cx - 2.0, 8.0], [cx - 1.4, 10.4], [cx - 1.0, 8.2], [cx - 1.7, 4.4]]], C.green3, { sh: 0.1 }); facets(p, [[[cx + 1.0, 10.6], [cx + 1.6, 9.8], [cx + 2.2, 7.4], [cx + 1.6, 7.2], [cx + 1.0, 9.2]]], C.rock, { sh: 0.1, jit: 0.03 });
  for (let i = 0; i < 6; i++) p.poly(blobPts(cx + p.rnd(-3.2, 3.2), p.rnd(1, 5), p.rnd(0.8, 1.3), p.rnd(0.5, 0.8), p.r), p.pick([C.green1, C.green3, C.green2]), { rim: 0.02, sh: 0.15 });
  // lookout with tiny visitors, for scale
  p.rect(cx - 2.5, py - 0.15, 5.0, 0.4, '#DCD6C6', S); p.rect(cx - 2.5, py + 0.72, 5.0, 0.055, '#8d8778', N0); for (let i = 0; i < 11; i++) p.rect(cx - 2.48 + i * 0.495, py + 0.25, 0.055, 0.5, '#8d8778', N0);
  tinyFolk(p, [cx - 2.1, cx - 1.6, cx + 1.55, cx + 2.05], py + 0.25, 1.05, ['#D9482F', '#F2C14A', '#2E8C8A', '#F7F1E1']);
  // pedestal
  p.poly([[cx - 1.0, py + 0.25], [cx + 1.0, py + 0.25], [cx + 0.84, by - 0.1], [cx - 0.84, by - 0.1]], B, S); p.rect(cx - 0.26, py + 0.25, 0.52, 0.95, D, { rim: 0.01, sh: 0, grad: 0 }); p.rect(cx - 0.95, by - 0.3, 1.9, 0.3, A, { rim: 0.015, sh: 0.15, jit: 0.004 });
  // the figure, arms 28 to height 30
  p.poly(FP([[-0.55, 14.9], [0.55, 14.9], [0.5, 16.6], [0.44, 17.95], [-0.44, 17.95], [-0.5, 16.6]]), A, S);
  p.poly(FP([[0.18, 14.9], [0.55, 14.9], [0.5, 16.6], [0.44, 17.9], [0.2, 17.9]]), B, { rim: 0, sh: 0, jit: 0.004, grad: 0 });
  for (const dx of [-0.3, -0.08, 0.14]) p.line(...F(dx, 15.0), ...F(dx * 0.7, 16.9), 0.05, D, { sh: 0 });
  p.poly(FP([[-2.05, 17.95], [-2.05, 17.6], [-1.5, 17.52], [-0.9, 17.2], [-0.42, 16.85], [0.42, 16.85], [0.9, 17.2], [1.5, 17.52], [2.05, 17.6], [2.05, 17.95], [1.5, 18.05], [0.5, 18.14], [-0.5, 18.14], [-1.5, 18.05]]), A, S);
  p.poly(FP([[-0.4, 18.1], [0.42, 18.1], [0.1, 17.1], [-0.15, 17.1]]), B, { rim: 0, sh: 0, jit: 0.004, grad: 0 });
  for (const s of [-1, 1]) p.poly(FP([[s * 2.05, 17.62], [s * 2.27, 17.66], [s * 2.27, 17.9], [s * 2.05, 17.92]]), lighten(A, 0.4), { rim: 0.012, sh: 0.12, jit: 0.004 });
  p.poly(FP([[-0.15, 18.05], [0.15, 18.05], [0.15, 18.35], [-0.15, 18.35]]), B, { rim: 0, sh: 0.1, jit: 0 }); p.circ(...F(0, 18.66), 0.37 * k, A, { rim: 0.02, sh: 0.2, n: 14 });
  p.poly(FP([[-0.38, 18.72], [-0.33, 18.98], [0, 19.1], [0.33, 18.98], [0.38, 18.72], [0.2, 18.9], [-0.2, 18.9]]), B, { rim: 0.01, sh: 0.1, jit: 0.004 });
  for (const s of [-1, 1]) p.poly(FP([[s * 0.39, 18.74], [s * 0.3, 18.36], [s * 0.44, 18.22]]), B, { rim: 0, sh: 0.08, jit: 0.004 });
};
ART.cr_forest = (p, C) => {
  p.ridge([[-0.6, 6.6], [3, 7.4], [6.5, 6.0], [10, 4.5], [14, 4.1], [18, 4.9], [21.5, 6.8], [26, 7.6]], C.green2, {});
  const c = curve([[-0.6, 6.6], [3, 7.4], [6.5, 6.0], [10, 4.5], [14, 4.1], [18, 4.9], [21.5, 6.8], [26, 7.6]], 6);
  for (let i = 0; i < 34; i++) { const x = p.rnd(0, 25.4), y = crestY(c, x) - p.rnd(0.1, 4.2); if (y > 0.6) p.poly(blobPts(x, y, p.rnd(0.7, 1.2), p.rnd(0.55, 0.9), p.r), p.pick([C.green3, C.green2, C.green1, lighten(C.green3, 0.12)]), { rim: 0.025, sh: 0.2 }); }
  p.line(1.4, 2.5, 12.2, 3.5, 0.16, '#B9B3A2', { sh: 0.15 });
  E.palm(p, 20.6, 3.0, 4.6, C.green3, { lean: 0.4 }); E.palm(p, 4.6, 4.2, 4.0, C.green3, { lean: -0.4 });
};
ART.cr_houses = (p, C) => {
  const c = curve([[-0.6, 6.2], [3, 6.6], [6.5, 4.8], [9.5, 2.6], [12.7, 1.8], [16, 2.8], [19.5, 5.0], [23, 6.8], [26, 6.2]], 6);
  p.ridge(c, C.green1, { raw: true }); p.ridge([[-0.6, 2.6], [5, 3.0], [12.7, 0.9], [20, 3.0], [26, 2.6]], darken(C.green1, 0.1), { sh: 0.2 });
  const H = C.houses, S = { rim: 0.02, sh: 0.24, jit: 0.008 };
  for (const side of [0, 1]) for (let row = 0; row < 4; row++) for (let k = 0; k < 4 - (row > 1 ? 1 : 0); k++) {
    const u = (k + 0.5 * (row % 2)) * 1.75 + p.rnd(-0.15, 0.15), x = side ? 25.2 - u - 1.3 : 0.2 + u, w = p.rnd(1.0, 1.45), h = p.rnd(0.85, 1.25), y = crestY(c, x + w / 2) - 1.0 - row * 1.25;
    if (y < 0.2 || y + h > crestY(c, x + w / 2) + 0.9) continue;
    const col = p.pick(H); p.rect(x, y, w, h, col, S); p.rect(x - 0.06, y + h - 0.04, w + 0.12, 0.2, darken(col, 0.3), { rim: 0, sh: 0.12, jit: 0.004 }); p.rect(x + 0.16, y + 0.28, 0.24, 0.32, '#3F5868', { rim: 0, sh: 0, jit: 0, grad: 0 }); if (w > 1.15) p.rect(x + w - 0.42, y + 0.28, 0.24, 0.32, '#3F5868', { rim: 0, sh: 0, jit: 0, grad: 0 }); p.rect(x + w / 2 - 0.1, y, 0.2, 0.42, darken(col, 0.4), { rim: 0, sh: 0, jit: 0, grad: 0 });
  }
  E.palm(p, 8.6, 2.4, 3.6, C.green3, { lean: 0.3 }); E.palm(p, 17.0, 2.6, 3.4, C.green3, { lean: -0.3 }); E.grass(p, 10.6, 0.6, 4.2, 1.0, C.green2);
};
ART.cr_people = (p, C) => {
  for (let x = 0.3; x < 26; x += 1.55) p.rect(x, 2.3, 0.12, 1.5, '#8d8778', { rim: 0, sh: 0.12, jit: 0 }); p.rect(-0.6, 3.66, 26.6, 0.16, '#a9a391', { rim: 0, sh: 0.15, jit: 0.004 });
  E.person(p, 7.2, 2.5, 4.6, { top: '#F6C445', bot: '#2456A6', arm: 'out', hair: '#2a1d16', skin: '#B97D56' });
  E.person(p, 11.0, 2.5, 4.3, { top: '#F29BB2', bot: '#4A3E36', arm: 'cam', flip: 1, hair: '#5B3A22' }); E.person(p, 12.8, 2.5, 2.9, { top: '#3FA66B', bot: '#3B5B7A' });
  E.person(p, 17.6, 2.5, 4.4, { top: '#F7F1E1', bot: '#5A4636', hat: 'brim', hatCol: '#E9D2A0' }); E.person(p, 19.3, 2.5, 4.2, { top: '#F2784B', long: 1, arm: 'up', flip: 1, skin: '#8E5B3E' });
  p.rect(-0.6, -0.6, 26.6, 3.1, C.terrace, { rim: 0.04, sh: 0.3, jit: 0.01 }); p.rect(-0.6, 2.2, 26.6, 0.32, lighten(C.terrace, 0.3), { rim: 0.02, sh: 0.2, jit: 0.006 });
  for (let r = 0; r < 3; r++) for (let x = (r % 2) * 1.1 - 0.4; x < 26; x += 2.2) p.rect(x, 0.3 + r * 0.62, 1.9, 0.05, darken(C.terrace, 0.18), { rim: 0, sh: 0, jit: 0.004, grad: 0 });
};
ART.cr_front = (p, C) => {
  p.line(-0.2, 4.0, 5.6, 4.5, 0.2, '#7A5B40', { sh: 0.2 });
  for (const [a, l, c] of [[1.25, 6.8, C.green3], [1.7, 6.0, C.green2], [0.8, 5.6, C.green1], [2.15, 4.6, C.green3]]) E.leaf(p, 1.4, -0.2, a, l, l * 0.34, c, { notch: 0.3, droop: l * 0.12 });
  for (const [a, l, c] of [[1.9, 6.8, C.green2], [1.45, 6.0, C.green3], [2.35, 5.4, C.green1], [1.0, 4.4, C.green2]]) E.leaf(p, 24.0, -0.2, a, l, l * 0.34, c, { notch: 0.3, droop: l * 0.12 });
  E.flower(p, 21.2, 2.4, 0.62, '#E8405C', { c2: '#FFD24A' }); E.flower(p, 23.4, 1.2, 0.5, '#F2784B', { c2: '#FFD24A' }); E.flower(p, 4.6, 1.6, 0.56, '#E8405C', { c2: '#FFD24A' });
  E.grass(p, 6, 0, 4.2, 1.1, C.green2); E.grass(p, 15.2, 0, 4.4, 1.1, C.green2); E.grass(p, 10.2, 0, 4.8, 0.7, C.green1);
};
