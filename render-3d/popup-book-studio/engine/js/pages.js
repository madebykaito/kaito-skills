// pages.js : the ground of each open spread, the fact tag, the two covers, the table wood and small utility textures
import { Paper, E, grain, mulberry32, hashStr, curve, rectPts, ellPts, archPts, blobPts, cloudPts, mix, lighten, darken, PXCM } from './paper.js';
import { ART } from './artkit.js';

const PW = 18, PD = 32, SW = 2 * PW, OX = (SW - 25.4) / 2;   // the open spread is 36 x 32 cm; the 25.4 cm wide stage sits in its middle

function softBand(p, yTop, h, alpha, xa = 0, xb = p.w) { // dark band fading upward in y, with soft ends in x
  const px = p.px, w = Math.round((xb - xa) * px), hh = Math.round(h * px), t = document.createElement('canvas'); t.width = w; t.height = hh; const tx = t.getContext('2d');
  let g = tx.createLinearGradient(0, hh, 0, 0); g.addColorStop(0, `rgba(30,15,8,${alpha})`); g.addColorStop(1, 'rgba(30,15,8,0)'); tx.fillStyle = g; tx.fillRect(0, 0, w, hh);
  g = tx.createLinearGradient(0, 0, w, 0); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(0.09, 'rgba(0,0,0,1)'); g.addColorStop(0.91, 'rgba(0,0,0,1)'); g.addColorStop(1, 'rgba(0,0,0,0)');
  tx.globalCompositeOperation = 'destination-in'; tx.fillStyle = g; tx.fillRect(0, 0, w, hh);
  const x = p.x; x.save(); x.setTransform(1, 0, 0, 1, 0, 0); x.drawImage(t, Math.round(xa * px), p.c.height - Math.round(yTop * px) - hh); x.restore();
}

