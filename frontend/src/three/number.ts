// The giant number: dark metal, a neon channel in the front, its mirror image on a wet floor. Loaded after the page is usable.
import { AmbientLight, BoxGeometry, Color, DirectionalLight, ExtrudeGeometry, Group, Mesh, MeshBasicMaterial, MeshStandardMaterial, NeutralToneMapping,
  Path, PerspectiveCamera, PMREMGenerator, PointLight, Scene, Shape, Vector2, WebGLRenderer } from "three";
import { DIGITS } from "./digits.js";

export interface NumberScene {
  set(value: number): void;
  /** 0 = steady; 1 = a tube about to fail, for answers with too little data. */
  shake(amount: number): void;
  point(x: number, y: number): void;
  scroll(progress: number): void;
  run(on: boolean): void;
  resize(): void;
  destroy(): void;
}
interface Hooks { canvas: HTMLCanvasElement; box: HTMLElement; onGlow(level: number): void; onSlow(): void; still?: boolean }

const ACCENT = "#FF3DA5", SLANT = 0.09, STEP = 6.9;

function shapeOf(digit: number): Shape {
  const [outline, ...holes] = DIGITS[digit]!.map((path) => path.map(([x, y]) => new Vector2(x - 3 + (y - 5) * SLANT, y - 5)));
  const shape = new Shape(outline);
  shape.holes.push(...holes.map((hole) => new Path(hole)));
  return shape;
}

/** A small studio of glowing panels; the metal mirrors it. */
function studio(renderer: WebGLRenderer) {
  const room = new Scene(), box = new BoxGeometry(1, 1, 1);
  room.background = new Color("#07030F");
  const panel = (color: string, power: number, at: [number, number, number], size: [number, number, number]): void => {
    const mesh = new Mesh(box, new MeshBasicMaterial({ color: new Color(color).multiplyScalar(power) }));
    mesh.position.set(...at); mesh.scale.set(...size); room.add(mesh);
  };
  panel("#EDE4FF", 9, [0, 9, 3], [11, 0.2, 3]);
  panel(ACCENT, 14, [-9, 1, 2], [0.2, 9, 2.2]);
  panel("#7A45FF", 12, [9, 0, 1], [0.2, 9, 3.5]);
  panel("#FFFFFF", 6, [4, 5, 9], [3, 0.5, 0.2]);
  panel("#5A2BC4", 3, [0, -7, 5], [14, 0.2, 5]);
  // behind the viewer: bands that slide over the flat front when the number turns
  panel("#6A3BD6", 2.2, [0, 3.2, 12], [22, 1.1, 0.2]);
  panel("#A884FF", 2.6, [-3, 1.3, 12], [14, 0.35, 0.2]);
  panel("#4A1E9E", 1.6, [2, -2.2, 12], [22, 1.6, 0.2]);
  const maker = new PMREMGenerator(renderer), map = maker.fromScene(room, 0.03).texture;
  maker.dispose();
  return map;
}

