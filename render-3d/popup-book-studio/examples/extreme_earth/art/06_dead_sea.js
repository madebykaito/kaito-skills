// 06_dead_sea.js : the paper layers of spread 6, the Dead Sea at dusk: pink mountains across the water, tan cliffs, bands of turquoise
// water with white salt, a bather floating on her back with a newspaper, the salt shore with palms and a parasol, people and a camel.
// Every ART.<name>(p, C, L) draws ONE layer on its own sheet: p = the Paper, C = the spread's colours from book.json, L = the layer's entry.
import { E, curve, rectPts, ellPts, archPts, blobPts, cloudPts, leafPts, mix, lighten, darken } from 'paper';
import { ART, skyCard, band, along, crestY, stripAlong, wall, tower, facets, tinyFolk, stepPts } from 'artkit';

function ripples(p, n, x0, x1, y0, y1, col) { for (let i = 0; i < n; i++) { const x = p.rnd(x0, x1), y = p.rnd(y0, y1), w = p.rnd(1.2, 2.6); p.poly(curve([[x, y], [x + w * 0.3, y + 0.1], [x + w * 0.7, y - 0.04], [x + w, y + 0.06], [x + w * 0.7, y + 0.06], [x + w * 0.3, y + 0.2]], 3), col, { rim: 0, sh: 0, jit: 0, grad: 0 }); } }
function saltMound(p, x, y, w, h, C) { p.poly(curve([[x - w / 2, y - 0.2], [x - w * 0.4, y + h * 0.7], [x - w * 0.1, y + h], [x + w * 0.25, y + h * 0.9], [x + w / 2, y - 0.2]], 4), C.salt, { rim: 0.03, sh: 0.22, jit: 0.02 }); p.poly(curve([[x + w * 0.05, y + h * 0.95], [x + w * 0.25, y + h * 0.85], [x + w * 0.46, y], [x + w * 0.2, y + h * 0.2]], 3), C.salt2, { rim: 0, sh: 0, jit: 0.01, grad: 0 }); }
function saltMushroom(p, x, y, w, h, C) { p.poly([[x - w * 0.22, y - 0.2], [x + w * 0.22, y - 0.2], [x + w * 0.16, y + h * 0.7], [x - w * 0.16, y + h * 0.7]], C.salt2, { rim: 0.02, sh: 0.18, jit: 0.02 }); p.poly(curve([[x - w / 2, y + h * 0.62], [x - w * 0.42, y + h * 0.95], [x, y + h], [x + w * 0.42, y + h * 0.95], [x + w / 2, y + h * 0.62], [x, y + h * 0.56]], 4), C.salt, { rim: 0.03, sh: 0.22, jit: 0.015 }); }
function crystal(p, x, y, s, col, a = 0.2) { const c = Math.cos(a), n = Math.sin(a), R = q => [x + (q[0] * c - q[1] * n) * s, y + (q[0] * n + q[1] * c) * s]; p.poly([[-0.5, 0], [0.5, 0], [0.5, 1], [-0.5, 1]].map(R), col, { rim: 0.03, sh: 0.22, jit: 0.006 }); p.poly([[-0.5, 1], [0.5, 1], [0.72, 1.2], [-0.28, 1.2]].map(R), lighten(col, 0.5), { rim: 0.015, sh: 0, jit: 0.004, grad: 0 }); p.poly([[0.5, 0], [0.72, 0.2], [0.72, 1.2], [0.5, 1]].map(R), darken(col, 0.1), { rim: 0.015, sh: 0, jit: 0.004, grad: 0 }); }

