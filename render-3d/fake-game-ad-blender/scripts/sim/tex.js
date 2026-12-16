import * as THREE from 'three';

let _s = 1234567;
export function seed(n) { _s = n >>> 0; }
export function rnd() {
  _s = (_s + 0x6D2B79F5) >>> 0;
  let t = _s;
  t = Math.imul(t ^ (t >>> 15), t | 1);
  t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
}
export const R = (a, b) => a + (b - a) * rnd();

export function cv(w, h) { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; }
export function mkTex(c, { repeat = false, srgb = true, aniso = 8 } = {}) {
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  t.anisotropy = aniso;
  if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.needsUpdate = true;
  return t;
}
function noiseFill(g, w, h, amp) {
  const id = g.getImageData(0, 0, w, h), d = id.data;
  for (let i = 0; i < d.length; i += 4) { const n = (rnd() - 0.5) * amp; d[i] += n; d[i + 1] += n; d[i + 2] += n; }
  g.putImageData(id, 0, 0);
}
function blob(g, S, x, y, r, c0) {
  const draw = (ox, oy) => {
    const gr = g.createRadialGradient(x + ox, y + oy, 0, x + ox, y + oy, r);
    gr.addColorStop(0, c0); gr.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = gr; g.fillRect(x + ox - r, y + oy - r, 2 * r, 2 * r);
  };
  draw(0, 0);
  if (x - r < 0) draw(S, 0); if (x + r > S) draw(-S, 0);
  if (y - r < 0) draw(0, S); if (y + r > S) draw(0, -S);
}
function crack(g, x, y, ang, len, wd, depth) {
  g.beginPath(); g.moveTo(x, y);
  let cx = x, cy = y; const segs = Math.max(2, Math.floor(len / 10));
  const branches = [];
  for (let i = 0; i < segs; i++) {
    ang += R(-0.55, 0.55); cx += Math.cos(ang) * 10; cy += Math.sin(ang) * 10; g.lineTo(cx, cy);
    if (depth < 2 && rnd() < 0.09) branches.push([cx, cy, ang + R(-1.3, 1.3)]);
  }
  g.strokeStyle = 'rgba(40,41,46,0.7)'; g.lineWidth = wd; g.lineJoin = 'round'; g.stroke();
  g.strokeStyle = 'rgba(190,192,198,0.18)'; g.lineWidth = Math.max(1, wd * 0.5);
  g.save(); g.translate(1.5, 1.5); g.stroke(); g.restore();
  for (const b of branches) crack(g, b[0], b[1], b[2], len * 0.45, wd * 0.7, depth + 1);
}

