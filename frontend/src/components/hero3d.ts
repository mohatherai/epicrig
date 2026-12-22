// The hero object: an original laptop and a floating graphics chip, drawn with plain WebGL (no library).
// Loaded lazily by hero.ts. mountHero3d returns false when WebGL cannot be used, and the still image stays.

type Vec3 = [number, number, number];
type Mat = Float32Array;

const ACCENT: Vec3 = [0.776, 0.957, 0.196];
const BODY: Vec3 = [0.19, 0.23, 0.2];
const DARK: Vec3 = [0.06, 0.08, 0.07];
const KEY: Vec3 = [0.1, 0.125, 0.11];
const METAL: Vec3 = [0.34, 0.39, 0.35];
const FRAME_MS = 32;                              // about 30 frames a second: enough, and kind to weak laptops

const VERTEX = `
attribute vec3 p, n, c; attribute vec2 m;
uniform mat4 proj, model;
varying vec3 vn, vc, vw; varying vec2 vm;
void main() {
  vec4 w = model * vec4(p, 1.0);
  vw = w.xyz; vn = mat3(model) * n; vc = c; vm = m;
  gl_Position = proj * w;
}`;

// Metal and plastic: one soft light from above, one from the side, the screen's own light, and a simple
// studio reflection (bright band above, dark below). vm.x = how much a surface glows, vm.y = how glossy it is.
const FRAGMENT = `
precision mediump float;
uniform vec3 accent, glowAt; uniform float power, floorPart;
varying vec3 vn, vc, vw; varying vec2 vm;
void main() {
  if (floorPart > 0.5) {
    float d = length(vc.xy);
    float light = smoothstep(1.0, 0.0, d);
    float shade = smoothstep(0.62, 0.1, d);
    gl_FragColor = vec4(accent * light * light * 0.2 * power, max(shade * 0.55, light * 0.08));
    return;
  }
  vec3 n = normalize(vn), view = normalize(-vw);
  vec3 sun = normalize(vec3(-0.45, 0.85, 0.55)), side = normalize(vec3(0.9, 0.25, 0.2));
  float gloss = vm.y, shine = mix(12.0, 90.0, gloss);
  vec3 toGlow = glowAt - vw;
  float near = max(dot(n, normalize(toGlow)), 0.0) / (1.0 + dot(toGlow, toGlow) * 0.32);
  float fresnel = pow(1.0 - max(dot(n, view), 0.0), 4.0);
  vec3 bounce = reflect(-view, n);
  float studio = smoothstep(0.1, 0.9, bounce.y) * 0.55 + smoothstep(0.75, 0.95, bounce.x) * 0.35;
  float spark = pow(max(dot(n, normalize(sun + view)), 0.0), shine) + 0.5 * pow(max(dot(n, normalize(side + view)), 0.0), shine);
  vec3 lit = vc * (0.34 + 0.8 * max(dot(n, sun), 0.0) + 0.22 * max(dot(n, side), 0.0));
  lit += vec3(0.9, 1.0, 0.92) * (spark * mix(0.12, 0.6, gloss) + studio * mix(0.03, 0.2, gloss));
  lit += accent * (near * 0.6 * power + fresnel * (0.18 + 0.3 * gloss));
  gl_FragColor = vec4(mix(lit, vc * mix(0.35, 1.0, power), vm.x), 1.0);
}`;

const STRIDE = 11;                                // numbers per corner: position, normal, colour, glow, gloss
const MATTE = 0.15, SATIN = 0.55, POLISHED = 0.95;

