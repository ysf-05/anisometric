import { useState, type ComponentType } from "react";
import { fmt, pct, research } from "../../data/aggregates";
import { periodicCells } from "./periodic";
import { Segmented } from "./charts";
import Landscape, { type Overlay } from "./Landscape";
export type PlacementProps = {
  property: "bg" | "tc";
  setOverlay: (points: Overlay[]) => void;
};
export default function Explorer({
  motion,
  placement: Placement,
}: {
  motion: boolean;
  placement?: ComponentType<PlacementProps>;
}) {
  const [property, setProperty] = useState<"bg" | "tc">("bg");
  const [mode, setMode] = useState<"density" | "median">("density");
  const [overlay, setOverlay] = useState<Overlay[]>([]);
  const [focusCell, setFocusCell] = useState<{
    n: number;
    median: number;
  } | null>(null);
  const [cursor, setCursor] = useState(0);
  const [element, setElement] = useState<string | null>(null);
  const agg =
    property === "bg" ? research.aggregates.band_gap : research.aggregates.tc;
  const units = property === "bg" ? "eV" : "K";
  const max = property === "bg" ? 4 : 90;
  const counts = Object.values(agg.elements)
    .map((e) => e.n ?? 0)
    .filter(Boolean);
  const maxCount = Math.max(...counts);
  const hist =
    property === "bg"
      ? research.aggregates.band_gap.labels.positive
      : research.aggregates.tc.labels.histogram;
  const [bin, inspect] = useState(0);
  const regular = hist.slice(0, -1);
  const tail = hist[hist.length - 1];
  const active = hist[Math.min(bin, hist.length - 1)];
  const binLabel = (h: typeof active) =>
    `${h.lo === 0 && property === "bg" ? "above " : ""}${h.lo} to ${h === tail ? "" : "under "}${h.hi} ${units} · ${h.n ?? "fewer than 5"} compositions`;
  const histMax = Math.max(...regular.map((h) => h.n ?? 0));
  const selected = element ? agg.elements[element] : null;
  return (
    <div className="explorer">
      <div className="explorer-controls">
        <Segmented
          label="Dataset"
          value={property}
          options={[
            ["bg", "Band gaps"],
            ["tc", "Superconductors"],
          ]}
          onChange={(next) => {
            inspect(0);
            setOverlay([]);
            setFocusCell(null);
            setProperty(next);
          }}
        />
        <Segmented
          label="Surface colour"
          value={mode}
          options={[
            ["density", "Density"],
            ["median", property === "bg" ? "Median band gap" : "Median Tc"],
          ]}
          onChange={setMode}
        />
        {Placement && <Placement property={property} setOverlay={setOverlay} />}
      </div>
      <div className="explorer-body">
        <Landscape
          data={agg.landscape}
          mode={mode}
          units={units}
          overlay={Placement ? overlay : []}
          motion={motion}
          valueMax={max}
          onFocusCell={setFocusCell}
          label={`${property === "bg" ? "Band-gap" : "Superconductor"} training compositions on the chemical map`}
        />
        <aside className="explorer-side">
          <div className="explorer-scale">
            <b>{agg.training_compositions.toLocaleString()}</b>
            <span>training compositions</span>
            <b>{agg.calibration_compositions.toLocaleString()}</b>
            <span>
              {property === "bg"
                ? "held out for interval calibration"
                : "held out for a Tc construction check"}
            </span>
          </div>
          <div
            className="explorer-hist"
            aria-label={`Distribution of reported ${property === "bg" ? "band gaps" : "critical temperatures"}`}
          >
            <span className="eyebrow">
              {property === "bg"
                ? "Reported band gap"
                : "Reported Tc (median per composition)"}
            </span>
            <p className="bin-note">
              {property === "bg" && (
                <>
                  <b>
                    {research.aggregates.band_gap.labels.reported_zero.toLocaleString(
                      "en",
                    )}{" "}
                    reported zeros
                  </b>{" "}
                  · separate count
                  <br />
                </>
              )}
              Bar heights show 0–{histMax.toLocaleString("en")} compositions.
            </p>
            <div className="hist-bars" aria-hidden="true">
              {regular.map((h, i) => (
                <i
                  key={h.lo}
                  onPointerEnter={() => inspect(i)}
                  onClick={() => inspect(i)}
                  data-active={bin === i}
                  data-withheld={h.n === null}
                  title={binLabel(h)}
                  style={{
                    height: h.n === null ? "100%" : (100 * h.n) / histMax + "%",
                  }}
                />
              ))}
            </div>
            <span className="hist-axis">
              <em>0</em>
              <em>{tail.lo / 2}</em>
              <em>
                {tail.lo} {units}
              </em>
            </span>
            <p className="bin-note">
              Hatching marks withheld counts. Separate tail · {binLabel(tail)}
            </p>
            <input
              className="bin-slider"
              type="range"
              min="0"
              max={hist.length - 1}
              value={bin}
              aria-label="Inspect a reported value bin"
              aria-valuetext={binLabel(active)}
              onChange={(e) => inspect(e.currentTarget.valueAsNumber)}
            />
            <output className="bin-reading">{binLabel(active)}</output>
          </div>
          <div className="explorer-complexity">
            <span className="eyebrow">Elements per composition</span>
            {Object.entries(agg.complexity).map(([k, v]) => (
              <div key={k}>
                <em>{k}</em>
                <i
                  style={{
                    width: `${((v ?? 0) / Math.max(...Object.values(agg.complexity).map((x) => x ?? 0))) * 100}%`,
                  }}
                />
                <small>{v?.toLocaleString() ?? "<5"}</small>
              </div>
            ))}
          </div>
          <p className="explorer-probe" aria-live="polite">
            {focusCell
              ? `This cell: ${focusCell.n.toLocaleString()} compositions, median ${fmt(focusCell.median, property === "bg" ? 2 : 1)} ${units}.`
              : "Hover the surface to read a cell; drag or use arrow keys to rotate."}
          </p>
        </aside>
      </div>
      <div className="explorer-periodic">
        <div
          className="mini-table"
          role="group"
          aria-label="Training compositions containing each element"
        >
          {periodicCells.map((cell, index) => {
            const e = agg.elements[cell.symbol];
            const t = e?.n ? Math.log1p(e.n) / Math.log1p(maxCount) : 0;
            return (
              <button
                key={cell.symbol}
                tabIndex={index === cursor ? 0 : -1}
                onFocus={() => setCursor(index)}
                onKeyDown={(event) => {
                  const key = event.key;
                  if (
                    ![
                      "ArrowRight",
                      "ArrowLeft",
                      "ArrowUp",
                      "ArrowDown",
                      "Home",
                      "End",
                    ].includes(key)
                  )
                    return;
                  event.preventDefault();
                  let next = index;
                  if (key === "Home") next = 0;
                  else if (key === "End") next = periodicCells.length - 1;
                  else if (key === "ArrowRight" || key === "ArrowLeft")
                    next =
                      (index +
                        (key === "ArrowRight" ? 1 : -1) +
                        periodicCells.length) %
                      periodicCells.length;
                  else {
                    const direction = key === "ArrowUp" ? -1 : 1;
                    for (
                      let row = cell.row + direction;
                      row >= 0 && row <= 10;
                      row += direction
                    ) {
                      const at = periodicCells.findIndex(
                        (c) => c.row === row && c.col === cell.col,
                      );
                      if (at >= 0) {
                        next = at;
                        break;
                      }
                    }
                  }
                  event.currentTarget.parentElement
                    ?.querySelectorAll("button")
                    [next]?.focus();
                }}
                type="button"
                style={{
                  gridRow: cell.row + 1,
                  gridColumn: cell.col + 1,
                  background: e?.n
                    ? `color-mix(in srgb, var(--chart) ${Math.round(12 + t * 70)}%, var(--surface))`
                    : undefined,
                }}
                className={`${e?.n ? "" : e ? "withheld" : "absent"} ${element === cell.symbol ? "active" : ""}`}
                aria-pressed={element === cell.symbol}
                aria-label={`${cell.symbol}: ${e?.n ? `${e.n} training compositions` : e ? "fewer than five compositions" : "absent from training"}`}
                onClick={() =>
                  setElement(element === cell.symbol ? null : cell.symbol)
                }
              >
                {cell.symbol}
              </button>
            );
          })}
        </div>
        <p className="rnote" aria-live="polite">
          {selected
            ? `${element}: ${selected.n ? selected.n.toLocaleString() : "fewer than five"} training compositions${selected.median !== null ? `, median reported ${property === "bg" ? "gap" : "Tc"} ${fmt(selected.median, property === "bg" ? 2 : 1)} ${units}` : ""}.`
            : element
              ? element + " is absent from training."
              : "Use arrow keys to explore. Pale cells are absent. Hatched cells occur in fewer than five compositions and their values are withheld."}
        </p>
      </div>
      {element && (
        <div
          className="element-studies"
          aria-label="Training representation by property"
        >
          {(
            [
              ["Band gap", research.aggregates.band_gap],
              ["Critical temperature", research.aggregates.tc],
            ] as const
          ).map(([label, study]) => {
            const entry = study.elements[element];
            const share = entry?.n
              ? entry.n / study.training_compositions
              : null;
            return (
              <div key={label}>
                <span>
                  {label} · {element}
                </span>
                <span className="share-track">
                  {share !== null && <i style={{ width: 100 * share + "%" }} />}
                </span>
                <b>
                  {share !== null
                    ? pct(share, 1)
                    : entry
                      ? "Withheld"
                      : "Absent"}
                </b>
              </div>
            );
          })}
          <small>
            Share of each training set containing {element}. Elements can occur
            together.
          </small>
        </div>
      )}
      <details className="rfoot landscape-method">
        <summary>How the map is calculated</summary>
        <p>
          Each cell contains at least {research.k_min} compositions. The map
          omits {agg.landscape.withheld_in_small_cells} compositions in sparser
          cells. Height shows log density smoothed over a 3 × 3 neighbourhood,
          with omitted cells counted as zero.
        </p>
        <p>
          The axes are the first two principal components of 126 elemental
          descriptors, explaining {pct(agg.landscape.variance_ratio[0])} and{" "}
          {pct(agg.landscape.variance_ratio[1])} of the variance. Distance
          measures similarity in this projection, not prediction confidence.
        </p>
      </details>
    </div>
  );
}
