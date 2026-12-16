// 05_angel_falls.js : the paper layers of spread 5, Angel Falls: far table mountains, the wall of Auyan-tepui, the cliff with the long
// white fall, the slope with the lower cascades and a rainbow in the spray, jungle, the river with a dugout canoe, hikers, big leaves.
// Every ART.<name>(p, C, L) draws ONE layer on its own sheet: p = the Paper, C = the spread's colours from book.json, L = the layer's entry.
import { E, curve, rectPts, ellPts, archPts, blobPts, cloudPts, leafPts, mix, lighten, darken } from 'paper';
import { ART, skyCard, band, along, crestY, stripAlong, wall, tower, facets, tinyFolk, stepPts } from 'artkit';

// the green cap of a table mountain: a strip along a top edge, with small tree bumps
function greenTop(p, pts, th, col, col2) { const low = pts.map(q => [q[0], q[1] - th]).reverse(); p.poly(pts.concat(low), col, { rim: 0.03, sh: 0.16, jit: 0.02 }); for (let i = 0; i < pts.length - 1; i++) { const a = pts[i], b = pts[i + 1], n = Math.max(1, Math.round(Math.abs(b[0] - a[0]) / 0.9)); for (let k = 0; k < n; k++) { const t = (k + 0.5) / n; p.poly(blobPts(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + 0.05, 0.42, 0.26, p.r, 0.2, 8), k % 2 ? col : col2, { rim: 0.015, sh: 0.1, jit: 0.008 }); } } }
function strata(p, shape, ys, col, x0 = -1, x1 = 27) { p.clip(shape, () => { for (const y of ys) p.poly(curve([[x0, y], [x0 + (x1 - x0) * 0.3, y + 0.14], [x0 + (x1 - x0) * 0.7, y - 0.1], [x1, y + 0.08]], 4).concat([[x1, y - 0.22], [x0, y - 0.16]]), col, { rim: 0, sh: 0, jit: 0.01, grad: 0 }); }); }

