import { Component, lazy, Suspense, useEffect, useId, useState } from "react";
import type { ReactNode } from "react";
import type { StructureDisplayState } from "../integration/structureDisplay";
import { displaySites, elementPalette, validateStructure } from "./model";
import type { CameraAction, Representation } from "./model";
import type { Theme } from "../brand";
const CrystalCanvas = lazy(() => import("./CrystalCanvas"));

class RendererBoundary extends Component<
  { children: ReactNode; onFailure: (reason: string) => void },
  { failed: boolean }
> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  componentDidCatch() {
    this.props.onFailure(
      "The local 3D module could not be loaded. The rest of the workspace is still available.",
    );
  }
  render() {
    return this.state.failed ? null : this.props.children;
  }
}

function useReducedMotion() {
  const [reduced, setReduced] = useState(
    () => window.matchMedia("(prefers-reduced-motion: reduce)").matches,
  );
  useEffect(() => {
    const media = window.matchMedia("(prefers-reduced-motion: reduce)");
    const change = () => setReduced(media.matches);
    media.addEventListener("change", change);
    return () => media.removeEventListener("change", change);
  }, []);
  return reduced;
}

export default function CrystalViewer({
  state,
  theme,
}: {
  state: StructureDisplayState;
  theme: Theme;
}) {
  const error = validateStructure(state);
  if (error)
    return (
      <div className="crystal-empty" role="alert">
        <span>INVALID STRUCTURAL DATA</span>
        <h3>Structure cannot be displayed.</h3>
        <p>{error}</p>
        <p>No replacement structure has been generated.</p>
      </div>
    );
  if (state.status === "unavailable")
    return (
      <div className="crystal-empty" role="status">
        <span>INDEPENDENT STRUCTURE REQUIRED</span>
        <h3>No verified structure available.</h3>
        <p>{state.reason}</p>
        <p>
          Composition-based predictions remain separate and do not determine a
          crystal.
        </p>
      </div>
    );
  return (
    <AvailableViewer
      key={JSON.stringify(state)}
      structure={state}
      theme={theme}
    />
  );
}

