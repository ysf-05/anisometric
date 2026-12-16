import { OperationalEvidence } from "../ReviewEvidence";
import WindowComparison from "./WindowComparison";
import { Evidence, CoverageFinding, TcFinding } from "./Evidence";
/**
 * Research: an interactive account of the Anisometric investigation. Frozen
 * evidence appears as committed aggregates; live demonstrations call the local
 * Version 2 service. Each kind of evidence is labelled where it appears.
 */
import { useEffect, useRef, useState } from "react";
import { useInView } from "./useInView";
import type { ReactNode } from "react";
import { RequestGate, failureText, live } from "../../data/live";
import { BG, TC, pct, research } from "../../data/research";
import type { Accent, Theme } from "../../brand";
import Landscape from "./Landscape";
import Explorer, { type PlacementProps } from "./Explorer";

import RepresentationLab from "./RepresentationLab";
import ResultsExplorer from "./ResultsExplorer";
import UncertaintyLab from "./UncertaintyLab";
import LiveInterval from "./LiveInterval";
import ScreeningLab from "./ScreeningLab";
import AnalogueLab from "./AnalogueLab";
import PredictionLab from "./PredictionLab";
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

function Placement({ property, setOverlay }: PlacementProps) {
  const [draft, setDraft] = useState("CdTe, GaN, SrTiO3, CsPbI3");
  const [error, setError] = useState("");
  const gate = useRef(new RequestGate());
  const [view, visible] = useInView<HTMLDivElement>();
  function drop(text = draft, prop = property) {
    gate.current.invalidate();
    setOverlay([]);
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
    if (visible) drop(draft, property);
    return () => gate.current.invalidate();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [property, visible]);
  return (
    <div ref={view}>
      {" "}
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
          onChange={(e) => {
            gate.current.invalidate();
            setOverlay([]);
            setError("");
            setDraft(e.target.value);
          }}
        />
        <button className="button secondary" type="submit">
          Place
        </button>
      </form>
      {error && (
        <p className="rerror" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}
export default function ResearchExperience({
  theme,
  accent,
  offline,
  onOffline,
  ready = true,
  motion = true,
}: {
  theme: Theme;
  accent: Accent;
  offline: boolean;
  onOffline: (next: boolean) => void;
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
    t3 = tcAll.find((p) => p.pipeline === "T_lgbm_D3")!;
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
        <label className="rx-contents">
          Contents
          <select value={current} onChange={(e) => go(e.target.value)}>
            {ACTS.map(([id, label]) => (
              <option key={id} value={id}>
                {label}
              </option>
            ))}
          </select>
        </label>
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
              reference, with lower error in {unitsBetter} of{" "}
              {research.band_gap_stage_b.units.length} fold and repeat
              comparisons
            </small>
            <a className="research-link" href="#rx-generalisation">
              How was this measured?
            </a>
          </div>
          <div>
            <dt>90% interval width at similar coverage</dt>
            <dd>
              {v1i.mean_width.toFixed(2)} <span>→</span>{" "}
              {v2i.mean_width.toFixed(2)}
              <em>eV</em>
            </dd>
            <small>
              coverage {pct(v1i.coverage, 1)} → {pct(v2i.coverage, 1)}
            </small>
            <a className="research-link" href="#rx-reliability">
              How was this measured?
            </a>
          </div>
          <div>
            <dt>Critical-temperature error</dt>
            <dd>
              {t0.mae.toFixed(2)} <span>→</span> {t3.mae.toFixed(2)}
              <em>K</em>
            </dd>
            <small>
              R² {t0.r2?.toFixed(2)} → {t3.r2?.toFixed(2)}, improved in{" "}
              {tcBetter} of {research.tc.units.length} fold and repeat
              comparisons
            </small>
            <a className="research-link" href="#rx-properties">
              How was this measured?
            </a>
          </div>
        </dl>
        <p className="rx-qualifier">
          The study used previously examined data. Independent validation and
          prospective discovery remain open questions.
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
            disabled={!ready}
            onClick={() => go("rx-laboratory")}
          >
            Try a formula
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
            The landscape groups training compositions by descriptor similarity.
            Cells with fewer than five compositions are withheld.
          </p>
        }
      >
        <a className="research-link" href="#rx-generalisation">
          Follow the evidence from chemistry to errors →
        </a>
        <Explorer motion={motion} placement={ready ? Placement : undefined} />
      </Act>

      <Act
        id="rx-representation"
        index="02"
        kicker="CHEMICAL COMPOSITION"
        title={
          <>
            Chemistry has to become <em>numbers.</em>
          </>
        }
        lede={
          <p>
            A formula becomes 156 descriptors: how atoms are shared, which
            orbitals hold the valence electrons, whether a charge-balanced
            combination of charges is feasible under the descriptor rules. This
            is one way to represent a material using its formula alone.
          </p>
        }
      >
        {ready && <RepresentationLab />}
      </Act>

      <Act
        id="rx-generalisation"
        index="03"
        kicker="UNFAMILIAR CHEMISTRY"
        title={
          <>
            A fifth less error <em>overall.</em>
          </>
        }
        lede={
          <>
            <p>
              Each test held out entire chemical systems. The reference method
              missed by {o0.mae.toFixed(3)} eV on average, compared with{" "}
              {e1a.mae.toFixed(3)} eV for the ensemble. The ensemble had lower
              error in all 15 comparisons. These tests compare complete methods
              and cannot isolate a single cause.
            </p>
            <Evidence kind="gap" />
            <details className="rx-method">
              <summary>How the comparison works</summary>
              <p className="d-lede">
                {o0.compositions.toLocaleString()} compositions, grouped by
                chemical system.
              </p>
              <ul className="d-list checks">
                <li>
                  Each system appears on only one side of a train–test split.
                </li>
                <li>
                  Uncertainty comes from resampling whole systems, because
                  related compositions are not independent.
                </li>
                <li>Results are adjusted for multiple comparisons.</li>
              </ul>
              <p className="d-note">
                The evaluation used previously examined data.
              </p>
            </details>
          </>
        }
      >
        <WindowComparison />
        <ResultsExplorer property="bg" />
        <a className="research-link" href="#rx-reliability">
          Next, see when the intervals miss →
        </a>
      </Act>

      <Act
        id="rx-properties"
        index="04"
        kicker="SUPERCONDUCTIVITY"
        title={
          <>
            Can we beat <em>fractions alone?</em>
          </>
        }
        lede={<TcFinding />}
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
        kicker="UNCERTAINTY"
        title={
          <>
            Knowing how wrong <em>a prediction might be.</em>
          </>
        }
        lede={
          <>
            <p>
              The band-gap intervals were{" "}
              {(
                ((v1i.mean_width - v2i.mean_width) / v1i.mean_width) *
                100
              ).toFixed(0)}
              % narrower than constant-width intervals at similar overall
              coverage. Within the screening window, coverage rose from{" "}
              {pct(
                iv("O0", "U0_constant", "O0_predicted_window_fixed").coverage,
              )}{" "}
              to{" "}
              {pct(
                iv("E1a_mean", "U4_mondrian_zero", "O0_predicted_window_fixed")
                  .coverage,
              )}
              . The method calibrates intervals separately for very small
              predicted gaps and for larger gaps.
            </p>
            <CoverageFinding />
          </>
        }
      >
        <p className="rnote">
          The slider shows illustrative interval geometry. Only a submitted
          formula produces a live estimate.
        </p>
        <UncertaintyLab query={ready ? LiveInterval : undefined} />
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
          same periodic group. Explore these relationships alongside
          independently sourced crystal structures. Related compositions provide
          context without changing the estimate.
        </p>
        {ready && (
          <AnalogueLab
            offline={offline}
            onOffline={onOffline}
            theme={theme}
            accent={accent}
          />
        )}
      </Act>

      <Act
        id="rx-laboratory"
        index="06"
        kicker="PREDICTION LAB"
        title={
          <>
            Try a formula <em>yourself.</em>
          </>
        }
        lede={
          <p>
            Run the examples to compare live estimates with published values, or
            enter your own formulas and measurements.
          </p>
        }
      >
        {ready ? (
          <PredictionLab />
        ) : (
          <p>
            Connect to the local prediction service to try your own formulas.
          </p>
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
              <b>Grouped band-gap error fell by about 20% overall.</b> This
              comparison held out entire chemical systems.
            </li>
            <li>
              <b>The Tc comparison remains inconclusive.</b> In a post hoc
              comparison, the selected model showed no clear advantage over
              elemental fractions alone.
            </li>
            <li>
              <b>Uncertainty can be made sharper without losing coverage.</b>{" "}
              Calibrating predicted-zero and positive gaps separately gives
              narrower intervals at similar coverage, with near-nominal coverage
              in the screening window.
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
                No calibrated Tc interval is available.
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
                The study used previously examined data. Independent tests would
                be needed to establish accuracy on new materials.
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
            <span className="eyebrow">RESEARCH PAPER</span>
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
            <span className="eyebrow">Supplementary information</span>
            <b>Methods, configurations and diagnostics</b>
            <small>Full tables, search spaces and secondary analyses</small>
          </a>
          <a href={v1PaperUrl} target="_blank" rel="noreferrer">
            <span className="eyebrow">EARLIER STUDY</span>
            <b>Original study manuscript</b>
            <small>Background and original findings</small>
          </a>
        </div>
        <details className="rx-archive">
          <summary>Earlier study: band-gap screening results</summary>
          <p className="d-lede">
            A different model and evaluation split. These results do not measure
            the accuracy of the current predictor.
          </p>
          <OperationalEvidence />
        </details>
        <div className="rx-future">
          <h3>Open directions</h3>
          <ul className="d-list">
            <li>
              Validate against independent experiments reported after the
              training period.
            </li>
            <li>Include crystal structures where the phase is known.</li>
            <li>Test whether predictions generalise to unseen elements.</li>
            <li>
              Improve interval coverage for wide gaps and develop intervals for
              high Tc.
            </li>
            <li>
              Screen candidates prospectively and compare predictions with
              measurements.
            </li>
          </ul>
        </div>
        <p className="rx-disclosure">
          Independent research. No peer review or institutional endorsement.
          Sources include matbench_expt_gap (Zhuo, Mansouri Tehrani and Brgoch,
          2018) and UCI Superconductivity Data (Hamidieh, 2018). Predictions are
          model estimates, not measurements.
        </p>
      </Act>
    </div>
  );
}
