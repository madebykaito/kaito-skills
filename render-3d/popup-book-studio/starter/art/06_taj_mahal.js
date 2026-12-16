// 06_taj_mahal.js : the paper layers of spread 6, the Taj Mahal, from the sky card at the back to the front layer.
// Every ART.<name>(p, C, L) draws ONE layer on its own sheet: p = the Paper, C = the spread's colours from book.json, L = the layer's entry.
import { E, curve, rectPts, ellPts, archPts, blobPts, cloudPts, leafPts, mix, lighten, darken } from 'paper';
import { ART, skyCard, band, along, crestY, stripAlong, wall, tower, facets, tinyFolk, stepPts } from 'artkit';

const DARK = '#3d2a20';

function chhatri(p, x, y, r, C, o = {}) { const S = { rim: 0.02, sh: 0.2, jit: 0.006 }; for (const dx of [-0.8, -0.28, 0.28, 0.8]) p.rect(x + dx * r - 0.07 * r, y, 0.14 * r, r * 1.0, C.marble2, { rim: 0, sh: 0.1, jit: 0 }); p.rect(x - r * 1.12, y + r * 0.95, r * 2.24, r * 0.2, C.marble, S); p.poly(curve([[x - r * 0.9, y + r * 1.15], [x - r * 0.95, y + r * 1.6], [x - r * 0.5, y + r * 2.1], [x, y + r * 2.3], [x + r * 0.5, y + r * 2.1], [x + r * 0.95, y + r * 1.6], [x + r * 0.9, y + r * 1.15]], 3), C.marble, S); p.rect(x - 0.04, y + r * 2.25, 0.08, r * 0.6, C.gold, { rim: 0, sh: 0.1, jit: 0 }); }
function minaret(p, x, y, h, w, C) {
  const S = { rim: 0.03, sh: 0.26, jit: 0.006 }, sh = h * 0.86;
  p.poly([[x - w / 2, y], [x + w / 2, y], [x + w * 0.4, y + sh], [x - w * 0.4, y + sh]], C.marble, S); p.poly([[x + w * 0.16, y], [x + w / 2, y], [x + w * 0.4, y + sh], [x + w * 0.12, y + sh]], C.marble2, { rim: 0, sh: 0, jit: 0, grad: 0 });
  for (let yy = y + 0.5; yy < y + sh; yy += 0.62) p.rect(x - w * 0.45, yy, w * 0.9, 0.035, C.marble3, { rim: 0, sh: 0, jit: 0, grad: 0 });
  for (const f of [0.3, 0.6, 0.86]) { p.rect(x - w * 0.78, y + h * f, w * 1.56, h * 0.022, C.marble, S); p.rect(x - w * 0.6, y + h * f - h * 0.018, w * 1.2, h * 0.018, C.marble3, { rim: 0, sh: 0.1, jit: 0 }); }
  chhatri(p, x, y + h * 0.882, w * 0.62, C);
}
ART.tj_sky = (p, C) => { // dawn: the sun is low, behind the minarets
  skyCard(p, C.sky3); band(p, 22.4, 0.5, mix(C.sky3, C.sky, 0.6)); band(p, 17.4, 0.5, C.sky); band(p, 11.6, 0.5, mix(C.sky, C.sky2, 0.6)); band(p, 6.4, 0.4, C.sky2); p.x.translate((p.w - 25.4) / 2, 0);
  E.cloud(p, 5.6, 25.8, 3.8, 1.2, '#FFF6EE', { sh: 0.16, two: '#F8DDD6' }); E.cloud(p, 13.4, 27.2, 2.6, 0.8, '#FFF6EE', { sh: 0.16 }); E.cloud(p, 21.6, 20.4, 3.0, 0.9, '#FFF6EE', { sh: 0.16 }); E.cloud(p, 3.2, 15.6, 2.6, 0.8, '#FFF1E6', { sh: 0.14 });
};
ART.tj_far = (p, C) => {
  const col = C.farTree, S = { rim: 0.025, sh: 0.2, jit: 0.008 };
  for (const [x, f] of [[3.0, 1], [22.4, -1]]) { p.rect(x - 1.5, 2.0, 3.0, 2.4, C.farRed, S); p.arch(x - 0.45, 2.0, 0.9, 1.5, darken(C.farRed, 0.25), { k: 1.25, rim: 0.012, sh: 0, grad: 0 }); p.poly(ellPts(x, 4.4, 0.9, 1.1, 10, 0, Math.PI), '#F4ECE6', S); for (const dx of [-1.2, 1.2]) p.poly(ellPts(x + dx, 4.4, 0.42, 0.5, 8, 0, Math.PI), '#F4ECE6', S); }
  p.ridge([[-0.6, 3.6], [2, 4.4], [4.5, 3.4], [7, 4.2], [9.5, 3.5], [12.7, 4.0], [16, 3.4], [18.5, 4.3], [21, 3.5], [23.5, 4.4], [26, 3.6]], col, { seg: 5 });
  for (let i = 0; i < 16; i++) p.poly(blobPts(p.rnd(0, 25.4), p.rnd(2.2, 3.6), p.rnd(0.7, 1.2), p.rnd(0.5, 0.8), p.r), p.pick([col, lighten(col, 0.12), darken(col, 0.08)]), { rim: 0.02, sh: 0.15 });
  band(p, 1.5, 0.15, C.river, { sh: 0.15, n: 9 });
};
ART.tj_dome = (p, C) => {
  const cx = p.w / 2, S = { rim: 0.035, sh: 0.28, jit: 0.006 };
  minaret(p, 0.9, 0, 13.4, 0.66, C); minaret(p, p.w - 0.9, 0, 13.4, 0.66, C);
  p.rect(cx - 6.0, -0.6, 12.0, 10.4, C.marble3, S);
  chhatri(p, cx - 4.4, 9.7, 1.05, C); chhatri(p, cx + 4.4, 9.7, 1.05, C);
  p.rect(cx - 2.2, 9.7, 4.4, 1.9, C.marble, S); for (let i = 0; i < 7; i++) p.arch(cx - 2.0 + i * 0.6, 10.0, 0.4, 1.0, C.arch, { k: 1.25, rim: 0, sh: 0, grad: 0 });
  p.poly(curve([[cx - 2.1, 11.6], [cx - 2.95, 12.6], [cx - 3.2, 14.0], [cx - 2.6, 15.6], [cx - 1.2, 17.0], [cx, 17.9], [cx + 1.2, 17.0], [cx + 2.6, 15.6], [cx + 3.2, 14.0], [cx + 2.95, 12.6], [cx + 2.1, 11.6]], 5), C.marble, { ...S, grad: 0.12 });
  p.poly(curve([[cx + 1.0, 17.1], [cx + 2.6, 15.6], [cx + 3.2, 14.0], [cx + 2.95, 12.6], [cx + 2.1, 11.7], [cx + 2.0, 13.2], [cx + 1.8, 15.2]], 4), C.marble2, { rim: 0, sh: 0, jit: 0.006, grad: 0 });
  p.ell(cx, 17.9, 0.56, 0.24, C.marble2, { rim: 0.015, sh: 0.15 }); p.rect(cx - 0.06, 18.0, 0.12, 1.15, C.gold, { rim: 0, sh: 0.12, jit: 0 }); p.circ(cx, 18.45, 0.17, C.gold, { rim: 0.01, sh: 0.1, n: 8 }); p.circ(cx, 18.82, 0.11, C.gold, { rim: 0, sh: 0.1, n: 7 });
};
ART.tj_body = (p, C) => {
  const cx = p.w / 2, S = { rim: 0.035, sh: 0.28, jit: 0.006 }, A = { k: 1.28, rim: 0.02, sh: 0, grad: 0.05 };
  p.rect(cx - 6.6, -0.6, 13.2, 10.5, C.marble, S); p.rect(cx - 6.6, 9.55, 13.2, 0.36, C.marble2, { rim: 0.01, sh: 0.1, jit: 0.004 });
  for (const s of [-1, 1]) {
    p.poly([[cx + s * 6.6, -0.6], [cx + s * 5.7, -0.6], [cx + s * 5.7, 9.9], [cx + s * 6.6, 9.9]], C.marble2, { rim: 0.02, sh: 0.16, jit: 0.006 });
    for (const y of [2.9, 6.3]) { p.arch(cx + s * 4.3 - 0.95, y, 1.9, 2.9, C.arch, A); p.arch(cx + s * 4.3 - 0.5, y, 1.0, 1.5, C.archD, { ...A, k: 1.25 }); p.arch(cx + s * 6.15 - 0.27, y + 0.2, 0.54, 2.2, C.arch, A); }
    p.rect(cx + s * 6.6 - 0.11, 9.9, 0.22, 1.0, C.marble, { rim: 0.01, sh: 0.15, jit: 0 }); p.circ(cx + s * 6.6, 11.0, 0.17, C.marble, { rim: 0.01, sh: 0.1, n: 7 });
  }
  p.rect(cx - 2.75, -0.6, 5.5, 11.5, lighten(C.marble, 0.5), S); p.rect(cx - 2.75, 10.55, 5.5, 0.36, C.marble2, { rim: 0.01, sh: 0.1, jit: 0.004 });
  p.arch(cx - 1.9, 2.4, 3.8, 7.2, C.arch, A); p.arch(cx - 1.55, 2.4, 3.1, 6.5, mix(C.arch, C.archD, 0.45), { ...A, sh: 0.2 }); p.arch(cx - 0.62, 2.4, 1.24, 2.7, C.archD, { ...A, k: 1.25 }); p.arch(cx - 0.5, 5.5, 1.0, 1.5, C.archD, { ...A, k: 1.25 });
  for (let i = 0; i < 5; i++) p.rect(cx - 0.5 + i * 0.22, 5.55, 0.035, 1.1, C.arch, { rim: 0, sh: 0, jit: 0, grad: 0 });
  for (const s of [-1, 1]) { p.rect(cx + s * 2.75 - 0.12, 10.9, 0.24, 1.2, C.marble, { rim: 0.01, sh: 0.15, jit: 0 }); p.circ(cx + s * 2.75, 12.2, 0.19, C.marble, { rim: 0.01, sh: 0.1, n: 7 }); }
  p.rect(cx - 2.4, 9.75, 4.8, 0.07, C.gold, { rim: 0, sh: 0, jit: 0, grad: 0 });
};
ART.tj_minarets = (p, C) => { minaret(p, 3.7, 2.2, 13.6, 1.02, C); minaret(p, 21.7, 2.2, 13.6, 1.02, C); p.rect(2.7, -0.6, 2.0, 2.9, C.marble2, { rim: 0.03, sh: 0.2 }); p.rect(20.7, -0.6, 2.0, 2.9, C.marble2, { rim: 0.03, sh: 0.2 }); };
ART.tj_plinth = (p, C) => {
  p.rect(0.2, -0.6, 25.0, 1.35, C.red, { rim: 0.03, sh: 0.25 }); p.rect(0.8, 0.75, 23.8, 2.3, C.marble, { rim: 0.035, sh: 0.3 }); p.rect(0.7, 2.8, 24.0, 0.3, lighten(C.marble, 0.5), { rim: 0.02, sh: 0.2, jit: 0.006 });
  for (let i = 0; i < 20; i++) { const x = 1.3 + i * 1.165; if (Math.abs(x + 0.45 - 12.7) > 1.7) p.arch(x, 1.05, 0.9, 1.35, C.arch, { k: 1.25, rim: 0.012, sh: 0, grad: 0 }); }
  for (let i = 0; i < 5; i++) p.rect(11.1 - i * 0.16, 0.75 + (4 - i) * 0.46 - 0.46, 3.2 + i * 0.32, 0.46, i % 2 ? C.marble : C.marble2, { rim: 0.015, sh: 0.15, jit: 0.004 });
};
ART.tj_garden = (p, C) => {
  for (const [x0, x1] of [[-0.6, 10.5], [14.9, 26]]) { p.poly([[x0, -0.6], [x1, -0.6], [x1, 1.3], [(x0 + x1) / 2, 1.55], [x0, 1.35]], C.cypress2, { rim: 0.03, jit: 0.03 }); p.poly([[x0, -0.6], [x1, -0.6], [x1, 0.6], [x0, 0.7]], C.lawn, { rim: 0.02, sh: 0.2, jit: 0.02 }); }
  for (const x of [1.8, 5.0, 8.2, 17.2, 20.4, 23.6]) E.tree(p, x, 1.2, 3.0, C.cypress2, { col2: C.lawn, wide: 0.34 });
  for (let i = 0; i < 14; i++) E.flower(p, p.rnd(0, 10) + (i % 2 ? 15.4 : 0), p.rnd(0.9, 1.4), 0.13, p.pick([C.magenta, C.orange, '#fff']), { n: 4 });
  p.rect(10.3, 0.2, 4.8, 0.42, C.marble, { rim: 0.02, sh: 0.2 }); for (let i = 0; i < 5; i++) { const x = 10.9 + i * 0.9; p.poly([[x - 0.07, 0.6], [x + 0.07, 0.6], [x + 0.2, 1.55], [x, 1.8], [x - 0.2, 1.55]], '#F4FBFA', { rim: 0.01, sh: 0.12, jit: 0.01 }); }
};
ART.tj_cyp1 = (p, C) => {
  for (const [x0, x1] of [[-0.6, 10.2], [15.2, 26]]) p.poly([[x0, -0.6], [x1, -0.6], [x1, 1.2], [(x0 + x1) / 2, 1.5], [x0, 1.3]], C.lawn, { rim: 0.03, jit: 0.03 });
  E.cypress(p, 6.2, 0.9, 8.6, C.cypress, { col2: C.cypress2 }); E.cypress(p, 8.6, 0.9, 6.4, C.cypress, { col2: C.cypress2 }); E.cypress(p, 16.8, 0.9, 6.4, C.cypress, { col2: C.cypress2 }); E.cypress(p, 19.2, 0.9, 8.6, C.cypress, { col2: C.cypress2 });
  p.rect(9.9, -0.6, 0.5, 1.5, C.marble2, { rim: 0.02, sh: 0.2 }); p.rect(15.0, -0.6, 0.5, 1.5, C.marble2, { rim: 0.02, sh: 0.2 });
  for (let i = 0; i < 10; i++) E.flower(p, (i % 2 ? 16 : 0.6) + p.rnd(0, 8.6), p.rnd(0.3, 1.0), 0.15, p.pick([C.magenta, C.orange, '#FFE08A']), { n: 4 });
};
ART.tj_cyp2 = (p, C) => {
  for (const [x0, x1] of [[-0.6, 9.4], [16.0, 26]]) { p.poly([[x0, -0.6], [x1, -0.6], [x1, 2.2], [(x0 + x1) / 2, 2.5], [x0, 2.3]], C.lawn, { rim: 0.03, jit: 0.03 }); p.poly([[x0, -0.6], [x1, -0.6], [x1, 1.0], [x0, 1.2]], darken(C.lawn, 0.1), { rim: 0.02, sh: 0.15, jit: 0.02 }); }
  E.cypress(p, 3.3, 1.9, 10.2, C.cypress, { col2: C.cypress2 }); E.cypress(p, 22.1, 1.9, 10.2, C.cypress, { col2: C.cypress2 });
  p.rect(9.1, -0.6, 0.6, 2.6, C.marble2, { rim: 0.02, sh: 0.2 }); p.rect(15.7, -0.6, 0.6, 2.6, C.marble2, { rim: 0.02, sh: 0.2 });
  E.person(p, 6.2, 2.3, 4.5, { top: C.magenta, long: 1, sash: C.gold, hat: 'scarf', hatCol: C.magenta, skin: '#B97D56' }); E.person(p, 7.9, 2.3, 2.9, { top: C.orange, bot: '#3B5B7A', skin: '#B97D56' });
  E.person(p, 17.8, 2.3, 4.6, { top: '#F7F1E1', bot: '#F7F1E1', hat: 'turban', hatCol: C.orange, skin: '#B97D56', flip: 1 }); E.person(p, 19.8, 2.3, 4.3, { top: '#2E8C8A', bot: '#4A3E36', arm: 'cam', flip: 1, skin: '#D9A074' });
};
ART.tj_front = (p, C) => {
  E.bush(p, 2.8, 0, 7.0, 4.0, C.cypress2, { two: C.lawn, n: 6 }); for (let i = 0; i < 16; i++) E.flower(p, p.rnd(0.2, 5.8), p.rnd(0.5, 3.0), 0.3, p.pick([C.orange, '#F6C445', C.orange]), { n: 6, c2: '#8A4B1F' });
  E.bush(p, 23.6, 0, 4.6, 3.2, C.cypress2, { two: C.lawn }); for (let i = 0; i < 8; i++) E.flower(p, p.rnd(21.8, 25.2), p.rnd(0.5, 2.4), 0.28, p.pick([C.magenta, '#F29BB2']), { n: 5 });
  p.ridge([[6, 0.9], [9, 1.1], [13, 0.8], [17, 1.1], [20.6, 0.9]], C.cypress, { sh: 0.2 }); for (let i = 0; i < 9; i++) E.flower(p, 6.8 + i * 1.6, 0.75, 0.16, i % 2 ? '#fff' : C.gold, { n: 4 });
};

