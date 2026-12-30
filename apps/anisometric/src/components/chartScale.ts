const NICE_STEPS = [1, 2, 2.5, 5, 10];
const MAX_MAGNITUDE = 1e15;

function niceStep(value: number) {
  const power = 10 ** Math.floor(Math.log10(value));
  const fraction = value / power;
  return (NICE_STEPS.find((step) => step >= fraction) ?? 10) * power;
}

function rounded(value: number, step: number) {
  const decimal = step.toString().split(".")[1]?.length ?? 0;
  const scale = 10 ** Math.min(decimal + 2, 12);
  return Math.round(value * scale) / scale;
}

export function scaleTickDecimals(ticks: number[]) {
  return ticks.reduce((digits, tick, index) => {
    if (index === 0) return digits;
    const step = Math.abs(tick - ticks[index - 1]);
    return Math.max(digits, step.toString().split(".")[1]?.length ?? 0);
  }, 0);
}

export function niceScale(
  lower: number,
  upper: number,
  maxTicks = 6,
): { min: number; max: number; ticks: number[] } {
  const start = Math.min(lower, upper);
  const end = Math.max(lower, upper);
  const tickLimit = Number.isFinite(maxTicks)
    ? Math.min(50, Math.max(2, Math.floor(maxTicks)))
    : 6;
  const width = end - start;
  const magnitude = Math.max(Math.abs(start), Math.abs(end), 1);
  // A span below floating-point resolution is drawn as a single value.
  const span = width > magnitude * 1e-12 ? width : 0;
  // Axis bounds come from response data; never loop on values that cannot
  // form a finite step.
  if (!Number.isFinite(width) || magnitude > MAX_MAGNITUDE)
    return { min: 0, max: 1, ticks: [0, 1] };
  const rawStep = (span || magnitude) / (tickLimit - 1);
  let step = niceStep(rawStep);

  for (let attempt = 0; attempt < 64; attempt++) {
    const min = Math.floor(start / step) * step;
    let max = Math.ceil(end / step) * step;
    if (max <= min) max = min + step;
    if (end > 0 && max > 0 && (max - end) / max <= 0.02) max += step;
    const count = Math.round((max - min) / step) + 1;
    if (count <= tickLimit) {
      const ticks = Array.from({ length: count }, (_, index) =>
        rounded(min + index * step, step),
      );
      return {
        min: rounded(min, step),
        max: rounded(max, step),
        ticks,
      };
    }
    step = niceStep(step * 1.01);
  }
  return { min: start, max: end > start ? end : start + 1, ticks: [] };
}
