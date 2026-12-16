/* STARTER: these are the worked example's scenes (the sinking temple). Keep the structure: room() draws the
   world, finish() the light pools and the clock, one function per shot. Redraw the place, the characters and
   the clue lettering for YOUR riddle, rename the shots to match shots.json, and delete what you don't use. */
/* The sinking temple riddle: 18 shots in one flooded hall at night.
   World: 1080x1920 units. Three doors at x = 200 / 540 / 880 (arch top 690, floor 1330), a guardian in front of each
   (feet at 1300 on a plinth), the water starts at the floor line (1372) and rises 150 units by the escape, "you" stand
   in the water in the foreground holding a lantern. Shared pieces: room(), finish(), statements and the clock. */
const P = Paint;
window.THEME = "dark";                             // the night look: bone lettering, light pools in darkness
const DX = { gold: 200, silver: 540, bronze: 880 };
const EMB = { gold: "sun", silver: "moon", bronze: "star" };
const NAMES = ["gold", "silver", "bronze"];
const FEET = 1300, HEAD = FEET - 340 * (400 / 420);   // the eyes of a 400-tall guardian
const CLAIM = {
  gold: ["BRONZE", "TOOK IT."],
  silver: ["GOLD IS TELLING", "THE TRUTH."],
  bronze: ["SILVER", "TOOK IT."],
};
const NAMECOL = { gold: "#e9c870", silver: "#d9e2e8", bronze: "#e3a57c" };
const ESCAPE = 40.5;            // the moment the thief is named (the clock stops)
window.FIT78 = {
  S_board: { zoom: 0.66, lift: -64 }, S_pause: { zoom: 0.66, lift: -64 },
  S_gold: { zoom: 0.66, lift: -12 }, S_silver: { zoom: 0.66, lift: -12 }, S_bronze: { zoom: 0.66, lift: -12 },
  S_thief: { zoom: 0.66, lift: -12 }, S_end: { zoom: 0.66, lift: -12 },
};

const level = (gt) => 1372 - 150 * P.ease.sine(Math.min(1, gt / 52));
const secsLeft = (gt) => 59.4 - Math.min(gt, ESCAPE);

/** The hall in world units. o: eyes {gold, silver, bronze} 0..1, mood {...}, open (gold door 0..1), light (0..1),
    nod {...}, falls (0..1), figure {x, y, h, walk} or false. Draws the room, the water and the foreground. */
