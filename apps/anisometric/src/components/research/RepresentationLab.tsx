/**
 * From formula to representation: the genuine D2 descriptor row the Version 2
 * band-gap model receives (from the local service), each value placed against
 * the training distribution (aggregate quantiles), then the live predictions.
 * Descriptor values are inputs, not explanations of a prediction.
 */
import { useEffect, useRef, useState } from "react";
import { Formula } from "../ui";
import { RequestGate, failureText } from "../../data/live";
import type { PredictionRowV2 } from "../../data/adapter";
import { BG, TC, fmt, research, researchApi } from "../../data/research";
import type { Representation } from "../../data/research";
import { linear } from "./charts";
import { useInView } from "./useInView";

const GROUPS: { group: string; blurb: string }[] = [
  {
    group: "Stoichiometry",
    blurb: "How evenly the atoms are shared (p-norms of the fractions).",
  },
  {
    group: "Valence orbitals",
    blurb: "Share of valence electrons in s, p, d and f orbitals.",
  },
  {
    group: "Electronic heuristics",
    blurb:
      "Elemental-data estimates of band centre and orbital gap (labelled heuristics).",
  },
  {
    group: "Ionic character",
    blurb:
      "Whether a charge-balanced assignment exists, and how ionic the bonds would be.",
  },
  {
    group: "Transition metals",
    blurb: "Fraction of atoms that are transition metals.",
  },
  {
    group: "Elemental statistics",
    blurb:
      "Composition-weighted averages and ranges of tabulated element properties.",
  },
];
const NICE: Record<string, string> = {
  "0-norm": "Number of elements",
  "2-norm": "Stoichiometric 2-norm",
  "3-norm": "Stoichiometric 3-norm",
  "10-norm": "Stoichiometric 10-norm",
  "frac s valence electrons": "s-electron fraction",
  "frac p valence electrons": "p-electron fraction",
  "frac d valence electrons": "d-electron fraction",
  "frac f valence electrons": "f-electron fraction",
  "compound possible": "Charge balance possible",
  "max ionic char": "Maximum ionic character",
  "avg ionic char": "Mean ionic character",
  "band center": "Band centre (eV)",
  gap_AO: "Orbital gap heuristic (eV)",
  "transition metal fraction": "Transition-metal fraction",
  "MagpieData mean Electronegativity": "Mean electronegativity",
  "MagpieData range Electronegativity": "Electronegativity range",
  "MagpieData mean NValence": "Mean valence electrons",
  "MagpieData mean CovalentRadius": "Mean covalent radius (pm)",
  "MagpieData mean MeltingT": "Mean elemental melting point (K)",
  "MagpieData mean Number": "Mean atomic number",
};
const EXAMPLES = ["GaAs", "ZnO", "CdTe", "SrTiO3", "MgB2", "Cu", "He"];

function DescriptorTrack({
  name,
  value,
  q,
}: {
  name: string;
  value: number | null;
  q: number[];
}) {
  const span = q[4] - q[0] || Math.abs(q[2]) || 1;
  const domain: [number, number] = [q[0] - span * 0.25, q[4] + span * 0.25];
  const x = linear(domain, [0, 100]);
  const clamp = (v: number) => Math.max(0, Math.min(100, x(v)));
  const outside = value !== null && (value < q[0] || value > q[4]);
  return (
    <div className="dtrack">
      <span className="dtrack-name">{NICE[name] ?? name}</span>
      <span className="dtrack-bar" aria-hidden="true">
        <i
          className="dtrack-range"
          style={{
            left: `${clamp(q[0])}%`,
            width: `${clamp(q[4]) - clamp(q[0])}%`,
          }}
        />
        <i
          className="dtrack-iqr"
          style={{
            left: `${clamp(q[1])}%`,
            width: `${Math.max(0.8, clamp(q[3]) - clamp(q[1]))}%`,
          }}
        />
        <i className="dtrack-median" style={{ left: `${clamp(q[2])}%` }} />
        {value !== null && (
          <b
            className={`dtrack-value ${outside ? "outside" : ""}`}
            style={{ left: `${clamp(value)}%` }}
          />
        )}
      </span>
      <span className={`dtrack-number ${value === null ? "missing" : ""}`}>
        {value === null
          ? "missing"
          : Math.abs(value) >= 100
            ? value.toFixed(0)
            : value.toFixed(3)}
      </span>
    </div>
  );
}

function Ladder({
  title,
  units,
  steps,
}: {
  title: string;
  units: string;
  steps: { label: string; value: number; key: string; strong?: boolean }[];
}) {
  const base = steps[0].value;
  const x = linear([0, Math.max(...steps.map((s) => s.value))], [0, 100]);
  return (
    <div className="ladder">
      <h4>{title}</h4>
      <p className="ladder-key">
        Mean absolute error from zero. Shorter bars mean smaller errors.
      </p>
      <ol>
        {steps.map((s) => (
          <li key={s.key} className={s.strong ? "strong" : ""}>
            <span className="ladder-label">{s.label}</span>
            <span className="ladder-bar" aria-hidden="true">
              <i style={{ width: `${x(s.value)}%` }} />
            </span>
            <span className="ladder-value">
              {s.value.toFixed(units === "K" ? 2 : 3)} {units}
              <small>
                {s.key === steps[0].key
                  ? "reference"
                  : `${(((s.value - base) / base) * 100).toFixed(1)}%`}
              </small>
            </span>
          </li>
        ))}
      </ol>
    </div>
  );
}

