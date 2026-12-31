// Grows the vessels around the heart, in the heart's own space: x to the right,
// y up, z toward the viewer, and the heart about two units tall. The places
// where they start match the heart in field.js.

const ARTERY = 0;
const VEIN = 1;
const STEP = 0.05;

/** Numbers per point: x, y, z, radius, distance from the heart, artery or vein. */
export const POINT = 6;

function randomFrom(seed) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const unit = ([x, y, z]) => {
  const length = Math.hypot(x, y, z) || 1;
  return [x / length, y / length, z / length];
};

// Where each one starts, which way it leaves, where it wants to go, then its
// radius, kind, length, and how straight it runs.
const MAINS = [
  [[-0.05, 1.55, -0.05], [0, 1, 0], [-0.9, 0.55, 0.5], 0.05, ARTERY, 5, 0.06],
  [[0.17, 1.6, -0.1], [0, 1, 0], [0.2, 0.7, -0.8], 0.05, ARTERY, 4.5, 0.06],
  [[0.4, 1.5, -0.18], [0.2, 1, 0], [1, 0.4, 0.4], 0.055, ARTERY, 5.5, 0.06],
  [[0.36, 1.02, -0.26], [0.5, -0.2, -0.8], [0.05, -1, 0], 0.13, ARTERY, 9, 0.12],
  [[0.62, 0.5, -0.25], [1, 0, -0.4], [1, 0.05, -0.6], 0.07, ARTERY, 6, 0.06],
  [[0.6, 0.35, -0.2], [1, -0.2, 0], [0.8, -0.35, 0.7], 0.06, ARTERY, 6, 0.06],
  [[-0.7, 0.35, -0.1], [-1, 0, -0.3], [-1, 0, -0.6], 0.07, ARTERY, 6, 0.06],
  [[-0.72, 0.2, 0], [-1, -0.2, 0.2], [-0.8, -0.35, 0.7], 0.06, ARTERY, 6, 0.06],
  [[-0.42, 1.26, -0.06], [0, 1, 0], [-0.5, 0.7, -0.7], 0.09, VEIN, 5, 0.06],
  [[0.78, 0.94, 0], [1, 0.1, 0], [1, 0.2, -0.1], 0.08, VEIN, 6.5, 0.06],
  [[-0.6, 0.72, -0.3], [-1, 0.1, -0.2], [-1, 0.3, 0.2], 0.08, VEIN, 6.5, 0.06],
  [[-0.46, -0.52, -0.2], [0, -1, -0.2], [0.03, -1, 0.04], 0.11, VEIN, 9, 0.12],
];

export function growVeins() {
  const random = randomFrom(11);
  const points = [];

  function branch(place, leaving, goal, radius, distance, kind, length, pull, depth) {
    let [x, y, z] = place;
    let way = unit(leaving);
    goal = unit(goal);
    const full = radius;
    let next = 0.2 + random() * 0.4;
    for (let gone = 0; gone < length; gone += STEP) {
      radius = full * (1 - 0.72 * (gone / length));
      way = unit(way.map((v, i) => v + (goal[i] - v) * pull + (random() - 0.5) * 0.3));
      x += way[0] * STEP;
      y += way[1] * STEP;
      z += way[2] * STEP;
      points.push(x, y, z, radius, distance + gone, kind);
      next -= STEP;
      if (next > 0 || depth === 0 || length - gone < 0.4) continue;
      // Branches lean away from the middle, so they fill the space around it.
      const side = unit([random() - 0.5 + x * 0.12, random() - 0.5, random() - 0.5 + z * 0.12]);
      const turn = way.map((v, i) => v * 0.6 + side[i]);
      const rest = Math.min(length - gone, 4.5) * (0.4 + random() * 0.35);
      branch([x, y, z], turn, turn, Math.max(radius * 0.62, 0.014), distance + gone, kind, rest, 0.03, depth - 1);
      next = 0.3 + random() * 0.5;
    }
  }

  for (const [place, leaving, goal, radius, kind, length, pull] of MAINS) {
    branch(place, leaving, goal, radius, 0.3, kind, length, pull, 3);
  }
  return new Float32Array(points);
}
