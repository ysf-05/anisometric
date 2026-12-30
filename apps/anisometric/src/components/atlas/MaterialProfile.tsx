/** Everything else a formula says about itself: stability, strength, energy and known neighbours. */
import { useEffect, useState } from "react";
import {
  loadProfile,
  stabilityVerdict,
  stiffnessLikeness,
} from "../../data/atlas";
import type { Basis, Estimate, Profile } from "../../data/atlas";
import { ApiError } from "../../data/live";
import InfoTip from "../InfoTip";
import { Button, Formula } from "../ui";
import { sourceLink } from "./MeasuredGap";
import PhaseDiagram from "./PhaseDiagram";
import "./atlas.css";

const basisText: Record<Basis, [string, string]> = {
  calculated: [
    "Calculated",
    "Looked up for this exact composition in the Materials Project. A quantum-mechanical calculation, not a measurement.",
  ],
  estimate: [
    "Estimated",
    "Predicted from the formula by models trained on calculated materials. The models used never saw this set of elements together.",
  ],
  measured_estimate: [
    "Estimated, measured scale",
    "Predicted from the formula by a model trained on laboratory measurements.",
  ],
  derived: ["Worked out", "Arithmetic on the other values on this page."],
};
export function BasisTag({ basis }: { basis: Basis }) {
  const [text, detail] = basisText[basis];
  return (
    <span className={`basis-tag ${basis}`}>
      {text}
      <InfoTip label={`“${text}” values`}>{detail}</InfoTip>
    </span>
  );
}
const signed = (v: number, digits: number) =>
  v.toFixed(digits).replace("-", "−");

/** One value on a scale with familiar materials marked. */
function Ruler({
  value,
  lower,
  upper,
  range,
  marks,
  log = false,
  label,
}: {
  value: number;
  lower?: number;
  upper?: number;
  range: [number, number];
  marks: [number, string][];
  log?: boolean;
  label: string;
}) {
  const f = (v: number) => (log ? Math.log10(v) : v);
  const at = (v: number) =>
    Math.max(
      0,
      Math.min(100, ((f(v) - f(range[0])) / (f(range[1]) - f(range[0]))) * 100),
    );
  return (
    <div className="ruler" role="img" aria-label={label}>
      <div className="ruler-track">
        {lower !== undefined && upper !== undefined && (
          <i
            className="ruler-range"
            style={{
              left: `${at(Math.max(lower, range[0]))}%`,
              right: `${100 - at(upper)}%`,
            }}
          />
        )}
        {marks.map(([v, name]) => (
          <span key={name} className="ruler-mark" style={{ left: `${at(v)}%` }}>
            <i />
            <small>{name}</small>
          </span>
        ))}
        <b className="ruler-point" style={{ left: `${at(value)}%` }} />
      </div>
    </div>
  );
}
function IntervalText({
  e,
  digits,
  units,
}: {
  e: Estimate;
  digits: number;
  units?: string;
}) {
  return (
    <small className="interval-text">
      {Math.round(e.level * 100)}% range {signed(e.lower, digits)} to{" "}
      {signed(e.upper, digits)}
      {units ? ` ${units}` : ""}
    </small>
  );
}

