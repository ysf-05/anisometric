import { Component, lazy, Suspense } from "react";
import type { ReactNode } from "react";

const Explorer = lazy(() => import("./LiveExplore"));
const Reader = lazy(() => import("./research/ResearchExperience"));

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
