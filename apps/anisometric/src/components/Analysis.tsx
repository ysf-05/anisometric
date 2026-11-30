import { useState } from "react";
import type { PredictionResponse } from "../data/adapter";
import { Button, Formula, Icon, Notice, SectionHeading } from "./ui";
import { AnalogueNetwork, PeriodicTable, PredictionGraphic } from "./Visuals";

export default function Analysis({
  response,
  shortlist,
  onShortlist,
  onDiscover,
}: {
  response: PredictionResponse;
  shortlist: string[];
  onShortlist: (id: string) => void;
  onDiscover: () => void;
}) {
  const [element, setElement] = useState<string | null>(null);
  const row = response.results[0],
    tc = response.units === "K",
    added = shortlist.includes(row.canonical_id!);
  const interval = row.uncertainty!.intervals[0];
  return (
    <div className="analysis page-enter">
      <div className="workspace-intro">
        <div>
          <p className="eyebrow">INVESTIGATE / COMPOSITION ANALYSIS</p>
          <h1>
            <Formula value={row.original_formula!} />
          </h1>
          <p>
            {tc
              ? "Conditional reported critical temperature"
              : "Experimental electronic band gap"}
            <span className="text-separator">/</span>Composition-only model
          </p>
        </div>
        <Button
          onClick={() => onShortlist(row.canonical_id!)}
          kind={added ? "secondary" : "primary"}
        >
          <Icon name={added ? "check" : "plus"} size={17} />
          {added ? "In shortlist" : "Add to shortlist"}
        </Button>
      </div>
      {tc && (
        <Notice>
          The Tc model estimates median reported temperature within
          known-superconductor sampling. It cannot determine whether this
          composition is superconducting.
        </Notice>
      )}
      <div className="analysis-primary">
        <section className="prediction-summary">
          <p className="eyebrow">CONVENTIONAL POINT · ILLUSTRATIVE</p>
          <div className="hero-number">
            {row.point!.base.toFixed(2)}
            <span>{response.units}</span>
          </div>
          <p>
            {tc
              ? "Conditional median reported Tc"
              : "Reported band-gap estimand"}
          </p>
          <div className="summary-rule" />
          <div className="secondary-number">
            <span>Ensemble sample SD</span>
            <b>
              {row.uncertainty!.ensemble_sd?.toFixed(2)}{" "}
              <small>{response.units}</small>
            </b>
          </div>
          <div className="secondary-number">
            <span>OOF predicted-error scale</span>
            <b>
              {row.uncertainty!.predicted_error_scale?.toFixed(2)}{" "}
              <small>{response.units}</small>
            </b>
          </div>
          <p className="micro-copy">
            Model variability and error-scale diagnostics.
            <br />
            Neither is an individual success probability.
          </p>
        </section>
        <section className="prediction-profile">
          <SectionHeading
            title="A point, with context"
            eyebrow="PREDICTION PROFILE"
          />
          <PredictionGraphic row={row} units={response.units} />
          {interval ? (
            <div className="interval-explanation">
              <div>
                <b>
                  {interval.lower.toFixed(2)}–{interval.upper.toFixed(2)}{" "}
                  <span>eV</span>
                </b>
                <p>Standard nominal 90% interval</p>
              </div>
              <p>
                Attached to the conventional base point. Marginal coverage
                assumptions do not guarantee coverage under chemical shift.
              </p>
            </div>
          ) : (
            <Notice compact>
              No calibrated Tc intervals exist. A band-gap interval must never
              be inherited by this property.
            </Notice>
          )}
        </section>
      </div>
      <div className="analysis-secondary">
        <section>
          <SectionHeading title="Composition" eyebrow="ELEMENTAL MAKEUP" />
          <div className="composition-bars">
            {Object.entries(row.atomic_fractions!).map(([symbol, fraction]) => (
              <button
                className={element === symbol ? "active" : ""}
                key={symbol}
                type="button"
                onClick={() => setElement(element === symbol ? null : symbol)}
                aria-pressed={element === symbol}
              >
                <b>{symbol}</b>
                <span className="fraction-bar">
                  <i style={{ width: `${fraction * 100}%` }} />
                </span>
                <span className="mono">
                  {(fraction * 100).toFixed(1)}
                  <small>%</small>
                </span>
              </button>
            ))}
          </div>
          <p className="micro-copy">
            Atomic fractions, not mass fractions. Select an element to inspect
            it in the periodic table below.
          </p>
          <dl className="compact-facts">
            <div>
              <dt>Chemical system</dt>
              <dd>{row.chemical_system}</dd>
            </div>
            <div>
              <dt>Input status</dt>
              <dd>Illustrative saved composition</dd>
            </div>
          </dl>
        </section>
        <section>
          <SectionHeading
            title={tc ? "Where composition stops" : "A chemical relationship"}
            eyebrow={tc ? "SCIENTIFIC CAPABILITY BOUNDARY" : "STRICT ANALOGUE"}
          />
          {tc ? (
            <>
              <Notice compact>
                Strict analogue residual correction is unavailable for Tc. No Tc
                analogue model was validated; this is different from a query
                with no eligible band-gap anchor.
              </Notice>
              <p className="micro-copy" style={{ marginTop: 20 }}>
                Composition does not establish superconductivity, crystal
                structure, phase or the pressure and measurement conditions of a
                reported transition.
              </p>
            </>
          ) : (
            <AnalogueNetwork row={row} />
          )}
        </section>
      </div>
      <section className="periodic-section">
        <SectionHeading
          title="Elemental context"
          eyebrow="EXPLORE THE COMPOSITION"
        >
          <span className="subtle">Select any element</span>
        </SectionHeading>
        <PeriodicTable row={row} selected={element} onSelect={setElement} />
      </section>
      <details className="technical-details">
        <summary>
          <span>Model, support & scientific boundaries</span>
          <Icon name="plus" size={17} />
        </summary>
        <div className="technical-grid">
          <div>
            <h3>Data and model</h3>
            <p>
              BandGapAtlas scientific framework. This screen uses the{" "}
              <code>{response.model_version}</code> development fixture, not a
              live model output.
            </p>
            <p>
              Future live service:{" "}
              <code>{tc ? "tc-m6-system-v1" : "bandgap-m5-system-v1"}</code>.
            </p>
          </div>
          <div>
            <h3>Support diagnostics</h3>
            <p>
              Training familiarity, descriptor distances and missing-feature
              flags are descriptive. They do not define a universal confidence
              threshold.
            </p>
            <p>
              Fixture distances: fraction L1{" "}
              {row.chemical_support?.fraction_L1 ?? "unavailable"}; descriptor
              RMS {row.chemical_support?.robust_RMS ?? "unavailable"}.
            </p>
          </div>
          <div>
            <h3>Limits of composition</h3>
            <p>
              No structure, phase, synthesis feasibility, thermodynamic
              stability, conductivity, device performance or anisotropy is
              established.
            </p>
          </div>
        </div>
      </details>
      <div className="next-workflow">
        <div>
          <h3>From a composition to an experiment plan.</h3>
          <p>Compare a candidate pool without losing the scientific context.</p>
        </div>
        <Button onClick={onDiscover}>Open discovery workspace</Button>
      </div>
    </div>
  );
}
