// device.js of a film made of letters: a world whose every surface is written. Layers of letters (one instanced quad each) and solid meshes
// that hide what is behind them, drawn on the graphics chip into one canvas inside the stage.
//
//   const world = letterWorld({ font, weight, glow });           in build(): stage.append(world.canvas)
//   world.letters({ data, glsl })    data: { name: [numbers per letter, Float32Array] }, each one an `in` of the shader;
//                                    glsl: `Letter place() { … }` says where each letter is at this moment
//   world.solid({ data, index, glsl })   glsl: `vec3 spot() { … }` and `vec3 paint(vec3 at, vec3 normal) { … }`
//   world.draw({ eye, pitch, yaw, roll, fov, focus, aperture, values: { … } })   in apply(t)
//
// A Letter: p centre, r right, u up (unit vectors), size of the em in metres, ch from world.ch("a"), col linear light, a.
// y is up. Looking straight down (pitch -90°) x runs right and z runs down the page, so text laid out in x and z reads.
// Everything is a function of the values passed to draw(): no state from one frame to the next.
const GLYPH_CELL = 128, GLYPH_EM = 92, GLYPH_ROW = 16;
const GLSL_HEAD = `#version 300 es
precision highp float; precision highp int;
uniform mat4 VP; uniform vec3 eye, camR, camU, camF; uniform vec2 res; uniform float lens, focus, aperture;
const float PI = 3.14159265;
float hash(float n) { return fract(sin(n * 12.9898 + 4.1414) * 43758.5453); }
vec3 hash3(float n) { return vec3(hash(n), hash(n + 17.3), hash(n + 41.7)); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float noise2(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(hash2(i), hash2(i + vec2(1, 0)), f.x), mix(hash2(i + vec2(0, 1)), hash2(i + vec2(1, 1)), f.x), f.y); }
mat2 turn(float a) { float c = cos(a), s = sin(a); return mat2(c, s, -s, c); }
`;

