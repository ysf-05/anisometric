/** The rest of each material's profile, side by side, below the headline comparison. */
import { useEffect, useState } from "react";
import { loadProfile, stabilityVerdict } from "../../data/atlas";
import type { Profile } from "../../data/atlas";
import { Formula } from "../ui";
import "./atlas.css";

const minus = (text: string) => text.replace("-", "−");
type Line = {
  label: string;
  value: (p: Profile) => { text: string; note: string } | null;
};
const lines: Line[] = [
  {
    label: "Measured band gap",
    value: (p) =>
      p.measured_gap
        ? {
            text: `${p.measured_gap.value.toFixed(2)} eV`,
            note: p.measured_gap.typical
              ? "from an experiment"
              : "for a less stable crystal form",
          }
        : null,
  },
  {
    label: "Stability",
    value: (p) =>
      p.stability && {
        text: stabilityVerdict(p.stability).title,
        note:
          p.stability.basis === "calculated"
            ? p.stability.energy_above_hull <= 0.001
              ? "calculated, lowest in energy"
              : `calculated, ${Math.round(p.stability.energy_above_hull * 1000)} meV above the stable mix`
            : "estimated from the formula",
      },
  },
  {
    label: "Formation enthalpy",
    value: (p) => {
      const e = p.estimates.formation_enthalpy;
      return e && p.phases.elements.length > 1
        ? {
            text: `${minus(e.value.toFixed(2))} eV/atom`,
            note: `90% range ${minus(e.lower.toFixed(2))} to ${minus(e.upper.toFixed(2))}`,
          }
        : null;
    },
  },
  {
    label: "Bulk modulus",
    value: (p) =>
      p.mechanics && {
        text: `${p.mechanics.bulk_modulus.toFixed(0)} GPa`,
        note: p.mechanics.basis === "calculated" ? "calculated" : "estimated",
      },
  },
  {
    label: "Hardness",
    value: (p) => {
      const h = p.mechanics?.vickers_hardness;
      return h == null
        ? null
        : {
            text: `about ${h.toFixed(h < 10 ? 1 : 0)} GPa`,
            note: "worked out from stiffness",
          };
    },
  },
  {
    label: "Calculated band gap",
    value: (p) =>
      p.known && {
        text: `${p.known.pbe_gap.toFixed(2)} eV`,
        note: "PBE, usually too low",
      },
  },
];

export default function ProfileComparison({
  formulas,
}: {
  formulas: string[];
}) {
  const key = formulas.join("|");
  const [profiles, setProfiles] = useState<Record<string, Profile>>({});
  const [missing, setMissing] = useState(false);
  useEffect(() => {
    let live = true;
    setMissing(false);
    void Promise.allSettled(formulas.map(loadProfile)).then((results) => {
      if (!live) return;
      const found: Record<string, Profile> = {};
      results.forEach((r, i) => {
        if (r.status === "fulfilled") found[formulas[i]] = r.value;
      });
      setProfiles(found);
      setMissing(!Object.keys(found).length);
    });
    return () => {
      live = false;
    };
  }, [key]);
  if (missing) return null;
  return (
    <section
      className="profile-comparison"
      aria-labelledby="profile-comparison"
    >
      <h2 id="profile-comparison">Beyond the headline</h2>
      <div
        className="table-scroll"
        tabIndex={0}
        role="region"
        aria-label="More properties, side by side"
      >
        <table>
          <thead>
            <tr>
              <th scope="col">Property</th>
              {formulas.map((f) => (
                <th key={f} scope="col">
                  <Formula value={f} />
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {lines.map((line) => (
              <tr key={line.label}>
                <th scope="row">{line.label}</th>
                {formulas.map((f) => {
                  const v = profiles[f] && line.value(profiles[f]);
                  return (
                    <td key={f}>
                      {profiles[f] ? (v?.text ?? "Not available") : "…"}
                      {v && <small>{v.note}</small>}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
