// 02_challenger_deep.js : the paper layers of spread 2, the Challenger Deep, seen as a cut through the sea: the surface at the top of the
// card, the trench walls closing in, a pale paper Everest standing in the trench for scale, and a submersible going down.
// Every ART.<name>(p, C, L) draws ONE layer on its own sheet: p = the Paper, C = the spread's colours from book.json, L = the layer's entry.
import { E, curve, rectPts, ellPts, archPts, blobPts, cloudPts, leafPts, mix, lighten, darken } from 'paper';
import { ART, skyCard, band, along, crestY, stripAlong, wall, tower, facets, tinyFolk, stepPts } from 'artkit';

const WIRE = '#8f8378';
const glow = (p, C, list) => { for (const [x, y, r] of list) { p.circ(x, y, r * 1.9, mix(C.glow, C.near, 0.55), { rim: 0, sh: 0, grad: 0, n: 9 }); p.circ(x, y, r, C.glow, { rim: 0, sh: 0, grad: 0, n: 8 }); } };

ART.cd_sea = (p, C) => {                      // the "sky" of this spread is the sea itself, lighter at the top, with the surface in view
  skyCard(p, C.sky); band(p, 19.8, 0.22, C.sea, { n: 12 }); band(p, 16.6, 0.5, C.sea2); band(p, 13.0, 0.5, C.sea3); band(p, 9.2, 0.5, C.sea4); band(p, 5.0, 0.4, C.abyss);
  p.x.translate((p.w - 25.4) / 2, 0);
  for (const [x, w, len] of [[5.6, 1.5, 9], [10.4, 1.1, 7], [15.6, 1.7, 10], [20.8, 1.2, 8]]) p.poly([[x, 19.6], [x + w, 19.6], [x + w * 0.5 - len * 0.28, 19.6 - len], [x - len * 0.28 - w * 0.1, 19.6 - len]], '#BFE9F2', { rim: 0, sh: 0, grad: 0, jit: 0.02 });   // sunlight coming down
  band(p, 13.0, 0.5, C.sea3, { sh: 0 }); band(p, 9.2, 0.5, C.sea4, { sh: 0.15 }); band(p, 5.0, 0.4, C.abyss, { sh: 0.15 });
  for (let i = 0; i < 9; i++) p.poly(ellPts(1.4 + i * 2.9 + p.rnd(-0.4, 0.4), 19.8, 0.7, 0.2, 8, 0, Math.PI), '#FFFFFF', { rim: 0, sh: 0.1, grad: 0, jit: 0.01 });                                                                                  // wave crests
  E.cloud(p, 4.4, 25.6, 3.6, 1.1, '#FFFFFF', { sh: 0.16 }); E.cloud(p, 20.6, 26.4, 3.0, 0.9, '#FFFFFF', { sh: 0.16 }); E.cloud(p, 13.6, 23.4, 2.4, 0.7, '#FFFFFF', { sh: 0.14 });
  for (let i = 0; i < 16; i++) p.circ(p.rnd(1, 24.4), p.rnd(13.2, 19.0), p.rnd(0.07, 0.16), '#DDF4F8', { rim: 0, sh: 0.08, grad: 0, n: 8 });                                                                                                          // bubbles
};
ART.cd_far = (p, C) => {                      // the far walls of the trench, pale in the distance
  p.poly([[-0.6, -0.6], [-0.6, 17.6], [2, 17.0], [4.4, 15.8], [6.4, 15.0], [8.0, 13.6], [9.2, 11.8], [10.4, 9.6], [11.6, 7.4], [12.7, 6.4], [14, 7.6], [15.2, 9.8], [16.4, 12.0], [17.6, 13.8], [19.2, 15.0], [21, 15.8], [23.4, 16.8], [26, 17.8], [26, -0.6]], C.far, { rim: 0.045, jit: 0.05 });
  facets(p, [[[4.6, 15.6], [6.4, 14.8], [7.9, 13.4], [6.6, 12.6]], [[8.2, 13.2], [9.1, 11.7], [10.3, 9.6], [8.8, 10.2]], [[16.5, 11.9], [17.6, 13.6], [19.0, 12.6], [17.8, 10.8]], [[19.4, 14.9], [21, 15.6], [23.2, 16.6], [22.0, 14.2]]], C.far2, { sh: 0.1 });
  for (const [x, y, w] of [[5.6, 12.0, 4.0], [6.8, 9.4, 3.4], [15.6, 9.0, 3.6], [16.6, 11.0, 3.6]]) p.rect(x, y, w, 0.1, darken(C.far, 0.14), { rim: 0, sh: 0, jit: 0.01, grad: 0 });
};
ART.cd_everest = (p, C) => {                  // Everest at its true height against the sea: a pale paper ghost of spread 1's peak
  // k sets its size: its summit must stand 81 % of the way from the trench floor to the sea surface (8,848.86 of 10,935 m), measured on the stills.
  // The two cameras see it 1.7 points apart (the sea line is on the card 4 cm behind it), so k = 1.027 splits the difference: 80.2 % in 9:16, 81.9 % in 7:8.
  const k = 1.027, T = a => a.map(q => [7.5 + (q[0] - 7.5) * k, q[1] < 0 ? q[1] : q[1] * k]);
  const g = T([[-0.6, -0.6], [-0.6, 7.5], [1.18, 8.96], [3.1, 10.88], [4.06, 11.12], [5.34, 12.96], [6.46, 14.72], [7.5, 15.76], [8.14, 15.12], [8.62, 14.88], [9.5, 13.28], [10.62, 11.36], [11.74, 10.32], [13.4, 9.2], [15.6, 7.6], [15.6, -0.6]]);
  p.poly(g, C.ghost, { rim: 0.06, jit: 0.03, rimCol: '#FFFFFF' });
  facets(p, [T([[7.5, 15.6], [8.55, 14.7], [9.4, 13.1], [10.5, 11.2], [9.2, 10.4], [7.9, 12.5]])], lighten(C.ghost, 0.3), { sh: 0.08, jit: 0.02 });
  const S = { rim: 0.03, sh: 0.14, jit: 0.02 };
  p.poly(T([[6.4, 14.5], [7.5, 15.68], [8.55, 14.8], [8.1, 14.0], [7.6, 14.56], [7.1, 13.76], [6.7, 14.28]]), C.ghost2, S);
  p.poly(T([[1.3, 9.0], [3.1, 10.8], [4.06, 11.04], [5.3, 12.8], [5.6, 12.1], [4.7, 10.4], [3.7, 10.0], [2.3, 8.64]]), C.ghost2, S);
  p.poly(T([[10.3, 11.4], [10.62, 11.28], [11.74, 10.24], [12.7, 9.7], [12.1, 9.2], [11.5, 9.3], [10.4, 10.1]]), C.ghost2, S);
  for (let i = 0; i < 26; i++) { const t = i / 26, a = g[1 + Math.floor(t * 13)], b = g[2 + Math.floor(t * 13)], u = (t * 13) % 1; p.circ(a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u - 0.34, 0.06, '#FFFFFF', { rim: 0, sh: 0, grad: 0, n: 6 }); }   // a dotted line just inside the outline: this one is imagined
};
ART.cd_walls = (p, C) => {                    // the trench walls, with a gap in which Everest stands
  const L = [[-0.6, -0.6], [-0.6, 18.6], [1.6, 18.0], [3.2, 16.2], [4.2, 14.6], [5.4, 13.6], [6.0, 11.8], [7.2, 10.6], [7.8, 8.6], [9.0, 7.0], [9.6, 5.0], [10.6, 3.4], [11.2, -0.6]];
  const R = [[26, -0.6], [26, 18.8], [24, 18.2], [22.6, 16.4], [21.4, 15.2], [20.4, 13.4], [19.2, 12.4], [18.4, 10.4], [17.2, 9.0], [16.4, 6.8], [15.2, 5.0], [14.6, 3.0], [14.2, -0.6]];
  p.poly(L, C.wall, { rim: 0.045, jit: 0.05 }); p.poly(R, C.wall, { rim: 0.045, jit: 0.05 });
  facets(p, [[[0.2, 16.4], [1.6, 17.8], [3.1, 16.0], [1.8, 14.4]], [[3.4, 13.2], [5.3, 13.4], [5.9, 11.7], [4.0, 11.2]], [[5.6, 9.6], [7.1, 10.4], [7.7, 8.5], [6.2, 7.8]], [[7.4, 6.0], [8.9, 6.8], [9.5, 4.9], [8.2, 4.4]],
    [[22.8, 16.2], [24, 18.0], [25.6, 17.0], [24.4, 15.0]], [[20.5, 13.2], [21.5, 15.0], [22.9, 14.0], [21.9, 12.2]], [[18.5, 10.2], [19.3, 12.2], [20.6, 11.4], [19.8, 9.6]], [[16.5, 6.6], [17.3, 8.8], [18.6, 8.0], [17.8, 6.0]]], C.wall2, { sh: 0.1 });
  p.clip(L, () => { for (let i = 0; i < 7; i++) p.rect(-0.6, 1.4 + i * 2.5, 12, 0.1, darken(C.wall, 0.2), { rim: 0, sh: 0, jit: 0.02, grad: 0 }); });
  p.clip(R, () => { for (let i = 0; i < 7; i++) p.rect(13.6, 2.2 + i * 2.5, 13, 0.1, darken(C.wall, 0.2), { rim: 0, sh: 0, jit: 0.02, grad: 0 }); });
};
ART.cd_deep = (p, C) => {                     // the landmark: the last, darkest walls and the slot at the very bottom (the submersible is a moving part)
  const L = [[-0.6, -0.6], [-0.6, 10.8], [1.8, 10.4], [3.6, 9.0], [5.2, 8.4], [6.4, 6.8], [8.0, 5.8], [9.2, 4.0], [10.6, 2.8], [11.6, 1.0], [12.0, -0.6]];
  const R = [[26, -0.6], [26, 11.0], [23.8, 10.4], [22.2, 9.0], [20.6, 8.2], [19.4, 6.6], [18.0, 5.6], [16.6, 3.8], [15.0, 2.6], [13.8, 1.0], [13.4, -0.6]];
  p.poly(L, C.near, { rim: 0.045, jit: 0.05 }); p.poly(R, C.near, { rim: 0.045, jit: 0.05 });
  facets(p, [[[0.2, 8.6], [1.8, 10.2], [3.5, 8.8], [2.0, 7.0]], [[4.0, 6.6], [5.2, 8.2], [6.3, 6.7], [5.0, 5.2]], [[6.8, 4.0], [8.0, 5.6], [9.1, 3.9], [7.8, 2.6]],
    [[22.3, 8.8], [23.8, 10.2], [25.4, 9.0], [24.0, 7.2]], [[19.5, 6.4], [20.6, 8.0], [22.0, 6.8], [20.8, 5.0]], [[16.7, 3.6], [18.0, 5.4], [19.2, 4.2], [18.0, 2.4]]], C.near2, { sh: 0.1 });
  glow(p, C, [[2.6, 5.0, 0.09], [4.4, 3.2, 0.07], [7.0, 1.6, 0.08], [22.6, 4.6, 0.09], [20.2, 2.4, 0.07], [24.4, 6.0, 0.07]]);
};
ART.cd_ledge = (p, C) => {                    // dark ledges with glass sponges; the jellyfish rise on wires from behind them
  const L = [[-0.6, -0.6], [-0.6, 6.6], [2.0, 6.8], [4.2, 5.6], [6.2, 5.2], [7.6, 3.6], [9.4, 2.6], [10.4, -0.6]], R = [[26, -0.6], [26, 6.4], [23.6, 6.6], [21.8, 5.4], [19.8, 5.0], [18.2, 3.6], [16.4, 2.4], [15.4, -0.6]];
  p.poly(L, C.dark, { rim: 0.045, jit: 0.05 }); p.poly(R, C.dark, { rim: 0.045, jit: 0.05 });
  facets(p, [[[0.2, 5.0], [2.0, 6.6], [4.1, 5.4], [2.4, 3.8]], [[5.0, 3.6], [6.2, 5.0], [7.5, 3.5], [6.2, 2.2]], [[21.9, 5.2], [23.6, 6.4], [25.4, 5.4], [23.8, 3.8]], [[18.3, 3.4], [19.8, 4.8], [21.0, 3.6], [19.6, 2.2]]], lighten(C.dark, 0.12), { sh: 0.1 });
  for (const [x, y, h] of [[2.6, 6.7, 1.3], [3.4, 6.2, 0.9], [22.4, 5.9, 1.2], [24.6, 6.3, 0.9]]) p.poly([[x - 0.14, y], [x + 0.14, y], [x + 0.36, y + h], [x - 0.36, y + h]], '#EDE6F7', { rim: 0.02, sh: 0.18, jit: 0.01 });   // glass sponges
  glow(p, C, [[1.2, 3.0, 0.08], [5.4, 1.8, 0.07], [8.2, 1.2, 0.07], [24.6, 2.6, 0.08], [20.4, 1.6, 0.07], [17.4, 1.0, 0.07]]);
};
ART.cd_slope = (p, C) => {                    // soft silt sliding down to the middle
  const col = mix(C.near2, C.silt, 0.5);
  p.ridge([[-0.6, 4.6], [3, 5.0], [6.5, 3.8], [10, 2.5], [12.7, 2.0], [15.5, 2.5], [19, 3.9], [22.5, 4.8], [26, 4.4]], col, {});
  p.ridge([[-0.6, 2.4], [5, 2.9], [10, 1.6], [12.7, 1.2], [16, 1.7], [21, 2.8], [26, 2.4]], lighten(col, 0.12), { sh: 0.18 });
  for (const [x, y, w] of [[2.0, 3.6, 2.2], [20.4, 3.4, 2.4], [7.4, 2.2, 1.6], [16.6, 2.0, 1.8]]) p.rect(x, y, w, 0.07, darken(col, 0.2), { rim: 0, sh: 0, jit: 0.006, grad: 0 });
  for (const [x, y, r] of [[3.4, 5.1, 0.5], [22.6, 4.9, 0.55], [18.6, 3.9, 0.4]]) { p.poly(blobPts(x, y + r * 0.5, r * 1.2, r * 0.7, p.r, 0.3, 11), '#D9D3EA', { rim: 0.025, sh: 0.2, jit: 0.02 }); p.circ(x - r * 0.2, y + r * 0.55, r * 0.22, col, { rim: 0, sh: 0, n: 7, grad: 0 }); }   // xenophyophores: single cells as big as a fist
};
ART.cd_floor = (p, C) => {                    // the pale floor, with sea cucumbers (the amphipods are moving parts)
  const c = curve([[-0.6, 2.7], [5, 3.2], [10, 2.6], [15, 3.0], [20, 2.5], [26, 2.9]], 6);
  p.ridge(c, C.silt, { raw: true }); p.ridge([[-0.6, 1.3], [6, 1.8], [13, 1.1], [20, 1.6], [26, 1.2]], C.silt2, { sh: 0.18 });
  for (let i = 0; i < 12; i++) p.rect(p.rnd(0.5, 23), p.rnd(0.3, 2.2), p.rnd(0.8, 1.8), 0.06, darken(C.silt, 0.16), { rim: 0, sh: 0, jit: 0.006, grad: 0 });
  const cuke = (x, w, col) => { const y = crestY(c, x) - 0.12; p.poly(curve([[x - w / 2, y], [x - w * 0.42, y + w * 0.3], [x, y + w * 0.36], [x + w * 0.42, y + w * 0.3], [x + w / 2, y], [x, y - 0.04]], 4), col, { rim: 0.03, sh: 0.22, jit: 0.012 }); for (let i = 0; i < 5; i++) p.circ(x - w * 0.3 + i * w * 0.15, y + w * 0.2 + (i % 2) * 0.08, 0.07, lighten(col, 0.4), { rim: 0, sh: 0, grad: 0, n: 6 }); for (let i = 0; i < 4; i++) p.rect(x - w * 0.34 + i * w * 0.2, y - 0.12, 0.09, 0.16, darken(col, 0.15), { rim: 0, sh: 0, jit: 0, grad: 0 }); };
  cuke(4.4, 2.2, C.pink); cuke(21.2, 1.9, C.lilac); cuke(9.4, 1.4, '#F2D7B8');
};
ART.cd_front = (p, C) => {                    // black rocks, sea lilies on stalks, lights of living things
  E.rock(p, 1.8, 0, 4.8, 4.2, C.dark); E.rock(p, 5.0, 0, 2.8, 2.2, C.near); E.rock(p, 23.8, 0, 4.6, 4.6, C.dark); E.rock(p, 20.4, 0, 2.8, 2.0, C.near);
  const lily = (x, y, h, col) => { p.line(x, y, x + 0.2, y + h, 0.09, lighten(col, 0.2), { sh: 0.12 }); for (let i = 0; i < 7; i++) { const a = Math.PI * (0.12 + 0.76 * i / 6); E.leaf(p, x + 0.2, y + h, a, h * 0.42, h * 0.1, col, { droop: h * 0.08, notch: 0.4, sh: 0.14, rib: 0 }); } p.circ(x + 0.2, y + h, 0.16, lighten(col, 0.35), { rim: 0.01, sh: 0.1, n: 8 }); };
  lily(3.2, 3.6, 2.2, '#F7C9A0'); lily(1.2, 2.6, 1.7, C.pink); lily(22.6, 4.0, 2.2, C.pink); lily(24.6, 3.0, 1.7, '#F7C9A0');
  p.ridge([[-0.6, 0.9], [4, 1.4], [9, 0.8], [13, 1.0], [17, 0.7], [22, 1.3], [26, 0.9]], C.silt2, { sh: 0.25 });
  glow(p, C, [[0.8, 1.8, 0.09], [2.6, 2.8, 0.07], [5.4, 1.4, 0.07], [24.8, 2.0, 0.09], [22.6, 2.9, 0.07], [20.2, 1.2, 0.07]]);
};

