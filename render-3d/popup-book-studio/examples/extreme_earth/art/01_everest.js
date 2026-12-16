// 01_everest.js : the paper layers of spread 1, Mount Everest, from the sky card at the back to the front layer.
// Every ART.<name>(p, C, L) draws ONE layer on its own sheet: p = the Paper, C = the spread's colours from book.json, L = the layer's entry.
import { E, curve, rectPts, ellPts, archPts, blobPts, cloudPts, leafPts, mix, lighten, darken } from 'paper';
import { ART, skyCard, band, along, crestY, stripAlong, wall, tower, facets, tinyFolk, stepPts } from 'artkit';

const tfm = (x, y, s, flip) => { const f = flip ? -1 : 1; return a => a.map(q => [x + f * q[0] * s, y + q[1] * s]); };

// the outline of Everest (left), the South Col and Lhotse (right), on a 25.4 wide sheet; used again, smaller, in spread 2
export const EVEREST = [[-0.6, -0.6], [-0.6, 7.5], [2.5, 9.2], [5, 11.2], [7.4, 13.6], [8.6, 13.9], [10.2, 16.2], [11.6, 18.4], [12.9, 19.7], [13.7, 18.9], [14.3, 18.6], [15.4, 16.6], [16.8, 14.2], [18.2, 12.9], [19.4, 13.4], [20.6, 15.0], [21.6, 16.0], [22.6, 14.6], [24, 12.4], [26, 10.6], [26, -0.6]];

function snowCap(p, x, y, s, col = '#FDFEFF') { p.poly([[x - 1.0 * s, y - 1.7 * s], [x, y], [x + 1.05 * s, y - 1.6 * s], [x + 0.45 * s, y - 1.3 * s], [x - 0.05 * s, y - 1.95 * s], [x - 0.5 * s, y - 1.35 * s]], col, { rim: 0.03, sh: 0.2, jit: 0.02 }); }
function tent(p, x, y, w, h, col) {
  p.poly(ellPts(x, y, w / 2, h, 14, 0, Math.PI), col, { rim: 0.03, sh: 0.24, jit: 0.01 });
  p.poly([[x - w * 0.12, y], [x + w * 0.12, y], [x, y + h * 0.62]], darken(col, 0.45), { rim: 0.012, sh: 0, grad: 0, jit: 0.004 });
  p.line(x - w * 0.3, y + h * 0.76, x + w * 0.3, y + h * 0.76, 0.05, lighten(col, 0.45), { sh: 0 });
}

