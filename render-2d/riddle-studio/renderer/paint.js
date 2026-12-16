/* paint.js: the painted riddle look. Deep night colours, light pools around whatever matters, stone and metal that
   catch the light, water that mirrors the room, hand-lettered words that boil a little, a vignette and film grain.
   Everything is drawn on one <canvas> with the 2D API, rebuilt from the frame number alone, so frames render in any
   order on any number of Chrome workers.

   A riddle's scenes/scenes.js uses it like this:
     const P = Paint;
     function S_gold(ctx, t, T, sh, f) {          // one function per shot in shots.json; t = seconds into it, T = its length
       const b = sh.beats;                          // beat name -> seconds into the shot (plan.py times them to spoken words)
       const c = P.cam(ctx, P.drift(t, T, [190, 1010, 2.0], [190, 990, 2.15]));   // world camera: x, y, zoom
       drawRoom(ctx, f);                            // the world, in 1080x1920 world pixels
       P.guardian(ctx, 190, 1290, 430, { metal: "gold", eyes: P.pop(t, b.says) });
       P.screen(ctx);                               // back to screen pixels for overlays
       P.hand(ctx, "THE WAY OUT IS NOT MY DOOR.", P.W * 0.5, P.H * 0.2, { size: 92, k: P.pop(t, b.way) });
     }
   World units are pixels of the 1080x1920 frame at zoom 1; y grows downward. On the 7:8 X cut every camera zooms out
   (FIT.zoom) and lifts (FIT.lift) so the same world fits; tune one shot with window.FIT78 = {S_name: {zoom, lift, dx}}.
   Overlays use P.W, P.H and P.U (1 on 9:16, about 0.87 on 7:8), so they re-flow on both sizes. */
