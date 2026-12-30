import { Component, lazy, Suspense } from "react";
import type { ReactNode } from "react";

const loadExplorer = () => import("./LiveExplore");
const loadReader = () => import("./research/ResearchExperience");
const loadAtlas = () => import("./atlas/AtlasExplorer");
const loadProfile = () => import("./atlas/MaterialProfile");
const Explorer = lazy(loadExplorer);
const Atlas = lazy(loadAtlas);
const Profile = lazy(loadProfile);
const Reader = lazy(loadReader);

// Only fetch code on intent. Do not mount workspaces, send inputs or
// record visits until navigation. The normal boundary handles failed loads.
function prepare(load: () => Promise<unknown>) {
  const connection = (
    navigator as Navigator & { connection?: { saveData?: boolean } }
  ).connection;
  if (!connection?.saveData) void load().catch(() => {});
}
export const prepareExplorer = () => prepare(loadExplorer);
export const prepareAtlas = () => prepare(loadAtlas);
export const prepareReader = () => prepare(loadReader);

class WorkspaceBoundary extends Component<
  { name: string; children: ReactNode },
  { failed: boolean }
> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    if (this.state.failed)
      return (
        <section role="alert" className="workspace-intro">
          <div>
            <h1>{this.props.name} couldn’t load</h1>
            <p>
              Try opening this workspace again. Save any project changes before
              reloading the page.
            </p>
            <a href="#home">Return home</a>
          </div>
        </section>
      );
    return (
      <Suspense fallback={<p role="status">Loading {this.props.name}…</p>}>
        {this.props.children}
      </Suspense>
    );
  }
}

export function ResearchWorkspace(props: React.ComponentProps<typeof Reader>) {
  return (
    <WorkspaceBoundary name="Research">
      <Reader {...props} />
    </WorkspaceBoundary>
  );
}
export function LiveExplore(props: React.ComponentProps<typeof Explorer>) {
  return (
    <WorkspaceBoundary name="Explore">
      <Explorer {...props} />
    </WorkspaceBoundary>
  );
}
export function AtlasExplorer(props: React.ComponentProps<typeof Atlas>) {
  return (
    <WorkspaceBoundary name="Explore">
      <Atlas {...props} />
    </WorkspaceBoundary>
  );
}
export function MaterialProfile(props: React.ComponentProps<typeof Profile>) {
  return (
    <WorkspaceBoundary name="The material profile">
      <Profile {...props} />
    </WorkspaceBoundary>
  );
}
