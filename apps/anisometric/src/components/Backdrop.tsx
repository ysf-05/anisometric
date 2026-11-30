import { useState } from "react";
import type { Vars } from "./ui";
/** Abstract identity graphic: the geometry is authored, never a material representation. */
export default function Backdrop() {
  const [cursor, setCursor] = useState({ x: 0, y: 0 });
  const nodes = Array.from({ length: 70 }, (_, i) => {
    const col = i % 10,
      row = Math.floor(i / 10);
    return {
      x: 85 + col * 66 + row * 20,
      y: 370 - row * 43 + Math.sin(col * 0.48 + row * 0.55) * 48 - col * 10,
    };
  });
  return (
    <div
      className="backdrop"
      onPointerMove={(event) => {
        const r = event.currentTarget.getBoundingClientRect();
        setCursor({
          x: (event.clientX - r.left) / r.width - 0.5,
          y: (event.clientY - r.top) / r.height - 0.5,
        });
      }}
      onPointerLeave={() => setCursor({ x: 0, y: 0 })}
      style={
        {
          "--pointer-x": `${cursor.x * 12}px`,
          "--pointer-y": `${cursor.y * 12}px`,
        } as Vars
      }
    >
      <svg
        className="coordinate-mesh"
        viewBox="0 0 900 610"
        aria-label="Abstract asymmetric coordinate lattice; brand graphic, not scientific data"
        role="img"
      >
        <defs>
          <radialGradient id="latticeFade">
            <stop stopColor="white" offset=".35" />
            <stop stopColor="black" offset="1" />
          </radialGradient>
          <mask id="meshMask">
            <rect width="900" height="610" fill="url(#latticeFade)" />
          </mask>
        </defs>
        <g className="mesh-axes">
          <path d="M55 485 815 352M136 535 757 69M488 558 441 26" />
          <path d="m805 349 10 3-8 7M749 71l8-2-1 9M437 33l4-7 5 8" />
          <text x="820" y="359">
            δ₁
          </text>
          <text x="766" y="65">
            δ₂
          </text>
          <text x="430" y="20">
            δ₃
          </text>
        </g>
        <g mask="url(#meshMask)">
          {nodes.map((point, i) => (
            <g key={i}>
              {i % 10 < 9 && (
                <path
                  className="mesh-line"
                  d={`M${point.x} ${point.y} L${nodes[i + 1].x} ${nodes[i + 1].y}`}
                />
              )}
              {i < 60 && (
                <>
                  <path
                    className="mesh-line"
                    d={`M${point.x} ${point.y} L${nodes[i + 10].x} ${nodes[i + 10].y}`}
                  />
                  {i % 10 < 9 && (
                    <path
                      className="mesh-diagonal"
                      d={`M${point.x} ${point.y} L${nodes[i + 11].x} ${nodes[i + 11].y}`}
                    />
                  )}
                </>
              )}
              <circle
                className={`mesh-point ${[14, 27, 44, 52].includes(i) ? "featured" : ""}`}
                cx={point.x}
                cy={point.y}
                r={[14, 27, 44, 52].includes(i) ? 4 : 1.7}
              />
            </g>
          ))}
        </g>
        <g className="mesh-focus">
          <path
            d={`M${nodes[27].x} ${nodes[27].y} V486M${nodes[27].x} 486l-7-5m7 5 7-5`}
          />
          <circle cx={nodes[27].x} cy={nodes[27].y} r="17" />
          <circle cx={nodes[27].x} cy={nodes[27].y} r="38" />
          <text x={nodes[27].x + 24} y={nodes[27].y - 15}>
            representation / 03
          </text>
        </g>
      </svg>
      <span className="backdrop-caption">
        ABSTRACT COORDINATE STUDY <span>NOT MATERIAL DATA</span>
      </span>
    </div>
  );
}