(function () {
  "use strict";
  const PLAN = window.PLAN || { size: [1080, 1920], fps: 30, shots: [] };
  const W = PLAN.size[0], H = PLAN.size[1], FPS = PLAN.fps || 30;
  const WIDE = H / W < 1.6;
  const U = Math.min(W / 1080, (H / 1920) * 1.45);
  const FIT = { zoom: 0.74, lift: 40 };
  const HAND = "'Amatic SC', 'Segoe Print', 'Comic Sans MS', cursive";
  /* Lettering families. A world sets window.LETTERING = "fell" (storybook print) or keeps "hand" (hand-lettered);
     one call can pass { font: "fell" }. Fell has one weight, so weights are ignored for it. */
  const FONTS = { hand: HAND, fell: "'IM Fell English SC', Georgia, 'Times New Roman', serif" };
  const fam = (o) => FONTS[(o && o.font) || window.LETTERING || "hand"] || (o && o.font) || HAND;
  const wt = (o, w) => (fam(o) === FONTS.fell ? 400 : (w || 700));

  // ---------------------------------------------------------------- the palette: night blues, bone, one warm light
  const PAL = {
    ink: "#071019", night: "#0b1722", deep: "#10202e", stone: "#1b3346", stone2: "#24425a", stone3: "#33586f",
    fog: "#9fbccb", moon: "#dfe9ee", bone: "#ece6da", paper: "#f3eee3", grey: "#8d949a",
    water: "#0e3a47", water2: "#1b5f6c", foam: "#cfe8ec", warm: "#f2c27a", ember: "#e08a3c", red: "#c2412d", green: "#7fb069",
  };
  /* The look: "bright" (default: daylight storybook colours, dark ink lettering with a cream outline, clear water,
     cream dips between shots) or "dark" (night scenes, bone lettering, light pools in darkness). A world sets
     window.THEME = "dark" at the top of its scenes.js to keep the night look. */
  const BRIGHT = () => (window.THEME || "bright") !== "dark";
  PAL.ink2 = "#2b1d14"; PAL.cream = "#fff8ea";
  const METAL = {
    gold: { dark: "#3d2a0a", base: "#a87b26", mid: "#c99a3d", light: "#f3d98c", glint: "#fff4cf", eye: "#fff1c9" },
    silver: { dark: "#262d34", base: "#7d8892", mid: "#a5b0b9", light: "#e7eef2", glint: "#ffffff", eye: "#e9f6ff" },
    bronze: { dark: "#2c1309", base: "#80472a", mid: "#a2603a", light: "#e0a47a", glint: "#ffe2c8", eye: "#ffe0c4" },
    stone: { dark: "#16222b", base: "#4a5a64", mid: "#617582", light: "#9db0bb", glint: "#d8e4ea", eye: "#e9f6ff" },
  };

  // ---------------------------------------------------------------- math
  const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, k) => a + (b - a) * k;
  const sm = (k) => { k = clamp(k); return k * k * (3 - 2 * k); };
  const ease = {
    sine: (k) => 0.5 - 0.5 * Math.cos(Math.PI * clamp(k)),
    in: (k) => clamp(k) ** 2, out: (k) => 1 - (1 - clamp(k)) ** 2,
    inout: (k) => { k = clamp(k); return k < 0.5 ? 2 * k * k : 1 - 2 * (1 - k) ** 2; },
  };
  const backOut = (k, s = 1.7) => { k = clamp(k) - 1; return 1 + (s + 1) * k ** 3 + s * k ** 2; };
  /** 0 before t0, then an overshooting 0 -> 1 over d seconds; 1 when t0 is missing (drawn from the shot's start). */
  const pop = (t, t0, d = 0.32) => (t0 === undefined || t0 === null) ? 1 : t < t0 ? 0 : backOut((t - t0) / d);
  /** a plain 0 -> 1 ramp from t0 over d seconds */
  const prog = (t, t0, d = 0.5) => (t0 === undefined || t0 === null) ? 1 : clamp((t - t0) / d);
  function rng(seed) {
    let a = (seed * 2654435761) >>> 0 || 1;
    return () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }
  /** smooth 1D value noise in -1..1 */
  function noise(x, seed = 0) {
    const i = Math.floor(x), f = x - i, h = (n) => { const s = Math.sin((n + seed * 101.3) * 127.1) * 43758.5453; return (s - Math.floor(s)) * 2 - 1; };
    return lerp(h(i), h(i + 1), f * f * (3 - 2 * f));
  }
  const mk = (w, h) => { const c = document.createElement("canvas"); c.width = Math.ceil(w); c.height = Math.ceil(h); return c; };
  const TEX = {};
  /** A picture drawn once per page and reused every frame (stone walls, grain, streak textures). */
  function tex(name, w, h, draw) { if (!TEX[name]) { const c = mk(w, h); draw(c.getContext("2d"), w, h); TEX[name] = c; } return TEX[name]; }
  function rgba(hex, a) { const n = parseInt(hex.slice(1), 16); return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`; }
  function mix(h1, h2, k) {
    const a = parseInt(h1.slice(1), 16), b = parseInt(h2.slice(1), 16);
    const c = (s) => Math.round(lerp((a >> s) & 255, (b >> s) & 255, k));
    return "#" + ((1 << 24) + (c(16) << 16) + (c(8) << 8) + c(0)).toString(16).slice(1);
  }

  // ---------------------------------------------------------------- camera
  let CAM = { x: 540, y: 960, z: 1, r: 0 };
  /** A camera moving from a = [x, y, zoom] to b over the shot, eased. */
  function drift(t, T, a, b, e = ease.sine) {
    const k = e(T > 0 ? t / T : 1);
    return { x: lerp(a[0], b[0], k), y: lerp(a[1], b[1], k), z: a[2] * Math.pow(b[2] / a[2], k), r: lerp(a[3] || 0, b[3] || 0, k) };
  }
  const shake = (c, t, t0, amt = 12) => t < t0 ? c : Object.assign({}, c, { x: c.x + amt * Math.sin((t - t0) * 71) * Math.exp(-(t - t0) * 6), y: c.y + amt * Math.cos((t - t0) * 53) * Math.exp(-(t - t0) * 6) });
  function fit(c) {
    if (!WIDE) return c;
    const o = (window.FIT78 && window.FIT78[window.SHOT]) || {};
    const z = c.z * (o.zoom || FIT.zoom) * (W / 1080);
    return { x: c.x + (o.dx || 0), y: c.y + (o.lift !== undefined ? o.lift : FIT.lift) / z, z, r: c.r };
  }
  /** Set the world camera (an object from drift(), or [x, y, zoom]); returns the fitted camera. */
  function cam(ctx, c) {
    if (Array.isArray(c)) c = { x: c[0], y: c[1], z: c[2] || 1, r: 0 };
    c = fit(Object.assign({ r: 0 }, c));
    CAM = c;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.translate(W / 2, H / 2); ctx.rotate((c.r || 0) * Math.PI / 180); ctx.scale(c.z, c.z); ctx.translate(-c.x, -c.y);
    return c;
  }
  const screen = (ctx) => ctx.setTransform(1, 0, 0, 1, 0, 0);
  /** where a world point lands on screen with the current camera */
  const toScreen = (x, y) => [W / 2 + (x - CAM.x) * CAM.z, H / 2 + (y - CAM.y) * CAM.z];
  const toWorld = (sx, sy) => [CAM.x + (sx - W / 2) / CAM.z, CAM.y + (sy - H / 2) / CAM.z];
  /** the world rectangle the camera sees, with a margin */
  function view(m = 0) { const [x0, y0] = toWorld(-m, -m), [x1, y1] = toWorld(W + m, H + m); return { x0, y0, x1, y1 }; }

  // ---------------------------------------------------------------- light
  /** a soft round light: additive, so it brightens what's under it */
  function glow(ctx, x, y, r, color, a = 0.5) {
    if (a <= 0 || r <= 0) return;
    ctx.save(); ctx.globalCompositeOperation = "lighter";
    const g = ctx.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, rgba(color, a)); g.addColorStop(0.35, rgba(color, a * 0.45)); g.addColorStop(1, rgba(color, 0));
    ctx.fillStyle = g; ctx.fillRect(x - r, y - r, 2 * r, 2 * r); ctx.restore();
  }
  /** Darkness over the whole frame with soft holes where the lights are (screen space; lights in world units).
      lights: [{x, y, r, k}] with k 0..1 how open the hole is. The look of the format: you see what the light shows. */
  function darkness(ctx, lights, a = 0.72, color = PAL.ink) {
    if (a <= 0) return;
    const d = tex("__dark", W, H, () => {}), x = d.getContext("2d");
    x.setTransform(1, 0, 0, 1, 0, 0); x.globalCompositeOperation = "source-over"; x.clearRect(0, 0, W, H);
    x.fillStyle = rgba(color, a); x.fillRect(0, 0, W, H);
    x.globalCompositeOperation = "destination-out";
    for (const L of lights || []) {
      if (!L || (L.k !== undefined && L.k <= 0)) continue;
      const [sx, sy] = toScreen(L.x, L.y), r = L.r * CAM.z, k = L.k === undefined ? 1 : clamp(L.k);
      const g = x.createRadialGradient(sx, sy, r * (L.soft !== undefined ? 1 - L.soft : 0.35), sx, sy, r);
      g.addColorStop(0, `rgba(0,0,0,${k})`); g.addColorStop(1, "rgba(0,0,0,0)");
      x.fillStyle = g; x.fillRect(sx - r, sy - r, 2 * r, 2 * r);
    }
    ctx.save(); screen(ctx); ctx.drawImage(d, 0, 0); ctx.restore();
  }
  function vignette(ctx, a = 0.55) {
    ctx.save(); screen(ctx);
    const r = Math.hypot(W, H) * 0.62, g = ctx.createRadialGradient(W / 2, H * 0.47, r * 0.42, W / 2, H * 0.47, r);
    const vc = BRIGHT() ? "110,72,36" : "4,9,14", va = BRIGHT() ? a * 0.45 : a;
    g.addColorStop(0, `rgba(${vc},0)`); g.addColorStop(1, `rgba(${vc},${va})`);
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H); ctx.restore();
  }
  /** a beam of light from (x, y0) down to y1, top width w0, bottom width w1 (world units) */
  function shaft(ctx, x, y0, y1, w0, w1, a = 0.16, color = PAL.moon, lean = 0) {
    ctx.save(); ctx.globalCompositeOperation = "lighter";
    const g = ctx.createLinearGradient(0, y0, 0, y1);
    g.addColorStop(0, rgba(color, a)); g.addColorStop(0.7, rgba(color, a * 0.55)); g.addColorStop(1, rgba(color, 0));
    ctx.fillStyle = g; ctx.beginPath();
    ctx.moveTo(x - w0 / 2, y0); ctx.lineTo(x + w0 / 2, y0); ctx.lineTo(x + lean + w1 / 2, y1); ctx.lineTo(x + lean - w1 / 2, y1); ctx.closePath(); ctx.fill();
    // a soft core
    const g2 = ctx.createLinearGradient(x - w1 / 2, 0, x + w1 / 2, 0);
    g2.addColorStop(0, rgba(color, 0)); g2.addColorStop(0.5, rgba(color, a * 0.5)); g2.addColorStop(1, rgba(color, 0));
    ctx.globalAlpha = 0.6; ctx.fillStyle = g2; ctx.fill(); ctx.restore();
  }
  /** god rays fanning out from a point (a door opening, a window): n rays, spread in radians, toward angle dir */
  function rays(ctx, x, y, dir, spread, len, a = 0.25, color = PAL.warm, t = 0, n = 9, seed = 3) {
    if (a <= 0) return;
    const R = rng(seed);
    ctx.save(); ctx.globalCompositeOperation = "lighter";
    for (let i = 0; i < n; i++) {
      const ang = dir + (i / (n - 1) - 0.5) * spread + 0.02 * Math.sin(t * 0.7 + i), w = (0.02 + R() * 0.05) * (1 + 0.25 * Math.sin(t * 1.3 + i * 2));
      const L = len * (0.6 + R() * 0.4), g = ctx.createLinearGradient(x, y, x + Math.cos(ang) * L, y + Math.sin(ang) * L);
      g.addColorStop(0, rgba(color, a * (0.5 + R() * 0.5))); g.addColorStop(1, rgba(color, 0));
      ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(x, y);
      ctx.lineTo(x + Math.cos(ang - w) * L, y + Math.sin(ang - w) * L); ctx.lineTo(x + Math.cos(ang + w) * L, y + Math.sin(ang + w) * L); ctx.closePath(); ctx.fill();
    }
    ctx.restore();
  }
  /** dust or droplets drifting in a light beam: n specks inside the box, moving with time */
  function motes(ctx, x0, y0, x1, y1, t, n = 40, seed = 7, color = PAL.moon, a = 0.5, fall = 0) {
    const R = rng(seed);
    ctx.save(); ctx.globalCompositeOperation = "lighter";
    for (let i = 0; i < n; i++) {
      const bx = R(), by = R(), sp = 0.3 + R(), s = 1.2 + R() * 2.6, ph = R() * 10;
      const x = x0 + ((bx * (x1 - x0) + 14 * Math.sin(t * 0.4 * sp + ph)) % (x1 - x0));
      let y = y0 + by * (y1 - y0) + (fall ? (t * fall * sp) : 10 * Math.sin(t * 0.3 * sp + ph * 2));
      y = y0 + (((y - y0) % (y1 - y0)) + (y1 - y0)) % (y1 - y0);
      const tw = 0.5 + 0.5 * Math.sin(t * 2 * sp + ph);
      ctx.fillStyle = rgba(color, a * tw); ctx.beginPath(); ctx.arc(x, y, s, 0, 7); ctx.fill();
    }
    ctx.restore();
  }

  // ---------------------------------------------------------------- stone
  /** A big stone-block wall texture (drawn once): rows of blocks with chipped mortar, damp streaks and grit. */
  function stoneTex(name, w, h, o = {}) {
    return tex(name, w, h, (x) => {
      const R = rng(o.seed || 11), bh = o.block || 92, base = o.color || PAL.stone, hi = o.light || PAL.stone2, lo = o.dark || PAL.deep;
      x.fillStyle = lo; x.fillRect(0, 0, w, h);
      for (let row = 0, y = 0; y < h; row++, y += bh) {
        let xx = -R() * 120 - (row % 2) * 70;
        while (xx < w) {
          const bw = (o.wide || 170) * (0.7 + R() * 0.7), k = R();
          const g = x.createLinearGradient(0, y, 0, y + bh);
          g.addColorStop(0, mix(base, hi, 0.25 + k * 0.4)); g.addColorStop(1, mix(base, lo, 0.25 + k * 0.3));
          x.fillStyle = g;
          const m = 4 + R() * 3;
          x.beginPath();
          x.moveTo(xx + m, y + m + R() * 2); x.lineTo(xx + bw - m, y + m + R() * 2); x.lineTo(xx + bw - m - R() * 3, y + bh - m); x.lineTo(xx + m + R() * 3, y + bh - m - R() * 2); x.closePath(); x.fill();
          x.fillStyle = rgba(PAL.moon, 0.05 + R() * 0.05); x.fillRect(xx + m, y + m, bw - 2 * m, 3);   // top edge catches light
          for (let i = 0; i < 6; i++) { x.fillStyle = rgba(R() < 0.5 ? lo : hi, 0.12 + R() * 0.12); x.beginPath(); x.arc(xx + R() * bw, y + R() * bh, 2 + R() * 12, 0, 7); x.fill(); }
          xx += bw;
        }
      }
      // grit
      const im = x.getImageData(0, 0, w, h), d = im.data;
      for (let i = 0; i < d.length; i += 4) { const v = (R() - 0.5) * 22; d[i] += v; d[i + 1] += v; d[i + 2] += v; }
      x.putImageData(im, 0, 0);
      // damp streaks running down
      for (let i = 0; i < (o.streaks || 26); i++) {
        const sx = R() * w, sy = R() * h * 0.6, len = 200 + R() * 700, g = x.createLinearGradient(0, sy, 0, sy + len);
        g.addColorStop(0, rgba(lo, 0)); g.addColorStop(0.3, rgba(lo, 0.28)); g.addColorStop(1, rgba(lo, 0));
        x.fillStyle = g; x.fillRect(sx, sy, 6 + R() * 26, len);
      }
    });
  }
  /** draw a texture over a world rectangle */
  function wall(ctx, texCanvas, x0, y0, x1, y1) { ctx.drawImage(texCanvas, x0, y0, x1 - x0, y1 - y0); }

  /** An arched doorway in a wall: x = centre, y0 = top of the arch, y1 = the floor. open 0..1 slides the stone door
      down into the floor; light 0..1 fills it with daylight (warm) from the other side. */
  function door(ctx, x, y0, y1, w, o = {}) {
    const r = w / 2, open = clamp(o.open || 0), light = clamp(o.light || 0), fr = o.frame || 26;
    const arch = (c, rr, top) => { c.beginPath(); c.moveTo(x - rr, y1); c.lineTo(x - rr, top + rr); c.arc(x, top + rr, rr, Math.PI, 0); c.lineTo(x + rr, y1); c.closePath(); };
    ctx.save();
    // the carved frame
    arch(ctx, r + fr, y0 - fr);
    const gf = ctx.createLinearGradient(x - r - fr, 0, x + r + fr, 0);
    gf.addColorStop(0, PAL.stone2); gf.addColorStop(0.5, PAL.stone3); gf.addColorStop(1, PAL.stone);
    ctx.fillStyle = gf; ctx.fill();
    ctx.strokeStyle = rgba(PAL.ink, 0.6); ctx.lineWidth = 4; ctx.stroke();
    // the opening
    arch(ctx, r, y0);
    const gi = ctx.createLinearGradient(0, y0, 0, y1);
    gi.addColorStop(0, "#04090d"); gi.addColorStop(1, "#0a141c");
    ctx.fillStyle = gi; ctx.fill();
    if (light > 0) {
      ctx.save(); arch(ctx, r, y0); ctx.clip();
      const gl = ctx.createRadialGradient(x, y1 - (y1 - y0) * 0.45, 10, x, y1 - (y1 - y0) * 0.45, (y1 - y0) * 0.8);
      gl.addColorStop(0, rgba("#fff6df", light)); gl.addColorStop(0.5, rgba(PAL.warm, light * 0.9)); gl.addColorStop(1, rgba(PAL.ember, light * 0.5));
      ctx.fillStyle = gl; ctx.fillRect(x - r, y0, w, y1 - y0); ctx.restore();
    }
    // the stone slab, sliding down
    if (open < 1) {
      ctx.save(); arch(ctx, r - 6, y0 + 6); ctx.clip();
      const sy = y0 + (y1 - y0) * ease.inout(open);
      const gs = ctx.createLinearGradient(x - r, 0, x + r, 0);
      gs.addColorStop(0, mix(PAL.stone, PAL.deep, 0.4)); gs.addColorStop(0.5, PAL.stone); gs.addColorStop(1, mix(PAL.stone, PAL.deep, 0.6));
      ctx.fillStyle = gs; ctx.fillRect(x - r, sy, w, y1 - y0);
      ctx.strokeStyle = rgba(PAL.ink, 0.35); ctx.lineWidth = 3;
      for (let i = 1; i < 4; i++) { ctx.beginPath(); ctx.moveTo(x - r, sy + i * (y1 - y0) / 4); ctx.lineTo(x + r, sy + i * (y1 - y0) / 4); ctx.stroke(); }
      if (light > 0 && open > 0) { ctx.fillStyle = rgba("#fff6df", light); ctx.fillRect(x - r, sy - 5, w, 5); }
      ctx.restore();
    }
    // keystone
    ctx.fillStyle = PAL.stone3; ctx.beginPath();
    ctx.moveTo(x - 24, y0 - fr - 6); ctx.lineTo(x + 24, y0 - fr - 6); ctx.lineTo(x + 16, y0 + 18); ctx.lineTo(x - 16, y0 + 18); ctx.closePath(); ctx.fill();
    if (o.emblem) emblem(ctx, o.emblem, x, y0 - fr - 46, 30, METAL[o.metal || "gold"], o.emblemGlow || 0);
    ctx.restore();
  }
  /** a small metal sign: sun | moon | star | key | eye */
  function emblem(ctx, kind, x, y, r, M, glowK = 0) {
    ctx.save();
    const g = ctx.createLinearGradient(x - r, y - r, x + r, y + r);
    g.addColorStop(0, M.light); g.addColorStop(0.5, M.base); g.addColorStop(1, M.dark);
    ctx.fillStyle = g; ctx.strokeStyle = M.dark; ctx.lineWidth = 3;
    ctx.beginPath();
    if (kind === "sun") {
      for (let i = 0; i < 16; i++) { const a = i * Math.PI / 8, rr = i % 2 ? r * 0.72 : r; ctx.lineTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr); }
      ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.beginPath(); ctx.arc(x, y, r * 0.45, 0, 7); ctx.fillStyle = M.light; ctx.fill();
    } else if (kind === "moon") {
      ctx.arc(x, y, r, 0.35 * Math.PI, 1.65 * Math.PI, false); ctx.arc(x + r * 0.45, y - r * 0.1, r * 0.78, 1.55 * Math.PI, 0.45 * Math.PI, true); ctx.closePath(); ctx.fill(); ctx.stroke();
    } else if (kind === "star") {
      for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? r * 0.45 : r; ctx.lineTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr); }
      ctx.closePath(); ctx.fill(); ctx.stroke();
    } else if (kind === "key") {
      ctx.arc(x - r * 0.4, y, r * 0.42, 0, 7); ctx.fill(); ctx.stroke();
      ctx.fillRect(x - r * 0.1, y - r * 0.1, r * 1.1, r * 0.2); ctx.fillRect(x + r * 0.7, y, r * 0.15, r * 0.4);
    } else {
      ctx.ellipse(x, y, r, r * 0.55, 0, 0, 7); ctx.fill(); ctx.stroke(); ctx.beginPath(); ctx.arc(x, y, r * 0.3, 0, 7); ctx.fillStyle = M.dark; ctx.fill();
    }
    ctx.restore();
    if (glowK > 0) glow(ctx, x, y, r * 3, M.light, 0.35 * glowK);
  }
  function plinth(ctx, x, y, w, h) {
    ctx.save();
    const g = ctx.createLinearGradient(x - w / 2, 0, x + w / 2, 0);
    g.addColorStop(0, PAL.stone); g.addColorStop(0.4, PAL.stone3); g.addColorStop(1, PAL.deep);
    ctx.fillStyle = g;
    ctx.fillRect(x - w / 2, y, w, h);
    ctx.fillStyle = mix(PAL.stone3, PAL.moon, 0.15); ctx.fillRect(x - w / 2 - 10, y - 14, w + 20, 18);
    ctx.fillStyle = rgba(PAL.ink, 0.5); ctx.fillRect(x - w / 2 - 10, y + 4, w + 20, 6);
    ctx.restore();
  }

  // ---------------------------------------------------------------- characters
  /** A hooded metal guardian on its base line y (feet), h tall. o: metal gold|silver|bronze|stone, eyes 0..1 (glow),
      mood "calm" | "smug" (eyes half shut, squinting) | "liar" (eyes go red), emblem on the staff (sun|moon|star|key|eye),
      spec 0..1 moves the shine, nod (radians), rim 0..1 (moonlight on the left edge). */
  function guardian(ctx, x, y, h, o = {}) {
    const M = METAL[o.metal || "gold"], s = h / 420, eyes = clamp(o.eyes || 0), sp = o.spec === undefined ? 0.3 : o.spec;
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
    // shadow on the wall behind
    ctx.fillStyle = "rgba(0,0,0,0.28)"; ctx.beginPath(); ctx.ellipse(24, -190, 110, 230, 0, 0, 7); ctx.fill();
    const metal = (x0, x1) => {
      const g = ctx.createLinearGradient(x0, 0, x1, 0);
      g.addColorStop(0, M.dark); g.addColorStop(clamp(0.12 + sp * 0.1), M.base); g.addColorStop(clamp(0.24 + sp * 0.12), M.light);
      g.addColorStop(clamp(0.31 + sp * 0.12), M.mid); g.addColorStop(0.62, M.base); g.addColorStop(0.83, M.dark); g.addColorStop(0.93, M.mid); g.addColorStop(1, M.dark);
      return g;
    };
    // cloak
    ctx.beginPath();
    ctx.moveTo(-58, -300); ctx.bezierCurveTo(-80, -270, -78, -160, -96, 0); ctx.lineTo(96, 0); ctx.bezierCurveTo(78, -160, 80, -270, 58, -300);
    ctx.quadraticCurveTo(0, -322, -58, -300); ctx.closePath();
    ctx.fillStyle = metal(-100, 100); ctx.fill();
    // folds
    ctx.save(); ctx.clip();
    ctx.globalCompositeOperation = "multiply";
    for (const [fx, fw] of [[-52, 16], [-18, 12], [22, 14], [58, 18]]) {
      const g = ctx.createLinearGradient(fx - fw, 0, fx + fw, 0);
      g.addColorStop(0, "rgba(255,255,255,1)"); g.addColorStop(0.5, rgba(M.dark, 1)); g.addColorStop(1, "rgba(255,255,255,1)");
      ctx.globalAlpha = 0.35; ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(fx * 0.7, -250); ctx.lineTo(fx - fw, 0); ctx.lineTo(fx + fw, 0); ctx.closePath(); ctx.fill();
    }
    ctx.globalAlpha = 1; ctx.globalCompositeOperation = "source-over";
    // a trim band
    ctx.fillStyle = rgba(M.dark, 0.55); ctx.fillRect(-120, -150, 240, 9);
    ctx.fillStyle = rgba(M.light, 0.35); ctx.fillRect(-120, -152, 240, 2);
    ctx.restore();
    // staff (behind the hand, in front of the cloak)
    const stx = 74;
    ctx.fillStyle = metal(stx - 7, stx + 7); ctx.fillRect(stx - 6, -330, 12, 330);
    // hands (two rounded fists on the staff)
    for (const hy of [-205, -168]) { ctx.beginPath(); ctx.ellipse(stx, hy, 20, 16, 0, 0, 7); ctx.fillStyle = metal(stx - 22, stx + 22); ctx.fill(); ctx.strokeStyle = rgba(M.dark, 0.6); ctx.lineWidth = 2; ctx.stroke(); }
    if (o.emblem) emblem(ctx, o.emblem, stx, -352, 30, M, eyes);
    // head (hood), with a nod
    ctx.save(); ctx.translate(0, -300); ctx.rotate(o.nod || 0); ctx.translate(0, 300);
    ctx.beginPath();
    ctx.moveTo(-62, -292); ctx.quadraticCurveTo(-70, -380, 0, -418); ctx.quadraticCurveTo(70, -380, 62, -292); ctx.quadraticCurveTo(0, -306, -62, -292); ctx.closePath();
    ctx.fillStyle = metal(-72, 72); ctx.fill();
    ctx.strokeStyle = rgba(M.dark, 0.7); ctx.lineWidth = 3; ctx.stroke();
    // the dark face opening
    ctx.beginPath(); ctx.ellipse(0, -334, 36, 46, 0, 0, 7);
    const gfc = ctx.createRadialGradient(0, -330, 4, 0, -334, 48); gfc.addColorStop(0, "#0b0f12"); gfc.addColorStop(1, "#020304");
    ctx.fillStyle = gfc; ctx.fill();
    ctx.strokeStyle = rgba(M.light, 0.25); ctx.lineWidth = 2; ctx.stroke();
    // eyes
    const ec = o.mood === "liar" ? PAL.red : M.eye, ea = 0.18 + 0.82 * eyes;
    ctx.fillStyle = rgba(ec, ea);
    for (const sx of [-15, 15]) {
      ctx.beginPath();
      if (o.mood === "smug") { ctx.ellipse(sx, -340, 10, 3.2, 0, Math.PI, 0); ctx.lineTo(sx + 10, -338); ctx.ellipse(sx, -338, 10, 1.5, 0, 0, Math.PI); }
      else { ctx.ellipse(sx, -342, 9, o.mood === "liar" ? 3.5 : 5.2, sx < 0 ? 0.12 : -0.12, 0, 7); }
      ctx.fill();
    }
    ctx.restore();
    // moonlight rim on the left edge
    if (o.rim) {
      ctx.globalCompositeOperation = "lighter"; ctx.strokeStyle = rgba(PAL.moon, 0.22 * o.rim); ctx.lineWidth = 5;
      ctx.beginPath(); ctx.moveTo(-60, -300); ctx.bezierCurveTo(-80, -270, -78, -160, -96, 0); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(-62, -292); ctx.quadraticCurveTo(-70, -380, 0, -418); ctx.stroke();
      ctx.globalCompositeOperation = "source-over";
    }
    // a glint that moves with spec
    ctx.globalCompositeOperation = "lighter";
    const gx = -40 + sp * 30, gy = -380 + sp * 20;
    const gg = ctx.createRadialGradient(gx, gy, 0, gx, gy, 26); gg.addColorStop(0, rgba(M.glint, 0.55)); gg.addColorStop(1, rgba(M.glint, 0));
    ctx.fillStyle = gg; ctx.fillRect(gx - 26, gy - 26, 52, 52);
    ctx.restore();
    if (eyes > 0) {   // eye glow in world units
      const ex = x, ey = y - 340 * s;
      glow(ctx, ex, ey, 90 * s * (0.6 + eyes), o.mood === "liar" ? PAL.red : M.eye, 0.28 * eyes);
    }
  }
  /** A simple person in silhouette (the riddle's "you"), feet at y, h tall, seen from behind by default. o: lantern
      (0..1 light), walk (phase in seconds, 0 = standing), color, side (-1 lantern in the left hand, 1 right). */
  function figure(ctx, x, y, h, o = {}) {
    const s = h / 300, c = o.color || "#06111a", side = o.side || 1, wk = o.walk || 0, step = wk ? Math.sin(wk * 6) : 0;
    ctx.save(); ctx.translate(x, y - Math.abs(step) * 4 * s); ctx.scale(s, s);
    ctx.fillStyle = c; ctx.strokeStyle = c; ctx.lineCap = "round"; ctx.lineJoin = "round";
    // legs
    ctx.lineWidth = 20;
    ctx.beginPath(); ctx.moveTo(-14, -120); ctx.lineTo(-16 - step * 14, 0); ctx.moveTo(14, -120); ctx.lineTo(16 + step * 14, 0); ctx.stroke();
    // coat
    ctx.beginPath(); ctx.moveTo(-34, -218); ctx.quadraticCurveTo(-46, -150, -44, -96); ctx.lineTo(44, -96); ctx.quadraticCurveTo(46, -150, 34, -218); ctx.quadraticCurveTo(0, -232, -34, -218); ctx.fill();
    // arms: one hangs, one holds the lantern out
    ctx.lineWidth = 15;
    ctx.beginPath(); ctx.moveTo(-30 * side, -206); ctx.quadraticCurveTo(-44 * side, -160, -40 * side + step * 8, -112); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(30 * side, -206); ctx.quadraticCurveTo(58 * side, -170, 70 * side, -150); ctx.stroke();
    // head + hair
    ctx.beginPath(); ctx.arc(0, -258, 34, 0, 7); ctx.fill();
    ctx.beginPath(); ctx.ellipse(0, -270, 38, 30, 0, Math.PI, 0); ctx.fill();
    ctx.restore();
    if (o.lantern) {
      const lx = x + 70 * side * s, ly = y - Math.abs(step) * 4 * s - 128 * s;
      lantern(ctx, lx, ly, 26 * s, o.lantern, o.t || 0);
    }
  }
  function lantern(ctx, x, y, r, k = 1, t = 0) {
    const fl = 0.92 + 0.08 * Math.sin(t * 13) * Math.sin(t * 7.3);
    glow(ctx, x, y, r * 9, PAL.warm, 0.32 * k * fl);
    ctx.save();
    ctx.strokeStyle = "#1a0f06"; ctx.lineWidth = r * 0.12;
    ctx.beginPath(); ctx.moveTo(x, y - r * 1.1); ctx.lineTo(x, y - r * 1.7); ctx.stroke();
    ctx.fillStyle = "#1a0f06"; ctx.fillRect(x - r * 0.62, y - r * 1.15, r * 1.24, r * 0.25); ctx.fillRect(x - r * 0.62, y + r * 0.85, r * 1.24, r * 0.25);
    const g = ctx.createRadialGradient(x, y, 1, x, y, r);
    g.addColorStop(0, rgba("#fffbe8", k)); g.addColorStop(0.6, rgba(PAL.warm, k)); g.addColorStop(1, rgba(PAL.ember, k * 0.9));
    ctx.fillStyle = g; ctx.fillRect(x - r * 0.52, y - r * 0.9, r * 1.04, r * 1.75);
    ctx.restore();
    glow(ctx, x, y, r * 2.4, "#fff3d0", 0.55 * k * fl);
  }

  // ---------------------------------------------------------------- water
  /** A sheet of falling water from (x, y0) to y1, w wide (world units), with a splash where it lands. */
  function fall(ctx, x, y0, y1, w, t, o = {}) {
    const streak = tex("__streak", 64, 512, (c, tw, th) => {
      const R = rng(5);
      for (let i = 0; i < 46; i++) { c.fillStyle = `rgba(220,240,245,${0.08 + R() * 0.3})`; c.fillRect(R() * tw, R() * th, 1 + R() * 3, 40 + R() * 160); }
    });
    ctx.save();
    const g = ctx.createLinearGradient(x - w / 2, 0, x + w / 2, 0);
    g.addColorStop(0, rgba(PAL.foam, 0)); g.addColorStop(0.3, rgba(PAL.foam, 0.28 * (o.a || 1))); g.addColorStop(0.7, rgba(PAL.foam, 0.22 * (o.a || 1))); g.addColorStop(1, rgba(PAL.foam, 0));
    ctx.fillStyle = g; ctx.fillRect(x - w / 2, y0, w, y1 - y0);
    ctx.beginPath(); ctx.rect(x - w / 2, y0, w, y1 - y0); ctx.clip();
    const sp = (o.speed || 900) * t, th = 512 * (w / 64);
    ctx.globalCompositeOperation = "lighter"; ctx.globalAlpha = 0.75 * (o.a || 1);
    for (let yy = y0 - th + (sp % th); yy < y1; yy += th) ctx.drawImage(streak, x - w / 2, yy, w, th);
    ctx.restore();
    // splash + mist
    const R = rng(o.seed || 9);
    ctx.save(); ctx.globalCompositeOperation = "lighter";
    for (let i = 0; i < 26; i++) {
      const ph = (t * (1.4 + R()) + R()) % 1, ang = -Math.PI / 2 + (R() - 0.5) * 2.2, v = 60 + R() * 110;
      const px = x + Math.cos(ang) * v * ph + (R() - 0.5) * w, py = y1 + Math.sin(ang) * v * ph + 220 * ph * ph;
      ctx.fillStyle = rgba(PAL.foam, 0.5 * (1 - ph)); ctx.beginPath(); ctx.arc(px, py, 2 + R() * 3, 0, 7); ctx.fill();
    }
    ctx.restore();
    glow(ctx, x, y1, w * 1.6, PAL.foam, 0.16 * (o.a || 1));
  }
  /** The water surface. The camera has drawn the room; this mirrors everything above the waterline (world y = level)
      into the water with a ripple, then tints it. Call it after the room and before the foreground. */
  function water(ctx, level, t, o = {}) {
    const [, sy] = toScreen(0, level);
    const y0 = Math.max(0, Math.round(sy));
    if (y0 >= H) return;
    ctx.save(); screen(ctx);
    const snap = tex("__refl", W, H, () => {}), sx = snap.getContext("2d");   // one copy of the room, then strips from it
    sx.globalCompositeOperation = "copy"; sx.drawImage(ctx.canvas, 0, 0, W, y0, 0, 0, W, y0); sx.globalCompositeOperation = "source-over";
    const src = snap, step = 3, refl = o.refl === undefined ? 0.5 : o.refl, amp = (o.amp || 5) * CAM.z;
    ctx.globalAlpha = refl;
    for (let y = y0; y < H; y += step) {
      const d = y - y0, srcY = y0 - d * 1.0 - 2 + 2.2 * Math.sin(d * 0.045 - t * 2.4);
      if (srcY < 0) break;
      const dx = amp * Math.sin(d * 0.06 + t * 2.1) * Math.min(1, d / 60) + amp * 0.5 * Math.sin(d * 0.13 - t * 3.3);
      ctx.drawImage(src, 0, srcY, W, step, dx, y, W, step);
    }
    ctx.globalAlpha = 1;
    const g = ctx.createLinearGradient(0, y0, 0, H);
    if (BRIGHT()) { g.addColorStop(0, "rgba(170,230,236,0.2)"); g.addColorStop(0.3, "rgba(110,205,218,0.32)"); g.addColorStop(1, "rgba(38,140,162,0.55)"); }
    else { g.addColorStop(0, rgba(PAL.water2, 0.32)); g.addColorStop(0.3, rgba(PAL.water, 0.55)); g.addColorStop(1, rgba("#06161c", 0.86)); }
    ctx.fillStyle = g; ctx.fillRect(0, y0, W, H - y0);
    // the waterline and glints on the surface
    ctx.globalCompositeOperation = "lighter";
    ctx.fillStyle = rgba(PAL.foam, 0.35); ctx.fillRect(0, y0 - 1, W, 2.5);
    const R = rng(21);
    for (let i = 0; i < 90; i++) {
      const gy = y0 + 6 + Math.pow(R(), 1.6) * (H - y0), gx = (R() * W + t * (14 + 30 * R()) * (R() < 0.5 ? -1 : 1) + W) % W;
      const len = (12 + R() * 70) * (0.5 + (gy - y0) / (H - y0 + 1)), a = 0.06 + 0.22 * (0.5 + 0.5 * Math.sin(t * (1 + R() * 2) + i));
      ctx.fillStyle = rgba(o.glint || PAL.foam, a * (o.glintK === undefined ? 1 : o.glintK)); ctx.fillRect(gx, gy, len, 1.6 + (gy - y0) / 260);
    }
    ctx.restore();
  }
  /** shimmering light bands that water throws onto a wall just above it (world units) */
  function caustics(ctx, x0, x1, y, hgt, t, a = 0.12) {
    ctx.save(); ctx.globalCompositeOperation = "lighter"; ctx.lineWidth = 3;
    for (let k = 0; k < 7; k++) {
      ctx.strokeStyle = rgba(PAL.foam, a * (0.5 + 0.5 * Math.sin(t * 1.7 + k)));
      ctx.beginPath();
      for (let x = x0; x <= x1; x += 18) {
        const yy = y - hgt * (k / 7) - 10 * Math.sin(x * 0.012 + t * (1.2 + k * 0.2) + k) - 6 * Math.sin(x * 0.031 - t * 2.1);
        x === x0 ? ctx.moveTo(x, yy) : ctx.lineTo(x, yy);
      }
      ctx.stroke();
    }
    ctx.restore();
  }

  // ---------------------------------------------------------------- hand lettering
  const boilAt = (f, every = 4) => Math.floor((f || 0) / every);
  /** Hand-lettered text (Amatic SC). Screen or world units, whatever the transform is. o: size, color, align,
      k (0..1 appear: scales in and fades), rot (radians), boil (frame number: a tiny wobble that changes 7-8 times a
      second, like hand-drawn animation), weight (700 | 400), shadow (0..1), maxW (wraps lines), lh (line height). */
  function hand(ctx, txt, x, y, o = {}) {
    const k = o.k === undefined ? 1 : o.k;
    if (k <= 0.001) return;
    let size = o.size || 80;
    const R = rng(7 + boilAt(o.boil) * 13 + (o.seed || 0)), j = o.boil !== undefined ? 1 : 0;
    const lines = o.maxW ? wrap(ctx, String(txt), size, o.maxW, o.weight, o) : String(txt).split("\n");
    if (o.fitW) {   // shrink to fit: the widest line is at most fitW pixels wide
      const mw = Math.max(...lines.map((L) => measure(ctx, L, size, o.weight, o)));
      if (mw > o.fitW) size *= o.fitW / mw;
    }
    const lh = (o.lh || 1.02) * size;
    ctx.save();
    ctx.translate(x + j * (R() - 0.5) * 2.2, y + j * (R() - 0.5) * 2.2);
    ctx.rotate((o.rot || 0) + j * (R() - 0.5) * 0.008);
    const s = Math.min(1.12, k); ctx.scale(s, s);
    ctx.globalAlpha = clamp(k * 1.6) * (o.alpha === undefined ? 1 : o.alpha);
    ctx.font = `${wt(o, o.weight)} ${size * (fam(o) === FONTS.fell ? 0.8 : 1)}px ${fam(o)}`; ctx.textAlign = o.align || "center"; ctx.textBaseline = "middle";
    const y0 = -(lines.length - 1) * lh / 2, bright = BRIGHT();
    if (bright && o.outline !== false) {   // a cream outline keeps ink lettering readable on any light background
      ctx.lineJoin = "round"; ctx.strokeStyle = o.outline || PAL.cream; ctx.lineWidth = Math.max(2.5, size * (size < 60 ? 0.08 : 0.11));
      lines.forEach((L, i) => ctx.strokeText(L, 0, y0 + i * lh));
    } else if (o.shadow !== 0) {
      ctx.fillStyle = `rgba(2,6,10,${0.55 * (o.shadow === undefined ? 1 : o.shadow)})`;
      lines.forEach((L, i) => ctx.fillText(L, size * 0.03, y0 + i * lh + size * 0.05));
    }
    ctx.fillStyle = o.color || (bright ? PAL.ink2 : PAL.bone);
    lines.forEach((L, i) => ctx.fillText(L, 0, y0 + i * lh));
    ctx.restore();
    return lines.length * lh;
  }
  function wrap(ctx, txt, size, maxW, weight, o) {
    ctx.save(); ctx.font = `${wt(o, weight)} ${size * (fam(o) === FONTS.fell ? 0.8 : 1)}px ${fam(o)}`;
    const out = [];
    for (const para of txt.split("\n")) {
      let line = "";
      for (const w of para.split(" ")) { const t2 = line ? line + " " + w : w; if (ctx.measureText(t2).width > maxW && line) { out.push(line); line = w; } else line = t2; }
      out.push(line);
    }
    ctx.restore(); return out;
  }
  function measure(ctx, txt, size, weight, o) { ctx.save(); ctx.font = `${wt(o, weight)} ${size * (fam(o) === FONTS.fell ? 0.8 : 1)}px ${fam(o)}`; const w = ctx.measureText(txt).width; ctx.restore(); return w; }
  /** A hand-drawn stroke through points, revealed 0..1 by k (a pen drawing it), with a wobble that boils. */
  function pen(ctx, pts, o = {}) {
    const k = o.k === undefined ? 1 : clamp(o.k);
    if (k <= 0 || pts.length < 2) return;
    const R = rng(3 + boilAt(o.boil) * 7 + (o.seed || 0)), jit = o.boil !== undefined ? (o.jit || 2) : 0;
    let L = 0; const seg = [];
    for (let i = 1; i < pts.length; i++) { const d = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); seg.push(d); L += d; }
    let left = L * k;
    ctx.save(); ctx.strokeStyle = o.color || (BRIGHT() ? PAL.ink2 : PAL.bone); ctx.lineWidth = o.w || 7; ctx.lineCap = "round"; ctx.lineJoin = "round";
    ctx.globalAlpha = o.alpha === undefined ? 1 : o.alpha;
    ctx.beginPath(); ctx.moveTo(pts[0][0] + (R() - 0.5) * jit, pts[0][1] + (R() - 0.5) * jit);
    for (let i = 1; i < pts.length && left > 0; i++) {
      const f = Math.min(1, left / seg[i - 1]); left -= seg[i - 1];
      ctx.lineTo(lerp(pts[i - 1][0], pts[i][0], f) + (R() - 0.5) * jit, lerp(pts[i - 1][1], pts[i][1], f) + (R() - 0.5) * jit);
    }
    ctx.stroke(); ctx.restore();
  }
  /** points on a slightly uneven loop around (x, y) (for a hand-drawn circle) */
  function loop(x, y, rx, ry, seed = 1, turns = 1.08) {
    const R = rng(seed), pts = [], n = 48, ph = R() * 6;
    for (let i = 0; i <= n * turns; i++) { const a = ph + i / n * Math.PI * 2, w = 1 + 0.05 * Math.sin(a * 3 + seed); pts.push([x + Math.cos(a) * rx * w, y + Math.sin(a) * ry * w]); }
    return pts;
  }
  /** a hand-drawn tick or cross mark at (x, y), size r */
  function mark(ctx, kind, x, y, r, o = {}) {
    const k = o.k === undefined ? 1 : clamp(o.k);
    if (kind === "check") pen(ctx, [[x - r, y], [x - r * 0.25, y + r * 0.7], [x + r, y - r * 0.8]], Object.assign({ color: PAL.green, w: r * 0.22 }, o, { k }));
    else { pen(ctx, [[x - r, y - r], [x + r, y + r]], Object.assign({ color: PAL.red, w: r * 0.22 }, o, { k: k * 2 })); pen(ctx, [[x + r, y - r], [x - r, y + r]], Object.assign({ color: PAL.red, w: r * 0.22, seed: 9 }, o, { k: k * 2 - 1 })); }
  }
  /** a rubber stamp word that slams in (k 0..1), slightly rotated */
  function stamp(ctx, txt, x, y, k, o = {}) {
    if (k <= 0) return;
    const size = o.size || 120, s = 1 + 1.4 * (1 - ease.out(clamp(k * 1.6)));
    ctx.save(); ctx.translate(x, y); ctx.rotate(o.rot === undefined ? -0.12 : o.rot); ctx.scale(s, s);
    ctx.globalAlpha = clamp(k * 3);
    const w = measure(ctx, txt, size) + size * 0.5, h = size * 1.05;
    ctx.strokeStyle = o.color || PAL.red; ctx.lineWidth = size * 0.07;
    ctx.strokeRect(-w / 2, -h / 2, w, h);
    ctx.restore();
    hand(ctx, txt, x, y, { size, color: o.color || PAL.red, rot: o.rot === undefined ? -0.12 : o.rot, k: 1 / s, shadow: 0.4 });
  }

  // ---------------------------------------------------------------- overlays of the format
  /** the clock in the corner: "0:47" */
  function timer(ctx, secs, o = {}) {
    secs = Math.max(0, Math.ceil(secs));
    const txt = Math.floor(secs / 60) + ":" + String(secs % 60).padStart(2, "0");
    ctx.save(); screen(ctx);
    hand(ctx, txt, W - 46 * U, 92 * U, { size: 92 * U, align: "right", weight: BRIGHT() ? 700 : 400, color: o.color, alpha: o.alpha === undefined ? 0.95 : o.alpha, shadow: 0.6, font: o.font || "hand" });   // digits stay hand-lettered: old-style print figures read 1 as I
    ctx.restore();
  }
  /** "ANSWER IN: 3" on dark, the beat where the viewer pauses. n = the digit, k = 0..1 how far into it (it pops) */
  function countdown(ctx, n, k, o = {}) {
    ctx.save(); screen(ctx);
    ctx.fillStyle = o.bg || (BRIGHT() ? "#fbf3e2" : "#0a1119"); ctx.fillRect(0, 0, W, H);
    const cx = W / 2, cy = H * (WIDE ? 0.44 : 0.46);
    hand(ctx, o.label || "ANSWER IN:", cx - 70 * U, cy, { size: 120 * U, align: "right", weight: 400 });
    hand(ctx, String(n), cx - 30 * U, cy - 6 * U, { size: 260 * U, align: "left", k: 0.6 + 0.4 * backOut(clamp(k * 3)), font: "hand" });
    ctx.restore();
  }
  /** the title card: lines of hand lettering at the top, boiling */
  function title(ctx, lines, f, k = 1, o = {}) {
    ctx.save(); screen(ctx);
    const y = o.y || H * (WIDE ? 0.15 : 0.15), size = (o.size || 128) * U;
    const fitW = o.fitW || (WIDE ? 560 * U / 0.87 * 0.87 : W - 120 * U);   // on 7:8 the title clears the clock
    lines.forEach((L, i) => hand(ctx, L, W / 2, y + i * size * 1.02, { size: size * (i === 0 ? 0.82 : 1), k: clamp(k * 1.5 - i * 0.25), boil: f, weight: i === 0 ? 400 : 700, fitW }));
    ctx.restore();
  }
  /** film grain, moving every frame (screen space) */
  function grain(ctx, f, a = 0.07) {
    const g = tex("__grain", 512, 512, (c, w, h) => {
      const im = c.createImageData(w, h), R = rng(99);
      for (let i = 0; i < im.data.length; i += 4) { const v = 128 + (R() - 0.5) * 255; im.data[i] = im.data[i + 1] = im.data[i + 2] = v; im.data[i + 3] = 255; }
      c.putImageData(im, 0, 0);
    });
    const R = rng(f * 31 + 1), ox = -R() * 512, oy = -R() * 512;
    ctx.save(); screen(ctx); ctx.globalAlpha = a; ctx.globalCompositeOperation = "overlay";
    for (let x = ox; x < W; x += 512) for (let y = oy; y < H; y += 512) ctx.drawImage(g, x, y);
    ctx.restore();
  }

  // ---------------------------------------------------------------- shots and transitions (render.py calls render(f))
  const TRANS = { cut: 0, dip: 0.36, iris: 0.45, zoom: 0.4, slide: 0.42, slide_left: 0.4, whip: 0.28, fade: 0.3, pop: 0.3 };
  const canvas = document.getElementById("c"), MAIN = canvas.getContext("2d");
  let bufA = null, bufB = null;
  function draw(sh, t, T, f, ctx) {
    window.SHOT = sh.fn;
    ctx.save(); screen(ctx); ctx.globalAlpha = 1; ctx.globalCompositeOperation = "source-over";
    ctx.fillStyle = PAL.night; ctx.fillRect(0, 0, W, H);
    const fn = window[sh.fn];
    if (fn) fn(ctx, t, T, sh, f);
    else { screen(ctx); ctx.fillStyle = "#3b2b5a"; ctx.fillRect(0, 0, W, H); hand(ctx, (sh.fn || "shot") + "\nnot drawn yet", W / 2, H * 0.45, { size: 90 * U }); hand(ctx, (sh.said || "").slice(0, 40), W / 2, H * 0.6, { size: 60 * U }); }
    ctx.restore();
    screen(ctx);
  }
  function composite(kind, A, B, k, sh, ctx) {
    const e = ease.inout(k), focus = sh.focus ? [sh.focus[0] * W / 1080, sh.focus[1] * H / 1920] : [W / 2, H / 2];
    screen(ctx);
    switch (kind) {
      case "dip": {   // to dark and back: the old shot fades to night, the new one comes up out of it
        const dc = BRIGHT() ? "251,245,232" : "7,16,25";   // bright worlds dip through cream, dark ones through night
        if (k < 0.5) { ctx.drawImage(A, 0, 0); ctx.fillStyle = `rgba(${dc},${sm(k * 2)})`; }
        else { ctx.drawImage(B, 0, 0); ctx.fillStyle = `rgba(${dc},${1 - sm((k - 0.5) * 2)})`; }
        ctx.fillRect(0, 0, W, H); break;
      }
      case "iris": {
        ctx.drawImage(A, 0, 0); ctx.save(); ctx.beginPath(); ctx.arc(focus[0], focus[1], Math.hypot(W, H) * ease.in(k), 0, 7); ctx.clip(); ctx.drawImage(B, 0, 0); ctx.restore(); break;
      }
      case "zoom": {   // a punch-in: the old picture rushes toward the focus, then the new one settles from slightly big (no blend)
        const z = (C, s) => { ctx.save(); ctx.translate(focus[0], focus[1]); ctx.scale(s, s); ctx.translate(-focus[0], -focus[1]); ctx.drawImage(C, 0, 0); ctx.restore(); };
        if (k < 0.45) z(A, 1 + 1.6 * ease.in(k / 0.45)); else z(B, 1.18 - 0.18 * ease.out((k - 0.45) / 0.55));
        break;
      }
      case "slide": ctx.drawImage(A, 0, -H * e); ctx.drawImage(B, 0, H * (1 - e)); break;
      case "slide_left": ctx.drawImage(A, -W * e, 0); ctx.drawImage(B, W * (1 - e), 0); break;
      case "whip": {
        const off = W * e; ctx.drawImage(A, -off, 0); ctx.drawImage(B, W - off, 0);
        const b = Math.sin(Math.PI * k); ctx.globalAlpha = 0.35 * b;
        for (let i = 1; i <= 4; i++) { ctx.drawImage(A, -off - i * 18 * b, 0); ctx.drawImage(B, W - off - i * 18 * b, 0); }
        ctx.globalAlpha = 1; break;
      }
      case "pop": { const s = 0.7 + 0.3 * backOut(k, 1.6); ctx.drawImage(A, 0, 0); ctx.save(); ctx.globalAlpha = clamp(k * 2.5); ctx.translate(W / 2, H / 2); ctx.scale(s, s); ctx.translate(-W / 2, -H / 2); ctx.drawImage(B, 0, 0); ctx.restore(); break; }
      default: ctx.drawImage(A, 0, 0); ctx.globalAlpha = e; ctx.drawImage(B, 0, 0); ctx.globalAlpha = 1;
    }
  }
  /** global time of frame f in seconds */
  const time = (f) => f / FPS;
  function render(f) {
    const PL = window.PLAN;
    const sh = PL.shots.find((s) => f >= s.f0 && f < s.f1) || PL.shots[PL.shots.length - 1];
    const t = (f - sh.f0) / FPS, T = (sh.f1 - sh.f0) / FPS;
    const kind = sh.transition || "cut", d = TRANS[kind] !== undefined ? TRANS[kind] : 0.4;
    if (sh.i > 0 && d > 0 && t < d) {
      if (!bufA) { bufA = mk(W, H); bufB = mk(W, H); }
      const pv = PL.shots[sh.i - 1], pT = (pv.f1 - pv.f0) / FPS;
      draw(pv, pT + t, pT, f, bufA.getContext("2d"));
      draw(sh, t, T, f, bufB.getContext("2d"));
      window.SHOT = sh.fn;
      MAIN.save(); composite(kind, bufA, bufB, t / d, sh, MAIN); MAIN.restore();
    } else {
      draw(sh, t, T, f, MAIN);
    }
    if (!window.NO_GRAIN) grain(MAIN, f, 0.07);
    return sh.fn;
  }

  window.Paint = {
    W, H, WIDE, U, FPS, PAL, METAL, HAND, FONTS, FIT, BRIGHT,
    clamp, lerp, sm, ease, backOut, pop, prog, rng, noise, mix, rgba, mk, tex, time,
    drift, shake, fit, cam, screen, toScreen, toWorld, view,
    glow, darkness, vignette, shaft, rays, motes,
    stoneTex, wall, door, emblem, plinth,
    guardian, figure, lantern,
    fall, water, caustics,
    hand, wrap, measure, pen, loop, mark, stamp,
    timer, countdown, title, grain,
    render, TRANS,
  };
})();
