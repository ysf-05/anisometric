import { useRef, useState, useEffect } from "react";
import { RequestGate, failureText, friendlyError } from "../../data/live";
import type { PredictionRowV2 } from "../../data/adapter";
import { BG, researchApi } from "../../data/research";
import type { QueryProps } from "./UncertaintyLab";
export default function LiveInterval({
  level,
  setPoint,
  setLive,
  live,
}: QueryProps) {
  const [formula, setFormula] = useState("");
  const [error, setError] = useState("");
  const gate = useRef(new RequestGate());
  function run(next = formula, nextLevel = level) {
    if (!next.trim()) {
      setError("Enter a formula to predict its interval.");
      return;
    }
    setError("");
    setLive(null);
    void gate.current.run(
      (signal) =>
        researchApi.predict(
          BG,
          [next.trim()],
          ["base", "intervals"],
          signal,
          Number(nextLevel) as 0.8 | 0.9 | 0.95,
        ),
      (response) => {
        const row = response.results[0] as PredictionRowV2;
        const interval = row?.uncertainty?.intervals[0];
        if (row?.error || !row?.point || !interval) {
          setLive(null);
          setError(
            row?.error
              ? `${friendlyError(row.error.code, row.error.message)} (${row.error.code})`
              : "No compatible interval returned.",
          );
          return;
        }
        setLive({
          lower: interval.lower,
          upper: interval.upper,
          point: row.point.base,
          label: next.trim(),
        });
        setPoint(Math.min(8, row.point.base));
      },
      (e) => setError(failureText(e)),
    );
  }

  useEffect(() => {
    if (live) run(live.label, level);
    return () => gate.current.invalidate();
  }, [level]);
  return (
    <>
      {" "}
      <form
        className="ulive-form"
        onSubmit={(e) => {
          e.preventDefault();
          run();
        }}
      >
        <input
          aria-label="Composition for a live interval"
          placeholder="Live interval, e.g. CdSe…"
          name="formula"
          spellCheck={false}
          autoComplete="off"
          value={formula}
          onChange={(e) => setFormula(e.target.value)}
        />
        <button className="button secondary" type="submit">
          Predict
        </button>
      </form>
      {error && (
        <p className="rerror" role="alert">
          {error}
        </p>
      )}
    </>
  );
}
