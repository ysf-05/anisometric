import CopyLink from "./CopyLink";
import { ElementFocus, DescriptorReadout, FractionPlate } from "./Specimen";
import {
  OperationalEvidence,
  IntervalHistoricalContext,
} from "./ReviewEvidence";
import PredictionInterval from "./PredictionInterval";
import InfoTip from "./InfoTip";
import AnalogueCard from "./AnalogueCard";
import {
  HistoricalBanner,
  LevelChoice,
  PredictionEvidence,
  SupportCaution,
  qualification,
} from "./VersionContext";
import {
  cautions,
  compatibleInterval,
  identityText,
  isV2,
} from "../data/version";
import type { RegistryEntry } from "../data/live";
import type { Theme } from "../brand";
import { properties } from "../brand";
import { Component, lazy, Suspense, useState } from "react";
import type { ReactNode } from "react";
import { reviewEvidence, identityLabel } from "../data/reviewEvidence";
import { compoundName } from "../data/formulaCatalogue";
import type { LookupState } from "../data/structureLookup";
const loadCrystal = () => import("./CuratedCrystal");
const CuratedCrystal = lazy(loadCrystal);

// Start loading the renderer alongside a requested prediction. No model
// request, project access or WebGL context is created by these imports.
export function prepareCrystal() {
  const connection = (
    navigator as Navigator & { connection?: { saveData?: boolean } }
  ).connection;
  if (connection?.saveData) return;
  void loadCrystal().catch(() => {});
  void import("../viewer/CrystalCanvas").catch(() => {});
}
class StructureBoundary extends Component<
  { children: ReactNode },
  { failed: boolean }
> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? (
      <section className="crystal-empty structure-unavailable" role="alert">
        <h2>Structural display unavailable.</h2>
        <p>
          The structure viewer could not load. Your prediction is unaffected.
          Reload the page to try again.
        </p>
      </section>
    ) : (
      this.props.children
    );
  }
}
import "./investigation.css";
import { friendlyError } from "../data/live";
import type { PredictionResponse, PredictionRow } from "../data/live";
import type { StructureSelection } from "../data/projects";
import { Button, Formula, Notice } from "./ui";

const ANION_LIKE = new Set([
  "N",
  "P",
  "As",
  "Sb",
  "Bi",
  "O",
  "S",
  "Se",
  "Te",
  "F",
  "Cl",
  "Br",
  "I",
  "H",
  "C",
  "B",
  "Si",
]);

/** Readable integer formula from a canonical identity such as "O:1/2|Zn:1/2". */
export function formulaFromCanonical(canonical: string) {
  const parts = canonical.split("|").map((piece) => {
    const [element, fraction = ""] = piece.split(":");
    const [n, d] = fraction.split("/").map(Number);
    return { element, n, d: d || 1 };
  });
  if (
    parts.some(
      (p) =>
        !p.element ||
        !Number.isInteger(p.n) ||
        !Number.isInteger(p.d) ||
        p.n <= 0,
    )
  )
    return canonical;
  const gcd = (a: number, b: number): number => (b ? gcd(b, a % b) : a);
  const lcm = parts.reduce((m, p) => (m * p.d) / gcd(m, p.d), 1);
  const counts = parts.map((p) => (p.n * lcm) / p.d);
  const common = counts.reduce((g, c) => gcd(g, c));
  return parts
    .map((p, i) => ({ ...p, count: counts[i] / common }))
    .sort(
      (a, b) =>
        Number(ANION_LIKE.has(a.element)) - Number(ANION_LIKE.has(b.element)) ||
        a.element.localeCompare(b.element),
    )
    .map((p) => p.element + (p.count === 1 ? "" : p.count))
    .join("");
}

