/**
 * Screening: frozen retrospective evidence (descriptive; no paired screening
 * inference was specified, so no ranking superiority is claimed) beside a
 * live Version 2 screen of a visitor's pool (point and seeded random only).
 */
import { useRef, useState } from "react";
import { Formula } from "../ui";
import { RequestGate, failureText, live } from "../../data/live";
import type { ComparisonResponse } from "../../data/live";
import { BG, pct, procedures, research } from "../../data/research";
import { DotRangeChart, Segmented, linear } from "./charts";

const WINDOWS: Record<string, [number, number]> = {
  narrow: [1.0, 2.0],
  primary: [0.8, 2.5],
  broad: [0.5, 3.0],
};
const POOL =
  "CdTe\nGaAs\nInP\nCuInSe2\nCdSe\nZnTe\nAlSb\nGaSe\nZnO\nSi\nCu2O\nFeS2\nSnS\nCuGaSe2\nAgInS2\nBi2S3";

type RankRow = {
  canonical_id: string;
  formula: string;
  prediction: number;
  rank: number;
  selected: boolean;
  interval?: { lower: number; upper: number; level: number } | null;
  cautions?: string[];
  identity_status: { known_training: boolean; previously_evaluated: boolean };
};

export default function ScreeningLab() {
  const [window, setWindow] = useState("primary");
  const [K, setK] = useState(50);
  const rows = research.band_gap_stage_b.screening.filter(
    (r) => r.window === window && r.K === K,
  );
  const order = [
    "O0",
    "E1b_stack",
    "F1_lgbm_D2",
    "F1_lgbm_D3",
    "E1a_mean",
    "A1_E1a_mean",
    "Z1_lgbm_D0",
  ];
  const random = rows[0] ? rows[0].random_expected_hits / K : 0;
  const chartRows = order
    .map((key) => rows.find((r) => r.candidate === key))
    .filter((r): r is NonNullable<typeof r> => !!r)
    .map((r) => ({
      key: r.candidate,
      label: procedures[r.candidate]?.name ?? r.candidate,
      note: `${r.reported_zero_selected.toFixed(1)} reported zeros · ${r.distinct_systems.toFixed(0)} systems`,
      value: r.precision,
      lo: r.precision_min,
      hi: r.precision_max,
      emphasis:
        r.candidate === "O0"
          ? ("reference" as const)
          : r.candidate === "E1a_mean"
            ? ("current" as const)
            : ("other" as const),
    }));

  const [pool, setPool] = useState(POOL);
  const [range, setRange] = useState<[number, number]>([1.1, 1.8]);
  const [budget, setBudget] = useState(5);
  const [run, setRun] = useState<{
    result: ComparisonResponse;
    target: [number, number];
    budget: number;
  } | null>(null);
  const result = run?.result;
  const target = run?.target ?? range;
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const gate = useRef(new RequestGate());
  function screen() {
    const formulas = pool
      .split(/[\n,]/)
      .map((f) => f.trim())
      .filter(Boolean)
      .slice(0, 64);
    if (!formulas.length) {
      setError("Enter at least one formula to screen.");
      return;
    }
    setBusy(true);
    setError("");
    void gate.current.run(
      (signal) =>
        live.compare(
          {
            property_id: BG,
            candidates: formulas.map((formula, i) => ({
              formula,
              user_id: String(i),
            })),
            target_range: range,
            budget,
            strategies: ["point", "random"],
          },
          signal,
        ),
      (value) => {
        setRun({ result: value, target: range, budget });
        setBusy(false);
      },
      (e) => {
        setError(failureText(e));
        setBusy(false);
      },
    );
  }
  const point = result?.rankings.find((r) => r.strategy === "point");
  const randomRanking = result?.rankings.find((r) => r.strategy === "random");
  const ranked = (point?.rankings ?? []) as unknown as RankRow[];
  const maxX =
    Math.ceil(
      Math.max(
        0.1,
        target[1],
        ...ranked.map((r) => r.interval?.upper ?? r.prediction),
      ) *
        10 +
        2,
    ) / 10;
  const x = linear([0, maxX], [0, 100]);
  return (
    <div className="screening-lab">
      <div className="rcontrols">
        <Segmented
          label="Target window"
          value={window}
          options={[
            ["narrow", "1.0–2.0 eV"],
            ["primary", "0.8–2.5 eV"],
            ["broad", "0.5–3.0 eV"],
          ]}
          onChange={setWindow}
        />
        <Segmented<number>
          label="Candidate budget"
          value={K}
          options={[
            [20, "Top 20"],
            [50, "Top 50"],
            [100, "Top 100"],
          ]}
          onChange={setK}
        />
      </div>
      <DotRangeChart
        rows={chartRows}
        domain={[
          Math.max(0, Math.min(random, ...chartRows.map((r) => r.lo)) - 0.04),
          Math.min(1, Math.max(random, ...chartRows.map((r) => r.hi)) + 0.04),
        ]}
        reference={random}
        units="precision"
        digits={2}
        caption={`Share of the top ${K} with reported gaps in ${WINDOWS[window][0]}–${WINDOWS[window][1]} eV, ranked by distance from the midpoint. Whiskers span three repeats. The dashed line shows expected random selection (${pct(random)}). Ranges overlap and no paired screening test was specified.`}
      />
      <div className="live-screen">
        <div className="live-screen-form">
          <label htmlFor="screen-pool">Your candidate pool (up to 64)</label>
          <textarea
            id="screen-pool"
            name="pool"
            autoComplete="off"
            spellCheck={false}
            rows={7}
            value={pool}
            onChange={(e) => setPool(e.target.value)}
          />
          <div className="live-screen-row">
            <label>
              Target from
              <input
                type="number"
                step="0.1"
                min="0"
                value={range[0]}
                onChange={(e) => setRange([Number(e.target.value), range[1]])}
              />
            </label>
            <label>
              to
              <input
                type="number"
                step="0.1"
                min="0"
                value={range[1]}
                onChange={(e) => setRange([range[0], Number(e.target.value)])}
              />
            </label>
            <label>
              Budget
              <input
                type="number"
                min="1"
                max="64"
                value={budget}
                onChange={(e) =>
                  setBudget(
                    Math.max(1, Math.min(64, Number(e.target.value) || 1)),
                  )
                }
              />
            </label>
            <button
              className="button primary"
              type="button"
              onClick={screen}
              disabled={busy}
            >
              {busy ? "Screening…" : "Screen live"}
            </button>
          </div>
          {error && (
            <p className="rerror" role="alert">
              {error}
            </p>
          )}
        </div>
        {point && (
          <figure className="screen-plot">
            <div className="screen-axis" aria-hidden="true">
              <span>#</span>
              <span>Formula</span>
              <span className="screen-scale">
                <span>0</span>
                <span>{maxX.toFixed(1)} eV</span>
              </span>
              <span>Estimate</span>
              <span>Random</span>
            </div>
            <ol aria-label="Ranking by closeness to the target midpoint">
              {ranked.map((r) => {
                const randomRank = randomRanking?.rankings.find(
                  (v) => v.canonical_id === r.canonical_id,
                )?.rank;
                return (
                  <li
                    key={r.canonical_id}
                    className={r.selected ? "selected" : ""}
                  >
                    <span className="screen-rank">{r.rank}</span>
                    <span className="screen-name">
                      <Formula value={r.formula} />
                      {r.identity_status.known_training && (
                        <small>in training</small>
                      )}
                      {(r.cautions ?? []).some(
                        (c) => c !== "imputed_descriptors",
                      ) && <small>limited support</small>}
                    </span>
                    <span className="screen-track">
                      <i
                        className="screen-window"
                        style={{
                          left: `${x(target[0])}%`,
                          width: `${x(target[1]) - x(target[0])}%`,
                        }}
                      />
                      {r.interval && (
                        <i
                          className="screen-interval"
                          style={{
                            left: `${x(r.interval.lower)}%`,
                            width: `${x(r.interval.upper) - x(r.interval.lower)}%`,
                          }}
                        />
                      )}
                      <b style={{ left: `${x(r.prediction)}%` }} />
                    </span>
                    <span className="screen-value">
                      {r.prediction.toFixed(2)} eV
                    </span>
                    <span
                      className="screen-random"
                      title="Position in the seeded random reference order"
                    >
                      #{randomRank}
                    </span>
                  </li>
                );
              })}
            </ol>
            <figcaption>
              <p className="d-lede">
                Last run · {target[0]}–{target[1]} eV target · top {run?.budget}{" "}
                highlighted
              </p>
              <ul className="d-list">
                <li>
                  Dots rank by distance from the shaded band’s midpoint. Random
                  ranks use a fixed seed.
                </li>
                <li>
                  Bars show 90% intervals for context. They don’t enter the
                  score or give the chance of a hit.
                </li>
                <li>
                  Rank cannot establish novelty, synthesis feasibility or
                  success.
                </li>
              </ul>
            </figcaption>
          </figure>
        )}
      </div>
    </div>
  );
}
