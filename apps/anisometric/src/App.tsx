import { lazy, Suspense } from "react";
import LiveApp from "./LiveApp";
const SyntheticApp = lazy(() => import("./SyntheticApp"));
/** Explicit activation only; no service failure can switch this boundary. */
export default function App() {
  return new URLSearchParams(location.search).get("mode") === "synthetic" ? (
    <Suspense fallback={<p>Loading synthetic development mode…</p>}>
      <SyntheticApp />
    </Suspense>
  ) : (
    <LiveApp />
  );
}