// the ground of one open spread, both pages in one picture: canvas top = the far edge, the centre fold runs down the middle
export function drawGround(spec, s, slot = 14.2) {
  const p = new Paper(SW, PD, hashStr('ground' + s), 30), g = spec.ground, Z = z => PD - z;
  p.rect(-1, -1, SW + 2, PD + 2, g.base, { sh: 0, rim: 0, jit: 0, grad: 0.05 });
  for (let i = 0; i < 38; i++) p.poly(blobPts(p.rnd(0, SW), p.rnd(0, PD), p.rnd(1.5, 4), p.rnd(1, 2.4), p.r, 0.22), i % 2 ? g.alt : lighten(g.base, 0.1), { sh: 0, rim: 0, grad: 0, jit: 0 });
  if (g.type === 'grass' || g.type === 'jungle') { for (let i = 0; i < 90; i++) E.grass(p, p.rnd(0, SW - 1), p.rnd(0, PD), p.rnd(0.5, 1.1), p.rnd(0.3, 0.6), i % 3 ? darken(g.base, 0.14) : lighten(g.base, 0.2), { sh: 0.08, rim: 0, n: 3 }); if (g.path) p.poly(curve([[10.5, -1], [11.6, 8], [10.2, 16], [11.8, 24], [11, 33], [14.6, 33], [15.2, 24], [13.8, 16], [15, 8], [14, -1]], 4).map(q => [q[0] + OX, q[1]]), g.path, { sh: 0.1, rim: 0.03, jit: 0.05 }); }
  if (g.type === 'sand') for (let i = 0; i < 32; i++) { const y = p.rnd(0.5, PD - 0.5), x0 = p.rnd(-1, SW - 6), w = p.rnd(4, 9); p.poly(curve([[x0, y], [x0 + w * 0.3, y + 0.22], [x0 + w * 0.7, y - 0.12], [x0 + w, y + 0.1], [x0 + w * 0.7, y - 0.02], [x0 + w * 0.3, y + 0.32]], 3), i % 2 ? darken(g.base, 0.1) : lighten(g.base, 0.25), { sh: 0, rim: 0, grad: 0, jit: 0 }); }
  if (g.type === 'paving') for (let r = 0; r < 26; r++) for (let x = (r % 2) * 1.0 - 1; x < SW; x += 2.05) p.rect(x, r * 1.25 + 0.1, 1.9, 1.08, r % 3 ? lighten(g.base, 0.08 + 0.1 * p.r()) : g.alt, { sh: 0.1, rim: 0.02, jit: 0.02, sb: 0.05, sx: 0.02, sy: 0.03, grad: 0.04 });
  if (g.type === 'water' || g.type === 'snow') for (let i = 0; i < 32; i++) { const y = p.rnd(0.5, PD - 0.5), x0 = p.rnd(-1, SW - 6), w = p.rnd(4, 9); p.poly(curve([[x0, y], [x0 + w * 0.3, y + 0.22], [x0 + w * 0.7, y - 0.12], [x0 + w, y + 0.1], [x0 + w * 0.7, y - 0.02], [x0 + w * 0.3, y + 0.32]], 3), i % 2 ? (g.alt2 ?? darken(g.base, 0.08)) : (g.light ?? lighten(g.base, 0.3)), { sh: 0, rim: 0, grad: 0, jit: 0 }); }
  // a book's own ground art: "ground": {"art": "my_ground", ...} calls ART.my_ground(p, g, G) here, on top of the base colour.
  // G = { SW, PD, OX, Z }: the spread is SW x PD cm, the 25.4 cm stage starts at x = OX, and Z(z) turns a layer depth into a y on this sheet.
  if (g.art && ART[g.art]) ART[g.art](p, g, { SW, PD, OX, Z });
  for (const L of spec.layers) softBand(p, Z(L.z) + 0.05, 1.3, 0.24, OX - 2.4, OX + 25.4 + 2.4);
  // the slot the fact tag slides out of
  p.rect(SW / 2 - slot / 2, Z(30.4) - 0.07, slot, 0.15, darken(g.base, 0.6), { sh: 0, rim: 0.03, rimCol: lighten(g.base, 0.35), jit: 0.004, grad: 0 });
  // the centre fold: a soft valley where the two pages meet
  const x = p.x, px = p.px, gw = 0.9 * px, gg = x.createLinearGradient(SW / 2 * px - gw, 0, SW / 2 * px + gw, 0);
  gg.addColorStop(0, 'rgba(30,15,8,0)'); gg.addColorStop(0.46, 'rgba(30,15,8,0.13)'); gg.addColorStop(0.5, 'rgba(30,15,8,0.3)'); gg.addColorStop(0.54, 'rgba(30,15,8,0.13)'); gg.addColorStop(1, 'rgba(30,15,8,0)');
  x.save(); x.setTransform(1, 0, 0, 1, 0, 0); x.fillStyle = gg; x.fillRect(SW / 2 * px - gw, 0, 2 * gw, p.c.height); x.restore();
  return p.finish({ ao: 0 });
}
export function halfCanvas(src, right) { const c = document.createElement('canvas'); c.width = src.width / 2; c.height = src.height; c.getContext('2d').drawImage(src, right ? -src.width / 2 : 0, 0); return c; }

