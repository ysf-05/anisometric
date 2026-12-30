/** What tens of thousands of calculations can teach a model about a few thousand measurements. */
import { useState } from "react";
import {
  curve,
  enthalpyDelta,
  enthalpyPoint,
  errorAt,
  gapDelta,
  gapPoint,
  pick,
  sizeFor,
  study,
} from "../../data/atlasStudy";
import {
  DotRangeChart,
  Segmented,
  linear,
  ticks,
  usePlotWidth,
} from "./charts";
import "./transfer.css";

const pct = (v: number) => `${Math.round(Math.abs(v) * 100)}%`;
const signed = (v: number, d = 3) =>
  (v < 0 ? "−" : "+") + Math.abs(v).toFixed(d);

/* ----------------------------------------------------------------- summary */
export function StudySummary() {
  const served = study.served_arm;
  const gap = gapPoint(served),
    before = gapPoint("version2");
  const heat = enthalpyDelta("taught", "measurements");
  const hull = pick("stability_metrics", {
    target: "within 50 meV",
    method: "energy against competing phases",
  });
  const alone = enthalpyPoint("measurements"),
    taught = enthalpyPoint("taught");
  const cards: [string, string, React.ReactNode, string][] = [
    [
      "Band gap",
      `0.460 → ${before.mae.toFixed(3)} → ${gap.mae.toFixed(3)} eV`,
      <>
        Average error on families of elements the model never saw, over three
        generations. The latest also learns from calculations, and looks one up
        when it exists.
      </>,
      "rx-transfer",
    ],
    [
      "Heat of formation",
      `${pct(heat.relative)} less error`,
      <>
        Learning from {study.compositions.toLocaleString("en")} calculated
        compounds first cut the average miss from {alone.mae.toFixed(3)} to{" "}
        {taught.mae.toFixed(3)} eV per atom.
      </>,
      "rx-transfer",
    ],
    [
      "Stability",
      `${pct(hull.precision)} right when it says yes`,
      <>
        Useful for deciding what to try first. {pct(hull.share_true)} of the
        database is stable anyway, so this is a modest gain and not proof.
      </>,
      "rx-stability",
    ],
    [
      "Superconductors",
      "12.09 → 10.76 K",
      <>
        Better than the reference, but no better than simply counting atoms.
        High temperatures are still underestimated.
      </>,
      "rx-properties",
    ],
  ];
  return (
    <section className="rx-summary" aria-labelledby="rx-summary-title">
      <header>
        <h2 id="rx-summary-title">The findings in one minute</h2>
        <p>
          Every test hides whole families of elements. If the model is asked
          about gallium arsenide, it has never been shown any compound of
          gallium and arsenic.
        </p>
      </header>
      <ul>
        {cards.map(([label, value, text, target]) => (
          <li key={label}>
            <a href={`#${target}`}>
              <span className="eyebrow">{label}</span>
              <b>{value}</b>
              <p>{text}</p>
              <span className="more">See the evidence →</span>
            </a>
          </li>
        ))}
      </ul>
    </section>
  );
}

