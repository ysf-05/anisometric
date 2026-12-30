/** Every catalogued compound on two property axes. Canvas for the crowd, SVG for the reading. */
import {
  useCallback,
  useEffect,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { axis, namedRows } from "../../data/atlas";
import type { Atlas, AxisId, AxisSpec } from "../../data/atlas";
import { ticksFor } from "./scale";
import { Formula } from "../ui";
import type { Theme } from "../../brand";

const pad = { left: 62, right: 18, top: 16, bottom: 50 };
type Domain = [number, number];
type View = { x: Domain; y: Domain };

const to = (spec: AxisSpec, v: number) => (spec.log ? Math.log10(v) : v);
const from = (spec: AxisSpec, v: number) => (spec.log ? 10 ** v : v);

/** A robust range: the crowd fills the frame and a few outliers do not flatten it. */
export function fullDomain(
  values: Float32Array,
  spec: AxisSpec,
  rows?: Uint32Array,
): Domain {
  const usable: number[] = [];
  const step = Math.max(1, Math.floor((rows?.length ?? values.length) / 8000));
  for (let k = 0; k < (rows?.length ?? values.length); k += step) {
    const v = values[rows ? rows[k] : k];
    if (Number.isFinite(v) && (!spec.log || v > 0)) usable.push(to(spec, v));
  }
  if (!usable.length) return spec.log ? [0, 3] : [0, 1];
  usable.sort((a, b) => a - b);
  const at = (q: number) =>
    usable[Math.min(usable.length - 1, Math.floor(q * usable.length))];
  let low = at(0.002),
    high = at(0.998);
  if (!spec.log && low >= 0) low = 0;
  if (high - low < 1e-6) {
    low -= 0.5;
    high += 0.5;
  }
  const margin = (high - low) * 0.04;
  return [low - margin, high + margin];
}

export default function PropertyMap({
  data,
  matches,
  x,
  y,
  selected,
  onSelect,
  theme,
  band,
}: {
  data: Atlas;
  matches: Uint32Array;
  x: AxisId;
  y: AxisId;
  selected: number | null;
  onSelect: (row: number) => void;
  theme: Theme;
  /** Target window on either axis, drawn behind the points. */
  band: {
    x?: { min?: number; max?: number };
    y?: { min?: number; max?: number };
  };
}) {
  const frame = useRef<HTMLDivElement>(null),
    canvas = useRef<HTMLCanvasElement>(null);
  const [size, setSize] = useState({ width: 720, height: 480 });
  const sx = axis(x),
    sy = axis(y);
  const home = useMemo<View>(
    () => ({
      x: fullDomain(data.values[x], sx),
      y: fullDomain(data.values[y], sy),
    }),
    [data, x, y],
  );
  const [view, setView] = useState<View>(home);
  useEffect(() => setView(home), [home]);
  const [hover, setHover] = useState<number | null>(null);
  const drag = useRef<{
    px: number;
    py: number;
    view: View;
    moved: boolean;
  } | null>(null);

  useLayoutEffect(() => {
    const element = frame.current;
    if (!element) return;
    const measure = () => {
      const width = element.clientWidth;
      setSize({
        width,
        height: Math.round(Math.min(560, Math.max(330, width * 0.62))),
      });
    };
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  const inner = {
    width: size.width - pad.left - pad.right,
    height: size.height - pad.top - pad.bottom,
  };
  const place = useCallback(
    (row: number): [number, number] | null => {
      const a = data.values[x][row],
        b = data.values[y][row];
      if (!Number.isFinite(a) || !Number.isFinite(b)) return null;
      if ((sx.log && a <= 0) || (sy.log && b <= 0)) return null;
      return [
        pad.left +
          ((to(sx, a) - view.x[0]) / (view.x[1] - view.x[0])) * inner.width,
        pad.top +
          (1 - (to(sy, b) - view.y[0]) / (view.y[1] - view.y[0])) *
            inner.height,
      ];
    },
    [data, x, y, view, inner.width, inner.height],
  );
  const inside = (p: [number, number]) =>
    p[0] >= pad.left &&
    p[0] <= pad.left + inner.width &&
    p[1] >= pad.top &&
    p[1] <= pad.top + inner.height;

  /** Matching points in 24 px cells, so pointing stays instant with 50,000 of them. */
  const cells = useMemo(() => {
    const grid = new Map<number, number[]>();
    for (const row of matches) {
      const p = place(row);
      if (!p || !inside(p)) continue;
      const key = Math.floor(p[0] / 24) * 1000 + Math.floor(p[1] / 24);
      const cell = grid.get(key);
      if (cell) cell.push(row);
      else grid.set(key, [row]);
    }
    return grid;
  }, [matches, place]);
  const nearest = (px: number, py: number) => {
    let best: number | null = null,
      reach = 18 * 18;
    const cx = Math.floor(px / 24),
      cy = Math.floor(py / 24);
    for (let i = cx - 1; i <= cx + 1; i++)
      for (let j = cy - 1; j <= cy + 1; j++)
        for (const row of cells.get(i * 1000 + j) ?? []) {
          const p = place(row)!;
          const d = (p[0] - px) ** 2 + (p[1] - py) ** 2;
          if (d < reach) {
            reach = d;
            best = row;
          }
        }
    return best;
  };

  useEffect(() => {
    const element = canvas.current,
      context = element?.getContext("2d");
    if (!element || !context) return;
    const ratio = Math.min(2, window.devicePixelRatio || 1);
    element.width = size.width * ratio;
    element.height = size.height * ratio;
    context.setTransform(ratio, 0, 0, ratio, 0, 0);
    context.clearRect(0, 0, size.width, size.height);
    const style = getComputedStyle(element);
    context.save();
    context.beginPath();
    context.rect(pad.left, pad.top, inner.width, inner.height);
    context.clip();
    const all = matches.length === data.rows;
    if (!all) {
      context.fillStyle = style.getPropertyValue("--map-rest");
      const step = data.rows > 20000 ? 2 : 1;
      for (let row = 0; row < data.rows; row += step) {
        const p = place(row);
        if (p) context.fillRect(p[0] - 0.75, p[1] - 0.75, 1.5, 1.5);
      }
    }
    const crowd = matches.length;
    const radius =
      crowd > 20000 ? 1 : crowd > 4000 ? 1.5 : crowd > 600 ? 2.2 : 3.2;
    context.globalAlpha = crowd > 20000 ? 0.34 : crowd > 4000 ? 0.5 : 0.78;
    context.fillStyle = style.getPropertyValue("--map-hit");
    if (radius <= 1.5)
      for (const row of matches) {
        const p = place(row);
        if (p)
          context.fillRect(
            p[0] - radius,
            p[1] - radius,
            radius * 2,
            radius * 2,
          );
      }
    else
      for (const row of matches) {
        const p = place(row);
        if (!p) continue;
        context.beginPath();
        context.arc(p[0], p[1], radius, 0, 7);
        context.fill();
      }
    context.restore();
  }, [data, matches, place, size, theme]);

  const zoom = (factor: number, px?: number, py?: number) =>
    setView((v) => {
      const fx = px === undefined ? 0.5 : (px - pad.left) / inner.width,
        fy = py === undefined ? 0.5 : 1 - (py - pad.top) / inner.height;
      const cx = v.x[0] + fx * (v.x[1] - v.x[0]),
        cy = v.y[0] + fy * (v.y[1] - v.y[0]);
      const limit = (home.x[1] - home.x[0]) / ((v.x[1] - v.x[0]) * factor);
      if (limit > 60) return v;
      if (limit < 1) return home;
      return {
        x: [cx - (cx - v.x[0]) * factor, cx + (v.x[1] - cx) * factor],
        y: [cy - (cy - v.y[0]) * factor, cy + (v.y[1] - cy) * factor],
      };
    });
  const zoomRef = useRef(zoom);
  zoomRef.current = zoom;
  useEffect(() => {
    const element = frame.current;
    if (!element) return;
    // Zoom only with a modifier or pinch, so the page itself still scrolls.
    const wheel = (event: WheelEvent) => {
      if (!event.ctrlKey && !event.metaKey) return;
      event.preventDefault();
      const box = element.getBoundingClientRect();
      zoomRef.current(
        Math.exp(Math.max(-60, Math.min(60, event.deltaY)) * 0.006),
        event.clientX - box.left,
        event.clientY - box.top,
      );
    };
    element.addEventListener("wheel", wheel, { passive: false });
    return () => element.removeEventListener("wheel", wheel);
  }, []);

  const xTicks = ticksFor(view.x, sx.log, inner.width / 90),
    yTicks = ticksFor(view.y, sy.log, inner.height / 60);
  const px = (v: number) =>
    pad.left + ((v - view.x[0]) / (view.x[1] - view.x[0])) * inner.width;
  const py = (v: number) =>
    pad.top + (1 - (v - view.y[0]) / (view.y[1] - view.y[0])) * inner.height;
  const clampX = (v: number) =>
    Math.max(pad.left, Math.min(pad.left + inner.width, v));
  const clampY = (v: number) =>
    Math.max(pad.top, Math.min(pad.top + inner.height, v));
  const window_ = {
    left:
      band.x?.min !== undefined
        ? clampX(px(to(sx, Math.max(band.x.min, sx.log ? 1e-3 : -Infinity))))
        : pad.left,
    right:
      band.x?.max !== undefined
        ? clampX(px(to(sx, band.x.max)))
        : pad.left + inner.width,
    top: band.y?.max !== undefined ? clampY(py(to(sy, band.y.max))) : pad.top,
    bottom:
      band.y?.min !== undefined
        ? clampY(py(to(sy, Math.max(band.y.min, sy.log ? 1e-3 : -Infinity))))
        : pad.top + inner.height,
  };
  const hasBand = [band.x?.min, band.x?.max, band.y?.min, band.y?.max].some(
    (v) => v !== undefined,
  );
  const marker = (row: number | null) => {
    const p = row === null ? null : place(row);
    return p && inside(p) ? p : null;
  };
  const chosen = marker(selected),
    pointed = marker(hover);
  const card = pointed ?? null;
  const zoomed = view !== home;
  const names = useMemo(() => namedRows(data, matches), [data, matches]);
  /** Labels that fit without touching each other, in order of importance. */
  const labels = useMemo(() => {
    const kept: { row: number; x: number; y: number; left: boolean }[] = [];
    const boxes: [number, number, number, number][] = [];
    for (const row of names) {
      if (row === selected) continue;
      const p = place(row);
      if (!p || !inside(p)) continue;
      const width = data.formula[row].length * 7.4 + 12;
      const left = p[0] + width > pad.left + inner.width;
      const box: [number, number, number, number] = left
        ? [p[0] - width, p[1] - 9, p[0] + 5, p[1] + 9]
        : [p[0] - 5, p[1] - 9, p[0] + width, p[1] + 9];
      if (
        boxes.some(
          (b) =>
            box[0] < b[2] && box[2] > b[0] && box[1] < b[3] && box[3] > b[1],
        )
      )
        continue;
      boxes.push(box);
      kept.push({ row, x: p[0], y: p[1], left });
    }
    return kept;
  }, [names, place, selected]);
  return (
    <div className="property-map">
      <div
        ref={frame}
        className="map-frame"
        style={{ height: size.height }}
        onPointerDown={(e) => {
          if ((e.target as Element).closest("button")) return;
          drag.current = { px: e.clientX, py: e.clientY, view, moved: false };
          if (e.pointerType === "mouse")
            e.currentTarget.setPointerCapture(e.pointerId);
        }}
        onPointerMove={(e) => {
          const box = e.currentTarget.getBoundingClientRect();
          const start = drag.current;
          if (start && e.pointerType === "mouse") {
            const dx = e.clientX - start.px,
              dy = e.clientY - start.py;
            if (start.moved || Math.hypot(dx, dy) > 4) {
              start.moved = true;
              setHover(null);
              const wx =
                  ((start.view.x[1] - start.view.x[0]) * dx) / inner.width,
                wy = ((start.view.y[1] - start.view.y[0]) * dy) / inner.height;
              setView({
                x: [start.view.x[0] - wx, start.view.x[1] - wx],
                y: [start.view.y[0] + wy, start.view.y[1] + wy],
              });
              return;
            }
          }
          setHover(nearest(e.clientX - box.left, e.clientY - box.top));
        }}
        onPointerUp={(e) => {
          const start = drag.current;
          drag.current = null;
          if (!start || start.moved) return;
          const box = e.currentTarget.getBoundingClientRect();
          const row = nearest(e.clientX - box.left, e.clientY - box.top);
          if (row !== null) onSelect(row);
        }}
        onPointerLeave={() => setHover(null)}
        onPointerCancel={() => (drag.current = null)}
      >
        <canvas
          ref={canvas}
          style={{ width: size.width, height: size.height }}
          role="img"
          aria-label={`${matches.length.toLocaleString("en")} of ${data.rows.toLocaleString("en")} compounds plotted by ${sx.label} and ${sy.label}. The table below lists the same compounds.`}
        />
        <svg
          viewBox={`0 0 ${size.width} ${size.height}`}
          width={size.width}
          height={size.height}
          aria-hidden="true"
        >
          {hasBand && (
            <rect
              className="map-band"
              x={window_.left}
              y={window_.top}
              width={Math.max(0, window_.right - window_.left)}
              height={Math.max(0, window_.bottom - window_.top)}
            />
          )}
          {xTicks.map((t) => (
            <g key={t.at}>
              <path
                className="map-grid"
                d={`M${px(t.at)} ${pad.top}V${pad.top + inner.height}`}
              />
              <text
                x={px(t.at)}
                y={pad.top + inner.height + 18}
                textAnchor="middle"
              >
                {t.text}
              </text>
            </g>
          ))}
          {yTicks.map((t) => (
            <g key={t.at}>
              <path
                className="map-grid"
                d={`M${pad.left} ${py(t.at)}H${pad.left + inner.width}`}
              />
              <text x={pad.left - 9} y={py(t.at) + 4} textAnchor="end">
                {t.text}
              </text>
            </g>
          ))}
          <text
            className="map-title"
            x={pad.left + inner.width / 2}
            y={size.height - 8}
            textAnchor="middle"
          >
            {sx.label} ({sx.units})
          </text>
          <text
            className="map-title"
            transform={`translate(14 ${pad.top + inner.height / 2}) rotate(-90)`}
            textAnchor="middle"
          >
            {sy.label} ({sy.units})
          </text>
          {labels.map((l) => (
            <g key={l.row} className="map-name">
              <circle cx={l.x} cy={l.y} r="3.4" />
              <text
                x={l.left ? l.x - 8 : l.x + 8}
                y={l.y + 4}
                textAnchor={l.left ? "end" : "start"}
              >
                {data.formula[l.row].replace(/\d/g, (d) =>
                  String.fromCharCode(0x2080 + Number(d)),
                )}
              </text>
            </g>
          ))}
          {chosen && (
            <g className="map-chosen">
              <circle cx={chosen[0]} cy={chosen[1]} r="9" />
              <circle cx={chosen[0]} cy={chosen[1]} r="3.5" />
            </g>
          )}
          {pointed && (
            <circle
              className="map-pointed"
              cx={pointed[0]}
              cy={pointed[1]}
              r="7"
            />
          )}
        </svg>
        {card && hover !== null && (
          <div
            className="map-card"
            style={{
              left: Math.min(size.width - 190, Math.max(4, card[0] + 14)),
              top: Math.max(
                4,
                card[1] > size.height - 110 ? card[1] - 92 : card[1] + 12,
              ),
            }}
          >
            <b>
              <Formula value={data.formula[hover]} />
            </b>
            <span>
              {sx.short} {data.values[x][hover].toFixed(sx.digits)} {sx.units}
            </span>
            <span>
              {sy.short} {data.values[y][hover].toFixed(sy.digits)} {sy.units}
            </span>
          </div>
        )}
      </div>
      <div className="map-tools">
        <span>
          Select a point to open it. Drag to move, or hold Ctrl or ⌘ and scroll
          to zoom.
        </span>
        <div role="group" aria-label="Zoom">
          <button
            type="button"
            onClick={() => zoom(1.5)}
            disabled={!zoomed}
            aria-label="Zoom out"
          >
            −
          </button>
          <button type="button" onClick={() => zoom(0.66)} aria-label="Zoom in">
            +
          </button>
          <button
            type="button"
            onClick={() => setView(home)}
            disabled={!zoomed}
          >
            Reset
          </button>
        </div>
      </div>
    </div>
  );
}
export { from as fromScale };
