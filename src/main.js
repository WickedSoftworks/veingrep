import { inject } from "@vercel/analytics";
import { decode, textOf } from "./decode.js";
import { files, filters, kept, looks, outputs, patterns } from "./recorded.js";
import sourceUrl from "./source.txt?url";

const root = document.documentElement;
const $ = (selector) => document.querySelector(selector);
const calm = matchMedia("(prefers-reduced-motion: reduce)");

function el(tag, attributes = {}, ...children) {
  const made = document.createElement(tag);
  for (const [key, value] of Object.entries(attributes)) made.setAttribute(key, value);
  made.append(...children);
  return made;
}
function save(key, value) {
  try { localStorage.setItem(key, value); } catch {}
}

/** A row of radio buttons. Calls `pick(index)` now and on every change. */
function choices(box, name, labels, pick, chosen = 0) {
  labels.forEach((label, i) => {
    const input = el("input", { type: "radio", name, value: i });
    input.checked = i === chosen;
    input.addEventListener("change", () => pick(i));
    box.append(el("label", { class: "pick" }, input, el("span", {}, label)));
  });
  pick(chosen);
}

// ---- Copying ----

function copyButton(button, code) {
  button.textContent = "Copy";
  let timer;
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(code.textContent);
      button.textContent = "Copied";
      $("#said").textContent = "Copied to the clipboard";
    } catch {
      getSelection().selectAllChildren(code);
      button.textContent = "Selected";
      $("#said").textContent = "Could not copy. The command is selected.";
    }
    clearTimeout(timer);
    timer = setTimeout(() => { button.textContent = "Copy"; $("#said").textContent = ""; }, 2000);
  });
}

// ---- Install commands ----

// These two addresses are redirects to the scripts on GitHub; see vercel.json.
const site = $("link[rel=canonical]").href;
const installs = {
  unix: `curl -fsSL ${site}install.sh | sh`,
  windows: `irm ${site}install.ps1 | iex`,
};
const boxes = [...document.querySelectorAll("[data-install]")];
function showSystem(system) {
  for (const box of boxes) {
    box.querySelector(`[value=${system}]`).checked = true;
    box.querySelector("code").textContent = installs[system];
  }
}
boxes.forEach((box, i) => {
  box.append($("#install-template").content.cloneNode(true));
  for (const input of box.querySelectorAll("input")) {
    input.name = `system-${i}`;
    input.addEventListener("change", () => showSystem(input.value));
  }
  copyButton(box.querySelector(".copy"), box.querySelector("code"));
});
showSystem(/Win/.test(navigator.platform) ? "windows" : "unix");

// ---- Speed ----

// Milliseconds, in the order of `tools`. For each search, all four took turns in one run.
const races = [
  ["worker", "The 53.7 MB log, a word on every line", 6.2, 50.1, 50.0, 11.8],
  ["[a-z]{10,100}", "The 53.7 MB log, no matches", 5.1, 66.0, 66.0, 10.6],
  ["-o worker_[0-9]+", "The 53.7 MB log, only the matches", 8.1, 85.2, 86.0, 34.5],
  ["'fn '", "About 8,000 source files", 52.4, 77.6, 74.6, 77.7],
  ["--sort path -l fn", "About 8,000 source files, in order", 52.3, 145.5, 147.3, 81.4],
  ["--json worker", "The 53.7 MB log, as JSON", 8.1, 317.6, 316.3, 109.4],
];
const tools = ["vg", "ripgrep 16.0", "ripgrep 15.2", "bgrep 0.1.9"];
const lanes = tools.map((name) => {
  const time = el("span", { class: "lane__time" });
  const bar = el("div", { class: "lane__bar" });
  const row = el("div", { class: "lane" }, el("span", { class: "lane__name" }, name), time, el("div", { class: "lane__track" }, bar));
  $("#race-lanes").append(row);
  return { row, time, bar };
});
let racing = 0;
let raceIndex = null;
function race(index, play = true) {
  raceIndex = index;
  cancelAnimationFrame(racing);
  const [, note, ...times] = races[index];
  const slowest = Math.max(...times);
  const slower = Math.round(2200 / slowest);
  $("#race-note").textContent = `${note}. Replayed ${slower} times slower.`;
  const show = (elapsed) => {
    times.forEach((time, i) => {
      const now = Math.min(time, elapsed);
      lanes[i].time.textContent = `${now.toFixed(1)} ms`;
      lanes[i].bar.style.transform = `scaleX(${now / slowest})`;
      lanes[i].row.classList.toggle("lane--first", now === time && time === Math.min(...times));
    });
  };
  if (!play || calm.matches) return show(slowest);
  const start = performance.now();
  const step = (now) => {
    const elapsed = Math.max(0, now - start) / slower;
    show(elapsed);
    if (elapsed < slowest) racing = requestAnimationFrame(step);
  };
  racing = requestAnimationFrame(step);
}
choices($("#race-picks"), "race", races.map(([command]) => el("code", {}, `vg ${command}`)), (i) => race(i, raceIndex !== null));
$("#race-again").addEventListener("click", () => race(raceIndex));

