import { render } from "preact";
import { act as actAsync } from "preact/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import en from "../../../../custom_components/haeo/translations/en.json";
import { HorizonField, planEnd, splitLine } from "./HorizonField";
import type { HorizonInput, HorizonInputOption, HorizonSelectorConfig, HorizonValue, Translate } from "./types";

const HOUR = 3600;
const DAY = 24 * HOUR;
const NOW = Date.UTC(2026, 11, 23, 20) / 1000;

const strings = en.selector as unknown as Record<string, { options: Record<string, string> }>;
/** Every text as the user reads it. */
const t: Translate = (key, values) => {
  const [group = "", , name = ""] = key.split(".");
  const text = strings[group]?.options[name];
  if (text === undefined) {
    throw new Error(`No text for ${key}`);
  }
  return text.replace(/\{(\w+)\}/g, (_, placeholder: string) => {
    const value = (values as Record<string, string> | undefined)?.[placeholder];
    if (value === undefined) {
      throw new Error(`Nothing for ${placeholder} in ${key}`);
    }
    return value;
  });
};

const IMPORT: HorizonInput = { subentry: "grid", section: "pricing", field: "price_source_target" };
const EXPORT: HorizonInput = { subentry: "grid", section: "pricing", field: "price_target_source" };
const SOLAR: HorizonInput = { subentry: "solar", section: "forecast", field: "forecast" };

const ending = (input: HorizonInput, label: string, hours: number): HorizonInputOption => ({
  input,
  label,
  kind: "ends",
  end: NOW + hours * HOUR,
  values: [1, 2, 3],
});
const without = (kind: string, end?: number): HorizonInputOption => ({
  input: EXPORT,
  label: "Grid: Export price",
  kind,
  ...(end === undefined ? {} : { end }),
});

const config = (exportPrice: HorizonInputOption): HorizonSelectorConfig => ({
  presets: [
    { value: "2_days", label: "2 days" },
    { value: "7_days", label: "7 days" },
  ],
  inputs: [ending(IMPORT, "Grid: Import price", 100), exportPrice, ending(SOLAR, "Solar: Forecast", 28)],
  now: NOW,
  following_preset: "7_days",
  following_days: 7,
});
const CONFIG = config(without("fixed"));
const following = (...follows: HorizonInput[]): HorizonValue => ({
  type: "preset",
  value: "7_days",
  follows,
  longest_days: 7,
});
const unlimited = (...follows: HorizonInput[]): HorizonValue => ({ type: "preset", value: "7_days", follows });
const upTo = (days: number, ...follows: HorizonInput[]): HorizonValue => ({
  type: "preset",
  value: "7_days",
  follows,
  longest_days: days,
});

let container: HTMLElement;
let onChange: ReturnType<typeof vi.fn<(value: HorizonValue) => void>>;

beforeEach(() => {
  container = document.createElement("div");
  document.body.append(container);
  onChange = vi.fn<(value: HorizonValue) => void>();
});
afterEach(() => {
  render(null, container);
  container.remove();
});

function show(value: HorizonValue, shown: HorizonSelectorConfig = CONFIG): void {
  void actAsync(() => {
    render(
      <HorizonField
        config={shown}
        value={value}
        hass={{
          localize: () => "",
          language: "en-GB",
          locale: { time_zone: "server", time_format: "24" },
          config: { time_zone: "UTC" },
          states: {},
        }}
        label="Planning horizon"
        helper="How far ahead"
        required={true}
        disabled={false}
        t={t}
        onChange={onChange}
        host={container}
      />,
      container
    );
  });
}

type Selector = HTMLElement & { value: unknown; selector: { select?: { options: { value: string }[] } } };
const selectors = (): Selector[] => Array.from(container.querySelectorAll<Selector>("ha-selector"));
const boxes = (): HTMLInputElement[] =>
  Array.from(container.querySelectorAll<HTMLInputElement>(".horizon-row [type=checkbox]"));