function StabilityCard({
  profile,
  onInvestigate,
}: {
  profile: Profile;
  onInvestigate?: (f: string) => void;
}) {
  const s = profile.stability;
  if (!s)
    return (
      <section className="profile-card stability-card">
        <h3>Will it hold together?</h3>
        <p>
          {profile.phases.elements.length === 1
            ? "Pure elements are the zero point of this scale, so there is nothing to compare."
            : "There is no complete set of known phases to compare against."}
        </p>
      </section>
    );
  const verdict = stabilityVerdict(s);
  const calculated = s.basis === "calculated";
  const mev = Math.round(Math.abs(s.energy_against_competitors) * 1000);
  const below = s.energy_against_competitors < 0;
  const above = Math.round(s.energy_above_hull * 1000);
  return (
    <section className={`profile-card stability-card ${verdict.tone}`}>
      <header>
        <h3>Will it hold together?</h3>
        <BasisTag basis={s.basis} />
      </header>
      <p className="verdict">{verdict.title}</p>
      <p>
        {calculated ? (
          above === 0 ? (
            <>
              No known mixture of these elements is lower in energy
              {below && mev > 0 ? (
                <>. It beats the best alternative by {mev} meV per atom</>
              ) : null}
              .
            </>
          ) : (
            <>
              It sits {above} meV per atom above the most stable mixture.
              Materials this far up{" "}
              {above <= 50
                ? "are often made anyway"
                : "can exist, but tend to need unusual conditions"}
              .
            </>
          )
        ) : (
          <>
            Its estimated energy is {mev} meV per atom{" "}
            {below ? "below" : "above"} the best mixture of known phases.
            {s.database_share_near_stable !== null && (
              <>
                {" "}
                In testing, {Math.round(s.database_share_near_stable * 100)}% of
                database compounds with a similar estimate were stable or nearly
                so.
              </>
            )}
          </>
        )}
      </p>
      <Ruler
        value={Math.max(
          -0.4,
          Math.min(
            0.4,
            calculated && above > 0
              ? s.energy_above_hull
              : s.energy_against_competitors,
          ),
        )}
        range={[-0.4, 0.4]}
        marks={[[0, "break-even"]]}
        label={`Energy against competing phases: ${signed(s.energy_against_competitors, 3)} electronvolts per atom. Negative is more stable.`}
      />
      <div className="ruler-ends" aria-hidden="true">
        <span>← More stable</span>
        <span>Decomposes →</span>
      </div>
      <div className="competitors">
        <span>
          {below || above === 0 ? "Best alternative" : "Would split into"}
        </span>
        {s.competing_phases.map((p) => (
          <button
            key={p.formula}
            type="button"
            onClick={() => onInvestigate?.(p.formula)}
          >
            <Formula value={p.formula} />
            {s.competing_phases.length > 1 && (
              <small>{Math.round(p.atomic_share * 100)}%</small>
            )}
          </button>
        ))}
      </div>
      {!calculated && (
        <p className="card-note">
          Stability is the hardest thing here to predict from a formula. Use it
          to prioritise, not to rule a material out.
        </p>
      )}
    </section>
  );
}

function StrengthCard({ profile }: { profile: Profile }) {
  const m = profile.mechanics;
  if (!m) return null;
  const estimate =
    m.basis === "estimate" ? profile.estimates.bulk_modulus : undefined;
  const ductile = m.pugh_ratio > 1.75;
  return (
    <section className="profile-card">
      <header>
        <h3>How stiff and how hard?</h3>
        <BasisTag basis={m.basis} />
      </header>
      <p className="verdict">{stiffnessLikeness(m.bulk_modulus)}</p>
      <Ruler
        value={m.bulk_modulus}
        lower={estimate?.lower}
        upper={estimate?.upper}
        range={[10, 600]}
        log
        marks={[
          [46, "lead"],
          [160, "steel"],
          [443, "diamond"],
        ]}
        label={`Bulk modulus ${m.bulk_modulus.toFixed(0)} gigapascals.`}
      />
      <dl className="value-list">
        <div>
          <dt>
            Bulk modulus
            <InfoTip label="bulk modulus">
              Resistance to being squeezed evenly from all sides.
            </InfoTip>
          </dt>
          <dd>
            {m.bulk_modulus.toFixed(0)} GPa
            {estimate && <IntervalText e={estimate} digits={0} />}
          </dd>
        </div>
        <div>
          <dt>
            Shear modulus
            <InfoTip label="shear modulus">
              Resistance to a change of shape at constant volume.
            </InfoTip>
          </dt>
          <dd>
            {m.shear_modulus.toFixed(0)} GPa
            {estimate && (
              <IntervalText e={profile.estimates.shear_modulus} digits={0} />
            )}
          </dd>
        </div>
        <div>
          <dt>
            Vickers hardness
            <InfoTip label="hardness">
              Worked out from the two moduli with a published empirical fit. It
              assumes a solid equally strong in every direction, so none is
              given for layered ones. It overstates metals that deform easily.
              Real hardness also depends on grain size and defects.
            </InfoTip>
          </dt>
          <dd>
            {m.vickers_hardness === null
              ? "not given"
              : `about ${m.vickers_hardness.toFixed(m.vickers_hardness < 10 ? 1 : 0)} GPa`}
          </dd>
        </div>
        <div>
          <dt>
            Under stress
            <InfoTip label="brittle or ductile">
              Pugh’s rule: a bulk to shear ratio above 1.75 suggests a material
              bends before it breaks. A rough guide.
            </InfoTip>
          </dt>
          <dd>{ductile ? "tends to bend" : "tends to crack"}</dd>
        </div>
      </dl>
    </section>
  );
}

