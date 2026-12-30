/** A caution beside the band-gap estimate when it leans on a database entry that looks wrong. */
import { useEffect, useState } from "react";
import { loadProfile } from "../../data/atlas";

export default function SuspectRecord({ formula }: { formula: string }) {
  const [found, setFound] = useState<{ formula: string; text: string }>();
  useEffect(() => {
    let live = true;
    // The profile below makes the same request, so this one is shared, not repeated.
    loadProfile(formula).then(
      (p) => {
        const text = p.warnings.find(
          (w) => w.code === "suspect_record",
        )?.message;
        if (live && text) setFound({ formula, text });
      },
      () => {},
    );
    return () => {
      live = false;
    };
  }, [formula]);
  if (found?.formula !== formula) return null;
  return (
    <div className="suspect-record" role="status">
      <b>This estimate may be wrong.</b> {found.text}
    </div>
  );
}