const limitBox = (): HTMLInputElement | null => container.querySelector(".horizon-longest > [type=checkbox]");
const ends = (): (string | null)[] =>
  Array.from(container.querySelectorAll(".horizon-row .horizon-end")).map((end) => end.textContent);
const plan = (): string | undefined => container.querySelector(".horizon-plan")?.textContent ?? undefined;
const planLength = (): (string | null)[] =>
  Array.from(container.querySelectorAll(".horizon-length > :last-child, .horizon-endless")).map(
    (node) => node.textContent
  );
const choose = (index: number, value: unknown): void =>
  void selectors()[index]?.dispatchEvent(new CustomEvent("value-changed", { detail: { value } }));

describe("choosing a horizon", () => {
  it.each<[string, HorizonValue]>([
    ["2_days", { type: "preset", value: "2_days" }],
    ["follow", following()],
    ["sensor", { type: "entity", value: [] }],
  ])("reports %s as HAEO stores it", (choice, expected) => {
    show({ type: "preset", value: "7_days" });
    expect(selectors()[0]?.value).toBe("7_days");
    expect(boxes()).toHaveLength(0);
    choose(0, choice);
    expect(onChange).toHaveBeenCalledExactlyOnceWith(expected);
  });

  it("keeps what is checked when the same is chosen again", () => {
    show(following(IMPORT));
    choose(0, "follow");
    choose(0, undefined);
    expect(onChange).not.toHaveBeenCalled();
  });

  it("brings back what was chosen under an option while the form is open", () => {
    const sensor: HorizonValue = { type: "entity", value: ["sensor.a"] };
    show(upTo(12, IMPORT));
    show(unlimited(IMPORT, SOLAR));
    show(sensor);
    choose(0, "follow");
    show({ type: "preset", value: "2_days" });
    choose(0, "sensor");
    expect(onChange.mock.calls).toEqual([[unlimited(IMPORT, SOLAR)], [sensor]]);
    show(unlimited(IMPORT, SOLAR));
    expect(selectors()[1]?.value).toBe(12);
  });

  it("explains the choices, or what following does", () => {
    show({ type: "preset", value: "2_days" });
    expect((selectors()[0] as Selector & { helper: string }).helper).toBe("How far ahead");
    show(following());
    expect((selectors()[0] as Selector & { helper: string }).helper).toBe("");
    expect(container.querySelector(".helper")?.textContent).toBe(
      "The plan stops where the first of the checked ones ends."
    );
  });

  it.each<[string, HorizonValue, HorizonValue]>([
    ["another choice", unlimited(), { type: "preset", value: "2_days" }],
    ["a checked price", unlimited(), unlimited(IMPORT)],
    ["a sensor", { type: "entity", value: [] }, { type: "entity", value: ["sensor.a"] }],
  ])("shows why it was rejected until the choice changes: %s", (_, value, changed) => {
    const rejected = { ...CONFIG, rejected: { value, error: "Not this" } };
    const error = (): string | undefined => container.querySelector(".message.error")?.textContent ?? undefined;
    show(value, rejected);
    expect(error()).toBe("Not this");
    expect(container.querySelector(".horizon-endless")).toBeNull();
    show(changed, rejected);
    expect(error()).toBeUndefined();
    show(value);
    expect(error()).toBeUndefined();
  });

  it("asks for the sensor", () => {
    show({ type: "entity", value: ["sensor.a"] });
    expect(selectors()[1]?.value).toBe("sensor.a");
    choose(1, "sensor.b");
    choose(1, undefined);
    expect(onChange.mock.calls).toEqual([[{ type: "entity", value: ["sensor.b"] }], [{ type: "entity", value: [] }]]);
  });

  it("offers to follow prices and solar only when there are any", () => {
    const options = (): string[] | undefined => selectors()[0]?.selector.select?.options.map((option) => option.value);
    show({ type: "preset", value: "2_days" });
    expect(options()).toEqual(["2_days", "7_days", "follow", "sensor"]);
    show({ type: "preset", value: "2_days" }, { ...CONFIG, inputs: [] });
    expect(options()).toEqual(["2_days", "7_days", "sensor"]);
  });
});