// The ground of this spread is its own art (book.json: "ground": {"art": "tj_ground", ...}): a long pool and stone paths on the lawn.
// G = { SW, PD, OX, Z }: the open spread is SW x PD cm, the stage starts at x = OX, Z(z) turns a layer depth into a y on the ground sheet.
ART.tj_ground = (p, g, { SW, PD, OX, Z }) => {
  p.rect(OX + 9.2, Z(27), 7.6, 18, g.stone, { sh: 0.15, rim: 0.03 }); p.rect(OX + 10.3, Z(26.2), 5.4, 16.4, g.water, { sh: 0.2, rim: 0.04 });
  for (let i = 0; i < 26; i++) p.rect(OX + p.rnd(10.6, 14.4), p.rnd(Z(25.8), Z(10.6)), p.rnd(0.5, 1.0), 0.09, g.water2, { rim: 0, sh: 0, jit: 0.004, grad: 0 });
  for (let i = 0; i < 76; i++) E.grass(p, p.rnd(0, SW - 1), p.rnd(0, PD), p.rnd(0.5, 1.0), p.rnd(0.3, 0.5), darken(g.base, 0.13), { sh: 0.06, rim: 0, n: 3 });
  for (const x of [1.2, 4.6, 20.6, 24]) p.rect(OX + x, -1, 0.9, PD + 2, g.stone, { sh: 0.1, rim: 0.02, jit: 0.01 });
};