/* ---------------------------------------------------------- learning curve */
function LearningCurve() {
  const alone = curve("measurements"),
    taught = curve("taught"),
    calculated = enthalpyPoint("calculated").mae;
  const smallest = alone[0].n,
    largest = alone.at(-1)!.n;
  const [n, setN] = useState(400);
  const { plot, width } = usePlotWidth(820);
  const narrow = width < 520;
  const height = narrow ? 280 : 330,
    pad = { l: 46, r: narrow ? 22 : 150, t: 26, b: 46 };
  const x = (v: number) =>
    linear(
      [Math.log(smallest), Math.log(largest)],
      [pad.l, width - pad.r],
    )(Math.log(v));
  const y = linear([0, 0.36], [height - pad.b, pad.t]);
  const line = (p: { n: number; mae: number }[]) =>
    "M" + p.map((d) => `${x(d.n)} ${y(d.mae)}`).join("L");
  const a = errorAt(alone, n),
    b = errorAt(taught, n);
  const same = sizeFor(alone, b);
  return (
    <figure className="rchart transfer-curve">
      <figcaption>
        <b>How many measurements do you need?</b> Error in formation enthalpy
        against the number of measured compounds used for training.
      </figcaption>
      <label className="curve-slider">
        <span>
          If you had <b>{n.toLocaleString("en")}</b> measurements
        </span>
        <input
          type="range"
          min={Math.log(smallest)}
          max={Math.log(largest)}
          step="0.01"
          value={Math.log(n)}
          aria-valuetext={`${n} measurements`}
          onChange={(e) => {
            const v = Math.exp(Number(e.target.value));
            setN(
              Math.max(
                smallest,
                Math.min(
                  largest,
                  v > 200 ? Math.round(v / 10) * 10 : Math.round(v),
                ),
              ),
            );
          }}
        />
      </label>
      <svg
        ref={plot}
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label={`Mean error by training size. Measurements only: ${alone.map((d) => `${d.n}, ${d.mae.toFixed(3)}`).join("; ")}. Taught by calculations: ${taught.map((d) => `${d.n}, ${d.mae.toFixed(3)}`).join("; ")}. Calculation-trained estimate with no measurements: ${calculated.toFixed(3)}.`}
      >
        {ticks([0, 0.36], 4).map((t) => (
          <g key={t} className="rchart-grid">
            <path d={`M${pad.l} ${y(t)}H${width - pad.r}`} />
            <text x={pad.l - 8} y={y(t) + 4} textAnchor="end">
              {t.toFixed(1)}
            </text>
          </g>
        ))}
        {[50, 100, 200, 400, 800, largest].map((t) => (
          <text
            key={t}
            className="curve-tick"
            x={x(t)}
            y={height - pad.b + 20}
            textAnchor="middle"
          >
            {t.toLocaleString("en")}
          </text>
        ))}
        <text className="curve-tick" x={4} y={12}>
          eV per atom
        </text>
        <text
          className="curve-tick"
          x={(pad.l + width - pad.r) / 2}
          y={height - 6}
          textAnchor="middle"
        >
          Measured compounds used for training
        </text>
        <path
          className="curve-none"
          d={`M${pad.l} ${y(calculated)}H${width - pad.r}`}
        />
        <path className="curve-alone" d={line(alone)} />
        <path className="curve-taught" d={line(taught)} />
        {alone.map((d) => (
          <circle
            key={d.n}
            className="dot-alone"
            cx={x(d.n)}
            cy={y(d.mae)}
            r="4"
          />
        ))}
        {taught.map((d) => (
          <circle
            key={d.n}
            className="dot-taught"
            cx={x(d.n)}
            cy={y(d.mae)}
            r="4"
          />
        ))}
        <path className="curve-now" d={`M${x(n)} ${pad.t}V${height - pad.b}`} />
        <circle className="now-alone" cx={x(n)} cy={y(a)} r="6.5" />
        <circle className="now-taught" cx={x(n)} cy={y(b)} r="6.5" />
        {!narrow && (
          <>
            <text
              className="curve-label"
              x={width - pad.r + 10}
              y={y(calculated) + 1}
            >
              No measurements
            </text>
            <text
              className="curve-label"
              x={width - pad.r + 10}
              y={y(alone.at(-1)!.mae) + 8}
            >
              Measurements only
            </text>
            <text
              className="curve-label taught"
              x={width - pad.r + 10}
              y={y(taught.at(-1)!.mae) + 14}
            >
              Taught first
            </text>
          </>
        )}
      </svg>
      <ul className="curve-key">
        <li className="alone">Measurements only</li>
        <li className="taught">Taught by calculations first</li>
        <li className="none">Calculations only, no measurements</li>
      </ul>
      <p className="curve-finding" aria-live="polite">
        Measurements alone would miss by {a.toFixed(3)} eV per atom. Taught
        first: <b>{b.toFixed(3)}</b>.{" "}
        {same
          ? `Matching that from measurements alone would take about ${same.toLocaleString("en")} of them, ${(same / n).toFixed(1)} times as many.`
          : `Measurements alone never got that low, even with all ${largest.toLocaleString("en")}.`}
      </p>
    </figure>
  );
}

