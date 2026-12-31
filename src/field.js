// The background: vg's source as a grid of characters, lit by a heart and its
// vessels. The first pass draws the vessels and the second adds the heart, both
// at one pixel per character. The third turns that light into characters.

import { growVeins, POINT } from "./veins.js";

const BEATS = 12;
const QUIET = 12;
const CAMERA = "8."; // heart units from the middle of the heart

const FULL_SCREEN = `#version 300 es
void main() { gl_Position = vec4(vec2[3](vec2(-1), vec2(3, -1), vec2(-1, 3))[gl_VertexID], 0, 1); }`;

const VESSEL_POINTS = `#version 300 es
precision highp float;
layout(location = 0) in vec3 place;
layout(location = 1) in vec3 about; // radius, distance from the heart, kind
uniform mat3 turn;
uniform vec3 heart;
uniform vec2 cell, grid;
uniform float top, time, beats[${BEATS}];
flat out float radius, strength, shine, depth;
flat out float kind;
void main() {
  vec3 v = place * turn;
  float near = ${CAMERA} / (${CAMERA} - v.z);
  vec2 at = heart.xy + vec2(v.x, -v.y) * near * heart.z;
  radius = max(about.x * heart.z * near, 1.2);
  strength = (.3 + .62 * min(1., radius / 9.)) * clamp(.78 + v.z * .15, .22, 1.1);
  kind = about.z;
  float glow = 0., late = 0.;
  for (int i = 0; i < ${BEATS}; i++) {
    float age = time - beats[i];
    if (age < 0.) continue;
    glow += exp(-pow((about.y - age * 4.5) / .45, 2.));
    // The veins answer later, on the way back.
    late += exp(-pow((about.y - 9. + (age - .4) * 4.5) / .55, 2.));
  }
  shine = mix(.4 + 1. * glow, .38 + .65 * late + .25 * glow, kind);
  depth = v.z / 16. + .5;
  gl_PointSize = 2. * (radius + 11.) / cell.x;
  gl_Position = v.z > 5.6 ? vec4(2, 2, 2, 1) : vec4((at - vec2(0, top)) / cell / grid * 2. - 1., 0, 1);
}`;

const VESSELS = `#version 300 es
precision highp float;
uniform vec2 cell;
flat in float radius, strength, shine, depth, kind;
out vec4 result;
void main() {
  float away = length((gl_PointCoord - .5) * 2. * (radius + 11.) / cell.x * cell);
  if (away > radius + 11.) discard;
  float value = strength * (away < radius ? 1. - .4 * pow(away / radius, 2.) : .6 * pow(1. - (away - radius) / 11., 2.));
  // The strongest vessel at each character wins.
  gl_FragDepth = 1. - value * .7;
  result = vec4(value * shine / 1.6, kind, depth, value);
}`;

