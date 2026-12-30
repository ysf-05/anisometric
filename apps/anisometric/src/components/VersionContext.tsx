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
    <a className="research-link" href={`#${section}`}>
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
      <dl className="d-facts">
        <div>
          <dt>Typical error</dt>
          <dd>
            <b>
              {tc
                ? `${p.composition_median_mae_K.toFixed(1)} K`
                : `${p.composition_balanced_mae_eV.toFixed(2)} eV`}
            </b>{" "}
            mean absolute error in internal tests
          </dd>
        </div>
        <div>
          <dt>
            {tc
              ? `Tc of ${p.high_tc_threshold_K} K or more`
              : "Gaps above 3 eV"}
          </dt>
          <dd>
            Underestimated by about{" "}
            {tc
              ? `${Math.abs(p.high_tc_bias_K).toFixed(0)} K`
              : `${Math.abs(p.wide_gap_bias_eV).toFixed(2)} eV`}{" "}
            on average
          </dd>
        </div>
        {!tc && i && (
          <>
            <div>
              <dt>90% interval held</dt>
              <dd>
                {pct(i.coverage_all)} overall · {pct(i.coverage_positives)} of
                nonzero gaps · {pct(i.coverage_wide_gap)} above 3 eV
              </dd>
            </div>
            {i.coverage_95_nominal !== undefined && (
              <div>
                <dt>95% interval held</dt>
                <dd>{pct(i.coverage_95_nominal)} overall</dd>
              </div>
            )}
          </>
        )}
      </dl>
      <p className="d-note">
        Internal comparisons measure the procedure on previously examined data.
        Independent accuracy of the serving model remains unknown.
      </p>
      <ResearchLink section={tc ? "rx-properties" : "rx-transfer"}>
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
        {pct(s.precision_at_50_range[1])}). Random selection averaged{" "}
        {pct(s.random_expectation_at_50)}.
      </p>
      <p className="micro-copy">
        These historical results cannot establish how often a new candidate will
        meet your target.
      </p>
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
        <b>Historical result</b>
        <p>
          Shown as saved. Predict this formula again to compare it with new
          estimates.
        </p>
      </div>
      {onRepredict && <Button onClick={onRepredict}>Predict again</Button>}
    </div>
  );
}

export function GenerationTag({ response }: { response: PredictionResponse }) {
  if (isV2(response)) return null;
  return (
    <span className="generation-tag historical">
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