/* ---------------------------------------------------------------- band gap */
const groups: [string, string][] = [
  ["all", "All"],
  ["reported_positive", "Not metals"],
  ["reported_above_3_eV", "Gap above 3 eV"],
  ["oxides", "Oxides"],
  ["no_calculation_on_record", "No calculation exists"],
];
function GapComparison() {
  const [group, setGroup] = useState("all");
  const served = study.served_arm;
  const arms: [string, string, string][] = [
    ["version2", "Measurements only", "The previous model"],
    ["taught", "Taught by calculations", "No lookup"],
    [
      "looked_up",
      "Taught, plus a lookup",
      "Uses the compound’s own calculation",
    ],
    [served, "Plus familiar materials", "The model on this site"],
  ];
  const rows = arms.map(([arm, label, note]) => ({
    key: arm,
    label,
    note,
    value: gapPoint(arm, group).mae,
    emphasis: (arm === served
      ? "current"
      : arm === "version2"
        ? "reference"
        : "other") as "current" | "reference" | "other",
  }));
  const d = gapDelta("taught", "version2", group);
  const clear = d.upper < 0;
  const top = Math.max(...rows.map((r) => r.value));
  return (
    <div>
      <Segmented
        label="Which materials"
        value={group}
        options={groups}
        onChange={setGroup}
      />
      <DotRangeChart
        rows={rows}
        domain={[0, Math.ceil(top * 5 + 0.2) / 5]}
        reference={rows[0].value}
        units="eV"
        caption={`Average band-gap error in eV on ${gapPoint("taught", group).compositions.toLocaleString("en")} compositions. Lower is better. The dashed line marks the previous model.`}
      />
      <p className="curve-finding">
        Teaching changed the error by <b>{signed(d.delta)} eV</b> (95% interval{" "}
        {signed(d.lower)} to {signed(d.upper)}).{" "}
        {clear
          ? "The whole interval is below zero, so this is a clear improvement."
          : "The interval includes zero, so no clear change can be claimed for this group."}{" "}
        Looking up the compound’s own calculation, where one exists, changed it
        by a further {signed(gapDelta("looked_up", "taught", group).delta)} eV.
        Adding measurements of familiar materials changed it by another{" "}
        {signed(gapDelta(served, "looked_up", group).delta)} eV.
      </p>
    </div>
  );
}

function RejectedResult() {
  const leaked = pick("first_run_band_gap_points", {
      arm: "looked_up",
      population: "all",
    }),
    off = pick("first_run_band_gap_paired", {
      arm: "looked_up",
      against: "taught",
      population: "no_calculation_on_record",
    }),
    honest = gapPoint("looked_up"),
    check = (population: string) =>
      pick("without_metals_paired", {
        arm: "looked_up",
        against: "taught",
        population,
      });
  const on = check("calculation_on_record"),
    none = check("no_calculation_on_record");
  return (
    <aside className="rejected" aria-labelledby="rejected-title">
      <p className="eyebrow">A RESULT WE THREW AWAY</p>
      <h3 id="rejected-title">The best number was too good.</h3>
      <p>
        One version of the model reached {leaked.mae.toFixed(3)} eV. It could
        look up a calculated value and could see when none existed. Yet it also
        got {pct(off.relative)} better on materials with <em>no</em>{" "}
        calculation, where it had learned nothing new.
      </p>
      <p>
        The cause was in the data. All 2,450 measurements of a zero gap belong
        to compounds in the calculated database, and none of the 1,351 outside
        it are zero. “Not in the database” was a hidden hint that meant “not a
        metal”. The model had learned how the dataset was put together, not
        chemistry.
      </p>
      <p>
        So we rejected it and rebuilt the lookup: a missing calculation is now
        filled with an estimate, so its absence can’t be seen. Then we removed
        every metal and ran the test again, leaving nothing to give away. The
        lookup still cut error by {pct(on.relative)} where a calculation exists,
        and changed almost nothing ({none.relative < 0 ? "−" : "+"}
        {(Math.abs(none.relative) * 100).toFixed(1)}%) where none does. The
        honest number is <b>{honest.mae.toFixed(3)} eV</b>, and the model on
        this site is built on that version.
      </p>
    </aside>
  );
}

