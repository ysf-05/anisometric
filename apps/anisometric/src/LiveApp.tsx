import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import { brand, properties } from "./brand";
import type { Accent, PropertyId, Theme, View } from "./brand";
import { Button, Empty, Formula, Icon, Mark } from "./components/ui";
import Backdrop from "./components/Backdrop";
import Research from "./components/Research";
import LiveAnalysis from "./components/LiveAnalysis";
import LiveDiscovery, { createLiveSession } from "./components/LiveDiscovery";
import {
  live,
  RequestGate,
  failureText,
  outputs,
  materialKey,
  downloadCsv,
} from "./data/live";
import type {
  PredictionResponse,
  PredictionRow,
  RegistryResponse,
  SavedMaterial,
} from "./data/live";

const views: View[] = [
  "home",
  "analysis",
  "discover",
  "explore",
  "research",
  "planner",
];
function initialView(): View {
  const hash = location.hash.slice(1) as View;
  return views.includes(hash) ? hash : "home";
}
function initialTheme(): Theme {
  const value = localStorage.getItem("anisometric.theme");
  return value === "dark" || value === "light"
    ? value
    : window.matchMedia("(prefers-color-scheme: dark)").matches
      ? "dark"
      : "light";
}
export default function LiveApp() {
  const [view, setView] = useState<View>(initialView),
    [theme, setTheme] = useState<Theme>(initialTheme),
    [accent, setAccent] = useState<Accent>("blue"),
    [design, setDesign] = useState(false);
  const [motion, setMotion] = useState(true),
    [searchFocused, setSearchFocused] = useState(false);
  const wordmark = brand.wordmark + ".";
  const [formula, setFormula] = useState(""),
    [property, setProperty] = useState<PropertyId>("experimental_bandgap_eV"),
    [error, setError] = useState(""),
    [response, setResponse] = useState<PredictionResponse | null>(null),
    [loading, setLoading] = useState(false);
  const [registry, setRegistry] = useState<RegistryResponse | null>(null),
    [registryError, setRegistryError] = useState(""),
    [registryAttempt, setRegistryAttempt] = useState(0);
  const [shortlist, setShortlist] = useState<Record<string, SavedMaterial>>({}),
    [announcement, setAnnouncement] = useState(""),
    [exportError, setExportError] = useState("");
  const search = useRef<HTMLInputElement>(null),
    heading = useRef<HTMLElement>(null),
    gate = useRef(new RequestGate()),
    exportGate = useRef(new RequestGate());
  const [discoverySession, setDiscoverySession] = useState(createLiveSession);
  const [analysisIndex, setAnalysisIndex] = useState(0);
  const activeRow = response?.results.find(
    (row) => row.row_index === analysisIndex,
  );
  const exploreResponse = discoverySession.response ?? response;
  const exploreRow = discoverySession.response
    ? discoverySession.response.results.find(
        (row) => !row.error && row.canonical_id === discoverySession.selected,
      )
    : activeRow;
  const entry = registry?.properties.find((p) => p.property_id === property);
  useEffect(() => {
    const controller = new AbortController();
    setRegistry(null);
    setRegistryError("");
    live
      .registry(controller.signal)
      .then((value) => {
        if (!controller.signal.aborted) setRegistry(value);
      })
      .catch((error) => {
        if (!controller.signal.aborted) setRegistryError(failureText(error));
      });
    return () => controller.abort();
  }, [registryAttempt]);
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    document.documentElement.dataset.accent = accent;
    localStorage.setItem("anisometric.theme", theme);
  }, [theme, accent]);
  function clearRequest() {
    exportGate.current.invalidate();
    gate.current.invalidate();
    setLoading(false);
    setResponse(null);
    setError("");
  }
  useEffect(() => {
    const change = () => {
      exportGate.current.invalidate();
      gate.current.invalidate();
      setLoading(false);
      setView(initialView());
      setSearchFocused(false);
      setError("");
    };
    window.addEventListener("hashchange", change);
    return () => window.removeEventListener("hashchange", change);
  }, []);
  useEffect(() => {
    setSearchFocused(false);
    document.title = `${brand.name} — ${view === "home" ? brand.subtitle : view}`;
  }, [view]);
  useEffect(
    () => () => {
      gate.current.invalidate();
      exportGate.current.invalidate();
    },
    [],
  );
  function navigate(next: View) {
    if (view === next) return;
    exportGate.current.invalidate();
    gate.current.invalidate();
    setLoading(false);
    setSearchFocused(false);
    location.hash = next;
    setView(next);
    setError("");
    window.scrollTo({ top: 0 });
    requestAnimationFrame(() =>
      heading.current?.focus({ preventScroll: true }),
    );
  }
  function analyse(input: string, prop = property) {
    const spec = registry?.properties.find((p) => p.property_id === prop);
    clearRequest();
    setFormula(input);
    setProperty(prop);
    if (!spec) {
      setError(
        "service_unavailable: Property registry is unavailable. Retry the local connection.",
      );
      return;
    }
    // Navigate before issuing: hash navigation must not invalidate the new work.
    if (view !== "analysis") {
      history.replaceState(
        null,
        "",
        `${location.pathname}${location.search}#analysis`,
      );
      setView("analysis");
      setSearchFocused(false);
    }
    setLoading(true);
    void gate.current.run(
      (signal) =>
        live.predict(
          {
            property_id: prop,
            model_version: spec.model_version,
            candidates: [{ formula: input, user_id: "single" }],
            requested_outputs: outputs(spec),
          },
          signal,
        ),
      (value) => {
        setAnalysisIndex(0);
        setResponse(value);
        setLoading(false);
        setAnnouncement(`Received live local prediction for ${input}.`);
      },
      (error) => {
        setError(failureText(error));
        setLoading(false);
      },
    );
  }
  function submit(event: FormEvent) {
    event.preventDefault();
    analyse(formula);
  }
  function openMaterial(value: PredictionResponse, row: PredictionRow) {
    clearRequest();
    navigate("analysis");
    setFormula(row.original_formula!);
    setProperty(value.property_id as PropertyId);
    setAnalysisIndex(row.row_index);
    setResponse(value);
  }
  function toggleMaterial(response: PredictionResponse, row: PredictionRow) {
    if (row.error || !row.point || !row.canonical_id) return;
    const key = materialKey(response, row);
    exportGate.current.invalidate();
    setExportError("");
    setShortlist((current) => {
      const next = { ...current };
      if (next[key]) delete next[key];
      else next[key] = { row, response };
      return next;
    });
  }
  function exportShortlist(propertyId: string) {
    const materials = Object.values(shortlist).filter(
      (item) => item.response.property_id === propertyId,
    );
    if (!materials.length) return;
    setExportError("");
    setAnnouncement("Preparing local scientific CSV…");
    void exportGate.current.run(
      (signal) =>
        live.exportPredictions(
          {
            property_id: propertyId as PropertyId,
            model_version: materials[0].response.model_version,
            candidates: materials.map(({ row }) => ({
              formula: row.original_formula!,
              user_id: row.user_id,
            })),
          },
          signal,
        ),
      (csv) => {
        downloadCsv(csv, `anisometric_local_${propertyId}_shortlist.csv`);
        setAnnouncement(
          "Exported scientific shortlist with provenance. Local use only.",
        );
      },
      (error) => setExportError(failureText(error)),
    );
  }
  const searchForm = (landing = false) => (
    <form
      className={`search-form ${landing ? "landing-search" : "compact-search"}`}
      onSubmit={submit}
      onFocus={() => setSearchFocused(true)}
      onBlur={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget))
          setSearchFocused(false);
      }}
    >
      <div className="property-field">
        <label htmlFor={landing ? "landing-property" : "workspace-property"}>
          Material property
        </label>
        <select
          id={landing ? "landing-property" : "workspace-property"}
          value={property}
          onChange={(e) => {
            clearRequest();
            setProperty(e.target.value as PropertyId);
            setFormula("");
            setError("");
          }}
        >
          {properties
            .filter(
              (p) =>
                !registry ||
                registry.properties.some((entry) => entry.property_id === p.id),
            )
            .map((p) => (
              <option key={p.id} value={p.id}>
                {p.label} ({p.units})
              </option>
            ))}
        </select>
      </div>
      <div className="formula-field">
        <Icon name="search" />
        <label
          className="sr-only"
          htmlFor={landing ? "landing-formula" : "workspace-formula"}
        >
          Chemical formula
        </label>
        <input
          ref={landing ? search : undefined}
          id={landing ? "landing-formula" : "workspace-formula"}
          value={formula}
          maxLength={2000}
          onChange={(e) => {
            clearRequest();
            setFormula(e.target.value);
            setError("");
          }}
          placeholder="Enter a chemical formula"
          autoComplete="off"
          spellCheck={false}
          aria-describedby={error ? "formula-error" : undefined}
        />
        <button
          type="submit"
          className="search-submit"
          aria-label="Request local material prediction"
          disabled={loading || !entry}
        >
          <Icon name="search" size={19} />
          <span>{landing ? "Investigate" : "Open"}</span>
        </button>
      </div>
    </form>
  );
  return (
    <div className={`app mode-live view-${view}`}>
      <a
        href="#main"
        className="skip-link"
        onClick={(e) => {
          e.preventDefault();
          heading.current?.focus();
        }}
      >
        Skip to content
      </a>
      <div className="sr-only" role="status" aria-live="polite">
        {announcement}
      </div>
      <header className="app-header">
        <button
          className="wordmark"
          aria-label="Anisometric home"
          onClick={() => navigate("home")}
        >
          <Mark />
          <span>{wordmark}</span>
        </button>
        <nav aria-label="Main navigation">
          <button
            className={view === "analysis" ? "active" : ""}
            onClick={() =>
              view === "home" ? search.current?.focus() : navigate("analysis")
            }
          >
            Investigate
          </button>
          <button
            className={view === "discover" ? "active" : ""}
            onClick={() => navigate("discover")}
          >
            Discover
          </button>
          <button
            className={view === "explore" ? "active" : ""}
            onClick={() => navigate("explore")}
          >
            Explore
          </button>
          <button
            className={view === "research" ? "active" : ""}
            onClick={() => navigate("research")}
          >
            Research
          </button>
        </nav>
        <div className="header-actions">
          <button
            className={`icon-button ${view === "planner" ? "active" : ""}`}
            aria-label={`Experimental shortlist, ${Object.keys(shortlist).length} compositions`}
            onClick={() => navigate("planner")}
          >
            <Icon name="list" />
            {Object.keys(shortlist).length > 0 && (
              <span className="count">{Object.keys(shortlist).length}</span>
            )}
          </button>
          <button
            className={`icon-button ${design ? "active" : ""}`}
            aria-label="Personalise"
            aria-controls="personalise-panel"
            aria-expanded={design}
            onClick={() => setDesign(!design)}
          >
            <Icon name="tune" />
          </button>
        </div>
      </header>
      {design && (
        <aside
          className="design-controls"
          id="personalise-panel"
          aria-labelledby="personalise-title"
        >
          <div>
            <h2 id="personalise-title">Personalise</h2>
            <button
              className="icon-button"
              aria-label="Close personalisation"
              onClick={() => setDesign(false)}
            >
              <Icon name="close" size={16} />
            </button>
          </div>
          <p>Choose an appearance and accent colour.</p>
          <fieldset>
            <legend>Appearance</legend>
            <div className="segmented">
              {(["light", "dark"] as const).map((t) => (
                <button
                  key={t}
                  onClick={() => setTheme(t)}
                  aria-label={`${t === "light" ? "Light" : "Dark"} appearance`}
                  aria-pressed={theme === t}
                >
                  <Icon name={t === "light" ? "sun" : "moon"} />
                </button>
              ))}
            </div>
          </fieldset>
          <fieldset>
            <legend>Accent colour</legend>
            <div className="accent-options">
              {(
                [
                  ["blue", "Blue"],
                  ["violet", "Purple"],
                ] as const
              ).map(([value, label]) => (
                <button
                  key={value}
                  data-colour={value}
                  aria-label={`${label.toLowerCase()} accent palette`}
                  aria-pressed={accent === value}
                  onClick={() => setAccent(value)}
                >
                  <i />
                  {label}
                </button>
              ))}
            </div>
          </fieldset>
          <a href="?mode=synthetic#home">Activate synthetic development mode</a>
        </aside>
      )}
      {view !== "home" && (
        <div className="fixture-banner">
          <Icon name="info" size={15} />
          <span>
            {view === "research"
              ? "Verified aggregate evidence · sourced from the completed BandGapAtlas investigation."
              : "Live local scientific mode · composition-only outputs from the frozen Python service. No experimental validation implied."}
          </span>
        </div>
      )}
      {registryError && (
        <div className="fixture-banner" role="alert">
          {registryError}
          <Button onClick={() => setRegistryAttempt((n) => n + 1)}>
            Retry local connection
          </Button>
        </div>
      )}
      {!registry && !registryError && (
        <p className="fixture-banner" role="status">
          Connecting to local scientific registry…
        </p>
      )}
      <main
        id="main"
        ref={heading}
        tabIndex={-1}
        className={view === "home" ? "landing-main" : "workspace"}
        data-motion={motion && !searchFocused ? "on" : "off"}
      >
        {view === "home" ? (
          <>
            <Backdrop motion={motion && !searchFocused} />
            <div className="landing-content">
              <h1>{wordmark}</h1>
              <p className="landing-description">{brand.description}</p>
              <div className="search-block">
                {searchForm(true)}
                {error && (
                  <p role="alert" id="formula-error" className="form-error">
                    {error}
                  </p>
                )}
                <div className="example-formulas">
                  <span>Try a formula</span>
                  {properties
                    .find((p) => p.id === property)!
                    .examples.map((f) => (
                      <button type="button" key={f} onClick={() => analyse(f)}>
                        <Formula value={f} />
                      </button>
                    ))}
                </div>
              </div>
              <p className="landing-disclosure">
                <span>LIVE LOCAL SCIENTIFIC MODE</span>
                Composition-only model outputs. Local use; no experimental
                validation implied.
              </p>
              <div className="landing-secondary">
                <Button kind="ghost" onClick={() => navigate("discover")}>
                  <Icon name="upload" size={17} />
                  Start with a candidate list
                </Button>
                <span className="hairline" />
                <Button kind="ghost" onClick={() => navigate("research")}>
                  Explore the scientific evidence
                </Button>
              </div>
              <button
                className="landing-motion"
                aria-label={
                  motion
                    ? "Pause background animation"
                    : "Resume background animation"
                }
                onClick={() => setMotion(!motion)}
              >
                <span aria-hidden="true">{motion ? "Ⅱ" : "▷"}</span>
                {motion ? "Pause motion" : "Resume motion"}
              </button>
            </div>
          </>
        ) : (
          <>
            {view === "analysis" && (
              <>
                <div className="workspace-search">{searchForm()}</div>
                {loading && (
                  <p role="status">Calculating with the frozen local model…</p>
                )}
                {error && (
                  <p role="alert" id="formula-error" className="form-error">
                    {error}
                  </p>
                )}
                {response && activeRow && (
                  <LiveAnalysis
                    response={response}
                    row={activeRow}
                    added={!!shortlist[materialKey(response, activeRow!)]}
                    onShortlist={() => toggleMaterial(response, activeRow!)}
                  />
                )}
                {!loading && !error && !response && (
                  <Empty title="Enter a composition">
                    Submit a formula to request a genuine local prediction.
                  </Empty>
                )}
              </>
            )}
            {view === "discover" && (
              <LiveDiscovery
                session={discoverySession}
                setSession={setDiscoverySession}
                registry={registry}
                shortlist={shortlist}
                onShortlist={toggleMaterial}
                onAnalyse={openMaterial}
              />
            )}
            {view === "explore" && (
              <>
                <div className="workspace-intro">
                  <div>
                    <h1>Composition context</h1>
                    <p>
                      Use Investigate or Discover for live composition-only
                      predictions. Richer periodic, network and PCA interactions
                      remain later review work.
                    </p>
                  </div>
                </div>
                {exploreResponse && exploreRow?.point && (
                  <LiveAnalysis
                    response={exploreResponse}
                    row={exploreRow}
                    added={
                      !!shortlist[materialKey(exploreResponse, exploreRow)]
                    }
                    onShortlist={() =>
                      toggleMaterial(exploreResponse, exploreRow)
                    }
                  />
                )}
              </>
            )}
            {view === "research" && <Research />}
            {view === "planner" && (
              <div className="planner page-enter">
                <div className="workspace-intro">
                  <div>
                    <p className="eyebrow">
                      EXPERIMENTAL PLANNER / SESSION SHORTLIST
                    </p>
                    <h1>A plan you can interrogate.</h1>
                    <p>
                      Composition-only predictions do not establish synthesis
                      feasibility. Session memory only; exports are restricted
                      local derivatives.
                    </p>
                  </div>
                </div>
                {exportError && <p role="alert">{exportError}</p>}
                {!Object.keys(shortlist).length ? (
                  <Empty title="No shortlisted compositions">
                    Add materials from live Investigate or Discover results.
                  </Empty>
                ) : (
                  <>
                    {[
                      ...new Set(
                        Object.values(shortlist).map(
                          (item) => item.response.property_id,
                        ),
                      ),
                    ].map((id) => (
                      <Button key={id} onClick={() => exportShortlist(id)}>
                        Export{" "}
                        {id === "critical_temperature_K" ? "Tc" : "band-gap"}{" "}
                        shortlist CSV
                      </Button>
                    ))}
                    <div className="table-scroll">
                      <table>
                        <thead>
                          <tr>
                            <th>Composition / user ID</th>
                            <th>Property</th>
                            <th>Conventional point</th>
                            <th>Identity</th>
                            <th>Selection</th>
                          </tr>
                        </thead>
                        <tbody>
                          {Object.entries(shortlist).map(
                            ([key, { row, response }]) => (
                              <tr key={key}>
                                <td>
                                  <Formula value={row.original_formula!} />
                                  <p>{row.user_id}</p>
                                </td>
                                <td>{response.property_id}</td>
                                <td>
                                  {row.point!.base.toFixed(3)} {response.units}
                                </td>
                                <td>{row.canonical_id}</td>
                                <td>
                                  <Button
                                    onClick={() =>
                                      toggleMaterial(response, row)
                                    }
                                  >
                                    Remove
                                  </Button>
                                </td>
                              </tr>
                            ),
                          )}
                        </tbody>
                      </table>
                    </div>
                  </>
                )}
              </div>
            )}
          </>
        )}
      </main>
    </div>
  );
}
