import { useEffect, useState } from "react";
import type { Theme, Accent } from "../brand";
import { defaultRecipe } from "../data/projects";
import { live, outputs, materialKey, failureText } from "../data/live";
import type {
  PredictionResponse,
  RegistryResponse,
  SavedMaterial,
} from "../data/live";
import LiveDiscovery, { createLiveSession } from "./LiveDiscovery";
import LiveAnalysis from "./LiveAnalysis";
import MaterialComparison from "./MaterialComparison";

export function ExamplePair({ response }: { response: PredictionResponse }) {
  const investigations = response.results.map((row) => ({
    id: String(row.row_index),
    name: row.original_formula!,
    savedAt: "",
    response,
    rowIndex: row.row_index,
  }));
  return (
    <MaterialComparison
      example
      investigations={investigations}
      selections={investigations.map((i) => i.id)}
      structures={{}}
      shortlist={{}}
      onSelections={() => {}}
      onShortlist={() => {}}
      onInspect={() => {}}
    />
  );
}

export function useExamplePrediction(
  registry: RegistryResponse,
  kind: "pair" | "zinc" | "none",
  level: 0.8 | 0.9 | 0.95 = 0.9,
) {
  const [result, setResult] = useState<{
    key: string;
    response?: PredictionResponse;
    error?: string;
  }>();
  const [attempt, retry] = useState(0);
  const key = [kind, level, attempt].join("/");
  useEffect(() => {
    if (kind === "none") return;
    const spec = registry.properties.find(
      (p) => p.property_id === "experimental_bandgap_eV",
    )!;
    const formulas = kind === "pair" ? ["GaAs", "GaN"] : ["ZnO"];
    const controller = new AbortController();
    // Strict Mode replays effect setup. Cancel before dispatching a duplicate POST.
    const timer = setTimeout(
      () =>
        void live
          .predict(
            {
              property_id: "experimental_bandgap_eV",
              model_version: spec.model_version,
              requested_outputs: outputs(spec),
              interval_level: level,
              candidates: formulas.map((formula, i) => ({
                formula,
                user_id: String(i),
              })),
            },
            controller.signal,
          )
          .then((response) => {
            if (controller.signal.aborted) return;
            const invalid = response.results.find((r) => r.error || !r.point);
            if (invalid || response.results.length !== formulas.length)
              throw new Error(
                invalid?.error?.message ?? "Incomplete prediction.",
              );
            setResult({ key, response });
          })
          .catch((e) => {
            if (!controller.signal.aborted)
              setResult({ key, error: failureText(e) });
          }),
      0,
    );
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [registry, kind, key, level]);
  return {
    ...(result?.key === key ? result : {}),
    retry: () => retry((i) => i + 1),
  };
}

// The example owns its session and selections. No project, save or population
// callbacks cross this boundary, including when a request resolves after exit.
export default function Example({
  kind,
  registry,
  theme,
  accent,
}: {
  kind: "example-solar" | "example-compare";
  registry: RegistryResponse;
  theme: Theme;
  accent: Accent;
}) {
  const [session, setSession] = useState(() => ({
    ...createLiveSession(),
    text: "CdTe\nGaAs\nInP\nCuInSe2\nCdSe\nZnTe\nAlSb\nGaSe",
    range: [1.1, 1.8] as [number, number],
  }));
  const [recipe, setRecipe] = useState(defaultRecipe);
  const [list, setList] = useState<Record<string, SavedMaterial>>({});
  const [inspect, setInspect] = useState<SavedMaterial>();
  const pair = kind === "example-compare";
  const { response, error, retry } = useExamplePrediction(
    registry,
    pair ? "pair" : "none",
  );
  function toggle(r: PredictionResponse, row: SavedMaterial["row"]) {
    const id = materialKey(r, row);
    setList((prev) => {
      const next = { ...prev };
      if (next[id]) delete next[id];
      else next[id] = { response: r, row };
      return next;
    });
  }
  return (
    <>
      <div className="project-status">
        Temporary example · changes stay here.{" "}
        <a href={pair ? "#compare" : "#discover"}>Exit example</a>
      </div>
      {pair ? (
        <>
          <h1>GaAs and GaN · band gaps</h1>
          {response ? (
            <ExamplePair response={response} />
          ) : error ? (
            <p role="alert">
              {error} <button onClick={retry}>Retry</button>
            </p>
          ) : (
            <p role="status">Predicting both materials…</p>
          )}
        </>
      ) : inspect ? (
        <>
          <button
            className="button secondary"
            onClick={() => setInspect(undefined)}
          >
            Back to example
          </button>
          <LiveAnalysis
            theme={theme}
            accent={accent}
            response={inspect.response}
            row={inspect.row}
            offline
            added={!!list[materialKey(inspect.response, inspect.row)]}
            onShortlist={() => toggle(inspect.response, inspect.row)}
          />
        </>
      ) : (
        <LiveDiscovery
          recipe={recipe}
          setRecipe={setRecipe}
          session={session}
          setSession={setSession}
          registry={registry}
          shortlist={list}
          onShortlist={toggle}
          onAnalyse={(response, row) => setInspect({ response, row })}
        />
      )}
    </>
  );
}