describe("following prices and solar", () => {
  it("shows where the plan ends and what ends it", () => {
    show(following(IMPORT, SOLAR));
    expect(plan()).toBe("Plan ends 25 Dec 00:00");
    expect(ends()).toEqual(["28 Dec 00:00", "Fixed value, no end", "25 Dec 00:00, ends first"]);
    expect(boxes().map((box) => [box.checked, box.disabled])).toEqual([
      [true, false],
      [false, true],
      [true, false],
    ]);
  });

  it("names the most it plans when nothing ends earlier", () => {
    show(following());
    expect(plan()).toBe("Plan ends 30 Dec 20:00");
    expect(container.querySelectorAll(".horizon-off")).toHaveLength(2);
    expect(container.querySelectorAll(".horizon-after")).toHaveLength(0);
  });

  it("plans as far as the longest plan, or without one as far as the forecast", () => {
    const long = { ...CONFIG, inputs: [ending(IMPORT, "Price", 12 * 24)] };
    show(following(IMPORT), long);
    expect(plan()).toBe("Plan ends 30 Dec 20:00");
    expect(container.querySelectorAll(".horizon-after")).toHaveLength(1);
    expect(selectors()[1]?.value).toBe(7);
    show(upTo(1, IMPORT), long);
    expect(plan()).toBe("Plan ends 24 Dec 20:00");
    show(unlimited(IMPORT), long);
    expect(limitBox()?.checked).toBe(false);
    expect(plan()).toBe("Plan ends 4 Jan 20:00");
    expect(container.querySelectorAll(".horizon-after")).toHaveLength(0);
    expect(container.querySelectorAll(".horizon-days span").length).toBeLessThanOrEqual(5);
  });

  it("reports the longest plan in whole days", () => {
    show(following(IMPORT));
    choose(1, 10);
    choose(1, 0);
    choose(1, 2.6);
    expect(onChange.mock.calls).toEqual([[upTo(10, IMPORT)], [upTo(1, IMPORT)], [upTo(3, IMPORT)]]);
  });

  it("has no limit while the box in front of it is unchecked, and keeps the number", () => {
    type Field = Selector & { helper: string; disabled: boolean };
    const field = (): Field => selectors()[1] as Field;
    show(upTo(12, IMPORT));
    expect(limitBox()?.checked).toBe(true);
    limitBox()?.click();
    show(unlimited(IMPORT));
    expect([field().value, field().disabled, field().helper]).toEqual([12, true, "No limit. Check to set one."]);
    limitBox()?.click();
    show(upTo(12, IMPORT));
    expect(field().disabled).toBe(false);
    expect(onChange.mock.calls).toEqual([[unlimited(IMPORT)], [upTo(12, IMPORT)]]);
  });

  it("keeps the longest plan when its number is emptied, and says so", async () => {
    const helper = (): string => (selectors()[1] as Selector & { helper: string }).helper;
    show(upTo(12, IMPORT));
    await actAsync(() => {
      choose(1, undefined);
    });
    expect(onChange).not.toHaveBeenCalled();
    expect(helper()).toBe("Stays at 12 days until you enter a number.");
    await actAsync(() => {
      choose(1, 5);
    });
    expect(onChange).toHaveBeenCalledExactlyOnceWith(upTo(5, IMPORT));
    expect(helper()).toBe("Uncheck for no limit.");
  });

  it.each<[string, HorizonValue, (string | null)[]]>([
    ["to the end", following(IMPORT), ["4 days 4 hours"]],
    ["to the first end", following(IMPORT, SOLAR), ["1 day 4 hours"]],
    ["to the limit", upTo(1, IMPORT), ["1 day"]],
    [
      "to the limit without an end",
      upTo(14),
      ["14 days", "There is no end to follow, so the longest plan sets the length."],
    ],
    [
      "that it has no limit without an end or a limit",
      unlimited(),
      ["No limit", "There is no end to follow. Check a price or solar, or set a longest plan."],
    ],
  ])("says how long the plan is: %s", (_, value, expected) => {
    show(value);
    expect(planLength()).toEqual(expected);
  });

  it.each([
    [1, "1 hour"],
    [5, "5 hours"],
    [25, "1 day 1 hour"],
    [47.8, "2 days"],
  ])("says %s hours as %s", (hours, expected) => {
    show(following(IMPORT), { ...CONFIG, inputs: [ending(IMPORT, "Price", hours)] });
    expect(planLength()).toEqual([expected]);
  });

  it("draws no end while the plan has none", () => {
    show(unlimited());
    expect(plan()).toBeUndefined();
    expect(container.querySelector(".horizon-line")).toBeNull();
    show(unlimited(EXPORT));
    expect(plan()).toBeUndefined();
  });

  it("plans a week while what it follows without a limit has no data", () => {
    show(unlimited(EXPORT), config(without("unavailable")));
    expect(plan()).toBe("Plan ends 30 Dec 20:00");
    expect(planLength()).toEqual([
      "7 days",
      "There is no data to follow right now, so HAEO plans 7 days until there is.",
    ]);
  });

  it("pales only what comes after the plan", () => {
    show(following(IMPORT, SOLAR));
    expect(container.querySelectorAll(".horizon-after")).toHaveLength(1);
  });

  it("checks and unchecks one, leaving the others", () => {
    show(following(IMPORT, SOLAR));
    boxes()[2]?.click();
    show(following(IMPORT));
    boxes()[2]?.click();
    expect(onChange.mock.calls).toEqual([[following(IMPORT)], [following(IMPORT, SOLAR)]]);
  });

  it.each([
    ["current", "Only a current value, no end"],
    ["calendar", "Calendar, no end"],
    ["empty", "Not filled in yet"],
    ["fixed", "Fixed value, no end"],
  ])("warns when a followed one has no end any more: %s", (kind, text) => {
    show(following(EXPORT, IMPORT), config(without(kind)));
    expect(ends()[1]).toBe(text);
    expect(container.querySelector(".message.warning")?.textContent).toContain("Grid: Export price");
    expect(boxes()[1]?.checked).toBe(true);
    expect(boxes()[1]?.disabled).toBe(true);
  });

  it("goes by the last known end while there is no data", () => {
    show(following(EXPORT, IMPORT), config(without("unavailable", NOW + 4 * HOUR)));
    expect(ends()[1]).toBe("No data right now, last known end 24 Dec 00:00");
    expect(plan()).toBe("Plan ends 24 Dec 00:00");
    expect(boxes()[1]?.disabled).toBe(false);
    expect(container.querySelector(".message.warning")).toBeNull();
    show(following(EXPORT, IMPORT), config(without("unavailable")));
    expect(ends()[1]).toBe("No data right now");
    expect(boxes()[1]?.disabled).toBe(true);
  });

  it("names every other day at its midnight", () => {
    show(following());
    const days = Array.from(container.querySelectorAll<HTMLElement>(".horizon-days span"));
    expect(days.map((day) => day.textContent)).toEqual(["24 Dec", "26 Dec", "28 Dec", "30 Dec"]);
    expect(parseFloat(days[0]?.style.left ?? "")).toBeCloseTo((4 / (7 * 24)) * 100);
  });
});

it("has nothing that ends it first when the longest plan does", () => {
  expect(planEnd(CONFIG, [SOLAR], 1)).toEqual({ end: NOW + DAY, first: undefined, endless: false });
});

describe("splitting a line where the plan ends", () => {
  it("meets in the same point between two values", () => {
    expect(splitLine([0, 4, 0], 100, 25)).toEqual({
      before: "0.00,26.0 25.00,14.0",
      after: "25.00,14.0 50.00,2.0 100.00,26.0",
    });
  });

  it("has nothing after a line that ends first", () => {
    expect(splitLine([4, 4], 50, 80)).toEqual({ before: "0.00,2.0 50.00,2.0", after: "" });
  });
});
