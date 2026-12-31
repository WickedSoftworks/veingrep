// The background: vg's source as a grid of characters, lit by a heart and its
// vessels. One pass works out how bright each character is, a second draws them.

import { growVeins } from "./veins.js";

const BEATS = 12;
const PULSE_SPEED = 900; // pixels a second

const FULL_SCREEN = `#version 300 es
void main() { gl_Position = vec4(vec2[3](vec2(-1), vec2(3, -1), vec2(-1, 3))[gl_VertexID], 0, 1); }`;

const LIGHT = `#version 300 es
precision highp float;
uniform sampler2D veins;
uniform vec2 cell, pointer;
uniform vec3 heart;   // x, y, size in page pixels
uniform float firstRow, time, sway;
uniform float beats[${BEATS}];
out vec4 result;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3. - 2. * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1)), f.x), f.y);
}

// Two thumps, the second softer.
float thump(float t) { return exp(-pow((t - .07) / .06, 2.)) + .55 * exp(-pow((t - .33) / .08, 2.)); }

float tube(vec3 p, vec3 a, vec3 b, float r) {
  vec3 pa = p - a, ba = b - a;
  return length(pa - ba * clamp(dot(pa, ba) / dot(ba, ba), 0., 1.)) - r;
}
float cone(vec3 p, vec3 a, vec3 b, float r1, float r2) {
  vec3 pa = p - a, ba = b - a;
  float h = clamp(dot(pa, ba) / dot(ba, ba), 0., 1.);
  return length(pa - ba * h) - mix(r1, r2, h);
}
float join(float a, float b, float k) {
  float h = max(k - abs(a - b), 0.) / k;
  return min(a, b) - h * h * k * .25;
}

float squeeze;
// Distance to the heart, and whether the blood in that part is spent (1) or fresh (0).
vec2 shape(vec3 p) {
  float s = squeeze * .07;
  float body = join(cone(p, vec3(-.04, .1, 0), vec3(.16, -.44, .04), .66 - s, .49 - s),
                    cone(p, vec3(.16, -.44, .04), vec3(.36, -.94, .1), .49 - s, .15 - s * .4), .1);
  body = join(body, cone(p, vec3(-.32, .06, .16), vec3(.08, -.62, .2), .5 - s, .24 - s), .22);
  body = join(body, length(p - vec3(.42, .46, -.16)) - .28 + s * .5, .16);
  float fresh = tube(p, vec3(-.04, .4, 0), vec3(-.1, .92, 0), .17);
  fresh = join(fresh, tube(p, vec3(-.1, .92, 0), vec3(.1, 1.14, -.1), .16), .08);
  fresh = join(fresh, tube(p, vec3(.1, 1.14, -.1), vec3(.36, 1.02, -.26), .15), .08);
  fresh = min(fresh, tube(p, vec3(-.03, 1.1, -.05), vec3(-.05, 1.55, -.05), .055));
  fresh = min(fresh, tube(p, vec3(.12, 1.15, -.1), vec3(.17, 1.6, -.1), .055));
  fresh = min(fresh, tube(p, vec3(.27, 1.1, -.18), vec3(.4, 1.5, -.18), .055));
  float coronary = tube(p, vec3(-.02, .42, .56), vec3(.12, .05, .72), .04);
  coronary = min(coronary, tube(p, vec3(.12, .05, .72), vec3(.24, -.5, .5), .036));
  coronary = min(coronary, tube(p, vec3(.12, .05, .72), vec3(.5, -.2, .46), .03));
  coronary = min(coronary, tube(p, vec3(-.5, .2, .56), vec3(-.3, -.36, .66), .034));
  fresh = min(join(body, fresh, .1), coronary);
  float spent = tube(p, vec3(.1, .4, .34), vec3(.24, .8, .2), .15);
  spent = join(spent, tube(p, vec3(.24, .8, .2), vec3(.78, .94, 0), .1), .1);
  spent = join(spent, tube(p, vec3(.2, .76, .2), vec3(-.6, .72, -.3), .09), .06);
  spent = min(spent, tube(p, vec3(-.46, .5, 0), vec3(-.42, 1.26, -.06), .115));
  spent = min(spent, tube(p, vec3(-.5, .1, -.1), vec3(-.46, -.52, -.2), .1));
  spent = join(spent, length(p - vec3(-.52, .4, .06)) - .3 + s * .5, .12);
  return fresh < spent ? vec2(join(fresh, spent, .05), 0) : vec2(join(fresh, spent, .05), 1);
}

vec3 slope(vec3 p) {
  vec2 e = vec2(.012, -.012);
  return normalize(e.xyy * shape(p + e.xyy).x + e.yyx * shape(p + e.yyx).x + e.yxy * shape(p + e.yxy).x + e.xxx * shape(p + e.xxx).x);
}

void main() {
  vec2 at = vec2(gl_FragCoord.x, firstRow + gl_FragCoord.y) * cell;
  ivec2 spot = ivec2(at / cell);
  vec4 vein = all(lessThan(spot, textureSize(veins, 0))) ? texelFetch(veins, spot, 0) : vec4(0, 0, 0, 1);

  float glow = 0., late = 0.;
  for (int i = 0; i < ${BEATS}; i++) {
    float age = time - beats[i];
    if (age < 0.) continue;
    float gap = (vein.y - age * ${PULSE_SPEED}.) / 90.;
    glow += exp(-gap * gap) * exp(-vein.y / 9000.);
    // The vein answers later, on the way back up.
    late += exp(-pow((vein.y - 5200. + (age - 1.) * ${PULSE_SPEED}.) / 110., 2.));
  }
  float strong = vein.x * mix(.44 + .95 * glow, .42 + .6 * late + .25 * glow, vein.z);
  float patches = smoothstep(.42, .85, noise(at * .0042 + vec2(time * .03, 0)) * .65 + noise(at * .013 - vec2(0, time * .04)) * .35);
  float light = max(strong, .05 + patches * .13);
  float kind = mix(0., vein.z, smoothstep(.12, .3, strong));
  light += .22 * exp(-dot(at - pointer, at - pointer) / 9000.);
  light *= vein.w;
  float solid = step(.3, vein.x * vein.w);

  vec3 ray = vec3((at - heart.xy) / heart.z, 0) * vec3(1, -1, 1);
  if (dot(ray.xy, ray.xy) < 3.2) {
    squeeze = 0.;
    for (int i = 0; i < ${BEATS}; i++) if (time >= beats[i]) squeeze = max(squeeze, thump(time - beats[i]));
    float c = cos(sway), s = sin(sway);
    mat3 turn = mat3(c, 0, s, 0, 1, 0, -s, 0, c);
    vec3 p = turn * vec3(ray.xy * (1. - squeeze * .015), 2.);
    vec3 dir = turn * vec3(0, 0, -1);
    float gone = 0.;
    vec2 hit;
    for (int i = 0; i < 44; i++) {
      hit = shape(p + dir * gone);
      if (hit.x < .006 || gone > 4.) break;
      gone += hit.x * .92;
    }
    if (hit.x < .02) {
      vec3 n = slope(p + dir * gone);
      vec3 eye = -dir;
      float key = max(dot(n, turn * normalize(vec3(-.55, .75, .6))), 0.);
      float edge = pow(1. - max(dot(n, eye), 0.), 2.4);
      float shine = pow(max(dot(reflect(dir, n), turn * normalize(vec3(-.4, .7, .7))), 0.), 14.);
      light = .2 + key * .62 + edge * .3 + shine * .7 + squeeze * .18;
      kind = hit.y;
      solid = 1.;
    } else {
      light *= smoothstep(0., .16, hit.x) * .6 + .4;
    }
  }
  result = vec4(light / 1.6, kind, solid, 1);
}`;

