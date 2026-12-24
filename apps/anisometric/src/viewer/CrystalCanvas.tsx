import { useEffect, useRef } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { displaySites, elementPalette, cartesian } from "./model";
import type {
  AvailableStructure,
  CameraAction,
  Representation,
  Vec3,
} from "./model";

export type CanvasProps = {
  structure: AvailableStructure;
  repeats: 1 | 2;
  representation: Representation;
  visible: string[];
  highlight?: string | null;
  selected: number | null;
  cellVisible: boolean;
  autoRotate: boolean;
  reducedMotion: boolean;
  theme: "light" | "dark";
  command: { type: CameraAction; sequence: number } | null;
  onSelect: (index: number | null) => void;
  onFailure: (reason: string) => void;
};

export default function CrystalCanvas(props: CanvasProps) {
  const host = useRef<HTMLDivElement>(null);
  const basis = useRef<SVGSVGElement>(null);
  const current = useRef(props);
  current.current = props;
  const update = useRef<(() => void) | null>(null);
  const cameraCommand = useRef<((action: CameraAction) => void) | null>(null);

  useEffect(() => {
    const node = host.current!;
    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    } catch {
      current.current.onFailure(
        "WebGL is unavailable. Structural metadata remains available below.",
      );
      return;
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setClearColor(0, 0);
    const canvas = renderer.domElement;
    canvas.tabIndex = 0;
    canvas.setAttribute("role", "img");
    canvas.setAttribute(
      "aria-label",
      `${props.structure.formulaLabel} crystallographic sites. Arrow keys rotate, plus and minus zoom, Home resets. Atom selection is also available in the site inspector.`,
    );
    canvas.dataset.renderer = "ready";
    node.appendChild(canvas);
    const scene = new THREE.Scene();
    const root = new THREE.Group();
    root.rotation.x = -Math.PI / 2;
    scene.add(root);
    const camera = new THREE.PerspectiveCamera(33, 1, 0.01, 1000);
    const controls = new OrbitControls(camera, canvas);
    controls.enableDamping = false;
    controls.autoRotateSpeed = 0.5;
    const sites = displaySites(props.structure, props.repeats);
    const palette = elementPalette(
      props.structure.sites.map((s) => s.elementLabel),
    );
    const sphere = new THREE.SphereGeometry(0.19, 20, 14);
    const meshes: THREE.InstancedMesh[] = [];
    for (const element of new Set(sites.map((s) => s.elementLabel))) {
      const indices = sites.flatMap((s, i) =>
        s.elementLabel === element ? [i] : [],
      );
      const material = new THREE.MeshStandardMaterial({
        color: palette[element],
        roughness: 0.37,
        metalness: 0.12,
      });
      const mesh = new THREE.InstancedMesh(sphere, material, indices.length);
      mesh.userData.indices = indices;
      mesh.userData.element = element;
      indices.forEach((index, i) =>
        mesh.setMatrixAt(
          i,
          new THREE.Matrix4().makeTranslation(...sites[index].position),
        ),
      );
      mesh.computeBoundingSphere();
      meshes.push(mesh);
      root.add(mesh);
    }
    const cell = new THREE.Group();
    const cellMaterial = new THREE.LineBasicMaterial({
      transparent: true,
      opacity: 0.42,
    });
    const edgePositions: number[] = [];
    const n = props.repeats;
    for (let axis = 0; axis < 3; axis++) {
      for (let a = 0; a <= n; a++)
        for (let b = 0; b <= n; b++) {
          const start: Vec3 = [0, 0, 0];
          start[(axis + 1) % 3] = a;
          start[(axis + 2) % 3] = b;
          const end = [...start] as Vec3;
          end[axis] = n;
          edgePositions.push(
            ...cartesian(start, props.structure.cellVectorsAngstrom),
            ...cartesian(end, props.structure.cellVectorsAngstrom),
          );
        }
    }
    const cellGeometry = new THREE.BufferGeometry();
    cellGeometry.setAttribute(
      "position",
      new THREE.Float32BufferAttribute(edgePositions, 3),
    );
    cell.add(new THREE.LineSegments(cellGeometry, cellMaterial));
    root.add(cell);
    const markerMaterial = new THREE.MeshBasicMaterial({ wireframe: true });
    const marker = new THREE.Mesh(
      new THREE.SphereGeometry(0.25, 12, 8),
      markerMaterial,
    );
    marker.visible = false;
    root.add(marker);
    const ambient = new THREE.AmbientLight(0xffffff, 1.8);
    const key = new THREE.DirectionalLight(0xffffff, 3);
    key.position.set(6, 10, 10);
    const fill = new THREE.DirectionalLight(0xacc8eb, 1.6);
    fill.position.set(-8, 1, -3);
    scene.add(ambient, key, fill);
    if (node.closest(".live-investigation")) {
      const edge = new THREE.DirectionalLight(0xffdfbe, 1.05);
      edge.position.set(0, 3, -6);
      scene.add(edge);
    }
    const box = new THREE.Box3().setFromBufferAttribute(
      cellGeometry.getAttribute("position") as THREE.BufferAttribute,
    );
    const center = box.getCenter(new THREE.Vector3());
    root.position
      .copy(
        center.clone().applyAxisAngle(new THREE.Vector3(1, 0, 0), -Math.PI / 2),
      )
      .negate();
    const radius = box.getBoundingSphere(new THREE.Sphere()).radius + 0.25;
    // Keep the near plane outside the cell at maximum magnification.
    controls.minDistance = radius * 1.12;
    camera.far = radius * 40;
    let frame = 0;
    let disposed = false;
    let failed = false;
    let lastTime = 0;
    let lastDraw = 0;
    const fail = () => {
      if (failed || disposed) return;
      failed = true;
      cancelAnimationFrame(frame);
      current.current.onFailure(
        "The 3D renderer stopped. Retry the view, or inspect the source data below.",
      );
    };
    const zoomLabel = node.querySelector<HTMLElement>(".lens-scale")!;
    const fitDistance = () =>
      (radius * 1.15) /
      Math.sin(
        Math.atan(
          Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) *
            Math.min(1, camera.aspect),
        ),
      );
    const inverseCamera = new THREE.Quaternion();
    const direction = new THREE.Vector3();
    const axes = Array.from(
      basis.current!.querySelectorAll("g"),
      (axis, index) => ({
        vector: new THREE.Vector3(
          ...props.structure.cellVectorsAngstrom[index],
        ).normalize(),
        line: axis.querySelector("line")!,
        text: axis.querySelector("text")!,
      }),
    );
    const draw = () => {
      if (disposed || failed) return;
      try {
        renderer.render(scene, camera);
        const label = (fitDistance() / controls.getDistance()).toFixed(2) + "×";
        if (zoomLabel.textContent !== label) zoomLabel.textContent = label;
        inverseCamera.copy(camera.quaternion).invert();
        axes.forEach(({ vector, line, text }) => {
          direction
            .copy(vector)
            .applyQuaternion(root.quaternion)
            .applyQuaternion(inverseCamera);
          const x = 42 + direction.x * 27,
            y = 42 - direction.y * 27;
          line.setAttribute("x2", String(x));
          line.setAttribute("y2", String(y));
          text.setAttribute("x", String(x + (direction.x < 0 ? -7 : 7)));
          text.setAttribute("y", String(y + 4));
        });
        canvas.dataset.camera = [
          ...camera.position.toArray(),
          ...controls.target.toArray(),
        ]
          .map((v) => v.toFixed(4))
          .join(",");
      } catch {
        fail();
      }
    };
    const reset = () => {
      const distance = fitDistance();
      controls.target.set(0, 0, 0);
      camera.position.set(1, 0.6, 1.3).normalize().multiplyScalar(distance);
      camera.up.set(0, 1, 0);
      controls.update();
    };
    let initialSize = true;
    const resize = () => {
      const { width, height } = node.getBoundingClientRect();
      if (!width || !height) return;
      const previous = fitDistance();
      camera.aspect = width / height;
      const fit = fitDistance();
      controls.maxDistance = fit * 3;
      camera.far = Math.max(radius * 40, fit * 5);
      if (!initialSize && Math.abs(previous - fit) > 1e-6) {
        // Keep the apparent zoom and orbit on a phone rotation or a panel resize.
        const offset = camera.position.clone().sub(controls.target);
        camera.position
          .copy(controls.target)
          .add(offset.multiplyScalar(fit / previous));
        controls.update();
      }
      initialSize = false;
      camera.updateProjectionMatrix();
      renderer.setSize(width, height);
      draw();
    };
    resize();
    reset();
    const observer = new ResizeObserver(resize);
    observer.observe(node);
    // OrbitControls dispatches change synchronously from update(). Rendering
    // again after update would submit the same scene twice per camera step.
    controls.addEventListener("change", draw);

    cameraCommand.current = (action) => {
      if (action === "reset") return reset();
      const offset = camera.position.clone().sub(controls.target);
      if (action.startsWith("zoom")) {
        const distance = THREE.MathUtils.clamp(
          offset.length() * (action === "zoom-in" ? 0.82 : 1.22),
          controls.minDistance,
          controls.maxDistance,
        );
        camera.position.copy(controls.target).add(offset.setLength(distance));
      } else if (action.startsWith("pan")) {
        const shift = new THREE.Vector3(1, 0, 0)
          .applyQuaternion(camera.quaternion)
          .multiplyScalar(radius * (action === "pan-left" ? -0.16 : 0.16));
        camera.position.add(shift);
        controls.target.add(shift);
      } else {
        const spherical = new THREE.Spherical().setFromVector3(offset);
        if (action === "left" || action === "right")
          spherical.theta += action === "left" ? 0.16 : -0.16;
        else
          spherical.phi = THREE.MathUtils.clamp(
            spherical.phi + (action === "up" ? -0.16 : 0.16),
            0.05,
            Math.PI - 0.05,
          );
        camera.position
          .copy(controls.target)
          .add(new THREE.Vector3().setFromSpherical(spherical));
      }
      controls.update();
    };
    const onKey = (event: KeyboardEvent) => {
      const actions: Record<string, CameraAction> = {
        ArrowLeft: "left",
        ArrowRight: "right",
        ArrowUp: "up",
        ArrowDown: "down",
        "+": "zoom-in",
        "=": "zoom-in",
        "-": "zoom-out",
        Home: "reset",
      };
      const action = actions[event.key];
      if (action) {
        event.preventDefault();
        cameraCommand.current?.(
          event.shiftKey && action === "left"
            ? "pan-left"
            : event.shiftKey && action === "right"
              ? "pan-right"
              : action,
        );
      }
    };
    let pointerStart = [0, 0];
    const pointerDown = (event: PointerEvent) => {
      pointerStart = [event.clientX, event.clientY];
    };
    const pointerUp = (event: PointerEvent) => {
      if (
        event.button !== 0 ||
        Math.hypot(
          event.clientX - pointerStart[0],
          event.clientY - pointerStart[1],
        ) > 5
      )
        return;
      const rect = canvas.getBoundingClientRect();
      const ray = new THREE.Raycaster();
      ray.setFromCamera(
        new THREE.Vector2(
          ((event.clientX - rect.left) / rect.width) * 2 - 1,
          (-(event.clientY - rect.top) / rect.height) * 2 + 1,
        ),
        camera,
      );
      scene.updateMatrixWorld(true);
      const hit = ray.intersectObjects(
        meshes.filter((mesh) => mesh.visible),
      )[0];
      current.current.onSelect(
        hit && hit.instanceId !== undefined
          ? (hit.object.userData.indices[hit.instanceId] as number)
          : null,
      );
    };
    const lost = (event: Event) => {
      event.preventDefault();
      fail();
    };
    canvas.addEventListener("keydown", onKey);
    canvas.addEventListener("pointerdown", pointerDown);
    canvas.addEventListener("pointerup", pointerUp);
    canvas.addEventListener("webglcontextlost", lost);
    let onScreen = true;
    const animate = (time: number) => {
      frame = 0;
      if (
        disposed ||
        failed ||
        !current.current.autoRotate ||
        current.current.reducedMotion ||
        !onScreen ||
        document.hidden
      )
        return;
      if (time - lastDraw >= 1000 / 30) {
        controls.update(lastTime ? Math.min((time - lastTime) / 1000, 0.1) : 0);
        lastTime = time;
        lastDraw = time;
      }
      frame = requestAnimationFrame(animate);
    };
    const sync = () => {
      const settings = current.current;
      cellMaterial.opacity = settings.theme === "light" ? 0.72 : 0.52;
      ambient.intensity = settings.theme === "light" ? 1.3 : 1.8;
      key.intensity = settings.theme === "light" ? 2 : 3;
      fill.intensity = settings.theme === "light" ? 1 : 1.6;
      canvas.dataset.sites = String(
        sites.filter((s) => current.current.visible.includes(s.elementLabel))
          .length,
      );
      canvas.dataset.representation = current.current.representation;
      canvas.dataset.highlight = settings.highlight ?? "";
      meshes.forEach((mesh) => {
        mesh.visible = settings.visible.includes(mesh.userData.element);
        const material = mesh.material as THREE.MeshStandardMaterial;
        material.wireframe = settings.representation === "wireframe";
        const linked = settings.highlight === mesh.userData.element;
        material.color.set(palette[mesh.userData.element]);
        if (settings.highlight && !linked) material.color.multiplyScalar(0.48);
        material.emissive.set(
          linked || settings.theme === "dark"
            ? palette[mesh.userData.element]
            : 0x000000,
        );
        material.emissiveIntensity = linked ? 0.36 : 0.1;
      });
      const accent = settings.theme === "dark" ? "#a5dcea" : "#84502c";
      cellMaterial.color.set(accent);
      markerMaterial.color.set(accent);
      cell.visible = settings.cellVisible;
      const selected =
        settings.selected === null ? undefined : sites[settings.selected];
      marker.visible =
        !!selected && settings.visible.includes(selected.elementLabel);
      if (selected) marker.position.set(...selected.position);
      controls.autoRotate = settings.autoRotate && !settings.reducedMotion;
      cancelAnimationFrame(frame);
      frame = 0;
      lastTime = 0;
      draw();
      if (controls.autoRotate && onScreen && !document.hidden)
        frame = requestAnimationFrame(animate);
    };
    // A single, composited highlight follows the pointer on the rim only.
    // It never modifies the renderer, lighting, camera or site positions.
    const rim = node.closest(".live-investigation")
      ? document.createElement("i")
      : null;
    const highlight = (event: PointerEvent) => {
      if (
        !rim ||
        event.buttons !== 0 ||
        event.pointerType !== "mouse" ||
        current.current.reducedMotion
      )
        return;
      const rect = canvas.getBoundingClientRect();
      const angle = Math.atan2(
        event.clientY - rect.top - rect.height / 2,
        event.clientX - rect.left - rect.width / 2,
      );
      rim.style.transform = "rotate(" + angle + "rad)";
    };
    if (rim) {
      rim.className = "specimen-glint";
      rim.setAttribute("aria-hidden", "true");
      node.appendChild(rim);
      canvas.addEventListener("pointermove", highlight);
    }
    const visibility =
      typeof IntersectionObserver === "undefined"
        ? null
        : new IntersectionObserver(([entry]) => {
            if (disposed || onScreen === entry.isIntersecting) return;
            onScreen = entry.isIntersecting;
            if (onScreen) sync();
            else cancelAnimationFrame(frame);
          });
    visibility?.observe(canvas);
    update.current = sync;
    document.addEventListener("visibilitychange", sync);
    sync();
    return () => {
      disposed = true;
      update.current = null;
      cameraCommand.current = null;
      cancelAnimationFrame(frame);
      rim?.remove();
      canvas.removeEventListener("pointermove", highlight);
      visibility?.disconnect();
      observer.disconnect();
      document.removeEventListener("visibilitychange", sync);
      canvas.removeEventListener("keydown", onKey);
      canvas.removeEventListener("pointerdown", pointerDown);
      canvas.removeEventListener("pointerup", pointerUp);
      canvas.removeEventListener("webglcontextlost", lost);
      controls.removeEventListener("change", draw);
      controls.dispose();
      sphere.dispose();
      meshes.forEach((m) => (m.material as THREE.Material).dispose());
      cellGeometry.dispose();
      cellMaterial.dispose();
      marker.geometry.dispose();
      markerMaterial.dispose();
      renderer.dispose();
      renderer.forceContextLoss();
      canvas.remove();
    };
  }, [props.structure, props.repeats]);

  useEffect(() => {
    update.current?.();
  }, [
    props.representation,
    props.visible,
    props.selected,
    props.highlight,
    props.cellVisible,
    props.autoRotate,
    props.reducedMotion,
    props.theme,
  ]);
  useEffect(() => {
    if (props.command) cameraCommand.current?.(props.command.type);
  }, [props.command]);
  return (
    <div className="crystal-canvas" ref={host}>
      <span
        className="lens-scale"
        aria-hidden="true"
        title="Magnification relative to the fitted view"
      />
      <svg
        className="crystal-basis"
        ref={basis}
        viewBox="0 0 84 84"
        role="img"
        aria-label="Lattice orientation: a, b and c follow the supplied cell vectors, not orthogonal world axes."
      >
        {["a", "b", "c"].map((axis) => (
          <g key={axis}>
            <line x1="42" y1="42" x2="42" y2="42" />
            <text textAnchor="middle">{axis}</text>
          </g>
        ))}
        <circle cx="42" cy="42" r="2" />
      </svg>
    </div>
  );
}
