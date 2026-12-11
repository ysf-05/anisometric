/** Explicit synthetic design infrastructure. No scientific/project/provider HTTP calls. */
import { useState } from "react";
import { createRoot } from "react-dom/client";
import Projects from "./components/Projects";
import MaterialComparison from "./components/MaterialComparison";
import { fixtures } from "./data/adapter";
import { createLiveSession } from "./components/LiveDiscovery";
import {
  defaultRecipe,
  defaultExploration,
  pack,
  unpack,
} from "./data/projects";
import type { Project, ResearchState } from "./data/projects";
import type { projectCall } from "./data/projects";
import { Button } from "./components/ui";
import "./styles.css";
import "./components/projects.css";
const demoInvestigations = ["ZnO", "GaAs"].map((formula, i) => ({
  id: `synthetic-${i}`,
  name: formula + " (synthetic)",
  savedAt: "2026-12-04T12:00:00Z",
  response: fixtures.predictions[formula],
  rowIndex: 0,
}));
const initial: ResearchState = {
  version: 1,
  notes:
    "Synthetic design content only. No experiments or model outputs generated here.",
  investigations: demoInvestigations,
  structures: {},
  shortlistName: "Preview shortlist",
  lists: {},
  shortlist: {},
  recipe: defaultRecipe(),
  exploration: defaultExploration(),
  formula: "",
  property: "experimental_bandgap_eV",
  response: null,
  analysisIndex: 0,
  discoverySession: createLiveSession(),
  exploreSource: "investigate",
  populations: [],
  comparisons: demoInvestigations.map((v) => v.id),
};
const records = new Map<string, Project>();
const demoClient: typeof projectCall = async <T,>(
  route: string,
  body: unknown,
  text = false,
) => {
  const b = body as Record<string, any>;
  let result: unknown;
  void text;
  if (route === "list") result = { projects: [...records.values()] };
  else if (route === "create" || route === "import" || route === "recovery") {
    const p: Project = {
      id: crypto.randomUUID(),
      name: b.name ?? b.package?.name ?? "Synthetic imported project",
      revision: 1,
      created: 1796385600,
      updated: 1796385600,
      archived: 0,
      origin: "imported_unverified",
      document: b.document ?? b.package?.document,
    };
    records.set(p.id, p);
    result = p;
  } else {
    const p = records.get(b.id);
    if (!p) throw new Error("Synthetic preview: create a project first.");
    if (route === "save") p.document = b.document;
    if (route === "rename") p.name = b.name;
    if (route === "archive" || route === "restore")
      p.archived = Number(route === "archive");
    if (["save", "rename", "archive", "restore"].includes(route)) p.revision++;
    if (route === "summary")
      result =
        "# SYNTHETIC DESIGN PREVIEW\nInvented fixture values, not scientific evidence.\n";
    else if (route === "export")
      result = {
        contract: "synthetic-design-project-not-importable",
        name: p.name,
        document: p.document,
        qualification:
          "Synthetic design preview only; never import as scientific evidence.",
      };
    else result = structuredClone(p);
  }
  return result as T;
};
function Preview() {
  const [state, setState] = useState(initial),
    [active, setActive] = useState<Project | null>(null),
    [view, setView] = useState("projects"),
    [failure, setFailure] = useState(false);
  return (
    <div className="app mode-synthetic research-preview">
      <div className="fixture-banner">
        <b>
          SYNTHETIC DESIGN PREVIEW — invented values, not scientific evidence.
        </b>{" "}
        Memory-only; no backend, model, provider or real project access. Reload
        resets it.
      </div>
      <header className="app-header">
        <b className="wordmark">anisometric.</b>
        <nav>
          <Button onClick={() => setView("projects")}>Projects</Button>
          <Button onClick={() => setView("compare")}>Comparison</Button>
          <Button
            onClick={() =>
              (document.documentElement.dataset.theme =
                document.documentElement.dataset.theme === "dark"
                  ? "light"
                  : "dark")
            }
          >
            Toggle appearance
          </Button>
          <Button onClick={() => setFailure(!failure)}>
            Toggle unavailable state
          </Button>
        </nav>
      </header>
      <main className="workspace">
        {view === "projects" ? (
          <Projects
            state={state}
            active={active}
            dirty={true}
            client={
              failure
                ? async () => {
                    throw new Error(
                      "Synthetic unavailable state: draft retained.",
                    );
                  }
                : demoClient
            }
            onActive={setActive}
            onOpen={(p, s) => {
              setActive(p);
              setState(s);
            }}
            onReset={() => {
              setActive(null);
              setState(initial);
            }}
            onNotes={(notes) => setState((s) => ({ ...s, notes }))}
          />
        ) : (
          <MaterialComparison
            investigations={state.investigations}
            shortlist={state.shortlist}
            selections={state.comparisons}
            onSelections={(comparisons) =>
              setState((s) => ({ ...s, comparisons }))
            }
            structures={state.structures}
            onInspect={() => setView("projects")}
            onShortlist={(response, row) =>
              setState((s) => ({
                ...s,
                shortlist: {
                  ...s.shortlist,
                  [row.canonical_id!]: { response, row },
                },
              }))
            }
          />
        )}
        <p className="micro-copy">
          Synthetic component fixture roundtrip: {unpack(pack(state)).version}.
          Original general design preview remains at{" "}
          <a href="/?mode=synthetic">?mode=synthetic</a>; verified
          structure-display harness at{" "}
          <a href="/crystal-preview.html">crystal-preview.html</a>.
        </p>
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<Preview />);
