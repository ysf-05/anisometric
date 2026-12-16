/**
 * Chemical analogues, in three separately labelled tiers:
 *  1. Strict analogues — the frozen service's same-group single-substitution
 *     training anchors, the only basis for the related-material adjustment.
 *  2. Chemical-system coverage — the service's aggregate flag only.
 *  3. Related familiar compounds — from the independent suggestion
 *     catalogue; exploration only, never a correction or similarity score.
 * No training identity beyond the service's strict anchors is shown.
 */
import type { PredictionResponse, PredictionRow } from "../data/live";
import type { PropertyId } from "../brand";
import { relatedCompounds } from "../data/formulaCatalogue";
import { Button, Formula } from "./ui";
import InfoTip from "./InfoTip";

type Edge = {
  target: string;
  replaced_element: string;
  replacement_element: string;
  selected: boolean;
};

export default function AnalogueCard({
  response,
  row,
  canonicalFormula,
  onInvestigate,
  onExplore,
}: {
  response: PredictionResponse;
  row: PredictionRow;
  /** Readable formula for a canonical identity. */
  canonicalFormula: (canonical: string) => string;
  onInvestigate?: (formula: string) => void;
  onExplore?: () => void;
}) {
  const tc = response.units === "K";
  const analogue = row.analogue;
  const unavailableReason = Object.entries(row.unavailable ?? {}).find(
    ([key]) => /analog/i.test(key),
  )?.[1];
  const network = row.network as
    | {
        nodes: { id: string; role: string; formula: string }[];
        edges: Edge[];
      }
    | null
    | undefined;
  const strict: { formula: string; swap: string; selected: boolean }[] = network
    ?.edges?.length
    ? network.edges.map((edge) => ({
        formula:
          network.nodes.find((n) => n.id === edge.target)?.formula ??
          canonicalFormula(edge.target),
        swap: `${edge.replaced_element} → ${edge.replacement_element}`,
        selected: edge.selected,
      }))
    : analogue?.selected_anchor
      ? [
          {
            formula: canonicalFormula(analogue.selected_anchor.canonical_id),
            swap: `${analogue.selected_anchor.replaced_element} → ${analogue.selected_anchor.replacement_element}`,
            selected: true,
          },
        ]
      : [];
  const found = relatedCompounds(
    row.original_formula ?? "",
    response.property_id as PropertyId,
  );
  // Strict analogues are listed above; do not repeat them as related chips.
  const strictFormulas = new Set(strict.map((a) => a.formula));
  const related = {
    sameSystem: found.sameSystem.filter((c) => !strictFormulas.has(c.formula)),
    related: found.related.filter((c) => !strictFormulas.has(c.formula)),
  };
  const familiar = row.chemical_support?.familiar_system;
  const fmt = (v: number) =>
    `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(2)} ${response.units}`;

  // Version 2 lists relationships for context only; nothing adjusts the prediction.
  const descriptive = !!analogue && "numerical_correction" in analogue;
  let state: "eligible" | "ineligible" | "training" | "missing" | "tc";
  if (tc) state = "tc";
  else if (!analogue) state = "missing";
  else if (analogue.disabled_for_known_training) state = "training";
  else if (analogue.fallback || !strict.length) state = "ineligible";
  else state = "eligible";

  return (
    <section className="analogue-card" data-analogue-state={state}>
      <header className="analogue-head">
        <h2>Chemical analogues</h2>
        {typeof familiar === "boolean" && row.chemical_system && (
          <p className="analogue-system">
            <b>{row.chemical_system}</b>{" "}
            {familiar
              ? "is in the training data."
              : "is not in the training data, so the model leans on related chemistry."}
          </p>
        )}
      </header>
      <div className="analogue-grid">
        <div className="analogue-tier">
          <h3>
            {descriptive ? "Substitution relationships" : "Strict analogues"}
            <InfoTip label="strict analogues">
              Training compositions that differ from this one by swapping a
              single element for another from the same periodic group (not
              f-block) at the same proportions.{" "}
              {descriptive
                ? "They are shown for context and never change the prediction."
                : "Only these are used for the related-material adjustment."}{" "}
              They share a composition pattern, not necessarily a structure,
              phase or mechanism.
            </InfoTip>
          </h3>
          {state === "eligible" && (
            <>
              <ul className="analogue-list">
                {strict.map((a) => (
                  <li key={a.formula} className={a.selected ? "selected" : ""}>
                    {onInvestigate ? (
                      <button
                        type="button"
                        className="text-link"
                        onClick={() => onInvestigate(a.formula)}
                        aria-label={"Investigate analogue " + a.formula}
                      >
                        <Formula value={a.formula} /> ↗
                      </button>
                    ) : (
                      <Formula value={a.formula} />
                    )}
                    <span>{a.swap}</span>
                    {a.selected && (
                      <b>{descriptive ? "closest" : "used for adjustment"}</b>
                    )}
                  </li>
                ))}
              </ul>
              <p className="micro-copy">
                {descriptive
                  ? `${analogue!.eligible_count} in the training data. Context only: the prediction is not adjusted.`
                  : `${analogue!.eligible_count} eligible. The closest one adjusts the prediction by ${fmt(analogue!.applied_point_change ?? 0)}.`}
              </p>
            </>
          )}
          {state === "ineligible" && (
            <p className="analogue-empty">
              None in the training data: nothing differs from{" "}
              <Formula value={row.original_formula!} /> by one same-group swap
              {descriptive ? "." : ", so the prediction is not adjusted."} A gap
              in the data, not an error.
            </p>
          )}
          {state === "training" && (
            <p className="analogue-empty">
              {descriptive
                ? "Not listed: this composition is itself in the training data."
                : "Not applied: this composition is itself in the training data, so an analogue adjustment would be in-sample."}
            </p>
          )}
          {state === "missing" && (
            <p className="analogue-empty analogue-missing" role="status">
              Not returned for this result
              {unavailableReason ? `: ${unavailableReason}` : "."} The
              prediction itself is unaffected.
            </p>
          )}
          {state === "tc" && (
            <p className="analogue-empty">Offered for band gaps only.</p>
          )}
        </div>
        {(related.sameSystem.length > 0 || related.related.length > 0) && (
          <div className="analogue-tier">
            <h3>
              Related familiar compounds
              <InfoTip label="related familiar compounds">
                Compounds from Anisometric’s suggestion list that share elements
                with this one: the same chemical system, a single element swap
                (same periodic group first), or all of its elements plus others.
                They are not training data, carry no measured values and are
                never used in the prediction. Selecting one runs a new
                prediction.
              </InfoTip>
            </h3>
            <div className="analogue-chips">
              {[...related.sameSystem, ...related.related].map((c) => (
                <button
                  key={c.formula}
                  type="button"
                  onClick={() => onInvestigate?.(c.formula)}
                  disabled={!onInvestigate}
                  aria-label={`Investigate ${c.formula}`}
                  title={c.name}
                >
                  <Formula value={c.formula} />
                  <small>
                    {"swap" in c && c.swap
                      ? (c as { swap: string }).swap
                      : related.sameSystem.includes(c)
                        ? "same system"
                        : "contains all"}
                  </small>
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
      {onExplore && (
        <Button kind="ghost" onClick={onExplore}>
          Explore in chemical space
        </Button>
      )}
    </section>
  );
}