function identityChip(status: PredictionRow["identity_status"] | undefined) {
  if (!status) return null;
  if (status.known_training)
    return {
      text: "In the training data",
      detail:
        "The model was fitted on this composition, so this prediction is in-sample and likely to look more accurate than it would for a new material.",
    };
  if (status.previously_evaluated)
    return {
      text: "In the evaluation benchmark",
      detail: "This composition was used to evaluate the model historically.",
    };
  if (status.cohorts.length || !status.new_to_dataset)
    return {
      text: "In a benchmark reference set",
      detail: "This composition appears in an available benchmark reference.",
    };
  return {
    text: "Not in the benchmark references",
    detail:
      "Not found in the available frozen reference sets. This is not a novelty claim — the material may be well known elsewhere.",
  };
}

const palette = [
  "var(--accent)",
  "color-mix(in srgb, var(--accent) 50%, var(--bg))",
  "color-mix(in srgb, var(--fg) 60%, var(--bg))",
  "color-mix(in srgb, var(--accent) 25%, var(--bg))",
  "color-mix(in srgb, var(--fg) 30%, var(--bg))",
  "color-mix(in srgb, var(--warning) 60%, var(--bg))",
];

export default function LiveAnalysis({
  response,
  row = response.results[0],
  added,
  onShortlist,
  onSave,
  onCompare,
  onExplore,
  onDiscover,
  profile,
  link,
  caution,
  measured,
  onOpenCompare,
  inComparison = false,
  onInvestigate,
  theme,
  structuralSelection,
  onStructureSelection,
  lookup,
  offline,
  onOffline,
  onLookup,
  historical = false,
  detailed = false,
  entry,
  onRepredict,
  onIntervalLevel,
}: {
  /** Registry entry of the model that produced this response, if it is live. */
  entry?: RegistryEntry | null;
  /** Explicit new Version 2 prediction of a historical record's formula. */
  onRepredict?: () => void;
  /** Predict again at another nominal interval level (Version 2 band gap). */
  onIntervalLevel?: (level: 0.8 | 0.9 | 0.95) => void;
  structuralSelection?: StructureSelection;
  onStructureSelection?: (v: StructureSelection) => void;
  response: PredictionResponse;
  row?: PredictionRow;
  added: boolean;
  onShortlist: () => void;
  onSave?: () => void;
  onCompare?: () => void;
  onExplore?: () => void;
  onDiscover?: () => void;
  /** The rest of the material’s properties, shown between this result and the next steps. */
  profile?: React.ReactNode;
  /** Address that opens this material again. */
  link?: string;
  /** Shown directly under the estimate. */
  caution?: React.ReactNode;
  /** A published measurement, shown ahead of the estimate. */
  measured?: React.ReactNode;
  /** Add to the comparison and open the Compare workspace. */
  onOpenCompare?: () => void;
  inComparison?: boolean;
  /** Start a new live investigation of another formula. */
  onInvestigate?: (formula: string) => void;
  theme: Theme;
  lookup?: LookupState;
  offline?: boolean;
  onOffline?: (value: boolean) => void;
  onLookup?: () => void;
  historical?: boolean;
  detailed?: boolean;
}) {
  const [plate, setPlate] = useState<{
    row: PredictionRow;
    view: string;
  } | null>(null);
  const [focus, setFocus] = useState<{
    row: PredictionRow;
    symbol: string | null;
  } | null>(null);
  if (!row || row.error || !row.point)
    return (
      <Notice>
        {row?.error
          ? `${friendlyError(row.error.code, row.error.message)} (${row.error.code})`
          : "No prediction was returned for this input."}
      </Notice>
    );
  const v2 = isV2(response);
  const interval = compatibleInterval(response, row);
  const tc = response.units === "K";
  const weak = v2 && cautions(row).some((c) => c !== "imputed_descriptors");
  // Contextual notes, shown only where they apply (Stage B, procedure-level).
  const wideGap =
    v2 && !tc && (row.point.base >= 3 || (interval?.upper ?? 0) > 3);
  const highTc = v2 && tc && row.point.base >= 40;
  const spec = properties.find((p) => p.id === response.property_id);
  const propertyName = spec?.label ?? response.property_id;
  const name = compoundName(row.original_formula!);
  const chip = v2
    ? identityText(row, response)
    : identityChip(row.identity_status);
  const showChip =
    chip &&
    (row.identity_status?.known_training ||
      row.identity_status?.previously_evaluated);
  const point = row.point.base;
  const corrected = row.point.analogue_corrected;
  const difference = typeof corrected === "number" ? corrected - point : null;
  // A material disagreement is shown prominently; smaller differences stay in
  // the analogue card and technical details.
  const disagrees = !tc && difference !== null && Math.abs(difference) >= 0.1;
  const ev = reviewEvidence;
  const bandGapEvidence =
    !tc &&
    response.property_id === ev.property_id &&
    response.model_version === ev.model_version;
  const operational = bandGapEvidence && point >= 0.8 && point <= 2.5;
  const fmt = (v: number) => `${v.toFixed(2)} ${response.units}`;
  // Keep general model scope in the source details. The packet retains all warnings.
  const notices = v2
    ? row.warnings.filter(
        (w) =>
          ![
            "property_scope",
            "known_training",
            "calibration_cohort",
            "unseen_elements",
            "missing_features_imputed",
          ].includes(w.code),
      )
    : row.warnings;
  const unavailable = Object.entries(row.unavailable).filter(
    ([key]) => !(v2 && tc && key === "intervals"),
  );
  const view = plate?.row === row ? plate.view : "Structure";
  const fractions = Object.entries(row.atomic_fractions ?? {});
  const total = fractions.reduce((a, [, f]) => a + f, 0) || 1;
  return (
    <ElementFocus.Provider
      value={{
        interactive: true,
        symbol: focus?.row === row ? focus.symbol : null,
        choose: (symbol) => setFocus({ row, symbol }),
      }}
    >
      <div className="analysis page-enter live-investigation">
        <HistoricalBanner response={response} onRepredict={onRepredict} />
        <header className="material-head">
          <div className="material-identity">
            <h1>
              <Formula value={row.original_formula!} />
            </h1>
            <div className="material-caption">
              <p className="eyebrow">{propertyName}</p>
              {(name || showChip) && (
                <p className="material-subtitle">
                  {name && <span className="material-name">{name}</span>}
                  {chip && showChip && (
                    <span className="identity-chip">
                      {chip.text}
                      <InfoTip label="benchmark status">{chip.detail}</InfoTip>
                    </span>
                  )}
                </p>
              )}
            </div>
          </div>
          <button
            className="skip-estimate"
            onClick={() => {
              const result =
                document.querySelector<HTMLElement>(".viewer-prediction");
              result?.focus({ preventScroll: true });
              result?.scrollIntoView({ block: "start" });
            }}
          >
            {tc ? "Conditional Tc" : "Prediction"}{" "}
            <strong>
              {point.toFixed(2)} {response.units} ↓
            </strong>
          </button>
        </header>
        {tc && !v2 && (
          <Notice>
            This estimates the critical temperature{" "}
            <b>assuming the material is a known superconductor</b>. It cannot
            determine whether this composition is superconducting. Tc has no
            prediction interval, related-material adjustment or discovery
            ranking.
          </Notice>
        )}
        <div className="investigation-grid">
          <aside
            className={`viewer-prediction prediction-card ${weak ? "weak-support" : ""}`}
            aria-label="Live composition prediction"
            tabIndex={-1}
          >
            {measured}
            <div className="prediction-plot">
              <p className="eyebrow">
                PREDICTED {(spec?.short ?? propertyName).toUpperCase()}
                {v2 && (
                  <InfoTip label="what is predicted">
                    {qualification(entry, "estimand") ??
                      response.target_estimand}
                  </InfoTip>
                )}
                {weak && (
                  <span className="weak-support-tag">Limited support</span>
                )}
              </p>
              <div className="hero-number">
                {point.toFixed(2)}
                <span>{response.units}</span>
              </div>
              {tc && v2 && (
                <p className="context-line">
                  Assumes the material is a known superconductor.
                </p>
              )}
              {v2 && <SupportCaution row={row} />}
              <PredictionInterval
                point={point}
                corrected={disagrees ? corrected : null}
                interval={interval}
                units={response.units}
                description="Composition-only prediction."
              />
            </div>
            <div className="prediction-context">
              {v2 ? (
                <dl className="prediction-facts">
                  <div className="interval-fact">
                    <dt>
                      Prediction interval
                      <InfoTip label="the prediction interval">
                        {tc
                          ? qualification(entry, "no_interval")
                          : qualification(entry, "interval")}
                      </InfoTip>
                    </dt>
                    <dd>
                      {interval ? (
                        <>
                          {interval.lower.toFixed(2)}–
                          {interval.upper.toFixed(2)} {response.units}
                          <small>
                            nominal {Math.round(interval.level * 100)}%
                          </small>
                        </>
                      ) : (
                        <small>{tc ? "None for Tc" : "Not available"}</small>
                      )}
                    </dd>
                    {interval && (
                      <LevelChoice
                        level={interval.level}
                        onLevel={historical ? undefined : onIntervalLevel}
                      />
                    )}
                  </div>
                </dl>
              ) : (
                <dl className="prediction-facts">
                  <div>
                    <dt>
                      Prediction interval
                      <InfoTip label="the prediction interval">
                        A standard nominal{" "}
                        {interval ? interval.level * 100 : 90}% conformal
                        interval around the predicted value. Historically such
                        intervals contained the reported value for{" "}
                        {(
                          ev.overall_interval.values.composition_coverage * 100
                        ).toFixed(0)}
                        % of held-out compositions overall but{" "}
                        {(
                          ev.operational_interval.values.composition_coverage *
                          100
                        ).toFixed(0)}
                        % of predictions between 0.8 and 2.5 eV. It is not a
                        probability for this material, and coverage can fail for
                        unfamiliar chemistry.
                      </InfoTip>
                    </dt>
                    <dd>
                      {interval ? (
                        <>
                          {interval.lower.toFixed(2)}–
                          {interval.upper.toFixed(2)} {response.units}
                          <small>nominal {interval.level * 100}%</small>
                        </>
                      ) : (
                        <small>
                          {tc
                            ? "No calibrated Tc intervals exist"
                            : "Not available"}
                        </small>
                      )}
                    </dd>
                  </div>
                  <div>
                    <dt>
                      Model spread
                      <InfoTip label="model spread">
                        Ensemble sample standard deviation: how much the
                        individual models of the ensemble disagree. It describes
                        model variability — not a calibrated uncertainty or a
                        probability.
                      </InfoTip>
                    </dt>
                    <dd>
                      {typeof row.uncertainty?.ensemble_sd === "number"
                        ? fmt(row.uncertainty.ensemble_sd)
                        : "Unavailable"}
                    </dd>
                  </div>
                  <div>
                    <dt>
                      Typical error near this value
                      <InfoTip label="typical error">
                        Out-of-fold (OOF) predicted-error scale: the median
                        absolute error of frozen training predictions in the
                        same predicted-value range. A model estimate — not a
                        calibrated interval or probability.
                      </InfoTip>
                    </dt>
                    <dd>
                      {typeof row.uncertainty?.predicted_error_scale ===
                      "number"
                        ? fmt(row.uncertainty.predicted_error_scale)
                        : "Unavailable"}
                    </dd>
                  </div>
                </dl>
              )}
              {disagrees && (
                <div className="disagreement" role="note">
                  <b>
                    A related-material adjustment gives {fmt(corrected!)} (
                    {difference! > 0 ? "+" : "−"}
                    {fmt(Math.abs(difference!))}).
                  </b>{" "}
                  It is a separate method, not necessarily more accurate, and
                  the interval above does not apply to it.
                </div>
              )}
              {caution}
              {wideGap && (
                <p className="context-line">
                  <b>Wide gaps tend to be underestimated.</b>
                </p>
              )}
              {highTc && (
                <p className="context-line">
                  <b>High Tc tends to be underestimated.</b>
                </p>
              )}
              {bandGapEvidence && (
                <p className="reliability-line">
                  {operational ? (
                    <>
                      <b>Less reliable range.</b> Past predictions between 0.8
                      and 2.5 eV had a mean absolute error of{" "}
                      {ev.operational.values.mae_eV.toFixed(2)} eV (vs{" "}
                      {ev.primary.values.mae_eV.toFixed(2)} eV overall), and
                      their 90% intervals held the reported value{" "}
                      {(
                        ev.operational_interval.values.composition_coverage *
                        100
                      ).toFixed(0)}
                      % of the time.
                    </>
                  ) : (
                    <>
                      Past mean absolute error:{" "}
                      {ev.primary.values.mae_eV.toFixed(2)} eV across{" "}
                      {ev.primary.values.compositions} held-out compositions.
                      Unfamiliar chemistry can be less accurate.
                    </>
                  )}
                </p>
              )}
              {v2 && entry && (
                <details
                  className="evidence-details"
                  key={`evidence-v2-${detailed}`}
                  open={detailed}
                >
                  <summary>How reliable is this prediction?</summary>
                  {wideGap && (
                    <p className="d-note">{qualification(entry, "wide_gap")}</p>
                  )}
                  {highTc && (
                    <p className="d-note">{qualification(entry, "high_tc")}</p>
                  )}
                  <PredictionEvidence entry={entry} />
                  {qualification(entry, "chemical_support") && (
                    <p className="d-note">
                      {qualification(entry, "chemical_support")}
                    </p>
                  )}
                </details>
              )}
              {!tc && !v2 && (
                <details
                  className="evidence-details"
                  key={`evidence-${detailed}`}
                  open={detailed}
                >
                  <summary>How reliable is this prediction?</summary>
                  <OperationalEvidence />
                  {interval && (
                    <IntervalHistoricalContext response={response} row={row} />
                  )}
                  <ul className="d-list limits">
                    <li>
                      The interval covers the predicted value only, not the
                      related-material adjustment.
                    </li>
                    <li>
                      No independent external validation has been performed.
                    </li>
                  </ul>
                </details>
              )}
              <div className="material-actions">
                <Button
                  kind={added ? "secondary" : "primary"}
                  onClick={onShortlist}
                >
                  {added ? "In shortlist" : "Add to shortlist"}
                </Button>
                {onCompare &&
                  (inComparison && onOpenCompare ? (
                    <Button onClick={onOpenCompare}>Open comparison</Button>
                  ) : (
                    <Button onClick={onCompare}>Add to comparison</Button>
                  ))}
                {onSave && (
                  <Button kind="ghost" onClick={onSave}>
                    Save investigation
                  </Button>
                )}
                {link && <CopyLink url={link} />}
              </div>
              {v2 && <DescriptorReadout row={row} />}
            </div>
          </aside>
          <details className="structure-fold" key={row.canonical_id} open>
            <summary>Material views</summary>
            <div
              className="specimen-modes"
              role="group"
              aria-label="Specimen view"
            >
              {[
                "Structure",
                ...(fractions.length ? ["Composition"] : []),
                ...(v2 &&
                row.chemical_support &&
                "cautions" in row.chemical_support
                  ? ["Support"]
                  : []),
              ].map((name) => (
                <button
                  key={name}
                  aria-pressed={view === name}
                  onClick={() => setPlate({ row, view: name })}
                >
                  {name}
                </button>
              ))}
              <button
                onClick={() => {
                  const target =
                    document.querySelector<HTMLDetailsElement>(
                      ".composition-fold",
                    );
                  if (!target) return;
                  target.open = true;
                  const card =
                    target.querySelector<HTMLElement>(".analogue-card");
                  if (card) {
                    card.tabIndex = -1;
                    card.focus({ preventScroll: true });
                    card.scrollIntoView({ block: "center" });
                  }
                }}
              >
                Related ↓
              </button>
            </div>
            {view === "Composition" && (
              <FractionPlate
                row={row}
                showStructure={() => {
                  setPlate(null);
                  document
                    .querySelector<HTMLButtonElement>(".specimen-modes button")
                    ?.focus();
                }}
              />
            )}
            {view === "Support" && (
              <section className="support-plate">
                <p className="eyebrow">{row.chemical_system}</p>
                <h2>How familiar is this chemistry?</h2>
                <DescriptorReadout row={row} expanded />
                <SupportCaution row={row} />
              </section>
            )}
            <div hidden={view !== "Structure"} className="specimen-crystal">
              <StructureBoundary
                key={`${response.property_id}:${row.canonical_id}`}
              >
                <Suspense
                  fallback={
                    <section className="structure-progress" role="status">
                      <p>Loading the structure viewer…</p>
                    </section>
                  }
                >
                  <CuratedCrystal
                    savedSelection={structuralSelection}
                    onSelection={onStructureSelection}
                    response={response}
                    row={row}
                    theme={theme}
                    lookup={lookup}
                    offline={offline}
                    onOffline={onOffline}
                    onLookup={onLookup}
                    historical={historical}
                  />
                </Suspense>
              </StructureBoundary>
            </div>
          </details>
          <details
            className="composition-fold"
            open={!window.matchMedia("(max-width: 760px)").matches}
          >
            <summary>Composition and chemical analogues</summary>
            <div className="analysis-secondary">
              <section className="composition-card">
                <h2>Composition</h2>
                <div className="composition-body">
                  <div
                    className="composition-stack"
                    role="img"
                    aria-label={
                      "Atomic fractions: " +
                      fractions
                        .map(([s, f]) => `${s} ${(f * 100).toFixed(1)}%`)
                        .join(", ")
                    }
                  >
                    {fractions.map(([s, f], i) => (
                      <span
                        key={s}
                        style={{
                          width: `${(f / total) * 100}%`,
                          background: palette[i % palette.length],
                        }}
                      />
                    ))}
                  </div>
                  <ul className="composition-legend">
                    {fractions.map(([s, f], i) => (
                      <li key={s}>
                        <i
                          style={{ background: palette[i % palette.length] }}
                        />
                        <b translate="no">{s}</b>
                        <span>{(f * 100).toFixed(1)}%</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </section>
              <AnalogueCard
                response={response}
                row={row}
                canonicalFormula={formulaFromCanonical}
                onInvestigate={onInvestigate}
                onExplore={onExplore}
              />
            </div>
          </details>
        </div>
        {(notices.length > 0 || unavailable.length > 0) && (
          <div className="investigation-notices">
            {notices.map((warning, i) => (
              <Notice key={`${warning.code}:${i}`} compact>
                {warning.message}
              </Notice>
            ))}
            {unavailable.map(([key, reason]) => (
              <Notice key={key} compact>
                {reason}
              </Notice>
            ))}
          </div>
        )}
        {profile}
        {(onCompare || onExplore || onDiscover) && (
          <nav className="next-steps" aria-label="Next steps">
            <p className="eyebrow">WHAT NEXT?</p>
            <div>
              {onCompare && (
                <button
                  type="button"
                  onClick={onOpenCompare ?? onCompare}
                  aria-label="Compare materials"
                >
                  <b>Compare materials</b>
                  <span>
                    Open a side-by-side comparison with this material, then add
                    others.
                  </span>
                </button>
              )}
              {onExplore && (
                <button
                  type="button"
                  onClick={onExplore}
                  aria-label="Explore related materials"
                >
                  <b>Explore related materials</b>
                  <span>
                    See it in chemical space and on the periodic table.
                  </span>
                </button>
              )}
              {onDiscover && (
                <button
                  type="button"
                  onClick={onDiscover}
                  aria-label="Screen candidates"
                >
                  <b>Screen candidates</b>
                  <span>Rank a list of materials against a target range.</span>
                </button>
              )}
            </div>
          </nav>
        )}
        <details
          className="technical-details"
          key={`technical-${detailed}`}
          open={detailed}
        >
          <summary>Data sources and limitations</summary>
          {v2 ? (
            <div className="technical-grid estimate-details">
              <div>
                <h3>This estimate</h3>
                <p className="d-lede">
                  {tc
                    ? "The median reported critical temperature, assuming the material is a known superconductor."
                    : response.model_version.includes("atlas")
                      ? "Predicted from the elements in your formula and their proportions, with help from calculated properties. Those come from the Materials Project where this compound is on record, and from our own estimates where it isn’t."
                      : "Predicted from the elements in your formula and their proportions."}
                </p>
                <ul className="d-list limits">
                  {tc ? (
                    <li>
                      It cannot tell whether this composition superconducts, and
                      no calibrated interval exists for this model.
                    </li>
                  ) : (
                    <li>
                      Phase, pressure and processing can change the measured
                      band gap.
                    </li>
                  )}
                  {row.warnings
                    .filter((w) => w.code === "property_scope")
                    .map((w, i) => (
                      <li key={i}>{w.message}</li>
                    ))}
                </ul>
                <dl className="d-facts input-provenance">
                  <div>
                    <dt>Model fingerprint · SHA-256</dt>
                    <dd>
                      <code style={{ overflowWrap: "anywhere" }}>
                        {response.provenance.serving_manifest_sha256}
                      </code>
                    </dd>
                  </div>
                  {chip && (
                    <div>
                      <dt>Reference membership</dt>
                      <dd>
                        {chip.text}
                        {!showChip && (
                          <InfoTip label="benchmark status">
                            {chip.detail}
                          </InfoTip>
                        )}
                      </dd>
                    </div>
                  )}
                  <div>
                    <dt>Composition ID</dt>
                    <dd>
                      <code translate="no">{row.canonical_id}</code>
                    </dd>
                  </div>
                  {row.user_id != null &&
                    !["single", "compare"].includes(row.user_id) && (
                      <div>
                        <dt>Your input</dt>
                        <dd>
                          Input row {row.row_index} / user ID: {row.user_id}
                        </dd>
                      </div>
                    )}
                  {interval && "group" in interval && (
                    <>
                      <div>
                        <dt>Calibration group</dt>
                        <dd>
                          Predictions{" "}
                          {interval.group === "predicted_below_threshold"
                            ? "below"
                            : "of at least"}{" "}
                          {interval.group_threshold} eV
                        </dd>
                      </div>
                      <div>
                        <dt>Reach at {Math.round(interval.level * 100)}%</dt>
                        <dd>
                          {(point - interval.lower).toFixed(3)} eV below,{" "}
                          {(interval.upper - point).toFixed(3)} eV above
                        </dd>
                      </div>
                    </>
                  )}
                  <div>
                    <dt>Training data</dt>
                    <dd>
                      <a
                        href={`https://doi.org/${response.provenance.dataset_doi}`}
                        target="_blank"
                        rel="noreferrer"
                      >
                        {tc
                          ? "UCI Superconductivity"
                          : "Experimental band gaps"}{" "}
                        ↗
                      </a>
                    </dd>
                  </div>
                </dl>
              </div>
              <div>
                <h3>Chemical support</h3>
                {row.chemical_support && "cautions" in row.chemical_support ? (
                  <>
                    <p className="d-lede">
                      How close this formula sits to the nearest training
                      composition. Smaller is closer.
                    </p>
                    <dl className="d-facts">
                      <div>
                        <dt>{row.chemical_system} in training</dt>
                        <dd>
                          {row.chemical_support.familiar_system ? "Yes" : "No"}
                        </dd>
                      </div>
                      <div>
                        <dt>Fraction distance (L1)</dt>
                        <dd>{row.chemical_support.fraction_L1.toFixed(3)}</dd>
                      </div>
                      <div>
                        <dt>Descriptor distance (RMS)</dt>
                        <dd>{row.chemical_support.robust_RMS.toFixed(3)}</dd>
                      </div>
                      <div>
                        <dt>Descriptors filled with medians</dt>
                        <dd>
                          {row.chemical_support.imputed_descriptor_count} of{" "}
                          {row.chemical_support.descriptor_count}
                        </dd>
                      </div>
                      {!!row.chemical_support.imputed_feature_names.length && (
                        <div>
                          <dt>Missing descriptors</dt>
                          <dd>
                            {row.chemical_support.imputed_feature_names
                              .slice(0, 8)
                              .join(", ")}
                            {row.chemical_support.imputed_feature_names.length >
                            8
                              ? ", …"
                              : ""}
                          </dd>
                        </div>
                      )}
                      {!!row.chemical_support.outside_training_feature_names
                        .length && (
                        <div>
                          <dt>Outside training range</dt>
                          <dd>
                            {row.chemical_support.outside_training_feature_names
                              .slice(0, 6)
                              .join(", ")}
                            {row.chemical_support.outside_training_feature_names
                              .length > 6
                              ? ", …"
                              : ""}
                          </dd>
                        </div>
                      )}
                    </dl>
                    <p className="d-note">
                      Distances describe similarity. They are not a confidence
                      score.
                    </p>
                  </>
                ) : (
                  <p className="d-note">
                    Support diagnostics were unavailable.
                  </p>
                )}
              </div>
            </div>
          ) : (
            <div className="technical-grid estimate-details">
              <div>
                <h3>Data and model</h3>
                <dl className="d-facts">
                  <div>
                    <dt>Source DOI</dt>
                    <dd>{response.provenance.dataset_doi}</dd>
                  </div>
                  <div>
                    <dt>Identity</dt>
                    <dd>
                      <code translate="no">{row.canonical_id}</code>
                    </dd>
                  </div>
                  <div>
                    <dt>Benchmark status</dt>
                    <dd>{identityLabel(row.identity_status)}</dd>
                  </div>
                  <div>
                    <dt>Known training</dt>
                    <dd>{String(row.identity_status?.known_training)}</dd>
                  </div>
                  <div>
                    <dt>Previously evaluated</dt>
                    <dd>{String(row.identity_status?.previously_evaluated)}</dd>
                  </div>
                </dl>
                <p className="d-note">
                  Research use only. Data and models have separate
                  redistribution terms.
                </p>
              </div>
              <div>
                <h3>Support diagnostics</h3>
                <dl className="d-facts">
                  <div>
                    <dt>Fraction L1</dt>
                    <dd>
                      {row.chemical_support?.fraction_L1 ?? "unavailable"}
                    </dd>
                  </div>
                  <div>
                    <dt>Descriptor RMS</dt>
                    <dd>{row.chemical_support?.robust_RMS ?? "unavailable"}</dd>
                  </div>
                  {row.analogue && (
                    <div>
                      <dt>Strict analogue</dt>
                      <dd>
                        {row.analogue.relationship}
                        {row.analogue.selected_anchor
                          ? `; anchor ${row.analogue.selected_anchor.canonical_id}; preserved fractions ${JSON.stringify(row.analogue.selected_anchor.preserved_shared_fractions)}`
                          : ""}
                        ; analogue-corrected point{" "}
                        {typeof corrected === "number"
                          ? corrected
                          : "unavailable"}
                      </dd>
                    </div>
                  )}
                  {row.warnings.map((w, i) => (
                    <div key={i}>
                      <dt>Warning code</dt>
                      <dd>{w.code}</dd>
                    </div>
                  ))}
                </dl>
                <p className="d-note">
                  Descriptive, not a calibrated confidence threshold.
                </p>
              </div>
            </div>
          )}
        </details>
      </div>
    </ElementFocus.Provider>
  );
}
