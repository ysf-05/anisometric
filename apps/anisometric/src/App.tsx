import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import { brand, properties } from "./brand";
import type { Accent, PropertyId, Theme, View } from "./brand";
import {
  exportShortlist,
  fixtures,
  lookupPreview,
  samplePool,
} from "./data/adapter";
import type { PredictionResponse } from "./data/adapter";
import {
  Button,
  Empty,
  Formula,
  Icon,
  Mark,
  Notice,
  SectionHeading,
} from "./components/ui";
import Backdrop from "./components/Backdrop";
import { createDiscoverySession } from "./session";
import Analysis from "./components/Analysis";
import Discovery from "./components/Discovery";
import Research from "./components/Research";
import {
  AnalogueNetwork,
  ChemicalSpace,
  PeriodicTable,
} from "./components/Visuals";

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
export default function App() {
  const [view, setView] = useState<View>(initialView),
    [theme, setTheme] = useState<Theme>(initialTheme),
    [accent, setAccent] = useState<Accent>("blue"),
    [design, setDesign] = useState(false);
  const [wordmarkStyle, setWordmarkStyle] = useState("serif"),
    [wordmarkDot, setWordmarkDot] = useState(true),
    [motion, setMotion] = useState(true);
  const wordmark = brand.wordmark + (wordmarkDot ? "." : "");
  const [formula, setFormula] = useState(""),
    [property, setProperty] = useState<PropertyId>("experimental_bandgap_eV"),
    [error, setError] = useState(""),
    [response, setResponse] = useState<PredictionResponse>(
      fixtures.predictions.ZnO,
    );
  const [discoverySession, setDiscoverySession] = useState(
    createDiscoverySession,
  );
  const [selected, setSelected] = useState("O:1/2|Zn:1/2"),
    [shortlist, setShortlist] = useState<string[]>([]),
    [element, setElement] = useState<string | null>(null),
    [exploreTab, setExploreTab] = useState("space"),
    [announcement, setAnnouncement] = useState("");
  const search = useRef<HTMLInputElement>(null),
    heading = useRef<HTMLElement>(null);
  const rows = samplePool.map((f) => fixtures.predictions[f].results[0]);
  const allRows = [...rows, fixtures.predictions.MgB2.results[0]];
  const activeRow = rows.find((r) => r.canonical_id === selected) ?? rows[0];
  const shortlistRows = allRows.filter((r) =>
    shortlist.includes(r.canonical_id!),
  );
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    document.documentElement.dataset.accent = accent;
    localStorage.setItem("anisometric.theme", theme);
  }, [theme, accent]);
  useEffect(() => {
    const change = () => {
      setView(initialView());
      setError("");
    };
    window.addEventListener("hashchange", change);
    return () => window.removeEventListener("hashchange", change);
  }, []);
  useEffect(() => {
    document.title = `${brand.name} — ${view === "home" ? brand.subtitle : view === "analysis" ? "Material analysis" : view[0].toUpperCase() + view.slice(1)}`;
  }, [view]);
  function navigate(next: View) {
    if (view === next) return;
    location.hash = next;
    setView(next);
    setError("");
    window.scrollTo({ top: 0 });
    requestAnimationFrame(() =>
      heading.current?.focus({ preventScroll: true }),
    );
  }
  function analyse(input: string, prop = property) {
    const result = lookupPreview(input, prop);
    if (!result.ok) {
      setError(result.message);
      return;
    }
    setResponse(result.response);
    setFormula(input);
    setError("");
    setSelected(result.response.results[0].canonical_id!);
    setProperty(prop);
    navigate("analysis");
    setAnnouncement(
      `Opened synthetic ${input} ${prop === "critical_temperature_K" ? "critical-temperature" : "band-gap"} preview.`,
    );
  }
  function submit(event: FormEvent) {
    event.preventDefault();
    analyse(formula);
  }
  function toggleShortlist(id: string) {
    setShortlist((current) =>
      current.includes(id) ? current.filter((x) => x !== id) : [...current, id],
    );
    setAnnouncement(
      "Experimental shortlist updated. Saved in this browser session only.",
    );
  }
  function download() {
    const url = URL.createObjectURL(
      new Blob([exportShortlist(shortlistRows)], {
        type: "text/csv;charset=utf-8",
      }),
    );
    const link = document.createElement("a");
    link.href = url;
    link.download = "anisometric_SYNTHETIC_preview_shortlist.csv";
    link.click();
    URL.revokeObjectURL(url);
    setAnnouncement("Exported a clearly labelled synthetic preview CSV.");
  }
  const searchForm = (landing = false) => (
    <form
      className={`search-form ${landing ? "landing-search" : "compact-search"}`}
      onSubmit={submit}
    >
      <div className="property-field">
        <label htmlFor={landing ? "landing-property" : "workspace-property"}>
          PROPERTY
        </label>
        <select
          id={landing ? "landing-property" : "workspace-property"}
          value={property}
          onChange={(e) => {
            setProperty(e.target.value as PropertyId);
            setFormula("");
            setError("");
          }}
        >
          {properties.map((p) => (
            <option key={p.id} value={p.id}>
              {p.label}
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
          aria-label="Open saved material analysis"
        >
          <Icon name="search" size={19} />
          <span>{landing ? "Investigate" : "Open"}</span>
        </button>
      </div>
    </form>
  );
  return (
    <div className={`app view-${view}`} data-wordmark={wordmarkStyle}>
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
          <span className="preview-label">Design preview</span>
          <button
            className={`icon-button ${view === "planner" ? "active" : ""}`}
            aria-label={`Experimental shortlist, ${shortlist.length} compositions`}
            onClick={() => navigate("planner")}
          >
            <Icon name="list" />
            {shortlist.length > 0 && (
              <span className="count">{shortlist.length}</span>
            )}
          </button>
          <button
            className="icon-button"
            aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} appearance`}
            onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
          >
            <Icon name={theme === "dark" ? "sun" : "moon"} />
          </button>
          <button
            className={`icon-button ${design ? "active" : ""}`}
            aria-label="Provisional design controls"
            aria-expanded={design}
            onClick={() => setDesign(!design)}
          >
            <Icon name="tune" />
          </button>
        </div>
      </header>
      {design && (
        <aside className="design-controls">
          <div>
            <p className="eyebrow">RESEARCHER DESIGN REVIEW</p>
            <button
              className="icon-button"
              aria-label="Close design controls"
              onClick={() => setDesign(false)}
            >
              <Icon name="close" size={16} />
            </button>
          </div>
          <h2>One direction. Open decisions.</h2>
          <p>Appearance and accents are provisional.</p>
          <fieldset>
            <legend>Appearance</legend>
            <div className="segmented">
              {(["light", "dark"] as const).map((t) => (
                <button
                  key={t}
                  onClick={() => setTheme(t)}
                  aria-pressed={theme === t}
                >
                  {t}
                </button>
              ))}
            </div>
          </fieldset>
          <fieldset>
            <legend>Accent study</legend>
            <div className="accent-options">
              {(["forest", "blue", "violet"] as const).map((a) => (
                <button
                  key={a}
                  data-colour={a}
                  aria-label={`${a} accent palette`}
                  aria-pressed={accent === a}
                  onClick={() => setAccent(a)}
                >
                  <i />
                  {a}
                </button>
              ))}
            </div>
          </fieldset>
          <fieldset>
            <legend>Wordmark type</legend>
            <div className="type-options">
              {[
                ["serif", "Editorial serif"],
                ["sans", "Modern sans"],
                ["mono", "Technical mono"],
              ].map(([value, label]) => (
                <button
                  key={value}
                  data-type={value}
                  aria-pressed={wordmarkStyle === value}
                  onClick={() => setWordmarkStyle(value)}
                >
                  {label}
                </button>
              ))}
            </div>
          </fieldset>
          <fieldset>
            <legend>Wordmark punctuation</legend>
            <div className="segmented">
              <button
                aria-pressed={wordmarkDot}
                onClick={() => setWordmarkDot(true)}
              >
                anisometric.
              </button>
              <button
                aria-pressed={!wordmarkDot}
                onClick={() => setWordmarkDot(false)}
              >
                anisometric
              </button>
            </div>
          </fieldset>
          <p className="micro-copy">
            System appearance is used on first visit; your theme choice is
            remembered locally. No final default has been selected.
          </p>
        </aside>
      )}
      {view !== "home" && (
        <div className="fixture-banner">
          <Icon name="info" size={15} />
          {view === "research" ? (
            <span>
              Verified aggregate evidence · sourced from the completed
              BandGapAtlas investigation.
            </span>
          ) : (
            <span>
              Design preview ·{" "}
              <strong>
                all displayed per-material values and rankings are invented
                fixtures.
              </strong>{" "}
              Live inference is not connected.
            </span>
          )}
        </div>
      )}
      <main
        id="main"
        ref={heading}
        tabIndex={-1}
        className={view === "home" ? "landing-main" : "workspace"}
      >
        {view === "home" ? (
          <>
            <Backdrop motion={motion} />
            <div className="landing-content">
              <p className="eyebrow">{brand.subtitle}</p>
              <h1>{wordmark}</h1>
              <p className="landing-description">Begin with a composition.</p>
              <div className="search-block">
                {searchForm(true)}
                {error && (
                  <p role="alert" id="formula-error" className="form-error">
                    {error}
                  </p>
                )}
                <div className="example-formulas">
                  <span>Explore a saved preview</span>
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
                <span>SYNTHETIC DESIGN PREVIEW</span>
                Saved examples only. No live predictions or experimental claims.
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
                <div className="workspace-search">
                  {searchForm()}
                  {error && (
                    <p role="alert" id="formula-error" className="form-error">
                      {error}
                    </p>
                  )}
                </div>
                <Analysis
                  key={response.results[0].canonical_id}
                  response={response}
                  shortlist={shortlist}
                  onShortlist={toggleShortlist}
                  onDiscover={() => navigate("discover")}
                />
              </>
            )}
            {view === "discover" && (
              <Discovery
                session={discoverySession}
                setSession={setDiscoverySession}
                selected={selected}
                onSelect={setSelected}
                shortlist={shortlist}
                onShortlist={toggleShortlist}
                onAnalyse={(f) => analyse(f, "experimental_bandgap_eV")}
              />
            )}
            {view === "explore" && (
              <div className="explore page-enter">
                <div className="workspace-intro">
                  <div>
                    <p className="eyebrow">EXPLORE / CONNECTED CHEMISTRY</p>
                    <h1>Change your perspective.</h1>
                    <p>One candidate selection, three complementary views.</p>
                  </div>
                  <Button onClick={() => navigate("discover")}>
                    Open candidate table
                  </Button>
                </div>
                <div
                  className="view-tabs"
                  role="group"
                  aria-label="Scientific exploration view"
                >
                  {[
                    ["space", "Chemical space"],
                    ["elements", "Periodic table"],
                    ["analogue", "Substitution network"],
                  ].map(([id, label]) => (
                    <button
                      key={id}
                      aria-pressed={exploreTab === id}
                      onClick={() => setExploreTab(id)}
                    >
                      {label}
                    </button>
                  ))}
                </div>
                <div className="explore-panel">
                  <SectionHeading
                    title={
                      exploreTab === "space"
                        ? "The geometry of a representation"
                        : exploreTab === "elements"
                          ? "Elemental relationships"
                          : "A substitution, made explicit"
                    }
                    eyebrow={`SELECTED COMPOSITION / ${activeRow.original_formula}`}
                  >
                    <Button
                      onClick={() =>
                        analyse(
                          activeRow.original_formula!,
                          "experimental_bandgap_eV",
                        )
                      }
                    >
                      Inspect <Formula value={activeRow.original_formula!} />
                    </Button>
                  </SectionHeading>
                  {exploreTab === "space" ? (
                    <ChemicalSpace
                      rows={rows}
                      selected={selected}
                      onSelect={setSelected}
                      shortlist={shortlist}
                    />
                  ) : exploreTab === "elements" ? (
                    <PeriodicTable
                      row={activeRow}
                      selected={element}
                      onSelect={setElement}
                      expanded
                    />
                  ) : (
                    <AnalogueNetwork row={activeRow} />
                  )}
                </div>
                <div className="candidate-chips">
                  {rows.map((row) => (
                    <button
                      key={row.canonical_id}
                      aria-pressed={selected === row.canonical_id}
                      onClick={() => setSelected(row.canonical_id!)}
                    >
                      <Formula value={row.original_formula!} />
                    </button>
                  ))}
                </div>
              </div>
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
                      Selection is a research decision. A prediction is not a
                      synthesis recommendation.
                    </p>
                  </div>
                  <Button onClick={download} disabled={!shortlistRows.length}>
                    <Icon name="download" size={17} />
                    Export preview CSV
                  </Button>
                </div>
                {!shortlistRows.length ? (
                  <Empty title="Your next investigation starts here.">
                    Add a composition from its analysis or the discovery table.
                    The shortlist lives only in this session.
                  </Empty>
                ) : (
                  <>
                    <div className="shortlist-grid">
                      {shortlistRows.map((row) => (
                        <article key={row.canonical_id}>
                          <p className="eyebrow">
                            {row.original_formula === "MgB2"
                              ? "CONDITIONAL TC / K"
                              : "BAND GAP / eV"}
                          </p>
                          <h2>
                            <Formula value={row.original_formula!} />
                          </h2>
                          <strong className="mono">
                            {row.point!.base.toFixed(2)}{" "}
                            <small>
                              {row.original_formula === "MgB2" ? "K" : "eV"}
                            </small>
                          </strong>
                          <p className="micro-copy">
                            Invented preview value. Not a measured result or
                            experimental success probability.
                          </p>
                          <div className="inline-actions">
                            <Button
                              onClick={() =>
                                analyse(
                                  row.original_formula!,
                                  row.original_formula === "MgB2"
                                    ? "critical_temperature_K"
                                    : "experimental_bandgap_eV",
                                )
                              }
                            >
                              Inspect
                            </Button>
                            <Button
                              label={`Remove ${row.original_formula} from shortlist`}
                              onClick={() => toggleShortlist(row.canonical_id!)}
                            >
                              Remove
                            </Button>
                          </div>
                        </article>
                      ))}
                    </div>
                    <Notice>
                      Exported files identify every row as a SYNTHETIC DESIGN
                      PREVIEW. No candidate list is uploaded or automatically
                      persisted. Formulas must be evaluated using live inference
                      and experimental judgement before real prioritisation.
                    </Notice>
                  </>
                )}
              </div>
            )}
          </>
        )}
      </main>
      {view !== "home" && (
        <footer className="app-footer">
          <span>Built on the BandGapAtlas research framework</span>
          <span>Local development · {brand.phase}</span>
          <button onClick={() => navigate("research")}>
            Evidence & limitations
          </button>
        </footer>
      )}
    </div>
  );
}
