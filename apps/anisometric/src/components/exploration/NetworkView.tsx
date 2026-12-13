import { useState } from "react";
import { friendlyError } from "../../data/live";
import type { PredictionRow } from "../../data/live";
import { Formula, Notice } from "../ui";

export default function NetworkView({
  row,
  units,
}: {
  row: PredictionRow;
  units: string;
}) {
  const [inspected, setInspected] = useState(
    row.analogue?.selected_anchor?.canonical_id ?? "",
  );
  const network = row.network,
    analogue = row.analogue;
  if (row.error)
    return (
      <Notice>
        {friendlyError(row.error.code, row.error.message)} ({row.error.code})
      </Notice>
    );
  if (!network || !analogue)
    return (
      <Notice>
        {row.unavailable.network ??
          "No supported analogue network is available for this property."}
      </Notice>
    );
  const edges = network.edges,
    shown = edges.slice(0, 24);
  const edge =
    edges.find((edge) => edge.target === inspected) ??
    edges.find((edge) => edge.selected) ??
    edges[0];
  const anchor = network.nodes.find((node) => node.id === edge?.target);
  // Version 2 relationships are descriptive: no anchor adjusts the prediction.
  const descriptive = "numerical_correction" in analogue;
  const chosen = descriptive ? "closest" : "model-selected";
  return (
    <section
      className="live-network"
      aria-label="Live composition analogue network"
    >
      <p>
        Query: <Formula value={row.original_formula!} /> · user {row.user_id} ·{" "}
        {row.canonical_id}
      </p>
      <p>
        {descriptive
          ? analogue.disabled_for_known_training
            ? "This composition is itself in the training data, so relationships are not listed."
            : analogue.fallback
              ? "No training composition differs from this one by a single same-group element swap at the same proportions."
              : `${analogue.eligible_count} training ${analogue.eligible_count === 1 ? "composition differs" : "compositions differ"} by a single same-group element swap. These relationships do not change the estimate.`
          : analogue.disabled_for_known_training
            ? "Known training composition: self correction is disabled."
            : analogue.fallback
              ? "No eligible strict analogue; the conventional point remains unchanged."
              : `${analogue.eligible_count} eligible composition relationships. The model-selected anchor remains fixed by the frozen Python rule.`}
      </p>
      <div className="projection-scroll">
        <svg
          viewBox="0 0 760 440"
          role="group"
          aria-label="Schematic composition relationships; node placement is decorative, not physical distance or crystal structure."
        >
          {shown.map((item, i) => {
            const angle = (2 * Math.PI * i) / Math.max(shown.length, 1),
              x = 460 + 140 * Math.cos(angle),
              y = 220 + 155 * Math.sin(angle);
            const node = network.nodes.find((node) => node.id === item.target);
            return (
              <g key={item.target}>
                <path
                  className={`exploration-network-edge ${item.selected ? "model-anchor" : ""}`}
                  d={`M135 220L${x} ${y}`}
                />
                <g
                  className={`exploration-anchor ${item.selected ? "model-anchor" : ""} ${edge?.target === item.target ? "inspected" : ""}`}
                  role="button"
                  tabIndex={0}
                  aria-label={`Inspect eligible analogue ${node?.formula ?? item.target}${item.selected ? `, ${chosen} relationship` : ""}`}
                  aria-pressed={edge?.target === item.target}
                  onClick={() => setInspected(item.target)}
                  onKeyDown={(event) => {
                    if (["Enter", " "].includes(event.key)) {
                      event.preventDefault();
                      setInspected(item.target);
                    }
                  }}
                >
                  <title>
                    {node?.formula ?? item.target}: {item.replaced_element} →{" "}
                    {item.replacement_element}; descriptor RMS {item.distance};
                    fraction L1 {item.fraction_L1}
                  </title>
                  <circle cx={x} cy={y} r="22" />
                  <text x={x} y={y + 5} textAnchor="middle">
                    {node?.formula ?? "Anchor"}
                  </text>
                </g>
              </g>
            );
          })}
          <circle className="exploration-query" cx="135" cy="220" r="42" />
          <text
            className="exploration-axis"
            x="135"
            y="225"
            textAnchor="middle"
          >
            {row.original_formula}
          </text>
          <text
            className="exploration-axis"
            x="135"
            y="285"
            textAnchor="middle"
          >
            Query composition
          </text>
        </svg>
      </div>
      <p className="micro-copy">
        Schematic layout; positions and edge lengths are not physical or
        descriptor distances.{" "}
        {edges.length > 24
          ? `The bounded diagram shows 24 of ${edges.length} relationships; every eligible relationship is inspectable below.`
          : "All returned relationships are shown."}
      </p>
      {!!edges.length && (
        <>
          <div
            className="exploration-candidates"
            role="group"
            aria-label="Eligible analogue relationships, textual alternative"
          >
            {edges.map((item) => (
              <button
                type="button"
                className="button secondary"
                key={item.target}
                aria-pressed={edge?.target === item.target}
                onClick={() => setInspected(item.target)}
              >
                {network.nodes.find((node) => node.id === item.target)
                  ?.formula ?? item.target}
                {item.selected ? ` · ${chosen}` : ""}
              </button>
            ))}
          </div>
          {edge && (
            <div className="exploration-anchor-inspector" aria-live="polite">
              <h3>Inspected relationship: {anchor?.formula ?? edge.target}</h3>
              <dl className="compact-facts">
                <div>
                  <dt>Anchor composition identity</dt>
                  <dd>{edge.target}</dd>
                </div>
                <div>
                  <dt>
                    {descriptive
                      ? "Closest by descriptor distance?"
                      : "Model-selected anchor?"}
                  </dt>
                  <dd>
                    {edge.selected
                      ? "Yes"
                      : descriptive
                        ? "No"
                        : "No; inspecting does not change the correction"}
                  </dd>
                </div>
                <div>
                  <dt>Substitution</dt>
                  <dd>
                    {edge.replaced_element} → {edge.replacement_element}
                  </dd>
                </div>
                <div>
                  <dt>Query–anchor descriptor RMS</dt>
                  <dd>{edge.distance.toPrecision(5)}</dd>
                </div>
                <div>
                  <dt>Query–anchor fraction L1</dt>
                  <dd>{edge.fraction_L1.toPrecision(5)}</dd>
                </div>
                {Object.entries(edge.preserved_shared_fractions).map(
                  ([symbol, fraction]) => (
                    <div key={symbol}>
                      <dt>Preserved {symbol} atomic fraction</dt>
                      <dd>{String(fraction)}</dd>
                    </div>
                  ),
                )}
              </dl>
            </div>
          )}
        </>
      )}
      <dl className="compact-facts">
        <div>
          <dt>Predicted value</dt>
          <dd>
            {row.point?.base.toFixed(3)} {units}
          </dd>
        </div>
        {!descriptive && (
          <>
            <div>
              <dt>Fixed analogue-corrected point</dt>
              <dd>
                {row.point?.analogue_corrected?.toFixed(3) ?? "Unavailable"}{" "}
                {units}
              </dd>
            </div>
            <div>
              <dt>Applied correction from model-selected anchor</dt>
              <dd>
                {analogue.applied_point_change?.toFixed(3)} {units}
              </dd>
            </div>
          </>
        )}
      </dl>
      <p className="micro-copy">
        {descriptive
          ? "Distances are descriptive, not a calibrated confidence. A shared composition pattern does not imply a shared structure, phase, mechanism or oxidation state. Measured values of related compounds are not shown or used."
          : `Distances are descriptive diagnostics, not calibrated reliability. ${analogue.relationship}. No shared crystal structure, phase, mechanism or oxidation state follows. Private anchor measurements, training row positions and measurement-derived pure-copy values are not supplied by this exploration route. The correction does not inherit a conventional-point interval.`}
      </p>
      {row.warnings.map((warning, i) => (
        <Notice compact dataCode={warning.code} key={`${warning.code}:${i}`}>
          {warning.code === "known_training"
            ? "This composition was used for training."
            : warning.code === "calibration_cohort"
              ? units === "K"
                ? "Held out for testing."
                : "This composition was used for calibration."
              : warning.message}
        </Notice>
      ))}
    </section>
  );
}