function room(ctx, f, o = {}) {
  const gt = P.time(f), t = gt;
  const stone = P.stoneTex("wall", 2700, 2550, { seed: 4, block: 120, wide: 230 });
  P.wall(ctx, stone, -420, -260, 1500, 1460);
  // the vault: a darker arch band with ribs, and a broken hole in the roof where the moon gets in
  ctx.save();
  const gv = ctx.createLinearGradient(0, -260, 0, 620);
  gv.addColorStop(0, "rgba(5,10,15,0.92)"); gv.addColorStop(1, "rgba(5,10,15,0)");
  ctx.fillStyle = gv; ctx.fillRect(-420, -260, 1920, 880);
  ctx.strokeStyle = "rgba(60,95,120,0.35)"; ctx.lineWidth = 18;
  for (const cx of [-160, 540, 1240]) { ctx.beginPath(); ctx.ellipse(cx, 560, 520, 420, 0, Math.PI * 1.05, Math.PI * 1.95); ctx.stroke(); }
  const R = P.rng(12), gh = ctx.createRadialGradient(560, 64, 8, 560, 70, 150);
  gh.addColorStop(0, "#c9d8df"); gh.addColorStop(0.35, "#5f7e8f"); gh.addColorStop(1, "#16303f");
  ctx.fillStyle = gh; ctx.strokeStyle = "#03070a"; ctx.lineWidth = 10; ctx.beginPath();
  for (let i = 0; i <= 18; i++) { const a = Math.PI * 2 * i / 18, rr = 70 + R() * 34; ctx.lineTo(560 + Math.cos(a) * rr * 1.5, 70 + Math.sin(a) * rr * 0.55); }
  ctx.closePath(); ctx.fill(); ctx.stroke();
  ctx.restore();
  P.glow(ctx, 560, 70, 150, P.PAL.moon, 0.35);
  // light on the wall from the water
  P.caustics(ctx, -400, 1480, level(gt) - 8, 120, t, 0.09);
  // doors
  const lightK = o.light || 0;
  for (const n of NAMES) {
    P.door(ctx, DX[n], 690, 1335, 232, { emblem: EMB[n], metal: n, open: n === "gold" ? (o.open || 0) : 0, light: n === "gold" ? lightK : 0, emblemGlow: (o.eyes || {})[n] || 0 });
  }
  // the guardians on their plinths
  for (const n of NAMES) {
    P.plinth(ctx, DX[n], FEET, 160, 90);
    P.guardian(ctx, DX[n], FEET, 400, {
      metal: n, eyes: (o.eyes || {})[n] || 0, mood: (o.mood || {})[n], emblem: EMB[n], rim: 1,
      spec: 0.35 + 0.15 * Math.sin(t * 0.6 + DX[n]), nod: (o.nod || {})[n] || 0,
    });
  }
  // water pouring from the cracks
  const fk = o.falls === undefined ? 1 : o.falls;
  if (fk > 0) {
    P.fall(ctx, 370, 470, level(gt), 46, t, { seed: 3, a: fk, speed: 1100 });
    P.fall(ctx, 712, 520, level(gt), 34, t + 0.4, { seed: 5, a: fk * 0.85, speed: 980 });
    P.fall(ctx, -180, 380, level(gt), 60, t + 0.9, { seed: 8, a: fk * 0.7 });
    P.fall(ctx, 1270, 420, level(gt), 52, t + 0.2, { seed: 6, a: fk * 0.7 });
  }
  // the moonbeam and what drifts in it
  P.shaft(ctx, 560, 70, level(gt) + 40, 160, 420, 0.13, P.PAL.moon, -20);
  P.motes(ctx, 380, 120, 760, level(gt), t, 46, 4, P.PAL.moon, 0.45);
  if (lightK > 0) {
    P.rays(ctx, DX.gold, 1030, Math.PI * 0.18, 1.6, 1500, 0.22 * lightK, P.PAL.warm, t, 11, 4);
    P.glow(ctx, DX.gold, 1050, 520, P.PAL.warm, 0.35 * lightK);
  }
  // the water mirrors all of it
  P.water(ctx, level(gt), t, { refl: 0.62, glint: lightK > 0.3 ? P.PAL.warm : P.PAL.foam });
  if (lightK > 0) {   // a warm path of light on the water from the open door
    ctx.save(); P.screen(ctx); ctx.globalCompositeOperation = "lighter";
    const [sx, sy] = P.toScreen(DX.gold, level(gt));
    const g = ctx.createLinearGradient(0, sy, 0, P.H);
    g.addColorStop(0, P.rgba(P.PAL.warm, 0.5 * lightK)); g.addColorStop(1, P.rgba(P.PAL.warm, 0));
    ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(sx - 60, sy); ctx.lineTo(sx + 60, sy); ctx.lineTo(sx + 520, P.H); ctx.lineTo(sx - 300, P.H); ctx.fill();
    ctx.restore();
  }
  // you, in the water, from behind: above the waterline solid, below it faint, a ring where the water meets you
  if (o.figure !== false) {
    const fg = Object.assign({ x: 540, y: 1990, h: 340, walk: 0 }, o.figure || {}), s = fg.h / 300;
    const [x0, wy] = P.toScreen(fg.x - 62 * s, fg.y - fg.h * 0.34), [x1] = P.toScreen(fg.x + 62 * s, 0);
    const fo = { lantern: o.lantern === undefined ? 1 : o.lantern, walk: fg.walk, t, side: 1 };
    ctx.save(); P.screen(ctx); ctx.beginPath(); ctx.rect(0, 0, P.W, wy); ctx.clip(); camera(ctx, CAMNOW);
    P.figure(ctx, fg.x, fg.y, fg.h, fo); ctx.restore();
    ctx.save(); P.screen(ctx); ctx.beginPath(); ctx.rect(0, wy, P.W, P.H - wy); ctx.clip(); camera(ctx, CAMNOW);
    ctx.globalAlpha = 0.3; P.figure(ctx, fg.x, fg.y, fg.h, Object.assign({}, fo, { lantern: 0 })); ctx.restore();
    ctx.save(); P.screen(ctx);
    ctx.strokeStyle = "rgba(207,232,236,0.5)"; ctx.lineWidth = 2.5;
    ctx.beginPath(); ctx.ellipse((x0 + x1) / 2, wy, (x1 - x0) * 0.62, 8 * CAMNOW.z, 0, 0, Math.PI * 2); ctx.stroke();
    ctx.restore();
  }
}
let CAMNOW = { x: 540, y: 960, z: 1 };
function camera(ctx, c) { CAMNOW = Array.isArray(c) ? { x: c[0], y: c[1], z: c[2] } : c; return P.cam(ctx, CAMNOW); }

