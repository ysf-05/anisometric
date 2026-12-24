import { useEffect, useMemo, useRef, useState } from "react";
import type { CSSProperties, PointerEvent } from "react";
import type { ProjectionResponse } from "../../data/exploration";
import type { Landscape } from "../../data/research";
import { Button } from "../ui";

import type { Dispatch, SetStateAction } from "react";
import type { ExplorationMemory } from "../../data/projects";

type Point = ProjectionResponse["points"][number];
export default function ProjectionView({
  memory,
  setMemory,
  projection,
  landscape,
  visibleIds,
  selected,
  shortlisted,
  label,
  onSelect,
}: {
  memory: ExplorationMemory;
  setMemory: Dispatch<SetStateAction<ExplorationMemory>>;
  projection: ProjectionResponse;
  landscape?: Landscape;
  visibleIds: Set<string>;
  selected: string | null;
  shortlisted: Set<string>;
  label: (point: Point) => string;
  onSelect: (point: Point) => void;
}) {
  // Pan locally. Persist only the final camera so the rest of the project
  // (including saved-state comparisons) does no work during the gesture.
  type Camera = ExplorationMemory["camera"];
  const [preview, setPreview] = useState<Camera | null>(null);
  const camera = preview ?? memory.camera;
  // Version 2 has no ensemble spread, so it can only be coloured by the prediction.
  const spread = projection.points.some((p) => p.ensemble_sd !== null);
  const colour = spread ? memory.colour : "property";
  const setCamera = (
    update:
      | ExplorationMemory["camera"]
      | ((c: ExplorationMemory["camera"]) => ExplorationMemory["camera"]),
  ) =>
    setMemory((c) => ({
      ...c,
      camera: typeof update === "function" ? update(c.camera) : update,
    }));
  const setColour = (colour: ExplorationMemory["colour"]) =>
    setMemory((c) => ({ ...c, colour }));
  const [hover, setHover] = useState<Point | null>(null);
  const drag = useRef<{
    id: number;
    x: number;
    y: number;
    startX: number;
    startY: number;
    scaleX: number;
    scaleY: number;
    latest?: Camera;
  } | null>(null);
  function finishPan(event: PointerEvent<SVGSVGElement>) {
    const current = drag.current;
    if (!current || current.id !== event.pointerId) return;
    drag.current = null;
    setPreview(null);
    if (current.latest) setCamera(current.latest);
  }
  const all = projection.points,
    visible = all.filter((point) => visibleIds.has(point.canonical_id));
  const xs = all.map((p) => p.coordinates[0]),
    ys = all.map((p) => p.coordinates[1]);
  let xmin = landscape
    ? Math.min(...xs, landscape.x_range[0])
    : Math.min(...xs);
  let xmax = landscape
    ? Math.max(...xs, landscape.x_range[1])
    : Math.max(...xs);
  let ymin = landscape
    ? Math.min(...ys, landscape.y_range[0])
    : Math.min(...ys);
  let ymax = landscape
    ? Math.max(...ys, landscape.y_range[1])
    : Math.max(...ys);
  const xSpan = xmax - xmin;
  const ySpan = ymax - ymin;
  if (landscape && xSpan > 0) {
    xmin -= xSpan * 0.05;
    xmax += xSpan * 0.05;
  } else if (xSpan === 0) {
    const pad = Math.max(Math.abs(xmin) * 0.05, 0.5);
    xmin -= pad;
    xmax += pad;
  }
  if (landscape && ySpan > 0) {
    ymin -= ySpan * 0.05;
    ymax += ySpan * 0.05;
  } else if (ySpan === 0) {
    const pad = Math.max(Math.abs(ymin) * 0.05, 0.5);
    ymin -= pad;
    ymax += pad;
  }
  const x = (value: number) => 70 + ((value - xmin) / (xmax - xmin)) * 760;
  const y = (value: number) => 440 - ((value - ymin) / (ymax - ymin)) * 370;
  const value = (point: Point) =>
    colour === "property" ? point.base_prediction : point.ensemble_sd;
  const values = all
    .map(value)
    .filter((n): n is number => n !== null && Number.isFinite(n));
  const low = Math.min(...values),
    high = Math.max(...values);
  const maxLandscapeCount = landscape
    ? Math.max(...landscape.cells.map((cell) => cell.n), 1)
    : 1;
  // The training grid does not change with camera, hover or lens position.
  const trainingCells = useMemo(() => {
    if (!landscape) return null;

    const cellWidth =
      (landscape.x_range[1] - landscape.x_range[0]) / landscape.grid;
    const cellHeight =
      (landscape.y_range[1] - landscape.y_range[0]) / landscape.grid;
    return landscape.cells.map((cell) => {
      const left = x(landscape.x_range[0] + cell.x * cellWidth);
      const right = x(landscape.x_range[0] + (cell.x + 1) * cellWidth);
      const top = y(landscape.y_range[0] + (cell.y + 1) * cellHeight);
      const bottom = y(landscape.y_range[0] + cell.y * cellHeight);
      const intensity =
        8 + (Math.log1p(cell.n) / Math.log1p(maxLandscapeCount)) * 37;
      return (
        <rect
          className="exploration-training-cell"
          key={`${cell.x}-${cell.y}`}
          x={left}
          y={top}
          width={right - left}
          height={bottom - top}
          style={
            {
              "--training-intensity": `${intensity}%`,
            } as CSSProperties
          }
          aria-hidden="true"
          pointerEvents="none"
        />
      );
    });
  }, [landscape, xmin, xmax, ymin, ymax, maxLandscapeCount]);
  const zoom = (factor: number) =>
    setCamera((c) => ({
      ...c,
      zoom: Math.max(0.5, Math.min(8, c.zoom * factor)),
    }));
  const pan = (dx: number, dy: number) =>
    setCamera((c) => ({ ...c, x: c.x + dx, y: c.y + dy }));
  // The lens is a display-space selection. Keep it outside the PCA transform
  // and test point centres against exactly the same camera used by the SVG.
  const [lens, setLens] = useState<{ x: number; y: number } | null>(null);
  const [radius, setRadius] = useState(82);
  const plot = useRef<SVGSVGElement>(null);
  const [compact, setCompact] = useState(false);
  useEffect(() => {
    const media = window.matchMedia("(max-width: 680px)");
    const update = () => setCompact(media.matches);
    update();
    media.addEventListener("change", update);
    return () => media.removeEventListener("change", update);
  }, []);
  const screen = (point: Point) => ({
    x: camera.x + 450 + (x(point.coordinates[0]) - 450) * camera.zoom,
    y: camera.y + 255 + (y(point.coordinates[1]) - 255) * camera.zoom,
  });
  function fitVisible() {
    if (!visible.length) return;
    const xs = visible.map((p) => x(p.coordinates[0]) - 450);
    const ys = visible.map((p) => y(p.coordinates[1]) - 255);
    const l = Math.min(...xs),
      r = Math.max(...xs),
      t = Math.min(...ys),
      b = Math.max(...ys);
    const factor = Math.min(8, 690 / (r - l || 1), 330 / (b - t || 1));
    setCamera({
      zoom: factor,
      x: (-(r + l) * factor) / 2,
      y: (-(t + b) * factor) / 2,
    });
  }
  // Only move labels, never the projected points. Suppress collisions at
  // dense locations. Every formula remains available in the row picker.
  const labels: { point: Point; x: number; y: number; width: number }[] = [];
  if (visible.length <= 12) {
    const points = visible.map((point) => ({ point, ...screen(point) }));
    points.sort(
      (a, b) =>
        Number(b.point.canonical_id === selected) -
        Number(a.point.canonical_id === selected),
    );
    const margin = compact ? 24 : 13;
    for (const item of points) {
      const width = label(item.point).length * (compact ? 19 : 10) + 4;
      for (const [dx, dy] of [
        [margin, 4],
        [-width - margin, 4],
        [margin, -margin],
        [margin, margin + 10],
        [-width - margin, -15],
        [-width - margin, 23],
      ]) {
        const x = item.x + dx,
          y = item.y + dy;
        if (
          item.x < 40 ||
          item.x > 860 ||
          item.y < 35 ||
          item.y > 465 ||
          x < 45 ||
          x + width > 855 ||
          y < 50 ||
          y > 458
        )
          continue;
        if (
          labels.some(
            (v) =>
              Math.abs(v.y - y) < (compact ? 36 : 21) &&
              x < v.x + v.width &&
              x + width > v.x,
          )
        )
          continue;
        if (
          points.some(
            (v) =>
              v.x > x - margin &&
              v.x < x + width + margin &&
              Math.abs(v.y - y + 5) < (compact ? 30 : 18),
          )
        )
          continue;
        labels.push({ point: item.point, x, y, width });
        break;
      }
    }
  }
  const inside = lens
    ? visible.filter((point) => {
        const p = screen(point);
        return (
          p.x >= 40 &&
          p.x <= 860 &&
          p.y >= 35 &&
          p.y <= 465 &&
          Math.hypot(p.x - lens.x, p.y - lens.y) <= radius
        );
      })
    : [];
  const position = (x: number, y: number) =>
    setLens({
      x: Math.max(40, Math.min(860, x)),
      y: Math.max(35, Math.min(465, y)),
    });
  function pointLens(e: PointerEvent<SVGSVGElement>) {
    const matrix = e.currentTarget.getScreenCTM();
    if (!matrix) return;
    const loc = new DOMPoint(e.clientX, e.clientY).matrixTransform(
      matrix.inverse(),
    );
    position(loc.x, loc.y);
  }
  function toggleLens() {
    if (lens) {
      setLens(null);
      return;
    }
    const point =
      visible.find((p) => p.canonical_id === selected) ?? visible[0];
    const start = point ? screen(point) : { x: 450, y: 255 };
    position(start.x, start.y);
    plot.current?.focus({ preventScroll: true });
  }
  if (!all.length)
    return <p role="status">No valid projection points were returned.</p>;
  return (
    <section
      className="live-projection"
      aria-label="Live chemical-space projection"
    >
      <div className="explore-toolbar">
        <label hidden={!spread}>
          Colour by
          <select
            aria-label="Projection colour"
            value={colour}
            onChange={(event) => setColour(event.target.value as typeof colour)}
          >
            <option value="property">Predicted value</option>
            {spread && <option value="sd">Model spread (ensemble SD)</option>}
          </select>
        </label>
        <button
          type="button"
          className="button secondary region-toggle"
          aria-pressed={!!lens}
          onClick={toggleLens}
        >
          Inspect region
        </button>
        <Button onClick={fitVisible} disabled={!visible.length}>
          Fit candidates
        </Button>
        <Button onClick={() => zoom(1.3)} label="Zoom projection in">
          +
        </Button>
        <Button onClick={() => zoom(1 / 1.3)} label="Zoom projection out">
          −
        </Button>
        <Button onClick={() => setCamera({ x: 0, y: 0, zoom: 1 })}>
          Reset projection
        </Button>
        <Button onClick={() => pan(35, 0)} label="Pan projection right">
          →
        </Button>
        <Button onClick={() => pan(-35, 0)} label="Pan projection left">
          ←
        </Button>
        <Button onClick={() => pan(0, -35)} label="Pan projection up">
          ↑
        </Button>
        <Button onClick={() => pan(0, 35)} label="Pan projection down">
          ↓
        </Button>
      </div>
      <div
        className="projection-legends"
        role="group"
        aria-label="Projection legends"
      >
        {landscape && (
          <div className="projection-training-key">
            <span className="projection-training-swatch" aria-hidden="true" />
            <span>Training density · 5+ compositions per cell</span>
          </div>
        )}
        {values.length > 0 && (
          <div className="projection-point-key">
            <span>
              Point colour ·{" "}
              {colour === "property" ? "predicted value" : "model spread"}
            </span>
            <div className="projection-point-scale">
              <span
                className="projection-point-gradient"
                aria-hidden="true"
                style={{
                  background:
                    high === low
                      ? "color-mix(in srgb, var(--accent) 65%, var(--surface))"
                      : "linear-gradient(to right, color-mix(in srgb, var(--accent) 30%, var(--surface)), color-mix(in srgb, var(--accent) 95%, var(--surface)))",
                }}
              />
              <span className="projection-point-range">
                <span>
                  Low {low.toPrecision(3)} {projection.units}
                </span>
                <span>
                  High {high.toPrecision(3)} {projection.units}
                </span>
              </span>
            </div>
          </div>
        )}
      </div>
      <p className="d-note">
        {!values.length && "No values available for this colour scale. "}
        {spread && "Ensemble SD shows model variability only. "}Solid ring ·
        selected &nbsp; Dashed ring · shortlisted
      </p>
      {lens && (
        <div className="lens-panel">
          <label>
            Lens size{" "}
            <input
              type="range"
              min="24"
              max="210"
              value={radius}
              onChange={(e) => setRadius(e.currentTarget.valueAsNumber)}
            />
          </label>
          <span id="lens-help">
            Tap or drag on the plot, or move the lens with arrow keys. Escape
            closes it. The circle measures screen distance only.
          </span>
        </div>
      )}
      <div className="projection-scroll">
        <svg
          ref={plot}
          data-inspecting={!!lens}
          aria-describedby={lens ? "lens-help" : undefined}
          viewBox="0 0 900 510"
          tabIndex={0}
          role="group"
          aria-label={
            lens
              ? "Display-only PCA candidate plot. Inspect region with arrow keys."
              : "Display-only PCA candidate plot. Arrow keys pan; plus/minus zoom; Home resets. Projection proximity is not confidence."
          }
          onKeyDown={(event) => {
            const shifts: Record<string, [number, number]> = {
              ArrowRight: [35, 0],
              ArrowLeft: [-35, 0],
              ArrowUp: [0, -35],
              ArrowDown: [0, 35],
            };
            if (lens && event.key === "Escape") {
              setLens(null);
              return;
            }
            if (event.target !== event.currentTarget) return;
            if (lens && shifts[event.key]) {
              event.preventDefault();
              const [dx, dy] = shifts[event.key];
              position(lens.x + dx / 3, lens.y + dy / 3);
              return;
            }
            if (shifts[event.key]) {
              event.preventDefault();
              pan(...shifts[event.key]);
            }
            if (["+", "="].includes(event.key)) zoom(1.3);
            if (event.key === "-") zoom(1 / 1.3);
            if (event.key === "Home") setCamera({ x: 0, y: 0, zoom: 1 });
          }}
          onPointerDown={(event) => {
            if (!event.isPrimary || event.button !== 0 || drag.current) return;
            if ((event.target as Element).closest("[data-candidate]")) return;
            if (lens) {
              event.currentTarget.setPointerCapture(event.pointerId);
              pointLens(event);
              return;
            }
            const rect = event.currentTarget.getBoundingClientRect();
            drag.current = {
              scaleX: 900 / rect.width,
              scaleY: 510 / rect.height,
              id: event.pointerId,
              x: event.clientX,
              y: event.clientY,
              startX: camera.x,
              startY: camera.y,
            };
            event.currentTarget.setPointerCapture(event.pointerId);
          }}
          onPointerMove={(event) => {
            if (
              lens &&
              event.currentTarget.hasPointerCapture(event.pointerId)
            ) {
              pointLens(event);
              return;
            }
            const start = drag.current;
            if (!start || start.id !== event.pointerId) return;
            if (
              !(event.buttons & 1) ||
              !event.currentTarget.hasPointerCapture(event.pointerId)
            ) {
              finishPan(event);
              return;
            }
            start.latest = {
              zoom: camera.zoom,
              x: start.startX + (event.clientX - start.x) * start.scaleX,
              y: start.startY + (event.clientY - start.y) * start.scaleY,
            };
            setPreview(start.latest);
          }}
          onPointerUp={finishPan}
          onPointerCancel={finishPan}
          onLostPointerCapture={finishPan}
        >
          <defs>
            <clipPath id="live-projection-clip">
              <rect x="40" y="35" width="820" height="430" />
            </clipPath>
          </defs>
          <rect
            className="exploration-plot-background"
            x="40"
            y="35"
            width="820"
            height="430"
          />
          {[0, 1, 2, 3, 4].map((n) => (
            <g key={n} className="exploration-grid">
              <path d={`M${70 + n * 190} 50V450M55 ${70 + n * 92.5}H845`} />
            </g>
          ))}
          <g clipPath="url(#live-projection-clip)">
            <g
              data-testid="projection-camera"
              transform={`translate(${camera.x} ${camera.y}) translate(450 255) scale(${camera.zoom}) translate(-450 -255)`}
            >
              {trainingCells}
              {visible.map((point) => {
                const n = value(point),
                  percent =
                    n === null
                      ? null
                      : high === low
                        ? 65
                        : 30 + ((n - low) / (high - low)) * 65;
                return (
                  <g
                    key={point.canonical_id}
                    data-candidate={point.canonical_id}
                    // Cancel the camera scale around the data centre. The axis position
                    // still follows the camera while marks and hit targets keep their size.
                    transform={`translate(${x(point.coordinates[0])} ${y(point.coordinates[1])}) scale(${1 / camera.zoom}) translate(${-x(point.coordinates[0])} ${-y(point.coordinates[1])})`}
                    className={`exploration-point ${selected === point.canonical_id ? "selected" : ""} ${shortlisted.has(point.canonical_id) ? "shortlisted" : ""}`}
                    role="button"
                    tabIndex={0}
                    aria-label={`Select projected candidate ${label(point)}, user ${point.user_id}${shortlisted.has(point.canonical_id) ? ", shortlisted" : ""}`}
                    aria-pressed={selected === point.canonical_id}
                    onClick={() => onSelect(point)}
                    onKeyDown={(event) => {
                      if (["Enter", " "].includes(event.key)) {
                        event.preventDefault();
                        event.stopPropagation();
                        onSelect(point);
                      }
                    }}
                    onMouseEnter={() => setHover(point)}
                    onMouseLeave={() => setHover(null)}
                    onFocus={() => setHover(point)}
                    onBlur={() => setHover(null)}
                  >
                    <title>
                      {label(point)}; {point.chemical_system}; predicted{" "}
                      {point.base_prediction} {projection.units}
                      {spread
                        ? `; SD ${point.ensemble_sd ?? "unavailable"}`
                        : ""}
                      ; user {point.user_id}
                    </title>
                    <circle
                      className="exploration-hit"
                      cx={x(point.coordinates[0])}
                      cy={y(point.coordinates[1])}
                      r="19"
                    />
                    <circle
                      className="exploration-shortlist-ring"
                      cx={x(point.coordinates[0])}
                      cy={y(point.coordinates[1])}
                      r="12"
                    />
                    <circle
                      className="exploration-data-point"
                      cx={x(point.coordinates[0])}
                      cy={y(point.coordinates[1])}
                      r="7"
                      style={{
                        fill:
                          percent === null
                            ? "var(--surface-2)"
                            : `color-mix(in srgb, var(--accent) ${percent}%, var(--surface))`,
                      }}
                    />
                  </g>
                );
              })}
            </g>
            {visible.length <= 12 && (
              <g aria-hidden="true">
                {labels.map(({ point, x: px, y: py }) => {
                  return (
                    <text
                      key={point.canonical_id}
                      className="exploration-point-label"
                      x={px}
                      y={py}
                    >
                      {label(point)}
                    </text>
                  );
                })}
              </g>
            )}
            {lens && (
              <g
                className="region-ring"
                pointerEvents="none"
                aria-hidden="true"
              >
                <circle cx={lens.x} cy={lens.y} r={radius} />
                <path
                  d={`M${lens.x - 7},${lens.y}h14M${lens.x},${lens.y - 7}v14`}
                />
              </g>
            )}
          </g>
          <text
            className="exploration-axis"
            x="450"
            y="495"
            textAnchor="middle"
          >
            PC1 — display coordinate
          </text>
          <text
            className="exploration-axis"
            transform="translate(20 250) rotate(-90)"
            textAnchor="middle"
          >
            PC2 — display coordinate
          </text>
        </svg>
      </div>
      {lens && (
        <div className="lens-results">
          <strong role="status">
            {inside.length} of {visible.length} filtered candidates inside the
            lens
          </strong>
          {inside.length > 0 && (
            <span>
              Predicted range ·{" "}
              {Math.min(...inside.map((p) => p.base_prediction)).toFixed(3)}–
              {Math.max(...inside.map((p) => p.base_prediction)).toFixed(3)}{" "}
              {projection.units}
              {projection.units === "K" ? " · conditional" : ""}
            </span>
          )}
          <div>
            {inside.map((point) => (
              <button
                key={point.canonical_id}
                onClick={() => onSelect(point)}
                aria-pressed={selected === point.canonical_id}
              >
                {label(point)} · {point.base_prediction.toFixed(3)}{" "}
                {projection.units}
              </button>
            ))}
          </div>
        </div>
      )}
      {hover && (
        <p className="exploration-hover" role="tooltip">
          {label(hover)} · {hover.chemical_system} · user {hover.user_id} ·
          predicted {hover.base_prediction.toFixed(3)} {projection.units}
          {spread
            ? ` · sample SD ${hover.ensemble_sd?.toFixed(3) ?? "unavailable"} ${projection.units}`
            : ""}
        </p>
      )}
      <div className="projection-notes">
        <p className="d-lede">
          Showing {visible.length} of {all.length}{" "}
          {all.length === 1 ? "composition" : "compositions"}. Nearby points
          have similar descriptors.
        </p>
      </div>
      {!visible.length && (
        <p role="status">No candidates match the display filters.</p>
      )}
      <div
        className="exploration-candidates"
        role="group"
        aria-label="Projected candidates, textual alternative"
      >
        {visible.map((point) => (
          <button
            type="button"
            className="button secondary"
            key={point.canonical_id}
            aria-pressed={selected === point.canonical_id}
            onClick={() => onSelect(point)}
          >
            {label(point)} · {point.user_id}
            {shortlisted.has(point.canonical_id) ? " · shortlisted" : ""}
          </button>
        ))}
      </div>
    </section>
  );
}