function EnergyCard({ profile }: { profile: Profile }) {
  const measured = profile.estimates.formation_enthalpy;
  const calculated = profile.known?.formation_energy;
  const estimate = profile.estimates.formation_energy;
  if (profile.phases.elements.length < 2) return null;
  const main = measured ?? estimate;
  return (
    <section className="profile-card">
      <header>
        <h3>How strongly does it form?</h3>
        <BasisTag basis={main.basis} />
      </header>
      <p className="verdict">
        {signed(main.value, 2)} <span>eV per atom</span>
      </p>
      <IntervalText e={main} digits={2} />
      <Ruler
        value={main.value}
        lower={main.lower}
        upper={main.upper}
        range={[-4.5, 0.5]}
        marks={[
          [-3.47, "Al₂O₃"],
          [-1.81, "ZnO"],
          [0, "elements"],
        ]}
        label={`Formation enthalpy ${main.value.toFixed(2)} electronvolts per atom.`}
      />
      <dl className="value-list">
        <div>
          <dt>Same, per mole of atoms</dt>
          <dd>{signed(main.value * 96.485, 0)} kJ/mol</dd>
        </div>
        <div>
          <dt>
            {calculated !== undefined
              ? "Calculated at 0 K"
              : "Estimated at 0 K"}
            <InfoTip label="the zero-kelvin value">
              A quantum calculation leaves out heat and vibration, so it differs
              a little from a room-temperature measurement.
            </InfoTip>
          </dt>
          <dd>{signed(calculated ?? estimate.value, 2)} eV per atom</dd>
        </div>
      </dl>
    </section>
  );
}

function RecordCard({
  profile,
  gap,
}: {
  profile: Profile;
  gap?: number | null;
}) {
  const k = profile.known;
  return (
    <section className="profile-card record-card">
      <header>
        <h3>
          {k ? "What is already on record" : "Not in the calculated database"}
        </h3>
      </header>
      {k ? (
        <>
          <dl className="value-list">
            <div>
              <dt>Calculated crystal structures</dt>
              <dd>{k.structures}</dd>
            </div>
            <div>
              <dt>
                Calculated band gap
                <InfoTip label="the calculated band gap">
                  The PBE method usually comes out well below the measured gap,
                  often by a third or more. That is why the headline estimate is
                  trained on measurements.
                </InfoTip>
              </dt>
              <dd>
                {k.pbe_gap.toFixed(2)} eV
                {gap != null && (
                  <small className="interval-text">
                    estimate of the measured gap: {gap.toFixed(2)} eV
                  </small>
                )}
              </dd>
            </div>
            {profile.measured_gap && (
              <div>
                <dt>
                  Measured band gap
                  {!profile.measured_gap.typical && " (one crystal form)"}
                </dt>
                <dd>
                  {profile.measured_gap.value.toFixed(2)} eV
                  <small className="interval-text">
                    <a
                      href={sourceLink(profile.measured_gap)}
                      target="_blank"
                      rel="noreferrer"
                    >
                      source ↗
                    </a>
                  </small>
                </dd>
              </div>
            )}
            <div>
              <dt>Magnetic moment per cell</dt>
              <dd>
                {k.magnetisation_per_cell < 0.05
                  ? "none"
                  : `${k.magnetisation_per_cell.toFixed(1)} μB`}
              </dd>
            </div>
          </dl>
          {k.mpid && (
            <a
              className="record-link"
              href={`https://next-gen.materialsproject.org/materials/${k.mpid}`}
              target="_blank"
              rel="noreferrer"
            >
              Open {k.mpid} in the Materials Project ↗
            </a>
          )}
        </>
      ) : (
        <p>
          The 2018 Materials Project snapshot has no entry for{" "}
          <Formula value={profile.formula} />, so every value here is an
          estimate.
          {profile.familiarity.chemical_system
            ? " It does hold other compounds of the same elements."
            : " It holds no compound of exactly these elements either, so take extra care."}
        </p>
      )}
    </section>
  );
}