ART.ds_sky = (p, C) => {                      // dusk: lilac, pink, peach; the sinking sun is a moving part
  skyCard(p, C.sky); band(p, 20.6, 0.5, C.sky2); band(p, 14.8, 0.5, C.sky3); band(p, 11.2, 0.4, lighten(C.sky3, 0.3));
  p.x.translate((p.w - 25.4) / 2, 0);
  for (const [x, y, w] of [[2.0, 26.4, 7.0], [14.0, 27.4, 6.0], [18.0, 24.2, 5.0], [6.0, 23.0, 4.0]]) p.poly(curve([[x, y], [x + w * 0.3, y + 0.3], [x + w * 0.7, y + 0.1], [x + w, y + 0.24], [x + w * 0.7, y - 0.16], [x + w * 0.3, y - 0.06]], 3), '#FFE9EC', { rim: 0.02, sh: 0.12, grad: 0, jit: 0.01 });
};
ART.ds_far = (p, C) => {                      // the mountains on the far shore, pink in the last light
  p.ridge([[-0.6, 10.6], [3, 12.0], [6.5, 11.0], [10, 12.6], [13.5, 11.4], [17, 12.4], [20.5, 11.0], [23.5, 12.2], [26, 11.2]], C.far, { jit: 0.04 });
  facets(p, [[[8.4, 11.4], [10, 12.4], [11.4, 11.6], [10.0, 10.0]], [[15.6, 11.4], [17, 12.2], [18.4, 11.4], [17.0, 10.0]], [[1.6, 11.0], [3, 11.8], [4.4, 11.2], [3.0, 9.8]], [[22.2, 11.2], [23.5, 12.0], [24.8, 11.4], [23.4, 10.0]]], C.farL, { sh: 0.08 });
  p.ridge([[-0.6, 9.2], [5, 10.0], [11, 9.2], [17, 9.8], [22, 9.0], [26, 9.6]], C.far2, { sh: 0.2 });
  band(p, 8.2, 0.3, mix(C.far2, C.sky3, 0.55), { sh: 0.12 });
};
ART.ds_cliffs = (p, C) => {                   // tan cliffs on both sides, the far water between them
  const L = [[-0.6, -0.6], [-0.6, 10.4], [2.4, 10.6], [4.6, 9.8], [6.2, 8.6], [7.4, 8.4], [8.2, -0.6]], R = [[26, -0.6], [26, 9.8], [23.6, 10.2], [21.4, 9.4], [19.6, 8.4], [18.4, 8.2], [17.6, -0.6]];
  for (const s of [L, R]) { p.poly(s, C.cliff, { rim: 0.045, jit: 0.04 }); p.clip(s, () => { for (const y of [9.6, 9.0]) p.rect(-1, y, 28, 0.14, C.cliff2, { rim: 0, sh: 0, jit: 0.01, grad: 0 }); }); }
  facets(p, [[[0.2, 9.0], [2.4, 10.4], [4.5, 9.6], [3.0, 8.2]], [[21.5, 9.2], [23.6, 10.0], [25.6, 9.4], [24.0, 8.2]]], lighten(C.cliff, 0.25), { sh: 0.08 });
  p.ridge([[-0.6, 8.0], [6, 8.2], [13, 7.9], [20, 8.2], [26, 8.0]], C.water3, { sh: 0.2, jit: 0.01 });
  ripples(p, 10, 0, 23, 5.6, 7.6, '#E4F8F2');
};
ART.ds_water = (p, C) => {                    // open water, low white islands of salt
  p.ridge([[-0.6, 6.9], [6, 7.2], [13, 6.8], [20, 7.1], [26, 6.9]], C.water2, { jit: 0.01 });
  ripples(p, 12, 0, 23, 4.6, 6.6, C.water3);
  saltMound(p, 4.6, 6.9, 3.2, 0.6, C); saltMound(p, 20.2, 6.9, 2.8, 0.55, C); saltMound(p, 9.4, 6.8, 1.6, 0.4, C);
};
ART.ds_float = (p, C) => {                    // the landmark: water so salty that nobody sinks (the floating reader is a moving part), salt pillars at the sides
  p.ridge([[-0.6, 5.8], [6, 6.1], [13, 5.7], [20, 6.0], [26, 5.8]], C.water, { jit: 0.01 });
  ripples(p, 12, 0, 23, 3.4, 5.4, C.water2);
  for (const [x, hs] of [[3.4, [0.9, 0.8, 0.7, 0.55]], [21.8, [0.8, 0.75, 0.6]], [1.4, [0.7, 0.5]], [24.2, [0.7, 0.55]]]) { let y = 5.6, w = 1.5; for (const h of hs) { p.poly(blobPts(x + p.rnd(-0.1, 0.1), y + h / 2, w / 2, h * 0.62, p.r, 0.16, 10), y > 6.3 ? C.salt : lighten(C.salt2, 0.5), { rim: 0.03, sh: 0.2, jit: 0.012 }); y += h * 0.78; w *= 0.8; } }
};
ART.ds_salt = (p, C) => {                     // nearer water, with salt "mushrooms" standing in it
  const col = mix(C.water, C.waterD, 0.4);
  p.ridge([[-0.6, 4.6], [6, 4.9], [13, 4.5], [20, 4.8], [26, 4.6]], col, { jit: 0.01 });
  ripples(p, 14, 0, 23, 2.0, 4.2, C.water);
  saltMushroom(p, 4.4, 4.5, 2.8, 1.3, C); saltMushroom(p, 8.6, 4.4, 1.6, 0.9, C); saltMushroom(p, 17.0, 4.3, 1.8, 1.0, C); saltMushroom(p, 21.4, 4.5, 3.0, 1.4, C);
};
ART.ds_shore = (p, C) => {                    // the shore: a white crust of salt on the sand, two palms, a striped parasol with a deck chair
  E.palm(p, 3.4, 3.0, 8.4, C.palm, { lean: 0.8, col2: C.palm2 }); E.palm(p, 24.6, 3.2, 6.4, C.palm, { lean: -0.6, col2: C.palm2 });
  const px = 20.6; p.rect(px - 0.06, 3.0, 0.12, 4.4, '#F7F1E1', { rim: 0, sh: 0.18, jit: 0.004 });
  const can = ellPts(px, 7.0, 2.3, 1.25, 18, 0, Math.PI); p.poly(can.concat([[px - 2.3, 6.8], [px + 2.3, 6.8]].reverse()), C.red, { rim: 0.03, sh: 0.24, jit: 0.008 });
  p.clip(can.concat([[px - 2.3, 6.8], [px + 2.3, 6.8]].reverse()), () => { for (const dx of [-1.72, -0.58, 0.58]) p.poly([[px, 8.4], [px + dx, 6.7], [px + dx + 0.58, 6.7]], '#FBF7EC', { rim: 0, sh: 0, jit: 0.004, grad: 0 }); });
  p.poly([[21.4, 3.4], [23.2, 3.4], [23.2, 3.7], [22.4, 3.9], [21.7, 4.9], [21.4, 4.8]], C.blue, { rim: 0.02, sh: 0.2, jit: 0.008 }); p.line(21.6, 3.0, 21.6, 3.5, 0.07, '#7A5B40', { sh: 0.08 }); p.line(23.0, 3.0, 23.0, 3.5, 0.07, '#7A5B40', { sh: 0.08 });
  const c = curve([[-0.6, 3.3], [5, 3.8], [10, 3.0], [15, 2.8], [20, 3.3], [26, 3.8]], 6);
  p.ridge(c, C.salt, { raw: true, jit: 0.02 });
  for (let i = 0; i < 12; i++) p.poly(blobPts(p.rnd(0.5, 25), p.rnd(1.9, 2.9), p.rnd(0.5, 1.1), p.rnd(0.14, 0.28), p.r, 0.25, 9), C.salt2, { rim: 0, sh: 0, grad: 0, jit: 0.01 });
  p.ridge([[-0.6, 1.6], [6, 2.1], [13, 1.4], [20, 1.9], [26, 1.5]], C.sand, { sh: 0.2 });
};
ART.ds_people = (p, C) => {                   // on the beach: a bather covered in black mud, one with a towel, a child with a swim ring (the camel is a moving part)
  const wy = 2.6;
  E.person(p, 5.6, wy, 4.4, { top: C.mud, bot: C.mud, skin: C.mud, hair: darken(C.mud, 0.2), arm: 'out' });
  E.person(p, 8.8, wy, 4.2, { top: '#2E9C97', bot: '#D9A074', skin: '#D9A074', hat: 'brim', hatCol: '#F7F1E1' }); p.poly([[9.3, wy + 1.9], [9.9, wy + 1.9], [9.95, wy + 3.3], [9.25, wy + 3.3]], C.yellow, { rim: 0.02, sh: 0.18, jit: 0.008 });
  E.person(p, 11.8, wy, 3.0, { top: C.yellow, bot: '#B97D56', skin: '#B97D56', hair: '#2a1d16' });
  p.poly(ellPts(11.8, wy + 1.45, 0.72, 0.3, 14), C.red, { rim: 0.02, sh: 0.2, jit: 0.006 }); for (const dx of [-0.42, 0.42]) p.rect(11.8 + dx - 0.1, wy + 1.2, 0.2, 0.5, '#FBF7EC', { rim: 0, sh: 0, jit: 0.004, grad: 0 });
  p.rect(-0.6, -0.6, 26.6, wy + 0.6, C.sand, { rim: 0.04, sh: 0.32, jit: 0.012 });
  p.rect(-0.6, wy - 0.26, 26.6, 0.26, C.salt, { rim: 0.03, sh: 0.16, jit: 0.012 });
  ripples(p, 10, 0, 23, 0.3, 1.8, C.sand2);
};
ART.ds_front = (p, C) => {                    // salt crystals as big as dice, salt-crusted stones, a white dead branch
  for (const [x, w, h] of [[2.0, 4.4, 3.2], [23.6, 4.4, 3.4]]) { E.rock(p, x, 0, w, h, '#8A7466'); p.poly([[x - w * 0.36, h * 0.66], [x - w * 0.18, h * 0.96], [x + w * 0.2, h * 1.0], [x + w * 0.42, h * 0.66], [x + w * 0.1, h * 0.78], [x - w * 0.12, h * 0.62]], C.salt, { rim: 0.03, sh: 0.2, jit: 0.03 }); }
  for (const [x, y, s, a] of [[4.6, 0.2, 1.3, 0.12], [5.9, 0.1, 0.9, -0.2], [5.0, 1.5, 0.8, 0.35], [1.0, 3.2, 0.7, -0.15], [19.6, 0.1, 1.0, 0.2], [20.8, 0.2, 1.4, -0.1], [20.4, 1.6, 0.8, 0.3], [24.4, 3.4, 0.7, 0.2], [7.2, 0.1, 0.6, 0.1], [18.4, 0.0, 0.6, -0.25]]) crystal(p, x, y, s, C.salt, a);
  for (const [x1, y1, x2, y2, w] of [[21.6, 2.8, 23.6, 5.4, 0.16], [22.6, 4.1, 21.6, 5.2, 0.1], [23.0, 4.6, 24.4, 5.2, 0.09], [23.6, 5.4, 23.2, 6.2, 0.08]]) p.line(x1, y1, x2, y2, w, '#F4EFE2', { sh: 0.16 });
  p.ridge([[-0.6, 0.7], [5, 1.0], [10, 0.5], [15, 0.8], [20, 0.5], [26, 0.9]], C.sand, { sh: 0.25 });
  for (let i = 0; i < 10; i++) p.poly(blobPts(p.rnd(7.5, 18), p.rnd(0.2, 0.7), p.rnd(0.2, 0.45), 0.12, p.r, 0.25, 8), C.salt, { rim: 0, sh: 0.08, grad: 0, jit: 0.01 });
};

