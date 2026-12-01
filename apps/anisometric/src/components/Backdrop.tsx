import { useState } from "react";
import type { Vars } from "./ui";

export default function Backdrop() {
  const [cursor, setCursor] = useState({ x: 0, y: 0, plane: "" });
  return (
    <div
      className="backdrop"
      data-plane={cursor.plane}
      onPointerMove={(event) => {
        if (
          event.pointerType !== "mouse" ||
          window.matchMedia("(prefers-reduced-motion: reduce)").matches
        )
          return;
        const rect = event.currentTarget.getBoundingClientRect();
        const x = (event.clientX - rect.left) / rect.width - 0.5;
        const y = (event.clientY - rect.top) / rect.height - 0.5;
        setCursor({ x, y, plane: x < 0 ? "left" : "right" });
      }}
      onPointerLeave={() => setCursor({ x: 0, y: 0, plane: "" })}
      style={
        {
          "--pointer-x": `${cursor.x * 12}px`,
          "--pointer-y": `${cursor.y * 10}px`,
        } as Vars
      }
    >
      <svg
        className="coordinate-mesh"
        viewBox="0 0 1440 760"
        preserveAspectRatio="xMidYMid slice"
        aria-label="Abstract unequal-coordinate branding; not material structure, scientific data or a prediction landscape"
        role="img"
      >
        <defs>
          <radialGradient id="coordinateOpening">
            <stop offset=".3" stopColor="black" />
            <stop offset="1" stopColor="white" />
          </radialGradient>
          <mask id="coordinateFrame">
            <rect width="1440" height="760" fill="url(#coordinateOpening)" />
          </mask>
        </defs>
        <g className="coordinate-grid" mask="url(#coordinateFrame)">
          {Array.from({ length: 14 }, (_, i) => (
            <path
              key={`r${i}`}
              d={`M-160 ${170 + i * 67} 1600 ${-290 + i * 67}`}
            />
          ))}
          {Array.from({ length: 12 }, (_, i) => (
            <path
              key={`c${i}`}
              d={`M${-500 + i * 180} 800 ${250 + i * 130} -40`}
            />
          ))}
        </g>
        <g className="coordinate-plane coordinate-plane-left">
          <path d="M-50 660 220 160 420 530-50 660 224 390 220 160M224 390 420 530" />
          <path className="plane-seam" d="M224 390 320 353M224 390 93 394" />
          <circle cx="224" cy="390" r="4" />
        </g>
        <g className="coordinate-plane coordinate-plane-right">
          <path d="m1090 255 235-185 95 400-330-215 226 58 9-243m-9 243 104 157" />
          <path className="plane-seam" d="m1316 313-100 47m100-47 48-85" />
          <circle cx="1316" cy="313" r="4" />
        </g>
      </svg>
      <p className="backdrop-caption">
        ABSTRACT COORDINATE BRANDING
        <span>NOT MATERIAL STRUCTURE OR PREDICTION DATA</span>
      </p>
    </div>
  );
}
