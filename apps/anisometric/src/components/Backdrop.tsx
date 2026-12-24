import {
  memo,
  useCallback,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
} from "react";

const forms = [
  {
    side: "left",
    height: 360,
    radius: 160,
    twist: 1.24,
    slices: 17,
    vertices: 8,
  },
  {
    side: "right",
    height: 410,
    radius: 150,
    twist: -1.34,
    slices: 19,
    vertices: 6,
  },
].map((form) => ({
  ...form,
  rings: Array.from({ length: form.slices }, (_, i) => {
    const t = i / (form.slices - 1);
    const radius = 20 + Math.sin(t * Math.PI) * form.radius;
    return Array.from({ length: form.vertices }, (_, j) => {
      const angle = (j * Math.PI * 2) / form.vertices + t * form.twist;
      return [
        Math.cos(angle) * radius + Math.sin(t * Math.PI) * 24,
        (t - 0.5) * form.height,
        Math.sin(angle) * radius * 0.8,
      ];
    });
  }),
}));
// Bind SVG nodes once. Only geometry changes during rotation, so pointer input
// can update both linked forms in the same frame without reconciling the page.
function bindMesh(root: HTMLDivElement) {
  const paths = root.querySelectorAll<SVGPathElement>(".form-connections path");
  const planes = Array.from(
    root.querySelectorAll<SVGGElement>(".coordinate-plane"),
    (el) => ({
      nodes: el.querySelectorAll<SVGCircleElement>(".facet-node"),
      rings: el.querySelectorAll<SVGPolygonElement>("polygon"),
      spines: el.querySelectorAll<SVGPolylineElement>(".form-spine"),
      diagonals: el.querySelectorAll<SVGPolylineElement>(".form-diagonal"),
      currents: el.querySelectorAll<SVGPolylineElement>(".form-current"),
    }),
  );
  return { planes, paths };
}

const origin = () => ({ pitch: 0, yaw: 0 });

