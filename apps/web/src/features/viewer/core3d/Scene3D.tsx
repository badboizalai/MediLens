'use client';

import { Canvas, useFrame, useThree, type ThreeEvent } from '@react-three/fiber';
import { Billboard, OrbitControls, useGLTF } from '@react-three/drei';
import { Suspense, useEffect, useMemo, useRef, type MutableRefObject } from 'react';
import { Box3, Color, MeshStandardMaterial, Vector3, type Mesh, type Object3D } from 'three';
import { FPS_WARMUP_S, FPS_WINDOW_S, MAX_DPR, MIN_FPS } from './budget';
import type { VariantPlan } from '../variants';
import { NEUTRAL_COLOR, hideUnknown, isLod1, regionOf, severityColor, type CameraApi, type Region3D } from './logic';

// Bundler resolves these to hashed static assets served from 'self' (CSP connect-src).
const URLS = {
  body: new URL('../../../../../../packages/anatomy-assets/glb/body.glb', import.meta.url).toString(),
  heart: new URL('../../../../../../packages/anatomy-assets/glb/heart.glb', import.meta.url).toString(),
  devices: new URL('../../../../../../packages/anatomy-assets/glb/devices.glb', import.meta.url).toString(),
};
// Static URL() calls so the bundler emits the templates; 'default' is the neutral body.glb.
const TEMPLATES = {
  default: URLS.body,
  male: new URL('../../../../../../packages/anatomy-assets/templates/male/body.glb', import.meta.url).toString(),
  female: new URL('../../../../../../packages/anatomy-assets/templates/female/body.glb', import.meta.url).toString(),
  child: new URL('../../../../../../packages/anatomy-assets/templates/child/body.glb', import.meta.url).toString(),
};
const GLYPH_SCALE = 1.5; // glyph meshes are ~0.08 units wide; keeps a marker, not a device model (spec 3.3)
const GLYPH_LIFT = 0.15; // toward the camera so the organ does not hide the marker

export type Scene3DProps = {
  model: 'body' | 'heart';
  regions: Region3D[];
  selected: string | null;
  plan?: VariantPlan;
  onPick: (code: string | null) => void;
  /** CT-derived GLB (S22-T216): replaces the template; meshes outside `known` are hidden and reported. */
  alt?: { url: string; known: ReadonlySet<string | undefined>; onUnknown?: (names: string[]) => void };
  /** Called once if average FPS stays below MIN_FPS after warm-up. */
  onLowFps?: () => void;
  /** Filled with the camera actions once the controls exist. */
  cameraRef?: MutableRefObject<CameraApi | null>;
};

type Pose = { pos: Vector3; target: Vector3 };
type Orbit = { target: Vector3; update: () => void; addEventListener: (t: string, f: () => void) => void; removeEventListener: (t: string, f: () => void) => void };

/** Billboarded marker per device at its anchor organ (never a model of the device, spec 3.3). */
function Glyphs({ root, glyphs }: { root: Object3D; glyphs: VariantPlan['glyphs'] }) {
  const { scene } = useGLTF(URLS.devices);
  const placed = useMemo(() => {
    const at = (name: string) => {
      let found: Object3D | undefined;
      root.traverse((o) => { if (o.name === name) found = o; });
      return found;
    };
    return glyphs.flatMap((g, i) => {
      const src = scene.getObjectByName(`aux_device_${g.kind}`);
      const organ = at(g.anchor);
      if (!src || !organ) return [];
      const c = new Box3().setFromObject(organ).getCenter(new Vector3());
      return [{ key: `${g.region_code}-${i}`, obj: src.clone(true), pos: [c.x, c.y, c.z + GLYPH_LIFT] as const }];
    });
  }, [root, scene, glyphs]);
  return (
    <>
      {placed.map((p) => (
        <Billboard key={p.key} position={[...p.pos]} scale={GLYPH_SCALE}>
          <primitive object={p.obj} />
        </Billboard>
      ))}
    </>
  );
}

