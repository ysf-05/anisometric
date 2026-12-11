import React, { useEffect, useState } from "react";
import ReactDOM from "react-dom/client";
import "../styles.css";
import "./viewer.css";
import { Formula, Icon, Mark } from "../components/ui";
import PredictionInterval from "../components/PredictionInterval";
import { fixtures } from "../data/adapter";
import type { Accent, Theme } from "../brand";
import type { StructureDisplayState } from "../integration/structureDisplay";
import CrystalViewer from "./CrystalViewer";
import type { CrystalRecord } from "./model";
import records from "./structures.json";

const catalog = records as CrystalRecord[];
const examples = ["ZnO", "GaAs", "MgB2", "TiO2", "CdSe"];

function ViewerPreview() {
  const [theme, setTheme] = useState<Theme>(() =>
    localStorage.getItem("anisometric.theme") === "light"
      ? "light"
      : localStorage.getItem("anisometric.theme") === "dark"
        ? "dark"
        : window.matchMedia("(prefers-color-scheme: dark)").matches
          ? "dark"
          : "light",
  );
  const [accent, setAccent] = useState<Accent>("blue");
  const [personalise, setPersonalise] = useState(false);
  const [formula, setFormula] = useState("ZnO");
  const [recordId, setRecordId] = useState("2300450");
  const [reviewState, setReviewState] = useState("verified");
  const [shortlist, setShortlist] = useState<string[]>([]);
  const [retry, setRetry] = useState(0);
  const variants = catalog.filter((r) => r.state.formulaLabel === formula);
  const record = variants.find((r) => r.id === recordId) ?? variants[0];
  const response = fixtures.predictions[formula];
  const row = response.results[0];
  const tc = response.units === "K";
  const interval = row.uncertainty?.intervals.find(
    (i) =>
      i.method === "standard_base" &&
      i.compatible_point === "base" &&
      i.model_version === response.model_version,
  );
  let structuralState: StructureDisplayState = record?.state ?? {
    status: "unavailable",
    reason:
      "No independently verified structure is bundled for this review composition.",
  };
  if (reviewState === "unavailable")
    structuralState = {
      status: "unavailable",
      reason: "No verified crystallographic structure was supplied.",
    };
  if (reviewState === "invalid" && structuralState.status === "available")
    structuralState = {
      ...structuralState,
      cellVectorsAngstrom: [
        [0, 0, 0],
        [0, 0, 0],
        [0, 0, 0],
      ],
    };
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    document.documentElement.dataset.accent = accent;
    localStorage.setItem("anisometric.theme", theme);
  }, [theme, accent]);
  return (
    <>
      <a className="skip-link" href="#viewer-main">
        Skip to investigation
      </a>
      <header className="viewer-header">
        <a href="/" className="viewer-brand" aria-label="Anisometric home">
          <Mark />
          <span>anisometric.</span>
        </a>
        <nav aria-label="Preview navigation">
          <span aria-current="page">Investigate</span>
          <a href="/#discover">Discover</a>
          <a href="/#research">Research</a>
        </nav>
        <div className="viewer-personalise">
          <button
            aria-label="Personalise"
            aria-expanded={personalise}
            onClick={() => setPersonalise(!personalise)}
          >
            <Icon name="tune" />
          </button>
          {personalise && (
            <aside
              aria-label="Personalise"
              className="viewer-personalise-panel"
            >
              <h2>Personalise</h2>
              <p>Choose an appearance and accent colour.</p>
              <div role="group" aria-label="Appearance">
                {(["light", "dark"] as const).map((t) => (
                  <button
                    key={t}
                    aria-label={`${t === "light" ? "Light" : "Dark"} appearance`}
                    aria-pressed={theme === t}
                    onClick={() => setTheme(t)}
                  >
                    <Icon name={t === "light" ? "sun" : "moon"} />
                  </button>
                ))}
              </div>
              <div role="group" aria-label="Accent colour">
                {(["blue", "violet"] as const).map((a) => (
                  <button
                    key={a}
                    aria-pressed={accent === a}
                    onClick={() => setAccent(a)}
                  >
                    {a === "blue" ? "Blue" : "Purple"}
                  </button>
                ))}
              </div>
            </aside>
          )}
        </div>
      </header>
      <div className="viewer-preview-notice">
        <b>VIEWER DESIGN PREVIEW</b>
        <span>
          Property values are synthetic. Crystallographic records are
          independently sourced.
        </span>
      </div>
      <main id="viewer-main" className="viewer-main">
        <div className="viewer-breadcrumb">
          <a href="/">Materials</a>
          <span>/</span>
          <span>Investigation study</span>
        </div>
        <div className="viewer-intro">
          <div>
            <p className="eyebrow">COMPOSITION INVESTIGATION</p>
            <h1>
              <Formula value={formula} />
            </h1>
            <p>
              {tc ? "Critical temperature (K)" : "Electronic band gap (eV)"}
              <span className="viewer-divider">/</span>Composition-only model
            </p>
          </div>
          <div className="viewer-intro-actions">
            <label className="viewer-sample-label">
              Review composition
              <select
                aria-label="Review composition"
                value={formula}
                onChange={(e) => {
                  setFormula(e.target.value);
                  setRecordId(
                    catalog.find((r) => r.state.formulaLabel === e.target.value)
                      ?.id ?? "",
                  );
                }}
              >
                {examples.map((f) => (
                  <option key={f}>{f}</option>
                ))}
              </select>
            </label>
            <button
              className="viewer-shortlist"
              aria-pressed={shortlist.includes(formula)}
              onClick={() =>
                setShortlist(
                  shortlist.includes(formula)
                    ? shortlist.filter((f) => f !== formula)
                    : [...shortlist, formula],
                )
              }
            >
              <Icon
                name={shortlist.includes(formula) ? "check" : "plus"}
                size={16}
              />
              {shortlist.includes(formula)
                ? "In preview shortlist"
                : "Preview shortlist"}
            </button>
          </div>
        </div>
        {tc && (
          <p className="viewer-science-note">
            Conditional on known-superconductor sampling. This model cannot
            determine whether the composition is superconducting.
          </p>
        )}
        <div className="viewer-layout">
          <aside
            className="viewer-prediction"
            aria-label="Synthetic composition prediction"
          >
            <div className="viewer-prediction-heading">
              <p className="eyebrow">COMPOSITION MODEL</p>
              <span>SYNTHETIC</span>
            </div>
            <p className="viewer-prediction-label">Conventional point</p>
            <div className="viewer-value" data-testid="prediction-point">
              {row.point?.base.toFixed(2)}
              <span>{response.units}</span>
            </div>
            <p className="viewer-estimand">
              {tc
                ? "Conditional median reported Tc"
                : "Reported band-gap estimand"}
            </p>
            <p className="viewer-fixture-warning">
              Invented development value, not scientific inference.
            </p>
            <div className="viewer-interval">
              <p className="eyebrow">PREDICTION CONTEXT</p>
              {interval ? (
                <>
                  <h3>
                    {interval.lower.toFixed(2)}–{interval.upper.toFixed(2)}{" "}
                    <small>{response.units}</small>
                  </h3>
                  <p>
                    Standard nominal {interval.level * 100}% base interval ·
                    synthetic
                  </p>
                  <PredictionInterval
                    point={row.point!.base}
                    corrected={row.point!.analogue_corrected}
                    interval={interval}
                    units={response.units}
                    description="Synthetic development values, not scientific inference."
                  />
                  <p className="viewer-qualification">
                    Compatible with the conventional base point only. Marginal
                    coverage is not guaranteed under chemical shift. Analogue
                    correction does not inherit this interval.
                  </p>
                </>
              ) : (
                <p>
                  No calibrated Tc interval exists. A band-gap interval must not
                  be inherited.
                </p>
              )}
            </div>
            <div className="viewer-diagnostics">
              <p className="eyebrow">ENSEMBLE DIAGNOSTICS · SYNTHETIC</p>
              <dl>
                <div>
                  <dt>Ensemble sample SD</dt>
                  <dd>
                    {row.uncertainty?.ensemble_sd?.toFixed(2) ?? "Unavailable"}{" "}
                    {response.units}
                  </dd>
                </div>
                <div>
                  <dt>Predicted-error scale</dt>
                  <dd>
                    {row.uncertainty?.predicted_error_scale?.toFixed(2) ??
                      "Unavailable"}{" "}
                    {response.units}
                  </dd>
                </div>
              </dl>
              <p className="viewer-qualification">
                Model variability and error-scale diagnostics, not an individual
                success probability.
              </p>
            </div>
          </aside>
          <section
            className="viewer-structure"
            aria-label="Independent crystallographic structure"
          >
            <div className="viewer-section-top">
              <div>
                <p className="eyebrow">INDEPENDENT CRYSTALLOGRAPHY</p>
                <h2>{record ? record.phase : "Crystal structure"}</h2>
              </div>
              {record && (
                <a
                  className="viewer-source-tag"
                  href={record.state.source.reference}
                  target="_blank"
                  rel="noreferrer"
                >
                  {record.state.source.title}
                  <span aria-hidden="true"> ↗</span>
                </a>
              )}
            </div>
            {variants.length > 1 && (
              <div
                className="viewer-polymorph"
                role="group"
                aria-label="Verified polymorph selection"
              >
                {variants.map((r) => (
                  <button
                    key={r.id}
                    aria-pressed={record.id === r.id}
                    onClick={() => setRecordId(r.id)}
                  >
                    {r.phase}
                    <span>{r.state.source.title}</span>
                  </button>
                ))}
              </div>
            )}
            <p className="viewer-structure-boundary">
              Display reference only. Changing the structure does not change the
              composition prediction.
            </p>
            {record && (
              <p className="viewer-record-condition">{record.qualification}</p>
            )}
            {reviewState === "load-failure" ? (
              <div className="crystal-empty" role="alert">
                <span>STRUCTURE-LOADING FAILURE · STATE STUDY</span>
                <h3>The structural record could not be loaded.</h3>
                <p>
                  No alternative crystal has been substituted. Prediction
                  context remains available.
                </p>
                <button
                  onClick={() => {
                    setReviewState("verified");
                    setRetry(retry + 1);
                  }}
                >
                  Retry structural record
                </button>
              </div>
            ) : (
              <CrystalViewer
                key={retry}
                state={structuralState}
                theme={theme}
                accent={accent}
              />
            )}
            {record && (
              <div className="viewer-record-facts">
                <div>
                  <span>Space group</span>
                  <strong>{record.spaceGroup}</strong>
                </div>
                <div>
                  <span>Unit cell / Å</span>
                  <strong>
                    {record.cellParameters
                      .slice(0, 3)
                      .map((v) => Number(v.toFixed(5)))
                      .join(" · ")}
                  </strong>
                </div>
                <div>
                  <span>Cell angles / °</span>
                  <strong>{record.cellParameters.slice(3).join(" · ")}</strong>
                </div>
              </div>
            )}
            {record && (
              <details className="viewer-source-details">
                <summary>
                  Structural source & experimental details <span>↗</span>
                </summary>
                <div>
                  {record.crystalSystem && (
                    <p>Crystal system: {record.crystalSystem}.</p>
                  )}
                  <p>{record.occupancyNote}</p>
                  <p>{record.reference}</p>
                  <p>{record.state.source.localUsePermission}</p>
                  <p>
                    <a href={`/structures/cod/${record.id}.cif`} download>
                      Original COD CIF ↓
                    </a>
                    <span className="viewer-divider">/</span>
                    <a
                      href={record.retrievedFrom}
                      target="_blank"
                      rel="noreferrer"
                    >
                      Retrieval mirror ↗
                    </a>
                  </p>
                  <p>
                    Source SHA-256: <code>{record.sourceSha256}</code>
                  </p>
                  <p>
                    This independently selected reference is not asserted to be
                    the structure of a training or experimental target
                    measurement.
                  </p>
                </div>
              </details>
            )}
          </section>
        </div>
        <div className="viewer-context">
          <section>
            <p className="eyebrow">ELEMENTAL COMPOSITION</p>
            <h2>What the model sees.</h2>
            <dl className="viewer-fractions">
              {Object.entries(row.atomic_fractions ?? {}).map(
                ([element, fraction]) => (
                  <div key={element}>
                    <dt>{element}</dt>
                    <dd>
                      {(fraction * 100).toFixed(1)}
                      <small>%</small>
                    </dd>
                  </div>
                ),
              )}
            </dl>
            <p className="viewer-qualification">
              Atomic fractions, not mass fractions. No structural descriptor is
              passed to the composition model.
            </p>
          </section>
          <section>
            <p className="eyebrow">CHEMICAL ANALOGUE · SYNTHETIC</p>
            <h2>A relationship, not a structure.</h2>
            {tc ? (
              <p>No Tc analogue correction is supported.</p>
            ) : row.analogue?.selected_anchor ? (
              <>
                <p className="viewer-analogue">
                  {row.analogue.selected_anchor.replaced_element}
                  <span>→</span>
                  {row.analogue.selected_anchor.replacement_element}
                </p>
                <p>
                  Saved single-substitution fixture. Analogue-corrected point:{" "}
                  {row.point?.analogue_corrected?.toFixed(2) ?? "unavailable"}{" "}
                  eV.
                </p>
              </>
            ) : (
              <p>No eligible analogue in this saved fixture.</p>
            )}
            <p className="viewer-qualification">
              Composition relationships do not establish phase, structure,
              oxidation state or mechanism. Correction does not inherit the base
              interval.
            </p>
          </section>
        </div>
        <details className="viewer-technical">
          <summary>
            Prediction evidence & provenance <span>+</span>
          </summary>
          <div>
            <p>
              This explicitly activated design harness reads unchanged invented
              fixtures from <code>src/data/fixtures.json</code>. It does not
              call the scientific API or load private artifacts.
            </p>
            <dl>
              <div>
                <dt>Fixture model</dt>
                <dd>{response.model_version}</dd>
              </div>
              <div>
                <dt>Composition identity from fixture</dt>
                <dd>{row.canonical_id}</dd>
              </div>
            </dl>
            <p>
              Live predictions, request ownership, chemical canonicalisation,
              intervals and rankings remain Codex-owned. Crystallography is
              display-only and independently attributed. No structure-specific
              inference is implied.
            </p>
            <p>
              No synthesis feasibility, stability, mechanism, device performance
              or anisotropy is established.
            </p>
          </div>
        </details>
        <details className="viewer-review">
          <summary>Design review states</summary>
          <label>
            Structural state study
            <select
              aria-label="Structural state study"
              value={reviewState}
              onChange={(e) => setReviewState(e.target.value)}
            >
              <option value="verified">Verified record</option>
              <option value="unavailable">No verified structure</option>
              <option value="invalid">Invalid structural data</option>
              <option value="load-failure">Structure-loading failure</option>
            </select>
          </label>
        </details>
      </main>
    </>
  );
}

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <ViewerPreview />
  </React.StrictMode>,
);