// ---- Patterns and output ----

function shell(name, recordings) {
  choices($(`#${name}-picks`), name, recordings.map(([label]) => label), (i) => {
    const [, command, parts] = recordings[i];
    $(`#${name}-command`).textContent = command;
    const output = $(`#${name}-output`);
    output.replaceChildren(...parts.map(([kind, text]) => (kind ? el("span", { class: kind }, text) : text)));
    output.scrollTo(0, 0);
  });
}
shell("pattern", patterns);
shell("output", outputs);
shell("look", looks);

// ---- Files ----

const rows = files.map((name) => {
  const state = el("span", { class: "files__state" });
  const row = el("li", {}, el("span", { class: "files__name" }, name), state);
  $("#file-list").append(row);
  return { row, state };
});
const switches = filters.map((flag) => {
  const input = el("input", { type: "checkbox" });
  input.addEventListener("change", showFiles);
  $("#file-switches").append(el("label", { class: "switch" }, input, flag));
  return input;
});
function showFiles() {
  const inside = kept[switches.map((s) => Number(s.checked)).join("")];
  rows.forEach(({ row, state }, i) => {
    row.dataset.in = inside.includes(i);
    state.textContent = inside.includes(i) ? "searched" : "skipped";
  });
  $("#file-command").textContent = ["vg --files", ...filters.filter((_, i) => switches[i].checked)].join(" ");
  $("#file-count").textContent = `${inside.length} of ${files.length} files`;
}
showFiles();

// ---- Accuracy ----

const MARKS = 7902;
const DIFFERENT = 17;
function drawMarks() {
  const canvas = $("#marks");
  const width = canvas.clientWidth;
  // Small enough that they all fit on a short screen, next to the numbers.
  const size = Math.max(3.5, Math.min(5, Math.sqrt((width * root.clientHeight * 0.44) / MARKS)));
  const across = Math.floor(width / size);
  const height = Math.ceil(MARKS / across) * size;
  const ratio = Math.min(devicePixelRatio || 1, 2);
  canvas.width = width * ratio;
  canvas.height = height * ratio;
  canvas.style.height = `${height}px`;
  const context = canvas.getContext("2d");
  const style = getComputedStyle(root);
  context.scale((ratio * size) / 5, (ratio * size) / 5);
  const line = (points) => { points.forEach(([x, y], i) => (i ? context.lineTo(x, y) : context.moveTo(x, y))); };
  for (const [from, to, color, weight] of [[0, MARKS - DIFFERENT, "--line-strong", 1], [MARKS - DIFFERENT, MARKS, "--blood-strong", 1.6]]) {
    context.beginPath();
    context.lineWidth = weight;
    context.strokeStyle = style.getPropertyValue(color);
    for (let i = from; i < to; i++) {
      const x = (i % across) * 5 + 1;
      const y = Math.floor(i / across) * 5 + 1;
      line([[x, y + 1], [x + 3, y + 1]]);
      line([[x, y + 3], [x + 3, y + 3]]);
      if (from) line([[x + 2.4, y - 0.4], [x + 0.6, y + 4.4]]);
    }
    context.stroke();
  }
}

// ---- Colors ----