export function asphaltCanvas(S = 2048) {
  seed(77);
  const c = cv(S, S), g = c.getContext('2d', { willReadFrequently: true }); const k = S / 1024;
  g.fillStyle = '#a3a5ab'; g.fillRect(0, 0, S, S);
  for (let i = 0; i < 110; i++) blob(g, S, R(0, S), R(0, S), R(60, 300) * k, rnd() < 0.5 ? 'rgba(60,62,68,0.07)' : 'rgba(215,217,222,0.07)');
  // repair patches
  for (let i = 0; i < 6; i++) {
    const x = R(0, S * 0.9), y = R(0, S * 0.9), w = R(90, 260) * k, h = R(90, 320) * k;
    g.fillStyle = `rgba(${70 + R(0, 18)},${72 + R(0, 18)},${78 + R(0, 18)},0.22)`; g.fillRect(x, y, w, h);
    g.strokeStyle = 'rgba(30,30,34,0.25)'; g.lineWidth = 1.5 * k; g.strokeRect(x, y, w, h);
  }
  noiseFill(g, S, S, 40);
  // oil / tire smears
  for (const fx of [0.36, 0.64]) for (let i = 0; i < 8; i++) blob(g, S, S * fx + R(-30, 30) * k, R(0, S), R(40, 110) * k, 'rgba(30,30,34,0.07)');
  // cracks
  for (let i = 0; i < 9; i++) crack(g, R(0, S), R(0, S), R(0, 6.28), R(120, 420) * k, R(0.8, 2.0) * k, 0);
  // yellow double line
  const lx = [S / 2 - 12 * k, S / 2 + 12 * k];
  for (const x of lx) { g.fillStyle = '#d9b42c'; g.fillRect(x - 4 * k, 0, 8 * k, S); }
  for (let i = 0; i < 2600; i++) {
    const x = lx[rnd() < 0.5 ? 0 : 1] + R(-4, 4) * k, y = R(0, S);
    g.fillStyle = `rgba(${105 + R(0, 25)},${107 + R(0, 25)},${112 + R(0, 25)},${R(0.5, 0.95)})`;
    g.fillRect(x, y, R(2, 6) * k, R(3, 22) * k);
  }
  g.fillStyle = 'rgba(30,30,30,0.10)'; for (const x of lx) g.fillRect(x - 5 * k, 0, 10 * k, S);
  noiseFill(g, S, S, 14);
  return c;
}
export function concreteCanvas(S = 512) {
  seed(91);
  const c = cv(S, S), g = c.getContext('2d', { willReadFrequently: true });
  g.fillStyle = '#b4b6bb'; g.fillRect(0, 0, S, S);
  for (let i = 0; i < 30; i++) blob(g, S, R(0, S), R(0, S), R(30, 140), rnd() < 0.5 ? 'rgba(60,62,68,0.14)' : 'rgba(240,240,245,0.12)');
  noiseFill(g, S, S, 26);
  g.strokeStyle = 'rgba(50,52,58,0.55)'; g.lineWidth = 3;
  for (let y = 0; y < S; y += S / 4) { g.beginPath(); g.moveTo(0, y); g.lineTo(S, y); g.stroke(); }
  g.beginPath(); g.moveTo(0, 0); g.lineTo(0, S); g.stroke();
  for (let i = 0; i < 5; i++) crack(g, R(0, S), R(0, S), R(0, 6.28), R(40, 120), R(1, 2), 0);
  return c;
}
export function barrelCanvas() {
  seed(33);
  const w = 256, h = 256, c = cv(w, h), g = c.getContext('2d', { willReadFrequently: true });
  const gr = g.createLinearGradient(0, 0, 0, h);
  gr.addColorStop(0, '#d9343a'); gr.addColorStop(1, '#c42a30');
  g.fillStyle = gr; g.fillRect(0, 0, w, h);
  // vertical streaks
  for (let i = 0; i < 40; i++) { g.fillStyle = `rgba(${rnd() < 0.5 ? '120,10,16' : '255,120,120'},${R(0.04, 0.12)})`; g.fillRect(R(0, w), 0, R(2, 9), h); }
  noiseFill(g, w, h, 20);
  // ribs (rings run across u) at v positions
  for (const v of [0.12, 0.5, 0.88]) {
    const y = v * h;
    g.fillStyle = 'rgba(105,12,18,0.95)'; g.fillRect(0, y - 9, w, 18);
    g.fillStyle = 'rgba(255,150,150,0.45)'; g.fillRect(0, y - 9, w, 3);
    g.fillStyle = 'rgba(40,0,4,0.55)'; g.fillRect(0, y + 6, w, 3);
  }
  // scratches / wear
  for (let i = 0; i < 70; i++) { g.strokeStyle = `rgba(255,205,200,${R(0.08, 0.25)})`; g.lineWidth = R(0.5, 1.5); const x = R(0, w), y = R(0, h); g.beginPath(); g.moveTo(x, y); g.lineTo(x + R(-14, 14), y + R(-5, 5)); g.stroke(); }
  return c;
}
export function windowCanvas() {
  seed(5);
  const S = 256, c = cv(S, S), g = c.getContext('2d');
  g.fillStyle = '#c6ced9'; g.fillRect(0, 0, S, S);
  const cols = 6, rows = 8, cw = S / cols, ch = S / rows;
  const glass = ['#3f6591', '#547fae', '#7aa3cb', '#2f5078', '#98bddb', '#6a8fb5'];
  for (let r = 0; r < rows; r++) for (let q = 0; q < cols; q++) {
    const x = q * cw + cw * 0.14, y = r * ch + ch * 0.16, w = cw * 0.72, h = ch * 0.66;
    const gg = g.createLinearGradient(x, y, x + w, y + h);
    const a = glass[(rnd() * glass.length) | 0];
    gg.addColorStop(0, a); gg.addColorStop(1, '#3f5978');
    g.fillStyle = rnd() < 0.05 ? '#f0dba6' : gg; g.fillRect(x, y, w, h);
    g.fillStyle = 'rgba(255,255,255,0.18)'; g.fillRect(x, y, w, 2);
  }
  g.fillStyle = 'rgba(70,80,95,0.35)';
  for (let r = 0; r <= rows; r++) g.fillRect(0, r * ch - 1, S, 2);
  return c;
}
export function atlasCanvas() {
  seed(202);
  const S = 256, atlas = cv(S * 3, S), ag = atlas.getContext('2d');
  const cell = () => { const c = cv(S, S); return [c, c.getContext('2d')]; };
  const lump = (g, n, rmin, rmax, spread, a) => {
    for (let i = 0; i < n; i++) {
      const ang = R(0, 6.283), d = Math.sqrt(rnd()) * spread * S, x = S / 2 + Math.cos(ang) * d, y = S / 2 + Math.sin(ang) * d, r = R(rmin, rmax) * S;
      const gr = g.createRadialGradient(x, y, 0, x, y, r);
      gr.addColorStop(0, `rgba(255,255,255,${a})`); gr.addColorStop(1, 'rgba(255,255,255,0)');
      g.fillStyle = gr; g.beginPath(); g.arc(x, y, r, 0, 6.283); g.fill();
    }
  };
  const edge = (g) => {
    g.globalCompositeOperation = 'destination-in';
    const gr = g.createRadialGradient(S / 2, S / 2, S * 0.2, S / 2, S / 2, S * 0.5);
    gr.addColorStop(0, 'rgba(0,0,0,1)'); gr.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = gr; g.fillRect(0, 0, S, S); g.globalCompositeOperation = 'source-over';
  };
  // fire: lumpy hot cloud
  let [c, g] = cell();
  lump(g, 70, 0.1, 0.24, 0.26, 0.16);
  let gr = g.createRadialGradient(S / 2, S / 2, 0, S / 2, S / 2, S * 0.3);
  gr.addColorStop(0, 'rgba(255,255,255,0.8)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, S, S); edge(g); ag.drawImage(c, 0, 0);
  // smoke: bigger softer lumps
  [c, g] = cell(); lump(g, 90, 0.1, 0.26, 0.3, 0.09); edge(g); ag.drawImage(c, S, 0);
  // glow
  [c, g] = cell();
  gr = g.createRadialGradient(S / 2, S / 2, 0, S / 2, S / 2, S / 2);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.18, 'rgba(255,255,255,0.65)'); gr.addColorStop(0.5, 'rgba(255,255,255,0.16)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, S, S); ag.drawImage(c, S * 2, 0);
  return atlas;
}
export function streakCanvas() {
  const w = 64, h = 256, c = cv(w, h), g = c.getContext('2d');
  const id = g.createImageData(w, h), d = id.data;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const v = 1 - y / (h - 1); // canvas y=0 is top -> texture v=1 (head)
    const dx = (x / (w - 1) - 0.5) * 2;
    const along = Math.pow(v, 1.5) * (v > 0.9 ? Math.max(0, 1 - (v - 0.9) / 0.1) ** 0.6 : 1);
    const core = Math.exp(-(dx * dx) / 0.05), halo = Math.exp(-(dx * dx) / 0.42);
    const a = Math.min(1, along * (core + halo * 0.55));
    const i = (y * w + x) * 4;
    d[i] = 255; d[i + 1] = Math.min(255, 170 + 85 * core); d[i + 2] = Math.min(255, 40 + 190 * core * core);
    d[i + 3] = a * 255;
  }
  g.putImageData(id, 0, 0);
  return c;
}
export function ringCanvas() {
  const S = 256, c = cv(S, S), g = c.getContext('2d');
  const gr = g.createRadialGradient(S / 2, S / 2, S * 0.28, S / 2, S / 2, S * 0.5);
  gr.addColorStop(0, 'rgba(255,255,255,0)'); gr.addColorStop(0.7, 'rgba(255,255,255,0.9)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, S, S);
  return c;
}
export function scorchCanvas() {
  seed(9);
  const S = 256, c = cv(S, S), g = c.getContext('2d');
  for (let i = 0; i < 30; i++) {
    const a = R(0, 6.28), d = R(0, 0.25) * S, x = S / 2 + Math.cos(a) * d, y = S / 2 + Math.sin(a) * d, r = R(0.12, 0.3) * S;
    const gr = g.createRadialGradient(x, y, 0, x, y, r); gr.addColorStop(0, 'rgba(10,8,8,0.35)'); gr.addColorStop(1, 'rgba(10,8,8,0)');
    g.fillStyle = gr; g.beginPath(); g.arc(x, y, r, 0, 6.28); g.fill();
  }
  return c;
}
export function numberCanvas(text, { w = 256, h = 160, size = 120, fill = '#ffffff', stroke = '#2a0a0c', sw = 16 } = {}) {
  const c = cv(w, h), g = c.getContext('2d');
  g.font = `700 ${size}px Poppins, sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.lineJoin = 'round'; g.strokeStyle = stroke; g.lineWidth = sw; g.strokeText(text, w / 2, h / 2 + size * 0.04);
  g.fillStyle = fill; g.fillText(text, w / 2, h / 2 + size * 0.04);
  return c;
}
export function gateCanvas(text, neg) {
  const w = 384, h = 320, c = cv(w, h), g = c.getContext('2d');
  const base = neg ? [255, 70, 70] : [70, 190, 255];
  let gr = g.createLinearGradient(0, 0, 0, h);
  gr.addColorStop(0, `rgba(${base},0.34)`); gr.addColorStop(1, `rgba(${base},0.12)`);
  g.fillStyle = gr; g.fillRect(0, 0, w, h);
  gr = g.createLinearGradient(0, 0, w, h);
  gr.addColorStop(0, 'rgba(255,255,255,0.0)'); gr.addColorStop(0.45, 'rgba(255,255,255,0.20)'); gr.addColorStop(0.55, 'rgba(255,255,255,0.0)');
  g.fillStyle = gr; g.fillRect(0, 0, w, h);
  g.fillStyle = neg ? 'rgba(255,190,190,0.95)' : 'rgba(190,240,255,0.95)';
  g.fillRect(0, 0, w, 10); g.fillRect(0, h - 10, w, 10);
  g.font = '700 170px Poppins, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.lineJoin = 'round'; g.lineWidth = 20; g.strokeStyle = neg ? 'rgba(90,10,14,0.85)' : 'rgba(10,40,100,0.85)';
  g.strokeText(text, w / 2, h / 2 + 8); g.fillStyle = '#fff'; g.fillText(text, w / 2, h / 2 + 8);
  return c;
}
