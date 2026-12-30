import { Component, Fragment } from "react";
import type { ErrorInfo, ReactNode } from "react";

/** Last line of defence: a render failure shows a recoverable message instead
 * of an empty page. The autosaved session draft is left in place. */
export default class RootBoundary extends Component<
  { children: ReactNode },
  { failed: boolean; attempt: number }
> {
  state = { failed: false, attempt: 0 };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("Anisometric could not display this view.", error, info);
  }
  render() {
    if (!this.state.failed)
      return (
        <Fragment key={this.state.attempt}>{this.props.children}</Fragment>
      );
    return (
      <main className="root-failure" role="alert">
        <h1>Something went wrong displaying this page.</h1>
        <p>
          Anisometric hit an unexpected problem and stopped rather than show an
          unreliable result. Your saved projects are unaffected.
        </p>
        <div className="root-failure-actions">
          <button
            type="button"
            onClick={() => {
              if (location.hash) history.replaceState(null, "", "#home");
              this.setState((s) => ({ failed: false, attempt: s.attempt + 1 }));
            }}
          >
            Reset and return home
          </button>
          <button type="button" onClick={() => location.reload()}>
            Reload page
          </button>
        </div>
      </main>
    );
  }
}
