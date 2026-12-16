import { useId } from "react";
import "./PredictionInterval.css";
import { niceScale, scaleTickDecimals } from "./chartScale";

const SPECTRUM_STOPS = [
  { energy: 1.65, color: "#ff0000" },
  { energy: 2, color: "#ff8000" },
  { energy: 2.1, color: "#ffff00" },
  { energy: 2.3, color: "#00ff00" },
  { energy: 2.6, color: "#0000ff" },
  { energy: 3.1, color: "#8b00ff" },
  { energy: 3.26, color: "#6f00ff" },
].map(({ energy, color }) => ({
  offset: `${((energy - 1.65) / (3.26 - 1.65)) * 100}%`,
  color,
}));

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
    units === "K" ? 80 : 1,
  );
  const scale = niceScale(lower, upper);
  const span = scale.max - scale.min;
  const x = (value: number) => 24 + ((value - scale.min) / span) * 352;
  const spectrumStart = Math.max(scale.min, 1.65);
  const spectrumEnd = Math.min(scale.max, 3.26);
  const hasVisibleBand = units === "eV" && spectrumStart < spectrumEnd;
  const spectrumId = useId();
  const tickDecimals = scaleTickDecimals(scale.ticks);
  const tickText = (tick: number) => tick.toFixed(tickDecimals);
  return (
    <figure className="investigation-interval">
      <svg
        viewBox="0 0 400 116"
        role="img"
        aria-label={`${description} Predicted value ${point} ${units}. ${interval ? `Nominal ${interval.level * 100}% prediction interval ${interval.lower} to ${interval.upper} ${units}.` : "No compatible prediction interval supplied."} ${corrected !== null ? `Separate related-material adjustment ${corrected} ${units}; it does not inherit the interval.` : ""}`}
      >
        {hasVisibleBand && (
          <defs>
            <linearGradient
              id={spectrumId}
              gradientUnits="userSpaceOnUse"
              x1={x(1.65)}
              x2={x(3.26)}
              y1="0"
              y2="0"
            >
              {SPECTRUM_STOPS.map(({ offset, color }) => (
                <stop key={offset} offset={offset} stopColor={color} />
              ))}
            </linearGradient>
          </defs>
        )}
        <path className="chart-axis" d="M24 80H376" />
        {scale.ticks.map((tick) => (
          <path key={tick} className="chart-axis" d={`M${x(tick)} 77v6`} />
        ))}
        <g aria-hidden="true">
          {hasVisibleBand && (
            <>
              <rect
                className="visible-spectrum-band"
                x={x(spectrumStart)}
                y="89"
                width={x(spectrumEnd) - x(spectrumStart)}
                height="7"
                fill={`url(#${spectrumId})`}
              />
              <text
                className="interval-context-label"
                x={(x(spectrumStart) + x(spectrumEnd)) / 2}
                y="108"
                textAnchor="middle"
              >
                visible light
              </text>
            </>
          )}
          {units === "K" &&
            [4.2, 77].map((temperature) => (
              <g key={temperature}>
                <path
                  className="interval-reference-line"
                  d={`M${x(temperature)} 14v68`}
                />
                <text
                  className="interval-context-label"
                  x={x(temperature) + 4}
                  y={temperature === 4.2 ? 20 : 32}
                >
                  {temperature === 4.2 ? "liquid helium" : "liquid nitrogen"}
                </text>
              </g>
            ))}
        </g>
        {interval && (
          <>
            <text
              className="interval-context-label"
              aria-hidden="true"
              x={Math.max(25, Math.min(375, x(point)))}
              y="11"
              textAnchor={
                x(point) > 335 ? "end" : x(point) < 65 ? "start" : "middle"
              }
              fill="currentColor"
              fontSize="11"
            >
              {point.toFixed(2)} {units}
            </text>
            {x(interval.upper) - x(interval.lower) > 65 &&
              [interval.lower, interval.upper].map((end, i) => (
                <text
                  className="interval-context-label"
                  aria-hidden="true"
                  key={i}
                  x={x(end)}
                  y="65"
                  textAnchor="middle"
                  fill="var(--muted)"
                  fontSize="11"
                >
                  {end.toFixed(2)}
                </text>
              ))}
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
        {scale.ticks.map((tick) => (
          <span key={tick}>{tickText(tick)}</span>
        ))}
      </div>
      <figcaption>
        <span>● Predicted value ({units})</span>
        {interval && <span>━ Prediction interval</span>}
        {corrected !== null && <span>◇ Related-material adjustment</span>}
        {hasVisibleBand && (
          <span>
            Rainbow strip: photon energies of visible light (1.65–3.26 eV), for
            orientation.
          </span>
        )}
        {units === "K" && (
          <span>
            Dashed lines: liquid-helium (4.2 K) and liquid-nitrogen (77 K)
            temperatures, for orientation.
          </span>
        )}
      </figcaption>
    </figure>
  );
}