/** A box with rounded-looking edges: each corner has three points, one per face, and the lighting blends between them. */
function box(out: number[], [x, y, z]: Vec3, size: Vec3, colour: Vec3, glow = 0, gloss = SATIN, bevel = 0.02): void {
  const half = size.map((v) => v / 2) as Vec3, b = Math.min(bevel, ...half.map((v) => v * 0.45));
  const point = (axis: number, s: Vec3): void => {
    const at = [0, 1, 2].map((i) => [x, y, z][i]! + s[i]! * (half[i]! - (i === axis ? 0 : b)));
    out.push(...at, ...[0, 1, 2].map((i) => (i === axis ? s[i]! : 0)), ...colour, glow, gloss);
  };
  const quad = (corners: [number, Vec3][]): void => [0, 1, 2, 0, 2, 3].forEach((i) => point(...corners[i]!));
  const sign = (values: [number, number][]): Vec3 => { const s: Vec3 = [1, 1, 1]; values.forEach(([i, v]) => { s[i] = v; }); return s; };
  for (let k = 0; k < 3; k++) {
    const i = (k + 1) % 3, j = (k + 2) % 3;
    for (const a of [-1, 1]) {
      quad([[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([p, q]) => [k, sign([[k, a], [i, p!], [j, q!]])]));          // face
      for (const c of [-1, 1]) {                                                                                 // edge along k
        quad([[i, sign([[i, a], [j, c], [k, -1]])], [i, sign([[i, a], [j, c], [k, 1]])],
          [j, sign([[i, a], [j, c], [k, 1]])], [j, sign([[i, a], [j, c], [k, -1]])]]);
      }
    }
  }
  for (const s of [[-1, -1, -1], [-1, -1, 1], [-1, 1, -1], [-1, 1, 1], [1, -1, -1], [1, -1, 1], [1, 1, -1], [1, 1, 1]] as Vec3[]) {
    [0, 1, 2].forEach((axis) => point(axis, s));
  }
}

function laptopBase(): number[] {
  const v: number[] = [];
  box(v, [0, 0, 0], [3.2, 0.14, 2.1], BODY, 0, SATIN, 0.05);
  box(v, [0, 0.072, -0.28], [2.94, 0.012, 1.12], DARK, 0, MATTE, 0.005);
  for (let row = 0; row < 5; row++) {
    for (let col = 0; col < 13; col++) {
      if (row === 4 && col > 3 && col < 9) continue;                 // room for the space bar
      box(v, [-1.32 + col * 0.22, 0.092, -0.7 + row * 0.21], [0.185, 0.045, 0.17], KEY, 0, MATTE, 0.015);
    }
  }
  box(v, [0, 0.092, 0.14], [1.06, 0.045, 0.17], KEY, 0, MATTE, 0.015);
  box(v, [0, 0.074, 0.66], [1.05, 0.012, 0.58], METAL, 0, POLISHED, 0.005);   // trackpad
  box(v, [0, 0.0, 1.052], [2.6, 0.022, 0.012], ACCENT, 1);                    // light strip on the front edge
  for (const x of [-1.0, 1.0]) box(v, [x, 0.05, -1.05], [0.42, 0.1, 0.12], METAL, 0, POLISHED, 0.04);
  for (const x of [-1.62, 1.62]) for (let i = 0; i < 3; i++) box(v, [x > 0 ? 1.6 : -1.6, 0, -0.5 + i * 0.24], [0.012, 0.045, 0.15], DARK, 0, MATTE, 0.004);
  return v;
}

// the lid is modelled standing up, with the hinge at its own origin
function laptopLid(): number[] {
  const v: number[] = [];
  box(v, [0, 1.05, -0.03], [3.2, 2.1, 0.08], BODY, 0, SATIN, 0.035);
  box(v, [0, 1.06, 0.012], [3.06, 1.96, 0.012], DARK, 0, POLISHED, 0.005);
  box(v, [0, 1.07, 0.02], [2.9, 1.78, 0.006], [0.035, 0.05, 0.042], 1);
  box(v, [0, 2.0, 0.02], [0.05, 0.02, 0.006], METAL, 1);                      // camera
  for (let i = 0; i < ROWS.length; i++) {                                     // labels and empty tracks
    box(v, [-1.2, rowY(i), 0.028], [0.24, 0.07, 0.004], METAL, 1);
    box(v, [0.18, rowY(i), 0.027], [2.24, 0.12, 0.003], [0.09, 0.115, 0.1], 1);
  }
  box(v, [THRESHOLD, 1.07, 0.05], [0.014, 1.6, 0.004], [0.95, 0.96, 0.92], 1);   // the 30 FPS line
  return v;
}

// What the screen shows: a range bar per game, [low, middle, high] from 0 to 1. A picture, not data.
const ROWS: Vec3[] = [[0.5, 0.68, 0.95], [0.38, 0.52, 0.78], [0.29, 0.44, 0.66], [0.16, 0.33, 0.55], [0.07, 0.2, 0.42]];
const TRACK = 2.24, LEFT = -0.94, THRESHOLD = LEFT + 0.27 * TRACK;
const rowY = (i: number): number => 1.72 - i * 0.325;

const unit = (colour: Vec3): number[] => { const v: number[] = []; box(v, [0, 0, 0], [1, 1, 1], colour, 1); return v; };

function chip(): number[] {
  const v: number[] = [];
  box(v, [0, 0, 0], [1.0, 0.1, 1.0], BODY, 0, MATTE, 0.03);
  box(v, [0, 0.07, 0], [0.62, 0.05, 0.62], METAL, 0, POLISHED, 0.025);        // metal frame
  box(v, [0, 0.11, 0], [0.46, 0.05, 0.46], ACCENT, 0.8, POLISHED, 0.02);
  box(v, [0, 0.14, 0], [0.24, 0.012, 0.24], DARK, 0, POLISHED, 0.005);
  for (let i = 0; i < 7; i++) {
    const at = -0.39 + i * 0.13;
    for (const side of [-0.56, 0.56]) {
      box(v, [at, 0, side], [0.06, 0.03, 0.12], METAL, 0, POLISHED, 0.01);
      box(v, [side, 0, at], [0.12, 0.03, 0.06], METAL, 0, POLISHED, 0.01);
    }
    box(v, [at, 0.056, -0.4], [0.025, 0.01, 0.1], ACCENT, 1);                 // traces
    box(v, [at, 0.056, 0.4], [0.025, 0.01, 0.1], ACCENT, 1);
  }
  for (const x of [-0.4, 0.4]) for (const z of [-0.18, 0, 0.18]) box(v, [x, 0.07, z], [0.07, 0.05, 0.1], METAL, 0, SATIN, 0.012);
  return v;
}

/** The pool of light and shadow under the laptop; its "colour" carries the distance from the centre. */
function floorPatch(): number[] {
  const v: number[] = [];
  for (const [x, z] of [[-1, -1], [1, -1], [1, 1], [-1, -1], [1, 1], [-1, 1]] as const) v.push(x * 2.75, -0.1, z * 2.3, 0, 1, 0, x, z, 0, 0, 0);
  return v;
}

// ---- matrices (column major, as WebGL expects) ----
const identity = (): Mat => new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
function multiply(a: Mat, b: Mat): Mat {
  const r = new Float32Array(16);
  for (let c = 0; c < 4; c++) {
    for (let row = 0; row < 4; row++) {
      for (let k = 0; k < 4; k++) r[c * 4 + row]! += a[k * 4 + row]! * b[c * 4 + k]!;
    }
  }
  return r;
}
function move(x: number, y: number, z: number): Mat { const m = identity(); m[12] = x; m[13] = y; m[14] = z; return m; }
function turnX(a: number): Mat { const m = identity(), c = Math.cos(a), s = Math.sin(a); m[5] = c; m[6] = s; m[9] = -s; m[10] = c; return m; }
function turnY(a: number): Mat { const m = identity(), c = Math.cos(a), s = Math.sin(a); m[0] = c; m[2] = -s; m[8] = s; m[10] = c; return m; }
function scale(x: number, y: number, z: number): Mat { const m = identity(); m[0] = x; m[5] = y; m[10] = z; return m; }
function perspective(fov: number, aspect: number): Mat {
  const f = 1 / Math.tan(fov / 2), near = 0.1, far = 50;
  return new Float32Array([f / aspect, 0, 0, 0, 0, f, 0, 0, 0, 0, (far + near) / (near - far), -1,
    0, 0, (2 * far * near) / (near - far), 0]);
}

function program(gl: WebGLRenderingContext): WebGLProgram | null {
  const p = gl.createProgram();
  if (!p) return null;
  for (const [type, source] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, FRAGMENT]] as const) {
    const shader = gl.createShader(type);
    if (!shader) return null;
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    gl.attachShader(p, shader);
  }
  gl.linkProgram(p);
  return gl.getProgramParameter(p, gl.LINK_STATUS) ? p : null;
}

