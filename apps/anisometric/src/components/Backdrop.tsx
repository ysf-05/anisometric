import { useState } from "react";
import type { Vars } from "./ui";

const forms = [
  {
    side: "left",
    x: 205,
    y: 185,
    height: 395,
    radius: 170,
    lean: 25,
    twist: 0.7,
    slices: 9,
    vertices: 6,
  },
  {
    side: "right",
    x: 1250,
    y: 90,
    height: 440,
    radius: 160,
    lean: 40,
    twist: -1.15,
    slices: 11,
    vertices: 5,
  },
].map((form) => ({
  ...form,
  rings: Array.from({ length: form.slices }, (_, i) => {
    const t = i / (form.slices - 1);
    const radius = 24 + Math.sin(t * Math.PI) * form.radius;
    return Array.from({ length: form.vertices }, (_, j) => {
      const angle = (j * Math.PI * 2) / form.vertices + t * form.twist;
      return [
        form.x + Math.sin(t * Math.PI) * form.lean + Math.cos(angle) * radius,
        form.y + t * form.height + Math.sin(angle) * radius * 0.42,
      ];
    });
  }),
}));

export default function Backdrop({ motion = true }: { motion?: boolean }) {
  const [cursor, setCursor] = useState({ x: 0, y: 0, plane: "" });
  return (
    <div
      className="backdrop"
      data-plane={cursor.plane}
      data-motion={motion ? "on" : "off"}
      onPointerMove={(event) => {
        if (
          !motion ||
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
        {forms.map((form) => (
          <g
            key={form.side}
            className={`coordinate-plane coordinate-plane-${form.side}`}
          >
            <g className="coordinate-form">
              {form.rings.map((ring, i) => (
                <polygon
                  key={i}
                  points={ring.map((point) => point.join(",")).join(" ")}
                />
              ))}
              {Array.from({ length: form.vertices }, (_, j) => (
                <polyline
                  key={j}
                  className="form-spine"
                  points={form.rings.map((ring) => ring[j].join(",")).join(" ")}
                />
              ))}
              <polyline
                className="form-trace"
                pathLength="1"
                points={form.rings.map((ring) => ring[0].join(",")).join(" ")}
              />
            </g>
          </g>
        ))}
      </svg>
    </div>
  );
}
