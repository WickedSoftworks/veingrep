// Turns scrolling into a trip around the heart. Each section stays put for a
// while, the view travels to the next one, and the panels swing in and out.

import Lenis from "lenis";

const root = document.documentElement;
const wide = matchMedia("(min-width: 1101px)");

// How far around and above the heart the view is, in radians, and how close.
const VIEWS = {
  top: [0, 0, 1],
  speed: [0.8, 0.15, 1.05],
  patterns: [1.95, -0.25, 1.3],
  files: [3.2, 0.3, 1.1],
  output: [4.2, -0.2, 1.4],
  looks: [4.7, 0.15, 1.15],
  accuracy: [5.2, 0.25, 1.05],
  colors: [6.2, 0, 1.2],
  install: [6.75, -0.2, 2],
};
const DRIFT = 0.3; // how much of the scroll the text behind follows
const QUIET = 12;

const clamp = (v) => Math.min(1, Math.max(0, v));
const smooth = (from, to, v) => {
  const t = clamp((v - from) / (to - from));
  return t * t * (3 - 2 * t);
};
/** Rises from a to b, stays at 1, and falls from c to d. */
const between = (v, a, b, c, d) => smooth(a, b, v) * (1 - smooth(c, d, v));
const mix = (a, b, t) => a + (b - a) * t;