ART.ev_sky = (p, C) => {                      // thin, deep blue air; no sun: the sky piece is the summit's snow plume
  skyCard(p, C.sky); band(p, 21.4, 0.5, C.sky2); band(p, 15.6, 0.5, C.sky3); band(p, 11.0, 0.4, C.haze);
  p.x.translate((p.w - 25.4) / 2, 0);
  E.cloud(p, 3.6, 26.6, 4.0, 1.2, '#FFFFFF', { sh: 0.18, two: '#E1ECF5' }); E.cloud(p, 21.6, 24.4, 3.4, 1.0, '#FFFFFF', { sh: 0.18 }); E.cloud(p, 9.6, 23.2, 2.4, 0.8, '#F4F9FD', { sh: 0.14 });
};
ART.ev_far = (p, C) => {                      // the far Himalaya: pale, jagged, snow on every top
  p.poly([[-0.6, -0.6], [-0.6, 11.4], [1.6, 14.8], [3.0, 13.0], [4.6, 16.6], [6.0, 13.6], [7.4, 15.2], [9.4, 12.4], [11.6, 9.8], [14, 11.4], [16.4, 10.2], [18.6, 13.8], [20.6, 11.4], [22.6, 14.0], [23.6, 13.0], [24.8, 15.8], [26, 14.2], [26, -0.6]], C.far, { rim: 0.045, jit: 0.05 });
  facets(p, [[[3.2, 13.2], [4.6, 16.4], [4.9, 13.8], [4.0, 11.6]], [[6.2, 12.6], [7.4, 15.0], [7.7, 12.8], [6.8, 11.0]], [[0.4, 11.8], [1.6, 14.6], [1.9, 12.2], [1.0, 10.4]], [[23.8, 13.0], [24.8, 15.6], [25.1, 13.4], [24.4, 11.6]]], C.farL, { sh: 0.1 });
  for (const [x, y, s] of [[4.6, 16.6, 1.0], [1.6, 14.8, 0.8], [7.4, 15.2, 0.8], [24.8, 15.8, 0.9], [22.6, 14.0, 0.7], [18.6, 13.8, 0.8], [14, 11.4, 0.6]]) snowCap(p, x, y, s);
  band(p, 5.4, 0.5, mix(C.far, C.haze, 0.5), { sh: 0.15 });
};
ART.ev_nuptse = (p, C) => {                   // the dark wall in front of the big peak
  p.poly([[-0.6, -0.6], [-0.6, 11.4], [1.4, 12.8], [3.2, 11.6], [5.2, 12.6], [7.6, 10.6], [10.4, 9.6], [13.4, 10.2], [16.2, 9.4], [18.6, 10.8], [20.8, 12.6], [22.4, 11.6], [24.2, 13.4], [26, 12.2], [26, -0.6]], C.wall, { rim: 0.045, jit: 0.05 });
  facets(p, [[[0.2, 9.6], [1.4, 12.6], [1.8, 10.2], [1.0, 8.0]], [[4.2, 10.4], [5.2, 12.4], [5.6, 10.4], [4.8, 8.6]], [[19.8, 10.4], [20.8, 12.4], [21.2, 10.4], [20.4, 8.6]], [[23.2, 11.0], [24.2, 13.2], [24.6, 11.0], [23.8, 9.2]]], lighten(C.wall, 0.18), { sh: 0.1 });
  for (const [x, y, s] of [[1.4, 12.8, 0.8], [5.2, 12.6, 0.8], [20.8, 12.6, 0.8], [24.2, 13.4, 0.9], [13.4, 10.2, 0.5], [18.6, 10.8, 0.5]]) snowCap(p, x, y, s);
  p.ridge([[-0.6, 6.4], [4, 7.4], [8, 6.2], [12.5, 7.0], [17, 6.0], [21.5, 7.2], [26, 6.4]], C.snow2, { sh: 0.2 });
};
ART.ev_peak = (p, C) => {                     // the landmark: the black pyramid, the South Col, Lhotse
  p.poly(EVEREST, C.rock, { rim: 0.045, jit: 0.04 });
  facets(p, [[[12.9, 19.5], [14.2, 18.4], [15.3, 16.4], [16.7, 14.0], [15.0, 13.0], [13.4, 15.6]], [[20.7, 14.8], [21.6, 15.8], [22.5, 14.5], [23.8, 12.3], [22.4, 11.2], [21.2, 12.6]]], C.rockL, { sh: 0.1, jit: 0.03 });
  facets(p, [[[7.5, 13.4], [8.6, 13.7], [10.1, 16.0], [10.8, 13.0], [9.2, 10.6], [7.4, 10.6]], [[2.6, 9.0], [5, 11.0], [6.2, 9.0], [4.4, 7.2]]], C.rockD, { sh: 0.08, jit: 0.03 });
  p.clip(EVEREST, () => { p.poly([[9.0, 14.5], [12.6, 15.35], [16.4, 14.55], [16.35, 14.2], [12.6, 15.0], [9.1, 14.15]], C.band, { rim: 0.012, sh: 0.06, jit: 0.02 }); });   // the Yellow Band: a pale stripe of rock across the upper face
  const S = { rim: 0.03, sh: 0.2, jit: 0.025 };
  p.poly([[11.5, 18.15], [12.9, 19.6], [14.25, 18.5], [13.7, 17.5], [13.0, 18.2], [12.4, 17.2], [11.9, 17.85]], C.snow, S);                      // the summit
  p.poly([[5.1, 11.2], [7.4, 13.5], [8.6, 13.8], [10.15, 16.0], [10.5, 15.1], [9.4, 13.0], [8.1, 12.5], [6.4, 10.8]], C.snow, S);                 // the west ridge
  p.poly([[16.4, 14.2], [16.8, 14.1], [18.2, 12.8], [19.4, 13.3], [20.2, 14.2], [19.4, 12.2], [17.9, 11.6], [16.5, 12.6]], C.snow, S);            // the South Col
  p.poly([[20.1, 14.3], [21.6, 15.9], [22.5, 14.6], [21.9, 13.9], [21.4, 14.6], [20.8, 13.6]], C.snow, S);                                        // Lhotse
  for (const [x1, y1, x2, y2] of [[12.2, 17.0], [12.9, 16.0], [13.6, 17.0]].map((q, i) => [q[0], q[1], q[0] + (i - 1) * 0.5, q[1] - 2.6])) p.line(x1, y1, x2, y2, 0.14, C.snow2, { sh: 0.06 });   // gullies
  p.line(11.0, 16.6, 10.4, 13.4, 0.16, C.snow2, { sh: 0.06 }); p.line(14.6, 16.8, 15.6, 13.8, 0.14, C.snow2, { sh: 0.06 });
  p.ridge([[-0.6, 8.2], [3, 9.0], [7, 8.0], [11, 10.2], [14.5, 9.4], [18, 10.4], [22, 9.2], [26, 9.8]], C.snow2, { sh: 0.22 });                   // the Western Cwm, full of snow
  p.ridge([[-0.6, 5.6], [5, 6.6], [10, 5.6], [15, 6.8], [20, 5.8], [26, 6.6]], C.snow, { sh: 0.2 });
};
ART.ev_icefall = (p, C) => {                  // two rock ridges and, between them, the tumbling ice
  const c = [[-0.6, 9.8], [2.4, 10.4], [5, 8.4], [8, 5.8], [10.5, 4.8], [14.5, 4.6], [17, 5.8], [20, 8.8], [22.8, 10.6], [26, 9.6]];
  p.ridge(c, C.rockD, { jit: 0.05 });
  facets(p, [[[0.4, 7.6], [2.4, 10.2], [3.2, 8.0], [1.8, 6.0]], [[20.6, 8.2], [22.8, 10.4], [23.6, 8.2], [22.2, 6.2]]], mix(C.rockD, C.rockL, 0.5), { sh: 0.1 });
  p.poly([[1.2, 9.9], [2.4, 10.3], [5, 8.3], [6.2, 7.2], [4.4, 7.6], [2.6, 9.2]], C.snow, { rim: 0.03, sh: 0.2, jit: 0.025 });
  p.poly([[19.0, 7.6], [20, 8.7], [22.8, 10.5], [24.6, 10.0], [22.6, 9.4], [20.6, 7.6]], C.snow, { rim: 0.03, sh: 0.2, jit: 0.025 });
  const fall = [[7.4, -0.6], [8.6, 5.4], [10.5, 4.9], [14.5, 4.7], [16.6, 5.5], [18.0, -0.6]];
  p.poly(fall, C.snow2, { rim: 0.03, sh: 0.2, jit: 0.03 });
  p.clip(fall, () => { for (let i = 0; i < 46; i++) { const x = p.rnd(7.6, 17.2), y = p.rnd(0.2, 5.0), w = p.rnd(0.5, 1.1), h = p.rnd(0.35, 0.8); p.poly([[x, y], [x + w, y + p.rnd(-0.1, 0.1)], [x + w - 0.08, y + h], [x + 0.1, y + h - p.rnd(0, 0.15)]], p.pick([C.snow, C.ice, '#FFFFFF', lighten(C.ice, 0.4)]), { rim: 0.02, sh: 0.2, jit: 0.02, sb: 0.05, sx: 0.02, sy: 0.04 }); } });
};
ART.ev_camp = (p, C) => {                     // base camp: bright tents on grey rubble
  const c = curve([[-0.6, 3.8], [5, 4.6], [10, 3.6], [16, 4.0], [21, 4.8], [26, 4.0]], 6);
  p.ridge(c, C.moraine, { raw: true, jit: 0.05 });
  for (let i = 0; i < 26; i++) { const x = p.rnd(0, 25), y = p.rnd(0.4, crestY(c, x) - 0.5); p.poly(blobPts(x, y, p.rnd(0.25, 0.5), p.rnd(0.16, 0.3), p.r, 0.25, 7), p.pick([lighten(C.moraine, 0.2), darken(C.moraine, 0.18), C.snow2]), { rim: 0.012, sh: 0.12, jit: 0.01 }); }
  p.ridge([[-0.6, 1.6], [6, 2.2], [12, 1.4], [19, 2.0], [26, 1.5]], C.snow, { sh: 0.2 });
  for (const [x, w, h, col] of [[2.6, 1.7, 0.95, C.tentY], [5.2, 1.5, 0.85, C.tentO], [8.2, 1.3, 0.75, C.red], [15.4, 1.4, 0.8, C.tentY], [18.6, 1.7, 0.95, C.tentO], [21.6, 1.5, 0.85, C.tentY], [23.8, 1.2, 0.7, C.blue]]) tent(p, x, crestY(c, x) - 0.28, w, h, col);
};
ART.ev_flags = (p, C) => {                    // a stone cairn and strings of prayer flags
  p.ridge([[-0.6, 2.8], [4, 3.6], [9, 2.4], [15, 2.0], [21, 2.6], [26, 3.4]], C.snow, {});
  p.ridge([[-0.6, 1.3], [7, 1.8], [14, 1.0], [21, 1.5], [26, 1.2]], C.snow2, { sh: 0.18 });
  const st = [C.moraine, darken(C.moraine, 0.2), lighten(C.moraine, 0.2), C.wall];
  for (let i = 0; i < 6; i++) { const w = 3.2 - i * 0.42, y = 3.3 + i * 0.5; p.poly([[4.0 - w / 2 + p.rnd(-0.1, 0.1), y], [4.0 + w / 2 + p.rnd(-0.1, 0.1), y], [4.0 + w / 2 - 0.12, y + 0.5], [4.0 - w / 2 + 0.12, y + 0.5]], st[i % 4], { rim: 0.03, sh: 0.22, jit: 0.03 }); }
  p.rect(3.94, 6.2, 0.14, 4.4, '#6B4A33', { rim: 0, sh: 0.2, jit: 0.004 });
  const cols = [C.blue, '#FFFFFF', C.red, C.green, C.yellow];
  const line = (pts, n) => { const c = curve(pts, 10); for (let i = 1; i < c.length; i++) p.line(c[i - 1][0], c[i - 1][1], c[i][0], c[i][1], 0.045, '#6f6a66', { sh: 0.08 }); let k = 0; along(c, 0.78, (x, y) => { p.poly([[x - 0.27, y + 0.02], [x + 0.27, y + 0.02], [x + 0.25, y - 0.62], [x - 0.25, y - 0.6]], cols[k++ % 5], { rim: 0.015, sh: 0.16, jit: 0.012 }); }, 0.6); };
  line([[4.05, 10.4], [9.4, 7.6], [16, 6.6], [22, 7.4], [26.2, 9.2]]);
  line([[4.05, 9.6], [7.4, 6.2], [11.6, 4.0], [15.4, 2.2]]);
  line([[4.0, 9.0], [2.0, 6.4], [-0.4, 5.0]]);
  E.rock(p, 22.6, 2.6, 2.4, 1.5, C.rockD); p.poly([[21.7, 3.7], [22.5, 4.15], [23.3, 3.9], [22.9, 3.5], [22.0, 3.4]], C.snow, { rim: 0.02, sh: 0.15, jit: 0.02 });
};
ART.ev_climbers = (p, C) => {                 // a snow ridge with two climbers on a rope and a herder with his yak (the yak is a moving part)
  const wy = 2.6;
  E.person(p, 5.4, wy, 4.4, { top: C.red, bot: '#33405E', hat: 'chullo', hatCol: C.yellow, pack: C.blue, arm: 'up' });
  p.line(6.75, wy + 4.5, 6.9, wy + 3.0, 0.07, '#5a4636', { sh: 0.12 }); p.poly([[6.5, wy + 4.5], [7.2, wy + 4.72], [7.25, wy + 4.5], [6.55, wy + 4.34]], '#8A93A8', { rim: 0.01, sh: 0.12, jit: 0.004 });   // ice axe
  E.person(p, 8.2, wy, 4.1, { top: C.tentY, bot: '#5A4636', hat: 'cap', hatCol: C.red, pack: C.green, flip: 1 });
  p.line(5.5, wy + 2.0, 8.1, wy + 1.9, 0.045, '#D8432F', { sh: 0.08 });
  E.person(p, 20.8, wy, 4.3, { top: C.tentO, bot: '#3B4A6B', hat: 'chullo', hatCol: C.blue, flip: 1 });
  p.rect(-0.6, -0.6, 26.6, wy + 0.6, C.snow, { rim: 0.04, sh: 0.32, jit: 0.02 });
  p.ridge([[-0.6, 1.5], [5, 1.9], [11, 1.2], [17, 1.8], [22, 1.2], [26, 1.6]], C.snow2, { sh: 0.15 });
  for (let i = 0; i < 7; i++) p.poly(blobPts(p.rnd(1, 24.5), p.rnd(0.3, 1.0), p.rnd(0.5, 1.0), 0.16, p.r, 0.2, 8), lighten(C.ice, 0.35), { rim: 0, sh: 0, grad: 0, jit: 0.01 });
};
ART.ev_front = (p, C) => {                    // dark rocks under snow, a small cairn
  const rock = (x, w, h) => { E.rock(p, x, 0, w, h, C.rockD); p.poly([[x - w * 0.34, h * 0.7], [x - w * 0.18, h * 0.97], [x + w * 0.2, h * 1.02], [x + w * 0.4, h * 0.72], [x + w * 0.12, h * 0.8], [x - w * 0.1, h * 0.66]], C.snow, { rim: 0.03, sh: 0.2, jit: 0.03 }); };
  rock(1.8, 4.6, 4.6); rock(5.2, 3.0, 2.6); rock(23.6, 4.8, 5.0); rock(20.2, 3.0, 2.4);
  p.ridge([[-0.6, 1.2], [4, 1.7], [9, 0.9], [13, 1.1], [17, 0.8], [22, 1.6], [26, 1.2]], C.snow, { sh: 0.25 });
  for (let i = 0; i < 4; i++) { const w = 1.5 - i * 0.28; p.poly([[8.4 - w / 2, 1.0 + i * 0.36], [8.4 + w / 2, 1.0 + i * 0.36], [8.4 + w / 2 - 0.08, 1.36 + i * 0.36], [8.4 - w / 2 + 0.08, 1.36 + i * 0.36]], i % 2 ? C.moraine : C.rock, { rim: 0.025, sh: 0.2, jit: 0.02 }); }
  E.rock(p, 16.4, 0.6, 1.5, 0.9, C.rock);
};