/** darkness with light pools, the vignette and the clock */
function finish(ctx, f, lights, o = {}) {
  const gt = P.time(f);
  camera(ctx, CAMNOW);
  const L = [{ x: 560, y: 900, r: 560, k: 0.75 }, { x: 610, y: 1830, r: 360, k: 0.95 }].concat(lights || []);
  P.darkness(ctx, L, o.dark === undefined ? 0.62 : o.dark);
  P.vignette(ctx, 0.6);
  if (o.clock !== false) P.timer(ctx, secsLeft(gt), { alpha: o.clockA === undefined ? 0.95 : o.clockA });
  P.screen(ctx);
}
const eyeLight = (n, k, r = 260) => ({ x: DX[n], y: FEET - 200, r, k });

/** a guardian's claim in screen space (two lines), lines popping in on their beats */
function claim(ctx, n, k1, k2, f, o = {}) {
  const U = P.U, W = P.W, H = P.H, y = o.y || H * (P.WIDE ? 0.16 : 0.2), size = (o.size || 116) * U;
  P.hand(ctx, n.toUpperCase() + " SAYS:", W / 2, y - size * 0.95, { size: size * 0.5, color: NAMECOL[n], k: Math.max(k1, 0.0001) > 0 ? 1 : 0, boil: f, weight: 400 });
  P.hand(ctx, CLAIM[n][0], W / 2, y, { size, k: k1, boil: f });
  P.hand(ctx, CLAIM[n][1], W / 2, y + size * 0.98, { size, k: k2, boil: f + 1, color: o.color2 });
  return { y2: y + size * 0.98, size };
}

function speaker(ctx, t, T, sh, f, n, o = {}) {
  const b = sh.beats;
  const x = DX[n];
  camera(ctx, P.drift(t, T, [x, HEAD + 110, 2.15], [x, HEAD + 100, 2.3]));   // feet above the caption line
  const eyes = {}; eyes[n] = P.prog(t, b.says || 0, 0.25) * (0.75 + 0.25 * Math.sin(t * 9));
  room(ctx, f, { eyes, figure: false, mood: o.mood });
  finish(ctx, f, [eyeLight(n, 1, 330)], { dark: 0.78 });
  return claim(ctx, n, P.pop(t, b.l1), P.pop(t, b.l2), f);
}

