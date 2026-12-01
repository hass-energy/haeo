import { useEffect, useState } from "preact/hooks";

import type { SelectorHass } from "./types";

/** Each entity carrying a forecast, with a preview of its values from now, empty when there is none to show. */
export type EntityPreviews = Record<string, number[]>;

/** How long a hub's previews are kept before a field fetches them again. */
const KEEP_MS = 5 * 60 * 1000;

const NONE: EntityPreviews = {};

// One request per hub, shared by every field on the page until it is due again
const fetched = new Map<string, { at: number; previews: Promise<EntityPreviews> }>();

/** Return the hub's previews from the latest fetch, fetching them if they are not fetched or are due again. */
function previewsFor(hass: SelectorHass, entryId: string): Promise<EntityPreviews> {
  const kept = fetched.get(entryId);
  if (kept !== undefined && Date.now() - kept.at < KEEP_MS) {
    return kept.previews;
  }
  const previews = (
    hass.callWS?.<EntityPreviews>({ type: "haeo/entity_previews", entry_id: entryId }) ?? Promise.resolve(NONE)
  ).catch(() => {
    // A failed fetch is not kept, so the next field asks again
    fetched.delete(entryId);
    return NONE;
  });
  fetched.set(entryId, { at: Date.now(), previews });
  return previews;
}

/** Forget every hub's previews; for tests. */
export function forgetEntityPreviews(): void {
  fetched.clear();
}

/**
 * Return the previews of the hub's entities that carry a forecast.
 *
 * The integration sends them once for the hub rather than in every field's
 * config, so a form with many fields carries each preview once.
 */
export function useEntityPreviews(hass: SelectorHass | null, entryId: string, wanted: boolean): EntityPreviews {
  const [previews, setPreviews] = useState<EntityPreviews>(NONE);
  const hasHass = hass !== null;
  useEffect(() => {
    if (!wanted || hass === null) {
      return undefined;
    }
    let current = true;
    void previewsFor(hass, entryId).then((answer) => {
      if (current) {
        setPreviews(answer);
      }
    });
    return () => {
      current = false;
    };
  }, [hasHass, entryId, wanted]);
  return previews;
}