function Model({ model, regions, selected, plan, onPick, alt }: Omit<Scene3DProps, 'onLowFps'>) {
  const { scene } = useGLTF(alt ? alt.url : model === 'body' ? TEMPLATES[plan?.templateId ?? 'default'] : URLS[model]);
  const root = useMemo(() => scene.clone(true), [scene]);
  const meshes = useMemo(() => {
    const out: Mesh[] = [];
    const unknown = alt ? hideUnknown(root, alt.known) : [];
    root.traverse((o) => {
      const m = o as Mesh;
      if (!m.isMesh) return;
      if (isLod1(m.name)) m.visible = false; // shortcut: LOD1 hidden; switch to <Detailed> if FPS needs it
      m.material = new MeshStandardMaterial();
      out.push(m);
    });
    if (unknown.length) queueMicrotask(() => alt?.onUnknown?.(unknown));
    return out;
    // eslint-disable-next-line react-hooks/exhaustive-deps -- alt is a fresh object per render; root change is the real trigger
  }, [root]);

  // Materials are per-mesh (ours); geometry/textures belong to the shared, cached GLTF.
  useEffect(() => () => meshes.forEach((m) => (m.material as MeshStandardMaterial).dispose()), [meshes]);

  const ghosts = useMemo(() => new Set(plan?.ghost ?? []), [plan?.ghost]);
  useEffect(() => {
    const sev = new Map(regions.map((r) => [r.region_code, r.severity]));
    for (const m of meshes) {
      const code = regionOf(m.name);
      const s = sev.get(code);
      const on = code === selected;
      const mat = m.material as MeshStandardMaterial;
      // Resected/absent organ: wireframe ghost at the template position, no finding colour (spec 3.2).
      const ghost = model === 'body' && ghosts.has(code);
      mat.wireframe = ghost;
      mat.color = new Color(s && !ghost ? severityColor(s) : NEUTRAL_COLOR);
      mat.emissive = new Color(on ? '#FFFFFF' : '#000000');
      mat.emissiveIntensity = on ? 0.45 : 0;
      // The silhouette must not hide the organs inside it.
      const shell = model === 'body' && code === 'body';
      mat.transparent = shell || ghost;
      mat.opacity = shell ? 0.18 : ghost ? 0.35 : 1;
      mat.depthWrite = !shell && !ghost;
    }
  }, [meshes, regions, selected, model, ghosts]);

  const listed = useMemo(() => new Set(regions.map((r) => r.region_code)), [regions]);
  const pick = (e: ThreeEvent<MouseEvent>) => {
    e.stopPropagation();
    onPick(e.intersections.map((i) => regionOf(i.object.name)).find((c) => listed.has(c)) ?? null);
  };
  // Height/width are already clamped by planVariants; the same factor scales organs and shell.
  const sc = model === 'body' && plan ? plan.scale : { height: 1, width: 1 };
  return (
    <group scale={[sc.width, sc.height, sc.width]}>
      <primitive object={root} onClick={pick} onPointerMissed={() => onPick(null)} />
      {model === 'body' && plan && plan.glyphs.length > 0 && (
        <Suspense fallback={null}>
          <Glyphs root={root} glyphs={plan.glyphs} />
        </Suspense>
      )}
    </group>
  );
}

