// 01_great_wall.js : the paper layers of spread 1, the Great Wall of China, from the sky card at the back to the front layer.
// Every ART.<name>(p, C, L) draws ONE layer on its own sheet: p = the Paper, C = the spread's colours from book.json, L = the layer's entry.
import { E, curve, rectPts, ellPts, archPts, blobPts, cloudPts, leafPts, mix, lighten, darken } from 'paper';
import { ART, skyCard, band, along, crestY, stripAlong, wall, tower, facets, tinyFolk, stepPts } from 'artkit';

const DARK = '#3d2a20';

ART.gw_sky = (p, C) => {
  skyCard(p, C.sky); band(p, 19.5, 0.5, C.sky2); band(p, 14.6, 0.5, C.peach); band(p, 10.2, 0.4, lighten(C.peach, 0.4));
  p.x.translate((p.w - 25.4) / 2, 0);
  p.ridge([[-3, 9.8], [0, 9.4], [3, 12.4], [6, 10.8], [9.5, 13.8], [13, 11.3], [16.5, 13], [20, 11], [23, 12.8], [26, 11.2], [29, 10.4]], C.mist, { sh: 0.2 });
  E.cloud(p, 3.6, 26.4, 3.4, 1.3, '#FFF9EC', { sh: 0.2 }); E.cloud(p, 22.4, 17.6, 3.0, 1.1, '#FFF9EC', { sh: 0.2 }); E.cloud(p, 10.2, 16.6, 2.4, 0.9, '#FFF4E0', { sh: 0.18 });
};
ART.gw_far = (p, C) => {
  const ctrl = [[-0.6, 9], [2.5, 12], [5.5, 10.4], [9, 14.2], [12.5, 11], [16, 12.8], [19.5, 10.2], [23, 13.6], [26, 11.5]], c = curve(ctrl, 8);
  p.ridge(c, C.hillFar, { raw: true });
  facets(p, [[[7.2, 11.6], [9, 14.1], [10.2, 12.4], [9.2, 10.2]], [[21.4, 11.6], [23, 13.5], [24.4, 12.2], [23, 10.4]], [[1.2, 10.4], [2.5, 11.9], [3.8, 10.8], [2.6, 9.2]]], lighten(C.hillFar, 0.2));
  p.ridge([[-0.6, 6.2], [4, 8], [8.5, 6.4], [13, 8.4], [18, 6.6], [22, 8.2], [26, 6.8]], darken(C.hillFar, 0.1), { sh: 0.2 });
  wall(p, c.map(q => [q[0], q[1] - 0.04]), 0.34, C.stoneL, { mw: 0.12, mh: 0.1 });
  for (const tx of [2.5, 9, 16, 23]) tower(p, tx, crestY(c, tx) - 0.3, 0.8, 1.15, C.stoneL, { win: 1, bricks: 0, merlons: 3 });
};
ART.gw_mid = (p, C) => {
  const c = curve([[-0.6, 7.5], [3.5, 9.8], [7.5, 12.6], [11.5, 9.6], [15.5, 8.2], [20, 10.4], [26, 12.2]], 8);
  p.ridge(c, C.hill1, { raw: true });
  facets(p, [[[5.2, 10.4], [7.5, 12.4], [8.8, 10.6], [7.4, 8.6]], [[18.4, 8.8], [20.2, 10.2], [22.4, 9.4], [20.4, 7.4]]], lighten(C.hill1, 0.16));
  p.ridge([[-0.6, 4.4], [5, 6.6], [10, 5.2], [16, 4.4], [21, 6.2], [26, 5.2]], C.hill2, { sh: 0.22 });
  wall(p, c.map(q => [q[0], q[1] - 0.05]), 0.6, C.stone, { mw: 0.2, mh: 0.17 });
  tower(p, 7.5, 12.1, 1.5, 1.9, C.stone, { win: 2, bricks: 3 }); tower(p, 20.6, 10.2, 1.3, 1.7, C.stone, { win: 2, bricks: 3 });
  for (const [x, y, h, c2] of [[2.2, 5.2, 1.5, C.orange], [12.6, 5.0, 1.3, C.red], [17.4, 4.4, 1.6, C.hill3], [23.6, 5.8, 1.4, C.orange]]) E.tree(p, x, y, h, c2);
};
ART.gw_ridge = (p, C) => {
  const c = curve([[-0.6, 10.4], [3, 9], [7, 6.2], [12, 5.2], [17, 7], [21.5, 10.2], [26, 11.4]], 8);
  p.ridge(c, C.hill2, { raw: true });
  facets(p, [[[0, 8.6], [2.6, 8.8], [5.2, 6.8], [2.4, 6.4]], [[18.6, 7.6], [21.4, 9.9], [23.6, 9.6], [21, 7.2]]], lighten(C.hill2, 0.14));
  wall(p, c.map(q => [q[0], q[1] - 0.05]), 0.8, C.stone, { mw: 0.26, mh: 0.22 });
  tower(p, 22.4, 10.1, 1.9, 2.3, C.stone, { win: 2, bricks: 4 });
  for (const [x, y, h, c2] of [[1.6, 5.2, 2.0, C.red], [4.2, 4.2, 1.7, C.orange], [8.4, 2.8, 1.6, C.hill3], [15.4, 3.4, 1.8, C.orange], [18.8, 4.8, 2.1, C.red], [24.6, 6.4, 1.7, C.hill3]]) E.tree(p, x, y, h, c2);
};
ART.gw_tower = (p, C) => {
  const c = curve([[-0.6, 6.0], [3, 8.2], [6.5, 10.4], [9.6, 11.4], [12.8, 10.2], [16.5, 7.4], [20.5, 5.6], [26, 4.6]], 8);
  p.ridge(c.map(q => [q[0], q[1] - 0.5]), mix(C.hill1, C.hill2, 0.5), { raw: true });
  facets(p, [[[3.6, 6.6], [6.4, 8.8], [8.6, 8.4], [6, 5.6]], [[13.6, 8.0], [16.4, 6.4], [18.2, 4.6], [14.6, 5.2]]], lighten(C.hill1, 0.14));
  wall(p, c, 1.3, C.stone, { mw: 0.44, mh: 0.38 });
  tower(p, 9.6, 10.9, 4.5, 6.2, C.stone, { win: 3, door: 1, bricks: 12 });
  for (const [x, y, h, c2] of [[1.4, 3.2, 2.4, C.orange], [4.4, 3.6, 2.0, C.red], [14.8, 3.0, 2.2, C.red], [18.4, 2.0, 2.0, C.orange], [22.8, 1.2, 2.3, C.hill3]]) E.tree(p, x, y, h, c2);
};
ART.gw_ramp = (p, C) => {
  p.ridge([[-0.6, 5.2], [4, 6.2], [8.5, 8.2], [11.6, 8.7], [15, 7.4], [19, 5.4], [26, 3.4]], C.hill3, {});
  facets(p, [[[1, 4.4], [4.2, 5.8], [7.4, 6.6], [5, 3.6]]], lighten(C.hill3, 0.13));
  const c = curve([[11.2, 9.9], [14, 9.3], [17.5, 7.7], [21, 5.8], [26.4, 4.0]], 8);
  wall(p, c, 1.9, C.stoneL, { mw: 0.62, mh: 0.56, shade: C.stoneD });
  for (let i = 0; i < 9; i++) { const x = 12.4 + i * 1.5, y = crestY(c, x) - 0.75; p.rect(x, y, 0.5, 0.06, C.stoneD, { rim: 0, sh: 0, jit: 0, grad: 0 }); p.rect(x + 0.7, y - 0.42, 0.5, 0.06, C.stoneD, { rim: 0, sh: 0, jit: 0, grad: 0 }); }
  p.arch(17.9, crestY(c, 18.3) - 1.75, 0.8, 1.15, '#5a3d2b', { rim: 0.02, sh: 0 });
  for (const [x, y, h, c2] of [[1.6, 4.6, 3.0, C.red], [4.6, 5.4, 2.6, C.orange], [7.4, 6.6, 2.2, C.red], [9.4, 3.2, 2.0, C.hill2]]) E.tree(p, x, y, h, c2, { wide: 0.32 });
  E.pine(p, 23.6, 0.2, 3.4, C.dark); E.pine(p, 21.4, 0.4, 2.6, C.hill2);
};
ART.gw_trees = (p, C) => {
  p.ridge([[-0.6, 6.2], [3.5, 5.4], [8, 3.3], [13, 2.5], [18, 3.1], [22.5, 5.2], [26, 6.4]], C.dark, {});
  facets(p, [[[0.4, 4.6], [4, 4.8], [7.6, 3.0], [3, 2.4]], [[17.6, 2.6], [22, 4.6], [25, 4.2], [21, 1.8]]], lighten(C.dark, 0.1));
  E.pine(p, 0.9, 5.0, 4.2, C.hill3); E.tree(p, 3.1, 5.0, 4.4, C.red, { col2: C.orange }); E.tree(p, 5.9, 4.0, 3.4, C.orange, { col2: '#F6B94A' });
  E.tree(p, 21.4, 4.6, 3.6, C.orange, { col2: '#F6B94A' }); E.tree(p, 23.4, 5.2, 4.2, C.red, { col2: C.orange }); E.pine(p, 25.0, 5.4, 3.8, C.hill3);
  for (const [x, w] of [[9.4, 1.6], [12.6, 2.2], [15.8, 1.5]]) E.bush(p, x, 2.2, w, 1.0, C.hill2, { two: C.hill1 });
};
ART.gw_frontwall = (p, C) => {
  const wy = 2.6;
  for (let x = -0.4; x < 26; x += 1.75) p.rect(x, wy - 0.1, 0.95, 1.15, C.stoneD, { rim: 0.03, sh: 0.2 });
  p.rect(23.1, wy, 0.16, 4.8, '#6B4A33', { rim: 0, sh: 0.2 });
  E.person(p, 7.2, wy, 4.5, { top: C.red, pack: '#3F7A5A', hat: 'brim', arm: 'up', bot: '#4A3E36' });
  E.person(p, 9.5, wy, 3.0, { top: '#F4C542', bot: '#3B5B7A' });
  E.person(p, 16.6, wy, 4.3, { top: '#2E8C8A', arm: 'cam', flip: 1, hair: '#2a1d16' });
  E.person(p, 19.2, wy, 4.5, { top: C.orange, hat: 'cap', hatCol: '#F7F1E1', pack: '#5B6FA8', flip: 1 });
  p.rect(-0.6, -0.6, 26.6, wy + 0.6, C.stone, { rim: 0.04, sh: 0.32, jit: 0.01 });
  p.rect(-0.6, wy - 0.36, 26.6, 0.36, C.stoneL, { rim: 0.03, sh: 0.2, jit: 0.008 });
  for (let r = 0; r < 4; r++) for (let x = (r % 2) * 0.9 - 0.4; x < 26; x += 1.8) p.rect(x, 0.2 + r * 0.52, 1.5, 0.05, C.stoneD, { rim: 0, sh: 0, jit: 0.004, grad: 0 });
};
ART.gw_front = (p, C) => {
  E.pine(p, 1.5, 0, 6.6, C.dark, { wide: 0.6 }); E.bush(p, 3.9, 0, 3.0, 2.0, C.hill3, { two: C.hill2 }); E.grass(p, 0, 0, 5.6, 1.5, C.hill2);
  E.tree(p, 24.0, 0, 6.4, C.red, { col2: C.orange, wide: 0.34 }); E.bush(p, 21.6, 0, 2.8, 1.9, C.hill3, { two: C.hill2 }); E.grass(p, 20, 0, 5.6, 1.4, C.hill2);
  E.grass(p, 6.4, 0, 3.0, 1.0, C.hill3); E.grass(p, 15.6, 0, 3.6, 1.1, C.hill3); E.rock(p, 11.2, 0, 1.6, 0.8, C.stoneD); E.rock(p, 14.0, 0, 1.0, 0.6, C.stone);
};
