// 04_vostok.js : the paper layers of spread 4, Vostok Station in the polar night: aurora and a crescent moon, the flat ice plateau,
// huts and masts, the drilling tower, the main hut, a tracked vehicle, marker poles, researchers in parkas.
// Every ART.<name>(p, C, L) draws ONE layer on its own sheet: p = the Paper, C = the spread's colours from book.json, L = the layer's entry.
import { E, curve, rectPts, ellPts, archPts, blobPts, cloudPts, leafPts, mix, lighten, darken } from 'paper';
import { ART, skyCard, band, along, crestY, stripAlong, wall, tower, facets, tinyFolk, stepPts } from 'artkit';

const WIRE = '#8f8378';
// a ribbon of aurora: a wavy top edge, a ragged bottom edge, pale rays in it
function ribbon(p, top, th, col, col2, col3) {
  const c = curve(top, 8), low = c.map((q, i) => [q[0], q[1] - th * (0.75 + 0.25 * Math.sin(i * 1.9)) - (i % 2 ? th * 0.22 : 0)]).reverse();
  const shape = c.concat(low);
  p.poly(shape, col, { rim: 0.04, sh: 0.16, jit: 0.01, grad: 0.05 });
  p.clip(shape, () => { for (let i = 1; i < c.length - 1; i += 2) p.poly([[c[i][0] - 0.12, c[i][1] + 0.1], [c[i][0] + 0.12, c[i][1] + 0.1], [c[i][0] + 0.07, c[i][1] - th * 1.3], [c[i][0] - 0.07, c[i][1] - th * 1.3]], i % 4 === 1 ? col3 : col2, { rim: 0, sh: 0, jit: 0, grad: 0 }); });
}
function snowTop(p, x, y, w, th = 0.22) { p.poly(curve([[x - 0.1, y], [x + w * 0.25, y + th], [x + w * 0.6, y + th * 0.8], [x + w + 0.1, y + th * 0.9], [x + w + 0.1, y - 0.05], [x - 0.1, y - 0.05]], 3), '#FBFDFF', { rim: 0.02, sh: 0.14, jit: 0.01 }); }
function hut(p, x, y, w, h, col, C, o = {}) {
  const S = { rim: 0.03, sh: 0.26, jit: 0.008 };
  p.rect(x, y, w, h, col, S); p.rect(x, y + h * 0.42, w, h * 0.1, o.stripe ?? '#FBF7EC', { rim: 0, sh: 0, jit: 0.004, grad: 0 });
  const n = o.win ?? Math.max(1, Math.round(w / 1.1)); for (let i = 0; i < n; i++) p.rect(x + w * (i + 0.5) / n - 0.22, y + h * 0.58, 0.44, h * 0.26, C.window, { rim: 0.012, sh: 0, jit: 0.004, grad: 0 });
  snowTop(p, x, y + h, w, o.snow ?? 0.24);
}
function parka(p, x, y, h, col, o = {}) {       // a person in a hooded parka (no face)
  const s = h / 10;
  p.circ(x, y + 9.0 * s, 1.75 * s, '#F3EBDD', { rim: 0.015, sh: 0.18, n: 14 }); p.circ(x, y + 9.05 * s, 1.42 * s, col, { rim: 0.012, sh: 0, n: 14 });
  E.person(p, x, y, h, { top: col, bot: o.bot ?? '#2B2F45', hair: col, skin: o.skin, ...o });
  p.rect(x - 1.5 * s, y + 3.9 * s, 3.0 * s, 0.5 * s, '#F3EBDD', { rim: 0, sh: 0.08, jit: 0.006, grad: 0 });
}

