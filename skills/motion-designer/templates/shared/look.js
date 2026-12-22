// The finish: one WebGL pass over the whole picture. A film turns it on by defining post(t) in scenes.js, which
// returns any of the values below; everything is a function of t, like the rest of the film.
const LOOK = {
  exposure: 0, contrast: 0, saturation: 0, warmth: 0, lift: 0, // grade: 0 leaves the picture alone, useful range -0.3 to 0.3
  bloom: 0, bloomFrom: 0.72, halation: 0,                      // light spilling from bright areas; halation spills red
  vignette: 0, grain: 0, fringe: 0,                            // corners, film grain, colour split toward the edges
  zoom: 0, cx: 0.5, cy: 0.5,                                   // streaks out of a point
  blurX: 0, blurY: 0,                                          // directional blur, in fractions of the frame
  ripple: 0, rippleP: 0,                                       // a ring of refraction that travels outward, P from 0 to 1
  warp: 0, seed: 1, split: 0, slices: 0,                       // liquid distortion; colour split; torn horizontal bands
  flash: 0, black: 0, scale: 1, dx: 0, dy: 0,                  // white flash, fade to black, a reframe with mirrored edges
};

// Distortion that hides a cut: call it in post(t) with the time of the cut. It peaks exactly on the cut.
function warpCut(t, at, kind = "zoom", dur = 0.5) {
  const d = (t - at) / (dur / 2);
  if (Math.abs(d) >= 1) return {};
  const p = E.smooth(1 - Math.abs(d)), side = d < 0 ? 1 : -1;
  return {
    zoom: () => ({ zoom: 0.42 * p, scale: 1 + (d < 0 ? 0.5 : 0.22) * p, fringe: 0.012 * p }),
    whip: () => ({ blurX: 0.3 * p, dx: side * 0.34 * p }),
    whipUp: () => ({ blurY: 0.3 * p, dy: side * 0.34 * p }),
    warp: () => ({ warp: 0.13 * p, fringe: 0.01 * p, seed: Math.round(at * 97), scale: 1 + 0.1 * p }),
    ripple: () => ({ ripple: 0.09 * p, rippleP: clamp((t - at) / dur + 0.5), fringe: 0.006 * p }),
    flash: () => ({ flash: 0.85 * p * p, exposure: 0.3 * p, bloom: 0.6 * p }),
    glitch: () => ({ slices: 0.09 * p, split: 0.018 * p, seed: stepOf(t, 24) }),
    dip: () => ({ black: p }),
  }[kind]();
}
// Adds up looks: base values plus any number of moments.
const blend = (...looks) => {
  const out = {};
  for (const l of looks) for (const [k, v] of Object.entries(l)) out[k] = k in out && !["seed", "cx", "cy", "rippleP", "bloomFrom", "scale"].includes(k) ? out[k] + v : k === "scale" ? (out.scale ?? 1) * v : v;
  return out;
};