function Backdrop({
  motion = true,
  landing = false,
}: {
  motion?: boolean;
  landing?: boolean;
}) {
  const container = useRef<HTMLDivElement>(null);
  const drag = useRef<{
    pointerId: number;
    target: SVGGElement;
    index: number;
    x: number;
    y: number;
    pitch: number;
    yaw: number;
  } | null>(null);
  const [size, setSize] = useState({ width: 1440, height: 900 });
  const rotations = useRef([origin(), origin()]);
  const phase = useRef([0, 0]);
  const draw = useRef<() => void>(() => {});
  const [reduced, setReduced] = useState(false);
  const [visible, setVisible] = useState(true);

  // A release outside the window can skip pointerup. End the gesture even
  // if the browser has already taken capture away from this form.
  const endDrag = useCallback((pointerId?: number) => {
    const current = drag.current;
    if (
      !current ||
      (pointerId !== undefined && pointerId !== current.pointerId)
    )
      return;
    drag.current = null;
    if (current.target.hasPointerCapture(current.pointerId)) {
      current.target.releasePointerCapture(current.pointerId);
    }
    current.target.dataset.active = "false";
    if (container.current) container.current.dataset.dragging = "false";
  }, []);

  useEffect(() => {
    const interrupt = () => endDrag();
    const observer = new ResizeObserver(([entry]) => {
      setSize({
        width: entry.contentRect.width,
        height: entry.contentRect.height,
      });
    });
    observer.observe(container.current!);
    const media = window.matchMedia("(prefers-reduced-motion: reduce)");
    const updateMotion = () => setReduced(media.matches);
    let onScreen = true;
    const updateVisibility = () => {
      const shown = onScreen && !document.hidden;
      if (!shown) interrupt();
      setVisible(shown);
    };
    const visibility =
      typeof IntersectionObserver === "undefined"
        ? null
        : new IntersectionObserver(([entry]) => {
            onScreen = entry.isIntersecting;
            updateVisibility();
          });
    visibility?.observe(container.current!);
    updateMotion();
    updateVisibility();
    media.addEventListener("change", updateMotion);
    document.addEventListener("visibilitychange", updateVisibility);
    window.addEventListener("blur", interrupt);
    window.addEventListener("pagehide", interrupt);
    return () => {
      observer.disconnect();
      visibility?.disconnect();
      media.removeEventListener("change", updateMotion);
      document.removeEventListener("visibilitychange", updateVisibility);
      window.removeEventListener("blur", interrupt);
      window.removeEventListener("pagehide", interrupt);
    };
  }, [endDrag]);

  useEffect(() => {
    if (!motion || reduced || !visible) return;
    let frame = 0,
      previous = 0;
    const tick = (time: number) => {
      if (!previous) previous = time;
      const elapsed = time - previous;
      if (elapsed >= 32) {
        if (!drag.current) {
          const step = Math.min(elapsed, 100) * 0.00006;
          phase.current[0] += step;
          phase.current[1] -= step * 0.8;
          draw.current();
        }
        previous = time;
      }
      frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [motion, reduced, visible]);

  const ribbon = landing && size.height <= 230;
  const compact = size.width <= 760;
  const scale = ribbon
    ? Math.min(size.height / 480, size.width / 1010)
    : compact
      ? Math.min(0.48, size.width / 800)
      : Math.min(1.08, size.width / 1580);
  const layout = forms.map((form, index) => ({
    ...form,
    x:
      size.width *
      (ribbon ? (index === 0 ? 0.24 : 0.76) : index === 0 ? 0.14 : 0.86),
    y: ribbon
      ? size.height / 2
      : compact
        ? size.height - 150 + index * 8
        : size.height * (index === 0 ? 0.43 : 0.38),
  }));

  useLayoutEffect(() => {
    const { planes, paths } = bindMesh(container.current!);
    // Precompute fixed tilt and reuse buffers for every projection at this size.
    const projected = layout.map((form, i) => ({
      ...form,
      cosTilt: Math.cos(i === 0 ? 0.14 : -0.16),
      sinTilt: Math.sin(i === 0 ? 0.14 : -0.16),
      vertices2d: form.rings.map((ring) =>
        ring.map(() => ({
          x: 0,
          y: 0,
          point: "",
          near: undefined as boolean | undefined,
        })),
      ),
    }));
    draw.current = () => {
      projected.forEach((form, index) => {
        const plane = planes[index],
          rotation = rotations.current[index],
          other = rotations.current[1 - index];
        const pitch =
          -0.2 +
          rotation.pitch -
          other.pitch * 0.22 +
          Math.sin(phase.current[index] * 0.6) * 0.08;
        const yaw =
          (index === 0 ? 0.45 : -0.6) +
          rotation.yaw -
          other.yaw * 0.28 +
          phase.current[index];
        const cp = Math.cos(pitch),
          sp = Math.sin(pitch),
          cy = Math.cos(yaw),
          sy = Math.sin(yaw);
        const { x, y, cosTilt, sinTilt, vertices2d } = form;
        let node = 0;
        form.rings.forEach((ring, i) => {
          ring.forEach(([px, py, pz], j) => {
            const ry = py * cp - pz * sp,
              rz = py * sp + pz * cp;
            const rx = px * cy + rz * sy,
              depth = -px * sy + rz * cy;
            const perspective = (850 / (850 + depth)) * scale;
            const v = vertices2d[i][j];
            v.x = x + (rx * cosTilt - ry * sinTilt) * perspective;
            v.y = y + (rx * sinTilt + ry * cosTilt) * perspective;
            const screenX = v.x.toFixed(2),
              screenY = v.y.toFixed(2);
            v.point = screenX + "," + screenY;
            if (i % 3 === 0) {
              const dot = plane.nodes[node++];
              dot.setAttribute("cx", screenX);
              dot.setAttribute("cy", screenY);
              const near = depth < 0;
              if (near !== v.near) {
                v.near = near;
                dot.setAttribute("r", String((near ? 2.2 : 1.3) * scale));
                dot.setAttribute("opacity", near ? "0.94" : "0.55");
              }
            }
          });
          plane.rings[i].setAttribute(
            "points",
            vertices2d[i].map((v) => v.point).join(" "),
          );
        });
        plane.spines.forEach((spine, j) => {
          const line = vertices2d.map((row) => row[j].point).join(" ");
          spine.setAttribute("points", line);
          if (j === 0 || j === form.vertices / 2)
            plane.currents[j === 0 ? 0 : 1].setAttribute("points", line);
          plane.diagonals[j].setAttribute(
            "points",
            vertices2d
              .map(
                (row, i) => row[(j + Math.floor(i / 3)) % form.vertices].point,
              )
              .join(" "),
          );
        });
      });
      [0.28, 0.5, 0.72].forEach((t, i) => {
        const [left, right] = projected.map((form, index) =>
          form.vertices2d[Math.round(t * (form.slices - 1))].reduce(
            (edge, point) =>
              (index === 0 ? point.x > edge.x : point.x < edge.x)
                ? point
                : edge,
          ),
        );
        const span = (right.x - left.x) * 0.34;
        const d = `M${left.point} C${left.x + span},${left.y - 70} ${right.x - span},${right.y + 70} ${right.point}`;
        paths[i * 2].setAttribute("d", d);
        paths[i * 2 + 1].setAttribute("d", d);
      });
    };
    draw.current();
  }, [size, landing]);

  function turn(plane: SVGGElement, index: number, pitch: number, yaw: number) {
    rotations.current[index] = { pitch, yaw };
    plane.dataset.yaw = yaw.toFixed(3);
    plane.dataset.pitch = pitch.toFixed(3);
    draw.current();
  }

  return (
    <div
      ref={container}
      className="backdrop"
      data-motion={motion && !reduced && visible ? "on" : "off"}
      data-dragging="false"
    >
      <p id="shape-controls-help" className="sr-only">
        Drag either form to rotate it; the connected form responds gently. Arrow
        keys turn the focused form; Home resets its orientation. These are
        decorative forms, not material structures or scientific data.
      </p>
      <svg
        className="coordinate-mesh"
        viewBox={`0 0 ${size.width} ${size.height}`}
        aria-label="Abstract unequal-coordinate branding; not material structure, scientific data or a prediction landscape"
        role="group"
      >
        <defs>
          <linearGradient id="facetLines" x1="0" x2="1" y1="0" y2=".7">
            <stop stopColor="var(--wire-edge)" />
            <stop offset=".36" stopColor="var(--accent)" />
            <stop offset=".68" stopColor="var(--wire-glint)" />
            <stop offset="1" stopColor="var(--wire-edge)" />
          </linearGradient>
          <radialGradient id="coordinateOpening">
            <stop offset=".25" stopColor="black" />
            <stop offset="1" stopColor="white" />
          </radialGradient>
          <mask id="coordinateFrame">
            <rect
              width={size.width}
              height={size.height}
              fill="url(#coordinateOpening)"
            />
          </mask>
        </defs>
        <g
          className="coordinate-grid"
          mask="url(#coordinateFrame)"
          aria-hidden="true"
        >
          {Array.from({ length: 20 }, (_, i) => (
            <path
              key={`r${i}`}
              d={`M-160 ${i * 80} ${size.width + 160} ${i * 80 - 480}`}
            />
          ))}
          {Array.from({ length: 16 }, (_, i) => (
            <path
              key={`c${i}`}
              d={`M${-500 + i * 150} ${size.height + 40} ${i * 170} -40`}
            />
          ))}
        </g>
        <g
          className="form-connections"
          mask="url(#coordinateFrame)"
          aria-hidden="true"
        >
          {[0.28, 0.5, 0.72].map((t) => {
            return (
              <g key={t}>
                <path />
                <path
                  className="connection-current"

                  pathLength="1"
                  style={{ animationDelay: `-${t * 7}s` }}
                />
              </g>
            );
          })}
        </g>
        {layout.map((form, index) => (
          <g
            key={form.side}
            className={`coordinate-plane coordinate-plane-${form.side}`}
            role="button"
            tabIndex={0}
            aria-label={`Rotate ${form.side} abstract form`}
            aria-describedby="shape-controls-help"
            aria-keyshortcuts="ArrowLeft ArrowRight ArrowUp ArrowDown Home"
            data-yaw="0.000"
            data-pitch="0.000"
            data-active="false"
            onPointerEnter={(e) => {
              if (!drag.current) e.currentTarget.dataset.active = "true";
            }}
            onPointerLeave={(e) => {
              if (!drag.current) e.currentTarget.dataset.active = "false";
            }}
            onBlur={() => {
              if (drag.current?.index === index) endDrag();
            }}
            onPointerDown={(event) => {
              if (event.button !== 0 || !event.isPrimary || drag.current)
                return;
              const target = event.currentTarget;
              target.setPointerCapture(event.pointerId);
              drag.current = {
                pointerId: event.pointerId,
                target,
                index,
                x: event.clientX,
                y: event.clientY,
                ...rotations.current[index],
              };
              container.current!.dataset.dragging = "true";
              target.dataset.active = "true";
            }}
            onPointerMove={(event) => {
              const start = drag.current;
              if (
                !start ||
                start.index !== index ||
                start.pointerId !== event.pointerId
              )
                return;
              if (
                !(event.buttons & 1) ||
                !start.target.hasPointerCapture(start.pointerId)
              ) {
                endDrag(event.pointerId);
                return;
              }
              turn(
                event.currentTarget,
                index,
                start.pitch + (event.clientY - start.y) * 0.008,
                start.yaw + (event.clientX - start.x) * 0.008,
              );
            }}
            onPointerUp={(event) => endDrag(event.pointerId)}
            onPointerCancel={(event) => endDrag(event.pointerId)}
            onLostPointerCapture={(event) => endDrag(event.pointerId)}
            onKeyDown={(event) => {
              if (event.key === "Escape" && drag.current?.index === index) {
                endDrag();
                return;
              }
              if (
                ![
                  "ArrowLeft",
                  "ArrowRight",
                  "ArrowUp",
                  "ArrowDown",
                  "Home",
                  "Enter",
                  " ",
                ].includes(event.key)
              )
                return;
              event.preventDefault();
              const reset = ["Home", "Enter", " "].includes(event.key);
              const { pitch, yaw } = rotations.current[index];
              if (reset) phase.current[index] = 0;
              turn(
                event.currentTarget,
                index,
                reset
                  ? 0
                  : pitch +
                      (event.key === "ArrowDown"
                        ? 0.15
                        : event.key === "ArrowUp"
                          ? -0.15
                          : 0),
                reset
                  ? 0
                  : yaw +
                      (event.key === "ArrowRight"
                        ? 0.15
                        : event.key === "ArrowLeft"
                          ? -0.15
                          : 0),
              );
            }}
          >
            <rect
              className="form-hit-target"
              x={form.x - 200 * scale}
              y={form.y - 250 * scale}
              width={400 * scale}
              height={500 * scale}
              rx={24 * scale}
            />
            <g className="coordinate-form" aria-hidden="true">
              {/* Near and far vertices pick up different amounts of incident light. */}
              {form.rings.flatMap((ring, i) =>
                i % 3 === 0
                  ? ring.map((_, j) => (
                      <circle className="facet-node" key={i + "-" + j} />
                    ))
                  : [],
              )}
              {form.rings.map((_, i) => (
                <polygon key={i} />
              ))}
              {Array.from({ length: form.vertices }, (_, j) => (
                <g key={j}>
                  <polyline className="form-spine" />
                  <polyline className="form-diagonal" />
                </g>
              ))}
              {[0, Math.floor(form.vertices / 2)].map((j) => (
                <polyline
                  key={`current-${j}`}
                  className="form-current"
                  pathLength="1"
                  style={{ animationDelay: `-${index * 1.5 + j}s` }}
                />
              ))}
            </g>
          </g>
        ))}
      </svg>
    </div>
  );
}

// Parent form edits never change geometry.
export default memo(Backdrop);