/** Amendment 5: the best-known semiconductors were missing from the training data. */
function FamiliarMaterials() {
  const at = (arm: string, population = "all") =>
    pick("familiar_points", { arm, population });
  const before = at("looked_up"),
    after = at("refined");
  const d = pick("familiar_paired", {
    population: "all",
    arm: "refined",
    against: "looked_up",
  });
  const wide = "measured_above_3_eV";
  const covered = (arm: string) =>
    pick("band_gap_intervals", { arm, population: "reported_above_3_eV" });
  return (
    <>
      <h3 className="rx-subhead">The materials everyone knows</h3>
      <p className="rx-subtext">
        The training data had a strange hole. It left out every compound whose
        published gaps differ by more than 0.1 eV, and the most studied
        compounds are the ones with the most published values. So zinc oxide,
        gallium arsenide, gallium nitride and silicon were all missing.
      </p>
      <p className="rx-subtext">
        We added them from a published benchmark that names the source of every
        measurement. It also corrected some wrong labels: aluminium arsenide had
        been recorded as a metal. On {before.compositions} familiar materials,
        each tested with its whole family of elements hidden, the average error
        fell from {before.mae.toFixed(3)} to <b>{after.mae.toFixed(3)} eV</b>{" "}
        (change {signed(d.delta)}, 95% interval {signed(d.lower)} to{" "}
        {signed(d.upper)}).
      </p>
      <p className="rx-subtext">
        Wide gaps are still the hardest. Above 3 eV the error on these materials
        fell from {at("looked_up", wide).mae.toFixed(2)} to{" "}
        {at("refined", wide).mae.toFixed(2)} eV, which is still large. The 90%
        ranges now hold the reported value{" "}
        {pct(covered(study.served_arm).coverage)} of the time up there, against{" "}
        {pct(covered("looked_up").coverage)} before, mostly because they are
        wider. Where a measurement exists, the site shows it first, so the model
        only has to answer for the rest.
      </p>
      <p className="d-note">
        Measurements: Großmann, Thieme and Grunert (2025), after Borlido and
        others (2019). Four versions competed on these materials and we kept the
        best one, so {after.mae.toFixed(3)} eV is slightly optimistic.
      </p>
    </>
  );
}

function Sources({ names }: { names: string[] }) {
  return (
    <details className="evidence-files">
      <summary>Source files and checksums</summary>
      <dl className="d-facts">
        {names.map((n) => (
          <div key={n}>
            <dt>{n}</dt>
            <dd>
              <code>{study.sources[n]}</code>
            </dd>
          </div>
        ))}
      </dl>
    </details>
  );
}