const bloods = {
  human: ["Human", "Iron makes it red. The iron is in hemoglobin, which carries the oxygen."],
  crab: ["Horseshoe crab", "It carries oxygen with copper instead of iron, so it turns blue in air."],
  skink: ["Green-blooded skink", "It has so much of a green bile pigment that the red doesn’t show."],
  worm: ["Peanut worm", "Its iron isn’t in heme. It’s violet with oxygen and clear without."],
  icefish: ["Icefish", "It has no hemoglobin at all. Cold water holds enough oxygen to do without."],
};
const drop = '<svg viewBox="0 0 34 42" aria-hidden="true"><path d="M17 1C12 10 3 17 3 27a14 14 0 0 0 28 0C31 17 22 10 17 1Z"/></svg>';
for (const [key, [name]] of Object.entries(bloods)) {
  const input = el("input", { type: "radio", name: "blood", value: key });
  const label = el("label", { class: "drop", "data-blood": key }, input, name);
  input.insertAdjacentHTML("afterend", drop);
  input.addEventListener("change", () => { save("blood", key); paint(key); });
  $("#blood-picks").append(label);
}
copyButton($("[data-copy=blood-command]"), $("#blood-command"));

function bytes(color) {
  const context = el("canvas", { width: 1, height: 1 }).getContext("2d");
  context.fillStyle = color;
  context.fillRect(0, 0, 1, 1);
  return [...context.getImageData(0, 0, 1, 1).data].slice(0, 3);
}
function paint(blood = root.dataset.blood) {
  if (!(blood in bloods)) blood = "human";
  root.dataset.blood = blood;
  const picked = $(`.drop[data-blood=${blood}] input`);
  picked.checked = true;
  $("#blood-fact").textContent = bloods[blood][1];
  $("#blood-command").textContent = `--colors 'match:fg:${bytes(getComputedStyle($(".m")).color).join(",")}'`;
  $("meta[name=theme-color]").content = `rgb(${bytes(getComputedStyle(root).backgroundColor).join(" ")})`;
  drawMarks();
  field?.recolor();
  word?.recolor();
}

const themeButton = $("#theme");
function setTheme(theme) {
  root.dataset.theme = theme;
  themeButton.setAttribute("aria-pressed", theme === "light");
  paint();
}
themeButton.addEventListener("click", () => {
  const theme = root.dataset.theme === "light" ? "dark" : "light";
  save("theme", theme);
  setTheme(theme);
});

// ---- Background ----

let field = null;
let stage = null;
let word = null;

const DECODED = "legend, .pick span, .switch, .shell__command, .shell__output, .files__name, .files__state, .lane__name, .checks__key dt, .checks__key dd";
function arrive(panel) {
  decode([...panel.querySelectorAll(DECODED)], () => highlight(foundInPage));
  if (panel.matches(".race")) race(raceIndex);
}

function setPlaying(playing) {
  field.playing = playing;
  const button = $("#pulse");
  button.setAttribute("aria-pressed", !playing);
}

// ---- Searching the page ----

const input = $("#query");
const count = $(".prompt__count");
let worker = null;
let asked = 0;
let stopper;
let source = "";
let nodes = [];
let foundInPage = [];

