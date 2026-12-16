// 03_death_valley.js : the paper layers of spread 3, Death Valley: far mountains, striped badlands, dunes, the white weather shelter
// and a big paper thermometer, the salt flat, and visitors in the heat.
// Every ART.<name>(p, C, L) draws ONE layer on its own sheet: p = the Paper, C = the spread's colours from book.json, L = the layer's entry.
import { E, curve, rectPts, ellPts, archPts, blobPts, cloudPts, leafPts, mix, lighten, darken } from 'paper';
import { ART, skyCard, band, along, crestY, stripAlong, wall, tower, facets, tinyFolk, stepPts } from 'artkit';

const tfm = (x, y, s, flip) => { const f = flip ? -1 : 1; return a => a.map(q => [x + f * q[0] * s, y + q[1] * s]); };
function creosote(p, x, y, w, h, col) { for (let i = 0; i < 7; i++) { const a = Math.PI * (0.16 + 0.68 * i / 6); p.line(x, y, x + Math.cos(a) * w * 0.5, y + Math.sin(a) * h, 0.06, '#7A5B40', { sh: 0.06 }); p.poly(blobPts(x + Math.cos(a) * w * 0.5, y + Math.sin(a) * h, w * 0.17, h * 0.2, p.r, 0.25, 8), i % 2 ? col : lighten(col, 0.16), { rim: 0.02, sh: 0.16, jit: 0.01 }); } }
function beavertail(p, x, y, s, col) { const S = { rim: 0.03, sh: 0.22, jit: 0.012 }; for (const [dx, dy, rx, ry] of [[0, 0.8, 0.55, 0.85], [-0.75, 1.5, 0.45, 0.65], [0.7, 1.7, 0.42, 0.62], [0.05, 2.3, 0.4, 0.55]]) { p.poly(ellPts(x + dx * s, y + dy * s, rx * s, ry * s, 14), col, S); for (let i = 0; i < 4; i++) p.circ(x + dx * s + p.rnd(-0.3, 0.3) * s * rx * 2, y + dy * s + p.rnd(-0.5, 0.5) * s * ry, 0.035, lighten(col, 0.5), { rim: 0, sh: 0, grad: 0, n: 5 }); } E.flower(p, x - 0.8 * s, y + 2.25 * s, 0.22 * s, '#E0458F', { c2: '#FFD86B' }); E.flower(p, x + 0.75 * s, y + 2.4 * s, 0.2 * s, '#E0458F', { c2: '#FFD86B' }); E.flower(p, x + 0.1 * s, y + 2.95 * s, 0.22 * s, '#E0458F', { c2: '#FFD86B' }); }