function board(ctx, t, T, sh, f, ks, o = {}) {
  camera(ctx, P.drift(t, T, o.c0 || [540, 1000, 1.0], o.c1 || [540, 990, 1.03]));
  room(ctx, f, { eyes: { gold: 0.55, silver: 0.55, bronze: 0.55 }, figure: { y: 2030 } });
  finish(ctx, f, NAMES.map((n) => eyeLight(n, 0.75, 300)).concat([{ x: 540, y: 520, r: 700, k: 0.5 }]), { dark: 0.66, clock: o.clock });
  camera(ctx, CAMNOW);
  const sz = P.WIDE ? 74 : 64;
  NAMES.forEach((n, i) => {
    const k = ks[i];
    P.hand(ctx, n.toUpperCase(), DX[n], 448 - (P.WIDE ? 30 : 0), { size: sz * 0.8, color: NAMECOL[n], k, boil: f + i, weight: 400 });
    const fit = Math.min(sz, sz * 300 / Math.max(...CLAIM[n].map((L) => P.measure(ctx, L, sz))));   // a long clue shrinks to its column
    P.hand(ctx, CLAIM[n].join("\n"), DX[n], 548 - (P.WIDE ? 6 : 0), { size: fit, k, boil: f + i, lh: 0.95 });
  });
  P.screen(ctx);
  const U = P.U, W = P.W, H = P.H;
  if (!o.noRule) {
    P.hand(ctx, "THE THIEF ALWAYS LIES", W / 2, H * (P.WIDE ? 0.08 : 0.115), { size: 76 * U, k: ks[0], boil: f, weight: 400 });
    P.hand(ctx, "WHO STOLE THE GEM?", W / 2, H * (P.WIDE ? 0.15 : 0.165), { size: 104 * U, k: o.q, boil: f });
  }
}

const TAGY = 800;

