// The name in the footer: loose characters on springs. The pointer pushes them
// away, and they swing back when it leaves.

const STIFFNESS = 120;
const DAMPING = 13.5;
const REACH = 11; // characters
const PUSH = 0.36;

export function createWord(canvas, name, letters, calm) {
  const context = canvas.getContext("2d");
  let glyphs = [];
  let cellW, cellH, width, height, ratio, colors;
  let pointer = null;
  let frame = 0;
  let before = 0;

  function resize() {
    ratio = Math.min(devicePixelRatio || 1, 2);
    [cellW, cellH] = canvas.clientWidth < 700 ? [4.4, 7.4] : [7.2, 12];
    const cols = Math.floor(canvas.clientWidth / cellW);

    // Draw the name large, then see how much of each cell it covers.
    const family = getComputedStyle(document.documentElement).getPropertyValue("--display");
    const [fineX, fineY] = [4, 6];
    const sheet = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
    sheet.font = `700 100px ${family}`;
    const size = ((cols * fineX) / sheet.measureText(name).width) * 100 * 0.985;
    const squash = (fineY / cellH) * (cellW / fineX);
    const rows = Math.ceil((size * squash * 0.98) / fineY);
    sheet.canvas.width = cols * fineX;
    sheet.canvas.height = rows * fineY;
    sheet.font = `700 ${size}px ${family}`;
    sheet.textAlign = "center";
    sheet.filter = "blur(1.5px)";
    sheet.setTransform(1, 0, 0, squash, 0, 0);
    sheet.fillText(name, (cols * fineX) / 2, size * 0.75);
    const { data } = sheet.getImageData(0, 0, cols * fineX, rows * fineY);

    glyphs = [];
    for (let row = 0; row < rows; row++) {
      for (let col = 0; col < cols; col++) {
        let cover = 0;
        for (let y = 0; y < fineY; y++) for (let x = 0; x < fineX; x++) cover += data[((row * fineY + y) * cols * fineX + col * fineX + x) * 4 + 3];
        cover /= fineX * fineY * 255;
        if (cover < 0.08) continue;
        glyphs.push({ letter: letters[(row * cols + col) % letters.length], x: (col + 0.5) * cellW, y: (row + 0.55) * cellH, cover, dx: 0, dy: 0, vx: 0, vy: 0 });
      }
    }
    glyphs.sort((a, b) => (a.cover > 0.55) - (b.cover > 0.55));
    width = cols * cellW;
    height = rows * cellH;
    canvas.width = Math.round(width * ratio);
    canvas.height = Math.round(height * ratio);
    canvas.style.aspectRatio = `${width} / ${height}`;
    recolor();
  }

  function recolor() {
    const style = getComputedStyle(document.documentElement);
    colors = ["--blood", "--blood-strong"].map((color) => style.getPropertyValue(color));
    draw();
  }

  function draw() {
    const family = getComputedStyle(document.documentElement).getPropertyValue("--mono");
    context.setTransform(ratio, 0, 0, ratio, 0, 0);
    context.clearRect(0, 0, width, height);
    context.textAlign = "center";
    context.textBaseline = "middle";
    let bold = null;
    for (const { letter, x, y, dx, dy, cover } of glyphs) {
      if (bold !== cover > 0.55) {
        bold = cover > 0.55;
        context.font = `${bold ? 700 : 400} condensed ${cellH * 0.8}px ${family}`;
        context.fillStyle = colors[Number(bold)];
      }
      context.globalAlpha = 0.3 + 0.7 * cover;
      context.fillText(letter, x + dx, y + dy);
    }
    context.globalAlpha = 1;
  }

  /** Moves every spring on by `seconds`. Returns whether any is still moving. */
  function step(seconds) {
    const reach = cellH * REACH;
    const parts = Math.max(1, Math.ceil(seconds * 120));
    const dt = seconds / parts;
    let moving = false;
    for (const g of glyphs) {
      let [toX, toY] = [0, 0];
      if (pointer) {
        const [x, y] = [g.x - pointer.x, g.y - pointer.y];
        const away = Math.hypot(x, y);
        if (away < reach && away > 0.001) {
          const push = (reach * PUSH * (1 - away / reach) ** 2) / away;
          [toX, toY] = [x * push, y * push];
        }
      }
      if (!toX && !toY && !g.dx && !g.dy && !g.vx && !g.vy) continue;
      for (let i = 0; i < parts; i++) {
        g.vx += ((toX - g.dx) * STIFFNESS - g.vx * DAMPING) * dt;
        g.vy += ((toY - g.dy) * STIFFNESS - g.vy * DAMPING) * dt;
        g.dx += g.vx * dt;
        g.dy += g.vy * dt;
      }
      if (Math.abs(g.dx - toX) + Math.abs(g.dy - toY) > 0.02 || Math.abs(g.vx) + Math.abs(g.vy) > 0.2) moving = true;
      else Object.assign(g, { dx: toX, dy: toY, vx: 0, vy: 0 });
    }
    return moving;
  }

  function tick(now) {
    const seconds = Math.min(1 / 30, Math.max(0.001, (now - before) / 1000));
    before = now;
    frame = step(seconds) ? requestAnimationFrame(tick) : 0;
    draw();
  }
  function wake() {
    if (frame) return;
    before = performance.now();
    frame = requestAnimationFrame(tick);
  }
  function aim({ clientX, clientY }) {
    const { left, top, width: wide } = canvas.getBoundingClientRect();
    const scale = width / wide;
    const [x, y] = [(clientX - left) * scale, (clientY - top) * scale];
    const reach = cellH * REACH;
    const near = !calm.matches && x > -reach && y > -reach && x < width + reach && y < height + reach;
    if (!near && !pointer) return;
    pointer = near ? { x, y } : null;
    wake();
  }
  function release() {
    if (!pointer) return;
    pointer = null;
    wake();
  }

  addEventListener("pointermove", aim, { passive: true });
  addEventListener("pointerdown", aim, { passive: true });
  addEventListener("pointerup", (event) => { if (event.pointerType === "touch") release(); }, { passive: true });
  addEventListener("pointercancel", release, { passive: true });
  addEventListener("blur", release);
  document.documentElement.addEventListener("mouseleave", release);
  resize();
  return { resize, recolor };
}
