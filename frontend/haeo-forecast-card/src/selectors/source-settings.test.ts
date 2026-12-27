import { describe, expect, it } from "vitest";

import { missingTomorrow, readableLists } from "./source-settings";

describe("the attributes to choose from", () => {
  const item = { start: "2026-12-27", price: 0.1 };
  it.each([
    ["items with names", { prices: [item] }, ["prices"]],
    ["items with several values", { prices: [[1766790000000, 0.1]] }, ["prices"]],
    ["a table by time", { prices: { "2026-12-27T00:00:00+01:00": 0.1 } }, ["prices"]],
    ["empty now", { prices: [], table: {} }, ["prices", "table"]],
    ["only numbers", { today: [0.1, 0.2], tomorrow: [0.3] }, []],
    [
      "only numbers, and tomorrow's are empty",
      { today: [0.1], tomorrow: [], raw_today: [item], raw_tomorrow: [] },
      ["raw_today", "raw_tomorrow"],
    ],
    ["tomorrow's are empty and today has nothing", { today: null, tomorrow: [] }, ["tomorrow"]],
    ["words", { options: ["a", "b"], gaps: [null] }, []],
    ["a table of other things", { analysis: { mean: 0.1 } }, []],
    ["no list", { text: "x", number: 1, nothing: null }, []],
  ])("have %s", (_, attributes, expected) => {
    expect(readableLists(attributes)).toEqual(expected);
  });
});

describe("the list for tomorrow", () => {
  const today = [{ start: "2026-12-27", price: 0.1 }];
  it.each([
    ["empty", { prices_tomorrow: [] }, ["prices_tomorrow"]],
    ["nothing yet", { prices_tomorrow: null }, ["prices_tomorrow"]],
    ["the same names", { prices_tomorrow: [{ start: "2026-12-28", price: 0.2 }] }, ["prices_tomorrow"]],
    ["other names", { prices_tomorrow: [{ hour: 1, cost: 0.2 }] }, []],
    ["only numbers", { prices_tomorrow: [0.1, 0.2] }, []],
    ["not a list", { prices_tomorrow: "unknown" }, []],
    ["another name", { tomorrow: [], prices_later: [] }, []],
    ["none", {}, []],
  ])("goes with the one for today: %s", (_, attributes, expected) => {
    expect(missingTomorrow({ prices_today: today, ...attributes }, ["prices_today"])).toEqual(expected);
  });

  it("is found in another way of writing", () => {
    expect(missingTomorrow({ pricesToday: today, pricesTomorrow: [] }, ["pricesToday"])).toEqual(["pricesTomorrow"]);
  });

  it("is only missing while it is not chosen", () => {
    const attributes = { prices_today: today, prices_tomorrow: [], prices: today };
    expect(missingTomorrow(attributes, ["prices_today", "prices_tomorrow"])).toEqual([]);
    expect(missingTomorrow(attributes, ["prices"])).toEqual([]);
  });
});