export function createNumber({ canvas, box, onGlow, onSlow, still = false }: Hooks): NumberScene {
  const renderer = new WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: "low-power", preserveDrawingBuffer: still });
  renderer.toneMapping = NeutralToneMapping;
  const scene = new Scene(), camera = new PerspectiveCamera(26, 1, 1, 120), rig = new Group(), real = new Group(), mirror = new Group();
  scene.environment = studio(renderer);
  const metal = new MeshStandardMaterial({ color: "#6D5A93", metalness: 1, roughness: 0.24, envMapIntensity: 1.25 });
  const neon = new MeshStandardMaterial({ color: "#1A0212", emissive: ACCENT, emissiveIntensity: 1, roughness: 0.6, envMapIntensity: 0.2, toneMapped: false });
  const glass = new MeshStandardMaterial({ color: "#4B3A78", metalness: 1, roughness: 0.2, envMapIntensity: 1.2 });
  const wetMetal = metal.clone(), wetNeon = neon.clone(), wetGlass = glass.clone();
  for (const wet of [wetMetal, wetNeon, wetGlass]) { wet.transparent = true; wet.opacity = 0.3; }
  wetNeon.emissiveIntensity = 0.8;

  // three layers per digit: the body, the neon channel, the glass that leaves only the channel's edge free
  const layers = DIGITS.map((_, digit) => {
    const shape = shapeOf(digit);
    const make = (depth: number, z: number, inset: number, bevel: number): ExtrudeGeometry => {
      const g = new ExtrudeGeometry(shape, { depth, bevelEnabled: true, bevelSegments: bevel > 0.05 ? 3 : 1, bevelThickness: bevel, bevelSize: bevel, bevelOffset: -inset - bevel, curveSegments: 1 });
      g.translate(0, 0, z);
      return g;
    };
    return [make(1.9, -1.2, 0, 0.2), make(0.05, 0.92, 0.42, 0.02), make(0.06, 0.97, 0.6, 0.02)] as const;
  });
  const slots = [0, 1, 2].map(() => {
    const parts = [real, mirror].map((side) => {
      const group = new Group(), set = side === real ? [metal, neon, glass] : [wetMetal, wetNeon, wetGlass];
      set.forEach((material) => group.add(new Mesh(layers[0]![0], material)));
      side.add(group);
      return group;
    });
    return { parts, digit: -1, kick: 0 };
  });
  mirror.scale.y = -1;
  mirror.position.y = -10.9;
  rig.add(real, mirror);
  scene.add(rig, new AmbientLight("#4B2C86", 0.6));
  const rim = new DirectionalLight("#FFFFFF", 2.2), under = new PointLight(ACCENT, 260, 40), side = new PointLight("#7A45FF", 420, 50);
  rim.position.set(-6, 9, -7); under.position.set(0, -4.5, 7); side.position.set(13, 5, -3);
  scene.add(rim, under, side);

  let running = false, frameId = 0, last = 0, shaky = 0, width = 2, px = 0, py = 0, tx = 0, ty = 0, sink = 0, slow = 0, frames = 0, ratio = Math.min(devicePixelRatio, 1.5);

  function set(value: number): void {
    const text = String(Math.max(0, Math.min(999, Math.round(value))));
    width = text.length;
    slots.forEach((slot, i) => {
      const digit = i < text.length ? Number(text[i]) : -1, was = slot.digit;
      if (digit !== was) {
        slot.digit = digit;
        if (digit >= 0) { if (was >= 0 && running) slot.kick = 1; slot.parts.forEach((g) => g.children.forEach((mesh, n) => { (mesh as Mesh).geometry = layers[digit]![n]!; })); }
      }
      slot.parts.forEach((g) => { g.visible = digit >= 0; g.position.x = (i - (width - 1) / 2) * STEP; });
    });
    resize();
    if (!running) draw(0);
  }

  function resize(): void {
    const w = box.clientWidth, h = box.clientHeight;
    if (!w || !h) return;
    renderer.setPixelRatio(ratio);
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    // the whole number, a little air, and the top of its mirror image always fit
    const tall = 15.5, wide = width * STEP + 3.2, half = Math.tan((camera.fov * Math.PI) / 360);
    camera.position.set(0, 0.4, Math.max(tall / 2 / half, wide / 2 / half / camera.aspect) + 1);
    camera.lookAt(0, -1.7, 0);
    camera.updateProjectionMatrix();
  }

  function draw(now: number): void {
    const s = now / 1000;
    px += (tx - px) * 0.08; py += (ty - py) * 0.08;
    rig.rotation.y = px * 0.5 + Math.sin(s * 0.55) * 0.05 - 0.24;
    rig.rotation.x = 0.06 - py * 0.2 + sink * 0.55;
    rig.position.y = Math.sin(s * 0.9) * 0.12 + sink * 3;
    rig.position.z = -sink * 9;
    for (const slot of slots) { slot.kick *= 0.86; slot.parts.forEach((g) => { g.rotation.x = -slot.kick * 0.9; g.position.z = -slot.kick * 1.6; }); }
    // a failing tube: short irregular dips, never faster than three a second
    const dip = shaky && Math.sin(s * 5.1) * Math.sin(s * 3.3 + 1) > 0.55 ? 0.35 : 1, level = dip * (0.94 + Math.sin(s * 1.7) * 0.06) * (1 - shaky * 0.25);
    neon.emissiveIntensity = level; wetNeon.emissiveIntensity = 0.8 * level; under.intensity = 260 * level;
    onGlow(level);
    renderer.render(scene, camera);
  }

  function loop(now: number): void {
    frameId = requestAnimationFrame(loop);
    const took = now - last; last = now;
    draw(now);
    // slow for a second and a half: fewer pixels first, then the picture
    if (took < 200 && ++frames > 20) slow = took > 34 ? slow + 1 : Math.max(0, slow - 1);
    if (slow > 45) { slow = 0; frames = 0; if (ratio > 0.8) { ratio = Math.max(0.75, ratio - 0.4); resize(); } else onSlow(); }
  }

  resize();
  return {
    set, resize,
    shake(amount) { shaky = amount; },
    point(x, y) { tx = x; ty = y; },
    scroll(progress) { sink = progress; },
    run(on) {
      if (on === running) return;
      running = on;
      if (on) { last = performance.now(); frameId = requestAnimationFrame(loop); } else cancelAnimationFrame(frameId);
    },
    destroy() { cancelAnimationFrame(frameId); layers.flat().forEach((g) => g.dispose()); scene.environment?.dispose(); renderer.dispose(); },
  };
}
