import { useCallback, useEffect, useRef, useState } from "react";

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
const points = (ring: number[][]) =>
  ring.map(([x, y]) => `${x.toFixed(2)},${y.toFixed(2)}`).join(" ");
const origin = () => ({ pitch: 0, yaw: 0 });

export default function Backdrop({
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
  const [rotations, setRotations] = useState([origin(), origin()]);
  const [phase, setPhase] = useState([0, 0]);
  const [active, setActive] = useState<number | null>(null);
  const [dragging, setDragging] = useState(false);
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
    setDragging(false);
    setActive(null);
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
        const step = Math.min(elapsed, 100) * 0.00006;
        setPhase((current) =>
          current.map((value, i) =>
            i === drag.current?.index
              ? value
              : value + step * (i === 0 ? 1 : -0.8),
          ),
        );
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
  const projected = forms.map((form, index) => {
    const x =
      size.width *
      (ribbon ? (index === 0 ? 0.24 : 0.76) : index === 0 ? 0.14 : 0.86);
    const y = ribbon
      ? size.height / 2
      : compact
        ? size.height - 150 + index * 8
        : size.height * (index === 0 ? 0.43 : 0.38);
    const pitch =
      -0.2 +
      rotations[index].pitch -
      rotations[1 - index].pitch * 0.22 +
      Math.sin(phase[index] * 0.6) * 0.08;
    const yaw =
      (index === 0 ? 0.45 : -0.6) +
      rotations[index].yaw -
      rotations[1 - index].yaw * 0.28 +
      phase[index];
    const tilt = index === 0 ? 0.14 : -0.16;
    const rings = form.rings.map((ring) =>
      ring.map(([px, py, pz]) => {
        const ry = py * Math.cos(pitch) - pz * Math.sin(pitch);
        const rz = py * Math.sin(pitch) + pz * Math.cos(pitch);
        const rx = px * Math.cos(yaw) + rz * Math.sin(yaw);
        const depth = -px * Math.sin(yaw) + rz * Math.cos(yaw);
        const perspective = (850 / (850 + depth)) * scale;
        return [
          x + (rx * Math.cos(tilt) - ry * Math.sin(tilt)) * perspective,
          y + (rx * Math.sin(tilt) + ry * Math.cos(tilt)) * perspective,
          depth,
        ];
      }),
    );
    return { ...form, x, y, rings };
  });

  return (
    <div
      ref={container}
      className="backdrop"
      data-motion={motion && !reduced && visible ? "on" : "off"}
      data-dragging={dragging}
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
            const [left, right] = projected.map((form, index) =>
              form.rings[Math.round(t * (form.slices - 1))].reduce(
                (edge, point) =>
                  (index === 0 ? point[0] > edge[0] : point[0] < edge[0])
                    ? point
                    : edge,
              ),
            );
            const span = (right[0] - left[0]) * 0.34;
            const connection = `M${left[0]},${left[1]} C${left[0] + span},${left[1] - 70} ${right[0] - span},${right[1] + 70} ${right[0]},${right[1]}`;
            return (
              <g key={t}>
                <path d={connection} />
                <path
                  className="connection-current"
                  d={connection}
                  pathLength="1"
                  style={{ animationDelay: `-${t * 7}s` }}
                />
              </g>
            );
          })}
        </g>
        {projected.map((form, index) => (
          <g
            key={form.side}
            className={`coordinate-plane coordinate-plane-${form.side}`}
            role="button"
            tabIndex={0}
            aria-label={`Rotate ${form.side} abstract form`}
            aria-describedby="shape-controls-help"
            aria-keyshortcuts="ArrowLeft ArrowRight ArrowUp ArrowDown Home"
            data-yaw={rotations[index].yaw.toFixed(3)}
            data-pitch={rotations[index].pitch.toFixed(3)}
            data-active={active === index}
            onPointerEnter={() => {
              if (!drag.current) setActive(index);
            }}
            onPointerLeave={() => {
              if (!drag.current) setActive(null);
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
                ...rotations[index],
              };
              setDragging(true);
              setActive(index);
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
              setRotations((current) =>
                current.map((rotation, i) =>
                  i === index
                    ? {
                        pitch: start.pitch + (event.clientY - start.y) * 0.008,
                        yaw: start.yaw + (event.clientX - start.x) * 0.008,
                      }
                    : rotation,
                ),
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
              setRotations((current) =>
                current.map((rotation, i) =>
                  i !== index
                    ? rotation
                    : reset
                      ? origin()
                      : {
                          yaw:
                            rotation.yaw +
                            (event.key === "ArrowRight"
                              ? 0.15
                              : event.key === "ArrowLeft"
                                ? -0.15
                                : 0),
                          pitch:
                            rotation.pitch +
                            (event.key === "ArrowDown"
                              ? 0.15
                              : event.key === "ArrowUp"
                                ? -0.15
                                : 0),
                        },
                ),
              );
              if (reset)
                setPhase((current) =>
                  current.map((value, i) => (i === index ? 0 : value)),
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
                  ? ring.map(([cx, cy, z], j) => (
                      <circle
                        className="facet-node"
                        key={i + "-" + j}
                        cx={cx}
                        cy={cy}
                        r={(z < 0 ? 2.2 : 1.3) * scale}
                        opacity={z < 0 ? 0.94 : 0.55}
                      />
                    ))
                  : [],
              )}
              {form.rings.map((ring, i) => (
                <polygon key={i} points={points(ring)} />
              ))}
              {Array.from({ length: form.vertices }, (_, j) => (
                <g key={j}>
                  <polyline
                    className="form-spine"
                    points={points(form.rings.map((ring) => ring[j]))}
                  />
                  <polyline
                    className="form-diagonal"
                    points={points(
                      form.rings.map(
                        (ring, i) =>
                          ring[(j + Math.floor(i / 3)) % form.vertices],
                      ),
                    )}
                  />
                </g>
              ))}
              {[0, Math.floor(form.vertices / 2)].map((j) => (
                <polyline
                  key={`current-${j}`}
                  className="form-current"
                  pathLength="1"
                  points={points(form.rings.map((ring) => ring[j]))}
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