function pageText() {
  nodes = [];
  let text = "";
  const walker = document.createTreeWalker($("#main"), NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    if (node.parentElement.closest(".prompt, .hidden, .copy")) continue;
    nodes.push([text.length, node]);
    text += `${textOf(node)}\n`;
  }
  return text;
}
function highlight(ranges) {
  if (!CSS.highlights) return 0;
  const found = [];
  let n = 0;
  for (let i = 0; i < ranges.length; i += 2) {
    while (n + 1 < nodes.length && nodes[n + 1][0] <= ranges[i]) n++;
    const [start, node] = nodes[n];
    if (ranges[i + 1] - start > node.length) continue;
    const range = new Range();
    range.setStart(node, ranges[i] - start);
    range.setEnd(node, ranges[i + 1] - start);
    found.push(range);
  }
  CSS.highlights.set("found", new Highlight(...found));
  return found.length;
}
function startWorker() {
  worker = new Worker(new URL("./search-worker.js", import.meta.url), { type: "module" });
  worker.postMessage({ source });
  worker.onmessage = ({ data }) => {
    if (data.id !== asked) return;
    clearTimeout(stopper);
    if (data.error) {
      count.textContent = data.error;
      return;
    }
    foundInPage = data.inPage;
    const onPage = highlight(foundInPage);
    const line = $(".prompt__line").getBoundingClientRect();
    field.mark(data.inSource, [line.x + line.width / 2, line.y]);
    const total = data.inSource.length / 2 + onPage;
    count.textContent = input.value ? `${total.toLocaleString("en")} ${total === 1 ? "match" : "matches"}` : "";
  };
}
function search() {
  if (!worker) startWorker();
  clearTimeout(stopper);
  worker.postMessage({ id: ++asked, query: input.value, page: pageText() });
  stopper = setTimeout(() => {
    worker.terminate();
    worker = null;
    highlight(foundInPage = []);
    field.mark([], [0, 0]);
    count.textContent = input.value === "(\\w+ ?)+#$" ? "your browser gave up; vg took 2 ms" : "too slow for your browser";
  }, 1000);
}
let typing;
input.addEventListener("input", () => {
  clearTimeout(typing);
  typing = setTimeout(search, 120);
});
$(".prompt").addEventListener("submit", (event) => { event.preventDefault(); search(); });
for (const button of document.querySelectorAll("[data-try]")) {
  button.addEventListener("click", () => { input.value = button.dataset.try; search(); });
}

async function startField() {
  $(".prompt").hidden = false;
  try {
    // Loaded apart from the rest, so the text never waits for it.
    const [{ createField }, { createStage }, { createWord }, text] = await Promise.all([
      import("./field.js"),
      import("./stage.js"),
      import("./word.js"),
      fetch(sourceUrl).then((reply) => (reply.ok ? reply.text() : Promise.reject(new Error(reply.status)))),
      ...["400 16px 'Martian Mono'", "700 16px 'Martian Mono'", "700 16px 'Funnel Display'", "600 16px 'Funnel Display'", "16px 'Funnel Sans'"].map((font) => document.fonts.load(font)),
    ]);
    source = text;
    word = createWord($(".foot__word"), "veingrep", text.replace(/[^A-Za-z0-9]/g, ""), calm);
    stage = createStage(arrive);
    field = createField($(".field"), text, stage.look);
  } catch (error) {
    console.warn("The background could not start:", error);
  }
  if (!field) {
    root.classList.remove("pinned");
    $(".prompt").hidden = true;
    $("#pulse").hidden = true;
    return;
  }
  stage.pinned = !calm.matches;
  field.recolor();
  field.resize();
  setPlaying(!calm.matches);
  search();

  let waiting;
  let was = "";
  const settle = () => {
    stage.measure();
    clearTimeout(waiting);
    waiting = setTimeout(() => {
      const now = `${root.clientWidth} ${innerHeight}`;
      if (now === was) return;
      was = now;
      drawMarks();
      word.resize();
      stage.measure();
      field.resize();
    }, 150);
  };
  new ResizeObserver(settle).observe(document.body);
  addEventListener("resize", settle);
  addEventListener("scroll", field.draw, { passive: true });
  addEventListener("pointermove", (event) => { if (event.pointerType === "mouse") field.point(event.clientX, event.clientY); }, { passive: true });
  $("#pulse").addEventListener("click", () => setPlaying(!field.playing));
  calm.addEventListener("change", () => {
    stage.pinned = !calm.matches;
    setPlaying(!calm.matches);
  });
}

// ---- Bar ----

const tabs = [...document.querySelectorAll(".tabs a")];
function follow() {
  root.classList.toggle("scrolled", scrollY > 24);
  const line = innerHeight * 0.4;
  let current = null;
  for (const tab of tabs) if ($(tab.hash).getBoundingClientRect().top < line) current = tab;
  for (const tab of tabs) {
    if (tab === current && !tab.hasAttribute("aria-current")) {
      tab.setAttribute("aria-current", "true");
      const bar = tab.parentElement;
      if (bar.scrollWidth > bar.clientWidth) bar.scrollTo({ left: tab.offsetLeft - bar.clientWidth / 2 });
    } else if (tab !== current) tab.removeAttribute("aria-current");
  }
}
addEventListener("scroll", follow, { passive: true });
follow();

setTheme(root.dataset.theme);
startField();
inject();