const LIGHT = `#version 300 es
precision highp float;
uniform sampler2D vessels;
uniform vec2 cell, pointer;
uniform vec3 heart; // x, y, size in pixels on the screen
uniform mat3 turn;  // from the viewer's directions to the heart's
uniform float top, drift, time;
uniform float beats[${BEATS}];
uniform vec4 quiet[${QUIET}];
uniform float quietness[${QUIET}];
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
  vec2 at = gl_FragCoord.xy * cell + vec2(0, top);
  vec2 page = at + vec2(0, drift);
  vec4 vessel = texelFetch(vessels, ivec2(gl_FragCoord.xy), 0);
  float strong = vessel.r * 1.6;
  float patches = smoothstep(.42, .85, noise(page * .0042 + vec2(time * .03, 0)) * .65 + noise(page * .013 - vec2(0, time * .04)) * .35);
  float light = max(strong, .05 + patches * .13);
  float kind = mix(0., vessel.g, smoothstep(.12, .3, strong));
  light += .22 * exp(-dot(at - pointer, at - pointer) / 9000.);
  float solid = step(.3, vessel.a);

  vec2 ray = (at - heart.xy) / heart.z * vec2(1, -1);
  if (dot(ray, ray) < 4.4) {
    squeeze = 0.;
    for (int i = 0; i < ${BEATS}; i++) if (time >= beats[i]) squeeze = max(squeeze, thump(time - beats[i]));
    vec3 eye = vec3(0, 0, ${CAMERA});
    vec3 look = normalize(vec3(ray * (1. - squeeze * .015), 0) - eye);
    vec3 from = turn * eye, dir = turn * look;
    float gone = ${CAMERA} - 2.2;
    vec2 hit;
    for (int i = 0; i < 48; i++) {
      hit = shape(from + dir * gone);
      if (hit.x < .006 || gone > ${CAMERA} + 2.4) break;
      gone += hit.x * .92;
    }
    if (hit.x < .02) {
      float ahead = (vessel.b - .5) * 16. - (eye + look * gone).z;
      if (vessel.a < .3 || ahead < .2) {
        vec3 n = slope(from + dir * gone);
        float key = max(dot(n, turn * normalize(vec3(-.55, .75, .6))), 0.);
        float edge = pow(1. - max(dot(n, -dir), 0.), 2.4);
        float shine = pow(max(dot(reflect(dir, n), turn * normalize(vec3(-.4, .7, .7))), 0.), 14.);
        light = .2 + key * .62 + edge * .3 + shine * .7 + squeeze * .18;
        kind = hit.y;
        solid = 1.;
      }
    } else {
      light *= smoothstep(0., .16, hit.x) * .6 + .4;
    }
  }

  // Fade everything that sits under text.
  float loud = 1.;
  for (int i = 0; i < ${QUIET}; i++) {
    float away = length(max(max(quiet[i].xy - at, at - quiet[i].zw), 0.));
    loud = min(loud, 1. - quietness[i] * (1. - pow(min(1., away / 46.), 1.5)));
  }
  light *= loud;
  solid *= step(.5, loud);
  result = vec4(light / 1.6, kind, solid, 1);
}`;