const DRAW = `#version 300 es
precision highp float;
uniform sampler2D light, letters, words;
uniform vec2 cellPixels, atlasGrid;
uniform float height, scrollPixels, firstRow, cols, length, denseLength, wave;
uniform vec2 waveFrom;
uniform vec3 paper, faint, artery, vein, hot;
out vec4 color;
void main() {
  vec2 page = vec2(gl_FragCoord.x, height - gl_FragCoord.y + scrollPixels);
  vec2 spot = floor(page / cellPixels);
  ivec2 inside = ivec2(page - spot * cellPixels);
  vec4 lit = texelFetch(light, ivec2(spot.x, spot.y - firstRow), 0);
  float bright = lit.r * 1.6;
  int index = int(mod(spot.y * cols + spot.x, length));
  int across = textureSize(words, 0).x;
  vec2 word = texelFetch(words, ivec2(index % across, index / across), 0).rg * 255.;
  // The heart and the vessels use only letters and digits, so they look solid.
  int packed = int(mod(spot.y * cols + spot.x, denseLength));
  if (lit.b > .5 && word.g < .5) word.r = texelFetch(words, ivec2(packed % across, packed / across), 0).b * 255.;

  float away = distance(page, waveFrom);
  float found = step(.5, word.g) * step(away, wave);
  float front = found * exp(-(wave - away) / (cellPixels.x * 22.));
  float quiet = smoothstep(.0, .09, bright);
  bright = max(bright, found * (.5 + front * .8) * quiet);

  int letter = int(word.r) - 33;
  if (letter < 0) { color = vec4(paper, 1); return; }
  float bold = step(.55, bright);
  vec2 tile = vec2(mod(float(letter), atlasGrid.x), floor(float(letter) / atlasGrid.x) + bold * atlasGrid.y);
  float ink = texelFetch(letters, ivec2(tile * cellPixels) + inside, 0).r;

  vec3 blood = mix(artery, vein, lit.g * (1. - found));
  vec3 tone = mix(faint, blood, smoothstep(.1, .34, bright));
  tone = mix(tone, hot, smoothstep(.85, 1.5, bright) * .85);
  color = vec4(mix(paper, tone, ink * clamp(bright * 1.5, 0., 1.)), 1);
}`;

