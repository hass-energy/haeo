import { render } from "preact";
import { act as actAsync } from "preact/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { WindowPreview, meterEntities, timeSpan } from "./WindowPreview";
import type { WindowPreviewResult } from "./WindowPreview";
import type { SelectorHass } from "./types";

const HOUR = 3600;
const START = Date.UTC(2026, 0, 1, 12, 0) / 1000;
const RESULT: WindowPreviewResult = {
  start: START,
  end: START + 48 * HOUR,
  events: [
    { start: START - 2 * HOUR, end: START + 10 * HOUR, summary: "Pool pump 6 kWh", value: 6, text: "Pool pump 6 kWh" },
    { start: START + 22 * HOUR, end: START + 34 * HOUR, summary: "Pool pump", value: null, text: null },
    {
      start: START + 46 * HOUR,
      end: START + 58 * HOUR,
      summary: "Pump 2 kWh or 3 kWh",
      value: null,
      text: "Pump 2 kWh or 3 kWh",
    },
  ],
  done: 1.5,
  days: [START + 12 * HOUR, START + 36 * HOUR],
};

const t = (key: string, values: Record<string, string> = {}): string =>
  `${key}(${Object.entries(values)
    .map(([name, value]) => `${name}=${value}`)
    .join(";")})`;

let container: HTMLElement;

beforeEach(() => {
  vi.useFakeTimers();
  container = document.createElement("div");
  document.body.append(container);
});

afterEach(() => {
  render(null, container);
  container.remove();
  vi.useRealTimers();
});

async function show(callWS: SelectorHass["callWS"], meters: string[] = []): Promise<void> {
  const hass: SelectorHass = {
    states: {},
    localize: () => "",
    language: "en",
    config: { time_zone: "UTC" },
    ...(callWS ? { callWS } : {}),
  };
  await actAsync(() => {
    render(
      <WindowPreview
        hass={hass}
        entryId="hub"
        config={{ output_type: "energy", unit: "kWh", meter_field: "energy_meter" }}
        entityIds={["calendar.pool_pump"]}
        readMeters={() => meters}
        t={t}
      />,
      container
    );
  });
  await actAsync(async () => {
    await vi.advanceTimersByTimeAsync(200);
  });
}

function labels(): (string | null)[] {
  return Array.from(container.querySelectorAll(".window")).map((bar) => bar.getAttribute("aria-label"));
}

