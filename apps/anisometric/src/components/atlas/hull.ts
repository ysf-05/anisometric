/** Lower convex envelope of (composition, energy), left to right. */
export function lowerHull(points: { x: number; y: number }[]) {
  const sorted = [...points].sort((a, b) => a.x - b.x || a.y - b.y);
  const out: { x: number; y: number }[] = [];
  for (const p of sorted) {
    if (out.length && out.at(-1)!.x === p.x) continue;
    while (out.length > 1) {
      const [a, b] = out.slice(-2);
      if ((b.x - a.x) * (p.y - a.y) - (b.y - a.y) * (p.x - a.x) > 0) break;
      out.pop();
    }
    out.push(p);
  }
  return out;
}