// ---- the story: one pose per step, blended by how far the page is scrolled ----
//             spin  tilt  lid    near  chip x  y     z     bars  power
const POSES = [[-0.5, 0.36, -0.24, 1.0, 1.05, 0.95, 0.9, 1, 1],        // hero
  [-0.85, 0.42, -0.1, 0.94, 0.1, 0.75, 2.1, 0.06, 0.55],               // 1. pick your parts: the chip comes forward
  [-0.1, 0.16, -0.2, 1.12, 1.4, 1.5, -1.0, 1, 1],                     // 2. the ranges fill the screen
  [0.42, 0.24, -0.26, 1.06, -1.25, 1.35, -1.2, 1, 1.25]] as const;       // 3. the verdict
const smooth = (x: number): number => { const v = Math.min(1, Math.max(0, x)); return v * v * (3 - 2 * v); };

function pose(progress: number): number[] {
  const from = Math.min(POSES.length - 2, Math.floor(progress)), k = smooth(progress - from);
  return POSES[from]!.map((v, i) => v + (POSES[from + 1]![i]! - v) * k);
}

/** view: where the canvas goes. stage: the layer that also holds the glow; it gets the light's position. */
export function mountHero3d(view: HTMLElement, stage: HTMLElement): boolean {
  const canvas = document.createElement("canvas");
  const gl = canvas.getContext("webgl", { alpha: true, antialias: true, powerPreference: "low-power" });
  const prog = gl && program(gl);
  if (!gl || !prog) return false;
  view.append(canvas);
  gl.useProgram(prog);
  gl.enable(gl.DEPTH_TEST);
  gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);

  const uniform = (name: string) => gl.getUniformLocation(prog, name);
  const at = { proj: uniform("proj"), model: uniform("model"), accent: uniform("accent"), glow: uniform("glowAt"),
    power: uniform("power"), floor: uniform("floorPart") };
  gl.uniform3fv(at.accent, ACCENT);
  const attributes = (["p", "n", "c", "m"] as const).map((name) => gl.getAttribLocation(prog, name));

  const mesh = (data: number[]) => {
    const buffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.STATIC_DRAW);
    return { buffer, count: data.length / STRIDE };
  };
  const parts = { base: mesh(laptopBase()), lid: mesh(laptopLid()), chip: mesh(chip()), floor: mesh(floorPatch()),
    bar: mesh(unit(ACCENT)), mark: mesh(unit(DARK)) };

  const draw = (part: ReturnType<typeof mesh>, model: Mat): void => {
    gl.bindBuffer(gl.ARRAY_BUFFER, part.buffer);
    [[3, 0], [3, 12], [3, 24], [2, 36]].forEach(([size, offset], i) => {
      gl.enableVertexAttribArray(attributes[i]!);
      gl.vertexAttribPointer(attributes[i]!, size!, gl.FLOAT, false, STRIDE * 4, offset!);
    });
    gl.uniformMatrix4fv(at.model, false, model);
    gl.drawArrays(gl.TRIANGLES, 0, part.count);
  };

  const steps = Array.from(document.querySelectorAll("[data-step]"));
  /** 0 in the hero, then 1, 2, 3 as each step reaches the middle of the window. */
  const story = (): number => steps.reduce((sum, step) =>
    sum + Math.min(1, Math.max(0, 1.6 - step.getBoundingClientRect().top / (window.innerHeight * 0.6))), 0);

  let aspect = 1, progress = 0;
  const pointer = { x: 0, y: 0 }, eased = { x: 0, y: 0 };
  let visible = true, frame = 0, last = 0, slow = 0, born = 0;

  function render(time: number): void {
    const t = time / 1000;
    born ||= time;
    const entrance = (time - born) / 1000;
    eased.x += (pointer.x - eased.x) * 0.08;
    eased.y += (pointer.y - eased.y) * 0.08;
    progress += (story() - progress) * 0.14;
    const side = document.documentElement.dir === "rtl" ? -1 : 1;
    const [spin, tilt, lidTurn, near, cx, cy, cz, bars, power] = pose(progress) as [number, number, number, number, number, number, number, number, number];

    // far enough away that the whole object fits, whatever the shape of the stage
    const distance = Math.max(6.7, 6.9 / Math.max(aspect, 0.4)) / near;
    const camera = multiply(move(0, -0.25, -distance), turnX(tilt + eased.y * 0.12));
    const body = multiply(camera, multiply(move(0, -0.55, 0), turnY(side * spin + eased.x * 0.42 + Math.sin(t * 0.35) * 0.05)));
    const lid = multiply(body, multiply(move(0, 0.08, -1.05), turnX(lidTurn)));
    const floating = multiply(camera, multiply(move(side * cx + eased.x * 0.35, cy + Math.sin(t * 1.1) * 0.08, cz), multiply(turnX(0.75), turnY(t * 0.4))));
    const screen = multiply(lid, move(0, 1.0, 0.45));

    gl!.viewport(0, 0, canvas.width, canvas.height);
    gl!.clear(gl!.COLOR_BUFFER_BIT | gl!.DEPTH_BUFFER_BIT);
    gl!.uniformMatrix4fv(at.proj, false, perspective(0.62, aspect));
    gl!.uniform3f(at.glow, screen[12]!, screen[13]!, screen[14]!);
    gl!.uniform1f(at.power, power);

    gl!.enable(gl!.BLEND);
    gl!.depthMask(false);
    gl!.uniform1f(at.floor, 1);
    draw(parts.floor, body);
    gl!.uniform1f(at.floor, 0);
    gl!.depthMask(true);
    gl!.disable(gl!.BLEND);

    draw(parts.base, body);
    draw(parts.lid, lid);
    ROWS.forEach(([low, mid, high], i) => {       // the bars grow from their low end, one after another
      const grow = smooth((entrance - 0.4 - i * 0.12) / 0.9) * bars;
      const breathe = 1 + Math.sin(t * 0.9 + i) * 0.03;
      const width = Math.max(0.012, (high - low) * TRACK * grow * breathe), start = LEFT + low * TRACK;
      draw(parts.bar, multiply(lid, multiply(move(start + width / 2, rowY(i), 0.036), scale(width, 0.12, 0.012))));
      if (grow > 0.6) draw(parts.mark, multiply(lid, multiply(move(LEFT + mid * TRACK, rowY(i), 0.046), scale(0.022, 0.12, 0.006))));
    });
    draw(parts.chip, floating);

    // the page's glow follows the screen of the laptop; the layers behind move less than the object
    const depth = -screen[14]!;
    const f = 1 / Math.tan(0.31);
    const nx = (screen[12]! * f) / aspect / depth, ny = (screen[13]! * f) / depth;
    const inner = view.getBoundingClientRect(), outer = stage.getBoundingClientRect();
    const set = (name: string, value: string): void => stage.style.setProperty(name, value);
    set("--gx", `${(inner.left - outer.left + ((nx + 1) / 2) * inner.width).toFixed(1)}px`);
    set("--gy", `${(inner.top - outer.top + ((1 - ny) / 2) * inner.height).toFixed(1)}px`);
    set("--power", power.toFixed(2));
    set("--shift-x", `${(-eased.x * 24).toFixed(1)}px`);
    set("--shift-y", `${(-eased.y * 16 - progress * 18).toFixed(1)}px`);
  }

  function loop(time: number): void {
    frame = 0;
    if (!visible || document.hidden) return;
    if (time - last >= FRAME_MS) {
      // a machine that cannot keep up gets one still picture instead of a stutter
      slow = last && time - last > 90 ? slow + 1 : Math.max(0, slow - 1);
      last = time;
      render(time);
      if (slow > 20) { born = -1e6; render(time); return; }
    }
    frame = requestAnimationFrame(loop);
  }
  const start = (): void => { if (!frame && visible && !document.hidden && slow <= 20) { last = 0; frame = requestAnimationFrame(loop); } };

  new ResizeObserver(() => {
    const ratio = Math.min(window.devicePixelRatio || 1, 1.5);
    canvas.width = Math.round(view.clientWidth * ratio);
    canvas.height = Math.round(view.clientHeight * ratio);
    aspect = view.clientWidth / Math.max(1, view.clientHeight);
    render(performance.now());
  }).observe(view);
  new IntersectionObserver(([entry]) => { visible = Boolean(entry?.isIntersecting); start(); }).observe(stage);
  document.addEventListener("visibilitychange", start);
  window.addEventListener("pointermove", (event) => {
    pointer.x = event.clientX / window.innerWidth - 0.5;
    pointer.y = event.clientY / window.innerHeight - 0.5;
  }, { passive: true });
  canvas.addEventListener("webglcontextlost", () => { visible = false; view.classList.remove("is-live"); canvas.remove(); });

  view.classList.add("is-live");
  start();
  return true;
}