describe("WindowPreview", () => {
  it("asks the integration for the calendars' windows and what the field's meters counted", async () => {
    const callWS = vi.fn().mockResolvedValue(RESULT);
    await show(callWS as SelectorHass["callWS"], ["sensor.pump_energy"]);

    expect(callWS).toHaveBeenCalledWith({
      type: "haeo/window_preview",
      entry_id: "hub",
      entity_ids: ["calendar.pool_pump"],
      output_type: "energy",
      meter_ids: ["sensor.pump_energy"],
    });
  });

  it("shows a bar per window with its value, the open window's share already counted, and unread values marked", async () => {
    const callWS = vi.fn().mockResolvedValue(RESULT);
    await show(callWS as SelectorHass["callWS"]);

    const list = container.querySelector(".windows");
    expect(list?.getAttribute("aria-label")).toBe("input.options.windows(hours=48)");
    expect(labels()).toEqual([
      "input.options.window_done(done=1.5 kWh;value=6 kWh;start=Thu 10:00 AM;end=10:00 PM)",
      "input.options.window_no_value(summary=Pool pump;start=Fri 10:00 AM;end=10:00 PM)",
      "input.options.window_unreadable(text=Pump 2 kWh or 3 kWh;start=Sat 10:00 AM;end=10:00 PM)",
    ]);
    const bars = Array.from(container.querySelectorAll<HTMLElement>(".window"));
    expect(bars.map((bar) => bar.textContent)).toEqual(["6 kWh", "?", "?"]);
    expect(bars.map((bar) => bar.classList.contains("problem"))).toEqual([false, true, true]);
    // Windows are clipped to the horizon
    expect(bars.map((bar) => [bar.style.left, bar.style.width])).toEqual([
      ["0%", "20.83%"],
      ["45.83%", "25%"],
      ["95.83%", "4.17%"],
    ]);
    expect(container.querySelector<HTMLElement>(".window-done")?.style.width).toBe("25%");
    expect(container.querySelectorAll(".window-day")).toHaveLength(2);
  });

  it("counts the meters toward the earliest of the windows open now, and keeps open windows wide enough to read", async () => {
    const second = {
      start: START - HOUR,
      end: START + 2 * HOUR,
      summary: "Top up 2 kWh",
      value: 2,
      text: "Top up 2 kWh",
    };
    const callWS = vi.fn().mockResolvedValue({ ...RESULT, events: [RESULT.events[0], second] });
    await show(callWS as SelectorHass["callWS"]);
    expect(labels()).toEqual([
      "input.options.window_done(done=1.5 kWh;value=6 kWh;start=Thu 10:00 AM;end=10:00 PM)",
      "input.options.window(value=2 kWh;start=Thu 11:00 AM;end=2:00 PM)",
    ]);
    expect(container.querySelectorAll(".window-done")).toHaveLength(1);
    expect(container.querySelectorAll(".window.open")).toHaveLength(2);
  });

  it("labels a window outside the open one by its value alone", async () => {
    const callWS = vi.fn().mockResolvedValue({ ...RESULT, done: null, events: RESULT.events.slice(0, 1) });
    await show(callWS as SelectorHass["callWS"]);
    expect(labels()).toEqual(["input.options.window(value=6 kWh;start=Thu 10:00 AM;end=10:00 PM)"]);
    expect(container.querySelector(".window-done")).toBeNull();
  });

  it("says when the calendars hold no windows on the horizon", async () => {
    const callWS = vi.fn().mockResolvedValue({ ...RESULT, events: [] });
    await show(callWS as SelectorHass["callWS"]);
    expect(container.querySelector(".windows")?.getAttribute("aria-label")).toBe("input.options.no_windows(hours=48)");
  });

  it("fetches again when the meter field changes", async () => {
    const callWS = vi.fn().mockResolvedValue(RESULT);
    const meters: string[] = [];
    await show(callWS as SelectorHass["callWS"], meters);
    meters.push("sensor.pump_energy");
    await actAsync(async () => {
      document.dispatchEvent(new CustomEvent("value-changed"));
      await vi.advanceTimersByTimeAsync(200);
    });
    expect(callWS).toHaveBeenLastCalledWith(expect.objectContaining({ meter_ids: ["sensor.pump_energy"] }));
  });

  it("shows nothing when the integration cannot read the calendars", async () => {
    const callWS = vi.fn().mockRejectedValue(new Error("not_found"));
    await show(callWS as SelectorHass["callWS"]);
    expect(container.querySelector(".windows")).toBeNull();
  });

  it("shows nothing without a websocket connection", async () => {
    await show(undefined);
    expect(container.querySelector(".windows")).toBeNull();
  });
});

describe("timeSpan", () => {
  const hass: SelectorHass = {
    states: {},
    localize: () => "",
    language: "en",
    config: { time_zone: "Australia/Sydney" },
  };

  it("names the end's day only when the window ends on another day, in Home Assistant's time zone", () => {
    const when = timeSpan(hass);
    // 23:00 to 23:30 Sydney time on the first, then on to 01:00 on the second
    expect(when(START, START + HOUR / 2)).toEqual({ start: "Thu 11:00 PM", end: "11:30 PM" });
    expect(when(START, START + 2 * HOUR)).toEqual({ start: "Thu 11:00 PM", end: "Fri 1:00 AM" });
  });
});

describe("meterEntities", () => {
  function inSection(data: Record<string, unknown>): HTMLElement {
    const form = Object.assign(document.createElement("ha-form"), { data });
    const field = document.createElement("div");
    form.attachShadow({ mode: "open" }).append(field);
    return field;
  }

  it("reads the entities the section's meter field holds", () => {
    const host = inSection({ energy_meter: { type: "entity", value: ["sensor.pump_energy"] } });
    expect(meterEntities(host, "energy_meter")).toEqual(["sensor.pump_energy"]);
  });

  it("reads none from a field without entities, without a meter field, or outside a form", () => {
    expect(meterEntities(inSection({ energy_meter: { type: "none" } }), "energy_meter")).toEqual([]);
    expect(meterEntities(inSection({}), null)).toEqual([]);
    expect(meterEntities(undefined, "energy_meter")).toEqual([]);
  });
});