function program(gl, fragment) {
  const made = gl.createProgram();
  for (const [kind, source] of [[gl.VERTEX_SHADER, FULL_SCREEN], [gl.FRAGMENT_SHADER, fragment]]) {
    const shader = gl.createShader(kind);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    gl.attachShader(made, shader);
  }
  gl.linkProgram(made);
  if (!gl.getProgramParameter(made, gl.LINK_STATUS)) {
    throw new Error(gl.getProgramInfoLog(made) || gl.getAttachedShaders(made).map((s) => gl.getShaderInfoLog(s)).join("\n"));
  }
  const places = {};
  const count = gl.getProgramParameter(made, gl.ACTIVE_UNIFORMS);
  for (let i = 0; i < count; i++) {
    const { name } = gl.getActiveUniform(made, i);
    places[name.replace("[0]", "")] = gl.getUniformLocation(made, name);
  }
  return { made, places };
}

/** Any CSS color, as three numbers from 0 to 1. */
function toRgb(name) {
  const probe = document.createElement("i");
  probe.style.cssText = `position:absolute;color:var(${name})`;
  document.body.append(probe);
  const { color } = getComputedStyle(probe);
  probe.remove();
  const context = Object.assign(document.createElement("canvas"), { width: 1, height: 1 }).getContext("2d");
  context.fillStyle = color;
  context.fillRect(0, 0, 1, 1);
  return [...context.getImageData(0, 0, 1, 1).data].slice(0, 3).map((v) => v / 255);
}

