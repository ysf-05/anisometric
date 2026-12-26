export function metrics(pairs: readonly { pred: number; ref: number }[]) {
  if (!pairs.length) return null;
  const errors = pairs.map((p) => p.pred - p.ref);
  const abs = errors.map(Math.abs).sort((a, b) => a - b);
  const maxAbs = abs[abs.length - 1];
  const mid = abs.length / 2;
  return {
    n: pairs.length,
    mae: abs.reduce((s, v) => s + v, 0) / abs.length,
    rmse:
      Number.isFinite(maxAbs) && maxAbs > 0
        ? maxAbs *
          Math.sqrt(
            errors.reduce((s, v) => s + (v / maxAbs) ** 2, 0) / errors.length,
          )
        : maxAbs,
    bias: errors.reduce((s, v) => s + v, 0) / errors.length,
    median:
      abs.length % 2 ? abs[Math.floor(mid)] : (abs[mid - 1] + abs[mid]) / 2,
  };
}