ART.af_sky = (p, C) => {
  skyCard(p, C.sky); band(p, 20.0, 0.5, C.sky2); band(p, 14.2, 0.5, C.sky3);
  p.x.translate((p.w - 25.4) / 2, 0);
  E.cloud(p, 4.0, 26.6, 4.2, 1.3, '#FFFFFF', { sh: 0.18, two: '#E4F3F2' }); E.cloud(p, 21.0, 25.4, 3.6, 1.1, '#FFFFFF', { sh: 0.18 }); E.cloud(p, 12.4, 27.6, 2.8, 0.8, '#FFFFFF', { sh: 0.14 }); E.cloud(p, 17.6, 22.6, 2.2, 0.7, '#F6FCFA', { sh: 0.12 });
};
ART.af_far = (p, C) => {                      // far tepuis: flat tops, straight walls, pale in the haze
  const out = [[-0.6, -0.6], [-0.6, 10.0], [0.4, 12.2], [4.6, 12.4], [5.6, 10.0], [8.4, 9.0], [9.4, 7.6], [15.4, 7.4], [16.6, 8.8], [19.0, 9.4], [20.0, 12.8], [25.0, 13.0], [26, 11.2], [26, -0.6]];
  p.poly(out, C.far, { rim: 0.045, jit: 0.03 });
  strata(p, out, [11.0, 9.6, 8.2], darken(C.far, 0.1));
  greenTop(p, [[0.4, 12.2], [4.6, 12.4]], 0.34, C.far2, lighten(C.far2, 0.2)); greenTop(p, [[20.0, 12.8], [25.0, 13.0]], 0.34, C.far2, lighten(C.far2, 0.2));
  band(p, 6.4, 0.5, C.far2, { sh: 0.15 });
};
ART.af_back = (p, C) => {                     // the long back wall of Auyan-tepui
  const col = lighten(C.rock, 0.28), out = [[-0.6, -0.6], [-0.6, 8.4], [2.0, 9.6], [3.0, 15.6], [4.2, 16.6], [9.0, 17.0], [10.0, 16.0], [15.6, 16.2], [16.8, 15.0], [19.6, 14.6], [20.8, 9.8], [23, 8.6], [26, 8.0], [26, -0.6]];
  p.poly(out, col, { rim: 0.045, jit: 0.03 });
  strata(p, out, [15.0, 13.4, 11.6, 9.6], darken(col, 0.12));
  facets(p, [[[3.2, 15.4], [4.2, 16.4], [5.6, 16.5], [5.0, 10.2], [3.4, 10.0]], [[16.9, 14.8], [19.5, 14.4], [20.4, 10.4], [18.0, 10.2]]], lighten(col, 0.22), { sh: 0.08, jit: 0.02 });
  greenTop(p, [[4.2, 16.6], [9.0, 17.0]], 0.36, mix(C.top, C.far, 0.4), mix(C.top2, C.far, 0.4)); greenTop(p, [[10.0, 16.0], [15.6, 16.2]], 0.36, mix(C.top, C.far, 0.4), mix(C.top2, C.far, 0.4)); greenTop(p, [[16.8, 15.0], [19.6, 14.6]], 0.32, mix(C.top, C.far, 0.4), mix(C.top2, C.far, 0.4));
  p.ridge([[-0.6, 7.2], [3, 8.0], [8, 7.0], [13, 7.6], [18, 6.8], [22, 7.6], [26, 7.0]], mix(C.jungle2, C.far, 0.5), { sh: 0.2 });
};
ART.af_cliff = (p, C) => {                    // the landmark: the cliff and the fall that drops from its edge (white streaks slide on it as a moving part)
  const out = [[-0.6, -0.6], [-0.6, 6.0], [1.6, 7.4], [3.4, 8.2], [4.6, 13.6], [5.4, 17.2], [6.6, 18.0], [11.6, 18.2], [12.3, 17.9], [12.6, 17.3], [13.2, 17.3], [13.5, 17.9], [14.4, 18.2], [18.8, 17.8], [20.0, 16.8], [20.8, 12.6], [22.0, 8.6], [23.6, 7.4], [26, 6.4], [26, -0.6]];
  p.poly(out, C.rock, { rim: 0.045, jit: 0.035 });
  strata(p, out, [16.2, 14.4, 12.2, 10.0, 8.0], C.rock2);
  facets(p, [[[5.5, 17.0], [6.6, 17.8], [8.4, 17.9], [7.8, 9.4], [5.2, 9.0]], [[14.5, 18.0], [16.6, 17.9], [16.2, 9.6], [14.6, 9.4]]], C.rockL, { sh: 0.08, jit: 0.02 });
  facets(p, [[[18.9, 17.6], [19.9, 16.7], [20.7, 12.6], [21.8, 8.8], [19.6, 8.6], [18.6, 12.4]], [[9.6, 18.0], [11.6, 18.0], [12.2, 17.6], [11.8, 9.2], [9.8, 9.0]]], C.rock2, { sh: 0.06, jit: 0.02 });
  for (const [x, y1, y2] of [[6.2, 16.8, 10.4], [8.9, 17.2, 11.6], [10.6, 16.4, 9.2], [15.6, 17.2, 11.0], [17.6, 16.6, 9.6], [19.4, 15.2, 10.2], [4.9, 12.4, 9.0]]) p.line(x, y1, x + 0.12, y2, 0.07, C.rockD, { sh: 0 });   // cracks
  greenTop(p, [[5.4, 17.2], [6.6, 18.0], [11.6, 18.2], [12.3, 17.9]], 0.42, C.top, C.top2); greenTop(p, [[13.5, 17.9], [14.4, 18.2], [18.8, 17.8], [20.0, 16.8]], 0.42, C.top, C.top2);
  p.poly([[12.6, 17.42], [13.2, 17.42], [13.5, 13.4], [13.95, 9.4], [14.5, 6.2], [11.3, 6.2], [11.85, 9.4], [12.3, 13.4]], C.water, { rim: 0.04, sh: 0.22, jit: 0.012 });                                                 // the fall: one long drop
  for (const [x, y1, y2] of [[12.78, 17.0, 13.2], [13.02, 16.4, 12.0], [12.6, 13.0, 9.6], [13.3, 12.4, 8.8], [12.2, 9.4, 6.8], [13.7, 9.0, 6.6], [12.95, 11.0, 7.2]]) p.line(x, y1, x, y2, 0.07, C.water2, { sh: 0 });
  p.poly(cloudPts(12.9, 6.3, 5.6, 1.9, p.r, 7), '#FFFFFF', { rim: 0.04, sh: 0.2, jit: 0.01 });                                                                                                                       // where it lands it is all spray
  p.ridge([[-0.6, 4.6], [5, 5.4], [10, 4.6], [16, 5.0], [21, 5.6], [26, 4.8]], C.jungle2, { sh: 0.2 });
};
ART.af_cascade = (p, C) => {                  // the wooded slope under the cliff, the lower cascades, a rainbow standing in the spray
  const g = mix(C.jungle2, C.far, 0.22), c = curve([[-0.6, 7.2], [3, 8.4], [6.5, 7.6], [9.6, 6.4], [11.6, 5.3], [12.9, 4.9], [14.2, 5.3], [16.4, 6.6], [19.6, 7.8], [23, 8.6], [26, 7.6]], 6);
  const cols = ['#E2445B', '#F28C3A', '#F4C542', '#45B56A', '#2F8FE0', '#7A5AC8'];             // the rainbow first: the slope hides its feet
  for (let i = 0; i < cols.length; i++) { const r1 = 3.9 - i * 0.26, r0 = r1 - 0.27, a = ellPts(16.4, 5.4, r1, r1, 22, Math.PI * 0.06, Math.PI * 0.94), b = ellPts(16.4, 5.4, r0, r0, 22, Math.PI * 0.06, Math.PI * 0.94).reverse(); p.poly(a.concat(b), cols[i], { rim: i ? 0 : 0.03, sh: i ? 0 : 0.2, jit: 0.004, grad: 0.03 }); }
  p.ridge(c, g, { raw: true });
  along(c, 1.15, (x, y) => p.poly(blobPts(x, y + 0.12, p.rnd(0.6, 0.85), p.rnd(0.4, 0.55), p.r, 0.2, 10), p.pick([g, lighten(g, 0.14), darken(g, 0.12)]), { rim: 0.025, sh: 0.16, jit: 0.01 }));
  p.poly([[12.5, 5.0], [13.3, 5.0], [13.7, 3.8], [12.9, 3.2], [13.9, 2.0], [13.2, 1.0], [13.6, -0.6], [11.6, -0.6], [12.0, 1.0], [11.5, 2.0], [12.3, 3.2], [11.9, 3.9]], C.water, { rim: 0.035, sh: 0.2, jit: 0.02 });  // the lower cascades
  for (const [x, y, w, h] of [[11.0, 3.4, 1.0, 0.7], [14.0, 2.6, 1.1, 0.8], [10.8, 1.2, 1.2, 0.8], [14.2, 0.8, 1.0, 0.7]]) E.rock(p, x, y, w, h, C.rockD);
  for (let i = 0; i < 12; i++) p.poly(blobPts(p.rnd(0.6, 24.8), p.rnd(1.4, 4.6), p.rnd(0.8, 1.3), p.rnd(0.55, 0.85), p.r, 0.2, 10), p.pick([lighten(g, 0.12), darken(g, 0.14), g]), { rim: 0.025, sh: 0.16, jit: 0.01 });
};
ART.af_jungle = (p, C) => {                   // the jungle canopy: round tree tops, some in flower
  p.ridge([[-0.6, 6.0], [3, 6.8], [6, 5.8], [9, 4.4], [12.7, 3.7], [16, 4.4], [19.5, 6.0], [23, 7.0], [26, 6.2]], C.jungle1, {});
  const c = curve([[-0.6, 6.0], [3, 6.8], [6, 5.8], [9, 4.4], [12.7, 3.7], [16, 4.4], [19.5, 6.0], [23, 7.0], [26, 6.2]], 6);
  along(c, 1.3, (x, y) => p.poly(blobPts(x, y + 0.1, p.rnd(0.8, 1.1), p.rnd(0.55, 0.75), p.r, 0.2, 11), p.pick([C.jungle2, C.jungle1, C.jungle3]), { rim: 0.03, sh: 0.2, jit: 0.01 }));
  for (let i = 0; i < 18; i++) p.poly(blobPts(p.rnd(0.6, 24.8), p.rnd(1.0, 4.0), p.rnd(0.9, 1.5), p.rnd(0.6, 0.95), p.r, 0.2, 11), p.pick([C.jungle2, darken(C.jungle1, 0.1), C.jungle3, C.jungle2]), { rim: 0.03, sh: 0.2, jit: 0.01 });
  for (const [x, y] of [[5.4, 5.6], [8.2, 4.0], [17.6, 4.6], [20.6, 6.0], [14.2, 2.6]]) p.poly(blobPts(x, y, 0.5, 0.36, p.r, 0.2, 9), C.orange, { rim: 0.02, sh: 0.14, jit: 0.008 });   // trees in flower
};
ART.af_river = (p, C) => {                    // the river below the falls (the canoe is a moving part)
  const c = curve([[-0.6, 3.4], [6, 3.8], [13, 3.3], [20, 3.7], [26, 3.3]], 6);
  p.ridge(c, C.river, { raw: true });
  for (let i = 0; i < 14; i++) { const x = p.rnd(0, 23), y = p.rnd(1.6, 3.2); p.poly(curve([[x, y], [x + 0.7, y + 0.1], [x + 1.5, y - 0.04], [x + 2.2, y + 0.06], [x + 1.5, y + 0.06], [x + 0.7, y + 0.2]], 3), C.river2, { rim: 0, sh: 0, jit: 0, grad: 0 }); }
  for (const [x, y, w, h] of [[2.6, 2.4, 1.8, 1.1], [19.8, 2.2, 2.0, 1.2], [23.4, 2.6, 1.4, 0.9]]) { p.poly(cloudPts(x, y + 0.1, w + 0.9, 0.5, p.r, 5), '#FFFFFF', { rim: 0.02, sh: 0.1, jit: 0.008 }); E.rock(p, x, y, w, h, C.rockD); p.poly(blobPts(x - w * 0.05, y + h * 0.95, w * 0.3, 0.16, p.r, 0.2, 8), C.jungle3, { rim: 0.012, sh: 0.1, jit: 0.006 }); }
  p.ridge([[-0.6, 1.3], [6, 1.8], [13, 1.2], [20, 1.7], [26, 1.3]], C.jungle2, { sh: 0.22 });
  for (const [x, w] of [[1.0, 2.4], [8.6, 2.2], [16.4, 2.6], [22.8, 2.4]]) E.grass(p, x, 1.3, w, 0.9, C.jungle3);
};
ART.af_people = (p, C) => {                   // hikers on the river boulders, looking up
  const wy = 2.6, st = '#8A8F86';
  E.person(p, 6.6, wy, 4.4, { top: C.yellow, bot: '#5A4636', hat: 'brim', arm: 'up', pack: '#2E9C97' });
  E.person(p, 9.2, wy, 3.1, { top: C.red, bot: '#3B5B7A', hair: '#2a1d16' });
  E.person(p, 18.8, wy, 4.3, { top: '#2F6FD0', bot: '#4A3E36', arm: 'cam', flip: 1, pack: C.orange, hat: 'cap', hatCol: '#F7F1E1' });
  p.rect(-0.6, -0.6, 26.6, wy + 0.3, darken(st, 0.25), { rim: 0, sh: 0.3, jit: 0.01 });
  for (let x = -0.4; x < 26; x += p.rnd(1.9, 2.8)) { const w = p.rnd(2.0, 3.0), h = p.rnd(2.5, 2.95); p.poly(curve([[x, -0.4], [x + 0.1, h * 0.7], [x + w * 0.3, h], [x + w * 0.75, h * 0.96], [x + w, h * 0.6], [x + w, -0.4]], 3), p.pick([st, lighten(st, 0.14), darken(st, 0.1)]), { rim: 0.035, sh: 0.24, jit: 0.02 }); }
  for (const [x, w] of [[0.4, 2.6], [12.0, 2.2], [22.6, 2.8]]) p.poly(blobPts(x + w / 2, wy + 0.28, w / 2, 0.24, p.r, 0.25, 10), C.jungle3, { rim: 0.02, sh: 0.14, jit: 0.01 });   // moss
};
ART.af_front = (p, C) => {                    // big leaves, red heliconia, ferns; the toucan sits on a branch (a moving part)
  E.leaf(p, 1.0, 0, 1.9, 6.6, 2.0, C.jungle1, { droop: 1.4, notch: 0.25 }); E.leaf(p, 1.6, 0, 1.45, 6.0, 2.2, C.jungle2, { droop: 0.8, notch: 0.3 }); E.leaf(p, 2.4, 0, 1.0, 5.6, 1.9, C.jungle3, { droop: 1.6, notch: 0.25 }); E.leaf(p, 0.6, 0, 2.4, 4.6, 1.6, C.jungle2, { droop: 1.4 });
  E.leaf(p, 24.4, 0, 1.25, 6.6, 2.0, C.jungle1, { droop: 1.4, notch: 0.25 }); E.leaf(p, 23.8, 0, 1.7, 6.0, 2.2, C.jungle2, { droop: 0.8, notch: 0.3 }); E.leaf(p, 23.0, 0, 2.15, 5.6, 1.9, C.jungle3, { droop: 1.6, notch: 0.25 }); E.leaf(p, 24.8, 0, 0.75, 4.6, 1.6, C.jungle2, { droop: 1.4 });
  p.line(26, 2.5, 19.2, 2.95, 0.2, '#7A5238', { sh: 0.18 });
  const heli = (x, h) => { p.line(x, 0, x + 0.1, h, 0.1, C.jungle2, { sh: 0.1 }); for (let i = 0; i < 5; i++) { const y = h * (0.45 + 0.12 * i), d = i % 2 ? 1 : -1; p.poly([[x, y], [x + d * 0.95, y + 0.34], [x + d * 0.2, y + 0.56]], C.red, { rim: 0.02, sh: 0.16, jit: 0.008 }); p.poly([[x + d * 0.5, y + 0.3], [x + d * 0.95, y + 0.34], [x + d * 0.62, y + 0.46]], C.yellow, { rim: 0, sh: 0, jit: 0.006, grad: 0 }); } };
  heli(5.4, 4.2); heli(19.0, 3.4);
  for (const [x, w] of [[6.4, 3.2], [10.2, 3.0], [13.6, 3.2], [16.6, 2.4]]) E.grass(p, x, 0, w, 1.2, C.jungle2);
  for (const [x, y] of [[8.0, 0.9], [12.4, 0.8], [15.6, 0.9]]) E.flower(p, x, y, 0.26, '#C86AE0', { c2: '#FFE08A' });
};

