/* scenes.js for "He Practiced Smiling In The Mirror Every Morning": one function per drawing (1024 x 1536).
   The kit is ../../kit/sketch.js (K). The man's hair is parted on the left and his mole sits on his left cheek;
   his reflection is the same head with flip: 1, so both swap sides, which the ending depends on. */
const C = K.C;
const man = (o) => Object.assign({ hair: "part", mole: true }, o);
const refl = (o) => man(Object.assign({ flip: 1 }, o));
const bath = (o) => K.wall(Object.assign({ fill: C.mid, tiles: 150, line: C.bg }, o));
const glassWall = () => K.wall({ fill: C.light, tiles: 150, line: C.cloth });
const office = () => K.wall({ fill: C.bg }) + K.line(-40, 300, 1064, 310, { w: 3, stroke: C.dark, sketch: false }) + K.rect(640, 120, 300, 170, { fill: C.light, w: 3.6 });
const hallway = () => K.wall({ fill: C.bg }) + K.rect(-40, 1180, 1104, 400, { fill: C.dark, w: 4.4 }) + K.line(-40, 1180, 1064, 1176, { w: 4 });
const MIRRORS = [[80, 380, 250, 370], [390, 250, 270, 540], [720, 430, 230, 310]];

SCENES = {
  d01: () => K.scene(bath(), K.person(man({ x: 512, y: 640, s: 1.55, expr: "grin", sweat: 2, look: [0.1, 0] }))),
  d02: () => K.scene(bath(),
    K.mirror({ x: 150, y: 110, w: 740, h: 940, inner: glassWall() + K.person(refl({ x: 575, y: 560, s: 1.05, expr: "grin" })) }),
    K.backHead({ x: 330, y: 1080, s: 1.3 })),
  d03: () => K.scene(K.wall({ fill: C.bg }), K.head(man({ x: 512, y: 520, s: 3.0, expr: "grin", sweat: 3, wrinkles: true }))),
  d04: () => K.scene(K.wall({ fill: C.dark }),
    K.g(K.shaded("M-300,560 L1400,600 L1400,940 L-300,980 Z", C.skin, 0, -60) + K.rect(-300, 520, 420, 500, { fill: C.pale, w: 4.4 }) +
      K.line(120, 540, 126, 1000, { w: 3 }) + K.ell(60, 640, 14, 14, { fill: C.white, w: 2.6 }) +
      K.watch({ x: 580, y: 770, r: 230, strap: 0.95, hour: 10, min: 0, sec: 0 }), "rotate(-24 512 760)")),
  d05: () => K.scene(office(), K.person(man({ x: 600, y: 560, s: 0.95, expr: "grin", look: [-0.2, 0.1] })),
    K.desk({ y: 1020 }), K.monitor({ x: 40, y: 640, w: 380, h: 280 })),
  d06: () => K.scene(office(),
    K.person({ x: 300, y: 860, s: 0.95, tie: false, shirt: C.cloth, cardigan: 1, expr: "happy", hair: "bob", shape: "soft", mole: false, stubble: false, look: [0.3, 0] }),
    K.person({ x: 735, y: 760, s: 1.05, jacket: C.mid, expr: "happy", hair: "bald", shape: "round", stache: true, mole: false, look: [-0.3, 0] }),
    K.desk({ y: 1300, fill: C.cloth })),
  d07: () => K.scene(bath(), K.person(man({ x: 512, y: 660, s: 1.55, expr: "tired" }))),
  d08: () => K.scene(bath(),
    K.mirror({ x: 40, y: 110, w: 740, h: 940, inner: glassWall() + K.person(refl({ x: 380, y: 560, s: 1.05, expr: "creepy" })) }),
    K.backHead({ x: 760, y: 1090, s: 1.25 })),
  d09: () => K.scene(K.wall({ fill: C.bg }), K.head(man({ x: 512 - 74 * 5.4, y: 770, s: 5.4, expr: "scared", look: [0.15, -0.1] })), K.drop(820, 470, 2.4)),
  d10: () => K.scene(bath(), K.person(man({ x: 512, y: 650, s: 1.5, expr: "tired", rot: -10, bodyRot: -3 }))),
  d11: () => K.scene(bath(), K.person(man({ x: 450, y: 640, s: 1.5, expr: "grin", sweat: 4, look: [0.7, 0] })),
    K.rect(860, -40, 60, 1640, { fill: C.dark, w: 4.4 }) + K.rect(920, -40, 200, 1640, { fill: C.light, w: 3.6 })),
  d12: () => K.scene(bath(), K.mirror({ x: -30, y: -30, w: 1084, h: 1400, frame: 44, inner: glassWall() + K.person(refl({ x: 512, y: 560, s: 1.35, expr: "creepy" })) }),
    K.backHead({ x: 880, y: 1380, s: 0.62 })),
  d13: () => K.scene(K.wall({ fill: C.dark }), K.mirror({ x: 60, y: 80, w: 904, h: 1250, frame: 36, inner: glassWall() + K.person(refl({ x: 512, y: 620, s: 1.6, expr: "creepy" })) })),
  d14: () => K.scene(hallway(), ...MIRRORS.map(([x, y, w, h]) => K.mirror({ x, y, w, h, frame: 20 }) + K.towel({ x: x + 6, y: y - 14, w: w - 12, h: h + 30 }))),
  d15: () => K.scene(K.wall({ fill: C.dark }), K.person(man({ x: 512, y: 640, s: 1.55, expr: "whisper", sweat: 2, look: [0, 0.2] }))),
  d16: () => K.scene(K.wall({ fill: C.dark }), K.night(K.bed({ x: 512, y: 600, s: 1.2 }) + K.head(man({ x: 512, y: 590, s: 1.25, expr: "scared", look: [0, -0.3], blush: false })) + K.blanket({ x: 512, y: 720 }), 0.45)),
  d17: () => K.scene(K.night(bath() + K.mirror({ x: 200, y: 180, w: 620, h: 760 }) + K.towel({ x: 210, y: 160, w: 600, h: 820 }) + K.sink({ x: 262, y: 1110, w: 500 }), 0.5)),
  d18: () => K.scene(K.night(K.wall({ fill: C.mid }) + K.towel({ x: -60, y: -80, w: 1144, h: 1720, bumps: [[360, 740], [512, 690], [664, 750]] }), 0.35)),
  d19: () => K.scene(K.night(K.wall({ fill: C.bg }) + K.rect(-40, -40, 150, 1640, { fill: C.dark, w: 4.4 }) + K.person(man({ x: 540, y: 640, s: 1.5, expr: "terror", sweat: 3, look: [0, -0.1] })), 0.3)),
  d20: () => K.scene(K.night(bath() + K.mirror({ x: 200, y: 180, w: 620, h: 760, glass: C.dark }) + K.sink({ x: 262, y: 1110, w: 500 }), 0.4),
    K.g(K.towel({ x: 260, y: 900, w: 520, h: 460 }), "rotate(-16 512 1120)"), K.motion(512, 520, 300, 90, 5, 110, C.light)),
  d21: () => K.scene(K.wall({ fill: C.dark }), K.mirror({ x: 40, y: 60, w: 944, h: 1320, frame: 36, glass: C.mid,
    inner: K.wall({ fill: C.cloth, tiles: 150, line: C.mid }) + K.person(refl({ x: 512, y: 600, s: 1.6, expr: "creepy", glow: true })) })),
  d22: () => K.scene(K.mirror({ x: -40, y: -40, w: 1104, h: 1620, frame: 40, glass: C.mid,
    inner: K.wall({ fill: C.cloth, tiles: 150, line: C.mid }) + K.head(refl({ x: 512, y: 420, s: 1.35, expr: "creepy", glow: true })) +
      K.hand({ x: 512, y: 1010, s: 2.3, skin: C.pale }) })),
  d23: () => K.scene(K.wall({ fill: C.cloth }), K.head(refl({ x: 512, y: 300, s: 3.6, expr: "creepy", glow: true }))),
  d24: () => K.scene(bath(), K.person(man({ x: 250, y: 620, s: 1.3, expr: "terror", sweat: 3, look: [0.5, 0] })),
    K.mirror({ x: 500, y: -60, w: 700, h: 1700, frame: 40, inner: glassWall() + K.person(refl({ x: 790, y: 620, s: 1.3, expr: "creepy", glow: true, look: [-0.5, 0] })) })),
  d25: () => K.scene(office(), K.person(refl({ x: 512, y: 540, s: 0.85, expr: "creepy" })),
    K.desk({ y: 1100 }), K.monitor({ x: -40, y: 760, w: 320, h: 240, back: true }), K.monitor({ x: 760, y: 780, w: 320, h: 240, back: true })),
  d26: () => K.scene(office(), K.person(refl({ x: 512, y: 640, s: 1.6, expr: "creepy", glow: true, pupScale: 0.7 }))),
  d27: () => K.scene(office(), K.person({ x: 512, y: 620, s: 1.6, jacket: C.mid, expr: "happy", hair: "bald", shape: "round", stache: true, mole: false, sweat: 1, look: [0.2, 0] })),
  d28: () => K.scene(office(), K.person(refl({ x: 512, y: 900, s: 2.6, expr: "creepy" }))),
  d29: () => K.scene(K.wall({ fill: C.bg }), K.head(refl({ x: 512 - 84 * 3.6, y: 768 - 96 * 3.6, s: 3.6, expr: "creepy" }))),
  d30: () => K.scene(hallway(), ...MIRRORS.map(([x, y, w, h]) => K.mirror({ x, y, w, h, frame: 20 })), K.pile({ x: 512, y: 1260 })),
  d31: () => K.scene(bath(), K.mirror({ x: 170, y: 200, w: 690, h: 860 }),
    K.tape(150, 220, 880, 1040), K.tape(880, 220, 150, 1040), K.tape(130, 600, 900, 640), K.sink({ x: 262, y: 1150, w: 500 })),
  d32: () => K.scene(K.mirror({ x: -60, y: -60, w: 1144, h: 1700, frame: 50, glass: C.dark }),
    K.tape(-80, 200, 1100, 1300, { w: 150 }), K.tape(1100, 160, -80, 1360, { w: 150 }), K.tape(-80, 760, 1100, 800, { w: 130 })),
  d33: () => K.scene(K.wall({ fill: C.light, tiles: 150, line: C.cloth }),
    K.mirror({ x: 170, y: 200, w: 690, h: 860, glass: C.dark, inner: K.wall({ fill: C.dark }) + K.head(man({ x: 515, y: 640, s: 0.95, expr: "sad_smile", blush: false })) }),
    K.tape(150, 470, 880, 500, { w: 150 }), K.tape(150, 790, 880, 820, { w: 150 }), K.tape(150, 330, 880, 300, { w: 130 }),
    K.tape(150, 960, 880, 940, { w: 130 }), K.sink({ x: 262, y: 1150, w: 500 })),
  d34: () => K.scene(K.mirror({ x: -40, y: -40, w: 1104, h: 1620, frame: 40, glass: C.dark,
    inner: K.wall({ fill: C.dark }) + K.person(man({ x: 512, y: 600, s: 1.4, expr: "sad_smile", tears: true, sweat: 2 })) +
      K.hand({ x: 170, y: 980, s: 1.25, rot: -8 }) + K.hand({ x: 854, y: 980, s: 1.25, rot: 8, flip: 1 }) }),
    K.tape(-80, 150, 1100, 120, { w: 170 }), K.tape(-80, 1400, 1100, 1430, { w: 170 })),
};