// the fact tag, drawn at 2.5x the size it has on screen. One row for the name, one for the big line and one or two rows of plain text.
// small = the 7:8 cut. Tags with four rows are a little taller, so the plain rows can be big enough to read on a phone.
export function tagSize(spec, small) { const four = spec.tag.lines.length > 2; return small ? { w: 11.6, h: four ? 5.0 : 4.5 } : { w: 13.8, h: four ? 6.0 : 5.4 }; }
export function drawTag(spec, s, small) {
  const { w: W, h: H } = tagSize(spec, small), p = new Paper(W, H, hashStr('tag' + s + (small ? 's' : '')), 140), t = spec.tag, ink = '#3B2A22', acc = spec.colors.tag;
  const c = small ? 0.8 : 1.05, e = small ? 0.78 : 1.12, er = small ? 0.33 : 0.44, bi = small ? 0.3 : 0.42;
  const body = [[c, 0.12], [W - 0.5, 0.12], [W - 0.14, 0.5], [W - 0.14, H - 0.5], [W - 0.5, H - 0.12], [c, H - 0.12], [0.14, H - c], [0.14, c]];
  p.poly(body, '#FBF2DC', { rim: 0.045, sh: 0, jit: 0.012, grad: 0.06 });
  const x = p.x; x.save(); x.setLineDash([0.2, 0.15]); x.lineWidth = 0.055; x.strokeStyle = acc; x.beginPath();
  const inn = [[c + 0.14, bi], [W - 0.6, bi], [W - bi - 0.02, 0.6], [W - bi - 0.02, H - 0.6], [W - 0.6, H - bi], [c + 0.14, H - bi], [bi + 0.04, H - c - 0.1], [bi + 0.04, c + 0.1]]; inn.forEach((q, k) => k ? x.lineTo(q[0], q[1]) : x.moveTo(q[0], q[1])); x.closePath(); x.stroke(); x.restore();
  p.circ(e, H / 2, er, lighten(acc, 0.3), { rim: 0.03, sh: 0.2, n: 18 }); p.cut(ellPts(e, H / 2, er * 0.46, er * 0.46, 14), { rim: 0.03 });
  const x0 = small ? 1.28 : 1.75, x1 = W - (small ? 0.46 : 0.6), cx = (x0 + x1) / 2, mw = x1 - x0 - (small ? 0.1 : 0.4);
  const rows = [{ t: t.name, size: small ? 0.64 : 0.74, col: ink, ls: 0.03 }, ...t.lines.map(l => ({ t: l.t, size: l.big ? 1.2 : (small ? 0.78 : 0.84), col: l.big ? acc : ink, big: l.big }))];
  const hsum = rows.reduce((a, l) => a + l.size * 0.98, 0), gap = (H - (small ? 1.05 : 1.3) - hsum) / (rows.length - 1);
  let y = H - (small ? 0.5 : 0.62);
  for (const l of rows) {
    y -= l.size * 0.74;
    const k = l.big ? l.t.indexOf(': ') : -1, o = { wob: 0.035, rot: 0.045 };
    if (k > 0) { // "all its walls: 21,196 km": the words before the colon are set smaller so the number stays big
      const lead = l.t.slice(0, k + 1), num = l.t.slice(k + 2), s1 = l.size * 0.66, wl = p.measure(lead, s1), wn = p.measure(num, l.size), sp = l.size * 0.3, f = Math.min(1, mw / (wl + sp + wn)), xs = cx - (wl + sp + wn) * f / 2;
      p.text(lead, xs + wl * f / 2, y, s1 * f, l.col, { ...o, stroke: 0.03 }); p.text(num, xs + (wl + sp) * f + wn * f / 2, y, l.size * f, l.col, { ...o, stroke: 0.035 });
    } else p.text(l.t, cx, y, l.size, l.col, { ...o, maxW: mw, stroke: l.big ? 0.035 : 0.024, ls: l.ls ?? 0 });
    y -= l.size * 0.24 + gap;
  }
  return p.finish({ ao: 0, grain: 0.75 });
}

