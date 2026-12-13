import data from "../../data/reviewed.json";
import { pct, research } from "../../data/aggregates";

const { gaps, tc, coverage, sources, wins } = data;
export const gap = gaps.all;
const kinds = {
  gap: ["point_metrics", "paired_bootstrap", "stability_by_unit"],
  window: ["point_metrics", "paired_bootstrap"],
  tc: ["tc_points", "promotion_point", "posthoc_vs_FR"],
  coverage: ["intervals"],
} as const;
export function Evidence({ kind }: { kind: keyof typeof kinds }) {
  const rows =
    kind === "gap"
      ? [gap]
      : kind === "window"
        ? [gaps.O0_predicted_window_fixed, gaps.reported_window]
        : [tc];
  const units = kind === "tc" ? "K" : "eV";
  const original = research.band_gap_stage_b.intervals.find(
    (i) =>
      i.base === "O0" &&
      i.method === "U0_constant" &&
      i.level === 0.9 &&
      i.population === "all",
  )!;
  return (
    <details className="rx-method evidence">
      <summary>How was this measured?</summary>
      <p>
        Five folds kept chemical systems together. Three repeats reused
        compositions. The study compared methods using matching data. This was
        an internal evaluation on previously examined data. Accuracy on new
        materials remains uncertain.
      </p>
      {kind === "coverage" ? (
        <>
          <p>
            For nominal 90% intervals, coverage measures the fraction of
            reported gaps contained, with composition weighting. Ranges show
            variation over repeats. The constant-width reference covered{" "}
            {pct(original.coverage, 1)} overall at a mean width of{" "}
            {original.mean_width.toFixed(3)} eV.
          </p>
          <div
            className="source-scroll"
            tabIndex={0}
            role="region"
            aria-label="Coverage source excerpt"
          >
            <table>
              <caption>Band-gap interval coverage</caption>
              <thead>
                <tr>
                  <th>Population</th>
                  <th>Coverage</th>
                  <th>Range</th>
                  <th>Mean width</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(coverage).map(([key, c]) => (
                  <tr key={key}>
                    <th>{key === "all" ? "All" : "Above 3 eV"}</th>
                    <td>{pct(c.coverage_mean, 1)}</td>
                    <td>
                      {pct(c.coverage_min, 1)}–{pct(c.coverage_max, 1)}
                    </td>
                    <td>{c.mean_width.toFixed(3)} eV</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      ) : (
        <>
          <p>
            Mean absolute error (MAE) measures the average size of a miss in{" "}
            {units}. Each composition has equal weight. Negative differences
            favour the selected procedure. The paired 95% confidence intervals
            resample chemical systems.
          </p>
          {kind === "gap" && (
            <p>
              The ensemble had lower error than the reference in {wins} of 15
              fold and repeat comparisons. The percentage reduction uses the
              overall MAEs.
            </p>
          )}
          {kind === "window" && (
            <p>
              Both procedures use the same set within each comparison. Baseline
              predictions can change across repeats. Counts and MAEs are repeat
              means. Paired differences use the pooled, weighted observations
              and can differ slightly from subtraction.
            </p>
          )}
          {kind === "tc" && (
            <p>
              The study estimates median reported Tc for known superconductors.
              The fractions-only comparison was post hoc, without multiplicity
              adjustment.
            </p>
          )}
          <div
            className="source-scroll"
            tabIndex={0}
            role="region"
            aria-label="MAE source excerpt"
          >
            <table>
              <caption>MAE and paired differences ({units})</caption>
              <thead>
                <tr>
                  <th>Population</th>
                  <th>Compositions</th>
                  <th>Reference</th>
                  <th>Selected</th>
                  <th>Δ [95% CI]</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r, i) => (
                  <tr key={i}>
                    <th>
                      {kind === "window"
                        ? i
                          ? "Reported in range"
                          : "Predicted in range"
                        : "All"}
                    </th>
                    <td>{r.n.toLocaleString()}</td>
                    <td>{r.reference.toFixed(4)}</td>
                    <td>{r.selected.toFixed(4)}</td>
                    <td>
                      {r.delta.toFixed(4)} [{r.lower.toFixed(4)},{" "}
                      {r.upper.toFixed(4)}]
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {kind === "tc" && (
            <p>
              Fractions alone scored {tc.fractions.toFixed(4)} K. Selected minus
              fractions was +{tc.posthoc.delta.toFixed(4)} K [95% CI{" "}
              {tc.posthoc.lower.toFixed(4)}, {tc.posthoc.upper.toFixed(4)}]. The
              interval includes zero. This establishes neither superiority nor
              equivalence.
            </p>
          )}
        </>
      )}
      <details>
        <summary>Source files and SHA-256</summary>
        {kinds[kind].map((k) => (
          <p key={k}>
            <code>
              {sources[k].path.split("/").at(-1)}
              <br />
              {sources[k].sha256}
            </code>
          </p>
        ))}
        <a
          className="research-link"
          download={`anisometric-${kind}-sources.json`}
          href={
            "data:application/json;charset=utf-8," +
            encodeURIComponent(
              JSON.stringify(
                kinds[kind].map((k) => sources[k]),
                null,
                2,
              ),
            )
          }
        >
          Download source paths and checksums
        </a>
      </details>
    </details>
  );
}
export function TcFinding() {
  return (
    <>
      <p>
        The reference missed by {tc.reference.toFixed(2)} K on average. The
        selected model missed by {tc.selected.toFixed(2)} K and a model using
        only elemental fractions by {tc.fractions.toFixed(2)} K. The post hoc
        comparison found no clear advantage over fractions alone.
      </p>
      <Evidence kind="tc" />
    </>
  );
}
export function CoverageFinding() {
  return (
    <>
      <p>
        Nominal 90% intervals covered {pct(coverage.all.coverage_mean, 1)} of
        reported gaps overall and only{" "}
        {pct(coverage.reported_gt3.coverage_mean, 1)} above 3 eV. Coverage
        describes repeated use under comparable conditions. It gives no
        individual probability or guarantee under a chemistry shift.
      </p>
      <Evidence kind="coverage" />
    </>
  );
}
export function Credits() {
  return (
    <details className="rx-method">
      <summary>Contributions and AI assistance</summary>
      <p>
        The researcher set the questions, safeguards and interpretation goals
        and approved the study decisions. Codex and Claude Code assisted with
        the analysis, software and writing. ChatGPT assisted with review.
      </p>
      <p>
        Data sources include Matbench experimental gaps (Zhuo, Mansouri Tehrani
        and Brgoch) and UCI Superconductivity (Hamidieh). Independent work
        without peer review or institutional endorsement.
      </p>
    </details>
  );
}