import { ElementFocus } from "../components/Specimen";
import { useContext } from "react";
function AvailableViewer({
  structure,
  theme,
}: {
  structure: Extract<StructureDisplayState, { status: "available" }>;
  theme: Theme;
}) {
  const id = useId();
  const reducedMotion = useReducedMotion();
  const [repeats, setRepeats] = useState<1 | 2>(2);
  const [representation, setRepresentation] = useState<Representation>("sites");
  const elements = [...new Set(structure.sites.map((s) => s.elementLabel))];
  const palette = elementPalette(elements);
  const [visible, setVisible] = useState(elements);
  const [selected, setSelected] = useState<number | null>(null);
  const [cellVisible, setCellVisible] = useState(true);
  const [autoRotate, setAutoRotate] = useState(false);
  const [expanded, setExpanded] = useState(false);
  const [failure, setFailure] = useState("");
  const [attempt, setAttempt] = useState(0);
  const [command, setCommand] = useState<{
    type: CameraAction;
    sequence: number;
  } | null>(null);
  const sites = displaySites(structure, repeats);
  const { symbol, choose, interactive } = useContext(ElementFocus);
  const highlight =
    symbol && elements.includes(symbol) && visible.includes(symbol)
      ? symbol
      : null;
  const picked = selected === null ? undefined : sites[selected];
  const act = (type: CameraAction) =>
    setCommand((previous) => ({
      type,
      sequence: (previous?.sequence ?? 0) + 1,
    }));
  useEffect(() => {
    if (!expanded) return;
    const escape = (event: KeyboardEvent) => {
      if (event.key !== "Escape" || event.defaultPrevented) return;
      event.preventDefault();
      setExpanded(false);
    };
    document.addEventListener("keydown", escape);
    return () => document.removeEventListener("keydown", escape);
  }, [expanded]);
  return (
    <div className={`crystal-viewer ${expanded ? "is-expanded" : ""}`}>
      <div className="crystal-toolbar">
        <div
          className="crystal-segment"
          role="group"
          aria-label="Atomic representation"
        >
          <button
            aria-pressed={representation === "sites"}
            onClick={() => setRepresentation("sites")}
          >
            Atomic sites
          </button>
          <button
            aria-pressed={representation === "wireframe"}
            title="Wireframe atomic sites, not bonds"
            onClick={() => setRepresentation("wireframe")}
          >
            Wireframe
          </button>
        </div>
        <div className="crystal-view-options">
          <label>
            <input
              type="checkbox"
              checked={cellVisible}
              onChange={(e) => setCellVisible(e.target.checked)}
            />{" "}
            Unit cells
          </label>
          <label className="crystal-repeat">
            <span className="sr-only">Supercell expansion</span>
            <select
              aria-label="Supercell expansion"
              value={repeats}
              onChange={(e) => {
                setSelected(null);
                setRepeats(Number(e.target.value) as 1 | 2);
              }}
            >
              <option value="1">1 × 1 × 1</option>
              <option value="2">2 × 2 × 2</option>
            </select>
          </label>
          <button
            className="crystal-icon-button"
            aria-label={
              expanded ? "Collapse crystal view" : "Expand crystal view"
            }
            aria-expanded={expanded}
            onClick={() => setExpanded(!expanded)}
          >
            {expanded ? "↙" : "↗"}
          </button>
        </div>
      </div>
      <div className="crystal-stage" aria-describedby={id}>
        {failure ? (
          <div className="crystal-empty" role="alert">
            <span>3D DISPLAY UNAVAILABLE</span>
            <h3>Keep investigating.</h3>
            <p>{failure}</p>
            <button
              onClick={() => {
                setFailure("");
                setAttempt(attempt + 1);
              }}
            >
              Retry 3D view
            </button>
          </div>
        ) : (
          <RendererBoundary key={attempt} onFailure={setFailure}>
            <Suspense
              fallback={
                <div className="crystal-empty" role="status">
                  Loading local 3D renderer…
                </div>
              }
            >
              <CrystalCanvas
                key={attempt}
                structure={structure}
                repeats={repeats}
                representation={representation}
                visible={visible}
                highlight={highlight}
                selected={selected}
                cellVisible={cellVisible}
                autoRotate={autoRotate}
                reducedMotion={reducedMotion}
                theme={theme}
                command={command}
                onSelect={setSelected}
                onFailure={setFailure}
              />
            </Suspense>
          </RendererBoundary>
        )}
        <div className="crystal-stage-label" aria-hidden="true">
          <span>
            {failure ? "CRYSTALLOGRAPHY" : "Drag to rotate · Select a site"}
          </span>
          <span>
            {repeats} × {repeats} × {repeats} / {sites.length} sites
          </span>
        </div>
      </div>
      {!failure && (
        <div
          className="crystal-camera"
          role="group"
          aria-label="Camera controls"
        >
          <div role="group" aria-label="Orbit">
            <button
              aria-label="Rotate left"
              title="Rotate left"
              onClick={() => act("left")}
            >
              ↶
            </button>
            <button
              aria-label="Rotate right"
              title="Rotate right"
              onClick={() => act("right")}
            >
              ↷
            </button>
          </div>
          <div role="group" aria-label="Zoom">
            <button
              aria-label="Zoom in"
              title="Zoom in"
              onClick={() => act("zoom-in")}
            >
              +
            </button>
            <button
              aria-label="Zoom out"
              title="Zoom out"
              onClick={() => act("zoom-out")}
            >
              −
            </button>
          </div>
          <div role="group" aria-label="Pan">
            <button
              aria-label="Pan left"
              title="Pan left"
              onClick={() => act("pan-left")}
            >
              ←
            </button>
            <button
              aria-label="Pan right"
              title="Pan right"
              onClick={() => act("pan-right")}
            >
              →
            </button>
          </div>
          <div role="group" aria-label="Reset and motion">
            <button
              aria-label="Reset camera"
              title="Reset camera"
              onClick={() => act("reset")}
            >
              ⌂
            </button>
            <button
              aria-label="Auto-rotation"
              title={
                reducedMotion
                  ? "Automatic rotation disabled by reduced motion"
                  : "Toggle automatic rotation"
              }
              disabled={reducedMotion}
              aria-pressed={autoRotate && !reducedMotion}
              onClick={() => setAutoRotate(!autoRotate)}
            >
              ⟳
            </button>
          </div>
        </div>
      )}
      {symbol && (
        <div className="site-link">
          <span role="status">
            {!elements.includes(symbol)
              ? "No matching " + symbol + " sites"
              : !highlight
                ? symbol + " sites hidden"
                : failure
                  ? symbol + " selected"
                  : sites.filter((s) => s.elementLabel === symbol).length +
                    " " +
                    symbol +
                    " sites highlighted"}
          </span>
          <button type="button" onClick={() => choose(null)}>
            Clear highlight
          </button>
        </div>
      )}
      <div
        className="crystal-legend"
        role="group"
        aria-label={
          interactive
            ? "Element highlights and visibility"
            : "Element visibility"
        }
      >
        {elements.map((element) => {
          const shown = visible.includes(element);
          const label = (
            <>
              <i
                data-element={element}
                data-colour={palette[element]}
                style={{ background: palette[element] }}
              />
              <b>{element}</b>
            </>
          );
          return (
            <div className="element-key" key={element} data-visible={shown}>
              {interactive && (
                <button
                  type="button"
                  aria-label={`Highlight ${element} sites`}
                  aria-pressed={symbol === element}
                  title={
                    symbol === element
                      ? "Clear highlight"
                      : `Highlight ${element} sites`
                  }
                  onClick={() => {
                    if (!shown && symbol !== element)
                      setVisible([...visible, element]);
                    choose(symbol === element ? null : element);
                  }}
                >
                  {label}
                </button>
              )}
              <button
                type="button"
                className="site-visibility"
                aria-pressed={shown}
                aria-label={`Show ${element} sites`}
                onClick={() => {
                  if (picked?.elementLabel === element) setSelected(null);
                  setVisible(
                    shown
                      ? visible.filter((s) => s !== element)
                      : [...visible, element],
                  );
                }}
              >
                {!interactive && label}
                <svg
                  aria-hidden="true"
                  width="16"
                  height="16"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="1.6"
                  strokeLinecap="round"
                >
                  <path d="M2 12Q12 -3 22 12Q12 27 2 12Z" />
                  <circle cx="12" cy="12" r="3" />
                  {!shown && <path d="M3 3L21 21" />}
                </svg>
                <span>{shown ? "Visible" : "Hidden"}</span>
              </button>
            </div>
          );
        })}
      </div>
      <details className="crystal-inspector">
        <summary>
          Atomic site inspector{" "}
          <span>
            {picked ? (
              <>
                <i
                  aria-hidden="true"
                  data-colour={palette[picked.elementLabel]}
                  style={{
                    display: "inline-block",
                    width: 9,
                    height: 9,
                    marginRight: 6,
                    borderRadius: "50%",
                    background: palette[picked.elementLabel],
                    boxShadow: "inset 0 0 0 1px rgb(0 0 0 / 0.18)",
                  }}
                />
                {`${picked.elementLabel} · site ${picked.sourceIndex + 1}`}
              </>
            ) : (
              `${structure.sites.length} sites / unit cell`
            )}
          </span>
        </summary>
        <div className="crystal-inspector-body">
          <label>
            Displayed atomic site
            <select
              aria-label="Inspect atomic site"
              value={selected ?? ""}
              onChange={(e) =>
                setSelected(
                  e.target.value === "" ? null : Number(e.target.value),
                )
              }
            >
              <option value="">Select a site</option>
              {sites.map((site, i) => (
                <option
                  key={i}
                  value={i}
                  disabled={!visible.includes(site.elementLabel)}
                >
                  {site.elementLabel} · site {site.sourceIndex + 1} · cell{" "}
                  {site.translation.join(",")}
                </option>
              ))}
            </select>
          </label>
          <p role="status">
            {picked
              ? `${picked.elementLabel}: fractional position (${picked.fractionalPosition.join(", ")}); cell translation (${picked.translation.join(", ")}); occupancy ${picked.occupancy}.`
              : "Select a site on the structure or from the list."}
          </p>
        </div>
      </details>
      <p id={id} className="sr-only">
        Experimental reference structure. Drag to orbit, scroll or pinch to
        zoom; right-drag or two-finger drag to pan. Use camera buttons or focus
        the canvas for keyboard controls.{" "}
        {reducedMotion
          ? "Reduced motion is active; automatic rotation is disabled."
          : "Automatic rotation is off by default."}
      </p>
    </div>
  );
}
