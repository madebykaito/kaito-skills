// cover.js : the small paper world in the arched window of the front cover: this book's seven landmarks in miniature.
// ART.cover_scene(p, K) draws in a box 20.1 wide with y = 0 at the window sill (K = the cover colours). Keep miniatures below y = 11.
// Draw each landmark as a simple silhouette of 2 to 6 pieces: at this size only the outline reads.
import { E, curve, rectPts, ellPts, archPts, blobPts, cloudPts, mix, lighten, darken } from 'paper';
import { ART, wall, tower, stepPts } from 'artkit';

function miniTaj(p, x, y, s, c) { const S = { rim: 0.02, sh: 0.2, jit: 0.006 }; for (const dx of [-1.25, 1.25]) { p.rect(x + dx * s - 0.07 * s, y, 0.14 * s, 1.5 * s, c, S); p.circ(x + dx * s, y + 1.55 * s, 0.12 * s, c, { rim: 0, sh: 0.1, n: 7 }); } p.rect(x - 0.85 * s, y, 1.7 * s, 0.95 * s, c, S); p.arch(x - 0.22 * s, y, 0.44 * s, 0.7 * s, '#B9A7C9', { k: 1.25, rim: 0, sh: 0, grad: 0 }); p.poly(curve([[x - 0.5 * s, y + 0.95 * s], [x - 0.62 * s, y + 1.4 * s], [x, y + 2.0 * s], [x + 0.62 * s, y + 1.4 * s], [x + 0.5 * s, y + 0.95 * s]], 4), c, S); }
function miniChrist(p, x, y, s, c, g) { const S = { rim: 0.02, sh: 0.2, jit: 0.008 }; p.poly(curve([[x - 1.6 * s, y], [x - 0.7 * s, y + 1.5 * s], [x - 0.25 * s, y + 2.3 * s], [x + 0.25 * s, y + 2.3 * s], [x + 0.7 * s, y + 1.5 * s], [x + 1.6 * s, y]], 3), g, S); p.rect(x - 0.12 * s, y + 2.3 * s, 0.24 * s, 1.0 * s, c, S); p.rect(x - 0.62 * s, y + 3.0 * s, 1.24 * s, 0.16 * s, c, S); p.circ(x, y + 3.45 * s, 0.14 * s, c, { rim: 0, sh: 0.1, n: 8 }); }
function miniColo(p, x, y, s, c) { const S = { rim: 0.02, sh: 0.2, jit: 0.006 }; p.poly([[x - 1.5 * s, y], [x - 1.5 * s, y + 1.35 * s], [x - 0.1 * s, y + 1.5 * s], [x + 0.35 * s, y + 0.95 * s], [x + 1.5 * s, y + 0.9 * s], [x + 1.5 * s, y]], c, S); for (let r = 0; r < 2; r++) for (let i = 0; i < 6; i++) { const ax = x - 1.3 * s + i * 0.46 * s; if (r === 1 && i > 3) continue; p.arch(ax, y + 0.1 * s + r * 0.6 * s, 0.26 * s, 0.4 * s, '#6B4030', { rim: 0, sh: 0, grad: 0 }); } }
function miniPetra(p, x, y, s, c, d) { const S = { rim: 0.02, sh: 0.2, jit: 0.006 }; p.rect(x - 1.0 * s, y, 2.0 * s, 1.7 * s, d, S); for (let i = 0; i < 4; i++) p.rect(x - 0.85 * s + i * 0.5 * s, y, 0.2 * s, 1.05 * s, c, { rim: 0.01, sh: 0.12, jit: 0.004 }); p.rect(x - 0.95 * s, y + 1.05 * s, 1.9 * s, 0.2 * s, c, S); p.poly([[x - 0.75 * s, y + 1.25 * s], [x + 0.75 * s, y + 1.25 * s], [x, y + 1.75 * s]], c, S); }
function miniMachu(p, x, y, s, g, g2) { const S = { rim: 0.02, sh: 0.2, jit: 0.01 }; p.poly(curve([[x - 1.3 * s, y], [x - 0.5 * s, y + 1.2 * s], [x, y + 2.4 * s], [x + 0.5 * s, y + 1.2 * s], [x + 1.3 * s, y]], 3), g, S); for (let i = 0; i < 3; i++) p.rect(x - 1.5 * s + i * 0.2 * s, y + i * 0.22 * s, 1.5 * s - i * 0.3 * s, 0.2 * s, i % 2 ? g2 : '#CFC6B4', { rim: 0.01, sh: 0.12, jit: 0.004 }); }

ART.cover_scene = (p, K) => {
  // this scene was first drawn on a 26.7 wide sheet whose visible part starts at x = 3.3, y = 2.5; the shift keeps those numbers
  const x = p.x, wx = 3.3, W = 26.7, cx = 13.35; x.save(); x.translate(-wx, -2.5);
  p.ridge([[wx - 1, 9.4], [8, 10.2], [cx, 9.2], [19, 10.2], [W - wx + 1, 9.4]], '#F6D7B0', { sh: 0.15 });
  p.ridge([[wx - 1, 7.4], [7, 8.6], [11, 7.2], [16, 8.4], [21, 7.4], [W - wx + 1, 8.2]], '#7FB48A', {}); miniChrist(p, 8.2, 7.9, 0.95, '#F3EFE2', '#4E9A68'); miniMachu(p, 19.6, 7.6, 1.15, '#3E8E5A', '#7DBB63');
  const c1 = curve([[wx - 1, 5.6], [7, 6.6], [12, 5.6], [18, 6.6], [W - wx + 1, 5.8]], 5); p.ridge(c1, '#5FA36A', { raw: true }); wall(p, c1.filter(q => q[0] < 10.5), 0.42, '#E9CFA4', { mw: 0.16, mh: 0.14 }); tower(p, 6.2, 6.1, 1.0, 1.5, '#E9CFA4', { win: 1, bricks: 0, merlons: 3 });
  miniTaj(p, cx, 5.7, 1.25, '#FCF7EE'); p.poly(stepPts(20.2, 6.0, 4.2, 5, 0.42, 0.34, 0.04), '#E6DFC8', { rim: 0.02, sh: 0.22, jit: 0.006 }); p.rect(19.75, 8.1, 0.9, 0.5, '#E6DFC8', { rim: 0.015, sh: 0.15 });
  p.ridge([[wx - 1, 3.8], [8, 4.6], [cx, 3.6], [19, 4.6], [W - wx + 1, 3.8]], '#3F8A5E', {}); miniColo(p, 8.4, 3.9, 1.25, '#EBD9B4'); miniPetra(p, 18.6, 3.9, 1.15, '#F2BFA0', '#B4553F');
  p.ridge([[wx - 1, 2.9], [9, 3.4], [17, 2.8], [W - wx + 1, 3.3]], '#2F6B4C', { sh: 0.25 });
  x.restore();
};
