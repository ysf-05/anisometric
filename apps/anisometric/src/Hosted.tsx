import React from "react";
import ReactDOM from "react-dom/client";
import "./styles.css";
import App from "./LiveApp";
import "./studio/studio.css";
import "./studio/instrument.css";
import "./studio/polish.css";
import RootBoundary from "./components/RootBoundary";
ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <RootBoundary>
      <App />
    </RootBoundary>
  </React.StrictMode>,
);
