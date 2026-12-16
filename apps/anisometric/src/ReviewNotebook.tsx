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
    <details className="review-notes">
      <summary>Research notes</summary>
      <p>
        Notes stay in this browser profile. Anyone using this profile can read
        them. Avoid sensitive information.
      </p>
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
  );
}
