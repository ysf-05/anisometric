/** Known compounds around a formula: an energy curve for two elements, a composition triangle for three. */
import { useId, useMemo, useState } from "react";
import type { Phase, Profile } from "../../data/atlas";
import { Formula } from "../ui";
import { lowerHull } from "./hull";
import { ticksFor } from "./scale";

const STABLE = 1e-4;
type Point = Phase & { query?: boolean };

export default function PhaseDiagram({
  profile,
  onInvestigate,
}: {
  profile: Profile;
  onInvestigate?: (formula: string) => void;
}) {
  const { elements, compounds, total } = profile.phases;
  const id = useId();
  const [focus, setFocus] = useState<string | null>(null);
  const own = profile.known?.formula;
  const energy =
    profile.known?.formation_energy ??
    profile.estimates.formation_energy?.value ??
    0;
  const points = useMemo<Point[]>(() => {
    const seen = compounds.filter((c) => c.formula !== own);
    return [
      ...seen,
      {
        formula: profile.formula,
        mpid: profile.known?.mpid ?? null,
        fractions: elements.map((e) => profile.atomic_fractions[e] ?? 0),
        formation_energy: energy,
        energy_above_hull: profile.stability?.energy_above_hull ?? 0,
        query: true,
      },
    ];
  }, [profile]);
  const active = points.find((p) => p.formula === focus) ?? points.at(-1)!;
  const events = (p: Point) => ({
    onPointerEnter: () => setFocus(p.formula),
    onPointerLeave: () => setFocus(null),
    onClick: () => !p.query && onInvestigate?.(p.formula),
  });
  const kind = (p: Point) =>
    `phase ${p.query ? "query" : ""} ${p.energy_above_hull <= STABLE ? "stable" : ""} ${focus === p.formula ? "active" : ""}`;
  const readout = (
    <p className="phase-readout" aria-live="polite">
      <b>
        <Formula value={active.formula} />
      </b>{" "}
      {active.query && !profile.known ? "estimated" : "calculated"} formation
      energy {active.formation_energy.toFixed(2).replace("-", "−")} eV/atom
      {active.energy_above_hull <= STABLE
        ? active.query && !profile.known
          ? ""
          : ", stable"
        : `, ${Math.round(active.energy_above_hull * 1000)} meV above the stable mix`}
    </p>
  );
  const key = (
    <ul className="phase-key">
      <li>
        <i className="stable" /> Stable
      </li>
      <li>
        <i /> Known, higher in energy
      </li>
      <li>
        <i className="query" /> <Formula value={profile.formula} />
      </li>
    </ul>
  );
  if (elements.length === 2) {
    const width = 460,
      height = 270,
      pad = { l: 48, r: 16, t: 14, b: 40 };
    const x = (f: number) => pad.l + f * (width - pad.l - pad.r);
    // Very unstable entries would flatten the useful part of the curve.
    const shown = points.filter((p) => p.query || p.formation_energy < 0.45);
    const low = Math.min(-0.1, ...shown.map((p) => p.formation_energy)) * 1.12,
      high = Math.max(0.12, ...shown.map((p) => p.formation_energy)) * 1.08;
    const y = (e: number) =>
      pad.t + ((high - e) / (high - low)) * (height - pad.t - pad.b);
    const hull = lowerHull([
      { x: 0, y: 0 },
      { x: 1, y: 0 },
      ...compounds
        .filter((c) => c.energy_above_hull <= STABLE)
        .map((c) => ({ x: c.fractions[1], y: c.formation_energy })),
    ]);
    return (
      <figure className="phase-figure">
        <svg
          viewBox={`0 0 ${width} ${height}`}
          role="img"
          aria-labelledby={`${id}-t`}
        >
          <title id={`${id}-t`}>
            Formation energy of {total} known {elements.join("–")} phases by
            composition. The line joins the stable ones.
          </title>
          {ticksFor([low, high], false, 4).map((t) => (
            <g key={t.at}>
              <path
                className="map-grid"
                d={`M${pad.l} ${y(t.at)}H${width - pad.r}`}
              />
              <text x={pad.l - 7} y={y(t.at) + 4} textAnchor="end">
                {t.text}
              </text>
            </g>
          ))}
          <path
            className="hull-line"
            d={"M" + hull.map((p) => `${x(p.x)} ${y(p.y)}`).join("L")}
          />
          {shown.map((p) => (
            <circle
              key={p.formula + p.mpid}
              className={kind(p)}
              cx={x(p.fractions[1])}
              cy={y(p.formation_energy)}
              r={p.query ? 7 : 4.5}
              {...events(p)}
            />
          ))}
          <text x={pad.l} y={height - 20}>
            {elements[0]}
          </text>
          <text x={width - pad.r} y={height - 20} textAnchor="end">
            {elements[1]}
          </text>
          <text
            className="map-title"
            x={x(0.5)}
            y={height - 6}
            textAnchor="middle"
          >
            Share of {elements[1]} atoms
          </text>
          <text
            className="map-title"
            transform={`translate(11 ${height / 2 - 10}) rotate(-90)`}
            textAnchor="middle"
          >
            eV/atom
          </text>
        </svg>
        <figcaption>
          {readout}
          {key}
        </figcaption>
      </figure>
    );
  }
  if (elements.length === 3) {
    const side = 330,
      top = 28,
      left = 34,
      h = (side * Math.sqrt(3)) / 2;
    const at = (f: number[]) => [
      left + side * (f[1] + f[2] / 2),
      top + h * (1 - f[2]),
    ];
    const corners = [
      [1, 0, 0],
      [0, 1, 0],
      [0, 0, 1],
    ].map(at);
    return (
      <figure className="phase-figure">
        <svg
          viewBox={`0 0 ${side + left * 2} ${h + top + 30}`}
          role="img"
          aria-labelledby={`${id}-t`}
        >
          <title id={`${id}-t`}>
            {total} known {elements.join("–")} phases placed by composition.
          </title>
          {[0.2, 0.4, 0.6, 0.8].flatMap((v) =>
            [
              [at([v, 1 - v, 0]), at([v, 0, 1 - v])],
              [at([1 - v, v, 0]), at([0, v, 1 - v])],
              [at([1 - v, 0, v]), at([0, 1 - v, v])],
            ].map(([a, b], i) => (
              <path key={`${v}-${i}`} className="map-grid" d={`M${a}L${b}`} />
            )),
          )}
          <path className="hull-line" d={`M${corners.join("L")}Z`} />
          {points.map((p) => {
            const [cx, cy] = at(p.fractions);
            return (
              <circle
                key={p.formula + p.mpid}
                className={kind(p)}
                cx={cx}
                cy={cy}
                r={p.query ? 7 : 4.5}
                {...events(p)}
              />
            );
          })}
          <text
            x={corners[0][0] - 6}
            y={corners[0][1] + 19}
            textAnchor="middle"
          >
            {elements[0]}
          </text>
          <text
            x={corners[1][0] + 6}
            y={corners[1][1] + 19}
            textAnchor="middle"
          >
            {elements[1]}
          </text>
          <text x={corners[2][0]} y={corners[2][1] - 10} textAnchor="middle">
            {elements[2]}
          </text>
        </svg>
        <figcaption>
          {readout}
          {key}
        </figcaption>
      </figure>
    );
  }
  const listed = compounds
    .filter((c) => c.fractions.filter(Boolean).length > 1 && c.formula !== own)
    .slice(0, 14);
  if (!listed.length)
    return (
      <p className="d-note">
        No other compounds of these elements are in the calculated data.
      </p>
    );
  return (
    <ul className="phase-list">
      {listed.map((c) => (
        <li key={c.formula + c.mpid}>
          <button type="button" onClick={() => onInvestigate?.(c.formula)}>
            <Formula value={c.formula} />
          </button>
          <span>
            {c.energy_above_hull <= STABLE
              ? "stable"
              : `${Math.round(c.energy_above_hull * 1000)} meV above`}
          </span>
        </li>
      ))}
    </ul>
  );
}
