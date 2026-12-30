import { OperationalEvidence } from "../ReviewEvidence";
import WindowComparison from "./WindowComparison";
import { Evidence, CoverageFinding, TcFinding } from "./Evidence";
/**
 * Research: an interactive account of the Anisometric investigation. Frozen
 * evidence appears as committed aggregates; live demonstrations call the local
 * Version 2 service. Each kind of evidence is labelled where it appears.
 */
import { useEffect, useId, useRef, useState } from "react";
import { useInView } from "./useInView";
import type { ReactNode } from "react";
import { RequestGate, failureText, live } from "../../data/live";
import { BG, TC, pct, research } from "../../data/research";
import {
  preparePlacement,
  placementLimit,
  unplottedFormulas,
} from "../../data/researchPlacement";
import type { Theme } from "../../brand";
import ResearchOpening from "./ResearchOpening";
import {
  StabilityChapter,
  StudySummary,
  SuperconductorTransfer,
  TransferChapter,
} from "./TransferStudy";
import { ReviewNotebook } from "../../ReviewNotebook";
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
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);
  const hint = useId();
  const gate = useRef(new RequestGate());
  const [view, visible] = useInView<HTMLDivElement>();
  const { formulas, omitted } = preparePlacement(draft);
  function drop() {
    gate.current.invalidate();
    setOverlay([]);
    setError("");
    setStatus("");
    setBusy(formulas.length > 0);
    if (!formulas.length) return;
    void gate.current.run(
      (signal) =>
        live.project(
          {
            property_id: property === "bg" ? BG : TC,
            candidates: formulas.map((formula, i) => ({
              formula,
              user_id: String(i),
            })),
          },
          signal,
        ),
      (value) => {
        setOverlay(
          value.points.map((p) => ({
            id: p.canonical_id,
            label: formulas[Number(p.user_id)] ?? p.canonical_id,
            x: p.coordinates[0],
            y: p.coordinates[1],
            value: p.base_prediction,
          })),
        );
        const unplotted = unplottedFormulas(formulas, value.points);
        setStatus(
          `Plotted ${formulas.length - unplotted.length} of ${formulas.length} submitted.` +
            (unplotted.length ? ` Not plotted: ${unplotted.join(", ")}.` : ""),
        );
        setBusy(false);
      },
      (e) => {
        setError(failureText(e));
        setBusy(false);
      },
    );
  }
  useEffect(() => {
    if (visible) drop();
    return () => gate.current.invalidate();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [property, visible]);
  return (
    <div ref={view}>
      <p className="rnote" id={hint} aria-live="polite">
        Enter up to {placementLimit} formulas, separated by commas.
        {omitted > 0 &&
          ` Only the first ${placementLimit} will be submitted; ${omitted} will be left out.`}
      </p>
      <form
        className="explorer-drop"
        onSubmit={(e) => {
          e.preventDefault();
          drop();
        }}
      >
        <input
          aria-label="Compositions to place on the landscape"
          aria-describedby={hint}
          value={draft}
          onChange={(e) => {
            gate.current.invalidate();
            setOverlay([]);
            setError("");
            setStatus("");
            setBusy(false);
            setDraft(e.target.value);
          }}
        />
        <button
          className="button secondary"
          type="submit"
          disabled={busy || !formulas.length}
        >
          {busy ? "Placing…" : "Place"}
        </button>
      </form>
      <p className="rnote" role="status">
        {busy ? "Projecting formulas…" : status}
      </p>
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
  offline,
  onOffline,
  ready = true,
  motion = true,
}: {
  theme: Theme;
  offline: boolean;
  onOffline: (next: boolean) => void;
  ready?: boolean;
  motion?: boolean;
}) {
  const go = useSectionRoute(motion);
  const sections = [
    ["research", "Overview"],
    ...ACTS.filter(([id]) => ready || id !== "rx-laboratory"),
  ];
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
      <ResearchOpening
        full
        live={ready}
        motion={motion}
        sections={sections}
        go={go}
        documents={{
          "Research brief": briefUrl,
          Manuscript: paperUrl,
          Supplement: supplementUrl,
        }}
      />
      <StudySummary />
      <Act
        id="rx-problem"
        index="01"
        kicker="THE PROBLEM"
        title={<>Which chemistry did the models see?</>}
        lede={
          <p>
            Nearby cells group materials with similar composition descriptors.
            Switch datasets to compare the clusters.
          </p>
        }
      >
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
        id="rx-transfer"
        index="04"
        kicker="LEARNING FROM CALCULATIONS"
        title={
          <>
            Can calculations teach <em>measurement?</em>
          </>
        }
        lede={
          <p>
            Making and measuring a material is slow. Calculating one is far
            quicker, so there are many more calculations, but they carry their
            own errors. We trained models on 56,750 calculated compounds first,
            then taught them with the measurements.
          </p>
        }
      >
        <TransferChapter />
      </Act>

      <Act
        id="rx-stability"
        index="05"
        kicker="STABILITY"
        title={
          <>
            Would it <em>hold together?</em>
          </>
        }
        lede={
          <p>
            A formula can have perfect properties on paper and still fall apart
            into something else. The test is energy: is there a mixture of known
            compounds with the same atoms and less energy?
          </p>
        }
      >
        <StabilityChapter />
      </Act>

      <Act
        id="rx-properties"
        index="06"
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
        <SuperconductorTransfer />
      </Act>

      <Act
        id="rx-reliability"
        index="07"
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
          {ready
            ? "Explore a sample interval or enter a formula for a live estimate."
            : "Explore a sample interval."}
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
          <AnalogueLab offline={offline} onOffline={onOffline} theme={theme} />
        )}
      </Act>

      <Act
        id="rx-laboratory"
        index="08"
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
          <p>Connect to the prediction service to try your own formulas.</p>
        )}
      </Act>

      <Act
        id="rx-conclusions"
        index="09"
        kicker="CONCLUSIONS"
        title={
          <>
            What the evidence <em>supports.</em>
          </>
        }
      >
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
        <div className="rx-conclusions">
          <ol className="rx-contributions">
            <li>
              <b>Grouped band-gap error fell by about 20% overall.</b> This
              comparison held out entire chemical systems.
            </li>
            <li>
              <b>Calculations can stand in for scarce measurements.</b> Models
              taught by calculated compounds predicted measured band gaps and
              formation enthalpies better, on families of elements they had
              never seen.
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
                The model uses composition alone. It cannot distinguish phases
                or processing conditions.
              </li>
              <li>A reported zero band gap does not prove metallicity.</li>
              <li>
                Tc estimates assume superconductivity. No calibrated Tc interval
                is available.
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
        <ReviewNotebook />
        <a className="research-link" href="#research">
          Return to overview
        </a>
      </Act>
    </div>
  );
}