// a yak with a load, as a small sheet of its own (a "bob" part): M.w x M.h
ART.m_yak = (p, C, M) => {
  const s = (M.ch ?? p.h * 0.9) / 10, T = tfm(p.w * (M.flip ? 0.56 : 0.44), 0.05, s, M.flip), S = { rim: 0.03, sh: 0.22, jit: 0.02 }, col = M.col ?? C.yak ?? '#4A3528', dk = darken(col, 0.25), horn = '#F1E6CF';
  for (const lx of [-3.3, 2.3]) p.poly(T([[lx - 0.45, 0], [lx + 0.45, 0], [lx + 0.5, 3.0], [lx - 0.5, 3.0]]), dk, S);
  p.poly(T([[-4.3, 5.4], [-5.3, 4.2], [-5.1, 2.0], [-4.5, 3.2], [-4.2, 4.4]]), dk, S);                                                            // tail
  p.poly(T(curve([[-4.3, 2.4], [-4.5, 5.2], [-3.3, 6.7], [-0.8, 7.2], [1.4, 7.9], [3.1, 7.4], [4.0, 5.9], [4.0, 3.4], [3.3, 1.9], [0, 1.5], [-3.6, 1.7]], 3)), col, S);
  for (let i = 0; i < 8; i++) p.poly(T([[-3.9 + i * 0.95, 2.3], [-3.2 + i * 0.95, 2.3], [-3.55 + i * 0.95, 1.1]]), col, { ...S, sh: 0.12 });      // the shaggy skirt
  for (const lx of [-2.2, 3.2]) p.poly(T([[lx - 0.45, 0], [lx + 0.45, 0], [lx + 0.5, 2.6], [lx - 0.5, 2.6]]), col, S);
  p.poly(T([[3.1, 6.9], [4.8, 6.5], [5.8, 4.8], [5.4, 3.2], [4.2, 3.0], [3.3, 4.4]]), col, S);                                                    // head, held low
  p.poly(T([[4.0, 6.5], [4.1, 7.9], [5.2, 8.6], [4.8, 7.6], [4.75, 6.5]]), horn, S); p.poly(T([[3.2, 6.7], [2.9, 8.0], [3.7, 8.8], [3.6, 7.8], [3.9, 6.8]]), horn, { ...S, sh: 0.12 });
  p.circ(...T([[4.8, 5.2]])[0], 0.2 * s, '#1c1410', { rim: 0, sh: 0, n: 6 }); p.poly(T([[5.0, 3.5], [5.6, 3.6], [5.5, 4.1], [5.0, 4.0]]), '#D9B9A0', { ...S, rim: 0, sh: 0 });
  p.poly(T([[-2.0, 7.2], [1.3, 7.85], [1.5, 5.3], [-2.1, 5.1]]), C.red ?? '#D8432F', S); p.poly(T([[-2.05, 6.2], [1.42, 6.6], [1.45, 6.1], [-2.08, 5.7]]), C.yellow ?? '#F4C542', { ...S, sh: 0.08, rim: 0.012 });
  p.poly(T([[-1.7, 7.35], [0.9, 7.8], [1.0, 9.3], [-1.5, 9.1]]), C.blue ?? '#2F6FD0', S); p.line(...T([[-0.4, 7.6]])[0], ...T([[-0.3, 9.2]])[0], 0.06, '#F7F1E1', { sh: 0 });   // the load
};