ART.vo_sky = (p, C) => {                      // the polar night: no sun for months, a green glow low on the sky
  skyCard(p, C.sky); band(p, 18.0, 0.6, C.sky2); band(p, 11.6, 0.5, C.sky3); band(p, 8.8, 0.4, lighten(C.sky3, 0.25));
  p.x.translate((p.w - 25.4) / 2, 0);
  ribbon(p, [[-1, 25.6], [4, 27.0], [9, 25.4], [14, 26.8], [19, 25.2], [26.4, 26.6]], 2.4, C.aurora2, C.aurora, C.aurora3);
  for (let i = 0; i < 34; i++) { const x = p.rnd(0.5, 25), y = p.rnd(12.5, 28.6), r = p.rnd(0.04, 0.09); p.circ(x, y, r, '#FFF7D6', { rim: 0, sh: 0, grad: 0, n: 6 }); }
};
ART.vo_far = (p, C) => {                      // the ice plateau: flat to the horizon in every direction
  p.ridge([[-0.6, 6.0], [5, 6.5], [10, 6.0], [16, 6.6], [21, 6.1], [26, 6.5]], C.snow3, {});
  for (const [x, y, w] of [[1.0, 5.4, 4.0], [7.6, 5.7, 5.0], [15.4, 5.5, 4.4], [21.0, 5.2, 4.0]]) p.poly(curve([[x, y], [x + w * 0.3, y + 0.14], [x + w * 0.7, y - 0.08], [x + w, y + 0.06], [x + w * 0.7, y + 0.04], [x + w * 0.3, y + 0.26]], 3), lighten(C.snow3, 0.3), { rim: 0, sh: 0, jit: 0, grad: 0 });
  p.ridge([[-0.6, 4.2], [6, 4.7], [13, 4.1], [20, 4.6], [26, 4.2]], C.snow2, { sh: 0.2 });
  for (const [x, h] of [[2.6, 2.6], [23.2, 2.2]]) { p.line(x, 6.2, x, 6.2 + h, 0.05, C.dark, { sh: 0.06 }); p.circ(x, 6.2 + h, 0.09, '#FF6A4A', { rim: 0, sh: 0, grad: 0, n: 7 }); }
};
ART.vo_back = (p, C) => {                     // the back row: small huts, a dome, fuel tanks, a radio mast held by wires
  const c = curve([[-0.6, 5.0], [5, 5.5], [11, 5.0], [17, 5.4], [22, 5.0], [26, 5.3]], 6);
  p.ridge(c, C.snow2, { raw: true });
  hut(p, 1.6, 5.2, 2.2, 1.5, C.hut3, C, { win: 2 }); hut(p, 4.3, 5.3, 1.7, 1.2, C.hut2, C, { win: 1 }); hut(p, 22.4, 5.1, 2.4, 1.4, C.hut2, C, { win: 2 });
  p.poly(ellPts(7.6, 5.3, 1.05, 1.25, 16, 0, Math.PI), C.white, { rim: 0.03, sh: 0.24, jit: 0.008 }); for (let i = 0; i < 3; i++) p.line(7.6 - 0.9 + i * 0.9, 5.4, 7.6 - 0.5 + i * 0.5, 6.4, 0.03, C.snow3, { sh: 0 });
  for (const x of [17.2, 18.9]) { p.poly(curve([[x, 5.2], [x, 6.2], [x + 0.2, 6.5], [x + 1.2, 6.5], [x + 1.4, 6.2], [x + 1.4, 5.2]], 3), C.steel, { rim: 0.025, sh: 0.24, jit: 0.008 }); p.rect(x + 0.1, 5.7, 1.2, 0.12, darken(C.steel, 0.25), { rim: 0, sh: 0, jit: 0, grad: 0 }); snowTop(p, x + 0.15, 6.46, 1.1, 0.16); }
  const mx = 20.6; for (const dx of [-3.0, -1.5, 1.5, 2.6]) p.line(mx, 12.2, mx + dx, 5.2, 0.03, '#AEB8C6', { sh: 0 });
  p.line(mx, 5.1, mx, 12.6, 0.09, C.steel, { sh: 0.14 }); for (let i = 0; i < 6; i++) p.rect(mx - 0.16, 6.2 + i * 1.1, 0.32, 0.5, i % 2 ? '#FBF7EC' : C.hut, { rim: 0, sh: 0.06, jit: 0.004, grad: 0 }); p.circ(mx, 12.7, 0.13, '#FF6A4A', { rim: 0, sh: 0.1, grad: 0, n: 8 });
  p.ridge([[-0.6, 3.0], [6, 3.5], [13, 2.9], [20, 3.4], [26, 3.0]], C.snow, { sh: 0.2 });
};
ART.vo_tower = (p, C) => {                    // the landmark: the tall drilling tower over the ice
  const S = { rim: 0.035, sh: 0.28, jit: 0.008 }, cx = 5.0;
  p.ridge([[-0.6, 4.6], [3, 5.2], [7, 5.0], [10.6, 4.6]], C.snow2, {});
  p.rect(cx - 2.9, 4.6, 5.8, 4.9, C.hut, S); p.rect(cx - 2.9, 6.7, 5.8, 0.42, '#FBF7EC', { rim: 0, sh: 0, jit: 0.004, grad: 0 });
  for (let i = 0; i < 4; i++) p.rect(cx - 2.4 + i * 1.3, 7.6, 0.8, 0.95, C.window, { rim: 0.015, sh: 0, jit: 0.004, grad: 0 });
  snowTop(p, cx - 2.9, 9.5, 5.8, 0.3);
  for (const sx of [-1, 1]) p.line(cx + sx * 2.6, 9.6, cx + sx * 1.2, 13.0, 0.12, C.steel, { sh: 0.12 });
  p.rect(cx - 1.3, 9.5, 2.6, 5.4, '#FBF7EC', S); for (let i = 0; i < 4; i++) p.rect(cx - 1.3, 9.6 + i * 1.36, 2.6, 0.68, C.hut3, { rim: 0, sh: 0, jit: 0.004, grad: 0.04 });
  p.rect(cx - 0.35, 13.0, 0.7, 0.62, C.window, { rim: 0.015, sh: 0, jit: 0.004, grad: 0 });
  p.rect(cx - 1.6, 14.8, 3.2, 0.6, C.dark, S); snowTop(p, cx - 1.6, 15.4, 3.2, 0.22);
  p.line(cx, 15.5, cx, 16.3, 0.07, C.steel, { sh: 0.1 }); p.circ(cx, 16.35, 0.14, '#FF6A4A', { rim: 0, sh: 0.1, grad: 0, n: 8 });
  for (let i = 0; i < 5; i++) p.poly([[cx - 2.7 + i * 1.25, 9.5], [cx - 2.45 + i * 1.25, 9.5], [cx - 2.58 + i * 1.25, 8.95 - (i % 2) * 0.2]], '#EAF6FD', { rim: 0.01, sh: 0.08, jit: 0.004 });   // icicles
};
ART.vo_station = (p, C) => {                  // the main hut, half buried in snow, every window lit
  const c = curve([[-0.6, 3.6], [5, 4.0], [11, 3.5], [17, 3.9], [22, 3.5], [26, 3.8]], 6), S = { rim: 0.035, sh: 0.28, jit: 0.008 };
  p.ridge(c, C.snow, { raw: true });
  for (let i = 0; i < 6; i++) p.rect(3.9 + i * 2.6, 3.2, 0.24, 0.7, C.dark, { rim: 0, sh: 0.1, jit: 0.004 });
  p.rect(3.2, 3.8, 14.6, 2.9, C.hut2, S); p.rect(3.2, 5.0, 14.6, 0.3, '#FBF7EC', { rim: 0, sh: 0, jit: 0.004, grad: 0 });
  for (let i = 0; i < 7; i++) p.rect(3.9 + i * 1.75, 5.5, 0.9, 0.75, C.window, { rim: 0.015, sh: 0, jit: 0.004, grad: 0 });
  p.rect(16.2, 3.8, 1.0, 1.9, C.dark, { rim: 0.02, sh: 0.1, jit: 0.004 }); for (let i = 0; i < 3; i++) p.rect(16.0 + i * 0.25, 3.2 + i * 0.2, 1.6 - i * 0.25, 0.2, C.steel, { rim: 0.01, sh: 0.1, jit: 0.004 });
  snowTop(p, 3.2, 6.7, 14.6, 0.36); for (let i = 0; i < 11; i++) p.poly([[3.6 + i * 1.3, 6.7], [3.86 + i * 1.3, 6.7], [3.72 + i * 1.3, 6.2 - (i % 3) * 0.14]], '#EAF6FD', { rim: 0.01, sh: 0.08, jit: 0.004 });
  p.rect(5.6, 6.9, 0.5, 1.0, C.steel, { rim: 0.02, sh: 0.2, jit: 0.004 }); E.cloud(p, 6.3, 8.3, 1.5, 0.6, '#DCE6F0', { sh: 0.14 }); E.cloud(p, 7.3, 9.0, 1.0, 0.42, '#C9D6E4', { sh: 0.1 });
  hut(p, 19.6, 3.7, 3.6, 2.0, C.hut3, C, { win: 2, snow: 0.3 }); p.line(21.4, 5.9, 21.4, 7.4, 0.06, C.steel, { sh: 0.1 }); p.poly(ellPts(21.4, 7.4, 0.62, 0.62, 12, Math.PI * 0.15, Math.PI * 1.15), C.white, { rim: 0.02, sh: 0.2, jit: 0.006 });
  p.ridge([[-0.6, 1.8], [6, 2.3], [13, 1.7], [20, 2.2], [26, 1.8]], C.snow2, { sh: 0.18 });
};
ART.vo_drift = (p, C) => {                    // drifted snow, fuel drums, a sledge (the tracked vehicle is a moving part)
  const c = curve([[-0.6, 3.0], [4, 3.6], [9, 2.6], [14, 3.2], [19, 2.6], [23, 3.6], [26, 3.2]], 6);
  p.ridge(c, C.snow, { raw: true });
  facets(p, [[[2.2, 3.2], [4, 3.5], [6.2, 3.0], [4.4, 2.2]], [[20.8, 3.1], [23, 3.5], [25, 3.3], [23.4, 2.3]], [[12.2, 2.9], [14, 3.1], [16, 2.8], [14.2, 2.0]]], C.snow2, { sh: 0.08, jit: 0.03 });
  for (const [x, col] of [[22.6, C.hut], [23.35, '#2F6FD0'], [24.1, C.hut]]) { p.rect(x, 3.1, 0.62, 0.95, col, { rim: 0.02, sh: 0.2, jit: 0.006 }); p.rect(x, 3.5, 0.62, 0.08, darken(col, 0.3), { rim: 0, sh: 0, jit: 0, grad: 0 }); }
  p.ridge([[-0.6, 1.4], [7, 1.9], [14, 1.2], [21, 1.7], [26, 1.3]], lighten(C.snow, 0.4), { sh: 0.16 });
};
ART.vo_poles = (p, C) => {                    // marker poles with pennants (moving parts), a signpost with blank arrows, a wind gauge
  p.ridge([[-0.6, 2.4], [5, 2.9], [11, 2.2], [17, 2.7], [22, 2.2], [26, 2.6]], C.snow, {}); p.ridge([[-0.6, 1.2], [8, 1.6], [16, 1.0], [26, 1.4]], C.snow2, { sh: 0.16 });
  for (const [x, top] of [[3.3, 9.5], [22.0, 8.4]]) p.rect(x - 0.06, 2.2, 0.12, top - 2.2, '#C9A45C', { rim: 0, sh: 0.18, jit: 0.004 });
  const sx = 11.6; p.rect(sx - 0.09, 2.3, 0.18, 6.0, '#7A5B40', { rim: 0, sh: 0.2, jit: 0.004 });
  for (const [y, dir, col, w] of [[7.4, 1, C.yellow, 2.3], [6.5, -1, '#FBF7EC', 2.0], [5.6, 1, C.hut2, 1.8], [4.7, -1, C.green, 2.1]]) p.poly(dir > 0 ? [[sx - 0.3, y], [sx + w - 0.4, y], [sx + w, y + 0.3], [sx + w - 0.4, y + 0.6], [sx - 0.3, y + 0.6]] : [[sx + 0.3, y], [sx - w + 0.4, y], [sx - w, y + 0.3], [sx - w + 0.4, y + 0.6], [sx + 0.3, y + 0.6]], col, { rim: 0.02, sh: 0.2, jit: 0.006 });
  const ax = 24.3; p.line(ax, 2.4, ax, 6.6, 0.07, C.steel, { sh: 0.12 }); p.line(ax - 0.7, 6.6, ax + 0.7, 6.6, 0.05, C.steel, { sh: 0.08 }); for (const cx of [ax - 0.7, ax + 0.7]) p.poly(ellPts(cx, 6.6, 0.22, 0.22, 9, 0, Math.PI), C.hut, { rim: 0.012, sh: 0.12, jit: 0.004 });
  E.rock(p, 16.6, 2.0, 1.6, 0.8, C.snow3);
};
ART.vo_people = (p, C) => {                   // three researchers on a snow bank; one lets a weather balloon go (the balloon is a moving part)
  const wy = 2.6;
  parka(p, 5.8, wy, 4.4, C.hut, { arm: 'up' });
  parka(p, 8.6, wy, 4.1, C.hut2, { flip: 1 });
  p.line(9.3, wy + 2.0, 11.2, wy + 0.5, 0.045, '#5a4636', { sh: 0.06 }); p.line(10.9, wy + 0.3, 13.6, wy + 0.3, 0.1, '#7A5B40', { sh: 0.12 }); p.rect(11.3, wy + 0.36, 1.0, 0.75, '#C9A45C', { rim: 0.02, sh: 0.2, jit: 0.008 }); p.rect(12.4, wy + 0.36, 0.9, 0.55, '#2F6FD0', { rim: 0.02, sh: 0.2, jit: 0.008 });
  parka(p, 19.6, wy, 4.3, '#2F6FD0', { arm: 'up', flip: 1 });
  p.rect(-0.6, -0.6, 26.6, wy + 0.6, C.snow, { rim: 0.04, sh: 0.32, jit: 0.02 });
  p.ridge([[-0.6, 1.5], [5, 1.9], [11, 1.2], [17, 1.8], [22, 1.2], [26, 1.6]], C.snow2, { sh: 0.15 });
  for (let i = 0; i < 7; i++) p.poly(blobPts(p.rnd(1, 24.5), p.rnd(0.3, 1.0), p.rnd(0.5, 1.0), 0.16, p.r, 0.2, 8), lighten(C.ice, 0.5), { rim: 0, sh: 0, grad: 0, jit: 0.01 });
};
ART.vo_front = (p, C) => {                    // wind-carved snow, blocks of blue ice, and a thermometer with almost nothing left in it
  const S = { rim: 0.03, sh: 0.24, jit: 0.02 };
  for (const [x, w, h] of [[21.0, 2.6, 2.4], [23.4, 2.4, 3.6], [19.2, 1.6, 1.4]]) { p.poly([[x, -0.2], [x + w, -0.2], [x + w - 0.2, h], [x + 0.25, h - 0.3]], C.ice, S); p.poly([[x + 0.3, h * 0.3], [x + w * 0.5, h * 0.5], [x + w * 0.45, h - 0.4], [x + 0.4, h - 0.6]], lighten(C.ice, 0.4), { rim: 0.015, sh: 0.08, jit: 0.02 }); snowTop(p, x + 0.2, h - 0.12, w - 0.4, 0.26); }
  const tx = 5.2;                              // the thermometer on its post
  p.rect(tx - 0.12, 0, 0.24, 3.0, '#7A5B40', { rim: 0, sh: 0.2, jit: 0.004 });
  p.arch(tx - 0.75, 2.2, 1.5, 4.0, '#FBF7EC', { rim: 0.035, sh: 0.26, jit: 0.006 });
  for (let i = 0; i <= 8; i++) { p.rect(tx - 0.58, 3.5 + i * 0.26, i % 4 ? 0.2 : 0.3, 0.05, '#3a2a24', { rim: 0, sh: 0, jit: 0, grad: 0 }); p.rect(tx + (i % 4 ? 0.38 : 0.28), 3.5 + i * 0.26, i % 4 ? 0.2 : 0.3, 0.05, '#3a2a24', { rim: 0, sh: 0, jit: 0, grad: 0 }); }
  p.arch(tx - 0.19, 3.1, 0.38, 2.75, '#F4FBFF', { rim: 0.015, sh: 0.12, jit: 0.004, rimCol: '#B9C6CC' }); p.rect(tx - 0.1, 3.1, 0.2, 0.42, '#2F6FD0', { rim: 0, sh: 0, jit: 0.004, grad: 0 });
  p.circ(tx, 2.92, 0.42, '#F4FBFF', { rim: 0.02, sh: 0.16, n: 16, rimCol: '#B9C6CC' }); p.circ(tx, 2.92, 0.3, '#2F6FD0', { rim: 0.01, sh: 0, n: 14 });
  snowTop(p, tx - 0.7, 6.05, 1.4, 0.3); for (let i = 0; i < 3; i++) p.poly([[tx - 0.7 + i * 0.5, 2.25], [tx - 0.45 + i * 0.5, 2.25], [tx - 0.58 + i * 0.5, 1.6 - (i % 2) * 0.25]], '#EAF6FD', { rim: 0.01, sh: 0.1, jit: 0.004 });
  for (const [x0, w, h] of [[-0.6, 6.4, 2.0], [6.4, 5.0, 1.1], [15.0, 5.6, 1.2]]) { p.poly(curve([[x0, -0.3], [x0 + w * 0.2, h * 0.7], [x0 + w * 0.55, h], [x0 + w * 0.8, h * 0.5], [x0 + w, -0.3]], 4), C.snow, { rim: 0.035, sh: 0.26, jit: 0.02 }); p.poly(curve([[x0 + w * 0.55, h], [x0 + w * 0.8, h * 0.5], [x0 + w, -0.3], [x0 + w * 0.62, -0.3], [x0 + w * 0.6, h * 0.5]], 3), C.snow2, { rim: 0, sh: 0, jit: 0.01, grad: 0 }); }
  p.ridge([[-0.6, 0.8], [5, 1.1], [11, 0.6], [17, 0.9], [22, 0.6], [26, 0.9]], lighten(C.snow, 0.5), { sh: 0.22 });
};

