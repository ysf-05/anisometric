/**
 * Research: an interactive account of the Anisometric investigation. Frozen
 * evidence appears as committed aggregates; live demonstrations call the local
 * Version 2 service. Each kind of evidence is labelled where it appears.
 */
import { useEffect, useRef, useState } from "react";
import { useInView } from "./useInView";
import type { ReactNode } from "react";
import { RequestGate, failureText, live } from "../../data/live";
import { BG, TC, fmt, pct, research } from "../../data/research";
import type { Accent, Theme } from "../../brand";
import Landscape from "./Landscape";
import type { Overlay } from "./Landscape";
import { Segmented } from "./charts";
import { periodicCells } from "./periodic";
import RepresentationLab from "./RepresentationLab";
import ResultsExplorer from "./ResultsExplorer";
import UncertaintyLab from "./UncertaintyLab";
import ScreeningLab from "./ScreeningLab";
import AnalogueLab from "./AnalogueLab";
import PredictionLab from "./PredictionLab";
import Research from "../Research";
import paperUrl from "../../../../../output/pdf/Anisometric_V2_Research_Paper.pdf?url";
import supplementUrl from "../../../../../output/pdf/Anisometric_V2_Supplementary_Information.pdf?url";
import briefUrl from "../../../../../output/pdf/Anisometric_Research_Brief.pdf?url";
import v1PaperUrl from "../../../../../output/pdf/BandGapAtlas_Research_Paper.pdf?url";
import "./research.css";

import { ACTS, useSectionRoute } from "./routes";
function Act({
  id,
  index,
  kicker,
  title,
  children,
  lede,
}: {
  id: string;
  index: string;
  kicker: string;
  title: ReactNode;
  lede?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section id={id} className="rx-act" aria-labelledby={`${id}-title`}>
      <header className="rx-act-head">
        <span className="rx-index">{index}</span>
        <p className="eyebrow">{kicker}</p>
        <h2 id={`${id}-title`}>{title}</h2>
        {lede && <div className="rx-lede">{lede}</div>}
      </header>
      {children}
    </section>
  );
}