export function TransferChapter() {
  const p = study.decision.band_gap.primary;
  const first = pick("first_run_band_gap_paired", {
    arm: "taught",
    against: "version2",
    population: "all",
  });
  const on = enthalpyDelta("taught", "database", "calculation_on_record");
  return (
    <>
      <LearningCurve />
      <p className="rx-subtext">
        Where both exist, the taught model was {pct(on.relative)} closer to the
        laboratory value than the quantum calculation itself (
        {enthalpyPoint("taught", "calculation_on_record").mae.toFixed(3)}{" "}
        against{" "}
        {enthalpyPoint("database", "calculation_on_record").mae.toFixed(3)} eV
        per atom). It has learned to correct some of the calculation’s errors.
      </p>
      <h3 className="rx-subhead">The same idea for band gaps</h3>
      <GapComparison />
      <RejectedResult />
      <FamiliarMaterials />
      <details className="rx-method">
        <summary>How was this measured?</summary>
        <ul className="d-list checks">
          <li>
            <b>Written down first.</b> The question, the tests and the rules for
            replacing the old model were committed before any result was
            computed. The registered test gave {signed(first.delta)} eV (95%
            interval {signed(first.lower)} to {signed(first.upper)}) and passed
            all three rules.
          </li>
          <li>
            <b>Same tests as before.</b> The 15 splits, the settings and the
            1,674 compositions are those of the previous study. A second run
            with smaller, more accurate calculation models improved{" "}
            {p.splits_improved} of {p.splits} splits.
          </li>
          <li>
            <b>Families stay hidden.</b> Each calculated estimate comes from a
            model that never saw the material’s combination of elements.
          </li>
        </ul>
        <p className="d-note">
          These compositions have been examined before, so this is internal
          evidence. Some calculated energies include corrections fitted to
          measured enthalpies, which may flatter the enthalpy result a little.
          If zero gaps in the dataset were taken from calculations, the overall
          band-gap gain is flattered too. “Not metals” is the stricter view, and
          the registered claim is the smaller one: taught against the previous
          model, without any lookup.
        </p>
        <Sources
          names={[
            "band_gap_points.csv",
            "band_gap_paired.csv",
            "without_metals_paired.csv",
            "familiar_points.csv",
            "familiar_paired.csv",
            "refined_paired.csv",
            "interval_choice.csv",
            "enthalpy_points.csv",
            "enthalpy_paired.csv",
            "enthalpy_learning_curve.csv",
          ]}
        />
      </details>
    </>
  );
}

/* --------------------------------------------------------------- stability */
/** The registered superconductor test, which found nothing. */
export function SuperconductorTransfer() {
  const d = pick("critical_temperature_paired", {
    population: "all",
  });
  const n = pick("critical_temperature_points", {
    population: "all",
    arm: "taught",
  });
  return (
    <p className="rx-subtext">
      <b>Calculations did not help here.</b> The lesson that improved band gaps
      changed the average error by {signed(d.delta, 2)} K (95% interval{" "}
      {signed(d.lower, 2)} to {signed(d.upper, 2)}) over{" "}
      {n.compositions.toLocaleString("en")} compositions, so the model stays as
      it was. We expected this. Most of these materials are doped, so their
      exact formulas were never calculated, and none of the four calculated
      properties describes how electrons pair.
    </p>
  );
}
function Calibration() {
  const rows = study.tables.stability_calibration as unknown as {
    predicted_from: number | null;
    predicted_to: number | null;
    compositions: number;
    share_on_hull: number;
    share_within_50_meV: number;
  }[];
  const label = (r: (typeof rows)[number]) => {
    const f = (v: number) => String(Math.round(v * 1000)).replace("-", "−");
    if (r.predicted_from === null) return `below ${f(r.predicted_to!)}`;
    if (r.predicted_to === null) return `above ${f(r.predicted_from)}`;
    return `${f(r.predicted_from)} to ${f(r.predicted_to)}`;
  };
  return (
    <figure className="calibration">
      <figcaption>
        <b>When the model gives a number, how often is the compound stable?</b>{" "}
        Predicted energy against competing phases, in meV per atom. Each bar is
        the share that calculation finds stable or within 50 meV of it.
      </figcaption>
      <table>
        <thead className="sr-only">
          <tr>
            <th>Predicted energy</th>
            <th>Stable or nearly stable</th>
            <th>Compounds</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={label(r)}>
              <th scope="row">{label(r)}</th>
              <td>
                <span
                  className="bar"
                  style={{ width: `${r.share_within_50_meV * 100}%` }}
                />
                <b>{Math.round(r.share_within_50_meV * 100)}%</b>
              </td>
              <td>{r.compositions.toLocaleString("en")}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </figure>
  );
}

