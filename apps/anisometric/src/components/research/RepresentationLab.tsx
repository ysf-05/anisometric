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
    group: "Ionic character",
    blurb:
      "Whether a charge-balanced assignment exists, and how ionic the bonds would be.",
  },
  {
    group: "Electronic heuristics",
    blurb:
      "Elemental-data estimates of band centre and orbital gap (labelled heuristics).",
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
  const lo = Math.min(...steps.map((s) => s.value)) * 0.97;
  const x = linear([lo, base * 1.005], [0, 100]);
  return (
    <div className="ladder">
      <h4>{title}</h4>
      <p className="ladder-key">
        Bar length is mean absolute error: shorter is better.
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

export default function RepresentationLab() {
  const [formula, setFormula] = useState("GaAs");
  const [draft, setDraft] = useState("GaAs");
  const [state, setState] = useState<
    | { status: "loading" }
    | { status: "error"; message: string }
    | {
        status: "ready";
        rep: Representation;
        bg: PredictionRowV2 | null;
        tc: PredictionRowV2 | null;
      }
  >({ status: "loading" });
  const gate = useRef(new RequestGate());
  const [view, visible] = useInView<HTMLDivElement>();
  useEffect(() => {
    if (!visible) return;
    setState({ status: "loading" });
    void gate.current.run(
      async (signal) => {
        const rep = await researchApi.representation(formula, signal);
        const bg = await researchApi.predict(
          BG,
          [formula],
          ["base", "intervals", "support"],
          signal,
        );
        const tc = await researchApi.predict(
          TC,
          [formula],
          ["base", "support"],
          signal,
        );
        return {
          rep,
          bg: (bg.results[0]?.point
            ? bg.results[0]
            : null) as PredictionRowV2 | null,
          tc: (tc.results[0]?.point
            ? tc.results[0]
            : null) as PredictionRowV2 | null,
        };
      },
      (value) => setState({ status: "ready", ...value }),
      (error) => setState({ status: "error", message: failureText(error) }),
    );
    return () => gate.current.invalidate();
  }, [formula, visible]);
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
  const interval = ready?.bg?.uncertainty?.intervals[0];
  return (
    <div className="representation-lab" ref={view}>
      <form
        className="rinput"
        onSubmit={(e) => {
          e.preventDefault();
          if (draft.trim()) setFormula(draft.trim());
        }}
      >
        <label htmlFor="representation-formula">Composition</label>
        <input
          id="representation-formula"
          value={draft}
          maxLength={200}
          spellCheck={false}
          autoComplete="off"
          onChange={(e) => setDraft(e.target.value)}
        />
        <button type="submit" className="button primary">
          Represent
        </button>
        <span className="rinput-examples">
          {EXAMPLES.map((f) => (
            <button
              type="button"
              key={f}
              aria-pressed={formula === f}
              onClick={() => {
                setDraft(f);
                setFormula(f);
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
      <div
        className={`pipeline ${state.status}`}
        aria-busy={state.status === "loading"}
      >
        <section className="pipeline-stage">
          <span className="stage-index">01 · Formula</span>
          <div className="stage-formula">
            <Formula value={ready?.rep.formula ?? formula} />
          </div>
          <p>
            Text a chemist writes. Validated and reduced to a canonical
            identity.
          </p>
          <code>{ready?.rep.canonical_id ?? "…"}</code>
        </section>
        <section className="pipeline-stage">
          <span className="stage-index">02 · Composition</span>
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
          <p>
            Atomic fractions: the only information the model ever sees about the
            material.
          </p>
        </section>
        <section className="pipeline-stage wide">
          <span className="stage-index">
            03 · Representation <small>156 numbers; 20 shown</small>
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
                        ready
                          ? (ready.rep.features.find((f) => f.name === name)
                              ?.value ?? null)
                          : null
                      }
                    />
                  ))}
              </div>
            ))}
          </div>
          <p className="dlegend">
            <i className="dl-range" /> training 5–95%
            <i className="dl-iqr" /> middle half
            <i className="dl-median" /> median
            <i className="dl-value" /> this composition
            {ready && ready.rep.imputed_count > 0 && (
              <b>
                {" "}
                · {ready.rep.imputed_count} descriptors unavailable for these
                elements
              </b>
            )}
          </p>
        </section>
        <section className="pipeline-stage">
          <span className="stage-index">04 · Prediction</span>
          <div className="stage-predictions">
            <div>
              <small>Band gap · E1a</small>
              <b>
                {fmt(ready?.bg?.point?.base)}
                <em>eV</em>
              </b>
              {interval && (
                <span>
                  90% interval {fmt(interval.lower)}–{fmt(interval.upper)}
                </span>
              )}
            </div>
            <div>
              <small>Tc · LightGBM-D3, if superconducting</small>
              <b>
                {fmt(ready?.tc?.point?.base, 1)}
                <em>K</em>
              </b>
              <span>Conditional; no interval</span>
            </div>
          </div>
          <p>Live from the Version 2 models on this computer.</p>
        </section>
      </div>
      <div className="ladders">
        <Ladder
          title="Band gap · each step adds representation"
          units="eV"
          steps={[
            { key: "O0", label: "Version 1 method", value: mae("O0") },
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
              label: "+ chemistry descriptors (D2)",
              value: mae("F1_lgbm_D2"),
              strong: true,
            },
            {
              key: "F1_lgbm_D3",
              label: "Correlation-filtered (D3)",
              value: mae("F1_lgbm_D3"),
            },
            {
              key: "E1a_mean",
              label: "E1a: mean of D3 and D2",
              value: mae("E1a_mean"),
              strong: true,
            },
          ]}
        />
        <Ladder
          title="Tc · the gain comes from element identity"
          units="K"
          steps={[
            { key: "O0_Tc", label: "Version 1 method", value: tmae("O0_Tc") },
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
              label: "+ chemistry descriptors (D2)",
              value: tmae("T_lgbm_D2"),
            },
            {
              key: "T_lgbm_D3",
              label: "Correlation-filtered (D3)",
              value: tmae("T_lgbm_D3"),
            },
            { key: "FR_Tc", label: "Fractions only", value: tmae("FR_Tc") },
          ]}
        />
      </div>
      <p className="rnote">
        Stage A development results on the design pool (exploratory model
        selection, mean absolute error). For band gaps the decisive step is
        chemistry: removing the single charge-balance descriptor raises error by{" "}
        {compound.delta.toFixed(3)} eV (95% CI {compound.ci95_low.toFixed(3)} to{" "}
        {compound.ci95_high.toFixed(3)}). For Tc, knowing which elements are
        present carries most of the signal; chemistry descriptors add little.
        Descriptor values shown above are model inputs, not explanations of an
        individual prediction.
      </p>
    </div>
  );
}
