import { useState } from "react";

const key = "anisometric.notes." + location.pathname;
export function ReviewNotebook() {
  const [draft, edit] = useState(() => {
    try {
      return localStorage.getItem(key) ?? "";
    } catch {
      return "";
    }
  });
  const [message, status] = useState("");
  return (
    <div className="review-notes">
      <details>
        <summary>Study sources</summary>
        <ul className="d-list">
          <li>
            Matbench experimental band gaps (matbench_expt_gap) · Zhuo, Mansouri
            Tehrani and Brgoch, 2018.
          </li>
          <li>UCI Superconductivity Data · Hamidieh, 2018.</li>
        </ul>
        <p className="rnote">Independent study. No peer review to date.</p>
      </details>
      <details>
        <summary>Research notes</summary>
        <p>Anyone using this browser profile can read these notes.</p>
        <label>
          Observations
          <textarea
            rows={5}
            value={draft}
            maxLength={8000}
            onChange={(e) => {
              edit(e.target.value);
              status("Unsaved changes");
            }}
          />
        </label>
        <button
          className="button secondary"
          onClick={() => {
            try {
              if (draft) localStorage.setItem(key, draft);
              else localStorage.removeItem(key);
              status(draft ? "Saved in this browser" : "Notes cleared");
            } catch {
              status("Storage blocked. Copy your text before leaving.");
            }
          }}
        >
          Save locally
        </button>{" "}
        <span role="status">{message}</span>
      </details>
    </div>
  );
}
