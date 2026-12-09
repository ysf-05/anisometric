/**
 * Version 2 context, disclosed in proportion: one-line cautions where they
 * matter, procedure-level evidence on request, and an unmistakable label on
 * historical Version 1 records. Every number comes from the service registry
 * (copied from committed research reports), never from a UI calculation.
 */
import type { PredictionResponse, PredictionRow } from "../data/live";
import type { RegistryEntry } from "../data/live";
import { cautionSummary, generationLabel, isV2 } from "../data/version";
import { Button } from "./ui";
import "./version.css";

type Evidence = {
  label: string;
  source: string;
  population: string;
  point: Record<string, number | string>;
  interval?: Record<string, number | string>;
  screening?: {
    precision_at_50: number;
    precision_at_50_range: number[];
    version1_method_precision_at_50: number;
    random_expectation_at_50: number;
    window_eV: number[];
    qualification: string;
  };
  construction_check: Record<string, number | string>;
};

export function evidenceOf(entry?: RegistryEntry | null): Evidence | null {
  return entry && "evidence" in entry
    ? (entry.evidence as unknown as Evidence)
    : null;
}

export function qualification(
  entry: RegistryEntry | null | undefined,
  code: string,
) {
  return entry && "qualifications" in entry
    ? entry.qualifications.find((q) => q.code === code)?.message
    : undefined;
}

const pct = (v: number) => `${Math.round(v * 100)}%`;

/** Open the Research page at a given section (read once by the Research page). */
export function ResearchLink({
  section,
  children,
}: {
  section: string;
  children: string;
}) {
  return (
    <a
      className="research-link"
      href="#research"
      onClick={() => {
        try {
          sessionStorage.setItem("anisometric.researchSection", section);
        } catch {
          /* Optional navigation hint only. */
        }
      }}
    >
      {children} →
    </a>
  );
}

/** "How reliable is this prediction?" for Version 2: procedure-level, not bundle accuracy. */
export function PredictionEvidence({
  entry,
}: {
  entry?: RegistryEntry | null;
}) {
  const e = evidenceOf(entry);
  if (!e || !entry) return null;
  const tc = entry.units === "K";
  const p = e.point as Record<string, number>;
  const i = e.interval as Record<string, number> | undefined;
  return (
    <section className="version-evidence" aria-label="Evidence for this model">
      {tc ? (
        <p>
          In an internal confirmation, this modelling procedure had a typical
          error of <b>{p.composition_median_mae_K.toFixed(1)} K</b> (the Version
          1 method: {p.version1_method_mae_K.toFixed(1)} K). Materials with Tc
          of {p.high_tc_threshold_K} K or more were underestimated by about{" "}
          {Math.abs(p.high_tc_bias_K).toFixed(0)} K on average.
        </p>
      ) : (
        <>
          <p>
            In an internal confirmation, this modelling procedure had a typical
            error of <b>{p.composition_balanced_mae_eV.toFixed(2)} eV</b> (the
            Version 1 method: {p.version1_method_mae_eV.toFixed(2)} eV). Gaps
            above 3 eV were underestimated by about{" "}
            {Math.abs(p.wide_gap_bias_eV).toFixed(2)} eV on average.
          </p>
          {i && (
            <p>
              Nominal 90% intervals contained the reported gap for{" "}
              {pct(i.coverage_all)} of compositions overall,{" "}
              {pct(i.coverage_positives)} of nonzero gaps and{" "}
              {pct(i.coverage_wide_gap)} of gaps above 3 eV. At 95% they covered{" "}
              {pct(i.coverage_95_nominal)}.
            </p>
          )}
        </>
      )}
      <p className="micro-copy">
        {e.label}. {e.population}. These figures describe how the procedure
        performed when evaluated, not a measured accuracy of the model serving
        these predictions. Source: {e.source}.
      </p>
      <ResearchLink section={tc ? "rx-properties" : "rx-reliability"}>
        Explore this evidence in Research
      </ResearchLink>
    </section>
  );
}

/** Discover: descriptive retrospective screening of the same procedure. */
export function ScreeningEvidence({ entry }: { entry?: RegistryEntry | null }) {
  const s = evidenceOf(entry)?.screening;
  if (!s) return null;
  return (
    <section className="version-evidence" aria-label="Screening evidence">
      <p>
        Ranked by closeness to the centre of a {s.window_eV[0]}–{s.window_eV[1]}{" "}
        eV window in retrospective tests, about <b>{pct(s.precision_at_50)}</b>{" "}
        of this procedure&apos;s top 50 had a reported gap in the window
        (repeats {pct(s.precision_at_50_range[0])}–
        {pct(s.precision_at_50_range[1])}; Version 1 method{" "}
        {pct(s.version1_method_precision_at_50)}; random selection about{" "}
        {pct(s.random_expectation_at_50)}).
      </p>
      <p className="micro-copy">{s.qualification}</p>
      <ResearchLink section="rx-reliability">
        Try the screening experiment in Research
      </ResearchLink>
    </section>
  );
}

/** One prominent line when chemical support is weak; nothing otherwise. */
export function SupportCaution({ row }: { row: PredictionRow }) {
  const c = cautionSummary(row);
  if (!c) return null;
  return (
    <div className={`support-caution ${c.severity}`} role="note">
      <b>{c.title}.</b> {c.text}
    </div>
  );
}

/** Saved Version 1 record: shown exactly as recorded, clearly labelled. */
export function HistoricalBanner({
  response,
  onRepredict,
}: {
  response: PredictionResponse;
  onRepredict?: () => void;
}) {
  if (isV2(response)) return null;
  return (
    <div className="historical-banner" role="note">
      <div>
        <b>{generationLabel(response)} record</b> · {response.model_version}
        <p>
          Saved from the earlier Version 1 model and shown exactly as recorded.
          Its values, intervals and labels are not comparable with current
          Version 2 predictions and are never recalculated.
        </p>
      </div>
      {onRepredict && (
        <Button onClick={onRepredict}>Predict again with Version 2</Button>
      )}
    </div>
  );
}

export function GenerationTag({ response }: { response: PredictionResponse }) {
  return (
    <span
      className={`generation-tag ${isV2(response) ? "current" : "historical"}`}
    >
      {generationLabel(response)}
    </span>
  );
}

/** Interval level choice; a new level is a new explicit prediction. */
export function LevelChoice({
  level,
  onLevel,
  disabled,
}: {
  level: number;
  onLevel?: (level: 0.8 | 0.9 | 0.95) => void;
  disabled?: boolean;
}) {
  if (!onLevel) return null;
  return (
    <div className="level-choice" role="group" aria-label="Interval level">
      {([0.8, 0.9, 0.95] as const).map((value) => (
        <button
          key={value}
          type="button"
          aria-pressed={level === value}
          disabled={disabled}
          onClick={() => level !== value && onLevel(value)}
        >
          {value * 100}%
        </button>
      ))}
    </div>
  );
}
