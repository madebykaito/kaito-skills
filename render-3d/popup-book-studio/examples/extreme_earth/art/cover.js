// cover.js : the small paper world in the arched window of the front cover: this book's six places in miniature.
// ART.cover_scene(p, K) draws in a box 20.1 wide with y = 0 at the window sill (K = the cover colours). Miniatures stay below y = 11.
import { E, curve, rectPts, ellPts, archPts, blobPts, cloudPts, mix, lighten, darken } from 'paper';
import { ART } from 'artkit';

const S = { rim: 0.02, sh: 0.2, jit: 0.006 };
function miniEverest(p, x, y, s) { p.poly([[x - 3.0 * s, y], [x - 1.5 * s, y + 1.7 * s], [x, y + 3.4 * s], [x + 1.3 * s, y + 1.9 * s], [x + 3.0 * s, y]], '#4E5D78', { ...S, jit: 0.02 }); p.poly([[x - 0.75 * s, y + 2.55 * s], [x, y + 3.4 * s], [x + 0.65 * s, y + 2.65 * s], [x + 0.28 * s, y + 2.3 * s], [x - 0.05 * s, y + 2.7 * s], [x - 0.4 * s, y + 2.2 * s]], '#FDFEFF', S); }
function miniTepui(p, x, y, s) { p.poly([[x - 2.5 * s, y], [x - 2.1 * s, y + 2.7 * s], [x - 1.7 * s, y + 3.0 * s], [x + 1.7 * s, y + 3.0 * s], [x + 2.1 * s, y + 2.7 * s], [x + 2.6 * s, y]], '#C98A6B', S); p.rect(x - 1.75 * s, y + 2.9 * s, 3.5 * s, 0.3 * s, '#4E9A5A', { rim: 0.012, sh: 0.1, jit: 0.006 }); p.poly([[x - 0.14 * s, y + 2.95 * s], [x + 0.14 * s, y + 2.95 * s], [x + 0.36 * s, y + 0.2 * s], [x - 0.36 * s, y + 0.2 * s]], '#FDFEFF', { rim: 0.012, sh: 0.1, jit: 0.006 }); }
function miniThermo(p, x, y, s) { p.arch(x - 0.36 * s, y, 0.72 * s, 3.0 * s, '#FDFBF4', S); p.rect(x - 0.08 * s, y + 0.5 * s, 0.16 * s, 2.0 * s, '#D8362B', { rim: 0, sh: 0, jit: 0.004, grad: 0 }); p.circ(x, y + 0.5 * s, 0.24 * s, '#D8362B', { rim: 0.01, sh: 0, n: 10 }); }
function miniVostok(p, x, y, s) { p.rect(x - 1.7 * s, y, 1.4 * s, 0.8 * s, '#EE7B30', S); p.rect(x + 0.5 * s, y, 1.5 * s, 0.7 * s, '#D9482F', S); p.rect(x - 0.42 * s, y, 0.84 * s, 2.5 * s, '#FBF7EC', S); for (let i = 0; i < 3; i++) p.rect(x - 0.42 * s, y + (0.2 + i * 0.8) * s, 0.84 * s, 0.4 * s, '#B8382A', { rim: 0, sh: 0, jit: 0.004, grad: 0 }); p.rect(x - 0.55 * s, y + 2.45 * s, 1.1 * s, 0.24 * s, '#2B2F45', { rim: 0.01, sh: 0.1, jit: 0.004 }); }
function miniSub(p, x, y, s) { p.poly(ellPts(x, y, 0.62 * s, 0.34 * s, 14), '#F2A52E', S); p.rect(x - 0.14 * s, y + 0.3 * s, 0.3 * s, 0.2 * s, '#E4572E', { rim: 0.01, sh: 0.1, jit: 0.004 }); p.circ(x - 0.26 * s, y + 0.03 * s, 0.17 * s, '#EAF7FB', { rim: 0.01, sh: 0, n: 9 }); }
function miniFloater(p, x, y, s) { p.rect(x - 0.6 * s, y, 1.25 * s, 0.34 * s, '#D8432F', { rim: 0.012, sh: 0.14, jit: 0.006 }); for (let i = 0; i < 3; i++) p.rect(x - 0.42 * s + i * 0.36 * s, y, 0.14 * s, 0.34 * s, '#FBF7EC', { rim: 0, sh: 0, jit: 0, grad: 0 }); p.circ(x - 0.84 * s, y + 0.2 * s, 0.23 * s, '#D9A074', { rim: 0.01, sh: 0.1, n: 9 }); p.poly([[x - 0.45 * s, y + 0.55 * s], [x + 0.45 * s, y + 0.55 * s], [x + 0.5 * s, y + 1.05 * s], [x, y + 0.95 * s], [x - 0.5 * s, y + 1.05 * s]], '#FBF7EC', { rim: 0.012, sh: 0.14, jit: 0.006 }); }