// ---- moving parts ----
ART.m_aurora = (p, C, M) => { const w = p.w, h = p.h; ribbon(p, [[0.2, h - 1.8], [w * 0.2, h - 0.5], [w * 0.4, h - 1.2], [w * 0.6, h - 0.3], [w * 0.8, h - 1.1], [w - 0.2, h - 0.5]], h * 0.5, M.col ?? C.aurora, C.aurora3, C.aurora2); };
ART.m_snowcat = (p, C, M) => {                // a tracked snow vehicle
  const S = { rim: 0.03, sh: 0.24, jit: 0.008 }, col = M.col ?? C.hut2 ?? '#EE7B30';
  p.poly([[0.3, 0.1], [4.9, 0.1], [5.1, 0.55], [4.6, 1.05], [0.6, 1.05], [0.1, 0.55]], '#2B2F45', S); for (let i = 0; i < 5; i++) p.circ(0.75 + i * 0.93, 0.56, 0.27, '#8A93A8', { rim: 0.012, sh: 0, n: 10 });
  p.rect(0.5, 1.05, 4.3, 0.7, col, S); p.poly([[1.5, 1.75], [4.5, 1.75], [4.15, 2.85], [1.8, 2.85]], col, S);
  p.poly([[3.0, 1.95], [4.2, 1.95], [3.95, 2.65], [3.0, 2.65]], C.window ?? '#FFE08A', { rim: 0.012, sh: 0, jit: 0.004, grad: 0 }); p.poly([[1.95, 1.95], [2.8, 1.95], [2.8, 2.65], [2.1, 2.65]], C.window ?? '#FFE08A', { rim: 0.012, sh: 0, jit: 0.004, grad: 0 });
  p.rect(0.6, 1.75, 0.8, 0.5, '#C9A45C', { rim: 0.015, sh: 0.16, jit: 0.006 }); p.circ(2.3, 3.0, 0.14, '#FFD23F', { rim: 0, sh: 0.1, n: 8, grad: 0 }); p.rect(1.8, 2.82, 2.35, 0.1, '#2B2F45', { rim: 0, sh: 0.08, jit: 0.004, grad: 0 });
};
ART.m_balloon = (p, C, M) => {                // a weather balloon on its line, a small instrument box under it
  const w = p.w, h = p.h, cx = w / 2, r = w / 2 - 0.2, cy = h - r - 0.15;
  p.line(cx, 0, cx, cy - r, 0.035, WIRE, { sh: 0.08 });
  p.rect(cx - 0.22, (cy - r) * 0.55, 0.44, 0.5, '#FBF7EC', { rim: 0.015, sh: 0.18, jit: 0.004 }); p.rect(cx - 0.22, (cy - r) * 0.55, 0.44, 0.14, C.hut ?? '#D9482F', { rim: 0, sh: 0, jit: 0, grad: 0 });
  p.poly(curve([[cx - 0.16, cy - r - 0.25], [cx - r * 0.8, cy - r * 0.55], [cx - r, cy + r * 0.1], [cx - r * 0.6, cy + r * 0.85], [cx, cy + r], [cx + r * 0.6, cy + r * 0.85], [cx + r, cy + r * 0.1], [cx + r * 0.8, cy - r * 0.55], [cx + 0.16, cy - r - 0.25]], 4), M.col ?? '#FBFDFF', { rim: 0.035, sh: 0.26, jit: 0.006 });
  p.poly(ellPts(cx - r * 0.35, cy + r * 0.35, r * 0.28, r * 0.36, 10), '#E3EDF6', { rim: 0, sh: 0.06, jit: 0.006 });
};
