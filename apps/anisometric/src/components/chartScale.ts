const NICE_STEPS = [1, 2, 2.5, 5, 10];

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
  const tickLimit = Math.max(2, Math.floor(maxTicks));
  const span = end - start;
  const rawStep =
    (span || Math.max(Math.abs(start), Math.abs(end), 1)) / (tickLimit - 1);
  let step = niceStep(rawStep);

  for (;;) {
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
}
