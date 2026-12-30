import { countUsage } from "./data/usage";
import DataUse from "./components/DataUse";
import { useTheme } from "./theme";
import Personalise, { useDisplay } from "./components/Personalise";
import { sample, candidates } from "./studio/example";
import GuidedInvestigation from "./components/GuidedInvestigation";
import Example from "./components/Example";
import { materialLink, parseMaterialLink } from "./data/materialLink";
import { isResearchSection } from "./components/research/routes";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { FormEvent } from "react";
import { brand, properties } from "./brand";
import type { PropertyId, View } from "./brand";
import { Button, Empty, Formula, Icon, Mark } from "./components/ui";
import Backdrop from "./components/Backdrop";
import {
  AtlasExplorer,
  MaterialProfile,
  ResearchWorkspace,
  LiveExplore,
  prepareAtlas,
  prepareReader,
} from "./components/LazyWorkspaces";
import Projects from "./components/Projects";
import MeasuredGap from "./components/atlas/MeasuredGap";
import SuspectRecord from "./components/atlas/SuspectRecord";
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
import "./components/guidance.css";
import { curatedRecords } from "./integration/curatedCatalogue";
import LiveAnalysis, { prepareCrystal } from "./components/LiveAnalysis";
import {
  candidateInputCsv,
  sourceCandidates,
  explorationKey,
} from "./data/exploration";
import { CandidateProvenance } from "./components/CandidateSources";
import { originForRow, downloadProvenance } from "./data/discovery";
import type { Population } from "./data/discovery";
import { defaultAtlas } from "./data/atlasMemory";
import LiveDiscovery, { createLiveSession } from "./components/LiveDiscovery";
import FormulaSearch from "./components/FormulaSearch";
import GettingStarted from "./components/GettingStarted";
import { useStructureLookup } from "./data/structureLookup";
import {
  live,
  RequestGate,
  failureText,
  friendlyError,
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
import { GenerationTag } from "./components/VersionContext";
import { isV2 } from "./data/version";

type Route = View | "tour" | "example-solar" | "example-compare";
const views: Route[] = [
  "tour",
  "example-solar",
  "example-compare",
  "home",
  "analysis",
  "discover",
  "explore",
  "research",
  "planner",
  "projects",
  "compare",
];
function initialView(): Route {
  const hash = location.hash.slice(1) as Route;
  if (parseMaterialLink(location.hash)) return "analysis";
  if (isResearchSection(hash)) return "research";
  return views.includes(hash) ? hash : "home";
}
function preference(key: string) {
  try {
    return localStorage.getItem(key) === "1";
  } catch {
    return false;
  }
}
function remember(key: string, value: boolean) {
  try {
    localStorage.setItem(key, value ? "1" : "0");
  } catch {
    /* Optional preference storage; research storage is separate. */
  }
}
const viewTitles: Record<Route, string> = {
  tour: "Take a tour",
  "example-solar": "Solar example",
  "example-compare": "Comparison example",
  home: "Predictive Materials Informatics",
  analysis: "Investigate",
  discover: "Discover",
  explore: "Explore",
  research: "Research",
  planner: "Shortlist",
  projects: "Projects",
  compare: "Compare",
};
export default function LiveApp() {
  const [theme, setTheme] = useTheme();
  const [view, setView] = useState<Route>(initialView),
    [design, setDesign] = useState(false);
  const lastWorkspace = useRef<Route | null>(null);
  useEffect(() => {
    if (lastWorkspace.current === view) return;
    lastWorkspace.current = view;
    countUsage(view);
  }, [view]);
  const { display, change } = useDisplay();
  const { motion, details: detailed } = display;
  const closeDesign = useCallback(() => setDesign(false), []);
  const [searchFocused, setSearchFocused] = useState(false);
  function leaveTour(where: "home" | "research") {
    remember("anisometric.tourDismissed", true);
    navigate(where);
    if (where === "home")
      requestAnimationFrame(() =>
        search.current?.focus({ preventScroll: true }),
      );
  }
  // "Back to top" only earns its place on a page long enough to scroll.
  const [tall, setTall] = useState(false);
  useEffect(() => {
    const measure = () =>
      setTall(document.documentElement.scrollHeight > innerHeight * 1.7);
    const observer = new ResizeObserver(measure);
    observer.observe(document.body);
    return () => observer.disconnect();
  }, []);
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
  const [discoverySession, setDiscoverySession] = useState(() => ({
    ...createLiveSession(),
    ...(sample === "pool" ? { text: candidates } : {}),
  }));
  const sourcePopulations = useRef(new Map<string, Population>());
  const populationKey = useMemo(
    () =>
      discoverySession.response && discoverySession.population
        ? explorationKey(discoverySession.response)
        : null,
    [discoverySession.response, discoverySession.population],
  );
  if (populationKey && discoverySession.population)
    sourcePopulations.current.set(populationKey, discoverySession.population);
  const [analysisIndex, setAnalysisIndex] = useState(0);
  const activeRow = response?.results.find(
    (row) => row.row_index === analysisIndex,
  );
  const [atlas, setAtlas] = useState(defaultAtlas),
    [exploreTab, setExploreTab] = useState<"atlas" | "own">("atlas");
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
  // Display preferences only; never part of scientific state.
  const [offline, setOffline] = useState(
    () => !!sample || preference("anisometric.structuresOffline"),
  );
  const structureLookup = useStructureLookup();
  function changeOffline(value: boolean) {
    setOffline(value);
    remember("anisometric.structuresOffline", value);
    const current = structureLookup.state;
    if (
      current.status === "checking" ||
      current.status === "searching" ||
      current.status === "verifying" ||
      (value === false &&
        current.status === "none" &&
        current.reason === "offline_no_cache")
    )
      structureLookup.start(current.formula, current.property, value);
  }
  const researchState = useMemo<ResearchState>(
    () => ({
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
    }),
    [
      notes,
      investigations,
      screenings,
      structures,
      shortlistName,
      lists,
      shortlist,
      recipe,
      exploration,
      formula,
      property,
      response,
      analysisIndex,
      discoverySession,
      exploreSource,
      comparisons,
    ],
  );
  // Without a saved baseline, opening another project still requires the
  // original discard confirmation. Skip sorting whole prediction packets.
  const dirty = useMemo(
    () =>
      !savedFingerprint || fingerprintState(researchState) !== savedFingerprint,
    [researchState, savedFingerprint],
  );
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
  function saveInvestigation(compare = false): string | undefined {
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
        ? `${activeRow.original_formula} added to Compare. Save a project to keep it.`
        : `${activeRow.original_formula} saved to this session. Save a project to keep it.`,
    );
    return id;
  }
  /** Identity of a selected structure record (ignores attachment progress). */
  const structureKey = (selection?: StructureSelection) =>
    selection?.packet?.record_key ?? `bundled:${selection?.bundledId ?? ""}`;
  /** "Compare materials": include the current investigation and open Compare. */
  function openComparison() {
    const id = saveInvestigation(true);
    navigate("compare");
    if (id && activeRow)
      setProjectNotice(
        registry
          ? `${activeRow.original_formula} is in the comparison. Add another material below.`
          : `${activeRow.original_formula} is in the comparison.`,
      );
  }
  const comparisonGate = useRef(new RequestGate());
  function comparedMaterials() {
    return comparisons.flatMap((id) => {
      if (id.startsWith("shortlist:")) {
        const item = shortlist[id.slice("shortlist:".length)];
        return item ? [{ response: item.response, row: item.row }] : [];
      }
      const inv = investigations.find((v) => v.id === id);
      const row = inv?.response.results.find(
        (r) => r.row_index === inv.rowIndex,
      );
      return inv && row ? [{ response: inv.response, row }] : [];
    });
  }
  /**
   * Predict one new formula live and add it to the comparison. Uses the
   * property and model of the materials already selected; saved results are
   * never recalculated. Resolves to an error message, or null on success.
   */
  async function addToComparison(formula: string): Promise<string | null> {
    const text = formula.trim();
    if (!text) return Promise.resolve("Enter a chemical formula.");
    const current = comparedMaterials();
    if (current.length >= 4)
      return Promise.resolve(
        "A comparison holds up to four materials. Untick one first.",
      );
    const prop = (current[0]?.response.property_id ?? property) as PropertyId;
    const spec = registry?.properties.find((p) => p.property_id === prop);
    if (!spec)
      return Promise.resolve(
        "The prediction service is not connected. Retry the connection.",
      );
    if (current[0] && current[0].response.model_version !== spec.model_version)
      return Promise.resolve(
        "Historical results can only be compared with each other. Predict these formulas again to compare them with new estimates.",
      );
    if (current.some((m) => m.row.original_formula === text))
      return Promise.resolve(`${text} is already in this comparison.`);
    let message: string | null = "Comparison cancelled.";
    await comparisonGate.current.run(
      (signal) =>
        live.predict(
          {
            property_id: prop,
            model_version: spec.model_version,
            candidates: [{ formula: text, user_id: "compare" }],
            requested_outputs: outputs(spec),
          },
          signal,
        ),
      (value) => {
        const row = value.results[0];
        if (!row || row.error || !row.point)
          return void (message = row?.error
            ? `${text} could not be predicted: ${row.error.message}`
            : `No prediction was returned for ${text}.`);
        const twin = current.find(
          (m) => m.row.canonical_id === row.canonical_id,
        );
        if (twin)
          return void (message = `${text} is the same composition as ${twin.row.original_formula}, which is already in this comparison.`);
        const id = crypto.randomUUID();
        setInvestigations((list) => [
          ...list,
          {
            id,
            name: row.original_formula!,
            savedAt: new Date().toISOString(),
            response: value,
            rowIndex: row.row_index,
            structure: captureStructure(value, row),
          },
        ]);
        setComparisons((list) => [...list, id].slice(-4));
        message = null;
      },
      (reason) => {
        message = failureText(reason);
      },
    );
    return message;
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
        if (controller.signal.aborted) return;
        if (
          !properties.every(({ id }) =>
            value.properties.some(
              (p) => p.property_id === id && p.model_version,
            ),
          )
        )
          throw new Error("Incomplete property registry");
        setRegistry(value);
      })
      .catch((error) => {
        if (!controller.signal.aborted) setRegistryError(failureText(error));
      });
    return () => controller.abort();
  }, [registryAttempt]);

  function cancelRequests() {
    comparisonGate.current.invalidate();
    exportGate.current.invalidate();
    gate.current.invalidate();
    setLoading(false);
    setError("");
  }
  function clearRequest() {
    cancelRequests();
    structureLookup.cancel();
    setResponse(null);
  }
  function enterView(next: Route) {
    cancelRequests();
    if (next !== "analysis") structureLookup.cancel();
    setSearchFocused(false);
    setProjectNotice("");
    setDesign(false);
    setView(next);
  }
  useEffect(() => {
    const change = () => {
      setLinked(parseMaterialLink(location.hash));
      const next = initialView();
      // The research reader owns focus and scrolling within a chapter.
      if (next !== view) enterView(next);
    };
    window.addEventListener("hashchange", change);
    return () => window.removeEventListener("hashchange", change);
  }, [view]);
  const [linked, setLinked] = useState(() => parseMaterialLink(location.hash));
  useEffect(() => {
    if (!linked || !registry) return;
    setLinked(null);
    // Once opened, the address goes back to the plain page name.
    history.replaceState(null, "", "#analysis");
    analyse(linked.formula, linked.property);
  }, [linked, registry]);
  useEffect(() => {
    document.title = `${brand.name} — ${viewTitles[view]}`;
    if (view === "research") return;
    const frame = requestAnimationFrame(() => {
      window.scrollTo({ top: 0, behavior: "instant" });
      heading.current?.focus({ preventScroll: true });
    });
    return () => cancelAnimationFrame(frame);
  }, [view]);
  useEffect(
    () => () => {
      comparisonGate.current.invalidate();
      gate.current.invalidate();
      exportGate.current.invalidate();
    },
    [],
  );
  function navigate(next: Route) {
    if (view === next) {
      if (next === "research" && location.hash !== "#research")
        location.hash = "research";
      return;
    }
    if (
      next === "explore" &&
      view === "discover" &&
      discoverySession.response
    ) {
      setExploreSource("discover");
      setExploreTab("own");
    }
    if (next === "explore" && view === "analysis")
      setExploreSource("investigate");
    history.pushState(null, "", "#" + next);
    enterView(next);
  }
  /** Hand atlas matches to Discover as an unscreened candidate list. */
  function screenFormulas(formulas: string[]) {
    const { gap } = atlas.query.ranges;
    setDiscoverySession((current) => ({
      ...createLiveSession(),
      text: formulas.join("\n"),
      range:
        gap?.min !== undefined && gap.max !== undefined
          ? [gap.min, gap.max]
          : current.range,
    }));
    navigate("discover");
  }
  function openChemicalSpace() {
    setExploreTab("own");
    setExploration((current) => ({ ...current, tab: "space" }));
    navigate("explore");
  }
  function analyse(
    input: string,
    prop = property,
    level: 0.8 | 0.9 | 0.95 = 0.9,
    keepStructure = false,
  ) {
    const spec = registry?.properties.find((p) => p.property_id === prop);
    if (keepStructure) {
      // A new interval level is a new explicit prediction of the same formula;
      // the independent structural lookup is not restarted.
      gate.current.invalidate();
      exportGate.current.invalidate();
      setError("");
    } else clearRequest();
    setOpenedSnapshot(false);
    setExploreSource("investigate");
    setFormula(input);
    setProperty(prop);
    if (!spec) {
      setError(
        "service_unavailable: Property registry is unavailable. Retry the connection.",
      );
      return;
    }
    // Navigate before issuing: hash navigation must not invalidate the new work.
    navigate("analysis");
    setLoading(true);
    void gate.current.run(
      (signal) =>
        live.predict(
          {
            property_id: prop,
            model_version: spec.model_version,
            candidates: [{ formula: input, user_id: "single" }],
            requested_outputs: outputs(spec),
            ...(spec.capabilities.includes("intervals")
              ? { interval_level: level }
              : {}),
          },
          signal,
        ),
      (value) => {
        setAnalysisIndex(0);
        setResponse(value);
        setLoading(false);
        const row = value.results[0];
        if (!keepStructure && row && !row.error && row.point)
          structureLookup.start(input, prop, offline);
        setAnnouncement(
          row && !row.error && row.point
            ? `Estimate ready for ${input}.`
            : row?.error
              ? `Could not predict ${input}. ${friendlyError(row.error.code, row.error.message)}`
              : `Could not predict ${input}. No prediction result was returned.`,
        );
      },
      (error) => {
        setError(failureText(error));
        setLoading(false);
      },
    );
    if (input.trim()) prepareCrystal();
  }
  function screeningJourney() {
    navigate("example-solar");
  }
  function compareJourney() {
    navigate("example-compare");
  }
  const poolPending = useRef(sample === "pool" && view === "discover");
  const samplePending = useRef(sample === "zno" && view === "analysis");
  useEffect(() => {
    if (!registry || !samplePending.current || view !== "analysis") return;
    samplePending.current = false;
    analyse("ZnO", "experimental_bandgap_eV");
  }, [registry, view]);
  function submit(event: FormEvent) {
    event.preventDefault();
    if (entry) analyse(formula);
  }
  function openMaterial(
    value: PredictionResponse,
    row: PredictionRow,
    lookupStructure = false,
  ) {
    clearRequest();
    if (
      lookupStructure &&
      !openedSnapshot &&
      !structures[materialKey(value, row)] &&
      row.original_formula
    )
      structureLookup.start(
        row.original_formula,
        value.property_id as string,
        offline,
      );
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
  const activeProperty = properties.find((item) => item.id === property)!;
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
        {!landing && (
          <span aria-hidden="true" className="property-caption">
            {activeProperty.label} ({activeProperty.units})
            <Icon name="chevron" size={16} />
          </span>
        )}
        <select
          aria-label="Material property"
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
        <FormulaSearch
          inputRef={landing ? search : undefined}
          id={landing ? "landing-formula" : "workspace-formula"}
          value={formula}
          property={property}
          placeholder={landing ? "Formula, e.g. MgO" : "Chemical formula"}
          describedBy={error ? "formula-error" : undefined}
          onChange={(value) => {
            // Editing the formula removes the previous result and its
            // crystallography so no stale evidence sits beside new input.
            clearRequest();
            setFormula(value);
            setError("");
          }}
          onSelect={(value) => {
            if (!entry) return;
            setFormula(value);
            analyse(value);
          }}
        />
        <button
          type="submit"
          className="search-submit"
          aria-label="Investigate formula"
          disabled={loading || !entry}
        >
          <Icon name="search" size={19} />
          <span>Investigate</span>
        </button>
      </div>
    </form>
  );
  return (
    <div
      className={`app mode-live view-${view}`}
      data-art={display.art}
      data-frame={display.frame}
      data-axes={display.axes}
    >
      {view !== "home" && view !== "research" && (
        <div aria-hidden="true" className="mineral-depth">
          <div />
        </div>
      )}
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
        <div className="app-signature">
          <button
            className="wordmark"
            aria-label="Anisometric home"
            aria-current={view === "home" ? "page" : undefined}
            onClick={() => navigate("home")}
          >
            <Mark />
            <span>{wordmark}</span>
          </button>
          <span
            className="mode-indicator"
            role="status"
            title={registry ? "Live prediction mode" : undefined}
            data-ready={!!registry}
          >
            <i aria-hidden="true" />
            {registry ? "Live" : registryError ? "Unavailable" : "Connecting…"}
          </span>
        </div>
        <nav aria-label="Main navigation">
          <button
            aria-current={view === "analysis" ? "page" : undefined}
            className={view === "analysis" ? "active" : ""}
            onClick={() =>
              view === "home" ? search.current?.focus() : navigate("analysis")
            }
          >
            Investigate
          </button>
          <button
            aria-current={view === "discover" ? "page" : undefined}
            className={view === "discover" ? "active" : ""}
            onClick={() => navigate("discover")}
          >
            Discover
          </button>
          <button
            aria-current={view === "explore" ? "page" : undefined}
            className={view === "explore" ? "active" : ""}
            onPointerEnter={prepareAtlas}
            onFocus={prepareAtlas}
            onClick={() => navigate("explore")}
          >
            Explore
          </button>
          <button
            aria-current={view === "research" ? "page" : undefined}
            className={view === "research" ? "active" : ""}
            onPointerEnter={prepareReader}
            onFocus={prepareReader}
            onClick={() => navigate("research")}
          >
            Research
          </button>
        </nav>
        <div
          className="header-actions"
          role="group"
          aria-label="Workspace actions"
        >
          <button
            type="button"
            className="icon-button theme-toggle"
            aria-label={
              theme === "light" ? "Switch to Dark" : "Switch to Light"
            }
            title={theme === "light" ? "Dark" : "Light"}
            onClick={() => setTheme(theme === "light" ? "dark" : "light")}
          >
            <Icon name={theme === "light" ? "moon" : "sun"} />
          </button>
          <button
            aria-current={view === "projects" ? "page" : undefined}
            className={view === "projects" ? "active" : ""}
            aria-label="Projects"
            title="Projects"
            onClick={() => navigate("projects")}
          >
            <Icon name="projects" />
            <span>Projects</span>
          </button>
          <button
            aria-current={view === "compare" ? "page" : undefined}
            className={view === "compare" ? "active" : ""}
            aria-label="Compare"
            title="Compare"
            onClick={() => navigate("compare")}
          >
            <Icon name="compare" />
            <span>Compare</span>
          </button>
          <button
            aria-current={view === "planner" ? "page" : undefined}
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
        <Personalise display={display} change={change} close={closeDesign} />
      )}
      {registryError && (
        <div className="fixture-banner" role="alert">
          Local predictions unavailable.
          <Button onClick={() => navigate("research")}>Explore research</Button>
          <details>
            <summary>Connection details</summary>
            <p className="d-note">{registryError}</p>
          </details>
          <Button onClick={() => setRegistryAttempt((n) => n + 1)}>
            {import.meta.env.VITE_HOSTED
              ? "Retry connection"
              : "Retry local connection"}
          </Button>
        </div>
      )}
      {!registry && !registryError && (
        <p className="fixture-banner" role="status">
          Connecting to the prediction service…
        </p>
      )}
      {activeProject && (
        <div className="project-status" role="status">
          {activeProject.name} · {dirty ? "Unsaved changes" : "Saved"} ·{" "}
          {activeProject.origin === "imported_unverified"
            ? "Imported snapshot — not re-verified"
            : "Local project"}
          <Button onClick={() => navigate("projects")}>Manage project</Button>
        </div>
      )}
      {openedSnapshot && view !== "home" && (
        <p className="fixture-banner">
          You are viewing saved results exactly as recorded. Nothing is
          recalculated or re-fetched unless you ask.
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
        {!registry &&
        view !== "home" &&
        view !== "research" &&
        !(
          import.meta.env.VITE_HOSTED &&
          (view === "projects" ||
            (openedSnapshot &&
              (view === "compare" || (view === "analysis" && activeRow))))
        ) ? (
          <p className="workspace-intro">
            This workspace needs a connection.{" "}
            <a href="#research">Explore research</a>
          </p>
        ) : view === "tour" ? (
          registry?.schema_version === "2.0.0" ? (
            <GuidedInvestigation
              registry={registry}
              theme={theme}
              exit={leaveTour}
            />
          ) : (
            <p>Connect to the prediction service to take a tour.</p>
          )
        ) : view === "example-compare" || view === "example-solar" ? (
          <Example kind={view} registry={registry!} theme={theme} />
        ) : view === "home" ? (
          <>
            <Backdrop landing motion={motion && !searchFocused} />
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
                  <span>
                    {property === "critical_temperature_K"
                      ? "Known superconductors only · estimates Tc in K, no detection or interval"
                      : "Try a formula"}
                  </span>
                  {properties
                    .find((p) => p.id === property)!
                    .examples.map((f) => (
                      <button
                        type="button"
                        key={f}
                        disabled={!entry}
                        onClick={() => analyse(f, property)}
                      >
                        <Formula value={f} />
                      </button>
                    ))}
                  {registry?.schema_version === "2.0.0" && (
                    <button
                      className="tour-link"
                      onClick={() => navigate("tour")}
                    >
                      <svg
                        aria-hidden="true"
                        width="16"
                        height="16"
                        viewBox="0 0 20 20"
                        fill="none"
                      >
                        <circle
                          cx="10"
                          cy="10"
                          r="8.5"
                          stroke="currentColor"
                          strokeWidth="1.5"
                        />
                        <path fill="currentColor" d="M8 6.4v7.2l5.6-3.6z" />
                      </svg>
                      Take a tour
                    </button>
                  )}
                </div>
              </div>
              <div className="landing-journeys" aria-label="Ways to start">
                <button
                  type="button"
                  disabled={!registry}
                  onClick={() => analyse("ZnO", "experimental_bandgap_eV")}
                >
                  <span className="journey-step">Investigate</span>
                  <b>
                    <Formula value="ZnO" /> band gap
                  </b>
                  <span>Inspect the interval and crystal structure.</span>
                </button>
                <button
                  type="button"
                  onClick={() => compareJourney()}
                  disabled={!registry}
                >
                  <span className="journey-step">Compare</span>
                  <b>
                    <Formula value="GaAs" /> versus <Formula value="GaN" />
                  </b>
                  <span>Compare two semiconductors.</span>
                </button>
                <button
                  type="button"
                  disabled={!registry}
                  onClick={screeningJourney}
                >
                  <span className="journey-step">Discover</span>
                  <b>Solar absorbers</b>
                  <span>Rank candidates for a 1.1–1.8 eV gap.</span>
                </button>
                <button
                  type="button"
                  disabled={!registry}
                  onPointerEnter={prepareAtlas}
                  onClick={() => {
                    setExploreTab("atlas");
                    navigate("explore");
                  }}
                >
                  <span className="journey-step">Explore</span>
                  <b>56,750 compounds</b>
                  <span>Find one by hardness, gap or elements.</span>
                </button>
              </div>
              <div
                className="landing-secondary"
                role="group"
                aria-label="About and display"
              >
                <Button
                  kind="ghost"
                  label="Model accuracy"
                  onClick={() => navigate("research")}
                >
                  <Icon name="accuracy" size={16} />
                  <span>
                    <span className="control-detail">Model </span>accuracy
                  </span>
                </Button>
                <DataUse landing />
                <Button
                  className="landing-motion"
                  kind="ghost"
                  label={
                    motion
                      ? "Pause background animation"
                      : "Resume background animation"
                  }
                  onClick={() => change({ motion: !motion })}
                >
                  <Icon name={motion ? "pause" : "play"} size={16} />
                  <span>
                    {motion ? "Pause" : "Resume"}
                    <span className="control-detail"> motion</span>
                  </span>
                </Button>
              </div>
            </div>
          </>
        ) : (
          <>
            {view === "analysis" && (
              <>
                {registry && (
                  <div className="workspace-search">{searchForm()}</div>
                )}
                {loading && (
                  <p role="status" className="loading-line">
                    {import.meta.env.VITE_HOSTED
                      ? "Calculating prediction… The first request after a break can take up to a minute."
                      : "Calculating prediction…"}
                  </p>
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
                    lookup={structureLookup.state}
                    offline={offline}
                    onOffline={registry ? changeOffline : undefined}
                    onLookup={
                      registry
                        ? () =>
                            structureLookup.start(
                              activeRow.original_formula!,
                              response.property_id as string,
                              offline,
                              true,
                            )
                        : undefined
                    }
                    historical={openedSnapshot || !isV2(response)}
                    detailed={detailed}
                    entry={registry?.properties.find(
                      (p) =>
                        p.property_id === response.property_id &&
                        p.model_version === response.model_version,
                    )}
                    onRepredict={
                      isV2(response) || !registry
                        ? undefined
                        : () => {
                            setOpenedSnapshot(false);
                            analyse(
                              activeRow.original_formula!,
                              response.property_id as PropertyId,
                            );
                          }
                    }
                    onIntervalLevel={
                      registry
                        ? (level) =>
                            analyse(
                              activeRow.original_formula!,
                              response.property_id as PropertyId,
                              level,
                              true,
                            )
                        : undefined
                    }
                    onSave={() => saveInvestigation()}
                    measured={
                      registry &&
                      property === "experimental_bandgap_eV" &&
                      activeRow.original_formula &&
                      !openedSnapshot ? (
                        <MeasuredGap
                          formula={activeRow.original_formula}
                          estimate={activeRow.point?.base}
                        />
                      ) : null
                    }
                    caution={
                      registry &&
                      property === "experimental_bandgap_eV" &&
                      activeRow.original_formula &&
                      !openedSnapshot ? (
                        <SuspectRecord formula={activeRow.original_formula} />
                      ) : null
                    }
                    link={
                      activeRow.original_formula && !openedSnapshot
                        ? materialLink(location.href, {
                            formula: activeRow.original_formula,
                            property: response.property_id as PropertyId,
                          })
                        : undefined
                    }
                    onCompare={() => saveInvestigation(true)}
                    onOpenCompare={openComparison}
                    inComparison={investigations.some(
                      (v) =>
                        v.response === response &&
                        v.rowIndex === activeRow.row_index &&
                        comparisons.includes(v.id) &&
                        structureKey(v.structure) ===
                          structureKey(captureStructure(response, activeRow)),
                    )}
                    onInvestigate={
                      registry
                        ? (f) => analyse(f, response.property_id as PropertyId)
                        : undefined
                    }
                    onExplore={
                      registry && response.summary.valid_rows
                        ? openChemicalSpace
                        : undefined
                    }
                    onDiscover={
                      registry ? () => navigate("discover") : undefined
                    }
                    profile={
                      registry &&
                      activeRow.original_formula &&
                      !activeRow.error &&
                      !openedSnapshot ? (
                        <MaterialProfile
                          formula={activeRow.original_formula}
                          gap={
                            property === "experimental_bandgap_eV"
                              ? activeRow.point?.base
                              : null
                          }
                          onInvestigate={(f) =>
                            analyse(f, response.property_id as PropertyId)
                          }
                          onMap={() => {
                            setAtlas(() => ({
                              ...defaultAtlas(),
                              selected: activeRow.original_formula,
                            }));
                            setExploreTab("atlas");
                            navigate("explore");
                          }}
                        />
                      ) : null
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
                {response &&
                  activeRow &&
                  !activeRow.error &&
                  !!shortlist[materialKey(response, activeRow)] &&
                  originForRow(
                    sourcePopulations.current.get(explorationKey(response)),
                    activeRow,
                  ) && (
                    <div className="inline-actions">
                      <Button onClick={attachSighting}>
                        Attach this source sighting
                      </Button>
                    </div>
                  )}
                {!loading && !error && !response && (
                  <GettingStarted
                    property={property}
                    onInvestigate={(f) => analyse(f, property)}
                    onCompare={() => compareJourney()}
                    onScreen={screeningJourney}
                    ready={!!registry}
                  />
                )}
              </>
            )}
            {view === "discover" && (
              <LiveDiscovery
                sampleRequested={poolPending.current}
                consumeSample={() => {
                  poolPending.current = false;
                }}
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
                    <p className="eyebrow">EXPLORE</p>
                    <h1>
                      {exploreTab === "atlas"
                        ? "Find a material by what it does."
                        : exploreResponse
                          ? "Your materials"
                          : "See where your materials sit."}
                    </h1>
                    <p>
                      {exploreTab === "atlas"
                        ? "Set the properties you need. Every dot is a real or calculated compound."
                        : exploreResponse
                          ? "Select a material to follow it across views."
                          : "Map a candidate pool or trace a formula’s chemical neighbours."}
                    </p>
                  </div>
                  {exploreTab === "own" &&
                    (response || discoverySession.response) && (
                      <div className="source-controls">
                        <label className="live-explore-source">
                          Materials shown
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
                              Latest investigation (
                              {response?.summary.input_rows ?? 0})
                            </option>
                            <option
                              value="discover"
                              disabled={!discoverySession.response}
                            >
                              Discover candidates (
                              {discoverySession.response?.summary.input_rows ??
                                0}
                              )
                            </option>
                          </select>
                        </label>
                        {exploreResponse && (
                          <button
                            type="button"
                            className="objective-link"
                            onClick={() => {
                              const target =
                                document.querySelector<HTMLElement>(
                                  ".live-explore .view-tabs button[aria-pressed=true]",
                                );
                              target?.focus({ preventScroll: true });
                              target?.scrollIntoView({ block: "start" });
                            }}
                          >
                            Jump to atlas <span aria-hidden="true">↓</span>
                          </button>
                        )}
                      </div>
                    )}
                </div>
                <div
                  className="explore-tabs"
                  role="group"
                  aria-label="What to explore"
                >
                  <button
                    type="button"
                    aria-pressed={exploreTab === "atlas"}
                    onClick={() => setExploreTab("atlas")}
                  >
                    All compounds
                  </button>
                  <button
                    type="button"
                    aria-pressed={exploreTab === "own"}
                    onClick={() => setExploreTab("own")}
                  >
                    Your materials
                  </button>
                </div>
                {exploreTab === "atlas" ? (
                  <AtlasExplorer
                    memory={atlas}
                    setMemory={setAtlas}
                    theme={theme}
                    onInvestigate={(f) => analyse(f, "experimental_bandgap_eV")}
                    onScreen={screenFormulas}
                  />
                ) : (
                  <LiveExplore
                    onInvestigate={() => navigate("analysis")}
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
                )}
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
                onSelections={(next) => {
                  comparisonGate.current.invalidate();
                  setComparisons(next);
                }}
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
                onExample={registry ? compareJourney : undefined}
                onAdd={registry ? addToComparison : undefined}
                addProperty={
                  (comparedMaterials()[0]?.response.property_id ??
                    property) as PropertyId
                }
              />
            )}
            {view === "research" && (
              <ResearchWorkspace
                offline={offline}
                onOffline={changeOffline}
                ready={!!registry && registry.schema_version === "2.0.0"}
                theme={theme}
                motion={motion}
              />
            )}
            {view === "planner" && (
              <div className="planner page-enter">
                <div className="workspace-intro">
                  <div>
                    <p className="eyebrow">SHORTLIST</p>
                    <h1>Your experimental shortlist.</h1>
                    <p>
                      Note why each material is worth testing. Save a project to
                      keep your shortlist.
                    </p>
                  </div>
                  <div className="shortlist-count">
                    <strong>{Object.keys(shortlist).length}</strong>
                    <span>
                      {Object.keys(shortlist).length === 1
                        ? "material"
                        : "materials"}{" "}
                      in {shortlistName}
                    </span>
                  </div>
                </div>
                <div className="inline-actions shortlist-toolbar">
                  <label>
                    <span>Active shortlist</span>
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
                    Add materials from Investigate or Discover results.
                  </Empty>
                ) : (
                  <>
                    <div className="inline-actions shortlist-exports">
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
                    </div>
                    <div
                      className="table-scroll"
                      role="region"
                      tabIndex={0}
                      aria-label="Shortlisted materials"
                    >
                      <table>
                        <thead>
                          <tr>
                            <th>Material</th>
                            <th>Predicted value</th>
                            <th>Note and actions</th>
                            <th>Identity</th>
                          </tr>
                        </thead>
                        <tbody>
                          {Object.entries(shortlist).map(
                            ([key, { row, response, origin }]) => (
                              <tr key={key}>
                                <td>
                                  <Formula value={row.original_formula!} />
                                  {row.user_id !== "single" && (
                                    <p className="row-id">{row.user_id}</p>
                                  )}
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
                                      Chosen in Discover: target{" "}
                                      {shortlist[
                                        key
                                      ].selectionContext!.range?.join("–")}{" "}
                                      eV · budget{" "}
                                      {shortlist[key].selectionContext!.budget}{" "}
                                      ·{" "}
                                      {
                                        shortlist[key].selectionContext!
                                          .strategy
                                      }{" "}
                                      · {shortlist[key].selectionContext!.mode}{" "}
                                      mode
                                    </p>
                                  )}
                                </td>
                                <td>
                                  {row.point!.base.toFixed(3)} {response.units}
                                  <small className="row-id">
                                    {response.property_id ===
                                    "critical_temperature_K"
                                      ? "Tc (conditional)"
                                      : "Band gap"}{" "}
                                    <GenerationTag response={response} />
                                  </small>
                                </td>
                                <td>
                                  <div className="shortlist-actions">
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
                                  </div>
                                </td>
                                <td className="row-id">{row.canonical_id}</td>
                              </tr>
                            ),
                          )}
                        </tbody>
                      </table>
                    </div>
                  </>
                )}
                {!!screenings.length && (
                  <section className="saved-investigations">
                    <h2>Saved candidate runs (this session)</h2>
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
                    <h2>Saved investigations (this session)</h2>
                    {investigations.map((inv) => (
                      <article key={inv.id}>
                        <b>{inv.name}</b> ·{" "}
                        {new Date(inv.savedAt).toLocaleString()}{" "}
                        <GenerationTag response={inv.response} />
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
              </div>
            )}
          </>
        )}
      </main>
      {view !== "home" && (
        <footer className="endplate">
          <button
            type="button"
            hidden={!tall}
            onClick={() => {
              heading.current?.focus({ preventScroll: true });
              window.scrollTo({
                top: 0,
                behavior:
                  motion &&
                  !window.matchMedia("(prefers-reduced-motion: reduce)").matches
                    ? "smooth"
                    : "instant",
              });
            }}
          >
            <svg
              width="16"
              height="16"
              viewBox="0 0 16 16"
              aria-hidden="true"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.5"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <path d="M3 8l5-5 5 5M8 3v11" />
            </svg>
            Back to top
          </button>
        </footer>
      )}
    </div>
  );
}