// ---- moving parts ----
ART.m_fall = (p, C, M) => {                   // loose white streaks over the fall; they slide up and down, so the water looks alive
  const w = p.w, h = p.h; for (let i = 0; i < 14; i++) { const x = p.rnd(0.25, w - 0.35), y = p.rnd(0.3, h - 1.4), l = p.rnd(0.6, 1.3); p.rect(x, y, 0.1, l, i % 3 ? '#FFFFFF' : (C.water2 ?? '#CDEBF5'), { rim: 0, sh: 0.05, jit: 0.004, grad: 0 }); }
};
ART.m_canoe = (p, C, M) => {                  // a long dugout canoe with three travellers
  const w = p.w, S = { rim: 0.025, sh: 0.22, jit: 0.008 }, wood = C.wood ?? '#8A6242';
  for (const [x, top, hat] of [[1.7, C.red ?? '#E2445B', '#F7F1E1'], [3.2, C.yellow ?? '#F4C542', '#2E9C97'], [4.7, '#2F6FD0', '#F28C3A']]) { p.poly([[x - 0.34, 0.6], [x + 0.34, 0.6], [x + 0.28, 1.5], [x - 0.28, 1.5]], top, S); p.circ(x, 1.74, 0.26, '#D9A074', { rim: 0.012, sh: 0.14, n: 10 }); p.poly([[x - 0.4, 1.86], [x + 0.4, 1.86], [x + 0.22, 2.2], [x - 0.22, 2.2]], hat, { ...S, sh: 0.12 }); }
  p.line(5.0, 1.4, 5.9, 0.2, 0.07, '#5a4636', { sh: 0.1 }); p.poly([[5.75, 0.45], [6.1, 0.3], [6.0, -0.05], [5.7, 0.1]], '#5a4636', { rim: 0.01, sh: 0.1, jit: 0.004 });
  p.poly(curve([[0.15, 0.95], [0.9, 0.3], [3.3, 0.12], [5.7, 0.3], [6.45, 0.95], [5.6, 0.75], [3.3, 0.68], [1.0, 0.75]], 3), wood, S); p.line(1.0, 0.5, 5.6, 0.5, 0.05, darken(wood, 0.25), { sh: 0 });
  p.poly(cloudPts(w / 2, 0.14, w - 0.5, 0.36, p.r, 9), '#FFFFFF', { rim: 0.015, sh: 0.08, jit: 0.006 });
};
