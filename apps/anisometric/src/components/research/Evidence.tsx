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
const signed = (value: number, digits: number) =>
  (value < 0 ? "−" : "+") + Math.abs(value).toFixed(digits);
export function Evidence({ kind }: { kind: keyof typeof kinds }) {
  const rows =
    kind === "gap"
      ? [gap]
      : kind === "window"
        ? [gaps.O0_predicted_window_fixed, gaps.reported_window]
        : [tc];
  const units = kind === "tc" ? "K" : "eV";
  const digits = kind === "tc" ? 2 : 3;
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
      <p className="d-lede">
        An internal test on data the study had already examined. It ranks
        methods against each other; accuracy on new materials is still open.
      </p>
      <ul className="d-list checks">
        <li>
          <b>Whole chemical systems held out.</b> Five folds, repeated three
          times, so no system sits on both sides of a split.
        </li>
        <li>
          <b>Matching data.</b> Every method was fitted and scored on the same
          compositions.
        </li>
        {kind === "coverage" ? (
          <li>
            <b>Equal weight per composition.</b> Coverage is the share of
            reported gaps that fell inside the nominal 90% interval.
          </li>
        ) : (
          <li>
            <b>Equal weight per composition.</b> Mean absolute error (MAE) is
            the average size of a miss, in {units}.
          </li>
        )}
      </ul>
      {kind === "coverage" ? (
        <>
          <div
            className="source-scroll"
            tabIndex={0}
            role="region"
            aria-label="Coverage source excerpt"
          >
            <table>
              <caption>Band-gap interval coverage, nominal 90%</caption>
              <thead>
                <tr>
                  <th scope="col">Population</th>
                  <th scope="col">Coverage</th>
                  <th scope="col">Range over repeats</th>
                  <th scope="col">Mean width</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(coverage).map(([key, c]) => (
                  <tr key={key}>
                    <th scope="row">
                      {key === "all" ? "All compositions" : "Above 3 eV"}
                    </th>
                    <td data-label="Coverage">{pct(c.coverage_mean, 1)}</td>
                    <td data-label="Range over repeats">
                      {pct(c.coverage_min, 1)}–{pct(c.coverage_max, 1)}
                    </td>
                    <td data-label="Mean width">
                      {c.mean_width.toFixed(3)} eV
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="d-note">
            For comparison, the constant-width reference covered{" "}
            {pct(original.coverage, 1)} overall at a mean width of{" "}
            {original.mean_width.toFixed(3)} eV.
          </p>
        </>
      ) : (
        <>
          <div
            className="source-scroll"
            tabIndex={0}
            role="region"
            aria-label="MAE source excerpt"
          >
            <table>
              <caption>MAE and paired difference ({units})</caption>
              <thead>
                <tr>
                  <th scope="col">Population</th>
                  <th scope="col">Compositions</th>
                  <th scope="col">Original</th>
                  <th scope="col">Updated</th>
                  <th scope="col">Difference</th>
                  <th scope="col">95% interval</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r, i) => (
                  <tr key={i}>
                    <th scope="row">
                      {kind === "window"
                        ? i
                          ? "Reported in range"
                          : "Predicted in range"
                        : "All compositions"}
                    </th>
                    <td data-label="Compositions">{r.n.toLocaleString()}</td>
                    <td data-label="Original">{r.reference.toFixed(digits)}</td>
                    <td data-label="Updated">{r.selected.toFixed(digits)}</td>
                    <td data-label="Difference">{signed(r.delta, digits)}</td>
                    <td data-label="95% interval">
                      {signed(r.lower, digits)} to {signed(r.upper, digits)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <ul className="d-list">
            <li>
              A negative difference favours the selected method. Its 95%
              interval comes from resampling whole chemical systems.
            </li>
            {kind === "gap" && (
              <li>
                The ensemble had the lower error in {wins} of 15 splits. The
                percentage reduction uses the overall MAEs.
              </li>
            )}
            {kind === "window" && (
              <>
                <li>
                  Both methods are scored on the same compositions within each
                  comparison. Counts and MAEs are means over repeats.
                </li>
                <li>
                  Differences pool the weighted observations, so they can differ
                  slightly from plain subtraction.
                </li>
              </>
            )}
            {kind === "tc" && (
              <>
                <li>
                  The target is the median reported Tc of a known
                  superconductor.
                </li>
                <li>
                  Fractions alone scored {tc.fractions.toFixed(2)} K. Selected
                  minus fractions was {signed(tc.posthoc.delta, 2)} K (95%
                  interval {signed(tc.posthoc.lower, 2)} to{" "}
                  {signed(tc.posthoc.upper, 2)}). The interval includes zero,
                  which shows neither superiority nor equivalence. This
                  comparison was added afterwards, without multiplicity
                  adjustment.
                </li>
              </>
            )}
          </ul>
        </>
      )}
      <details className="evidence-files">
        <summary>Source files and checksums</summary>
        <dl className="d-facts">
          {kinds[kind].map((k) => (
            <div key={k}>
              <dt>{sources[k].path.split("/").at(-1)}</dt>
              <dd>
                <code>{sources[k].sha256}</code>
              </dd>
            </div>
          ))}
        </dl>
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
          Download paths and SHA-256 checksums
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