function letterWorld({ font = "monospace", weight = 700, glow = 0.55, sharp = 2 } = {}) {
  const canvas = Object.assign(document.createElement("canvas"), { width: FILM.W * sharp, height: FILM.H * sharp });
  canvas.dataset.behind = ""; // the lowest layer of the stage: inpage/studio.js takes it straight from the graphics chip
  canvas.style.cssText = `position:absolute;left:0;top:0;width:${FILM.W}px;height:${FILM.H}px`;
  const gl = canvas.getContext("webgl2", { alpha: false, antialias: false, depth: false, preserveDrawingBuffer: true, powerPreference: "high-performance" });
  if (!gl || !gl.getExtension("EXT_color_buffer_float")) throw new Error("a film of letters needs WebGL 2 with float targets");
  const layers = [], W = canvas.width, H = canvas.height;

  // Every printable character once, white on black, with room around it for blur.
  const sheet = Object.assign(document.createElement("canvas"), { width: GLYPH_CELL * GLYPH_ROW, height: GLYPH_CELL * 6 }), g = sheet.getContext("2d", { willReadFrequently: true });
  g.fillStyle = "#000"; g.fillRect(0, 0, sheet.width, sheet.height);
  g.fillStyle = "#fff"; g.textAlign = "center"; g.textBaseline = "alphabetic"; g.font = `${weight} ${GLYPH_EM}px ${font}`;
  const ch = (c) => { if (c === "·") return 95; const n = c.charCodeAt(0) - 32; return n >= 0 && n < 95 ? n : 31; };
  for (let i = 0; i < 96; i++) g.fillText(i === 95 ? "·" : String.fromCharCode(32 + i), (i % GLYPH_ROW + 0.5) * GLYPH_CELL, (Math.floor(i / GLYPH_ROW) + 0.5) * GLYPH_CELL + GLYPH_EM * 0.34);
  const atlas = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, atlas);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, gl.RED, gl.UNSIGNED_BYTE, sheet);
  gl.generateMipmap(gl.TEXTURE_2D);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAX_LEVEL, 5);
  const aniso = gl.getExtension("EXT_texture_filter_anisotropic");
  if (aniso) gl.texParameterf(gl.TEXTURE_2D, aniso.TEXTURE_MAX_ANISOTROPY_EXT, 8);

  const compile = (vs, fs, name) => {
    const p = gl.createProgram();
    for (const [type, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
      const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) {
        const log = gl.getShaderInfoLog(s), at = Number(log.match(/ERROR: \d+:(\d+)/)?.[1] || 1);
        throw new Error(`${name}: ${log.split("\n")[0]}\n${src.split("\n").slice(Math.max(0, at - 2), at + 1).join("\n")}`);
      }
      gl.attachShader(p, s);
    }
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(`${name}: ${gl.getProgramInfoLog(p)}`);
    const at = {};
    for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) { const u = gl.getActiveUniform(p, i), n = u.name.replace("[0]", ""); at[n] = { place: gl.getUniformLocation(p, u.name), type: u.type, size: u.size }; }
    return { p, at };
  };
  const inputs = (data) => Object.entries(data).map(([n, [k]]) => `in ${["", "float", "vec2", "vec3", "vec4"][k]} ${n};`).join("\n");
  const vertexArray = ({ p }, data, each) => {
    const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
    let count = 0;
    for (const [name, [k, values]] of Object.entries(data)) {
      count = values.length / k;
      const at = gl.getAttribLocation(p, name);
      if (at < 0) continue; // the shader does not use it
      gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, values, gl.STATIC_DRAW);
      gl.enableVertexAttribArray(at); gl.vertexAttribPointer(at, k, gl.FLOAT, false, 0, 0); gl.vertexAttribDivisor(at, each);
    }
    return { vao, count };
  };

  function letters({ name = "letters", data, glsl, uniforms = "" }) {
    const program = compile(`${GLSL_HEAD}${uniforms}
${inputs(data)}
struct Letter { vec3 p, r, u; float size, ch; vec3 col; float a; };
out vec2 uv; out vec3 ink; flat out float soft;
${glsl}
void main() {
  Letter l = place();
  vec2 c = vec2(gl_VertexID & 1, gl_VertexID >> 1) - .5;
  float d = dot(l.p - eye, camF), em = l.size * lens / max(d, .01);                    // the em in pixels
  float coc = aperture * lens * abs(1. / max(d, .05) - 1. / focus), grow = 1. + coc / max(em, 1.) * 1.3;
  soft = clamp(log2(max(1., (grow - 1.) * ${GLYPH_EM}. * .42)), 0., 3.6);
  gl_Position = l.a <= 0. || d < .05 ? vec4(2, 2, 2, 1) : VP * vec4(l.p + (l.r * c.x + l.u * c.y) * l.size * grow * ${(GLYPH_CELL / GLYPH_EM).toFixed(4)}, 1.);
  float n = floor(l.ch + .5);
  uv = (vec2(mod(n, ${GLYPH_ROW}.), floor(n / ${GLYPH_ROW}.)) + vec2(c.x + .5, .5 - c.y)) / vec2(${GLYPH_ROW}., 6.);
  ink = l.col * l.a / (grow * grow);
}`, `#version 300 es
precision highp float;
uniform sampler2D atlas; in vec2 uv; in vec3 ink; flat in float soft; out vec4 color;
void main() { float a = soft > 0. ? textureLod(atlas, uv, max(soft, textureQueryLodSafe(uv))).r : texture(atlas, uv).r; color = vec4(ink * a, 1.); }`
      .replace("void main", "float textureQueryLodSafe(vec2 p) { vec2 s = vec2(textureSize(atlas, 0)), x = dFdx(p) * s, y = dFdy(p) * s; return .5 * log2(max(dot(x, x), dot(y, y)) + 1e-9); }\nvoid main"), name);
    layers.push({ kind: "letters", name, program, ...vertexArray(program, data, 1) });
  }

  function solid({ name = "solid", data, index, glsl, uniforms = "" }) {
    const [spot, paint] = [glsl.spot, glsl.paint];
    const program = compile(`${GLSL_HEAD}${uniforms}
${inputs(data)}
out vec3 at; out vec3 tone;
${spot}
void main() { tone = vec3(0); at = spot(); gl_Position = VP * vec4(at, 1.); }`, `${GLSL_HEAD}${uniforms}
in vec3 at; in vec3 tone; out vec4 color;
${paint}
void main() { vec3 n = normalize(cross(dFdx(at), dFdy(at))); if (dot(n, eye - at) < 0.) n = -n; color = vec4(paint(at, n), 1.); }`, name);
    const v = vertexArray(program, data, 0);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, index, gl.STATIC_DRAW);
    layers.push({ kind: "solid", name, program, vao: v.vao, count: index.length });
  }

  const textures = {};
  // A picture the shaders can read, by the name of their sampler: from a canvas, one channel.
  function texture(name, source) {
    const t = textures[name] = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, gl.RED, gl.UNSIGNED_BYTE, source);
    for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  }

  // Light is added up in half floats, then developed: glow, a film curve, gamma.
  const scene = gl.createTexture(), levels = Math.floor(Math.log2(Math.max(W, H))) + 1;
  gl.bindTexture(gl.TEXTURE_2D, scene); gl.texStorage2D(gl.TEXTURE_2D, levels, gl.RGBA16F, W, H);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  const deep = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, deep); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT32F, W, H);
  const target = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, target);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, scene, 0); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, deep);
  const empty = gl.createVertexArray(), FULL = `#version 300 es
out vec2 uv; void main() { vec2 p = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2.; uv = p; gl_Position = vec4(p * 2. - 1., .99999, 1); }`;
  let backdrop = null;
  // glsl: `vec3 sky(vec3 dir) { … }`, what is seen where nothing stands.
  function sky(glsl, uniforms = "") {
    backdrop = compile(FULL, `${GLSL_HEAD}${uniforms}
in vec2 uv; out vec4 color;
${glsl}
void main() { vec2 q = (uv * 2. - 1.) * res * .5 / lens; color = vec4(sky(normalize(camF + camR * q.x + camU * q.y)), 1.); }`, "sky");
  }
  const develop = compile(FULL, `#version 300 es
precision highp float;
uniform sampler2D scene; uniform vec2 res; uniform float glow, exposure; in vec2 uv; out vec4 color;
vec3 spill() {
  vec3 s = vec3(0); float w = 0.;
  for (int l = 2; l < 8; l++) for (int k = 0; k < 8; k++) { float a = float(k) * .7854 + float(l) * .6, r = exp2(float(l)) * (k % 2 == 0 ? .6 : 1.35), g = 1. / float(l); s += min(textureLod(scene, uv + vec2(cos(a), sin(a)) * r / res, float(l)).rgb, 6.) * g; w += g; }
  return s / w;
}
void main() {
  vec3 c = textureLod(scene, uv, 0.).rgb + spill() * glow;
  c *= exposure; c = c * (2.51 * c + .03) / (c * (2.43 * c + .59) + .14);
  color = vec4(pow(clamp(c, 0., 1.), vec3(1. / 2.2)), 1.);
}`, "develop");

  const sub3 = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], dot3 = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  function put(program, all) {
    let unit = 1;
    for (const [n, u] of Object.entries(program.at)) {
      if (u.type === gl.SAMPLER_2D) {
        const t = n === "atlas" ? atlas : n === "scene" ? scene : textures[n];
        gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, t); gl.uniform1i(u.place, unit++); continue;
      }
      const v = all[n];
      if (v === undefined) throw new Error(`draw() got no value for ${n}`);
      if (u.type === gl.FLOAT) u.size > 1 ? gl.uniform1fv(u.place, v) : gl.uniform1f(u.place, v);
      else if (u.type === gl.FLOAT_MAT4) gl.uniformMatrix4fv(u.place, false, v);
      else gl[`uniform${{ [gl.FLOAT_VEC2]: 2, [gl.FLOAT_VEC3]: 3, [gl.FLOAT_VEC4]: 4 }[u.type]}fv`](u.place, v.flat ? v.flat() : v);
    }
  }

  function draw({ eye, pitch = 0, yaw = 0, roll = 0, fov = 50, focus = 10, aperture = 0, exposure = 1, near = 0.05, far = 900, values = {} }) {
    const [p, y, z] = [pitch, yaw, roll].map((v) => (v * Math.PI) / 180), c = Math.cos, s = Math.sin;
    const F = [s(y) * c(p), s(p), -c(y) * c(p)], R0 = [c(y), 0, s(y)], U0 = sub3(R0, F);
    const R = R0.map((v, i) => v * c(z) + U0[i] * s(z)), U = U0.map((v, i) => v * c(z) - R0[i] * s(z));
    const f = 1 / Math.tan((fov * Math.PI) / 360), a = W / H, A = -(far + near) / (far - near), D = (-2 * far * near) / (far - near);
    const view = [R, U, F.map((v) => -v)], VP = new Float32Array(16);
    for (let col = 0; col < 4; col++) {
      const v = view.map((r) => (col < 3 ? r[col] : -dot3(r, eye)));
      VP.set([(f / a) * v[0], f * v[1], A * v[2] + (col === 3 ? D : 0), -v[2]], col * 4);
    }
    const all = { VP, eye, camR: R, camU: U, camF: F, res: [W, H], lens: (f * H) / 2, focus, aperture, exposure, glow, ...values };
    gl.bindFramebuffer(gl.FRAMEBUFFER, target); gl.viewport(0, 0, W, H);
    gl.depthMask(true); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST);
    if (backdrop) { gl.useProgram(backdrop.p); put(backdrop, all); gl.bindVertexArray(empty); gl.drawArrays(gl.TRIANGLES, 0, 3); }
    gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL);
    for (const pass of ["solid", "letters"]) {
      if (pass === "letters") { gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.depthMask(false); }
      for (const l of layers) if (l.kind === pass && !(l.name in (values.hide || {}))) {
        gl.useProgram(l.program.p); put(l.program, all); gl.bindVertexArray(l.vao);
        if (pass === "solid") gl.drawElements(gl.TRIANGLES, l.count, gl.UNSIGNED_INT, 0); else gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, l.count);
      }
    }
    gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST); gl.depthMask(true);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, scene); gl.generateMipmap(gl.TEXTURE_2D);
    gl.useProgram(develop.p); put(develop, all); gl.bindVertexArray(empty); gl.drawArrays(gl.TRIANGLES, 0, 3);
    // A lost context draws black without a word: say it, and the render starts Chrome again from the last key frame.
    if (gl.isContextLost()) throw new Error("graphics context lost");
  }
  return { canvas, gl, ch, letters, solid, texture, sky, draw };
}

