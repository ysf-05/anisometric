import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import { brand, properties } from "./brand";
import type { Accent, PropertyId, Theme, View } from "./brand";
import { Button, Empty, Formula, Icon, Mark } from "./components/ui";
import Backdrop from "./components/Backdrop";
import Research from "./components/Research";
import Projects from "./components/Projects";
import MaterialComparison from "./components/MaterialComparison";
import {
  defaultRecipe,
  defaultExploration,
  pack,
  unpack,
  projectCall,
  fingerprintState,
} from "./data/projects";
import type {
  Project,
  ResearchState,
  Investigation,
  StructureSelection,
} from "./data/projects";
import "./components/projects.css";
import { curatedRecords } from "./integration/curatedCatalogue";
import LiveAnalysis from "./components/LiveAnalysis";
import LiveExplore from "./components/LiveExplore";
import {
  candidateInputCsv,
  sourceCandidates,
  explorationKey,
} from "./data/exploration";
import { CandidateProvenance } from "./components/CandidateSources";
import { originForRow, downloadProvenance } from "./data/discovery";
import type { Population } from "./data/discovery";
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
  "projects",
  "compare",
];
function initialView(): View {
  const hash = location.hash.slice(1) as View;
  return views.includes(hash) ? hash : "home";
}
function initialTheme(): Theme {
  let value: string | null = null;
  try {
    value = localStorage.getItem("anisometric.theme");
  } catch {
    /* Preferences are optional; research storage is separate. */
  }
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
  const sourcePopulations = useRef(new Map<string, Population>());
  if (discoverySession.response && discoverySession.population)
    sourcePopulations.current.set(
      explorationKey(discoverySession.response),
      discoverySession.population,
    );
  const [analysisIndex, setAnalysisIndex] = useState(0);
  const activeRow = response?.results.find(
    (row) => row.row_index === analysisIndex,
  );
  const [exploreSource, setExploreSource] = useState<
    "investigate" | "discover"
  >("investigate");
  const [recipe, setRecipe] = useState(defaultRecipe),
    [exploration, setExploration] = useState(defaultExploration);
  const [screenings, setScreenings] = useState<
    NonNullable<ResearchState["screenings"]>
  >([]);
  const [notes, setNotes] = useState(""),
    [investigations, setInvestigations] = useState<Investigation[]>([]);
  const [structures, setStructures] = useState<
    Record<string, StructureSelection>
  >({});
  const [shortlistName, setShortlistName] = useState("Main shortlist"),
    [lists, setLists] = useState<Record<string, Record<string, SavedMaterial>>>(
      {},
    );
  const [comparisons, setComparisons] = useState<string[]>([]),
    [activeProject, setActiveProject] = useState<Project | null>(null);
  const [savedFingerprint, setSavedFingerprint] = useState(""),
    [projectNotice, setProjectNotice] = useState("");
  const [openedSnapshot, setOpenedSnapshot] = useState(false);
  const researchState: ResearchState = {
    version: 1,
    notes,
    investigations,
    screenings,
    structures,
    shortlistName,
    lists: { ...lists, [shortlistName]: shortlist },
    shortlist,
    recipe,
    exploration,
    formula,
    property,
    response,
    analysisIndex,
    discoverySession,
    exploreSource,
    populations: [...sourcePopulations.current.values()],
    comparisons,
  };
  const fingerprint = fingerprintState(researchState);
  const dirty = fingerprint !== savedFingerprint;
  function restoreProject(p: Project, s: ResearchState) {
    clearRequest();
    setActiveProject(p);
    setFormula(s.formula);
    setProperty(s.property);
    setResponse(s.response);
    setAnalysisIndex(s.analysisIndex);
    setDiscoverySession(s.discoverySession);
    setShortlist(s.shortlist);
    setShortlistName(s.shortlistName);
    setLists(s.lists);
    setRecipe(s.recipe);
    setExploration(s.exploration);
    setNotes(s.notes);
    setInvestigations(s.investigations);
    setScreenings(s.screenings ?? []);
    setStructures(s.structures);
    setExploreSource(s.exploreSource);
    setComparisons(s.comparisons);
    sourcePopulations.current.clear();
    for (const pop of s.populations ?? []) {
      const responses = [
        s.response,
        s.discoverySession.response,
        ...s.investigations.map((v) => v.response),
        ...Object.values(s.shortlist).map((v) => v.response),
      ];
      for (const r of responses)
        if (
          r &&
          r.results.length === pop.candidates.length &&
          r.results.every(
            (row, i) =>
              row.user_id === pop.candidates[i].user_id &&
              row.canonical_id === pop.candidates[i].canonical_id,
          )
        )
          sourcePopulations.current.set(explorationKey(r), pop);
    }
    previousDiscovery.current = s.discoverySession.response;
    setSavedFingerprint(fingerprintState(s));
    setOpenedSnapshot(true);
    setProjectNotice(
      "Opened saved historical results. No scientific request was made.",
    );
  }
  function acknowledgeProject(p: Project) {
    setActiveProject(p);
    setSavedFingerprint(fingerprintState(unpack(p.document)));
    setProjectNotice("Project saved locally.");
  }
  function resetResearch() {
    clearRequest();
    setActiveProject(null);
    setFormula("");
    setProperty("experimental_bandgap_eV");
    setDiscoverySession(createLiveSession());
    setShortlist({});
    setLists({});
    setShortlistName("Main shortlist");
    setRecipe(defaultRecipe());
    setExploration(defaultExploration());
    setNotes("");
    setInvestigations([]);
    setScreenings([]);
    setStructures({});
    setComparisons([]);
    sourcePopulations.current.clear();
    setSavedFingerprint("");
    setOpenedSnapshot(false);
  }
  function saveScreening() {
    if (!discoverySession.response) return;
    if (screenings.length >= 64) {
      setProjectNotice(
        "This project already has 64 saved candidate runs. Start a separate project; no saved run was replaced.",
      );
      return;
    }
    setScreenings((current) => [
      ...current,
      {
        id: crypto.randomUUID(),
        name: `${discoverySession.property} · ${discoverySession.response!.summary.input_rows} input rows`,
        savedAt: new Date().toISOString(),
        session: structuredClone(discoverySession),
        recipe: structuredClone(recipe),
      },
    ]);
    setProjectNotice(
      "Candidate run captured with its exact original inputs, eligible population and screening settings. Save the project to retain it.",
    );
  }
  function captureStructure(
    r: PredictionResponse,
    row: PredictionRow,
    selection?: StructureSelection,
  ): StructureSelection {
    if (selection) return structuredClone(selection);
    const selected = structures[materialKey(r, row)];
    if (selected) return structuredClone(selected);
    try {
      return { bundledId: curatedRecords(r, row)[0]?.id ?? "" };
    } catch {
      return { bundledId: "" };
    }
  }
  function saveInvestigation(compare = false) {
    if (!response || !activeRow || activeRow.error) return;
    const existing = investigations.find(
      (v) =>
        v.response === response &&
        v.rowIndex === activeRow.row_index &&
        fingerprintState(v.structure) ===
          fingerprintState(captureStructure(response, activeRow)),
    );
    const id = existing?.id ?? crypto.randomUUID();
    if (!existing)
      setInvestigations((current) => [
        ...current,
        {
          id,
          name: activeRow.original_formula!,
          savedAt: new Date().toISOString(),
          response,
          rowIndex: activeRow.row_index,
          structure: captureStructure(response, activeRow),
          origin: originForRow(
            sourcePopulations.current.get(explorationKey(response)),
            activeRow,
          ),
        },
      ]);
    if (compare)
      setComparisons((current) =>
        current.includes(id) ? current : [...current, id].slice(-4),
      );
    setProjectNotice(
      compare
        ? "Investigation added to comparison. Save the project to retain it."
        : "Investigation captured. Save the project to retain it.",
    );
  }
  function switchList(name: string) {
    if (!name.trim() || name === shortlistName) return;
    setLists((current) => ({ ...current, [shortlistName]: shortlist }));
    setShortlist(lists[name] ?? {});
    setShortlistName(name);
  }
  async function savedCsv(kind: string, selection: string) {
    setExportError("");
    try {
      const csv = await projectCall<string>(
        "csv",
        { document: pack(researchState), kind, selection },
        true,
      );
      downloadCsv(csv, `anisometric_saved_${kind}.csv`);
    } catch (e) {
      setExportError(failureText(e));
    }
  }
  const previousDiscovery = useRef(discoverySession.response);
  const exploreResponse =
    exploreSource === "discover" ? discoverySession.response : response;
  const exploreValid =
    exploreResponse?.results.filter((row) => !row.error && row.point) ?? [];
  const preferred =
    exploreSource === "discover"
      ? discoverySession.selected
      : activeRow?.canonical_id;
  const preferredIndex =
    exploreSource === "discover"
      ? discoverySession.selectedRowIndex
      : analysisIndex;
  const exploreRow =
    exploreValid.find(
      (row) =>
        row.row_index === preferredIndex && row.canonical_id === preferred,
    ) ??
    exploreValid.find((row) => row.canonical_id === preferred) ??
    exploreValid[0];
  useEffect(() => {
    const previous = previousDiscovery.current;
    if (
      previous &&
      previous !== discoverySession.response &&
      response === previous
    )
      setResponse(null);
    previousDiscovery.current = discoverySession.response;
  }, [discoverySession.response]);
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
    try {
      localStorage.setItem("anisometric.theme", theme);
    } catch {
      /* Optional preference storage. */
    }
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
    if (next === "explore" && view === "discover") setExploreSource("discover");
    if (next === "explore" && view === "analysis")
      setExploreSource("investigate");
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
    setOpenedSnapshot(false);
    setExploreSource("investigate");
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
    setExploreSource(
      value === discoverySession.response ? "discover" : "investigate",
    );
    navigate("analysis");
    setFormula(row.original_formula!);
    setProperty(value.property_id as PropertyId);
    setAnalysisIndex(row.row_index);
    setResponse(value);
  }
  function selectExplorationRow(row: PredictionRow) {
    if (!exploreResponse || row.error || !row.canonical_id) return;
    gate.current.invalidate();
    exportGate.current.invalidate();
    setLoading(false);
    setResponse(exploreResponse);
    setAnalysisIndex(row.row_index);
    setFormula(row.original_formula!);
    setProperty(exploreResponse.property_id as PropertyId);
    if (exploreResponse === discoverySession.response)
      setDiscoverySession((current) => ({
        ...current,
        selected: row.canonical_id,
        selectedRowIndex: row.row_index,
      }));
  }
  function usePopulationInDiscover() {
    if (!exploreResponse) return;
    setDiscoverySession((current) => ({
      ...current,
      property: exploreResponse.property_id as PropertyId,
      text: candidateInputCsv(exploreResponse),
      format: "csv",
      candidates: sourceCandidates(exploreResponse),
      response: exploreResponse,
      selected: exploreRow?.canonical_id ?? null,
      selectedRowIndex: exploreRow?.row_index ?? null,
      comparison: null,
      population:
        sourcePopulations.current.get(explorationKey(exploreResponse)) ?? null,
      eligibility: null,
    }));
    setExploreSource("discover");
    navigate("discover");
  }
  function toggleMaterial(
    response: PredictionResponse,
    row: PredictionRow,
    selection?: StructureSelection,
  ) {
    if (row.error || !row.point || !row.canonical_id) return;
    const key = materialKey(response, row);
    exportGate.current.invalidate();
    setExportError("");
    setShortlist((current) => {
      const next = { ...current };
      if (next[key]) delete next[key];
      else
        next[key] = {
          row,
          response,
          structure: captureStructure(response, row, selection),
          origin: originForRow(
            sourcePopulations.current.get(explorationKey(response)),
            row,
          ),
          sightings: originForRow(
            sourcePopulations.current.get(explorationKey(response)),
            row,
          )
            ? [
                originForRow(
                  sourcePopulations.current.get(explorationKey(response)),
                  row,
                )!,
              ]
            : [],
          selectionContext:
            response === discoverySession.response
              ? {
                  range: discoverySession.range,
                  budget: discoverySession.budget,
                  strategy: discoverySession.strategy,
                  mode: discoverySession.rankingMode,
                  poolHash:
                    discoverySession.comparison?.comparison
                      .candidate_pool_sha256 ?? undefined,
                }
              : undefined,
        };
      return next;
    });
  }
  function attachSighting() {
    if (!response || !activeRow) return;
    const origin = originForRow(
      sourcePopulations.current.get(explorationKey(response)),
      activeRow,
    );
    if (!origin) return;
    const key = materialKey(response, activeRow);
    setShortlist((current) => {
      const item = current[key];
      if (!item) return current;
      const sightings = item.sightings ?? (item.origin ? [item.origin] : []);
      return {
        ...current,
        [key]: {
          ...item,
          sightings: sightings.some(
            (s) => s.population_id === origin.population_id,
          )
            ? sightings
            : [...sightings, origin],
        },
      };
    });
    setProjectNotice(
      "Source sighting attached without replacing the original selection.",
    );
  }
  function exportShortlist(propertyId: string) {
    void savedCsv("shortlist", propertyId);
  }
  function exportShortlistProvenance() {
    const origins = Object.values(shortlist).flatMap(
      (item) => item.sightings ?? (item.origin ? [item.origin] : []),
    );
    const groups = new Map<string, Population>();
    for (const origin of origins) {
      const full = [...sourcePopulations.current.values()].find(
        (p) => p.population_id === origin.population_id,
      );
      if (full) groups.set(origin.population_id, full);
      else {
        // Each saved sighting remains explicitly a selected source snapshot.
        const existing = groups.get(origin.population_id);
        groups.set(origin.population_id, {
          ...(existing ?? {}),
          contract: "anisometric-discovery-v1",
          population_id: origin.population_id,
          property_id: "experimental_bandgap_eV",
          candidates: [
            ...(existing?.candidates ?? []).filter(
              (c) => c.canonical_id !== origin.candidate.canonical_id,
            ),
            origin.candidate,
          ],
        } as Population);
      }
    }
    downloadProvenance(
      {
        contract: "anisometric-shortlist-source-manifest-v1",
        qualification:
          "Retained historical source snapshots, not a fresh provider or source-verification request. See the project backup for complete configuration, eligibility and restrictions.",
        populations: [...groups.values()],
        sightings: origins,
        manual_without_prepared_provenance: Object.values(shortlist)
          .filter((item) => !item.origin)
          .map((item) => ({
            property_id: item.response.property_id,
            model_version: item.response.model_version,
            canonical_id: item.row.canonical_id,
            original_formula: item.row.original_formula,
            original_user_id: item.row.user_id,
            source_kind: "user_composition",
          })),
      },
      "anisometric_shortlist_provenance.json",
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
            className={view === "projects" ? "active" : ""}
            onClick={() => navigate("projects")}
          >
            Projects
          </button>
          <button
            className={view === "compare" ? "active" : ""}
            onClick={() => navigate("compare")}
          >
            Compare
          </button>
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
          <details>
            <summary>Developer previews</summary>
            <a href="?mode=synthetic#home">
              Activate synthetic development mode
            </a>
            <br />
            <a href="/research-preview.html">
              Synthetic projects and comparison preview
            </a>
          </details>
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
      {activeProject && (
        <div className="project-status" role="status">
          {activeProject.name} · {dirty ? "Unsaved changes" : "Saved"} ·{" "}
          {activeProject.origin === "imported_unverified"
            ? "Imported historical snapshots: scientific/source verification unconfirmed"
            : "Local research project"}
          <Button onClick={() => navigate("projects")}>Manage project</Button>
        </div>
      )}
      {openedSnapshot && view !== "home" && (
        <p className="fixture-banner">
          Saved historical snapshot · explicit new requests recalculate; source
          refresh creates new evidence. Structure conditions do not define
          prediction conditions.
        </p>
      )}
      {projectNotice && (
        <p className="project-message" role="status">
          {projectNotice}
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
                    theme={theme}
                    accent={accent}
                    added={!!shortlist[materialKey(response, activeRow!)]}
                    onShortlist={() => toggleMaterial(response, activeRow!)}
                    structuralSelection={
                      structures[materialKey(response, activeRow)]
                    }
                    onStructureSelection={(value) =>
                      setStructures((current) => ({
                        ...current,
                        [materialKey(response, activeRow)]: value,
                      }))
                    }
                  />
                )}
                {response && activeRow && (
                  <CandidateProvenance
                    origin={originForRow(
                      sourcePopulations.current.get(explorationKey(response)),
                      activeRow,
                    )}
                  />
                )}
                {response && activeRow && !activeRow.error && (
                  <div className="inline-actions">
                    <Button onClick={() => saveInvestigation()}>
                      Save investigation
                    </Button>
                    {!!shortlist[materialKey(response, activeRow)] &&
                      originForRow(
                        sourcePopulations.current.get(explorationKey(response)),
                        activeRow,
                      ) && (
                        <Button onClick={attachSighting}>
                          Attach this source sighting
                        </Button>
                      )}
                    <Button onClick={() => saveInvestigation(true)}>
                      Add investigation to comparison
                    </Button>
                  </div>
                )}
                {response && (
                  <div className="inline-actions">
                    <Button
                      onClick={() => navigate("explore")}
                      disabled={!response.summary.valid_rows}
                    >
                      Explore this validated population
                    </Button>
                  </div>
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
                onSaveRun={saveScreening}
                onSnapshotCsv={(kind, selection) =>
                  void savedCsv(kind, selection)
                }
                recipe={recipe}
                setRecipe={setRecipe}
                session={discoverySession}
                setSession={setDiscoverySession}
                registry={registry}
                shortlist={shortlist}
                onShortlist={toggleMaterial}
                onAnalyse={openMaterial}
                onExplore={() => navigate("explore")}
              />
            )}
            {view === "explore" && (
              <>
                <div className="workspace-intro">
                  <div>
                    <p className="eyebrow">
                      EXPLORE / LIVE COMPOSITION RELATIONSHIPS
                    </p>
                    <h1>Explore the validated population.</h1>
                    <p>
                      Elemental context, display-only chemical space and strict
                      composition analogues.
                    </p>
                  </div>
                  <label className="live-explore-source">
                    Population source
                    <select
                      aria-label="Exploration population"
                      value={exploreSource}
                      onChange={(event) =>
                        setExploreSource(
                          event.target.value as typeof exploreSource,
                        )
                      }
                    >
                      <option value="investigate" disabled={!response}>
                        Investigate population (
                        {response?.summary.input_rows ?? 0} rows)
                      </option>
                      <option
                        value="discover"
                        disabled={!discoverySession.response}
                      >
                        Discover candidate pool (
                        {discoverySession.response?.summary.input_rows ?? 0}{" "}
                        rows)
                      </option>
                    </select>
                  </label>
                </div>
                <LiveExplore
                  memory={exploration}
                  setMemory={setExploration}
                  source={exploreResponse}
                  selectedIndex={exploreRow?.row_index ?? -1}
                  registry={registry}
                  shortlist={shortlist}
                  onSelect={selectExplorationRow}
                  onInspect={(row) => {
                    if (exploreResponse) openMaterial(exploreResponse, row);
                  }}
                  onShortlist={toggleMaterial}
                  onDiscover={() => navigate("discover")}
                  onUseInDiscover={usePopulationInDiscover}
                />
              </>
            )}
            {view === "projects" && (
              <Projects
                state={researchState}
                active={activeProject}
                dirty={dirty}
                onActive={acknowledgeProject}
                onOpen={restoreProject}
                onReset={resetResearch}
                onNotes={setNotes}
              />
            )}
            {view === "compare" && (
              <MaterialComparison
                investigations={investigations}
                shortlist={shortlist}
                selections={comparisons}
                onSelections={setComparisons}
                structures={structures}
                onShortlist={toggleMaterial}
                onInspect={(r, row, selection) => {
                  if (selection)
                    setStructures((c) => ({
                      ...c,
                      [materialKey(r, row)]: selection,
                    }));
                  openMaterial(r, row);
                }}
              />
            )}
            {view === "research" && <Research />}
            {view === "planner" && (
              <div className="planner page-enter">
                {!!screenings.length && (
                  <section className="saved-investigations">
                    <h2>Saved candidate runs</h2>
                    {screenings.map((run) => (
                      <article key={run.id}>
                        <b>{run.name}</b> ·{" "}
                        {new Date(run.savedAt).toLocaleString()}
                        <Button
                          onClick={() => {
                            setDiscoverySession(structuredClone(run.session));
                            setRecipe(run.recipe);
                            setOpenedSnapshot(true);
                            navigate("discover");
                          }}
                        >
                          Reopen candidate run {run.savedAt}
                        </Button>
                      </article>
                    ))}
                  </section>
                )}
                {!!investigations.length && (
                  <section className="saved-investigations">
                    <h2>Saved investigations</h2>
                    {investigations.map((inv) => (
                      <article key={inv.id}>
                        <b>{inv.name}</b> ·{" "}
                        {new Date(inv.savedAt).toLocaleString()}
                        <div className="inline-actions">
                          <Button
                            onClick={() => {
                              const row = inv.response.results.find(
                                (r) => r.row_index === inv.rowIndex,
                              );
                              if (row) {
                                if (inv.structure)
                                  setStructures((c) => ({
                                    ...c,
                                    [materialKey(inv.response, row)]:
                                      inv.structure!,
                                  }));
                                openMaterial(inv.response, row);
                              }
                              setOpenedSnapshot(true);
                            }}
                          >
                            Reopen {inv.name}
                          </Button>
                          <Button
                            onClick={() =>
                              setComparisons((current) =>
                                current.includes(inv.id)
                                  ? current
                                  : [...current, inv.id].slice(-4),
                              )
                            }
                          >
                            Compare {inv.name}
                          </Button>
                          <Button
                            onClick={() =>
                              void savedCsv("investigation", inv.id)
                            }
                          >
                            Export {inv.name} CSV
                          </Button>
                        </div>
                      </article>
                    ))}
                  </section>
                )}
                <div className="workspace-intro">
                  <div>
                    <p className="eyebrow">RESEARCH SHORTLIST</p>
                    <h1>A plan you can interrogate.</h1>
                    <p>
                      Composition-only predictions do not establish synthesis
                      feasibility. Save a project to retain this shortlist;
                      exports are restricted local derivatives.
                    </p>
                  </div>
                </div>
                <div className="inline-actions">
                  <label>
                    Active shortlist
                    <select
                      aria-label="Active shortlist"
                      value={shortlistName}
                      onChange={(e) => switchList(e.target.value)}
                    >
                      {[...new Set([shortlistName, ...Object.keys(lists)])].map(
                        (n) => (
                          <option key={n}>{n}</option>
                        ),
                      )}
                    </select>
                  </label>
                  <Button
                    onClick={() => {
                      const n = window.prompt("Name the new shortlist");
                      if (n && n.trim().length <= 120) switchList(n.trim());
                    }}
                  >
                    New named shortlist
                  </Button>
                  <Button onClick={() => navigate("compare")}>
                    Compare saved materials
                  </Button>
                  <Button onClick={() => navigate("projects")}>
                    Save and manage project
                  </Button>
                </div>
                {exportError && <p role="alert">{exportError}</p>}
                {!Object.keys(shortlist).length ? (
                  <Empty title="No shortlisted compositions">
                    Add materials from live Investigate or Discover results.
                  </Empty>
                ) : (
                  <>
                    <Button onClick={exportShortlistProvenance}>
                      Export shortlist provenance JSON
                    </Button>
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
                            ([key, { row, response, origin }]) => (
                              <tr key={key}>
                                <td>
                                  <Formula value={row.original_formula!} />
                                  <p>{row.user_id}</p>
                                  <CandidateProvenance origin={origin} />
                                  {(shortlist[key].sightings ?? [])
                                    .filter(
                                      (s) =>
                                        s.population_id !==
                                        origin?.population_id,
                                    )
                                    .map((s) => (
                                      <CandidateProvenance
                                        key={s.population_id}
                                        origin={s}
                                      />
                                    ))}
                                  {shortlist[key].selectionContext && (
                                    <p className="micro-copy">
                                      Selection context:{" "}
                                      {JSON.stringify(
                                        shortlist[key].selectionContext,
                                      )}
                                    </p>
                                  )}
                                </td>
                                <td>{response.property_id}</td>
                                <td>
                                  {row.point!.base.toFixed(3)} {response.units}
                                </td>
                                <td>{row.canonical_id}</td>
                                <td>
                                  <Button
                                    onClick={() => {
                                      if (shortlist[key].structure)
                                        setStructures((c) => ({
                                          ...c,
                                          [key]: shortlist[key].structure!,
                                        }));
                                      openMaterial(response, row);
                                    }}
                                  >
                                    Reopen investigation
                                  </Button>
                                  <label>
                                    Selection note
                                    <input
                                      aria-label={`Selection note ${row.original_formula}`}
                                      maxLength={2000}
                                      value={shortlist[key].note ?? ""}
                                      onChange={(e) =>
                                        setShortlist((current) => ({
                                          ...current,
                                          [key]: {
                                            ...current[key],
                                            note: e.target.value,
                                          },
                                        }))
                                      }
                                    />
                                  </label>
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