// ---- moving parts ----
ART.m_ship = (p, C, M) => {                   // a research ship on the surface (no name, no markings)
  const w = p.w, S = { rim: 0.025, sh: 0.2, jit: 0.006 };
  p.rect(1.75, 0.78, 1.6, 0.62, '#FBF7EC', S); p.rect(2.25, 1.38, 0.95, 0.46, '#FBF7EC', S); for (let i = 0; i < 3; i++) p.rect(2.34 + i * 0.28, 1.5, 0.2, 0.2, '#3E6FA6', { rim: 0, sh: 0, jit: 0, grad: 0 });
  p.line(2.72, 1.84, 2.72, 2.3, 0.05, '#4a4a52', { sh: 0.08 }); p.line(2.5, 2.12, 2.94, 2.12, 0.04, '#4a4a52', { sh: 0 });
  p.line(0.55, 0.78, 0.95, 1.7, 0.07, '#F2A52E', { sh: 0.1 }); p.line(1.35, 0.78, 0.95, 1.7, 0.07, '#F2A52E', { sh: 0.1 }); p.line(0.95, 1.7, 0.95, 0.9, 0.03, '#4a4a52', { sh: 0 });   // the frame that lowers things into the sea
  p.poly([[0.2, 0.82], [w - 0.15, 0.82], [w - 0.6, 0.06], [0.55, 0.06]], M.col ?? '#D8432F', S); p.rect(0.3, 0.6, w - 0.6, 0.12, '#FBF7EC', { rim: 0, sh: 0, jit: 0.004, grad: 0 });
};
ART.m_whale = (p, C, M) => {
  const col = M.col ?? '#3E6FA6', S = { rim: 0.03, sh: 0.2, jit: 0.012 };
  p.poly([[1.1, 1.25], [0.15, 2.05], [0.5, 1.25], [0.15, 0.5]], col, S);
  p.poly(curve([[0.9, 1.25], [1.8, 1.7], [3.4, 1.9], [4.8, 1.62], [5.4, 1.15], [4.8, 0.72], [3.4, 0.55], [1.9, 0.82], [0.9, 1.25]], 4), col, S);
  p.poly(curve([[2.4, 0.66], [3.6, 0.58], [4.8, 0.76], [5.3, 1.05], [4.4, 0.95], [3.2, 0.9]], 3), lighten(col, 0.35), { ...S, sh: 0.08 });
  p.poly([[3.5, 0.8], [3.0, 0.2], [3.9, 0.55]], darken(col, 0.15), S); p.circ(4.75, 1.3, 0.08, '#10203a', { rim: 0, sh: 0, n: 6 });
};
ART.m_fish = (p, C, M) => {                   // a small fish on a wire
  const w = p.w, h = p.h, f = M.flip ? -1 : 1, cx = w / 2, cy = h - 0.48, col = M.col ?? '#F4F8FB', S = { rim: 0.02, sh: 0.2, jit: 0.006 };
  p.line(cx, 0, cx, cy - 0.2, 0.04, WIRE, { sh: 0.1 });
  p.poly([[cx - f * (w / 2 - 0.5), cy], [cx - f * (w / 2 - 0.08), cy + 0.38], [cx - f * (w / 2 - 0.08), cy - 0.38]], darken(col, 0.12), S);
  p.poly(ellPts(cx + f * 0.12, cy, w / 2 - 0.4, 0.36, 14), col, S); p.circ(cx + f * (w / 2 - 0.62), cy + 0.06, 0.06, '#1b1b1b', { rim: 0, sh: 0, n: 6 });
};
ART.m_sub = (p, C, M) => {                    // a deep-sea submersible on a wire, its lamp pointing down into the slot
  const w = p.w, h = p.h, cx = w / 2 + 0.3, cy = h - 1.75, S = { rim: 0.03, sh: 0.24, jit: 0.008 };
  p.line(w / 2, 0, w / 2, cy - 1.2, 0.05, WIRE, { sh: 0.1 });
  p.poly([[cx - 1.75, cy - 0.7], [cx - 3.25, cy - 3.7], [cx - 1.25, cy - 4.0]], C.lamp, { rim: 0.02, sh: 0.1, jit: 0.01, grad: 0.04 });
  p.line(cx - 1.3, cy - 1.3, cx + 1.3, cy - 1.3, 0.14, '#3d3d44', { sh: 0.15 }); p.line(cx - 0.8, cy - 0.9, cx - 0.9, cy - 1.3, 0.1, '#3d3d44', { sh: 0 }); p.line(cx + 0.8, cy - 0.9, cx + 0.9, cy - 1.3, 0.1, '#3d3d44', { sh: 0 });
  p.rect(cx + 1.95, cy - 0.38, 0.5, 0.76, '#3d3d44', S); p.rect(cx - 0.5, cy + 1.0, 1.0, 0.55, C.sub2, S);
  p.poly(curve([[cx - 2.0, cy], [cx - 1.7, cy + 0.8], [cx - 0.6, cy + 1.15], [cx + 0.9, cy + 1.1], [cx + 1.9, cy + 0.6], [cx + 2.1, cy], [cx + 1.9, cy - 0.6], [cx + 0.9, cy - 1.0], [cx - 0.6, cy - 1.05], [cx - 1.7, cy - 0.75], [cx - 2.0, cy]], 4), C.sub, S);
  p.rect(cx - 0.2, cy - 0.3, 1.9, 0.3, '#FBF7EC', { rim: 0.01, sh: 0.08, jit: 0.006 });
  p.circ(cx - 1.0, cy + 0.15, 0.62, '#FBF7EC', { rim: 0.02, sh: 0.18, n: 18 }); p.circ(cx - 1.0, cy + 0.15, 0.42, '#5FB6D8', { rim: 0.015, sh: 0, n: 16 }); p.circ(cx - 1.12, cy + 0.28, 0.12, '#EAF7FB', { rim: 0, sh: 0, n: 7, grad: 0 });
  p.line(cx - 1.6, cy - 0.85, cx - 2.3, cy - 1.35, 0.08, '#6a6f7a', { sh: 0.1 }); p.circ(cx - 1.75, cy - 0.72, 0.2, '#FFFBE0', { rim: 0.015, sh: 0.12, n: 9 });
};
ART.m_jelly = (p, C, M) => {                  // a jellyfish on a wire
  const w = p.w, h = p.h, cx = w / 2, by = h - w * 0.62, col = M.col ?? C.pink ?? '#F4A9C0', S = { rim: 0.03, sh: 0.2, jit: 0.008 };
  p.line(cx, 0, cx, by - w * 0.5, 0.045, WIRE, { sh: 0.1 });
  for (let i = 0; i < 5; i++) { const x = cx - w * 0.3 + i * w * 0.15, len = w * (0.75 + 0.35 * ((i * 7) % 3) / 2); p.poly(curve([[x - 0.05, by + 0.1], [x + 0.12, by - len * 0.35], [x - 0.1, by - len * 0.7], [x + 0.06, by - len], [x + 0.16, by - len], [x + 0.02, by - len * 0.7], [x + 0.24, by - len * 0.35], [x + 0.07, by + 0.1]], 3), lighten(col, 0.3), { rim: 0.012, sh: 0.12, jit: 0.006 }); }
  const dome = ellPts(cx, by, w / 2 - 0.1, w * 0.56, 16, 0, Math.PI), frill = []; for (let i = 0; i <= 8; i++) frill.push([cx - (w / 2 - 0.1) + (w - 0.2) * i / 8, by - (i % 2 ? 0.16 : 0)]);
  p.poly(dome.concat(frill), col, S); p.poly(ellPts(cx - w * 0.1, by + w * 0.2, w * 0.2, w * 0.16, 10), lighten(col, 0.4), { rim: 0, sh: 0.08, jit: 0.006 });
};
ART.m_snailfish = (p, C, M) => {              // the ghost-pale snailfish of the trench
  const w = p.w, h = p.h, cy = h / 2, col = M.col ?? '#F9DCE4', S = { rim: 0.03, sh: 0.2, jit: 0.008 };
  p.poly(curve([[0.1, cy], [0.9, cy + 0.2], [1.9, cy + 0.42], [2.8, cy + 0.56], [3.35, cy + 0.3], [3.5, cy], [3.35, cy - 0.34], [2.8, cy - 0.52], [1.9, cy - 0.36], [0.9, cy - 0.16], [0.1, cy]], 4), col, S);
  p.poly(curve([[0.5, cy + 0.12], [1.6, cy + 0.62], [2.6, cy + 0.78], [2.7, cy + 0.5], [1.7, cy + 0.36]], 3), lighten(col, 0.4), { ...S, sh: 0.1 });
  p.poly([[2.5, cy - 0.3], [2.0, cy - 0.78], [2.9, cy - 0.5]], darken(col, 0.1), S); p.circ(3.05, cy + 0.12, 0.09, '#2a2030', { rim: 0, sh: 0, n: 7 });
};
ART.m_amphipod = (p, C, M) => {               // a pale shrimp-like amphipod
  const w = p.w, h = p.h, f = M.flip ? -1 : 1, X = x => (f > 0 ? x : w - x), col = M.col ?? '#FBEFE2', S = { rim: 0.02, sh: 0.18, jit: 0.006 };
  for (let i = 0; i < 5; i++) { const a = Math.PI * (0.95 - 0.6 * i / 4), x = w * 0.5 + Math.cos(a) * w * 0.3, y = h * 0.42 + Math.sin(a) * h * 0.34; p.line(X(x), y, X(x + 0.04), y - h * 0.34, 0.035, darken(col, 0.2), { sh: 0 }); p.poly(ellPts(X(x), y, w * 0.13, h * 0.2, 9), i % 2 ? col : lighten(col, 0.3), S); }
  p.line(X(w * 0.72), h * 0.6, X(w * 0.96), h * 0.86, 0.03, darken(col, 0.2), { sh: 0 }); p.circ(X(w * 0.7), h * 0.62, 0.05, '#2a2030', { rim: 0, sh: 0, n: 6 });
};