const names: Record<string, [string, string]> = {
  e_form: ["Formation energy", "eV per atom"],
  pbe_gap: ["Calculated band gap", "eV"],
  log_bulk_modulus: ["Bulk modulus", "typical error"],
  log_shear_modulus: ["Shear modulus", "typical error"],
};
function PropertyTable() {
  const best = (property: string) => {
    const rows = study.tables.calculated_point_metrics.filter(
      (r) => r.property === property,
    ) as unknown as {
      model: string;
      mae: number;
      r2: number;
      compositions: number;
      median_relative_error: number | null;
    }[];
    const get = (m: string) => rows.find((r) => r.model === m);
    const served = property.startsWith("log_") ? get("lgbm")! : get("net")!;
    return { served, guess: get("median")!, nearest: get("nearest")! };
  };
  return (
    <div className="table-scroll">
      <table className="property-table">
        <caption>
          Accuracy of the new calculated properties on unseen families of
          elements
        </caption>
        <thead>
          <tr>
            <th scope="col">Property</th>
            <th scope="col">Average error</th>
            <th scope="col">Copying the nearest compound</th>
            <th scope="col">Guessing the middle</th>
            <th scope="col">
              R<sup>2</sup>
            </th>
            <th scope="col">Compounds</th>
          </tr>
        </thead>
        <tbody>
          {Object.entries(names).map(([key, [title, unit]]) => {
            const { served, guess, nearest } = best(key);
            const show = (r: typeof served) =>
              key.startsWith("log_")
                ? `${Math.round((r.median_relative_error ?? 0) * 100)}%`
                : r.mae.toFixed(2);
            return (
              <tr key={key}>
                <th scope="row">
                  {title}
                  <small>{unit}</small>
                </th>
                <td>
                  <b>{show(served)}</b>
                </td>
                <td>{show(nearest)}</td>
                <td>{show(guess)}</td>
                <td>{served.r2.toFixed(2)}</td>
                <td>{served.compositions.toLocaleString("en")}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
export function StabilityChapter() {
  const near = pick("stability_metrics", {
      target: "within 50 meV",
      method: "energy against competing phases",
    }),
    naive = pick("stability_metrics", {
      target: "within 50 meV",
      method: "formation energy alone",
    });
  return (
    <>
      <Calibration />
      <p className="curve-finding">
        Shown one stable and one unstable compound, the model ranks them the
        right way round <b>{pct(near.ranking_quality)}</b> of the time. Ranking
        by formation energy alone manages {pct(naive.ranking_quality)}, and a
        coin toss 50%.
      </p>
      <p className="rx-subtext">
        This is a hard problem. Stability hangs on small differences between
        large energies, and{" "}
        <a
          href="https://doi.org/10.1038/s41524-020-00362-y"
          target="_blank"
          rel="noreferrer"
        >
          a 2020 study
        </a>{" "}
        found that formula-only models do poorly at it. So the site shows the
        calculated answer whenever there is one, never calls an estimate
        “stable”, and names the phases a compound would split into.
      </p>
      <h3 className="rx-subhead">How good are the other new properties?</h3>
      <PropertyTable />
      <details className="rx-method">
        <summary>How was this measured?</summary>
        <ul className="d-list checks">
          <li>
            <b>{study.compositions.toLocaleString("en")} compositions</b> from
            the Materials Project, in{" "}
            {study.chemical_systems.toLocaleString("en")} families of elements.
            Each family was predicted by a model that had never seen it.
          </li>
          <li>
            <b>Stability is worked out, not learned.</b> The predicted energy is
            compared with the cheapest mixture of known phases, found by linear
            programming. The method reproduces the database’s own values to
            within 5 meV per atom for 99% of compounds.
          </li>
          <li>
            <b>The database is not a fair sample.</b> {pct(near.share_true)} of
            its compounds are stable or nearly so. For a formula made up at
            random the share is far lower, so read these percentages as a
            ranking and not as a probability of success.
          </li>
        </ul>
        <Sources
          names={[
            "stability_metrics.csv",
            "stability_calibration.csv",
            "calculated_point_metrics.csv",
          ]}
        />
      </details>
    </>
  );
}
