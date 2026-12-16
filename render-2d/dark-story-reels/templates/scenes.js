/* scenes.js: one function per drawing, each returning a 1024 x 1536 SVG drawing built with the kit K (kit/sketch.js).
   Keep the ids the same as in story.json. See SKILL.md (route a) and examples/smile/scenes.js. */
const C = K.C;
const man = (o) => Object.assign({ hair: "part", mole: false, shape: "long" }, o);   // the main character, the same in every shot

SCENES = {
  d01: () => K.scene(K.wall({ fill: C.bg }), K.person(man({ x: 512, y: 640, s: 1.5, expr: "scared", sweat: 2, look: [0, 0.4] }))),
  d02: () => K.scene(K.wall({ fill: C.dark }), K.hand({ x: 512, y: 600, s: 2, rot: 180 })),
  d03: () => K.scene(K.wall({ fill: C.mid }), K.person(man({ x: 512, y: 660, s: 1.5, expr: "terror", sweat: 3 }))),
  d04: () => K.scene(K.wall({ fill: C.bg }), K.curve([[200, 1400], [260, 900], [180, 500], [300, 120]], { w: 9 })),
};
