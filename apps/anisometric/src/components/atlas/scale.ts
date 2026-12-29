/** Axis ticks for linear and base-10 logarithmic domains. Log domains are given as exponents. */
export type Tick = { at: number; text: string };
export function ticksFor(
  [low, high]: readonly [number, number],
  log = false,
  target = 6,
): Tick[] {
  if (!(high > low)) return [];
  if (log) {
    const out: Tick[] = [];
    const multiples =
      high - low > 2.2 ? [1] : high - low > 0.9 ? [1, 2, 5] : null;
    if (multiples) {
      for (let e = Math.floor(low); e <= Math.ceil(high); e++)
        for (const m of multiples) {
          const at = e + Math.log10(m);
          if (at >= low && at <= high)
            out.push({ at, text: plain(m * 10 ** e) });
        }
      return out;
    }
    return ticksFor([10 ** low, 10 ** high], false, target).map((t) => ({
      at: Math.log10(Number(t.text.replace("−", "-"))),
      text: t.text,
    }));
  }
  const raw = (high - low) / Math.max(2, target);
  const power = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].find((m) => m * power >= raw)! * power;
  const digits = Math.max(0, -Math.floor(Math.log10(step) + 1e-9));
  const out: Tick[] = [];
  for (
    let i = Math.ceil(low / step - 1e-9);
    i * step <= high + step * 1e-9;
    i++
  ) {
    const value = i * step;
    out.push({
      at: value,
      text: (Math.abs(value) < step / 2 ? 0 : value)
        .toFixed(digits)
        .replace("-", "−"),
    });
  }
  return out;
}
const plain = (v: number) =>
  v >= 1 ? String(Math.round(v)) : String(Number(v.toPrecision(2)));