function Explorer({ motion, ready }: { motion: boolean; ready: boolean }) {
  const [property, setProperty] = useState<"bg" | "tc">("bg");
  const [mode, setMode] = useState<"density" | "median">("density");
  const [draft, setDraft] = useState("CdTe, GaN, SrTiO3, CsPbI3");
  const [overlay, setOverlay] = useState<Overlay[]>([]);
  const [error, setError] = useState("");
  const [focusCell, setFocusCell] = useState<{
    n: number;
    median: number;
  } | null>(null);
  const [cursor, setCursor] = useState(0);
  const [element, setElement] = useState<string | null>(null);
  const gate = useRef(new RequestGate());
  const [view, visible] = useInView<HTMLDivElement>();
  const agg =
    property === "bg" ? research.aggregates.band_gap : research.aggregates.tc;
  const units = property === "bg" ? "eV" : "K";
  function drop(text = draft, prop = property) {
    const formulas = text
      .split(/[,\n]/)
      .map((f) => f.trim())
      .filter(Boolean)
      .slice(0, 12);
    if (!formulas.length) return setOverlay([]);
    setError("");
    void gate.current.run(
      (signal) =>
        live.project(
          {
            property_id: prop === "bg" ? BG : TC,
            candidates: formulas.map((formula, i) => ({
              formula,
              user_id: String(i),
            })),
          },
          signal,
        ),
      (value) =>
        setOverlay(
          value.points.map((p) => ({
            id: p.canonical_id,
            label: formulas[Number(p.user_id)] ?? p.canonical_id,
            x: p.coordinates[0],
            y: p.coordinates[1],
            value: p.base_prediction,
          })),
        ),
      (e) => setError(failureText(e)),
    );
  }
  useEffect(() => {
    if (ready && visible) drop(draft, property);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [property, visible, ready]);
  const max = property === "bg" ? 4 : 90;
  const counts = Object.values(agg.elements)
    .map((e) => e.n ?? 0)
    .filter(Boolean);
  const maxCount = Math.max(...counts);
  const hist =
    property === "bg"
      ? research.aggregates.band_gap.labels.positive
      : research.aggregates.tc.labels.histogram;
  // Reported zeros get their own labelled bar so the positive distribution stays readable.
  const histMax = Math.max(...hist.map((h) => h.n ?? 0));
  const selected = element ? agg.elements[element] : null;
  return (
    <div className="explorer" ref={view}>
      <div className="explorer-controls">
        <Segmented
          label="Dataset"
          value={property}
          options={[
            ["bg", "Band gaps"],
            ["tc", "Superconductors"],
          ]}
          onChange={setProperty}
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
        {ready && (
          <form
            className="explorer-drop"
            onSubmit={(e) => {
              e.preventDefault();
              drop();
            }}
          >
            <input
              aria-label="Compositions to place on the landscape"
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
            />
            <button className="button secondary" type="submit">
              Place
            </button>
          </form>
        )}
      </div>
      {error && (
        <p className="rerror" role="alert">
          {error}
        </p>
      )}
      <div className="explorer-body">
        <Landscape
          data={agg.landscape}
          mode={mode}
          units={units}
          overlay={overlay}
          motion={motion}
          valueMax={max}
          onFocusCell={setFocusCell}
          label={`${property === "bg" ? "Band-gap" : "Superconductor"} training compositions in the Version 2 display projection`}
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
            <div className="hist-bars">
              {property === "bg" && (
                <i
                  className="hist-zero"
                  style={{ height: "100%" }}
                  title={`${research.aggregates.band_gap.labels.reported_zero} compositions reported as zero (separate scale)`}
                >
                  <span>
                    {research.aggregates.band_gap.labels.reported_zero.toLocaleString()}
                  </span>
                </i>
              )}
              {hist.map((h) => (
                <i
                  key={h.lo}
                  style={{ height: `${((h.n ?? 0) / histMax) * 100}%` }}
                  title={`${h.lo}–${h.hi} ${units}: ${h.n ?? "fewer than 5"}`}
                />
              ))}
            </div>
            <span className="hist-axis">
              {property === "bg" ? (
                <>
                  <em>zero</em>
                  <em>0</em>
                  <em>3</em>
                  <em>6+ eV</em>
                </>
              ) : (
                <>
                  <em>0</em>
                  <em>70</em>
                  <em>140+ K</em>
                </>
              )}
            </span>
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
      <p className="rfoot">
        Aggregate view: each surface cell summarises at least {research.k_min}{" "}
        compositions ({agg.landscape.withheld_in_small_cells} in sparser cells
        are withheld); height is log density, lightly smoothed for display. Axes
        are the first two principal components of 126 elemental descriptors (
        {pct(agg.landscape.variance_ratio[0])} and{" "}
        {pct(agg.landscape.variance_ratio[1])} of variance). Placed compositions
        use the same projection through the live service. Proximity here is a
        display aid, not a confidence score.
      </p>
    </div>
  );
}

export default function ResearchExperience({
  theme,
  accent,
  ready = true,
  motion = true,
}: {
  theme: Theme;
  accent: Accent;
  ready?: boolean;
  motion?: boolean;
}) {
  const [current, setCurrent] = useState(ACTS[0][0]);
  const go = useSectionRoute(motion);
  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        const shown = entries
          .filter((e) => e.isIntersecting)
          .sort(
            (a, b) => a.boundingClientRect.top - b.boundingClientRect.top,
          )[0];
        if (shown) setCurrent(shown.target.id);
      },
      { rootMargin: "-30% 0px -60% 0px" },
    );
    for (const [id] of ACTS) {
      const el = document.getElementById(id);
      if (el) observer.observe(el);
    }
    return () => observer.disconnect();
  }, []);
  const d = research.dataset;
  const bgAll = research.band_gap_stage_b.points.filter(
    (p) => p.population === "all",
  );
  const o0 = bgAll.find((p) => p.candidate === "O0")!,
    e1a = bgAll.find((p) => p.candidate === "E1a_mean")!;
  const win = research.band_gap_stage_b.points.filter(
    (p) => p.population === "O0_predicted_window_fixed",
  );
  const w0 = win.find((p) => p.candidate === "O0")!,
    w1 = win.find((p) => p.candidate === "E1a_mean")!;
  const iv = (base: string, method: string, population = "all") =>
    research.band_gap_stage_b.intervals.find(
      (r) =>
        r.base === base &&
        r.method === method &&
        r.level === 0.9 &&
        r.population === population,
    )!;
  const v1i = iv("O0", "U0_constant"),
    v2i = iv("E1a_mean", "U4_mondrian_zero");
  const tcAll = research.tc.points.filter((p) => p.population === "all");
  const t0 = tcAll.find((p) => p.pipeline === "O0_Tc")!,
    t3 = tcAll.find((p) => p.pipeline === "T_lgbm_D3")!,
    fr = tcAll.find((p) => p.pipeline === "FR_Tc")!;
  const high = research.tc.high_tc.find(
    (r) => r.population === "high_Tc_ge77" && r.pipeline === "T_lgbm_D3",
  );
  const unitsBetter = research.band_gap_stage_b.units.filter(
    (u) => u.delta.E1a_mean < 0,
  ).length;
  const tcBetter = research.tc.units.filter(
    (u) => u.delta.T_lgbm_D3 < 0,
  ).length;
  return (
    <div id="research" className="rx page-enter">
      <nav className="rx-nav" aria-label="Research sections">
        {ACTS.map(([id, label], i) => (
          <a
            key={id}
            href={`#${id}`}
            aria-current={current === id ? "true" : undefined}
            onClick={(e) => {
              e.preventDefault();
              go(id);
            }}
          >
            <span>{String(i + 1).padStart(2, "0")}</span>
            {label}
          </a>
        ))}
      </nav>
      <header className="rx-hero">
        <div className="rx-hero-top">
          <div>
            <p className="eyebrow">
              RESEARCH · AN INDEPENDENT COMPUTATIONAL MATERIALS INVESTIGATION
            </p>
            <h1>
              Learning beyond
              <br />
              <em>familiar chemistry.</em>
            </h1>
            <p className="rx-thesis">
              Can a model that has only ever seen a material&apos;s composition
              predict its properties for combinations of elements it has never
              encountered, and say honestly how wrong it might be? Anisometric
              studies this for experimental band gaps and superconducting
              critical temperatures, with chemical-system-grouped evaluation
              throughout.
            </p>
          </div>
          <button
            type="button"
            className="rx-hero-art"
            onClick={() => go("rx-problem")}
            aria-label="Open the chemical-space explorer"
          >
            <Landscape
              data={research.aggregates.band_gap.landscape}
              mode="density"
              units="eV"
              motion={motion}
              valueMax={4}
              decorative
              label="The chemistry the band-gap model learned from"
            />
            <span>
              {research.aggregates.band_gap.training_compositions.toLocaleString()}{" "}
              compositions the band-gap model learned from · explore ↓
            </span>
          </button>
        </div>
        <dl className="rx-figures">
          <div>
            <dt>Source records</dt>
            <dd>{d.total_source_records.toLocaleString()}</dd>
            <small>
              {d.band_gap.records.toLocaleString()} band gaps ·{" "}
              {d.tc.measurements.toLocaleString()} Tc measurements
            </small>
          </div>
          <div>
            <dt>Band-gap error, unseen chemical systems</dt>
            <dd>
              {o0.mae.toFixed(3)} <span>→</span> {e1a.mae.toFixed(3)}
              <em>eV</em>
            </dd>
            <small>
              −{(((o0.mae - e1a.mae) / o0.mae) * 100).toFixed(0)}% vs the
              Version 1 method, improved in {unitsBetter} of{" "}
              {research.band_gap_stage_b.units.length} tests
            </small>
          </div>
          <div>
            <dt>90% interval width at matched coverage</dt>
            <dd>
              {v1i.mean_width.toFixed(2)} <span>→</span>{" "}
              {v2i.mean_width.toFixed(2)}
              <em>eV</em>
            </dd>
            <small>
              coverage {pct(v1i.coverage, 1)} → {pct(v2i.coverage, 1)}
            </small>
          </div>
          <div>
            <dt>Critical-temperature error</dt>
            <dd>
              {t0.mae.toFixed(2)} <span>→</span> {t3.mae.toFixed(2)}
              <em>K</em>
            </dd>
            <small>
              R² {t0.r2?.toFixed(2)} → {t3.r2?.toFixed(2)}, improved in{" "}
              {tcBetter} of {research.tc.units.length} tests
            </small>
          </div>
        </dl>
        <p className="rx-qualifier">
          Pre-registered internal confirmation on re-partitioned data examined
          in earlier stages: matched comparisons against the original
          procedures, not independent external validation and not the measured
          accuracy of the live models.
        </p>
        <div className="rx-docs">
          <a
            className="button primary"
            href={paperUrl}
            target="_blank"
            rel="noreferrer"
          >
            Read the paper
          </a>
          <a
            className="button secondary"
            href={briefUrl}
            target="_blank"
            rel="noreferrer"
          >
            Two-page brief
          </a>
          <button
            type="button"
            className="button ghost"
            onClick={() => go("rx-laboratory")}
          >
            Test the models
          </button>
        </div>
      </header>

      <Act
        id="rx-problem"
        index="01"
        kicker="THE PROBLEM"
        title={
          <>
            New materials live where the data is <em>thin.</em>
          </>
        }
        lede={
          <p>
            A model is easiest to trust inside the chemistry it was trained on.
            This landscape shows that chemistry: every composition the Version 2
            models learned from, gathered by elemental similarity. Place any
            formula on it to see whether it lands on familiar ground or in open
            space.
          </p>
        }
      >
        <Explorer motion={motion} ready={ready} />
      </Act>

      <Act
        id="rx-representation"
        index="02"
        kicker="ACT I · REPRESENTING CHEMISTRY"
        title={
          <>
            Chemistry has to become <em>numbers.</em>
          </>
        }
        lede={
          <p>
            A formula becomes 156 descriptors: how atoms are shared, which
            orbitals hold the valence electrons, whether a charge-balanced
            compound is even possible. Try a composition and follow it into the
            model.
          </p>
        }
      >
        {ready && <RepresentationLab />}
      </Act>

      <Act
        id="rx-generalisation"
        index="03"
        kicker="ACT II · LEARNING BEYOND FAMILIAR CHEMISTRY"
        title={
          <>
            A fifth less error, <em>in every test.</em>
          </>
        }
        lede={
          <>
            <p>
              Each test holds out entire chemical systems, so the model never
              sees any compound built from the same elements. Five folds, three
              repeats, the original method refit on identical data, and every
              criterion fixed before a single outcome was scored. The
              chemistry-aware E1a ensemble lowered band-gap error from{" "}
              {o0.mae.toFixed(3)} to {e1a.mae.toFixed(3)} eV overall and from{" "}
              {w0.mae.toFixed(3)} to {w1.mae.toFixed(3)} eV in the screening
              window.
            </p>
            <details className="rx-method">
              <summary>How the confirmation was designed</summary>
              <p>
                The design pool (Version 1 training and development data) was
                used for exploratory model selection in Stage A. Finalists were
                then frozen and confirmed in Stage B on the evaluation pool:{" "}
                {o0.compositions.toLocaleString()} compositions, re-partitioned
                into chemical-system folds. That pool had been examined in
                earlier milestones, so this is an internal, pre-registered
                confirmation. Promotion required a Holm-adjusted paired
                bootstrap over chemical systems, non-inferiority on reported
                zeros, positives, the screening window and the least familiar
                third, and a minimum meaningful improvement of 0.010 eV.
              </p>
            </details>
          </>
        }
      >
        <ResultsExplorer property="bg" />
      </Act>

      <Act
        id="rx-properties"
        index="04"
        kicker="ACT III · DIFFERENT PROPERTIES, DIFFERENT REPRESENTATIONS"
        title={
          <>
            Superconductivity learns <em>something else.</em>
          </>
        }
        lede={
          <p>
            The descriptors that transformed band-gap prediction barely move
            critical temperature. Version 2 lowers Tc error from{" "}
            {t0.mae.toFixed(2)} to {t3.mae.toFixed(2)} K, but a model given only
            elemental fractions reaches {fr.mae.toFixed(2)} K in the same tests:
            for superconductors, which elements are present matters more than
            how their chemistry is summarised.
          </p>
        }
      >
        <ResultsExplorer property="tc" />
        {high && (
          <p className="rnote">
            High-Tc materials remain hard: for compositions at 77 K and above,
            predictions average {Math.abs(Number(high.bias_K)).toFixed(1)} K too
            low, and {pct(Number(high.fraction_underpredicted_by_gt20K))} are
            underpredicted by more than 20 K. Tc is predicted on the condition
            that a material is a known superconductor.
          </p>
        )}
      </Act>

      <Act
        id="rx-reliability"
        index="05"
        kicker="ACT IV · PREDICTING RESPONSIBLY"
        title={
          <>
            Knowing how wrong <em>a prediction might be.</em>
          </>
        }
        lede={
          <p>
            Version 2 band-gap intervals are{" "}
            {(
              ((v1i.mean_width - v2i.mean_width) / v1i.mean_width) *
              100
            ).toFixed(0)}
            % narrower than Version 1&apos;s at the same overall coverage, and
            in the screening window they move from{" "}
            {pct(iv("O0", "U0_constant", "O0_predicted_window_fixed").coverage)}{" "}
            to{" "}
            {pct(
              iv("E1a_mean", "U4_mondrian_zero", "O0_predicted_window_fixed")
                .coverage,
            )}{" "}
            coverage. The trick is to calibrate compositions that look like
            reported zeros separately from everything else.
          </p>
        }
      >
        <UncertaintyLab ready={ready} />
        <h3 className="rx-subhead">Choosing what to make next</h3>
        <p className="rx-subtext">
          Better point predictions place more genuine window materials at the
          top of a list and fewer reported zeros. The evidence is retrospective
          and descriptive; a ranking prioritises experiments, it does not
          predict their success.
        </p>
        {ready && <ScreeningLab />}
        <h3 className="rx-subhead">Related chemistry, separate structures</h3>
        <p className="rx-subtext">
          A composition&apos;s closest relatives differ by one element from the
          same periodic group. They are useful context, and in Version 1 they
          corrected predictions. Open any of them with an independently sourced
          crystal structure.
        </p>
        {ready && <AnalogueLab theme={theme} accent={accent} />}
      </Act>

      <Act
        id="rx-laboratory"
        index="06"
        kicker="ACT V · RESEARCH INTO PRACTICE"
        title={
          <>
            Test the models <em>yourself.</em>
          </>
        }
        lede={
          <p>
            When connected, demonstrations are computed, on this computer, by
            the same models that serve Anisometric: a new composition in about{" "}
            {(research.performance.single_investigation_cold * 1000).toFixed(0)}{" "}
            ms, a repeat in about{" "}
            {(
              research.performance.single_investigation_repeated * 1000
            ).toFixed(0)}{" "}
            ms, a 128-composition pool in{" "}
            {research.performance.batch_128_cold.toFixed(2)} s (measured local
            timings, not guarantees).
          </p>
        }
      >
        {ready ? (
          <PredictionLab />
        ) : (
          <p>Live demonstrations require a local Version 2 connection.</p>
        )}
      </Act>

      <Act
        id="rx-conclusions"
        index="07"
        kicker="CONCLUSIONS"
        title={
          <>
            What the evidence <em>supports.</em>
          </>
        }
      >
        <div className="rx-conclusions">
          <ol className="rx-contributions">
            <li>
              <b>
                Chemistry-aware representation generalises better to unseen
                chemical systems.
              </b>{" "}
              Adding charge-balance, valence-orbital and ionic descriptors
              lowered band-gap error by about a fifth in a pre-registered,
              chemical-system-grouped confirmation, consistently across all
              fifteen tests and across oxides, halides and wide gaps.
            </li>
            <li>
              <b>Representation gains are property-specific.</b> The same
              descriptors add little for superconducting Tc, where elemental
              identity carries most of the signal; the confirmed Tc model is not
              distinguishable from a fractions-only baseline.
            </li>
            <li>
              <b>Uncertainty can be made sharper without losing coverage.</b>{" "}
              Calibrating predicted-zero and positive gaps separately gives
              narrower intervals at matched coverage, with near-nominal coverage
              in the screening window.
            </li>
            <li>
              <b>Research and instrument are one system.</b> The confirmed
              procedures were rebuilt into hash-verified serving models with
              exact numerical parity, and the application keeps every earlier
              prediction as a labelled historical record.
            </li>
          </ol>
          <div className="rx-limits" id="rx-limitations">
            <h3>Where it stops</h3>
            <ul>
              <li>
                Predictions use composition only: no structure, phase, pressure
                or processing, and no phase-specific prediction.
              </li>
              <li>
                A reported zero band gap is a label, not verified metallicity.
              </li>
              <li>
                Tc is conditional on superconductivity; it does not detect it.
                The Tc serving model has no confirmed interval.
              </li>
              <li>
                Gaps above 3 eV are underpredicted (about{" "}
                {Math.abs(
                  research.band_gap_stage_b.points.find(
                    (p) =>
                      p.candidate === "E1a_mean" &&
                      p.population === "reported_gt3",
                  )!.bias,
                ).toFixed(2)}{" "}
                eV) and undercovered; high Tc is underpredicted.
              </li>
              <li>
                Extrapolation to unseen elements is unresolved: holding out
                oxygen roughly triples every procedure&apos;s error.
              </li>
              <li>
                All confirmation is internal and on previously examined data; no
                independent external validation. Stage B describes evaluated
                procedures; the serving models were built on larger populations
                and their own accuracy is not separately measured.
              </li>
              <li>
                Screening results are retrospective and descriptive, not
                prospective discovery.
              </li>
            </ul>
          </div>
        </div>
        <div className="rx-documents">
          <a href={paperUrl} target="_blank" rel="noreferrer">
            <span className="eyebrow">PAPER · VERSION 2</span>
            <b>Learning beyond familiar chemistry</b>
            <small>
              Chemical representation, generalisation and calibrated uncertainty
              for composition-based property prediction
            </small>
          </a>
          <a href={briefUrl} target="_blank" rel="noreferrer">
            <span className="eyebrow">RESEARCH BRIEF</span>
            <b>Two-page overview</b>
            <small>
              For researchers and reviewers outside computational materials
              science
            </small>
          </a>
          <a href={supplementUrl} target="_blank" rel="noreferrer">
            <span className="eyebrow">SUPPLEMENT</span>
            <b>Methods, configurations and diagnostics</b>
            <small>Full tables, search spaces and secondary analyses</small>
          </a>
          <a href={v1PaperUrl} target="_blank" rel="noreferrer">
            <span className="eyebrow">VERSION 1 · HISTORICAL</span>
            <b>Original study manuscript</b>
            <small>Preserved as published in the first investigation</small>
          </a>
        </div>
        <div className="rx-future">
          <h3>Open directions</h3>
          <p>
            Independent, temporally separated experimental data for external
            validation; structure-aware representations where phases are known;
            methods that extrapolate to unseen elements; interval procedures
            that hold for wide gaps and high Tc; and prospective screening with
            measured outcomes.
          </p>
        </div>
        <p className="rx-disclosure">
          AI-assisted independent research. Not peer reviewed; no institutional
          endorsement. Data: matbench_expt_gap (Zhuo, Mansouri Tehrani and
          Brgoch, 2018) and UCI Superconductivity Data (Hamidieh, 2018).
          Predictions are model estimates, not measurements.
        </p>
        {ready && (
          <details className="rx-archive">
            <summary>Version 1 study archive</summary>
            <Research />
          </details>
        )}
      </Act>
    </div>
  );
}
