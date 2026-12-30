import { useEffect, useState } from "react";
import { Button } from "./ui";

/** Copies a link, or shows it for copying by hand where the clipboard is blocked. */
export default function CopyLink({ url }: { url: string }) {
  const [state, setState] = useState<"idle" | "copied" | "manual">("idle");
  useEffect(() => setState("idle"), [url]);
  useEffect(() => {
    if (state !== "copied") return;
    const timer = setTimeout(() => setState("idle"), 2500);
    return () => clearTimeout(timer);
  }, [state]);
  return (
    <>
      <Button
        kind="ghost"
        onClick={() =>
          navigator.clipboard?.writeText(url).then(
            () => setState("copied"),
            () => setState("manual"),
          ) ?? setState("manual")
        }
      >
        {state === "copied" ? "Link copied" : "Copy link"}
      </Button>
      {state === "manual" && (
        <input
          className="copy-link"
          readOnly
          value={url}
          aria-label="Link to this material"
          onFocus={(e) => e.target.select()}
        />
      )}
    </>
  );
}