/** `arrive(panel)` is called each time a panel comes into view. */
export function createStage(arrive) {
  const scenes = [...document.querySelectorAll(".opening, .chapter")].map((section) => {
    const [yaw, pitch, zoom] = VIEWS[section.id];
    const lines = section.querySelectorAll("[data-quiet] > *");
    return { section, yaw, pitch, zoom, lines, dock: section.firstElementChild, hole: section.querySelector(".hole"), copy: section.querySelector("[data-quiet]"), prompt: section.querySelector(".prompt"), panel: section.querySelector(".panel"), arrived: false };
  });
  const quiet = new Float32Array(QUIET * 4);
  const quietness = new Float32Array(QUIET);
  let pinned = false;
  let lenis = null;
  let height = 0;

  function measure() {
    height = innerHeight;
    for (const scene of scenes) {
      const { top, height: tall } = scene.section.getBoundingClientRect();
      const dock = scene.dock.offsetHeight;
      scene.dock.style.setProperty("--tall", `${dock}px`);
      scene.top = top + scrollY;
      scene.tall = tall;
      scene.above = parseFloat(getComputedStyle(scene.dock).paddingTop);
      // It stops moving once all of it has been on the screen.
      scene.stops = scene.top + Math.max(0, dock - height);
      scene.leaves = Math.max(scene.stops, scene.top + tall - height);
    }
  }

  function pose({ hole, yaw, pitch, zoom, top, leaves }, y) {
    const { x, y: up, width, height: tall } = hole.getBoundingClientRect();
    const size = Math.min(tall / 2.75, width / 1.7) * zoom;
    const along = leaves > top ? clamp((y - top) / (leaves - top)) - 0.5 : 0;
    // A heart too tall for its place runs off the bottom, not the top.
    const middle = Math.max(up + tall / 2 + size * 0.26, up + size * 1.45);
    return { x: x + width / 2, y: middle, size, yaw: yaw + along * 0.5, pitch };
  }

  function stageScene(scene, y, time) {
    const { panel, dock, copy, prompt } = scene;
    const middle = (y + height / 2 - scene.top) / scene.tall;
    const last = scene === scenes.at(-1);
    const now = dock.getBoundingClientRect().top;
    const seen = (e) => smooth(height, height * 0.72, now + e.offsetTop) * smooth(0, height * 0.2, now + e.offsetTop + e.offsetHeight);
    let read, shown;
    if (wide.matches) {
      read = between(middle, -0.16, 0.06, last ? 8 : 0.8, last ? 9 : 0.93);
      shown = between(middle, 0.04, 0.16, 0.84, 0.96);
    } else {
      read = seen(copy);
      shown = panel ? seen(panel) : 0;
    }
    copy.style.opacity = read.toFixed(3);
    scene.read = read;
    if (prompt) prompt.style.opacity = (wide.matches ? read : seen(prompt)).toFixed(3);
    if (!panel) return;

    panel.classList.toggle("away", shown < 0.05);
    panel.style.opacity = shown.toFixed(3);
    if (shown === 0) {
      scene.arrived = false;
      panel.style.transform = "none";
      return;
    }
    const turned = clamp((y - scene.top) / (scene.leaves - scene.top)) - 0.5;
    // On a wide screen the panel holds its place while the page moves under it,
    // unless it is too tall to be seen whole.
    const spare = height - scene.above - 24 - panel.offsetHeight;
    const hold = wide.matches && spare >= 0 ? scene.above + spare / 2 - now - panel.offsetTop : 0;
    const lean = wide.matches ? 1 : 0.45;
    const values = {
      "--x": `${(1 - shown) * 44 * lean - turned * 60 * lean}px`,
      "--y": `${hold + Math.sin(time * 0.8 + scene.yaw) * 4}px`,
      "--turn": `${(-11 + turned * 12 - (1 - shown) * 8) * lean}deg`,
      "--tip": `${(2.5 + Math.sin(time * 0.6 + scene.yaw) * 1.1) * lean}deg`,
      "--size": mix(0.94, 1, shown),
    };
    panel.style.transform = "";
    for (const [name, value] of Object.entries(values)) panel.style.setProperty(name, value);
    if (shown > 0.35 && !scene.arrived) {
      scene.arrived = true;
      arrive(panel);
    }
  }

  function look(time) {
    const y = scrollY;
    let i = 0;
    while (i + 1 < scenes.length && scenes[i + 1].top <= y) i++;
    if (!pinned) i = 0;
    const [here, next] = [scenes[i], pinned ? scenes[i + 1] : null];
    let heart = pose(here, y);
    let { yaw, pitch } = heart;
    if (next && y > here.leaves) {
      const t = smooth(here.leaves, next.top, y);
      const there = pose(next, y);
      heart = { x: mix(heart.x, there.x, t), y: mix(heart.y, there.y, t), size: mix(heart.size, there.size, t) };
      yaw = mix(yaw, there.yaw, t);
      pitch = mix(pitch, there.pitch, t);
    }

    let used = 0;
    quietness.fill(0);
    for (const scene of scenes) {
      if (scene.top > y + height || scene.top + scene.tall < y) continue;
      if (pinned) stageScene(scene, y, time);
      for (const line of scene.lines) {
        const { left, top, right, bottom } = line.getBoundingClientRect();
        if (used === QUIET || bottom < 0 || top > height) continue;
        quiet.set([left - 6, top - 6, right + 6, bottom + 6], used * 4);
        quietness[used++] = scene.read ?? 1;
      }
    }
    return { heart, yaw, pitch, drift: y * (pinned ? DRIFT : 1), quiet, quietness };
  }

  function go(section, options) {
    const scene = scenes.find((s) => s.section === section);
    if (lenis) lenis.scrollTo(scene.top + (scene.leaves - scene.top) * (scene.panel && wide.matches ? 0.3 : 0), options);
    else section.scrollIntoView();
  }
  document.addEventListener("click", (event) => {
    const link = event.target.closest?.("a[href^='#']");
    const section = link && scenes.find((s) => `#${s.section.id}` === link.hash)?.section;
    if (!section || !lenis || event.metaKey || event.ctrlKey || event.shiftKey) return;
    event.preventDefault();
    history.pushState(null, "", link.hash);
    go(section);
    section.focus({ preventScroll: true });
  });
  for (const { section } of scenes) {
    // Reaching something faded with the keyboard brings its section into place.
    section.addEventListener("focusin", ({ target }) => {
      const faded = target !== section && target.closest("[data-quiet], .prompt, .panel")?.style.opacity;
      if (pinned && faded && faded < 0.9 && target.matches(":focus-visible")) go(section, { immediate: true });
    });
  }

  return {
    look,
    measure,
    set pinned(value) {
      pinned = value;
      root.classList.toggle("pinned", value);
      lenis?.destroy();
      lenis = value ? new Lenis({ autoRaf: true, allowNestedScroll: true }) : null;
      for (const { panel, copy, prompt } of value ? [] : scenes) {
        panel?.removeAttribute("style");
        panel?.classList.remove("away");
        copy.style.opacity = "";
        prompt?.style.removeProperty("opacity");
      }
      for (const scene of scenes) delete scene.read;
      measure();
    },
  };
}