/** Eases orbit target + camera toward the selected region (or home); snaps under reduced motion. */
function Focus({ model, selected }: { model: string; selected: string | null }) {
  const camera = useThree((s) => s.camera);
  const scene = useThree((s) => s.scene);
  const controls = useThree((s) => s.controls) as unknown as Orbit | null;
  const home = useRef<Pose | null>(null);
  const goal = useRef<Pose | null>(null);

  useEffect(() => {
    if (!controls) return;
    home.current ??= { pos: camera.position.clone(), target: controls.target.clone() };
    if (!selected) {
      goal.current = { pos: home.current.pos.clone(), target: home.current.target.clone() };
      return;
    }
    const box = new Box3();
    scene.traverse((o) => {
      const m = o as Mesh;
      if (m.isMesh && m.visible && regionOf(m.name) === selected) box.expandByObject(m);
    });
    if (box.isEmpty()) return;
    const target = box.getCenter(new Vector3());
    const dist = Math.max(box.getSize(new Vector3()).length() * 2, 0.6);
    const dir = camera.position.clone().sub(controls.target).normalize();
    goal.current = { pos: target.clone().add(dir.multiplyScalar(dist)), target };
  }, [selected, controls, camera, scene, model]);

  useEffect(() => {
    // A manual orbit cancels the ease so the user is never fought.
    const stop = () => { goal.current = null; };
    controls?.addEventListener('start', stop);
    return () => controls?.removeEventListener('start', stop);
  }, [controls]);

  useFrame((_, dt) => {
    const g = goal.current;
    if (!g || !controls) return;
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const k = reduce ? 1 : 1 - Math.exp(-6 * dt);
    camera.position.lerp(g.pos, k);
    controls.target.lerp(g.target, k);
    controls.update();
    if (camera.position.distanceTo(g.pos) < 0.001) goal.current = null;
  });
  return null;
}

const ROTATE_STEP = Math.PI / 12;
const ZOOM_STEP = 1.25;

/** Exposes rotate / zoom / reset on a ref; OrbitControls clamps distance via min/maxDistance. */
function CameraBridge({ cameraRef }: { cameraRef: MutableRefObject<CameraApi | null> }) {
  const camera = useThree((s) => s.camera);
  const controls = useThree((s) => s.controls) as unknown as
    | (Orbit & { getAzimuthalAngle: () => number; setAzimuthalAngle: (a: number) => void })
    | null;
  useEffect(() => {
    if (!controls) return;
    const home = { pos: camera.position.clone(), target: controls.target.clone() };
    cameraRef.current = {
      rotate: (dir) => {
        controls.setAzimuthalAngle(controls.getAzimuthalAngle() + dir * ROTATE_STEP);
        controls.update();
      },
      zoom: (dir) => {
        const off = camera.position.clone().sub(controls.target).multiplyScalar(dir > 0 ? 1 / ZOOM_STEP : ZOOM_STEP);
        camera.position.copy(controls.target).add(off);
        controls.update();
      },
      reset: () => {
        camera.position.copy(home.pos);
        controls.target.copy(home.target);
        controls.update();
      },
    };
    return () => {
      cameraRef.current = null;
    };
  }, [controls, camera, cameraRef]);
  return null;
}

/** Counts frames after warm-up; fires onLow once if the average is under MIN_FPS. */
function FpsGuard({ onLow }: { onLow: () => void }) {
  const s = useRef({ t: 0, frames: 0, done: false });
  useFrame((_, dt) => {
    const c = s.current;
    if (c.done || dt > 0.5) return; // a long stall (tab hidden) is not a rendering-speed signal
    c.t += dt;
    if (c.t < FPS_WARMUP_S) return;
    c.frames += 1;
    const span = c.t - FPS_WARMUP_S;
    if (span >= FPS_WINDOW_S) {
      c.done = true;
      if (c.frames / span < MIN_FPS) onLow();
    }
  });
  return null;
}

export default function Scene3D({ onLowFps, cameraRef, ...props }: Scene3DProps) {
  return (
    <Canvas camera={{ position: [0, 0.3, props.model === 'body' ? 4 : 2.2], fov: 40 }} dpr={[1, MAX_DPR]}>
      {onLowFps && <FpsGuard onLow={onLowFps} />}
      <ambientLight intensity={0.8} />
      <directionalLight position={[3, 4, 5]} intensity={1.4} />
      <Model {...props} />
      <OrbitControls makeDefault enablePan={false} minDistance={0.6} maxDistance={12} />
      {cameraRef && <CameraBridge cameraRef={cameraRef} />}
      <Focus model={props.model} selected={props.selected} />
    </Canvas>
  );
}