const LOOK_FRAGMENT = `#version 300 es
precision highp float;
uniform sampler2D tex; uniform vec2 res; uniform float frame;
uniform float ${Object.keys(LOOK).join(", ")};
in vec2 uv; out vec4 color;
float h(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float n(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
vec2 fold(vec2 p) { return 1. - abs(mod(p, 2.) - 1.); }
vec3 lin(vec3 c) { return pow(max(c, 0.), vec3(2.2)); }
vec3 at(vec2 p, float lod) { return lin(textureLod(tex, fold(p), lod).rgb); }
vec3 split3(vec2 p, vec2 off) { return off == vec2(0) ? at(p, 0.) : vec3(at(p + off, 0.).r, at(p, 0.).g, at(p - off, 0.).b); }
vec3 glow(vec2 p, float from) {
  vec3 s = vec3(0); float w = 0.;
  for (int l = 2; l < 7; l++) for (int k = 0; k < 9; k++) {
    float a = float(k) * .698 + float(l), r = exp2(float(l)) * (k == 0 ? 0. : 1.1), g = 1. / float(l);
    vec3 c = at(p + vec2(cos(a), sin(a)) * r / res, float(l));
    s += c * smoothstep(from - .12, from + .12, pow(max(c.r, max(c.g, c.b)), .4545)) * g; w += g;
  }
  return s / w;
}
void main() {
  vec2 p = (uv - .5) / scale + .5 + vec2(dx, dy), c = p - vec2(cx, cy), asp = vec2(res.x / res.y, 1.);
  if (slices > 0.) { float b = floor(uv.y * 22. + h(vec2(seed, 3.)) * 9.); p.x += (h(vec2(b, seed)) - .5) * 2. * slices * step(.45, h(vec2(b, seed + 7.))); }
  if (warp > 0.) p += (vec2(n(uv * 3.5 + seed), n(uv * 3.5 + seed + 41.)) - .5) * 2. * warp;
  if (ripple > 0.) { float d = length((uv - vec2(cx, cy)) * asp), e = (d - rippleP * 1.3) * 7.; p += normalize(c + 1e-5) * sin(e * 3.1416) * exp(-e * e * .5) * ripple; }
  vec2 off = (uv - .5) * dot(uv - .5, uv - .5) * 4. * fringe + vec2(split, 0.);
  vec3 col;
  if (zoom > 0. || blurX != 0. || blurY != 0.) {
    float j = h(gl_FragCoord.xy + frame); col = vec3(0); float w = 0.;
    for (int i = 0; i < 28; i++) { float k = (float(i) + j) / 28. - .5, g = 1. - abs(k); col += split3(p - c * zoom * (k + .5) + vec2(blurX, blurY) * k, off) * g; w += g; }
    col /= w;
  } else col = split3(p, off);
  if (bloom > 0. || halation > 0.) { vec3 g = glow(p, bloomFrom); col += g * bloom + g.r * vec3(1., .22, .08) * halation; }
  col *= exp2(exposure * 2.);
  col += flash;
  vec3 s = pow(max(col, 0.), vec3(.4545));
  s = mix(s, s * vec3(1. + warmth * .5, 1. + warmth * .08, 1. - warmth * .5), step(.0001, abs(warmth)));
  s = mix(vec3(dot(s, vec3(.2126, .7152, .0722))), s, 1. + saturation);
  s = mix(s, s * s * (3. - 2. * clamp(s, 0., 1.)), contrast) + lift * (1. - s);
  vec2 v = (uv - .5) * mix(asp, vec2(1.), .5); s *= 1. - vignette * smoothstep(.16, .72, dot(v, v) * 1.5);
  float l = dot(s, vec3(.333)), g = (n(gl_FragCoord.xy * .62 + frame * 17.3) + n(gl_FragCoord.yx * .91 + frame * 5.7) - 1.) * 1.35;
  s += g * grain * (1. - .65 * l) + (h(gl_FragCoord.xy + 91.) - .5) / 255.;
  color = vec4(s * (1. - black), 1.);
}`;

function lookPass(W, H) {
  const canvas = Object.assign(document.createElement("canvas"), { width: W, height: H });
  const gl = canvas.getContext("webgl2", { alpha: false, preserveDrawingBuffer: true, powerPreference: "high-performance" });
  if (!gl) return null;
  const shader = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error("look.js: " + gl.getShaderInfoLog(s)); return s; };
  const program = gl.createProgram();
  gl.attachShader(program, shader(gl.VERTEX_SHADER, "#version 300 es\nout vec2 uv; void main() { vec2 p = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2.; uv = p; gl_Position = vec4(p * 2. - 1., 0, 1); }"));
  gl.attachShader(program, shader(gl.FRAGMENT_SHADER, LOOK_FRAGMENT));
  gl.linkProgram(program);
  gl.useProgram(program);
  const place = {};
  for (const k of [...Object.keys(LOOK), "res", "frame"]) place[k] = gl.getUniformLocation(program, k);
  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
  gl.viewport(0, 0, W, H);
  return {
    canvas,
    draw(source, t, u = {}) {
      for (const k of Object.keys(u)) if (!(k in LOOK)) throw new Error(`post(t) returned ${k}, which look.js does not know: ${Object.keys(LOOK).join(", ")}`);
      const v = { ...LOOK, ...u };
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, source);
      if (v.bloom > 0 || v.halation > 0) gl.generateMipmap(gl.TEXTURE_2D);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, v.bloom > 0 || v.halation > 0 ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
      for (const k of Object.keys(LOOK)) gl.uniform1f(place[k], v[k]);
      gl.uniform2f(place.res, W, H);
      gl.uniform1f(place.frame, Math.floor(((Math.round(t * FILM.FPS) % FILM.frames) / FILM.FPS) * 24 + 1e-6) % 997); // grain changes 24 times a second, as on film
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      return canvas;
    },
  };
}