// ------------------------------------------------------------------ the moon gem riddle: one function per shot
function S_open(ctx, t, T, sh, f) {
  const b = sh.beats;
  camera(ctx, P.drift(t, T, [540, 1010, 0.9], [540, 1030, 1.0]));
  room(ctx, f, { eyes: {} });
  finish(ctx, f, [], { clockA: P.prog(t, b.minute, 0.3) });
  P.title(ctx, ["CAN YOU SOLVE THE", "STOLEN MOON GEM", "RIDDLE?"], f, 1);
}
function S_guards(ctx, t, T, sh, f) {
  const b = sh.beats, e = { gold: P.prog(t, b.g1, 0.35), silver: P.prog(t, b.g2, 0.35), bronze: P.prog(t, b.g3, 0.35) };
  camera(ctx, P.drift(t, T, [540, 1060, 1.22], [540, 1040, 1.3]));
  room(ctx, f, { eyes: e, figure: { y: 2050 } });
  finish(ctx, f, NAMES.map((n) => eyeLight(n, 0.2 + 0.8 * e[n])), { dark: 0.7 });
  P.hand(ctx, "ONE OF THEM TOOK IT", P.W / 2, P.H * (P.WIDE ? 0.12 : 0.17), { size: 104 * P.U, k: P.pop(t, b.took), boil: f });
}
function S_rule(ctx, t, T, sh, f) {
  const b = sh.beats;
  camera(ctx, P.drift(t, T, [540, 1040, 1.05], [540, 1030, 1.1]));
  room(ctx, f, { eyes: { gold: 0.6, silver: 0.6, bronze: 0.6 } });
  finish(ctx, f, NAMES.map((n) => eyeLight(n, 0.7)), { dark: 0.7 });
  const U = P.U, W = P.W, H = P.H, y = H * (P.WIDE ? 0.11 : 0.16);
  P.hand(ctx, "THE THIEF ALWAYS LIES", W / 2, y, { size: 112 * U, k: P.pop(t, 0), boil: f, color: P.PAL.red });
  P.hand(ctx, "THE OTHER TWO TELL THE TRUTH", W / 2, y + 120 * U, { size: 84 * U, k: P.pop(t, b.two), boil: f });
}
function S_gold(ctx, t, T, sh, f) { speaker(ctx, t, T, sh, f, "gold"); }
function S_silver(ctx, t, T, sh, f) { speaker(ctx, t, T, sh, f, "silver"); }
function S_bronze(ctx, t, T, sh, f) { speaker(ctx, t, T, sh, f, "bronze"); }
function S_board(ctx, t, T, sh, f) {
  const b = sh.beats;
  board(ctx, t, T, sh, f, [P.pop(t, b.c1), P.pop(t, b.c2), P.pop(t, b.c3)], { q: P.pop(t, b.q) });
}
function S_pause(ctx, t, T, sh, f) {
  const b = sh.beats;
  board(ctx, t, T, sh, f, [1, 1, 1], { q: 1, c0: [540, 990, 1.03], c1: [540, 985, 1.06], noRule: t >= b.c3 - 0.05 });
  const U = P.U, W = P.W, H = P.H;
  if (t < b.c3 - 0.05) {
    P.stamp(ctx, "PAUSE NOW", W / 2, H * (P.WIDE ? 0.6 : 0.62), P.pop(t, b.pause), { size: 120 * U, color: P.PAL.bone, rot: -0.05 });
  } else {
    ctx.save(); P.screen(ctx);
    const gh = H * (P.WIDE ? 0.21 : 0.3), g = ctx.createLinearGradient(0, 0, 0, gh); g.addColorStop(0, "rgba(7,16,25,0.95)"); g.addColorStop(1, "rgba(7,16,25,0)");
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, gh); ctx.restore();
    const n = t < b.c2 ? 3 : t < b.c1 ? 2 : 1, t0 = n === 3 ? b.c3 : n === 2 ? b.c2 : b.c1, y = H * (P.WIDE ? 0.1 : 0.13);
    P.hand(ctx, "ANSWER IN:", W / 2 - 40 * U, y, { size: 104 * U, align: "right", weight: 400, boil: f });
    P.hand(ctx, String(n), W / 2 - 10 * U, y - 6 * U, { size: 210 * U, align: "left", k: P.pop(t, t0, 0.25), boil: f });
  }
}
// Gold and Silver: the pair that stands or falls together (the camera sits between them)
function duo(ctx, t, T, f, eyes) {
  camera(ctx, P.drift(t, T, [370, 1040, 1.45], [370, 1030, 1.5]));
  room(ctx, f, { eyes, figure: false });
  finish(ctx, f, [eyeLight("gold", 1, 280), eyeLight("silver", 1, 280)], { dark: 0.8 });
  camera(ctx, CAMNOW);
}
function S_backs(ctx, t, T, sh, f) {
  const b = sh.beats;
  duo(ctx, t, T, f, { gold: 0.8, silver: 0.8 });
  P.pen(ctx, [[DX.silver - 60, TAGY + 40], [370, TAGY - 30], [DX.gold + 60, TAGY + 40]], { k: P.prog(t, 0.2, 0.5), boil: f, w: 7 });
  P.screen(ctx);
  P.hand(ctx, "SILVER BACKS GOLD", P.W / 2, P.H * (P.WIDE ? 0.09 : 0.105), { size: 96 * P.U, k: P.pop(t, 0), boil: f });
  P.hand(ctx, "ONE LIES = BOTH LIE", P.W / 2, P.H * (P.WIDE ? 0.16 : 0.155), { size: 84 * P.U, k: P.pop(t, b.both), boil: f, color: P.PAL.red });
}
function S_oneliar(ctx, t, T, sh, f) {
  const b = sh.beats;
  duo(ctx, t, T, f, { gold: 0.8, silver: 0.8 });
  P.screen(ctx);
  P.hand(ctx, "BUT THERE'S", P.W / 2, P.H * (P.WIDE ? 0.09 : 0.105), { size: 84 * P.U, k: P.pop(t, 0), boil: f, weight: 400 });
  P.hand(ctx, "ONLY ONE LIAR", P.W / 2, P.H * (P.WIDE ? 0.16 : 0.155), { size: 120 * P.U, k: P.pop(t, b.one), boil: f });
}
function S_honest(ctx, t, T, sh, f) {
  const b = sh.beats;
  duo(ctx, t, T, f, { gold: 1, silver: 1 });
  for (const [n, k] of [["gold", P.prog(t, b.k1, 0.3)], ["silver", P.prog(t, b.k2, 0.3)]]) {
    if (k <= 0) continue;
    P.mark(ctx, "check", DX[n], TAGY - 40, 46, { k: Math.min(1, k * 1.4), boil: f });
    P.hand(ctx, "HONEST", DX[n], TAGY + 48, { size: 70, color: P.PAL.green, k, boil: f });
  }
}
function S_accuse(ctx, t, T, sh, f) {
  const b = sh.beats, kb = P.prog(t, b.bronze, 0.5);
  camera(ctx, P.drift(t, T, [540, 1040, 1.15], [600, 1040, 1.12], P.ease.inout));
  room(ctx, f, { eyes: { gold: 1, silver: 0.5, bronze: 0.4 + 0.6 * kb }, figure: false });
  finish(ctx, f, [eyeLight("gold", 1 - 0.5 * kb, 300), eyeLight("silver", 0.5, 260), eyeLight("bronze", kb, 330)], { dark: 0.8 });
  camera(ctx, CAMNOW);
  P.pen(ctx, [[DX.gold + 40, 780], [540, 700], [DX.bronze - 40, 780]], { k: P.prog(t, b.bronze, 0.6), boil: f, w: 8 });
  P.pen(ctx, [[DX.bronze - 75, 752], [DX.bronze - 40, 780], [DX.bronze - 82, 795]], { k: P.prog(t, b.bronze + 0.55, 0.2), boil: f, w: 8 });
  P.screen(ctx);
  P.hand(ctx, "GOLD SAYS: BRONZE TOOK IT", P.W / 2, P.H * (P.WIDE ? 0.1 : 0.13), { size: 92 * P.U, k: P.pop(t, 0), boil: f });
}
function S_thief(ctx, t, T, sh, f) {
  const b = sh.beats, liar = t >= b.thief;
  camera(ctx, P.shake(P.drift(t, T, [DX.bronze, HEAD + 110, 2.15], [DX.bronze, HEAD + 100, 2.3]), t, b.thief, 10));
  room(ctx, f, { eyes: { bronze: 1 }, mood: { bronze: liar ? "liar" : undefined }, figure: false });
  finish(ctx, f, [eyeLight("bronze", 1, 330)], { dark: 0.78 });
  P.hand(ctx, "BRONZE IS...", P.W / 2, P.H * (P.WIDE ? 0.15 : 0.19), { size: 110 * P.U, k: P.pop(t, 0), boil: f });
  P.stamp(ctx, "THE THIEF", P.W / 2, P.H * (P.WIDE ? 0.27 : 0.31), P.prog(t, b.thief, 0.35), { size: (P.WIDE ? 120 : 140) * P.U });
}
function S_end(ctx, t, T, sh, f) {
  const b = sh.beats, card = P.prog(t, b.card, 0.5);
  camera(ctx, P.drift(t, T, [DX.bronze, HEAD + 110, 2.05], [DX.bronze, HEAD + 100, 2.25]));
  room(ctx, f, { eyes: { bronze: 0.9 }, mood: { bronze: "smug" }, figure: false });
  finish(ctx, f, [eyeLight("bronze", 1, 330)], { dark: 0.8, clock: false });
  if (card > 0) {
    ctx.save(); ctx.globalAlpha = card * 0.82; ctx.fillStyle = "#070d13"; ctx.fillRect(0, 0, P.W, P.H); ctx.restore();
    P.hand(ctx, "A BRAND NEW RIDDLE", P.W / 2, P.H * 0.42, { size: 104 * P.U, k: card, boil: f });
    P.hand(ctx, "WRITTEN AND ANIMATED BY CLAUDE", P.W / 2, P.H * 0.42 + 100 * P.U, { size: 66 * P.U, k: card, boil: f, weight: 400, color: P.PAL.grey });
  }
}
