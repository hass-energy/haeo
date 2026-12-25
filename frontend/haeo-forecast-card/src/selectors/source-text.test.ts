import { describe, expect, it } from "vitest";

import en from "../../../../custom_components/haeo/translations/en.json";
import type { SourceWarning, SourceReport, Sources } from "./sources-report";
import { SourceText, appliedBefore, inOrder } from "./source-text";
import type { SelectorHass, SourceAttributes, SourceUse, Translate } from "./types";

const HOUR = 3600;
const DAY = 24 * HOUR;
const START = Date.UTC(2026, 11, 23) / 1000;

const strings: Record<string, string> = en.selector.input.options;
/** Every text as the user reads it, failing on one that is missing or has a placeholder left. */
const t: Translate = (key, values) => {
  const text = strings[key.replace("input.options.", "")];
  if (text === undefined) {
    throw new Error(`No text for ${key}`);
  }
  return text.replace(/\{(\w+)\}/g, (_, name: string) => {
    const value = (values as Record<string, string> | undefined)?.[name];
    if (value === undefined) {
      throw new Error(`Nothing for ${name} in ${key}`);
    }
    return value;
  });
};

const sensor = (entityId: string, name: string): SelectorHass["states"][string] => ({
  entity_id: entityId,
  state: "0",
  attributes: { friendly_name: name },
});
const hass: SelectorHass = {
  localize: () => "",
  language: "en-GB",
  locale: { time_zone: "server", time_format: "24" },
  config: { time_zone: "UTC" },
  states: { "sensor.a": sensor("sensor.a", "Source A"), "sensor.b": sensor("sensor.b", "Source B") },
};
const text = new SourceText(t, hass, "€/kWh");

const SOURCE: SourceAttributes = {
  attribute: ["items"],
  time: "{{ value.from }}",
  end: "{{ value.to }}",
  value: "{{ value.amount }}",
  unit: "€/kWh",
  interpolation: "previous",
  use_as: "base",
};
const REPORT: SourceReport = {
  count: 3,
  steps: [
    { start: START, seconds: 900 },
    { start: START + 1800, seconds: HOUR },
  ],
  pieces: [
    {
      source: "a",
      published: true,
      points: [
        [START, 0.18],
        [START + 1800, 0.36],
        [START + DAY, 0.2],
      ],
    },
  ],
  used: [[START, START + DAY]],
  warnings: [],
};

describe("SourceText", () => {
  it("says what HAEO reads from a source", () => {
    expect(text.reads(REPORT)).toBe("Reads 3 values every 15 minutes, then every hour.");
  });

  it("says between which values a series is", () => {
    expect(text.range(0.18, 0.36)).toBe("0.18 ~ 0.36 €/kWh");
  });

  it("names steps in the largest unit they fill, and not each of many", () => {
    expect([900, HOUR, 2 * HOUR, DAY].map((seconds) => text.step(seconds))).toEqual([
      "every 15 minutes",
      "every hour",
      "every 2 hours",
      "every day",
    ]);
    const steps = [900, 1800, HOUR, 900].map((seconds) => ({ start: START, seconds }));
    expect(text.reads({ ...REPORT, steps })).toContain("Reads 3 values at varying steps.");
  });

  it.each<[SourceUse, string]>([
    ["base", "Counts wherever it has a value."],
    ["append", "Used from 23 Dec 00:00 to 24 Dec 00:00, after Source A."],
    ["fill_gaps", "Used where Source A has no value: from 23 Dec 00:00 to 24 Dec 00:00."],
    ["average", "Averaged with Source A where both have a value, and used alone where only this one has."],
  ])("explains %s with the real names and times", (use, expected) => {
    expect(text.use(use, REPORT, ["sensor.a"])).toBe(expected);
  });

  it("explains a rule in general until the times are known", () => {
    expect(text.use("append", undefined, ["sensor.a"])).toBe("Added at the end: only used after the base ends.");
  });

  it("names every source a rule combines with, and not each of many times", () => {
    const used = [0, 1, 2, 3, 4].map((day): [number, number] => [START + day * DAY, START + day * DAY + HOUR]);
    const explained = text.use("fill_gaps", { ...REPORT, used }, ["sensor.a", "sensor.b"]);
    expect(explained).toContain("Used where Source A and Source B has no value:");
    expect(explained).toContain("and 2 more times");
  });

  it.each<[SourceWarning, SourceUse, string]>([
    [{ key: "adds_nothing" }, "append", "adds nothing, because it does not go on after Source A"],
    [{ key: "adds_nothing" }, "fill_gaps", "adds nothing, because Source A already has a value"],
    [{ key: "different_steps", steps: [900, HOUR] }, "append", "every 15 minutes, this source every hour. The steps"],
    [{ key: "different_steps", steps: [900, HOUR] }, "fill_gaps", "The filled gaps have different steps"],
    [{ key: "different_steps", steps: [900, HOUR] }, "average", "One value is averaged with several"],
    [{ key: "differs", difference: 0.09 }, "average", "0.09 €/kWh higher on average than Source A"],
    [{ key: "differs", difference: -0.09 }, "average", "0.09 €/kWh lower on average than Source A"],
    [
      { key: "hole", spans: [[START, START + HOUR]] },
      "base",
      "No source has a value from 23 Dec 00:00 to 23 Dec 01:00",
    ],
    [{ key: "overlap", spans: [[START, START + HOUR]] }, "append", "The values of Source A are used there"],
    [{ key: "no_end", until: START }, "base", "the last value counts until 23 Dec 00:00"],
    [{ key: "past", until: START }, "base", "It ended on 23 Dec 00:00"],
    [{ key: "fill_without_end" }, "fill_gaps", "Source A has no End"],
    [{ key: "never_meets" }, "average", "This source and Source A never have a value at the same time"],
  ])("warns about %o with %s", (warning, use, expected) => {
    expect(text.warning(warning, use, ["sensor.a"])).toContain(expected);
  });

  it("names the box a template that fails is in", () => {
    const failing = (template: string): string =>
      text.error({ key: "source_not_a_time", placeholders: { template, item: "3", result: "soon" } }, SOURCE);

    expect(failing(SOURCE.time)).toBe('Time gives "soon" for item 3, which is not a date and time.');
    expect(failing(SOURCE.end ?? "")).toMatch(/^End \(optional\) gives/);
    expect(failing(SOURCE.value)).toMatch(/^Value gives/);
    const published = "{{ value.broken }}";
    expect(
      text.error(
        { key: "source_template_failed", placeholders: { template: published, item: "1", error: "no" } },
        { ...SOURCE, published }
      )
    ).toContain("Source type");
  });
});

describe("the order sources apply in", () => {
  const sources: Sources = {
    "sensor.b": { ...SOURCE, use_as: "append" },
    "sensor.a": SOURCE,
    "sensor.c": { ...SOURCE, use_as: "average" },
  };

  it("starts with the base, then follows the list", () => {
    expect(inOrder(sources)).toEqual(["sensor.a", "sensor.b", "sensor.c"]);
    expect(appliedBefore(sources, "sensor.c")).toEqual(["sensor.a", "sensor.b"]);
    expect(appliedBefore(sources, "sensor.a")).toEqual([]);
  });
});