// ---------- cover ----------
// cover colours and title lines, from book.json "cover" (every value has a default)
export function coverCols(book) {
  const c = (book && book.cover) || {};
  return { board: c.board ?? '#1F4E5C', panel: c.panel ?? '#28606F', spine: c.spine ?? '#163A45', gold: c.gold ?? '#E8B84A', ink: c.ink ?? '#F0703C', cream: c.cream ?? '#FBEFD2', sky: c.sky ?? '#BFE3EA', sun: c.sun ?? '#FFD24A', hill: c.hill ?? '#7FB48A', hill2: c.hill2 ?? '#3F8A5E' };
}
export function coverLines(book) {
  const c = (book && book.cover) || {};
  if (Array.isArray(c.lines) && c.lines.length) return c.lines.slice(0, 2).map(String);
  const w = String((book && book.title) || 'POP-UP').trim().split(/\s+/);
  if (w.length === 1) return [w[0]];
  if (w[0].length <= 3) return [w[0], w.slice(1).join(' ')];
  let best = 1, d = 1e9; for (let i = 1; i < w.length; i++) { const q = Math.abs(w.slice(0, i).join(' ').length - w.slice(i).join(' ').length); if (q < d) { d = q; best = i; } }
  return [w.slice(0, best).join(' '), w.slice(best).join(' ')];
}
// An arched window with a small paper world in it. The book draws that world in ART.cover_scene(p, K):
// a box 20.1 wide with y = 0 at the window sill; keep the miniatures below y = 11 (the sun sits at y = 15.7, the arch closes at 21.7).
// No p.text() in there (text ignores the window's scale).
function coverWindow(p, mid, ny, nw, nh, K) {
  const win = archPts(mid - nw / 2, ny, nw, nh, 1, 22), CR = K.cream;
  p.poly(archPts(mid - nw / 2 - 0.4, ny - 0.4, nw + 0.8, nh + 0.8, 1, 22), CR, { rim: 0.05, sh: 0.34, jit: 0.006 }); p.poly(win, K.sky, { rim: 0.04, sh: 0.25, jit: 0.006 });
  p.clip(win, () => {
    E.sun(p, mid, ny + nh - 3.7, 1.3, K.sun, { rays: 14 }); E.cloud(p, mid - 3.2, ny + nh - 5.2, 2.3, 0.85, '#fff', { sh: 0.2 }); E.cloud(p, mid + 3.3, ny + nh - 6.0, 2.0, 0.75, '#fff', { sh: 0.2 });
    const k = nw / 20.1, x = p.x; x.save(); x.translate(mid - 10.05 * k, ny); x.scale(k, k);
    if (ART.cover_scene) ART.cover_scene(p, K);
    else { p.ridge([[-1, 6.6], [5, 7.6], [10, 6.4], [15, 7.8], [21.1, 6.8]], lighten(K.hill, 0.25), { sh: 0.15 }); p.ridge([[-1, 4.4], [4, 5.6], [9, 4.2], [14, 5.4], [21.1, 4.6]], K.hill, {}); p.ridge([[-1, 2.2], [6, 3.0], [12, 2.0], [21.1, 2.8]], K.hill2, { sh: 0.25 }); }
    x.restore();
  });
}
// the board of a cover: teal, a panel, a cloth spine band with stitches on the spine side, gold corners on the fore-edge. X() mirrors the layout.
function coverBoard(p, W, H, X, K) {
  const B = K.board, B2 = K.panel, GD = K.gold;
  p.rect(-1, -1, W + 2, H + 2, B, { sh: 0, rim: 0, jit: 0, grad: 0.1 });
  const pa = Math.min(X(2.5), X(W - 1.0)), pb = Math.max(X(2.5), X(W - 1.0));
  p.poly([[pa + 0.6, 1.2], [pb - 0.6, 1.2], [pb, 1.8], [pb, H - 1.8], [pb - 0.6, H - 1.2], [pa + 0.6, H - 1.2], [pa, H - 1.8], [pa, 1.8]], B2, { rim: 0.05, sh: 0.3, jit: 0.01 });
  p.rect(Math.min(X(-1), X(1.5)), -1, 2.5, H + 2, K.spine, { rim: 0.045, sh: 0.3, jit: 0.006 });
  for (let i = 0; i < 31; i++) p.rect(X(0.75) - 0.035, 0.45 + i * 1.03, 0.07, 0.5, GD, { rim: 0, sh: 0.1, jit: 0.004, grad: 0 });
  for (const cy of [0, H]) p.poly([[X(W), cy], [X(W - 2.4), cy], [X(W), cy ? H - 2.4 : 2.4]], GD, { rim: 0.04, sh: 0.3, jit: 0.01 });
  return { pa, pb, mid: (pa + pb) / 2 };
}
function flightPath(p, X, K) { // dashed path of the paper plane; it ends where the plane sits (canvas 14.0, 28.6)
  const tr = curve([[X(3.9), 27.2], [X(5.6), 29.2], [X(9.2), 30.0], [X(12.3), 29.3]], 7); for (let i = 0; i < tr.length - 1; i += 2) p.line(tr[i][0], tr[i][1], tr[i + 1][0], tr[i + 1][1], 0.1, K.cream, { sh: 0.15 });
}
// front cover, 18.3 x 32.6 cm. dir = +1: the spine is on the left.
// Title: "cover": {"lines": ["7", "WONDERS"]} in book.json. A first line of 1 to 3 characters is set as a big numeral over the second line;
// otherwise the one or two lines are set as words. Every line is fitted to the panel's width.
export function drawCover(book, dir = 1) {
  const W = 18.3, H = 32.6, p = new Paper(W, H, hashStr('cover'), 44), K = coverCols(book), L = coverLines(book), CR = K.cream, OR = K.ink, X = v => (dir > 0 ? v : W - v);
  const { pa, pb, mid } = coverBoard(p, W, H, X, K), mw = pb - pa - 1.5;
  coverWindow(p, mid, 2.6, 12.4, 13.4, K);
  if (L.length > 1 && L[0].length <= 3) {
    p.text(L[0], mid - 0.1, 22.0, 6.8, OR, { stroke: 0.05, strokeCol: OR, shadow: 0.45, rot: 0.0, wob: 0, maxW: mw });
    p.text(L[1], mid, 18.1, 3.0, CR, { stroke: 0.045, strokeCol: CR, shadow: 0.45, maxW: mw, ls: 0.02, rot: 0.03, wob: 0.02 });
  } else if (L.length > 1) {
    p.text(L[0], mid, 22.9, 3.2, OR, { stroke: 0.045, strokeCol: OR, shadow: 0.45, maxW: mw, ls: 0.02, rot: 0.03, wob: 0.02 });
    p.text(L[1], mid, 18.6, 3.2, CR, { stroke: 0.045, strokeCol: CR, shadow: 0.45, maxW: mw, ls: 0.02, rot: 0.03, wob: 0.02 });
  } else p.text(L[0], mid, 20.4, 3.6, CR, { stroke: 0.045, strokeCol: CR, shadow: 0.45, maxW: mw, ls: 0.02, rot: 0.03, wob: 0.02 });
  flightPath(p, X, K);
  return p.finish({ ao: 0 });
}
// back cover, seen when the book is shut again after the last page: the spine is on the other side
export function drawBackCover(book, dir = 1) {
  const W = 18.3, H = 32.6, p = new Paper(W, H, hashStr('backcover'), 44), K = coverCols(book), L = coverLines(book), CR = K.cream, OR = K.ink, B = K.board, X = v => (dir > 0 ? W - v : v);
  const { mid } = coverBoard(p, W, H, X, K), cy = 15.6, R = 6.2;
  p.circ(mid, cy, R + 0.45, CR, { rim: 0.05, sh: 0.34, n: 56 }); const disc = ellPts(mid, cy, R, R, 56); p.poly(disc, K.sky, { rim: 0.04, sh: 0.25, jit: 0.006 });
  p.clip(disc, () => {
    E.cloud(p, mid - 3.4, cy + 3.4, 2.4, 0.85, '#fff', { sh: 0.2 }); E.cloud(p, mid + 3.5, cy + 2.6, 2.0, 0.75, '#fff', { sh: 0.2 });
    p.ridge([[mid - R - 1, cy - 3.2], [mid - 3, cy - 2.6], [mid, cy - 3.4], [mid + 3, cy - 2.6], [mid + R + 1, cy - 3.2]], K.hill, { yb: cy - R - 1 });
    p.ridge([[mid - R - 1, cy - 4.3], [mid - 2.5, cy - 3.9], [mid + 1.5, cy - 4.6], [mid + R + 1, cy - 4.0]], K.hill2, { yb: cy - R - 1, sh: 0.25 });
  });
  if (L.length > 1 && L[0].length <= 3) {
    p.text(L[0], mid - 0.05, cy - 0.4, 4.6, OR, { stroke: 0.05, strokeCol: OR, shadow: 0.35, rot: 0.0, wob: 0, maxW: 8.6 });
    p.text(L[1], mid, cy - 2.25, 1.5, B, { stroke: 0.05, strokeCol: B, maxW: 8.6, ls: 0.03, rot: 0.03, wob: 0.02 });
  } else if (L.length > 1) {
    p.text(L[0], mid, cy + 0.9, 1.9, OR, { stroke: 0.05, strokeCol: OR, shadow: 0.35, maxW: 9.6, ls: 0.02, rot: 0.03, wob: 0.02 });
    p.text(L[1], mid, cy - 1.6, 1.9, B, { stroke: 0.05, strokeCol: B, maxW: 9.6, ls: 0.02, rot: 0.03, wob: 0.02 });
  } else p.text(L[0], mid, cy - 0.6, 2.2, B, { stroke: 0.05, strokeCol: B, maxW: 9.6, ls: 0.02, rot: 0.03, wob: 0.02 });
  for (let i = -1; i <= 1; i++) { const sx = mid + i * 2.2, sy = 6.0 - Math.abs(i) * 0.3, r = i ? 0.55 : 0.75, st = []; for (let k = 0; k < 10; k++) { const a = Math.PI / 2 + Math.PI * k / 5, rr = k % 2 ? r * 0.45 : r; st.push([sx + Math.cos(a) * rr, sy + Math.sin(a) * rr]); } p.poly(st, K.gold, { rim: 0.03, sh: 0.28, jit: 0.006 }); }
  flightPath(p, X, K);
  return p.finish({ ao: 0 });
}

