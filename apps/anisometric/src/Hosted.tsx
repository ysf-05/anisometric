import React from "react";
import ReactDOM from "react-dom/client";
import "./styles.css";
import App from "./LiveApp";
import "./studio/studio.css";
import "./studio/instrument.css";
ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