type Estimate = { row: PredictionRowV2 } | { error: string };
type LabState =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; rep: Representation; bg?: Estimate; tc?: Estimate };

function LabEstimate({
  estimate,
  bandGap = false,
}: {
  estimate?: Estimate;
  bandGap?: boolean;
}) {
  const row = estimate && "row" in estimate ? estimate.row : null;
  const interval = row?.uncertainty?.intervals[0];
  return (
    <div>
      <h4>{bandGap ? "Electronic band gap" : "Critical temperature"}</h4>
      {!estimate ? (
        <span role="status">Predicting…</span>
      ) : "error" in estimate ? (
        <span role="status">{estimate.error}</span>
      ) : (
        <>
          <b>
            {fmt(row?.point?.base, bandGap ? 2 : 1)}
            <em>{bandGap ? "eV" : "K"}</em>
          </b>
          <span>
            {bandGap
              ? interval
                ? `${Math.round(interval.level * 100)}% interval · ${fmt(interval.lower)}–${fmt(interval.upper)} eV`
                : "No interval available"
              : "If superconducting · No interval"}
          </span>
        </>
      )}
    </div>
  );
}

export default function RepresentationLab() {
  const [draft, setDraft] = useState("GaAs");
  const [request, setRequest] = useState({ formula: "GaAs", explicit: false });
  const { formula } = request;
  const [state, setState] = useState<LabState>({ status: "loading" });
  const gate = useRef(new RequestGate());
  const [view, visible] = useInView<HTMLDivElement>();
  const active = visible || request.explicit;
  const busy =
    state.status === "loading" ||
    (state.status === "ready" && (!state.bg || !state.tc));
  function represent(value: string) {
    const next = value.trim();
    if (!next || (next === formula && busy && active)) return;
    gate.current.invalidate();
    // On a retry, keep the current fractions visible until the service responds.
    if (next === formula && state.status === "ready") {
      setState({ status: "ready", rep: state.rep });
    } else setState({ status: "loading" });
    setRequest({ formula: next, explicit: true });
  }
  useEffect(() => {
    if (!active) return;
    const current = gate.current;
    void current.run(
      async (signal) => {
        const rep = await researchApi.representation(request.formula, signal);
        if (signal.aborted) return;
        // Fractions and descriptors are complete before either model responds.
        setState({ status: "ready", rep });
        async function predict(kind: "bg" | "tc") {
          let result: Estimate;
          try {
            const response = await researchApi.predict(
              kind === "bg" ? BG : TC,
              [request.formula],
              kind === "bg"
                ? ["base", "intervals", "support"]
                : ["base", "support"],
              signal,
            );
            const row = response.results[0];
            result = row?.point
              ? { row: row as PredictionRowV2 }
              : { error: "No estimate available for this formula." };
          } catch (error) {
            result = { error: failureText(error) };
          }
          if (!signal.aborted)
            setState((previous) =>
              previous.status === "ready" && previous.rep === rep
                ? { ...previous, [kind]: result }
                : previous,
            );
        }
        await Promise.all([predict("bg"), predict("tc")]);
      },
      () => {},
      (error) => setState({ status: "error", message: failureText(error) }),
    );
    return () => current.invalidate();
  }, [request, active]);
  const quantiles = research.aggregates.band_gap.descriptors;
  const a = research.band_gap_stage_a.points,
    mae = (key: string) => a.find((p) => p.candidate === key)!.mae;
  const t = research.tc.stage_a,
    tmae = (key: string) => t.find((p) => p.pipeline === key)!.mae;
  const compound = research.band_gap_stage_a.ablation.find(
    (r) => r.ablation.endsWith("noCompoundPossible") && r.population === "all",
  )!;
  const ready = state.status === "ready" ? state : null;
  const fractions = ready ? Object.entries(ready.rep.atomic_fractions) : [];

  return (
    <div className="representation-lab" ref={view}>
      <form
        className="rinput"
        onSubmit={(e) => {
          e.preventDefault();
          represent(draft);
        }}
      >
        <label htmlFor="representation-formula">Composition</label>
        <input
          id="representation-formula"
          value={draft}
          required
          maxLength={200}
          spellCheck={false}
          autoComplete="off"
          onChange={(e) => setDraft(e.target.value)}
        />
        <button
          type="submit"
          className="button primary"
          aria-label="Represent"
          disabled={
            !draft.trim() || (busy && formula === draft.trim() && active)
          }
        >
          {busy && formula === draft.trim() && active
            ? "Working…"
            : "Represent"}
        </button>
        <span className="rinput-examples">
          {EXAMPLES.map((f) => (
            <button
              type="button"
              key={f}
              aria-pressed={formula === f}
              onClick={() => {
                setDraft(f);
                represent(f);
              }}
            >
              <Formula value={f} />
            </button>
          ))}
        </span>
      </form>
      {state.status === "error" && (
        <p className="rerror" role="alert">
          {state.message}
        </p>
      )}
      {state.status === "loading" && (
        <p role="status" className="lab-loading">
          Calculating atomic fractions for <Formula value={formula} />…
        </p>
      )}
      {ready && (
        <div className="pipeline ready">
          <section className="pipeline-stage">
            <span className="stage-index">01 · Formula</span>
            <div className="stage-formula" title={ready.rep.canonical_id}>
              <Formula value={ready.rep.formula} />
            </div>
            <p>
              {ready.rep.chemical_system.split("-").join("–")} ·{" "}
              {fractions.length}{" "}
              {fractions.length === 1 ? "element" : "elements"}
            </p>
          </section>
          <section className="pipeline-stage">
            <span className="stage-index">02 · Atomic fractions</span>
            <div className="stage-fractions">
              {fractions.map(([e, f]) => (
                <div key={e}>
                  <b>{e}</b>
                  <span>
                    <i style={{ width: `${f * 100}%` }} />
                  </span>
                  <em>{(f * 100).toFixed(1)}%</em>
                </div>
              ))}
            </div>
          </section>
          <section className="pipeline-stage wide">
            <span className="stage-index">
              03 · Representation <small>20 of 156 descriptors</small>
            </span>
            <div className="stage-descriptors">
              {GROUPS.map(({ group, blurb }) => (
                <div key={group} className="dgroup">
                  <h5 title={blurb}>{group}</h5>
                  {Object.keys(NICE)
                    .filter((name) => quantiles[name]?.group === group)
                    .map((name) => [name, quantiles[name]] as const)
                    .map(([name, q]) => (
                      <DescriptorTrack
                        key={name}
                        name={name}
                        q={q.q}
                        value={
                          ready.rep.features.find((f) => f.name === name)
                            ?.value ?? null
                        }
                      />
                    ))}
                </div>
              ))}
            </div>
            <p className="dlegend">
              <span>
                <i className="dl-range" /> training 5–95%
              </span>
              <span>
                <i className="dl-iqr" /> middle half
              </span>
              <span>
                <i className="dl-median" /> median
              </span>
              <span>
                <i className="dl-value" /> this composition
              </span>
              {ready.rep.imputed_count > 0 && (
                <b>
                  {" "}
                  · {ready.rep.imputed_count} descriptors unavailable for these
                  elements
                </b>
              )}
            </p>
          </section>
          <section
            className="pipeline-stage pipeline-output"
            aria-live="polite"
          >
            <span className="stage-index">04 · Predictions</span>
            <div className="stage-predictions">
              <LabEstimate estimate={ready.bg} bandGap />
              <LabEstimate estimate={ready.tc} />
            </div>
          </section>
        </div>
      )}
      <div className="ladders">
        <Ladder
          title="Band gap · each step adds representation"
          units="eV"
          steps={[
            { key: "O0", label: "Reference", value: mae("O0") },
            {
              key: "lgbm_D0",
              label: "Tuned · elemental statistics",
              value: mae("lgbm_D0"),
            },
            {
              key: "et_D1",
              label: "+ elemental fractions",
              value: mae("et_D1"),
            },
            {
              key: "F1_lgbm_D2",
              label: "Chemistry descriptors",
              value: mae("F1_lgbm_D2"),
              strong: true,
            },
            {
              key: "F1_lgbm_D3",
              label: "Correlation-filtered",
              value: mae("F1_lgbm_D3"),
            },
            {
              key: "E1a_mean",
              label: "Mean of both estimates",
              value: mae("E1a_mean"),
              strong: true,
            },
          ]}
        />
        <Ladder
          title="Tc · the gain comes from element identity"
          units="K"
          steps={[
            { key: "O0_Tc", label: "Reference", value: tmae("O0_Tc") },
            {
              key: "T_xgb_D0",
              label: "Tuned · elemental statistics",
              value: tmae("T_xgb_D0"),
            },
            {
              key: "T_xgb_D1",
              label: "+ elemental fractions",
              value: tmae("T_xgb_D1"),
              strong: true,
            },
            {
              key: "T_lgbm_D2",
              label: "Chemistry descriptors",
              value: tmae("T_lgbm_D2"),
            },
            {
              key: "T_lgbm_D3",
              label: "Correlation-filtered",
              value: tmae("T_lgbm_D3"),
            },
            { key: "FR_Tc", label: "Fractions only", value: tmae("FR_Tc") },
          ]}
        />
      </div>
      <p className="rnote">
        These exploratory results show mean absolute error. For the band gap,
        removing the charge-balance descriptor changed MAE by{" "}
        {compound.delta.toFixed(3)} eV (95% CI {compound.ci95_low.toFixed(3)} to{" "}
        {compound.ci95_high.toFixed(3)}). For Tc, knowing which elements are
        present carries most of the signal; chemistry descriptors add little.
        Descriptor values shown above are model inputs, not explanations of an
        individual prediction.
      </p>
    </div>
  );
}