// ---- moving parts ----
ART.m_floater = (p, C, M) => {                // a bather floating on her back, reading: the famous Dead Sea picture (no face, as everyone in this book)
  const k = p.w / 9; p.x.scale(k, k);                                                                                          // drawn on a 9 x 4.2 sheet, then scaled to the part's size
  const w = 9, S = { rim: 0.025, sh: 0.22, jit: 0.008 }, skin = M.skin ?? '#D9A074', suit = M.col ?? C.red ?? '#D8432F';
  p.poly([[5.4, 1.15], [7.7, 1.2], [7.8, 1.55], [5.5, 1.85]], skin, S);                                                        // legs
  p.poly([[7.5, 1.25], [8.05, 1.25], [8.2, 2.25], [7.75, 2.3]], skin, S);                                                      // feet, toes up
  p.poly([[2.2, 1.05], [5.6, 1.05], [5.8, 1.75], [5.2, 2.05], [2.6, 2.05], [2.0, 1.65]], suit, S);                             // swimsuit
  for (let i = 0; i < 4; i++) p.rect(2.7 + i * 0.75, 1.1, 0.3, 0.92, '#FBF7EC', { rim: 0, sh: 0, jit: 0.004, grad: 0 });
  p.circ(1.55, 1.75, 0.56, skin, { rim: 0.02, sh: 0.18, n: 14 });                                                              // head
  p.poly([[0.7, 2.05], [2.35, 2.3], [2.3, 2.5], [1.95, 2.52], [1.75, 3.0], [1.1, 2.92], [1.05, 2.4], [0.68, 2.28]], '#E9D2A0', S); p.poly([[1.08, 2.44], [1.94, 2.56], [1.92, 2.7], [1.08, 2.58]], suit, { rim: 0, sh: 0, jit: 0.004, grad: 0 });   // straw hat
  p.line(2.9, 1.9, 3.5, 2.95, 0.28, skin, { sh: 0.14 }); p.line(4.4, 1.9, 4.75, 2.95, 0.28, skin, { sh: 0.14 });                 // arms
  p.poly([[2.8, 2.7], [4.15, 2.55], [5.5, 2.7], [5.7, 4.0], [4.15, 3.8], [2.6, 4.0]], '#FBF7EC', { rim: 0.03, sh: 0.24, jit: 0.008 }); p.line(4.15, 2.6, 4.15, 3.78, 0.04, '#B9B2A2', { sh: 0 });   // the newspaper
  for (let i = 0; i < 4; i++) { p.rect(2.95, 2.95 + i * 0.22, 1.0, 0.07, '#8f8a80', { rim: 0, sh: 0, jit: 0, grad: 0 }); p.rect(4.35, 2.95 + i * 0.22, 1.05, 0.07, '#8f8a80', { rim: 0, sh: 0, jit: 0, grad: 0 }); }
  p.poly(curve([[0.15, -0.2], [0.9, 0.85], [2.4, 1.22], [4.5, 1.08], [6.6, 1.25], [8.1, 0.9], [8.85, -0.2]], 4), C.water ?? '#3FB8B0', { rim: 0.035, sh: 0.2, jit: 0.008 });   // the water she lies in
  for (const [x, y, ww] of [[1.2, 0.5, 1.6], [3.6, 0.78, 1.8], [6.0, 0.6, 1.7], [4.6, 0.3, 1.2]]) p.poly(curve([[x, y], [x + ww * 0.3, y + 0.08], [x + ww * 0.7, y - 0.03], [x + ww, y + 0.05], [x + ww * 0.7, y + 0.05], [x + ww * 0.3, y + 0.16]], 3), C.water3 ?? '#B9ECE2', { rim: 0, sh: 0, jit: 0, grad: 0 });
};
