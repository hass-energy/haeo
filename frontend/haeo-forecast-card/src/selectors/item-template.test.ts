import { describe, expect, it } from "vitest";

import { firstItem, firstItemTemplate, itemNames, itemText, nameExpression } from "./item-template";

describe("firstItem", () => {
  it.each([
    [[{ at: 1 }, { at: 2 }], { at: 1 }],
    [{ "2026-12-23": 5 }, { time: "2026-12-23", value: 5 }],
    [[], undefined],
    [{}, undefined],
    [undefined, undefined],
    ["text", undefined],
  ])("reads the first of %o as a template sees it", (attribute, expected) => {
    expect(firstItem(attribute)).toEqual(expected);
  });
});

describe("itemText", () => {
  it("shows an item, cutting a long one short", () => {
    expect(itemText({ at: 1 })).toBe('{"at":1}');
    expect(itemText(undefined)).toBe("");
    expect(itemText("x".repeat(500))).toHaveLength(301);
  });
});

describe("itemNames", () => {
  it("has the names with a single value", () => {
    expect(itemNames({ start: "2026-12-23", price: 0.1, none: null, more: { a: 1 } })).toEqual([
      { name: "start", template: "{{ value.start }}", example: "2026-12-23" },
      { name: "price", template: "{{ value.price }}", example: "0.1" },
    ]);
  });

  it.each([[[1, 2]], [5], ["text"], [null], [undefined]])("has none for %o", (item) => {
    expect(itemNames(item)).toEqual([]);
  });
});

describe("nameExpression", () => {
  it.each([
    ["price", "value.price"],
    ["price-low", 'value["price-low"]'],
    ["10", 'value["10"]'],
    // Every item has a method with these names, which a template finds first
    ["values", 'value["values"]'],
    ["items", 'value["items"]'],
  ])("reads %s", (name, expected) => {
    expect(nameExpression(name)).toBe(expected);
  });
});

describe("firstItemTemplate", () => {
  it("gives the template the first item of a list or table", () => {
    expect(firstItemTemplate("sensor.a", "raw", false, "{{ value.x }}")).toBe(
      '{% set value = state_attr("sensor.a", "raw")[0] %}{{ value.x }}'
    );
    expect(firstItemTemplate("sensor.a", "watts", true, "{{ value.time }}")).toBe(
      '{% set value = dict(zip(["time", "value"], (state_attr("sensor.a", "watts").items() | list)[0])) %}{{ value.time }}'
    );
  });
});
