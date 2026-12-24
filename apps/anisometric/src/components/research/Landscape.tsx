/**
 * The chemical landscape: Version 2 training compositions in the Version 2
 * display PCA, aggregated into cells of at least five compositions (smaller
 * cells are withheld and drawn flat). Height = log density; optional colour =
 * cell median of the reported property. Live user compositions are placed at
 * their genuine service coordinates. A display projection, not a reliability
 * map and not individual materials.
 */
import { useEffect, useMemo, useRef, useState } from "react";
import type { Landscape as LandscapeData } from "../../data/research";

export type Overlay = {
  id: string;
  label: string;
  x: number;
  y: number;
  value?: number | null;
  tone?: "query" | "related";
};

const W = 960,
  H = 560;

function ramp(t: number) {
  // Single-hue sequential ramp from the paper ground to the chart ink.
  const p = Math.round(18 + Math.max(0, Math.min(1, t)) * 82);
  return `color-mix(in srgb, var(--chart) ${p}%, var(--bg))`;
}

export default function Landscape({
  data,
  mode,
  units,
  overlay = [],
  motion = true,
  label,
  valueMax,
  onFocusCell,
  decorative = false,
  featured = false,
}: {
  /** Ornamental use (hero): hidden from assistive technology, not focusable. */
  decorative?: boolean;
  featured?: boolean;
  data: LandscapeData;
  mode: "density" | "median";
  units: string;
  overlay?: Overlay[];
  motion?: boolean;
  label: string;
  valueMax: number;
  onFocusCell?: (cell: { n: number; median: number } | null) => void;
}) {
  const G = data.grid;
  const [yaw, setYaw] = useState(-0.62);
  const [position, setPosition] = useState(0);
  const [manual, setManual] = useState(false);
  const ordered = useMemo(
    () => [...data.cells].sort((a, b) => b.n - a.n),
    [data],
  );
  const sample = ordered[position % ordered.length];
  const [pitch, setPitch] = useState(0.98);
  const [hover, setHover] = useState<{
    sx: number;
    sy: number;
    n: number;
    median: number;
  } | null>(null);
  const [dragging, setDragging] = useState(false);
  const [reduced, setReduced] = useState(false);
  const [visible, setVisible] = useState(true);
  const drag = useRef<{
    x: number;
    y: number;
    yaw: number;
    pitch: number;
  } | null>(null);
  const svg = useRef<SVGSVGElement>(null);

  const cells = useMemo(() => {
    const map = new Map<string, LandscapeData["cells"][number]>();
    for (const c of data.cells) map.set(`${c.x},${c.y}`, c);
    return map;
  }, [data]);
  const maxN = useMemo(() => Math.max(...data.cells.map((c) => c.n)), [data]);
  // Display smoothing: a 3 × 3 weighted average of log density over published
  // cells (withheld cells count as zero). Values remain aggregate-only.
  const heights = useMemo(() => {
    const raw = (i: number, j: number) => {
      const c = cells.get(`${i},${j}`);
      return c ? Math.log1p(c.n) / Math.log1p(maxN) : 0;
    };
    const out: number[][] = [];
    for (let i = 0; i < G; i++) {
      out.push([]);
      for (let j = 0; j < G; j++) {
        let sum = 0,
          weight = 0;
        for (let di = -1; di <= 1; di++)
          for (let dj = -1; dj <= 1; dj++) {
            const a = i + di,
              b = j + dj;
            if (a < 0 || b < 0 || a >= G || b >= G) continue;
            const w = di === 0 && dj === 0 ? 4 : di === 0 || dj === 0 ? 2 : 1;
            sum += w * raw(a, b);
            weight += w;
          }
        out[i].push(sum / weight);
      }
    }
    const peak = Math.max(...out.flat()) || 1;
    return out.map((row) => row.map((v) => v / peak));
  }, [cells, maxN, G]);
  const height = (i: number, j: number) => heights[i]?.[j] ?? 0;

  useEffect(() => {
    const media = window.matchMedia("(prefers-reduced-motion: reduce)");
    const update = () => setReduced(media.matches);
    update();
    media.addEventListener("change", update);
    const observer = new IntersectionObserver(([entry]) =>
      setVisible(entry.isIntersecting),
    );
    if (svg.current) observer.observe(svg.current);
    return () => {
      media.removeEventListener("change", update);
      observer.disconnect();
    };
  }, []);
  useEffect(() => {
    if (manual || !motion || reduced || !visible || dragging) return;
    let frame = 0,
      last = performance.now();
    const tick = (now: number) => {
      // Idle rotation has a small frame budget. Direct input remains uncapped.
      if (now - last >= 32 && !drag.current && !document.hidden) {
        const dt = Math.min(64, now - last);
        last = now;
        setYaw((y) => y + dt * 0.00007);
      }
      frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [motion, reduced, visible, manual, dragging]);

  const scale = 520 / G;
  const cosYaw = Math.cos(yaw),
    sinYaw = Math.sin(yaw),
    cosPitch = Math.cos(pitch),
    sinPitch = Math.sin(pitch);
  const project = (i: number, j: number, z: number) => {
    const u = (i - (G - 1) / 2) * scale,
      v = (j - (G - 1) / 2) * scale;
    const x = u * cosYaw - v * sinYaw,
      y = u * sinYaw + v * cosYaw;
    return [W / 2 + x, H / 2 + 40 + y * cosPitch - z * 210 * sinPitch] as const;
  };
  const vertex = (i: number, j: number) => project(i, j, height(i, j));
  // Batch equal ink into one path. Keep vertex positions and probe counts exact.
  // Colour and adjacency are properties of the data, independent of the camera.
  const edges = useMemo(() => {
    const groups = new Map<string, [number, number][]>();
    for (let i = 0; i < G; i++)
      for (let j = 0; j < G; j++)
        for (const [di, dj] of [
          [1, 0],
          [0, 1],
        ]) {
          const a = i + di,
            b = j + dj;
          if (a >= G || b >= G) continue;
          const c1 = cells.get(`${i},${j}`),
            c2 = cells.get(`${a},${b}`);
          const present =
            c1 || c2 || height(i, j) > 0.04 || height(a, b) > 0.04;
          let stroke =
            "color-mix(in srgb, var(--line-strong) 45%, transparent)";
          if (present) {
            if (mode === "density") {
              const t = (height(i, j) + height(a, b)) / 2;
              stroke = ramp(0.25 + t * 0.75);
            } else {
              const m = [c1?.median, c2?.median].filter(
                (v): v is number => v !== undefined,
              );
              stroke = m.length
                ? ramp(
                    Math.min(
                      1,
                      m.reduce((s, v) => s + v, 0) / m.length / valueMax,
                    ),
                  )
                : "color-mix(in srgb, var(--line-strong) 60%, transparent)";
            }
          }
          const key = (present ? "2" : "0.8") + "|" + stroke;
          if (!groups.has(key)) groups.set(key, []);
          groups.get(key)!.push([i * G + j, a * G + b]);
        }
    return groups;
  }, [cells, heights, mode, valueMax, G]);
  const paths = useMemo(() => {
    // Each grid vertex is shared by up to four edges. Project and round it once.
    const points = Array.from({ length: G * G }, (_, index) => {
      const [x, y] = vertex(Math.floor(index / G), index % G);
      return x.toFixed(1) + " " + y.toFixed(1);
    });
    return Array.from(edges, ([key, segments]) => {
      const [width, stroke] = key.split("|");
      return (
        <path
          key={key}
          d={segments
            .map(([a, b]) => "M" + points[a] + "L" + points[b])
            .join("")}
          style={{ stroke }}
          strokeWidth={width}
        />
      );
    });
  }, [edges, heights, yaw, pitch, G]);
  const [sx, sy] = vertex(sample.x, sample.y);
  const readout = hover ?? sample;
  // Bound the orbit across all yaw angles so the viewport stays fixed while turning.
  const frame = useMemo(() => {
    const radius = (Math.SQRT2 * scale * (G - 1)) / 2;
    const top = Math.min(
      28,
      ...heights.flatMap((column, i) =>
        column.map(
          (z, j) =>
            H / 2 +
            30 -
            Math.hypot(i - (G - 1) / 2, j - (G - 1) / 2) *
              scale *
              Math.cos(pitch) -
            210 * z * Math.sin(pitch),
        ),
      ),
    );
    const bottom = Math.max(H, H / 2 + 54 + radius * Math.cos(pitch));
    return overlay.length
      ? [0, top - 70, W, bottom - top + 100]
      : [100, top, 760, bottom - top];
  }, [G, heights, pitch, scale, overlay.length]);
  const toGrid = (o: Overlay) => [
    ((o.x - data.x_range[0]) / (data.x_range[1] - data.x_range[0])) * G - 0.5,
    ((o.y - data.y_range[0]) / (data.y_range[1] - data.y_range[0])) * G - 0.5,
  ];
  const marks = overlay.map((o) => {
    const [gi, gj] = toGrid(o);
    const inside = gi >= 0 && gj >= 0 && gi <= G - 1 && gj <= G - 1;
    const ci = Math.max(0, Math.min(G - 1, Math.round(gi))),
      cj = Math.max(0, Math.min(G - 1, Math.round(gj)));
    const z = height(ci, cj);
    const top = project(
      Math.max(-1, Math.min(G, gi)),
      Math.max(-1, Math.min(G, gj)),
      z + 0.32,
    );
    const base = project(
      Math.max(-1, Math.min(G, gi)),
      Math.max(-1, Math.min(G, gj)),
      z,
    );
    return { o, top, base, inside };
  });

  // Labels are placed top to bottom; one that would overprint an earlier
  // label steps down a line, and flips left at the right edge.
  const placed: { x0: number; x1: number; y: number }[] = [];
  const labels = new Map<
    string,
    { x: number; y: number; anchor: "start" | "end"; text: string }
  >();
  for (const { o, top } of [...marks].sort((a, b) => a.top[1] - b.top[1])) {
    const text =
      o.label +
      (o.value != null
        ? ` · ${o.value.toFixed(units === "K" ? 1 : 2)} ${units}`
        : "");
    const width = text.length * 8 + 6;
    const flip = top[0] + 10 + width > W - 4;
    const x0 = flip ? top[0] - 10 - width : top[0] + 10;
    let y = Math.max(14, top[1] + 4);
    for (let tries = 0; tries < 12; tries++) {
      const hit = placed.find(
        (b) => x0 < b.x1 && x0 + width > b.x0 && Math.abs(b.y - y) < 17,
      );
      if (!hit) break;
      y = hit.y + 17;
    }
    placed.push({ x0, x1: x0 + width, y });
    labels.set(o.id, {
      x: flip ? top[0] - 10 : top[0] + 10,
      y,
      anchor: flip ? "end" : "start",
      text,
    });
  }

  function place(event: React.PointerEvent<SVGSVGElement>) {
    const point = new DOMPoint(event.clientX, event.clientY).matrixTransform(
      svg.current!.getScreenCTM()!.inverse(),
    );
    return [point.x, point.y] as const;
  }
  function probe(px: number, py: number) {
    let best: typeof hover = null,
      distance = 26 * 26;
    for (const c of data.cells) {
      const [sx, sy] = vertex(c.x, c.y);
      const d = (sx - px) ** 2 + (sy - py) ** 2;
      if (d < distance) {
        distance = d;
        best = { sx, sy, n: c.n, median: c.median };
      }
    }
    if (
      best?.sx === hover?.sx &&
      best?.sy === hover?.sy &&
      best?.n === hover?.n &&
      best?.median === hover?.median
    )
      return;
    setHover(best);
    onFocusCell?.(best ? { n: best.n, median: best.median } : null);
  }
  function clearProbe() {
    setHover(null);
    onFocusCell?.(null);
  }
  function pointer(event: React.PointerEvent<SVGSVGElement>) {
    const [px, py] = place(event);
    if (drag.current) {
      setYaw(drag.current.yaw + (px - drag.current.x) * 0.008);
      setPitch(
        Math.max(
          0.45,
          Math.min(1.35, drag.current.pitch + (py - drag.current.y) * 0.004),
        ),
      );
      return;
    }
    probe(px, py);
  }
  function release(event: React.PointerEvent<SVGSVGElement>, inside: boolean) {
    if (!drag.current) return;
    drag.current = null;
    setDragging(false);
    // The surface has turned: probe again where the pointer is now.
    if (inside) probe(...place(event));
  }

  return (
    <figure className="landscape">
      <svg
        ref={svg}
        className={dragging ? "dragging" : undefined}
        viewBox={frame.join(" ")}
        role={decorative ? undefined : "img"}
        aria-hidden={decorative || undefined}
        aria-label={
          decorative
            ? undefined
            : `${label}. ${data.cells.length} published cells covering ${data.in_range.toLocaleString()} training compositions. Drag or use arrow keys to rotate.`
        }
        tabIndex={decorative ? -1 : 0}
        onPointerDown={(event) => {
          setManual(true);
          const [x, y] = place(event);
          drag.current = { x, y, yaw, pitch };
          setDragging(true);
          clearProbe();
          svg.current?.setPointerCapture?.(event.pointerId);
        }}
        onPointerMove={pointer}
        onPointerUp={(event) => release(event, true)}
        onPointerCancel={(event) => release(event, false)}
        onLostPointerCapture={(event) => release(event, false)}
        onPointerLeave={() => {
          if (!drag.current) clearProbe();
        }}
        onKeyDown={(event) => {
          if (event.key === "ArrowLeft") setYaw((y) => y - 0.12);
          else if (event.key === "ArrowRight") setYaw((y) => y + 0.12);
          else if (event.key === "ArrowUp")
            setPitch((p) => Math.max(0.45, p - 0.08));
          else if (event.key === "ArrowDown")
            setPitch((p) => Math.min(1.35, p + 0.08));
          else return;
          setManual(true);
          clearProbe();
          event.preventDefault();
        }}
      >
        <g className="landscape-surface">{paths}</g>
        {featured && !hover && !dragging && (
          <g className="terrain-pin" aria-hidden="true">
            <path
              d={`M${sx} ${sy}v-52`}
              stroke="currentColor"
              strokeDasharray="4 4"
            />
            <circle
              cx={sx}
              cy={sy}
              r={13}
              fill="var(--surface)"
              stroke="var(--accent)"
              strokeWidth="2"
            />
            <circle cx={sx} cy={sy} r={6} fill="var(--accent)" />
          </g>
        )}
        {marks.map(({ o, top, base, inside }) => (
          <g
            key={o.id}
            className={`landscape-mark ${o.tone ?? "query"} ${inside ? "" : "outside"}`}
          >
            <path d={`M${base[0]} ${base[1]}L${top[0]} ${top[1]}`} />
            <circle cx={top[0]} cy={top[1]} r={o.tone === "related" ? 4 : 6} />
            <text
              x={labels.get(o.id)!.x}
              y={labels.get(o.id)!.y}
              textAnchor={labels.get(o.id)!.anchor}
            >
              {labels.get(o.id)!.text}
            </text>
          </g>
        ))}
        {hover && !dragging && (
          <g className="landscape-probe" pointerEvents="none">
            <circle cx={hover.sx} cy={hover.sy} r="5" />
          </g>
        )}
      </svg>
      {!featured && hover && !dragging && (
        <p className="landscape-tip" role="status">
          {hover.n.toLocaleString()} training compositions · median{" "}
          {hover.median.toFixed(units === "K" ? 1 : 2)} {units}
        </p>
      )}
      {featured && (
        <figcaption className="terrain-caption">
          <div className="terrain-control">
            <button
              aria-label="Previous training cell"
              onClick={() => {
                clearProbe();
                setPosition((position + ordered.length - 1) % ordered.length);
              }}
            >
              ←
            </button>
            <span aria-live="polite">
              <strong>{readout.n.toLocaleString("en")} compositions</strong> ·
              median {readout.median.toFixed(units === "K" ? 1 : 2)} {units}
            </span>
            <button
              aria-label="Next training cell"
              onClick={() => {
                clearProbe();
                setPosition((position + 1) % ordered.length);
              }}
            >
              →
            </button>
          </div>
          <span>Drag to rotate · Use arrows to browse cells</span>
        </figcaption>
      )}
    </figure>
  );
}