// ---- words ----
const KEYWORDS = new Set("const let var function return if else for of in while new true false null import export default from class struct in out uniform void float vec2 vec3 vec4 mat2 mat4 def None True False async await throw typeof".split(" "));
// Source text as lines of [character, kind]: 0 plain, 1 keyword, 2 string, 3 number, 4 comment, 5 sign, 6 blank (shown as a dot).
function inked(source, wide = 1e9) {
  const lines = [];
  for (const raw of source.split("\n")) {
    const line = [];
    for (const m of raw.replace(/\t/g, "  ").matchAll(/(\/\/.*|#(?![0-9a-fA-F]{3}).*)|("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|`[^`]*`?)|(\d[\d.]*)|([A-Za-z_$][\w$]*)|(\s+)|(.)/g)) {
      const kind = m[1] ? 4 : m[2] ? 2 : m[3] ? 3 : m[4] ? (KEYWORDS.has(m[4]) ? 1 : 0) : m[5] ? 6 : 5;
      for (const c of m[0]) line.push([c === " " ? "·" : c, c === " " ? 6 : kind]);
    }
    if (!line.length) { lines.push([]); continue; }
    for (let i = 0; i < line.length; i += wide) lines.push(line.slice(i, i + wide));
  }
  return lines;
}

// ---- shapes ----
// A smooth curve through points [x, y] that never overshoots.
function curve(points) {
  const n = points.length, h = [], d = [], m = [];
  for (let i = 0; i < n - 1; i++) { h[i] = points[i + 1][0] - points[i][0]; d[i] = (points[i + 1][1] - points[i][1]) / h[i]; }
  m[0] = d[0]; m[n - 1] = d[n - 2];
  for (let i = 1; i < n - 1; i++) { const a = 2 * h[i] + h[i - 1], b = h[i] + 2 * h[i - 1]; m[i] = d[i - 1] * d[i] <= 0 ? 0 : (a + b) / (a / d[i - 1] + b / d[i]); }
  return (x) => {
    if (x <= points[0][0]) return points[0][1];
    if (x >= points[n - 1][0]) return points[n - 1][1];
    let i = 0; while (x > points[i + 1][0]) i++;
    const t = (x - points[i][0]) / h[i], u = 1 - t;
    return points[i][1] * (1 + 2 * t) * u * u + m[i] * h[i] * t * u * u + points[i + 1][1] * t * t * (3 - 2 * t) - m[i + 1] * h[i] * t * t * u;
  };
}
// The triangles of a surface sampled on a grid of rows × cols points.
function gridIndex(rows, cols, base = 0) {
  const out = [];
  for (let r = 0; r + 1 < rows; r++) for (let c = 0; c + 1 < cols; c++) { const a = base + r * cols + c; out.push(a, a + 1, a + cols, a + 1, a + cols + 1, a + cols); }
  return out;
}
