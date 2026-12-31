// Grows the vessels for the whole page and draws them into a grid with one
// entry per character: [strength, distance from the heart, artery..vein, quiet].

const ARTERY = 0;
const VEIN = 1;

function randomFrom(seed) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** `layout` is in CSS pixels from the top of the page. */
export function growVeins({ width, height, cellW, cellH, heart, stops, panels, quiet, word }) {
  const cols = Math.ceil(width / cellW) + 1;
  const rows = Math.ceil(height / cellH) + 1;
  const grid = new Float32Array(cols * rows * 4);
  const random = randomFrom(11);

  function stamp(x, y, radius, distance, kind, strength) {
    const reach = radius + 11;
    const top = Math.max(0, Math.floor((y - reach) / cellH));
    const bottom = Math.min(rows - 1, Math.ceil((y + reach) / cellH));
    const left = Math.max(0, Math.floor((x - reach) / cellW));
    const right = Math.min(cols - 1, Math.ceil((x + reach) / cellW));
    for (let row = top; row <= bottom; row++) {
      for (let col = left; col <= right; col++) {
        const away = Math.hypot((col + 0.5) * cellW - x, (row + 0.5) * cellH - y);
        if (away > reach) continue;
        const value = strength * (away < radius ? 1 - 0.4 * (away / radius) ** 2 : 0.6 * (1 - (away - radius) / 11) ** 2);
        const at = (row * cols + col) * 4;
        if (value > grid[at]) {
          grid[at] = value;
          grid[at + 1] = distance;
          grid[at + 2] = kind;
        }
      }
    }
  }

  function branch(x, y, angle, radius, distance, kind, length, depth) {
    const step = 5;
    const bend = (random() - 0.5) * 0.05;
    const full = radius;
    let next = 24 + random() * 50;
    for (let gone = 0; gone < length; gone += step) {
      radius = full * (1 - 0.75 * (gone / length));
      angle += bend + (random() - 0.5) * 0.26;
      x += Math.cos(angle) * step;
      y += Math.sin(angle) * step;
      if (x < -40 || x > width + 40 || y < 0 || y > height) return;
      stamp(x, y, Math.max(radius, 1.2), distance + gone, kind, 0.35 + 0.65 * Math.min(1, radius / 7));
      next -= step;
      if (next <= 0 && depth > 0 && length - gone > 40) {
        const side = random() < 0.5 ? -1 : 1;
        branch(x, y, angle + side * (0.45 + random() * 0.6), radius * 0.68, distance + gone, kind, (length - gone) * (0.5 + random() * 0.35), depth - 1);
        next = 34 + random() * 70;
      }
    }
  }

  /** A smooth line through `points`, with side branches. Returns its length. */
  function vessel(points, radius, distance, kind, { sway = 0, twigs = 0, tip = radius } = {}) {
    let gone = 0;
    let next = 60 + random() * 80;
    let last = null;
    const phase = kind === VEIN ? Math.PI : 0;
    const at = (list, i) => list[Math.max(0, Math.min(list.length - 1, i))];
    for (let i = 0; i < points.length - 1; i++) {
      const [a, b, c, d] = [at(points, i - 1), points[i], points[i + 1], at(points, i + 2)];
      const parts = Math.max(2, Math.ceil(Math.hypot(c[0] - b[0], c[1] - b[1]) / 5));
      for (let p = 0; p < parts; p++) {
        const t = p / parts;
        const curve = (k) => 0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3);
        const x = curve(0) + Math.sin(gone / 130 + phase) * sway;
        const y = curve(1);
        const r = radius + (tip - radius) * ((i + t) / (points.length - 1));
        stamp(x, y, r, distance + gone, kind, 0.35 + 0.65 * Math.min(1, r / 7));
        if (last) {
          const length = Math.hypot(x - last[0], y - last[1]);
          gone += length;
          next -= length;
          if (twigs && next <= 0) {
            const heading = Math.atan2(y - last[1], x - last[0]);
            const side = random() < 0.5 ? -1 : 1;
            branch(x, y, heading + side * (0.6 + random() * 0.6), r * 0.55, distance + gone, kind, twigs * (0.5 + random() * 0.7), 3);
            next = 70 + random() * 90;
          }
        }
        last = [x, y];
      }
    }
    return gone;
  }

  // Out of the heart to both sides. The numbers match the heart in field.js.
  const from = (x, y) => [heart.x + x * heart.size, heart.y - y * heart.size];
  const wide = Math.min(width * 0.52, 900);
  const small = Math.min(1, heart.size / 170);
  for (const [x, y, angle, radius, kind, length] of [
    [0.75, 0.95, -0.25, 9, VEIN, wide], [0.5, 0.45, 0.12, 8, ARTERY, wide], [0.42, -0.5, 0.5, 7, ARTERY, wide * 0.8],
    [-0.75, 0.55, Math.PI + 0.2, 9, VEIN, wide], [-0.6, 0.2, Math.PI - 0.1, 8, ARTERY, wide], [-0.42, -0.4, Math.PI - 0.55, 7, VEIN, wide * 0.8],
    [0.17, 1.6, -1.2, 4, ARTERY, wide * 0.4], [-0.05, 1.55, -2, 4, ARTERY, wide * 0.4], [-0.42, 1.25, -1.9, 6, VEIN, wide * 0.45],
  ]) branch(...from(x, y), angle, radius * (0.6 + 0.4 * small), 60, kind, length, 4);

  // Down the page, one artery out and one vein back.
  const path = [from(0.1, -0.7), [heart.x + 12, heart.y + heart.size * 1.5], ...stops];
  const big = width < 760 ? 7 : 13;
  const trunk = vessel(path, big, 40, ARTERY, { sway: 24, twigs: Math.min(460, width * 0.34) });
  vessel(path.map(([x, y]) => [x + 6, y]), big * 0.85, 40, VEIN, { sway: 27, twigs: Math.min(380, width * 0.28) });

  const total = path.at(-1)[1] - path[0][1];
  for (const panel of panels) {
    const near = path.reduce((best, stop) => (Math.abs(stop[1] - panel.y) < Math.abs(best[1] - panel.y) ? stop : best));
    const so = 40 + (trunk * (panel.y - path[0][1])) / total;
    if (panel.x - near[0] < 24) continue;
    vessel([[near[0], panel.y - 70], [near[0] + (panel.x - near[0]) * 0.4, panel.y - 18], [panel.x + 6, panel.y]], 6, so, ARTERY, { twigs: 60, tip: 5 });
  }

  // The name at the bottom, filled from the middle.
  if (word) {
    const canvas = document.createElement("canvas");
    const scale = 0.5;
    canvas.width = Math.ceil(word.width * scale);
    canvas.height = Math.ceil(word.height * scale);
    const context = canvas.getContext("2d", { willReadFrequently: true });
    const family = getComputedStyle(document.documentElement).getPropertyValue("--display");
    context.font = `700 100px ${family}`;
    const size = Math.min((canvas.width / context.measureText(word.text).width) * 100, canvas.height * 1.02);
    context.font = `700 ${size}px ${family}`;
    context.textAlign = "center";
    context.textBaseline = "alphabetic";
    context.fillText(word.text, canvas.width / 2, canvas.height * 0.74);
    const { data } = context.getImageData(0, 0, canvas.width, canvas.height);
    const middle = word.x + word.width / 2;
    for (let row = Math.floor(word.y / cellH); row < Math.min(rows, (word.y + word.height) / cellH); row++) {
      for (let col = 0; col < cols; col++) {
        const x = (col + 0.5) * cellW;
        const px = Math.floor((x - word.x) * scale);
        const py = Math.floor(((row + 0.5) * cellH - word.y) * scale);
        if (px < 0 || py < 0 || px >= canvas.width || py >= canvas.height) continue;
        if (data[(py * canvas.width + px) * 4 + 3] < 110) continue;
        const at = (row * cols + col) * 4;
        grid[at] = 1.25;
        grid[at + 1] = 40 + trunk + Math.abs(x - middle);
        grid[at + 2] = ARTERY;
      }
    }
  }

  // Fade everything that sits under text.
  for (let i = 3; i < grid.length; i += 4) grid[i] = 1;
  for (const box of quiet) {
    const soft = 46;
    const top = Math.max(0, Math.floor((box.y - soft) / cellH));
    const bottom = Math.min(rows - 1, Math.ceil((box.y + box.height + soft) / cellH));
    const left = Math.max(0, Math.floor((box.x - soft) / cellW));
    const right = Math.min(cols - 1, Math.ceil((box.x + box.width + soft) / cellW));
    for (let row = top; row <= bottom; row++) {
      for (let col = left; col <= right; col++) {
        const x = (col + 0.5) * cellW;
        const y = (row + 0.5) * cellH;
        const away = Math.hypot(Math.max(box.x - x, 0, x - box.x - box.width), Math.max(box.y - y, 0, y - box.y - box.height));
        const at = (row * cols + col) * 4 + 3;
        grid[at] = Math.min(grid[at], Math.min(1, away / soft) ** 1.5);
      }
    }
  }
  return { cols, rows, grid };
}