ART.dv_sky = (p, C) => {                      // a white-hot sky that turns orange toward the ground; the sun itself is a moving part
  skyCard(p, C.sky); band(p, 20.6, 0.5, C.sky2); band(p, 15.0, 0.5, C.sky3); band(p, 11.0, 0.4, lighten(C.sky3, 0.35));
  p.x.translate((p.w - 25.4) / 2, 0);
  for (const [x, y, w] of [[2.0, 25.6, 5.0], [9.6, 27.2, 4.0], [3.4, 23.2, 3.2], [20.6, 26.6, 3.6]]) p.poly(curve([[x, y], [x + w * 0.3, y + 0.16], [x + w * 0.7, y - 0.1], [x + w, y + 0.06], [x + w * 0.7, y + 0.1], [x + w * 0.3, y + 0.34]], 3), '#FFFBE6', { rim: 0, sh: 0.08, grad: 0, jit: 0 });   // shimmer
};
ART.dv_far = (p, C) => {                      // the Panamint mountains, with pale fans of gravel at their feet
  p.ridge([[-0.6, 9.6], [2.5, 11.6], [5, 10.4], [8, 13.0], [10.5, 11.2], [13, 12.4], [16, 10.6], [19, 12.0], [22, 10.2], [26, 11.4]], C.far, { jit: 0.045 });
  facets(p, [[[6.4, 11.4], [8, 12.8], [9.0, 11.6], [7.8, 9.8]], [[11.6, 11.2], [13, 12.2], [14.2, 11.2], [12.8, 9.6]], [[1.2, 10.4], [2.5, 11.4], [3.6, 10.6], [2.4, 9.0]], [[17.8, 11.0], [19, 11.8], [20.2, 10.8], [19.0, 9.4]]], lighten(C.far, 0.2), { sh: 0.1 });
  p.ridge([[-0.6, 7.6], [4, 8.6], [9, 7.6], [14, 8.4], [19, 7.4], [26, 8.2]], C.far2, { sh: 0.2 });
  for (const [x, w] of [[3.4, 3.4], [9.6, 4.2], [16.2, 3.6], [22.4, 3.8]]) p.poly([[x, 8.0], [x + w * 0.5, 5.2], [x - w * 0.5, 5.2]], lighten(C.far, 0.42), { rim: 0.02, sh: 0.1, jit: 0.03 });
  band(p, 5.6, 0.4, mix(C.far2, C.sky3, 0.55), { sh: 0.15 });
};
ART.dv_badlands = (p, C) => {                 // golden badlands in stripes, some with a dark cap
  const out = [[-0.6, -0.6], [-0.6, 8.2], [1.2, 9.6], [2.4, 8.4], [3.8, 10.4], [5.2, 8.6], [6.6, 9.8], [8.0, 7.8], [9.6, 8.8], [11, 7.0], [12.6, 7.6], [14.2, 6.8], [15.8, 8.4], [17.2, 7.4], [18.8, 9.8], [20.2, 8.2], [21.8, 10.6], [23.2, 8.8], [24.6, 9.8], [26, 8.6], [26, -0.6]];
  p.poly(out, C.bad, { rim: 0.045, jit: 0.03 });
  p.clip(out, () => {
    for (const [y, th, col] of [[8.2, 0.5, C.bad2], [6.6, 0.4, lighten(C.bad, 0.3)], [5.4, 0.55, C.bad2], [3.9, 0.4, lighten(C.bad, 0.3)]]) p.poly(curve([[-1, y], [4, y + 0.5], [9, y - 0.3], [14, y - 0.6], [19, y + 0.2], [27, y + 0.5]], 5).concat(curve([[27, y + 0.5 - th], [19, y + 0.2 - th], [14, y - 0.6 - th], [9, y - 0.3 - th], [4, y + 0.5 - th], [-1, y - th]], 5)), col, { rim: 0, sh: 0.06, jit: 0.01, grad: 0 });
    for (const [x, y] of [[3.8, 10.4], [21.8, 10.6], [18.8, 9.8], [1.2, 9.6]]) p.poly([[x - 0.9, y - 1.0], [x, y + 0.1], [x + 0.9, y - 1.0], [x + 0.4, y - 0.8], [x, y - 1.2], [x - 0.4, y - 0.8]], C.bad3, { rim: 0.02, sh: 0.12, jit: 0.02 });
    for (const [x, y] of [[1.2, 9.6], [3.8, 10.4], [6.6, 9.8], [9.6, 8.8], [12.6, 7.6], [15.8, 8.4], [18.8, 9.8], [21.8, 10.6], [24.6, 9.8]]) p.poly([[x, y + 0.1], [x + 1.3, y - 1.6], [x + 1.0, y - 5.5], [x + 0.2, y - 5.5]], darken(C.bad, 0.16), { rim: 0, sh: 0, jit: 0.03, grad: 0 });   // the shaded side of each rib
  });
};
ART.dv_dunes = (p, C) => {                    // sand dunes with sharp crests: a lit side and a shaded side
  const c = curve([[-0.6, 5.4], [2.5, 7.2], [5, 8.2], [7, 6.2], [9.5, 5.0], [12.5, 6.6], [15.5, 7.8], [17.5, 6.0], [20, 5.2], [23, 7.0], [26, 7.8]], 6);
  p.ridge(c, C.dune, { raw: true });
  for (const [x, y] of [[5, 8.2], [15.5, 7.8]]) p.poly(curve([[x, y], [x + 2, y - 2.0], [x + 4.5, y - 3.2], [x + 3.4, y - 4.8], [x + 1.2, y - 3.6], [x + 0.3, y - 1.8]], 4), C.duneD, { rim: 0.02, sh: 0.1, jit: 0.015 });
  for (let i = 0; i < 9; i++) { const x = p.rnd(0.5, 22), y = p.rnd(2.2, 4.6); p.poly(curve([[x, y], [x + 0.8, y + 0.12], [x + 1.7, y - 0.05], [x + 2.4, y + 0.08], [x + 1.7, y + 0.04], [x + 0.8, y + 0.2]], 3), darken(C.dune, 0.14), { rim: 0, sh: 0, jit: 0, grad: 0 }); }
  p.ridge([[-0.6, 2.6], [4, 3.6], [8, 2.4], [13, 3.0], [18, 2.2], [22, 3.4], [26, 2.8]], lighten(C.dune, 0.2), { sh: 0.2 });
};
ART.dv_thermo = (p, C) => {                   // the landmark: the white weather shelter that took the record, and a thermometer that is nearly full
  p.ridge([[-0.6, 3.8], [2.4, 4.5], [6.6, 4.3], [10.6, 4.6], [14, 3.8]], C.saltD, {}); p.ridge([[-0.6, 2.4], [4, 3.0], [9, 2.6], [14, 2.9]], C.salt, { sh: 0.18 });
  const S = { rim: 0.03, sh: 0.26, jit: 0.008 }, gy = 4.3, sx = 0.9;
  // the shelter: a white box with slats, on legs, with a wind vane
  for (const lx of [sx + 0.35, sx + 2.55]) p.rect(lx, gy - 0.2, 0.16, 2.5, C.white, { rim: 0.015, sh: 0.2, jit: 0.004 });
  p.line(sx + 0.43, gy + 0.3, sx + 2.63, gy + 2.0, 0.08, C.white, { sh: 0.1 }); p.line(sx + 2.63, gy + 0.3, sx + 0.43, gy + 2.0, 0.08, C.white, { sh: 0.1 });
  p.rect(sx, gy + 2.1, 3.0, 2.7, C.white, S); for (let i = 0; i < 7; i++) p.rect(sx + 0.15, gy + 2.36 + i * 0.34, 2.7, 0.07, '#C9C2B0', { rim: 0, sh: 0, jit: 0.004, grad: 0 });
  p.poly([[sx - 0.35, gy + 4.75], [sx + 3.35, gy + 4.75], [sx + 3.15, gy + 5.35], [sx - 0.1, gy + 5.2]], lighten(C.white, 0.5), S); p.circ(sx + 2.65, gy + 3.5, 0.09, '#8A7A66', { rim: 0, sh: 0, n: 7 });
  p.line(sx + 1.5, gy + 5.2, sx + 1.5, gy + 7.3, 0.07, '#6f6a66', { sh: 0.1 }); p.line(sx + 0.8, gy + 7.3, sx + 2.2, gy + 7.3, 0.06, '#6f6a66', { sh: 0.08 }); for (const cx of [sx + 0.8, sx + 2.2]) p.poly(ellPts(cx, gy + 7.3, 0.24, 0.24, 9, 0, Math.PI), '#D8362B', { rim: 0.012, sh: 0.14, jit: 0.004 });
  p.poly([[sx + 1.5, gy + 6.5], [sx + 2.5, gy + 6.5], [sx + 2.5, gy + 6.75], [sx + 2.85, gy + 6.4], [sx + 2.5, gy + 6.05], [sx + 2.5, gy + 6.3], [sx + 1.5, gy + 6.3]], '#3a2a24', { rim: 0.01, sh: 0.12, jit: 0.004 });
  // the thermometer
  const tx = 7.9, y0 = gy - 0.1, top = 16.8;
  p.arch(tx - 1.35, y0, 2.7, top - y0, C.white, { rim: 0.045, sh: 0.3, jit: 0.006 });
  for (let i = 0; i <= 20; i++) { const y = 7.2 + i * 0.4, big = i % 5 === 0; p.rect(tx - (big ? 1.08 : 0.92), y, big ? 0.55 : 0.36, big ? 0.09 : 0.06, '#3a2a24', { rim: 0, sh: 0, jit: 0, grad: 0 }); p.rect(tx + (big ? 0.53 : 0.56), y, big ? 0.55 : 0.36, big ? 0.09 : 0.06, '#3a2a24', { rim: 0, sh: 0, jit: 0, grad: 0 }); }
  p.arch(tx - 0.33, 6.0, 0.66, 10.0, C.glass, { rim: 0.02, sh: 0.16, jit: 0.004, rimCol: '#B9C6CC' });
  p.rect(tx - 0.19, 6.0, 0.38, 9.2, C.red, { rim: 0.012, sh: 0, jit: 0.004, grad: 0.04 });
  p.circ(tx, 5.7, 0.86, C.glass, { rim: 0.025, sh: 0.2, n: 22, rimCol: '#B9C6CC' }); p.circ(tx, 5.7, 0.66, C.red, { rim: 0.015, sh: 0, n: 20 }); p.circ(tx - 0.22, 5.92, 0.15, lighten(C.red, 0.55), { rim: 0, sh: 0, n: 8, grad: 0 });
  for (const [dx, dy] of [[-1.9, 0.9], [-2.2, 0], [-1.9, -0.9], [1.9, 0.9], [2.2, 0], [1.9, -0.9]]) p.line(tx + dx * 0.76, 15.0 + dy * 0.76, tx + dx * 1.04, 15.0 + dy * 1.04, 0.09, C.red, { sh: 0.08 });   // it is hot: little red rays beside the top of the column
};
ART.dv_salt = (p, C) => {                     // the salt flat: white, cracked into many-sided plates
  const c = curve([[-0.6, 3.7], [6, 4.1], [13, 3.6], [20, 4.0], [26, 3.6]], 6);
  p.ridge(c, C.salt, { raw: true });
  p.clip([[-0.6, -0.6], ...c, [26, -0.6]], () => { for (let r = 0; r < 4; r++) { const y = 0.3 + r * 0.95, hh = 0.95 - r * 0.08, w = 2.3 - r * 0.3; for (let x = -1 + (r % 2) * w * 0.5; x < 26; x += w) { const a = [x, y + hh * 0.5], pts = [[x + w * 0.25, y + hh], [x + w * 0.75, y + hh], [x + w, y + hh * 0.5], [x + w * 0.75, y], [x + w * 0.25, y]]; let q = a; for (const t of pts) { p.line(q[0], q[1], t[0], t[1], 0.05, C.saltD, { sh: 0 }); q = t; } } } });
  creosote(p, 2.0, 3.7, 2.2, 1.2, C.olive); creosote(p, 23.6, 3.6, 2.0, 1.1, C.olive2);
};
ART.dv_mesquite = (p, C) => {                 // a rock with a coyote, a dry mesquite tree
  p.ridge([[-0.6, 2.2], [5, 2.8], [10, 1.9], [16, 1.6], [21, 2.4], [26, 2.9]], darken(C.dune, 0.12), {});
  p.poly([[-0.6, -0.6], [-0.6, 5.0], [1.2, 5.9], [4.8, 5.6], [6.2, 4.6], [7.2, 3.0], [7.8, -0.6]], C.rockL, { rim: 0.04, jit: 0.05 }); facets(p, [[[0.2, 4.4], [1.2, 5.7], [3.5, 5.4], [2.4, 3.6]], [[4.0, 3.4], [5.3, 4.4], [6.4, 2.9], [5.0, 2.0]]], lighten(C.rockL, 0.18), { sh: 0.1 });
  const T = tfm(3.6, 5.5, 0.92, 0), col = '#C9A26A', S = { rim: 0.025, sh: 0.2, jit: 0.012 };
  for (const lx of [-1.25, 0.9]) p.poly(T([[lx - 0.12, 0], [lx + 0.12, 0], [lx + 0.14, 1.2], [lx - 0.14, 1.2]]), darken(col, 0.2), S);
  p.poly(T([[-1.45, 1.7], [-2.1, 1.0], [-1.9, 0.8], [-1.3, 1.4]]), darken(col, 0.12), S);
  p.poly(T([[-1.3, 1.0], [1.0, 1.0], [1.2, 1.9], [0.9, 2.1], [-1.2, 2.0], [-1.5, 1.6]]), col, S);
  for (const lx of [-0.85, 0.55]) p.poly(T([[lx - 0.12, 0], [lx + 0.12, 0], [lx + 0.14, 1.1], [lx - 0.14, 1.1]]), col, S);
  p.poly(T([[0.6, 1.9], [1.2, 1.8], [1.55, 2.9], [2.0, 3.6], [1.65, 3.55], [1.35, 3.15], [1.0, 3.1], [0.85, 2.6]]), col, S); p.poly(T([[0.95, 3.05], [0.85, 3.5], [1.22, 3.15]]), darken(col, 0.2), S); p.circ(...T([[1.33, 2.95]])[0], 0.05, '#2a1a14', { rim: 0, sh: 0, n: 6 });
  const tr = '#8A6242', bx = 21.2, by = 2.3;                                                       // the tree: bare, bent by the wind
  p.poly([[bx - 0.3, by], [bx + 0.3, by], [bx + 0.5, by + 2.6], [bx + 0.1, by + 2.7]], tr, { rim: 0.025, sh: 0.22, jit: 0.02 });
  for (const [x1, y1, x2, y2, w] of [[bx + 0.3, by + 2.4, bx - 1.6, by + 5.2, 0.2], [bx - 1.0, by + 4.4, bx - 2.6, by + 5.0, 0.12], [bx - 1.4, by + 4.9, bx - 1.9, by + 6.6, 0.1], [bx + 0.3, by + 2.5, bx + 1.6, by + 5.6, 0.18], [bx + 1.0, by + 4.2, bx + 2.6, by + 4.9, 0.1], [bx + 1.5, by + 5.4, bx + 1.1, by + 6.9, 0.09], [bx + 0.2, by + 2.6, bx + 0.1, by + 6.2, 0.14], [bx + 0.1, by + 5.2, bx - 0.7, by + 6.7, 0.08]]) p.line(x1, y1, x2, y2, w, tr, { sh: 0.14 });
  creosote(p, 16.6, 1.8, 2.4, 1.4, C.olive); creosote(p, 10.2, 2.0, 2.0, 1.1, C.olive2); E.rock(p, 12.8, 1.6, 1.6, 0.9, C.rock); creosote(p, 24.2, 2.6, 2.0, 1.2, C.olive2);
};
ART.dv_people = (p, C) => {                   // visitors on a ledge of cracked mud (the roadrunner is a moving part)
  const wy = 2.6, mud = '#CBA066';
  E.person(p, 7.0, wy, 4.4, { top: '#2E9C97', bot: '#5A4636', hat: 'brim', arm: 'cam', hair: '#2a1d16' });
  E.person(p, 9.6, wy, 3.0, { top: C.red, bot: '#3B5B7A', hat: 'cap', hatCol: '#F7F1E1' });
  E.person(p, 18.4, wy, 4.3, { top: '#F4C542', bot: '#6B7038', hat: 'brim', hatCol: '#F7F1E1', pack: '#5B6FA8', flip: 1, arm: 'up' });
  p.rect(18.4 - 1.36, wy + 4.2, 0.26, 0.6, '#7FC8E8', { rim: 0.01, sh: 0.12, jit: 0.004 });         // a water bottle, held up
  p.rect(-0.6, -0.6, 26.6, wy + 0.6, mud, { rim: 0.04, sh: 0.32, jit: 0.012 });
  p.rect(-0.6, wy - 0.3, 26.6, 0.3, lighten(mud, 0.22), { rim: 0.03, sh: 0.18, jit: 0.008 });
  for (let i = 0; i < 16; i++) { const x = p.rnd(0, 25), y = p.rnd(0.3, 1.9); p.line(x, y, x + p.rnd(0.5, 1.2), y + p.rnd(-0.4, 0.4), 0.05, darken(mud, 0.3), { sh: 0 }); p.line(x, y, x + p.rnd(-0.5, 0.2), y - p.rnd(0.3, 0.7), 0.05, darken(mud, 0.3), { sh: 0 }); }
};
ART.dv_front = (p, C) => {                    // dark rocks, beavertail cactus in flower, silver desert holly, a lizard
  E.rock(p, 1.8, 0, 4.8, 3.9, C.rock); E.rock(p, 23.8, 0, 4.6, 4.3, C.rock); E.rock(p, 5.2, 0, 2.6, 1.9, C.rockL); E.rock(p, 20.2, 0, 2.6, 1.8, C.rockL);
  beavertail(p, 21.4, 1.2, 1.0, '#8FA98A'); beavertail(p, 4.2, 1.4, 0.85, '#8FA98A');
  for (const [x, w] of [[7.4, 2.2], [17.4, 2.4]]) E.bush(p, x, 0, w, 1.2, '#C3CBB0', { two: '#DDE3CF', n: 6 });
  E.grass(p, 9.6, 0, 2.6, 1.0, '#D9B36A'); E.grass(p, 13.6, 0, 3.0, 0.9, '#D9B36A');
  const T = tfm(1.6, 3.55, 0.5, 0), lz = '#7FA05A';                                                   // the lizard, sunning itself
  p.poly(T([[-2.6, 0.2], [-1.2, 0.5], [0.4, 0.7], [1.3, 0.75], [1.9, 0.5], [1.3, 0.25], [0.2, 0.2], [-1.2, 0.15]]), lz, { rim: 0.02, sh: 0.18, jit: 0.01 }); for (const lx of [-0.6, 0.7]) p.line(...T([[lx, 0.3]])[0], ...T([[lx + 0.35, -0.1]])[0], 0.07, darken(lz, 0.15), { sh: 0.06 });
  p.ridge([[-0.6, 0.8], [5, 1.2], [10, 0.6], [15, 0.9], [20, 0.6], [26, 1.0]], lighten(C.dune, 0.1), { sh: 0.25 });
};

