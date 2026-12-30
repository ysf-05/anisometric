import { pack, unpack } from "./projects.ts";
import type { Packed, ResearchState } from "./projects.ts";

/** Unsaved work kept in this browser so a reload or closed tab loses nothing.
 * It is a convenience copy only: named projects remain the durable record. */
export const DRAFT_KEY = "anisometric.sessionDraft";
type Store = Pick<Storage, "getItem" | "setItem" | "removeItem">;
const browserStore = (): Store | null => {
  try {
    return typeof localStorage === "undefined" ? null : localStorage;
  } catch {
    return null;
  }
};
export const hasWork = (state: ResearchState) =>
  !!(
    state.response ||
    state.discoverySession.response ||
    state.investigations.length ||
    state.screenings?.length ||
    state.comparisons.length ||
    state.notes.trim() ||
    Object.keys(state.shortlist).length ||
    Object.values(state.lists).some((list) => Object.keys(list).length)
  );
export function clearDraft(store = browserStore()) {
  try {
    store?.removeItem(DRAFT_KEY);
  } catch {
    // Storage is unavailable; there is nothing to clear.
  }
}
/** Returns false only when work exists but could not be stored. */
export function saveDraft(state: ResearchState, store = browserStore()) {
  if (!store) return true;
  if (!hasWork(state)) {
    clearDraft(store);
    return true;
  }
  try {
    store.setItem(DRAFT_KEY, JSON.stringify(pack(state)));
    return true;
  } catch {
    // The last copy that fitted stays in place.
    return false;
  }
}
export function loadDraft(store = browserStore()): ResearchState | null {
  try {
    const text = store?.getItem(DRAFT_KEY);
    if (!text) return null;
    const state = unpack(JSON.parse(text) as Packed);
    if (
      typeof state.formula !== "string" ||
      typeof state.notes !== "string" ||
      !Array.isArray(state.comparisons) ||
      !state.lists ||
      !state.structures ||
      !hasWork(state)
    )
      throw new Error("unreadable draft");
    return state;
  } catch {
    clearDraft(store);
    return null;
  }
}
