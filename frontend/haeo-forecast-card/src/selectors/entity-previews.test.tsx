import { render } from "preact";
import { act } from "preact/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { forgetEntityPreviews, useEntityPreviews } from "./entity-previews";
import type { EntityPreviews } from "./entity-previews";
import type { SelectorHass } from "./types";

let container: HTMLElement;
const seen: EntityPreviews[] = [];

function Probe({ hass, wanted = true }: { hass: SelectorHass; wanted?: boolean }): null {
  seen.push(useEntityPreviews(hass, "hub", wanted));
  return null;
}

async function showFields(hass: SelectorHass, count: number, wanted = true): Promise<void> {
  // The fields fetch once rendered, and their previews arrive after the fetch
  await act(() => {
    render(
      <>
        {Array.from({ length: count }, (_, index) => (
          <Probe key={index} hass={hass} wanted={wanted} />
        ))}
      </>,
      container
    );
  });
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 0));
  });
}

beforeEach(() => {
  container = document.createElement("div");
  seen.length = 0;
});

afterEach(() => {
  render(null, container);
  forgetEntityPreviews();
});

describe("useEntityPreviews", () => {
  it("fetches the hub's previews once for every field that reads forecasts", async () => {
    const callWS = vi.fn().mockResolvedValue({ "sensor.solar": [1, 2] });
    await showFields({ states: {}, localize: () => "", callWS: callWS as NonNullable<SelectorHass["callWS"]> }, 3);

    expect(callWS).toHaveBeenCalledTimes(1);
    expect(seen.at(-1)).toEqual({ "sensor.solar": [1, 2] });
  });

  it("does not fetch for fields that read current values", async () => {
    const callWS = vi.fn();
    await showFields(
      { states: {}, localize: () => "", callWS: callWS as NonNullable<SelectorHass["callWS"]> },
      2,
      false
    );

    expect(callWS).not.toHaveBeenCalled();
  });

  it("asks again after a fetch that failed", async () => {
    const callWS = vi.fn().mockRejectedValueOnce(new Error("not loaded")).mockResolvedValue({ "sensor.solar": [] });
    const hass: SelectorHass = {
      states: {},
      localize: () => "",
      callWS: callWS as NonNullable<SelectorHass["callWS"]>,
    };
    await showFields(hass, 1);
    render(null, container);
    await showFields(hass, 1);

    expect(callWS).toHaveBeenCalledTimes(2);
    expect(seen.at(-1)).toEqual({ "sensor.solar": [] });
  });
});