// ---- moving parts ----
ART.m_haze = (p, C, M) => { p.poly(cloudPts(p.w / 2, p.h / 2, p.w - 0.2, p.h - 0.2, p.r, 9), M.col ?? '#FFE7BD', { rim: 0.03, sh: 0.12, jit: 0.01 }); };
ART.m_roadrunner = (p, C, M) => {
  const S = { rim: 0.02, sh: 0.2, jit: 0.008 }, br = '#7A5B40', f = M.flip ? -1 : 1, X = x => (f > 0 ? x : p.w - x), P = a => a.map(q => [X(q[0]), q[1]]);
  p.line(X(1.75), 0.95, X(1.55), 0.08, 0.06, '#5a4636', { sh: 0.08 }); p.line(X(2.1), 0.95, X(2.4), 0.08, 0.06, '#5a4636', { sh: 0.08 }); p.line(X(1.4), 0.08, X(1.8), 0.08, 0.05, '#5a4636', { sh: 0 }); p.line(X(2.25), 0.08, X(2.7), 0.08, 0.05, '#5a4636', { sh: 0 });
  p.poly(P([[0.1, 1.95], [0.32, 2.15], [1.55, 1.4], [1.4, 1.1]]), darken(br, 0.2), S);
  p.poly(P(ellPts(1.9, 1.25, 0.78, 0.44, 14)), br, S); p.poly(P(ellPts(2.0, 1.08, 0.55, 0.24, 10)), '#E9D9B8', { ...S, sh: 0.06 });
  for (let i = 0; i < 5; i++) p.line(X(1.35 + i * 0.22), 1.5, X(1.5 + i * 0.22), 1.3, 0.035, '#E9D9B8', { sh: 0 });
  p.poly(P([[2.3, 1.4], [2.7, 1.9], [3.0, 2.06], [3.16, 1.86], [2.9, 1.6], [2.6, 1.2]]), br, S); p.poly(P([[2.78, 2.0], [2.6, 2.42], [2.98, 2.16]]), darken(br, 0.25), S);
  p.poly(P([[3.1, 1.96], [3.72, 1.86], [3.1, 1.78]]), '#3a2a24', S); p.circ(X(2.98), 1.93, 0.05, '#fff', { rim: 0, sh: 0, n: 6, grad: 0 }); p.circ(X(2.99), 1.93, 0.028, '#1b1b1b', { rim: 0, sh: 0, n: 5, grad: 0 });
};