// ---------- table wood (tiles: 80 cm) ----------
export function drawWood() {
  const S = 1024, c = document.createElement('canvas'); c.width = c.height = S; const x = c.getContext('2d'), r = mulberry32(4242), n = 7, pw = S / n;
  for (let i = 0; i < n; i++) {
    const base = mix('#B9783F', '#9A6133', r()); x.fillStyle = base; x.fillRect(i * pw, 0, pw + 1, S);
    for (let k = 0; k < 120; k++) { const lx = i * pw + r() * pw, a = 0.04 + r() * 0.13, dark = r() < 0.62, amp = 1 + r() * 5, f = 1 + Math.floor(r() * 3), ph = r() * 6.28; x.strokeStyle = dark ? `rgba(70,36,14,${a})` : `rgba(255,220,170,${a * 0.8})`; x.lineWidth = 0.6 + r() * 2.2; x.beginPath(); for (let y = 0; y <= S; y += 16) { const xx = lx + Math.sin(y / S * Math.PI * 2 * f + ph) * amp; y ? x.lineTo(xx, y) : x.moveTo(xx, y); } x.stroke(); }
    if (r() < 0.75) { const kx = i * pw + pw * (0.25 + r() * 0.5), ky = r() * S; for (let q = 6; q > 0; q--) { x.strokeStyle = `rgba(60,30,12,${0.1 + 0.05 * (6 - q)})`; x.lineWidth = 1.6; x.beginPath(); x.ellipse(kx, ky, q * 3.2, q * 6.5, 0, 0, 6.28); x.stroke(); } x.fillStyle = 'rgba(58,28,10,0.6)'; x.beginPath(); x.ellipse(kx, ky, 3.5, 6, 0, 0, 6.28); x.fill(); }
    x.fillStyle = 'rgba(40,18,6,0.55)'; x.fillRect(i * pw - 1.2, 0, 2.4, S); x.fillStyle = 'rgba(255,225,180,0.16)'; x.fillRect(i * pw + 1.4, 0, 1.4, S);
  }
  x.fillStyle = x.createPattern(grain().over, 'repeat'); x.globalAlpha = 0.9; x.fillRect(0, 0, S, S);
  return c;
}
export function solid(col, w = 8, h = 8) { const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d'); x.fillStyle = col; x.fillRect(0, 0, w, h); return c; }
export function drawEdges() { const c = document.createElement('canvas'); c.width = 64; c.height = 64; const x = c.getContext('2d'); x.fillStyle = '#F2E8D2'; x.fillRect(0, 0, 64, 64); for (let y = 3; y < 64; y += 8) { x.fillStyle = 'rgba(120,96,70,0.5)'; x.fillRect(0, y, 64, 1.6); x.fillStyle = 'rgba(255,255,255,0.5)'; x.fillRect(0, y + 2.2, 64, 1); } return c; }
export function drawPlaneTex() { const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'); x.fillStyle = '#FFFDF4'; x.fillRect(0, 0, 128, 128); x.fillStyle = '#E2452F'; x.fillRect(84, 0, 22, 128); x.fillStyle = '#C9C1AE'; x.fillRect(0, 0, 5, 128); x.fillStyle = 'rgba(150,140,120,0.5)'; x.fillRect(46, 0, 2, 128); x.fillStyle = x.createPattern(grain().over, 'repeat'); x.fillRect(0, 0, 128, 128); return c; }
export function softRect(w, h, pad, alpha) { const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d'); x.filter = `blur(${pad * 0.42}px)`; x.fillStyle = `rgba(20,10,5,${alpha})`; x.fillRect(pad, pad, w - 2 * pad, h - 2 * pad); return c; }

// pencil and paper offcuts lying on the table in front of the book
export function drawProps() {
  const p = new Paper(36, 13, hashStr('props'), 30), S = { rim: 0.04, sh: 0, jit: 0.02 };
  const rot = (pts, cx, cy, a) => pts.map(q => [cx + q[0] * Math.cos(a) - q[1] * Math.sin(a), cy + q[0] * Math.sin(a) + q[1] * Math.cos(a)]);
  const pc = (pts, col, o) => p.poly(rot(pts, 8.6, 6.4, -0.2), col, { rim: 0.02, sh: 0, jit: 0.004, ...o });
  pc([[-5.6, -0.36], [3.6, -0.36], [3.6, 0.36], [-5.6, 0.36]], '#F2C230'); pc([[-5.6, -0.12], [3.6, -0.12], [3.6, 0.12], [-5.6, 0.12]], '#F8D95A', { grad: 0 });
  pc([[3.6, -0.36], [4.9, -0.1], [4.9, 0.1], [3.6, 0.36]], '#E8C99A'); pc([[4.55, -0.17], [5.2, 0], [4.55, 0.17]], '#3a3a3a');
  pc([[-6.1, -0.38], [-5.6, -0.38], [-5.6, 0.38], [-6.1, 0.38]], '#B9BCC2'); pc([[-7.0, -0.36], [-6.1, -0.36], [-6.1, 0.36], [-7.0, 0.36]], '#F29BB2');
  p.poly(rot([[-1.6, -1.1], [1.9, -0.7], [0.2, 1.3]], 21.4, 8.2, 0.3), '#D9482F', S); p.poly(rot([[-1.5, -0.5], [1.6, -0.6], [1.4, 0.5], [-1.3, 0.7]], 26.4, 4.4, -0.25), '#F2C14A', S);
  p.poly(curve([[28.6, 8.2], [30.2, 10.4], [32.6, 10.0], [33.4, 8.0], [31.4, 8.8], [30.0, 7.6]], 4), '#2E9C97', S); p.poly(rot([[-0.9, -1.2], [1.1, -0.9], [0.3, 1.2], [-1.2, 0.6]], 17.6, 3.6, 0.5), '#F6D7B0', S);
  p.poly(curve([[2.4, 2.4], [3.6, 4.0], [5.6, 3.6], [5.0, 2.2], [3.6, 2.6]], 4), '#6FA773', S); p.poly(rot([[-0.5, -0.5], [0.6, -0.4], [0.1, 0.6]], 24.2, 9.6, 1.0), '#8A4FA8', S); p.poly(rot([[-0.45, -0.4], [0.5, -0.45], [0.2, 0.5]], 14.4, 9.8, 0.2), '#1F78B4', S);
  return p.finish({ ao: 0 });
}
