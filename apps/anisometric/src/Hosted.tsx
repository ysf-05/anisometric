import { useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { properties, type PropertyId } from "./brand";
import { useTheme } from "./theme";
import Backdrop from "./components/Backdrop";
import "./styles.css";
import "./hosted.css";

type Result = {
  formula: string;
  estimate: number;
  units: string;
  model_version: string;
  nominal_90_interval?: [number, number];
};
const models = {
  experimental_bandgap_eV: "bandgap-m10c-e1a-v2",
  critical_temperature_K: "tc-m10c-lgbm-d3-v2",
};
const explain = (code: number) =>
  code === 429
    ? "The service is busy. Please retry in a minute."
    : code === 400 || code === 422
      ? "The model could not read this composition. Check the element symbols and ratios."
      : "The model is unavailable. Please retry later or explore the research.";
function Hosted() {
  const [theme, setTheme] = useTheme();
  const [property, setProperty] = useState<PropertyId>(properties[0].id);
  const choice = properties.find((x) => x.id === property)!;
  const tc = property === properties[1].id;
  const [formula, edit] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, tell] = useState("");
  const [motion, animate] = useState(true);
  const [history, save] = useState<Result[]>([]);
  const field = useRef<HTMLInputElement>(null);
  const results = history.filter((x) => x.model_version === models[property]);
  const fmt = (v: number) => v.toFixed(tc ? 2 : 3);
  async function predict() {
    const clean = formula.trim();
    if (busy) return;
    if (
      clean.length > 64 ||
      !/^([A-Z][a-z]?(?:[0-9]{1,3}(?:\.[0-9]{1,6})?)?){1,16}$/.test(clean)
    ) {
      tell(
        "Use element symbols and amounts, for example Al2O3. Expand brackets first.",
      );
      field.current?.focus();
      return;
    }
    if (results.length === 4 && !results.some((r) => r.formula === clean)) {
      tell("Remove a comparison to make room for another material.");
      return;
    }
    setBusy(true);
    tell("Calculating the estimate…");
    const timer = setTimeout(
      () =>
        tell("Starting the model. The first request can take a little longer."),
      3000,
    );
    try {
      const response = await fetch("/api/estimate", {
        method: "POST",
        cache: "no-store",
        credentials: "omit",
        redirect: "error",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ property_id: property, formula: clean }),
        signal: AbortSignal.timeout(46000),
      });
      if (!response.ok) {
        tell(explain(response.status));
        return;
      }
      const data = await response.json();
      const bounds = data.nominal_90_interval;
      if (
        data.property_id !== property ||
        data.model_version !== models[property] ||
        data.units !== choice.units ||
        !Number.isFinite(data.estimate) ||
        data.estimate < 0 ||
        data.conditional_on_superconductivity !== tc ||
        (tc
          ? bounds !== undefined
          : !Array.isArray(bounds) ||
            bounds.length !== 2 ||
            !bounds.every(Number.isFinite) ||
            bounds[0] < 0 ||
            bounds[0] > data.estimate ||
            bounds[1] < data.estimate)
      )
        throw Error();
      save((old) => [
        { ...data, formula: clean },
        ...old.filter(
          (r) => r.formula !== clean || r.model_version !== data.model_version,
        ),
      ]);
      tell(clean + " · " + fmt(data.estimate) + " " + choice.units);
    } catch {
      tell(explain(503));
    } finally {
      clearTimeout(timer);
      setBusy(false);
    }
  }
  const max = Math.max(
    0.01,
    ...results.map((r) => r.nominal_90_interval?.[1] ?? r.estimate),
  );
  return (
    <div className="public-lab">
      <header>
        <a href="/" className="mark">
          anisometric.
        </a>
        <nav aria-label="Main">
          <a href="/research/">Research ↗</a>
          <button
            onClick={() => setTheme(theme === "light" ? "dark" : "light")}
          >
            {theme === "light" ? "Dark" : "Light"} mode
          </button>
        </nav>
      </header>
      <main>
        <Backdrop landing motion={motion && !busy} />
        <div className="instrument">
          <h1>anisometric.</h1>
          <p>Predict material properties from a chemical formula.</p>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              void predict();
            }}
          >
            <div className="instrument-row">
              <select
                aria-label="Property"
                value={property}
                disabled={busy}
                onChange={(e) => {
                  setProperty(e.target.value as PropertyId);
                  tell("");
                  edit("");
                }}
              >
                {properties.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.short} ({p.units})
                  </option>
                ))}
              </select>
              <input
                aria-label="Chemical formula"
                ref={field}
                autoComplete="off"
                spellCheck={false}
                autoCapitalize="off"
                maxLength={64}
                disabled={busy}
                value={formula}
                placeholder={tc ? "e.g. MgB2" : "e.g. ZnO"}
                onChange={(e) => {
                  edit(e.target.value);
                  tell("");
                }}
              />
              <button className="submit" disabled={busy}>
                {busy ? "Calculating…" : "Predict →"}
              </button>
            </div>
            <div className="examples">
              Try{" "}
              {choice.examples.map((f) => (
                <button
                  key={f}
                  type="button"
                  disabled={busy}
                  onClick={() => {
                    edit(f);
                    tell("");
                    field.current?.focus();
                  }}
                >
                  {f}
                </button>
              ))}
            </div>
            <p className="scope-note">
              {tc
                ? "For known superconductors only. This cannot detect superconductivity."
                : "Composition only. Crystal phase and processing can change the band gap."}
            </p>
            <p className="scope-note">
              Formulas go to Cloudflare and Modal for calculation. Use
              non-confidential inputs.
            </p>
          </form>
          <div role="status" className="answer">
            {message}
          </div>
          {results.length > 0 && (
            <section className="readings">
              <h2>{results.length > 1 ? "Compare materials" : choice.label}</h2>
              <p>
                {results.length} of 4 ·{" "}
                {tc
                  ? "Estimated critical temperature"
                  : "Estimate and nominal 90% interval"}{" "}
                · {choice.units}
              </p>
              {results.map((r) => (
                <div key={r.formula} className="reading">
                  <strong>{r.formula}</strong>
                  <span className="rule" aria-hidden="true">
                    {r.nominal_90_interval && (
                      <i
                        style={{
                          left: (100 * r.nominal_90_interval[0]) / max + "%",
                          right:
                            100 - (100 * r.nominal_90_interval[1]) / max + "%",
                        }}
                      />
                    )}
                    <b style={{ left: (100 * r.estimate) / max + "%" }} />
                  </span>
                  <span>
                    {fmt(r.estimate)} {r.units}
                    {r.nominal_90_interval && (
                      <small>
                        {r.nominal_90_interval.map(fmt).join(" – ")} {r.units}
                      </small>
                    )}
                  </span>
                  <button
                    disabled={busy}
                    aria-label={"Remove " + r.formula}
                    onClick={() => {
                      save(history.filter((item) => item !== r));
                      tell("");
                    }}
                  >
                    ×
                  </button>
                </div>
              ))}
              <p>
                Common scale from 0 to {fmt(max)} {choice.units}.{" "}
                {tc
                  ? "No calibrated interval is available."
                  : "For measured gaps above 3 eV, internal coverage was 75.5%."}
              </p>
              <small>
                {models[property]} · Comparisons clear when you leave.
              </small>
            </section>
          )}
          <a className="study" href="/research/">
            Explore the research <span aria-hidden="true">↗</span>
          </a>
        </div>
      </main>
      <footer>
        <button onClick={() => animate(!motion)}>
          {motion ? "Pause" : "Resume"} motion
        </button>
        <a href="https://github.com/ysf-05/anisometric">GitHub ↗</a>
      </footer>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<Hosted />);
