import { useState } from "react";
import { gaps } from "../../data/reviewed.json";
import { Evidence } from "./Evidence";

const deltaPosition = (v: number) => (100 * (v + 0.2)) / 0.25;
export default function WindowComparison() {
  const [reported, setReported] = useState(false);
  const row = reported ? gaps.reported_window : gaps.O0_predicted_window_fixed;
  return (
    <div className="window-study">
      <p className="eyebrow">Selection and evaluation</p>
      <h3>Which materials are we measuring?</h3>
      <p>Keep the gap range fixed. Change which values decide who gets in.</p>
      <div
        className="selection-range"
        aria-label="Inclusive band-gap selection from 0.8 to 2.5 electronvolts"
      >
        <span>0</span>
        <strong>0.8 – 2.5 eV</strong>
        <span>4 eV</span>
      </div>
      <div
        role="group"
        aria-label="Choose the selection rule"
        className="window-switch"
      >
        <button aria-pressed={!reported} onClick={() => setReported(false)}>
          Predicted in range
        </button>
        <button aria-pressed={reported} onClick={() => setReported(true)}>
          Reported in range
        </button>
      </div>
      <div aria-live="polite" aria-atomic="true">
        <p>
          <b>{row.n} compositions per repeat on average.</b>{" "}
          {reported
            ? "Choose by reported gaps. This question requires the answers in advance."
            : "Choose by the reference prediction. Both procedures are judged on that same selection in each repeat."}
        </p>
        <figure className="mae-bars">
          <figcaption>Mean absolute error · eV · lower is better</figcaption>
          {[row.reference, row.selected].map((value, i) => (
            <div key={i}>
              <span>{i ? "Ensemble" : "Reference"}</span>
              <div>
                <i style={{ width: (value / 0.8) * 100 + "%" }} />
              </div>
              <strong>{value.toFixed(3)} eV</strong>
            </div>
          ))}
          <div aria-hidden="true">
            <span />
            <div className="scale-labels">
              <span>0</span>
              <span>0.4</span>
              <span>0.8</span>
            </div>
          </div>
        </figure>
        <p className="d-heading">
          Change in error · ensemble minus reference (eV)
        </p>
        <div className="delta-scale" aria-hidden="true">
          <i
            style={{
              left: deltaPosition(row.lower) + "%",
              width: deltaPosition(row.upper) - deltaPosition(row.lower) + "%",
            }}
          />
          <b style={{ left: deltaPosition(row.delta) + "%" }} />
        </div>
        <div className="delta-ticks" aria-hidden="true">
          <span>−0.20</span>
          <span>0</span>
          <span>+0.05</span>
        </div>
        <p>
          <b>{row.delta.toFixed(3)} eV</b>. The 95% confidence interval runs
          from {row.lower.toFixed(3)} to {row.upper.toFixed(3)} eV.
        </p>
        <p className="window-takeaway">
          {reported
            ? "The interval includes zero. We cannot establish a reduction for materials whose reported gaps are in range."
            : "The interval lies below zero. The ensemble made smaller errors on average for the materials the baseline would have selected."}
        </p>
      </div>
      <Evidence kind="window" />
    </div>
  );
}