/** Returns null where WebGL 2 is missing; the page works without it. */
export function createField(canvas, text, measure) {
  const gl = canvas.getContext("webgl2", { alpha: false, antialias: false, powerPreference: "low-power" });
  if (!gl) return null;

  const lightPass = program(gl, LIGHT);
  const drawPass = program(gl, DRAW);
  gl.bindVertexArray(gl.createVertexArray());

  function texture(unit) {
    const made = gl.createTexture();
    gl.activeTexture(gl.TEXTURE0 + unit);
    gl.bindTexture(gl.TEXTURE_2D, made);
    for (const [key, value] of [[gl.TEXTURE_MIN_FILTER, gl.NEAREST], [gl.TEXTURE_MAG_FILTER, gl.NEAREST], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) {
      gl.texParameteri(gl.TEXTURE_2D, key, value);
    }
    return made;
  }
  const [VEINS, LIGHT_MAP, LETTERS, WORDS] = [0, 1, 2, 3];
  texture(VEINS);
  const lightMap = texture(LIGHT_MAP);
  texture(LETTERS);
  texture(WORDS);
  const target = gl.createFramebuffer();
  gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);

  const across = 1024;
  const words = new Uint8Array(across * Math.ceil(text.length / across) * 4);
  for (let i = 0; i < text.length; i++) words[i * 4] = text.charCodeAt(i);
  const dense = text.replace(/[^A-Za-z0-9]/g, "");
  for (let i = 0; i < dense.length; i++) words[i * 4 + 2] = dense.charCodeAt(i);

  let cellW, cellH, ratio, cols, viewRows, grid, layout, colors;
  let pointer = [-1e4, -1e4];
  let wave = { from: [0, 0], start: -1e9 };
  let beats = new Float32Array(BEATS).fill(-1e6);
  let lastBeat = -1e9;
  let time = 0;
  let playing = false;
  let frame = 0;
  let before = 0;

  function sendWords() {
    gl.activeTexture(gl.TEXTURE0 + WORDS);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, across, words.length / across / 4, 0, gl.RGBA, gl.UNSIGNED_BYTE, words);
  }

  function drawLetters() {
    const sheet = document.createElement("canvas");
    const [wide, tall] = [16, 6];
    sheet.width = cellW * wide;
    sheet.height = cellH * tall * 2;
    const context = sheet.getContext("2d", { willReadFrequently: true });
    const family = getComputedStyle(document.documentElement).getPropertyValue("--mono");
    context.fillStyle = "#fff";
    context.textAlign = "center";
    context.textBaseline = "alphabetic";
    for (const [bold, weight] of [[0, 400], [1, 700]]) {
      context.font = `${weight} condensed 100px ${family}`;
      const size = Math.min((cellW / context.measureText("0").width) * 104, cellH * 0.88);
      context.font = `${weight} condensed ${size}px ${family}`;
      for (let i = 0; i < 94; i++) {
        const [x, y] = [(i % wide) * cellW, (Math.floor(i / wide) + bold * tall) * cellH];
        context.save();
        context.beginPath();
        context.rect(x, y, cellW, cellH);
        context.clip();
        context.fillText(String.fromCharCode(33 + i), x + cellW / 2, y + cellH * 0.76);
        context.restore();
      }
    }
    const { data } = context.getImageData(0, 0, sheet.width, sheet.height);
    const ink = new Uint8Array(data.length / 4);
    for (let i = 0; i < ink.length; i++) ink[i] = data[i * 4 + 3];
    gl.activeTexture(gl.TEXTURE0 + LETTERS);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, sheet.width, sheet.height, 0, gl.RED, gl.UNSIGNED_BYTE, ink);
    return [wide, tall];
  }

  let atlas;
  function resize() {
    ratio = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(canvas.clientWidth * ratio);
    canvas.height = Math.round(canvas.clientHeight * ratio);
    // Smaller characters need a sharper screen to stay readable.
    const [wide, tall] = ratio < 1.5 ? [7, 12] : [6, 10];
    cellW = Math.round(wide * ratio);
    cellH = Math.round(tall * ratio);
    atlas = drawLetters();
    cols = Math.ceil(canvas.width / cellW) + 1;
    viewRows = Math.ceil(canvas.height / cellH) + 2;
    gl.activeTexture(gl.TEXTURE0 + LIGHT_MAP);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, cols, viewRows, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
    gl.bindFramebuffer(gl.FRAMEBUFFER, target);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, lightMap, 0);
    layout = measure();
    grid = growVeins({ ...layout, cellW: cellW / ratio, cellH: cellH / ratio });
    gl.activeTexture(gl.TEXTURE0 + VEINS);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA32F, grid.cols, grid.rows, 0, gl.RGBA, gl.FLOAT, grid.grid);
    draw();
  }

  function recolor() {
    colors = Object.fromEntries(["paper", "faint", "artery", "vein", "hot"].map((name) => [name, toRgb(`--field-${name}`)]));
    draw();
  }

  function draw() {
    if (!grid || !colors) return;
    const scroll = Math.round(window.scrollY * ratio);
    const firstRow = Math.floor(scroll / cellH);
    const { made: light, places: l } = lightPass;
    gl.bindFramebuffer(gl.FRAMEBUFFER, target);
    gl.viewport(0, 0, cols, viewRows);
    gl.useProgram(light);
    gl.uniform1i(l.veins, VEINS);
    gl.uniform2f(l.cell, cellW / ratio, cellH / ratio);
    gl.uniform2f(l.pointer, pointer[0], pointer[1] + window.scrollY);
    gl.uniform3f(l.heart, layout.heart.x, layout.heart.y, layout.heart.size);
    gl.uniform1f(l.firstRow, firstRow);
    gl.uniform1f(l.time, time);
    gl.uniform1f(l.sway, Math.sin(time * 0.5) * 0.22 + (pointer[0] > 0 ? (pointer[0] / layout.width - 0.5) * 0.5 : 0));
    gl.uniform1fv(l.beats, beats);
    gl.drawArrays(gl.TRIANGLES, 0, 3);

    const { made: draw, places: d } = drawPass;
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.useProgram(draw);
    gl.uniform1i(d.light, LIGHT_MAP);
    gl.uniform1i(d.letters, LETTERS);
    gl.uniform1i(d.words, WORDS);
    gl.uniform2f(d.cellPixels, cellW, cellH);
    gl.uniform2f(d.atlasGrid, ...atlas);
    gl.uniform1f(d.height, canvas.height);
    gl.uniform1f(d.scrollPixels, scroll);
    gl.uniform1f(d.firstRow, firstRow);
    gl.uniform1f(d.cols, cols);
    gl.uniform1f(d.length, text.length);
    gl.uniform1f(d.denseLength, dense.length);
    gl.uniform1f(d.wave, playing ? (time - wave.start) * 1500 * ratio : 1e9);
    gl.uniform2f(d.waveFrom, wave.from[0] * ratio, wave.from[1] * ratio);
    for (const [name, value] of Object.entries(colors)) gl.uniform3fv(d[name], value);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }

  function beat() {
    beats.copyWithin(1, 0);
    beats[0] = time;
    lastBeat = time;
  }

  function tick(now) {
    frame = playing ? requestAnimationFrame(tick) : 0;
    time += Math.min(0.05, (now - before) / 1000);
    before = now;
    if (time - lastBeat > 1.25) beat();
    draw();
  }

  sendWords();
  return {
    resize,
    recolor,
    draw: () => { if (!playing) draw(); },
    get playing() { return playing; },
    set playing(value) {
      if (playing === value) return;
      playing = value;
      cancelAnimationFrame(frame);
      before = performance.now();
      if (playing) frame = requestAnimationFrame(tick);
      else draw();
    },
    point(x, y) { pointer = [x, y]; },
    /** Mark the characters in `ranges` (start, end, start, end...), spreading from a point on the page. */
    mark(ranges, from) {
      for (let i = 1; i < words.length; i += 4) words[i] = 0;
      for (let i = 0; i < ranges.length; i += 2) {
        for (let at = ranges[i]; at < ranges[i + 1]; at++) words[at * 4 + 1] = 255;
      }
      sendWords();
      wave = { from, start: time };
      if (playing) beat();
      else draw();
    },
  };
}
