import { describe, expect, it } from "vitest";

import {
  firstItem,
  firstItemTemplate,
  itemNames,
  itemText,
  nameTemplate,
  pickedName,
  publishedKinds,
  publishedTemplate,
  renamed,
  usedName,
} from "./item-template";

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

describe("nameTemplate", () => {
  it.each([
    ["price", "value.price"],
    ["price-low", 'value["price-low"]'],
    ["10", 'value["10"]'],
    // Every item has a method with these names, which a template finds first
    ["values", 'value["values"]'],
    ["items", 'value["items"]'],
  ])("reads %s", (name, expected) => {
    expect(nameTemplate(name)).toBe(`{{ ${expected} }}`);
  });
});

describe("pickedName", () => {
  it.each(["price", "price-low", "10", "values"])("knows %s from the template that was picked for it", (name) => {
    expect(pickedName(itemNames({ [name]: 1 })[0]?.template)).toBe(name);
  });

  it.each([
    [undefined],
    [""],
    ["{{ value.price * 2 }}"],
    ["{{ value.price }}x"],
    ["{{ value.price.low }}"],
    ['{{ value["price"]["low"] }}'],
    // A method of the item, not one of its names
    ["{{ value.items }}"],
  ])("has none for %s", (template) => {
    expect(pickedName(template)).toBeNull();
  });
});

describe("the name a calculation uses", () => {
  it.each([
    ["{{ value.price }}", "price", "{{ value.cost }}"],
    ["{{ (value.price + 0.1) * 1.21 }}", "price", "{{ (value.cost + 0.1) * 1.21 }}"],
    [
      "{{ value.price|round(2) if value.price > 0 else 0 }}",
      "price",
      "{{ value.cost|round(2) if value.cost > 0 else 0 }}",
    ],
    ["{{ value.value * 2 }}", "value", "{{ value.cost * 2 }}"],
    [
      `{{ value["a price"] + my.value + states('sensor.value') | float }}`,
      "a price",
      `{{ value.cost + my.value + states('sensor.value') | float }}`,
    ],
    ["{{ value['price'] * 2 }}", "price", "{{ value.cost * 2 }}"],
  ])("is found in %s and can be another", (template, name, expected) => {
    expect(usedName(template)).toBe(name);
    expect(renamed(template, "cost")).toBe(expected);
  });

  it("keeps a new name as it is", () => {
    expect(renamed("{{ value.price * 2 }}", "a $& b")).toBe('{{ value["a $& b"] * 2 }}');
  });

  it.each([
    [undefined],
    ["{{ 1 }}"],
    ["{{ value }}"],
    ["{{ value.low + value.high }}"],
    ["{{ value.price.amount * 2 }}"],
    ["{{ value.price[0] }}"],
    ["{{ value.get('price') }}"],
    ["{{ value.price * (value | length) }}"],
  ])("is not one for %s", (template) => {
    expect(usedName(template)).toBeNull();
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

describe("the template for published items", () => {
  it.each([
    ["source", ["market"], '{{ value.source | default(none) in ["market"] }}'],
    ["price-type", ["final", "it's"], '{{ value["price-type"] | default(none) in ["final","it\'s"] }}'],
    ["final", [true], "{{ value.final | default(none) in [true] }}"],
  ])("says for which values of %s they are", (name, values, template) => {
    expect(publishedTemplate(name, values)).toBe(template);
    expect(publishedKinds(template)).toEqual({ name, values });
  });

  it("has none when no kind is published", () => {
    expect(publishedTemplate("source", [])).toBe("{{ false }}");
  });

  it.each([[undefined], [""], ["{{ false }}"], ["{{ value.source }}"]])("is not %s", (template) => {
    expect(publishedKinds(template)).toBeNull();
  });
});
