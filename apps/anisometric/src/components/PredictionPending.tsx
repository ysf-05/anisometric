import { useEffect, useState } from "react";
import { Button } from "./ui";

/** Placeholder for a prediction in flight: the result layout as a skeleton,
 * elapsed time once the wait is noticeable, and a way out. */
export default function PredictionPending({
  slowStart,
  onCancel,
}: {
  slowStart: boolean;
  onCancel: () => void;
}) {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    const started = Date.now();
    const timer = setInterval(
      () => setSeconds(Math.floor((Date.now() - started) / 1000)),
      1000,
    );
    return () => clearInterval(timer);
  }, []);
  return (
    <div className="prediction-pending">
      <p role="status" className="loading-line">
        Calculating prediction…
        {slowStart &&
          " The first request after a break can take up to a minute."}
      </p>
      <div className="prediction-pending-actions">
        <span aria-hidden="true">
          {seconds >= 3
            ? `${slowStart && seconds >= 8 ? "Waking the model" : "Still working"} · ${seconds} s`
            : ""}
        </span>
        <Button onClick={onCancel}>Cancel</Button>
      </div>
      <div className="prediction-skeleton" aria-hidden="true">
        <i className="skeleton-title" />
        <i className="skeleton-value" />
        <i className="skeleton-track" />
        <i className="skeleton-line" />
        <i className="skeleton-line short" />
      </div>
    </div>
  );
}
