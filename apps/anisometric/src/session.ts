import { samplePool } from "./data/adapter.ts";
export type DiscoverySession = {
  text: string;
  pool: string[];
  range: [number, number];
  budget: number;
  strategy: string;
};
/** Transient researcher input state: retained across views, never persisted to storage. */
export function createDiscoverySession(): DiscoverySession {
  return {
    text: samplePool.join("\n"),
    pool: [...samplePool],
    range: [0.8, 2.5],
    budget: 3,
    strategy: "ensemble_penalty",
  };
}