ART.cover_scene = (p, K) => {
  p.ridge([[-1, 7.2], [4, 8.2], [8, 7.2], [12, 8.4], [16, 7.4], [21.1, 8.0]], '#C4D4E6', { sh: 0.15 });           // far snow range
  miniEverest(p, 7.6, 7.2, 1.05); miniTepui(p, 17.0, 6.6, 0.9);
  p.ridge([[-1, 5.2], [3, 6.0], [7, 5.2], [10.2, 5.0]], '#F0CF8E', { sh: 0.2 });      // left: desert
  p.poly(curve([[10.0, 5.0], [13, 5.8], [17, 5.2], [21.1, 5.7]], 5).concat([[21.1, -1], [10.0, -1]]), '#EAF3FA', { rim: 0.03, sh: 0.22, jit: 0.02 });   // right: the ice plateau
  p.poly(curve([[4.6, 5.6], [5.6, 6.3], [7.2, 5.4], [6.4, 5.0], [5.2, 5.1]], 3), '#D9A95C', { rim: 0.012, sh: 0.08, jit: 0.01 });
  miniThermo(p, 3.4, 5.5, 0.95); miniVostok(p, 12.9, 5.3, 0.95);
  p.poly(curve([[-1, 3.2], [3, 3.5], [7, 3.1], [10.2, 3.3]], 4).concat([[10.2, -1], [-1, -1]]), '#2671B3', { rim: 0.03, sh: 0.25, jit: 0.01 });           // left: the deep sea, with the trench
  p.poly([[3.0, 3.1], [5.0, 0.2], [7.0, 3.0], [6.0, 3.05], [5.0, 1.4], [4.0, 3.1]], '#17478A', { rim: 0.012, sh: 0.08, jit: 0.01 }); miniSub(p, 5.0, 2.45, 0.95);
  p.poly(curve([[10.0, 3.3], [13, 3.6], [17, 3.2], [21.1, 3.5]], 4).concat([[21.1, -1], [10.0, -1]]), '#3FB8B0', { rim: 0.03, sh: 0.25, jit: 0.01 });       // right: the Dead Sea
  for (const [x, y, w] of [[11.4, 2.5, 1.4], [16.6, 2.3, 1.6], [13.6, 1.9, 1.2]]) p.poly(curve([[x, y], [x + w * 0.3, y + 0.08], [x + w * 0.7, y - 0.03], [x + w, y + 0.05], [x + w * 0.7, y + 0.05], [x + w * 0.3, y + 0.16]], 3), '#B9ECE2', { rim: 0, sh: 0, jit: 0, grad: 0 });
  miniFloater(p, 15.0, 3.25, 0.95); p.poly(blobPts(19.0, 3.5, 0.9, 0.34, p.r, 0.2, 9), '#FFFDF5', { rim: 0.015, sh: 0.14, jit: 0.01 }); p.poly(blobPts(11.6, 3.5, 0.6, 0.26, p.r, 0.2, 9), '#FFFDF5', { rim: 0.015, sh: 0.14, jit: 0.01 });
  p.ridge([[-1, 1.3], [5, 1.8], [10, 1.2], [15, 1.7], [21.1, 1.3]], '#E3C690', { sh: 0.25 });                     // the near shore
};
