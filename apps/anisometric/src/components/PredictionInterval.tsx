import "./PredictionInterval.css";

export default function PredictionInterval({
  point,
  corrected,
  interval,
  units,
  description,
}: {
  point: number;
  corrected: number | null;
  interval?: { lower: number; upper: number; level: number };
  units: string;
  description: string;
}) {
  const lower = Math.min(
    0,
    point,
    corrected ?? point,
    interval?.lower ?? point,
  );
  const upper = Math.max(
    1,
    point,
    corrected ?? point,
    interval?.upper ?? point,
  );
  const span = upper - lower;
  const x = (value: number) => 24 + ((value - lower) / span) * 352;
  return (
    <figure className="investigation-interval">
      <svg
        viewBox="0 0 400 116"
        role="img"
        aria-label={`${description} Predicted value ${point} ${units}. ${interval ? `Nominal ${interval.level * 100}% prediction interval ${interval.lower} to ${interval.upper} ${units}.` : "No compatible prediction interval supplied."} ${corrected !== null ? `Separate related-material adjustment ${corrected} ${units}; it does not inherit the interval.` : ""}`}
      >
        <path className="chart-axis" d="M24 80H376" />
        {[0, 1, 2, 3, 4].map((n) => (
          <path key={n} className="chart-axis" d={`M${24 + n * 88} 77v6`} />
        ))}
        {interval && (
          <>
            <rect
              className="interval-fill"
              x={x(interval.lower)}
              y="24"
              width={x(interval.upper) - x(interval.lower)}
              height="24"
            />
            <path
              className="interval-stroke"
              d={`M${x(interval.lower)} 36H${x(interval.upper)}M${x(interval.lower)} 24v24M${x(interval.upper)} 24v24`}
            />
          </>
        )}
        <path className="point-line" d={`M${x(point)} 16v40`} />
        <circle className="base-point" cx={x(point)} cy="36" r="5" />
        {corrected !== null && (
          <path
            className="corrected-point"
            d={`M${x(corrected)} 88l6 6-6 6-6-6Z`}
          />
        )}
      </svg>
      <div className="investigation-interval-ticks" aria-hidden="true">
        {[0, 1, 2, 3, 4].map((n) => (
          <span key={n}>{(lower + (span * n) / 4).toPrecision(3)}</span>
        ))}
      </div>
      <figcaption>
        <span>● Predicted value ({units})</span>
        {interval && <span>━ Prediction interval</span>}
        {corrected !== null && <span>◇ Related-material adjustment</span>}
      </figcaption>
    </figure>
  );
}