/** Three sentences a first-year student can act on. */
export function summarise(profile: Profile, estimate?: number | null): string {
  const out: string[] = [];
  // A measurement settles the question wherever there is one.
  const gap = profile.measured_gap?.typical
    ? profile.measured_gap.value
    : estimate;
  const s = profile.stability,
    m = profile.mechanics;
  if (s) {
    const title = stabilityVerdict(s).title.toLowerCase();
    out.push(
      s.basis === "calculated"
        ? `This compound is on record and calculated to be ${title === "could decompose" ? "metastable, so it could decompose" : title}.`
        : title === "promising"
          ? "This compound is not on record, but its estimated energy looks promising."
          : title === "too close to call"
            ? "This compound is not on record, and its stability is too close to call."
            : "This compound is not on record and looks likely to decompose.",
    );
  }
  if (gap != null)
    out.push(
      gap < 0.1
        ? "It should conduct like a metal."
        : gap < 0.7
          ? "It should be a metal or a narrow-gap semiconductor. The model often can’t tell them apart this close to zero."
          : gap < 1.65
            ? "It should be a semiconductor that absorbs visible light."
            : gap < 3.26
              ? "It should be a semiconductor that absorbs part of the visible spectrum."
              : "Its gap is wide enough to let visible light through.",
    );
  if (m) out.push(`It is ${stiffnessLikeness(m.bulk_modulus)}.`);
  return out.join(" ");
}

export default function MaterialProfile({
  formula,
  gap,
  onInvestigate,
  onMap,
}: {
  formula: string;
  /** Headline band-gap estimate already on the page, if that is the property shown. */
  gap?: number | null;
  onInvestigate?: (formula: string) => void;
  onMap?: () => void;
}) {
  const [state, setState] = useState<{
    formula: string;
    profile?: Profile;
    error?: string;
    hidden?: boolean;
    /** Asking again cannot help, for example with too many elements. */
    final?: boolean;
  }>({ formula });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let live = true;
    setState({ formula });
    loadProfile(formula).then(
      (profile) => live && setState({ formula, profile }),
      (error) => {
        if (!live) return;
        const code = error instanceof ApiError ? error.code : "";
        setState({
          formula,
          // An older prediction service has no atlas. The page is complete without it.
          final: code.startsWith("unsupported") || code.startsWith("unfeat"),
          hidden: ["not_found", "atlas_unavailable"].includes(code),
          error:
            error instanceof Error
              ? error.message
              : "The profile could not be loaded.",
        });
      },
    );
    return () => {
      live = false;
    };
  }, [formula, attempt]);
  if (state.hidden) return null;
  const profile = state.formula === formula ? state.profile : undefined;
  return (
    <section className="material-profile" aria-labelledby="profile-title">
      <header className="profile-head">
        <div>
          <p className="eyebrow">MATERIAL PROFILE</p>
          <h2 id="profile-title">
            More about <Formula value={formula} />
          </h2>
          {profile && (
            <p className="profile-summary">{summarise(profile, gap)}</p>
          )}
        </div>
        {onMap && profile && (
          <Button onClick={onMap}>See it among 56,750 compounds</Button>
        )}
      </header>
      {state.error ? (
        <div className="profile-error" role="alert">
          <p>{state.error}</p>
          {!state.final && (
            <Button onClick={() => setAttempt((n) => n + 1)}>Try again</Button>
          )}
        </div>
      ) : !profile ? (
        <div
          className="profile-grid"
          role="status"
          aria-label="Loading the material profile"
        >
          {[0, 1, 2, 3].map((i) => (
            <div key={i} className="profile-card loading" />
          ))}
        </div>
      ) : (
        <>
          {profile.warnings
            .filter((w) => w.code !== "suspect_record")
            .map((w) => (
              <p key={w.code} className="card-note profile-warning">
                {w.message}
              </p>
            ))}
          <div className="profile-grid settled">
            <div>
              <StabilityCard profile={profile} onInvestigate={onInvestigate} />
              <StrengthCard profile={profile} />
              <RecordCard profile={profile} gap={gap} />
            </div>
            <div>
              {profile.phases.elements.length > 1 && (
                <section className="profile-card phase-card">
                  <header>
                    <h3>
                      Known {profile.phases.elements.join("–")} compounds
                      {profile.phases.elements.length < 4 && (
                        <InfoTip label="the phase map">
                          Each dot is a known compound. Select one to
                          investigate it. Stable ones have nothing below them in
                          energy.
                        </InfoTip>
                      )}
                    </h3>
                  </header>
                  <PhaseDiagram
                    profile={profile}
                    onInvestigate={onInvestigate}
                  />
                </section>
              )}

              <EnergyCard profile={profile} />
            </div>
          </div>
          <p className="profile-source">
            Calculated values: {profile.provenance.attribution}. Estimates use
            composition only. <a href="#rx-stability">How accurate are they?</a>
          </p>
        </>
      )}
    </section>
  );
}
