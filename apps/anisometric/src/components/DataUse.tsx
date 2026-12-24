import { useId } from "react";
import { Icon } from "./ui";

/** Shared disclosure at hosted input points. The local app sends no data here. */
export default function DataUse({ landing = false }: { landing?: boolean }) {
  const id = useId();
  if (!import.meta.env.VITE_HOSTED) return null;
  return (
    <>
      <button
        className={landing ? "button ghost data-use-link" : "data-use-link"}
        type="button"
        popoverTarget={id}
        aria-haspopup="dialog"
      >
        <svg
          aria-hidden="true"
          width="15"
          height="15"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.7"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <rect x="5" y="10" width="14" height="11" rx="3" />
          <path d="M8 10V7a4 4 0 0 1 8 0v3M12 14v3" />
        </svg>
        <span>Data use</span>
      </button>
      <span
        id={id}
        popover="auto"
        role="dialog"
        aria-label="Data use"
        className="data-use-note"
      >
        <button
          type="button"
          className="icon-button"
          aria-label="Close data use"
          popoverTarget={id}
          popoverTargetAction="hide"
        >
          <Icon name="close" size={17} />
        </button>
        <strong>Data use</strong>
        <span>
          Submit public data only. Cloudflare and Modal process formulas,
          candidate lists and uploaded CIFs.
        </span>
        <span>
          Structure searches may send a formula to the Crystallography Open
          Database (COD). You can disable external searches in the structure
          viewer.
        </span>
        <span>
          Cloudflare measures visits and performance. Daily usage totals exclude
          formulas, uploaded files and prediction values.
        </span>
        <span>
          Saved projects stay in this browser. Export a backup to move them to
          another device.
        </span>
      </span>
    </>
  );
}
