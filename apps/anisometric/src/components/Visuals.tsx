import { useState } from "react";
import type { PredictionRow } from "../data/adapter";
import { fixtures } from "../data/adapter";
import { Button, Formula, Icon, Notice } from "./ui";

export function PredictionGraphic({
  row,
  units,
}: {
  row: PredictionRow;
  units: string;
}) {
  const point = row.point!.base,
    interval = row.uncertainty!.intervals[0];
  const max = units === "K" ? 80 : Math.max(4, interval?.upper ?? 0);
  const x = (value: number) => 40 + (value / max) * 580;
  return (
    <div className="prediction-graphic">
      <svg
        viewBox="0 0 660 170"
        role="img"
        aria-label={
          interval
            ? `Illustrative base ${point} ${units}, standard nominal 90 percent interval ${interval.lower.toFixed(2)} to ${interval.upper.toFixed(2)} ${units}; not a live prediction.`
            : `Illustrative conditional Tc ${point} K. No calibrated interval exists.`
        }
      >
        {[0, 1, 2, 3, 4].map((n) => (
          <g key={n}>
            <path className="chart-grid" d={`M${40 + n * 145} 20v103`} />
            <text
              className="chart-tick"
              x={40 + n * 145}
              y="151"
              textAnchor="middle"
            >
              {((n * max) / 4).toFixed(0)}
            </text>
          </g>
        ))}
        <path className="chart-axis" d="M40 125H620" />
        {interval && (
          <>
            <rect
              className="interval-fill"
              x={x(interval.lower)}
              y="57"
              width={x(interval.upper) - x(interval.lower)}
              height="38"
            />
            <path
              className="interval-stroke"
              d={`M${x(interval.lower)} 76H${x(interval.upper)}M${x(interval.lower)} 61v30m${x(interval.upper) - x(interval.lower)}-30v30`}
            />
          </>
        )}
        <path className="point-line" d={`M${x(point)} 47v59`} />
        <circle className="base-point" cx={x(point)} cy="76" r="6" />
        {row.point!.analogue_corrected !== null &&
          row.point!.analogue_corrected !== point && (
            <path
              className="corrected-point"
              d={`m${x(row.point!.analogue_corrected) - 5} 112 5-5 5 5-5 5Z`}
            />
          )}
        <text
          className="chart-point-label"
          x={x(point)}
          y="31"
          textAnchor="middle"
        >
          {point.toFixed(2)} {units}
        </text>
      </svg>
      <div className="chart-legend">
        <span>
          <i className="legend-dot" />
          Conventional point
        </span>
        {interval && (
          <span>
            <i className="legend-line" />
            Standard base interval
          </span>
        )}
        {row.point!.analogue_corrected !== null &&
          row.point!.analogue_corrected !== point && (
            <span>◇ Analogue correction</span>
          )}
      </div>
    </div>
  );
}
export function AnalogueNetwork({ row }: { row: PredictionRow }) {
  const [focus, setFocus] = useState<"query" | "anchor">("anchor");
  const anchor = row.analogue?.selected_anchor;
  const anchorNode = row.network?.nodes.find(
    (n) => n.role === "training_analogue",
  );
  return (
    <div className="analogue-view">
      <svg
        viewBox="0 0 520 210"
        role="img"
        aria-label={
          anchor
            ? `Synthetic composition relationship: ${row.original_formula} and ZnS; S replaced by O, preserved zinc fraction one half.`
            : "No strict analogue available in this saved preview."
        }
      >
        <defs>
          <pattern
            id="graphGrid"
            width="24"
            height="24"
            patternUnits="userSpaceOnUse"
          >
            <circle cx="1" cy="1" r=".6" fill="currentColor" opacity=".18" />
          </pattern>
        </defs>
        <rect width="520" height="210" fill="url(#graphGrid)" />
        {anchor && (
          <>
            <path className="network-edge" d="M180 110H340" />
            <text x="260" y="93" textAnchor="middle" className="chart-tick">
              {anchor.replaced_element} / {anchor.replacement_element}
            </text>
            <circle className="network-orbit" cx="365" cy="110" r="47" />
          </>
        )}
        <g
          className={`network-node ${focus === "query" ? "active" : ""}`}
          role="button"
          tabIndex={0}
          aria-label="Inspect query composition"
          onClick={() => setFocus("query")}
          onKeyDown={(e) => {
            if (["Enter", " "].includes(e.key)) {
              e.preventDefault();
              setFocus("query");
            }
          }}
        >
          <circle cx={anchor ? 155 : 260} cy="110" r="34" />
          <text x={anchor ? 155 : 260} y="115" textAnchor="middle">
            {row.original_formula}
          </text>
          <text
            className="chart-tick"
            x={anchor ? 155 : 260}
            y="167"
            textAnchor="middle"
          >
            QUERY
          </text>
        </g>
        {anchor && (
          <g
            className={`network-node ${focus === "anchor" ? "active" : ""}`}
            role="button"
            tabIndex={0}
            aria-label="Inspect synthetic analogue anchor"
            onClick={() => setFocus("anchor")}
            onKeyDown={(e) => {
              if (["Enter", " "].includes(e.key)) {
                e.preventDefault();
                setFocus("anchor");
              }
            }}
          >
            <circle cx="365" cy="110" r="34" />
            <text x="365" y="115" textAnchor="middle">
              {anchorNode?.formula ?? "ZnS"}
            </text>
            <text className="chart-tick" x="365" y="177" textAnchor="middle">
              SELECTED ANCHOR
            </text>
          </g>
        )}
      </svg>
      <div
        className="candidate-chips"
        role="group"
        aria-label="Inspect substitution relationship"
      >
        <button
          aria-pressed={focus === "query"}
          onClick={() => setFocus("query")}
        >
          Query composition
        </button>
        {anchor && (
          <button
            aria-pressed={focus === "anchor"}
            onClick={() => setFocus("anchor")}
          >
            Selected anchor
          </button>
        )}
      </div>
      {anchor ? (
        <div className="network-explanation">
          <div>
            <span className="eyebrow">
              {focus === "anchor"
                ? "Same-group substitution"
                : "Query composition"}
            </span>
            <p>
              {focus === "anchor"
                ? `${anchor.replaced_element} replaced by ${anchor.replacement_element}. Shared Zn fraction preserved at ½.`
                : "A composition relationship, without implied structure or phase."}
            </p>
          </div>
          <span className="mono accent">
            +{row.analogue!.residual_contribution!.toFixed(2)} eV{" "}
            <small>illustrative correction</small>
          </span>
        </div>
      ) : (
        <Notice compact>
          No eligible strict analogue in this preview. The conventional point
          remains unchanged.
        </Notice>
      )}
      <p className="micro-copy">
        Synthetic relationship. No experimental anchor measurements are shown.
        Composition similarity does not establish shared structure or mechanism.
      </p>
    </div>
  );
}
export function PeriodicTable({
  row,
  selected,
  onSelect,
  expanded = false,
}: {
  row?: PredictionRow;
  selected: string | null;
  onSelect: (s: string | null) => void;
  expanded?: boolean;
}) {
  const metadata = fixtures.periodic.elements;
  const active = metadata.find((e) => e.symbol === selected);
  return (
    <div className={`periodic-panel ${expanded ? "expanded" : ""}`}>
      <div className="periodic-scroll">
        <div
          className="periodic-grid"
          role="group"
          aria-label="Interactive periodic table. Select an element for details."
        >
          {metadata.map((element) => {
            const z = element.atomic_number,
              f = (z >= 57 && z <= 71) || (z >= 89 && z <= 103);
            const col = f ? (z >= 89 ? z - 89 : z - 57) + 3 : element.group!;
            const gridRow = f ? (z >= 89 ? 10 : 9) : element.period;
            const fraction = row?.atomic_fractions?.[element.symbol];
            return (
              <button
                type="button"
                key={element.symbol}
                className={`element ${fraction ? "in-composition" : ""} ${selected === element.symbol ? "selected" : ""} ${f ? "f-block" : ""}`}
                style={{ gridColumn: col, gridRow }}
                aria-pressed={selected === element.symbol}
                aria-label={`${element.name}, ${element.symbol}, atomic number ${z}${fraction ? `, fraction ${fraction}` : ""}`}
                onClick={() =>
                  onSelect(selected === element.symbol ? null : element.symbol)
                }
              >
                <span>{z}</span>
                <b>{element.symbol}</b>
              </button>
            );
          })}
          <span
            className="element-placeholder"
            style={{ gridColumn: 3, gridRow: 6 }}
            aria-label="Elements 57 to 71 displayed below"
          >
            57–71
          </span>
          <span
            className="element-placeholder"
            style={{ gridColumn: 3, gridRow: 7 }}
            aria-label="Elements 89 to 103 displayed below"
          >
            89–103
          </span>
          <div
            className="periodic-key"
            style={{ gridColumn: "3 / 13", gridRow: "1 / 3" }}
          >
            <span className="eyebrow">The elements, in context</span>
            <p>
              Composition membership
              <br />
              without arbitrary importance scores.
            </p>
          </div>
        </div>
      </div>
      <div className="element-inspector" aria-live="polite">
        <div>
          {active ? (
            <>
              <b>{active.name}</b>
              <span>
                Atomic no. {active.atomic_number} · group {active.group} ·
                period {active.period}
              </span>
            </>
          ) : (
            <>
              <b>Select an element</b>
              <span>Highlighted cells belong to the selected composition.</span>
            </>
          )}
        </div>
        {active && (
          <span className="mono">
            {row?.atomic_fractions?.[active.symbol] !== undefined
              ? `${(row.atomic_fractions[active.symbol] * 100).toFixed(1)}% atomic fraction`
              : "Not in this composition"}
          </span>
        )}
      </div>
      <p className="micro-copy">
        Verified elemental identities and positions from pinned Pymatgen
        metadata. Training availability and candidate frequencies in fixtures
        are invented preview states.
      </p>
    </div>
  );
}
export function ChemicalSpace({
  rows,
  selected,
  onSelect,
  shortlist,
  filter = null,
}: {
  rows: PredictionRow[];
  selected: string;
  onSelect: (id: string) => void;
  shortlist: string[];
  filter?: string | null;
}) {
  const [zoom, setZoom] = useState(1),
    [colour, setColour] = useState("property"),
    [pan, setPan] = useState({ x: 0, y: 0 });
  const [drag, setDrag] = useState<{
    x: number;
    y: number;
    px: number;
    py: number;
  } | null>(null);
  const visible = rows.filter(
    (row) => !filter || row.atomic_fractions?.[filter],
  );
  return (
    <div className="space-view">
      <div className="chart-toolbar">
        <span className="eyebrow">DISPLAY-ONLY PCA · SYNTHETIC</span>
        <label className="compact-select">
          Colour by
          <select
            aria-label="Colour by"
            value={colour}
            onChange={(e) => setColour(e.target.value)}
          >
            <option value="property">Predicted property</option>
            <option value="dispersion">Ensemble dispersion</option>
          </select>
        </label>
      </div>
      <svg
        className="space-chart"
        viewBox="0 0 700 340"
        role="img"
        aria-label="Synthetic two-dimensional descriptor projection. Use named candidate buttons below as an accessible alternative."
        aria-describedby="projection-controls-help"
        onPointerDown={(e) => {
          if ((e.target as Element).closest(".space-item")) return;
          e.currentTarget.setPointerCapture(e.pointerId);
          setDrag({ x: e.clientX, y: e.clientY, px: pan.x, py: pan.y });
        }}
        onPointerMove={(e) => {
          if (drag)
            setPan({
              x: drag.px + e.clientX - drag.x,
              y: drag.py + e.clientY - drag.y,
            });
        }}
        onPointerUp={() => setDrag(null)}
        onPointerCancel={() => setDrag(null)}
      >
        {Array.from({ length: 8 }, (_, i) => (
          <path
            key={i}
            className="chart-grid"
            d={`M${50 + i * 85} 20v275M40 ${35 + i * 38}h620`}
          />
        ))}
        <path className="chart-axis" d="M40 295h620M40 20v275" />
        <text className="chart-tick" x="640" y="326">
          PC1
        </text>
        <text className="chart-tick" x="14" y="28">
          PC2
        </text>
        <g
          transform={`translate(${pan.x} ${pan.y}) translate(350 160) scale(${zoom}) translate(-350 -160)`}
        >
          {visible.map((row) => {
            const p = row.projection?.coordinates ?? [0, 0],
              x = 300 + p[0] * 150,
              y = 175 - p[1] * 105;
            return (
              <g
                key={row.canonical_id}
                className="space-item"
                onClick={() => onSelect(row.canonical_id!)}
              >
                <title>{`${row.original_formula}: illustrative ${row.point?.base.toFixed(2)} eV; SD ${row.uncertainty?.ensemble_sd}. Synthetic fixture.`}</title>
                {shortlist.includes(row.canonical_id!) && (
                  <circle className="shortlisted-ring" cx={x} cy={y} r="15" />
                )}
                <circle
                  className={`space-point ${selected === row.canonical_id ? "active" : ""}`}
                  style={{
                    fill: `color-mix(in srgb, var(--accent) ${Math.max(25, Math.min(100, colour === "dispersion" ? (row.uncertainty!.ensemble_sd! / 0.5) * 100 : (row.point!.base / 4) * 100))}%, var(--surface-2))`,
                  }}
                  cx={x}
                  cy={y}
                  r={selected === row.canonical_id ? 8 : 6}
                />
                <text className="space-label" x={x + 13} y={y + 4}>
                  {row.original_formula}
                </text>
              </g>
            );
          })}
        </g>
      </svg>
      <div className="space-controls">
        <div>
          <Button
            label="Zoom in chemical-space projection"
            onClick={() => setZoom(Math.min(2, zoom + 0.2))}
          >
            <Icon name="plus" size={15} />
          </Button>
          <Button
            label="Zoom out chemical-space projection"
            onClick={() => setZoom(Math.max(0.6, zoom - 0.2))}
          >
            −
          </Button>
          <Button
            onClick={() => {
              setZoom(1);
              setPan({ x: 0, y: 0 });
            }}
          >
            Reset view
          </Button>
        </div>
        <span className="sr-only" id="projection-controls-help">
          Drag to pan · select a composition
        </span>
      </div>
      <div
        className="candidate-chips"
        role="group"
        aria-label="Select a projected candidate"
      >
        {visible.map((row) => (
          <button
            key={row.canonical_id}
            type="button"
            aria-pressed={selected === row.canonical_id}
            onClick={() => onSelect(row.canonical_id!)}
          >
            <Formula value={row.original_formula!} />
          </button>
        ))}
      </div>
      <p className="micro-copy">
        Colour ramp: faint to accent,{" "}
        {colour === "dispersion" ? "0–0.5 eV ensemble SD" : "0–4 eV base point"}
        . Values outside the display domain saturate. Illustrative coordinates,
        not a refitted projection. PC axes describe descriptor variation, not
        physical space. Proximity is not confidence.
      </p>
    </div>
  );
}