const DRAW = `#version 300 es
precision highp float;
uniform sampler2D light, letters, words;
uniform vec2 cellPixels, atlasGrid;
uniform float height, driftPixels, firstRow, cols, length, denseLength, wave;
uniform vec2 waveFrom;
uniform vec3 paper, faint, artery, vein, hot;
out vec4 color;
void main() {
  vec2 screen = vec2(gl_FragCoord.x, height - gl_FragCoord.y);
  vec2 page = screen + vec2(0, driftPixels);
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

  float away = distance(screen, waveFrom);
  float found = step(.5, word.g) * step(away, wave);
  float front = found * exp(-(wave - away) / (cellPixels.x * 22.));
  bright = max(bright, found * (.5 + front * .8) * smoothstep(0., .09, bright));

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

function program(gl, fragment, vertex = FULL_SCREEN) {
  const made = gl.createProgram();
  for (const [kind, source] of [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]]) {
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

/** The viewer's directions in the heart's space, after going around it by `yaw` and up by `pitch`. */
function turning(yaw, pitch) {
  const [c, s, u, v] = [Math.cos(yaw), Math.sin(yaw), Math.cos(pitch), Math.sin(pitch)];
  return [c, 0, s, s * v, u, -c * v, -s * u, v, c * u];
}

/**
 * `look(time)` says what to show, in pixels on the screen: `heart` (x, y, size),
 * `yaw`, `pitch`, `drift` (how far the text has moved up), and the areas under
 * text, `quiet` (left, top, right, bottom) with a `quietness` for each.
 *
 * Returns null where WebGL 2 is missing; the page works without it.
 */
export function createField(canvas, text, look) {
  const gl = canvas.getContext("webgl2", { alpha: false, antialias: false, powerPreference: "low-power" });
  if (!gl) return null;

  const vesselPass = program(gl, VESSELS, VESSEL_POINTS);
  const lightPass = program(gl, LIGHT);
  const drawPass = program(gl, DRAW);

  const vessels = growVeins();
  gl.bindVertexArray(gl.createVertexArray());
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, vessels, gl.STATIC_DRAW);
  for (const place of [0, 1]) {
    gl.enableVertexAttribArray(place);
    gl.vertexAttribPointer(place, 3, gl.FLOAT, false, POINT * 4, place * 12);
  }

  function texture(unit) {
    const made = gl.createTexture();
    gl.activeTexture(gl.TEXTURE0 + unit);
    gl.bindTexture(gl.TEXTURE_2D, made);
    for (const [key, value] of [[gl.TEXTURE_MIN_FILTER, gl.NEAREST], [gl.TEXTURE_MAG_FILTER, gl.NEAREST], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) {
      gl.texParameteri(gl.TEXTURE_2D, key, value);
    }
    return made;
  }
  const [VESSEL_MAP, LIGHT_MAP, LETTERS, WORDS] = [0, 1, 2, 3];
  const maps = [VESSEL_MAP, LIGHT_MAP].map((unit) => ({ unit, map: texture(unit), target: gl.createFramebuffer() }));
  const [vesselMap, lightMap] = maps;
  const depth = gl.createRenderbuffer();
  texture(LETTERS);
  texture(WORDS);
  gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);

  const across = 1024;
  const words = new Uint8Array(across * Math.ceil(text.length / across) * 4);
  for (let i = 0; i < text.length; i++) words[i * 4] = text.charCodeAt(i);
  const dense = text.replace(/[^A-Za-z0-9]/g, "");
  for (let i = 0; i < dense.length; i++) words[i * 4 + 2] = dense.charCodeAt(i);

  let cellW, cellH, ratio, cols, viewRows, colors;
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
    for (const { unit, map, target } of maps) {
      gl.activeTexture(gl.TEXTURE0 + unit);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, cols, viewRows, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
      gl.bindFramebuffer(gl.FRAMEBUFFER, target);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, map, 0);
    }
    gl.bindRenderbuffer(gl.RENDERBUFFER, depth);
    gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT16, cols, viewRows);
    gl.bindFramebuffer(gl.FRAMEBUFFER, vesselMap.target);
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, depth);
    draw();
  }

  function recolor() {
    colors = Object.fromEntries(["paper", "faint", "artery", "vein", "hot"].map((name) => [name, toRgb(`--field-${name}`)]));
    draw();
  }

  function draw() {
    if (!cols || !colors) return;
    const view = look(time);
    const drift = Math.round(view.drift * ratio);
    const firstRow = Math.floor(drift / cellH);
    const top = (firstRow * cellH - drift) / ratio;
    const sway = Math.sin(time * 0.5) * 0.16 + (pointer[0] > 0 ? (pointer[0] / canvas.clientWidth - 0.5) * 0.4 : 0);
    const turn = turning(view.yaw + sway, view.pitch);
    gl.viewport(0, 0, cols, viewRows);

    const { made: draws, places: v } = vesselPass;
    gl.bindFramebuffer(gl.FRAMEBUFFER, vesselMap.target);
    gl.enable(gl.DEPTH_TEST);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.useProgram(draws);
    gl.uniformMatrix3fv(v.turn, false, turn);
    gl.uniform3f(v.heart, view.heart.x, view.heart.y, view.heart.size);
    gl.uniform2f(v.cell, cellW / ratio, cellH / ratio);
    gl.uniform2f(v.grid, cols, viewRows);
    gl.uniform1f(v.top, top);
    gl.uniform1f(v.time, time);
    gl.uniform1fv(v.beats, beats);
    gl.drawArrays(gl.POINTS, 0, vessels.length / POINT);
    gl.disable(gl.DEPTH_TEST);

    const { made: light, places: l } = lightPass;
    gl.bindFramebuffer(gl.FRAMEBUFFER, lightMap.target);
    gl.useProgram(light);
    gl.uniform1i(l.vessels, VESSEL_MAP);
    gl.uniform2f(l.cell, cellW / ratio, cellH / ratio);
    gl.uniform2f(l.pointer, ...pointer);
    gl.uniform3f(l.heart, view.heart.x, view.heart.y, view.heart.size);
    gl.uniformMatrix3fv(l.turn, false, turn);
    gl.uniform1f(l.top, top);
    gl.uniform1f(l.drift, drift / ratio);
    gl.uniform1f(l.time, time);
    gl.uniform1fv(l.beats, beats);
    gl.uniform4fv(l.quiet, view.quiet);
    gl.uniform1fv(l.quietness, view.quietness);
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
    gl.uniform1f(d.driftPixels, drift);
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
    /** Mark the characters in `ranges` (start, end, start, end...), spreading from a point on the screen. */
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
