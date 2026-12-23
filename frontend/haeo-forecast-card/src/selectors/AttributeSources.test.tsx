import { render } from "preact";
import { act } from "preact/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { SourcesReport, SourceReport } from "./sources-report";
import { graphGeometry } from "./SeriesGraph";
import { removeSource } from "./AttributeSources";
import { InputField } from "./InputField";
import { completeSource } from "./SourceDialog";
import type { InputSelectorConfig, SchemaValue, SelectorHass, SourceAttributes, Translate } from "./types";

const SOURCE: SourceAttributes = {
  attribute: ["items"],
  time: "{{ value.from }}",
  value: "{{ value.amount }}",
  unit: "€/kWh",
  interpolation: "previous",
  use_as: "base",
};
const APPENDED: SourceAttributes = { ...SOURCE, use_as: "append" };

const config: InputSelectorConfig = {
  entry_id: "hub",
  kinds: ["entity", "constant", "none"],
  value_type: "number",
  domains: ["sensor"],
  reads_forecasts: false,
  preview: { output_type: "price", boundaries: false, non_negative: false },
  attribute_units: ["€/kWh", "€/MWh"],
  unit: "€/kWh",
};

const t: Translate = (key, values) =>
  [key.replace("input.options.", ""), ...Object.values((values ?? {}) as Record<string, string>)].join(" ");

const described = (more: Partial<SourceReport> = {}): SourceReport => ({
  count: 2,
  steps: [{ start: 0, seconds: 3600 }],
  points: [
    [0, 1],
    [3600, 2],
  ],
  used: [[0, 3600]],
  warnings: [],
  ...more,
});

let container: HTMLElement;
let onChange: ReturnType<typeof vi.fn<(value: SchemaValue) => void>>;
let callWS: ReturnType<typeof vi.fn<(message: Record<string, unknown>) => Promise<unknown>>>;
/** What each sensor of the next preview is described as. */
let reports: Record<string, SourceReport>;
let formEvents: string[];
/** The templates Home Assistant renders, what it answers, and those it stopped rendering. */
let rendered: { template: string; answer: (event: Record<string, unknown>) => void }[];
let stopped: number;
let refuse: string | null;

const FORM_EVENTS = ["keydown", "value-changed", "closed", "opened"];

beforeEach(() => {
  vi.useFakeTimers();
  reports = {};
  formEvents = [];
  rendered = [];
  stopped = 0;
  refuse = null;
  container = document.createElement("div");
  // Stands in for the form around the field, which must hear nothing from the dialog
  for (const name of FORM_EVENTS) {
    container.addEventListener(name, () => formEvents.push(name));
  }
  document.body.append(container);
  onChange = vi.fn<(value: SchemaValue) => void>();
  callWS = vi.fn<(message: Record<string, unknown>) => Promise<unknown>>((message) => {
    const ids = Object.keys(message["attributes"] as object);
    const report: SourcesReport = {
      sources: Object.fromEntries(ids.map((id) => [id, reports[id] ?? described()])),
      pieces: [{ source: ids[0] ?? "", points: described().points }],
      warnings: [],
    };
    return Promise.resolve(report);
  });
});

afterEach(() => {
  render(null, container);
  container.remove();
  vi.useRealTimers();
  vi.restoreAllMocks();
});

const state = (
  entityId: string,
  name: string,
  more: Record<string, unknown> = {}
): NonNullable<SelectorHass["states"][string]> => ({
  entity_id: entityId,
  state: "0",
  attributes: { friendly_name: name, items: [{ from: "2026-12-23", amount: 1 }], text: "x", nothing: null, ...more },
});

const connection: NonNullable<SelectorHass["connection"]> = {
  subscribeMessage: (callback, { template }) => {
    if (refuse !== null) {
      return Promise.reject(new Error(refuse));
    }
    rendered.push({ template: String(template), answer: callback as (event: Record<string, unknown>) => void });
    return Promise.resolve(() => void stopped++);
  },
};

async function settle(): Promise<void> {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(400);
  });
}

async function show(
  sources: Record<string, SourceAttributes>,
  more: Partial<InputSelectorConfig> = {},
  attributes: Record<string, unknown> = {}
): Promise<void> {
  const ids = Object.keys(sources);
  const value: SchemaValue = ids.length === 0 ? { type: "none" } : { type: "entity", value: ids, attributes: sources };
  const hass: SelectorHass = {
    localize: () => "",
    language: "en",
    states: {
      "sensor.a": state("sensor.a", "Source A", attributes),
      "sensor.b": state("sensor.b", "Source B"),
    },
    entities: { "sensor.own": { entity_id: "sensor.own", platform: "haeo" } },
    callWS: callWS as unknown as NonNullable<SelectorHass["callWS"]>,
    connection,
  };
  await act(() => {
    render(
      <InputField
        config={{ ...config, ...more }}
        value={value}
        hass={hass}
        label="Import price"
        required={false}
        disabled={false}
        t={t}
        onChange={onChange}
      />,
      container
    );
  });
  await settle();
}

function button(label: string): HTMLButtonElement {
  const found = Array.from(container.querySelectorAll("button")).find(
    (candidate) => candidate.getAttribute("aria-label") === label || candidate.textContent === label
  );
  if (found === undefined) {
    throw new Error(`No button ${label}`);
  }
  return found;
}

async function press(label: string): Promise<void> {
  await act(() => button(label).click());
  await settle();
}

type Selector = HTMLElement & { label: string; helper: string; value: unknown; selector: Record<string, unknown> };

const selectors = (): Selector[] => Array.from(container.querySelectorAll<Selector>("ha-selector"));

function box(label: string): Selector {
  const found = selectors().find((selector) => selector.label === label);
  if (found === undefined) {
    throw new Error(`No box ${label}`);
  }
  return found;
}

async function fill(label: string, value: unknown): Promise<void> {
  await act(() => {
    box(label).dispatchEvent(new CustomEvent("value-changed", { detail: { value }, bubbles: true, composed: true }));
  });
  await settle();
}

const attributes = (): HTMLInputElement[] =>
  Array.from(container.querySelectorAll<HTMLInputElement>(".attributes input"));
const attributeNames = (chosen = false): (string | undefined)[] =>
  attributes()
    .filter(({ checked }) => checked || !chosen)
    .map((input) => input.closest("label")?.textContent);

/** Tick an attribute, or untick it when it is ticked. */
async function tick(name: string): Promise<void> {
  await act(() => attributes()[attributeNames().indexOf(name)]?.click());
  await settle();
}

async function fillSource(): Promise<void> {
  await tick("items");
  await fill("source_time", SOURCE.time);
  await fill("source_value", SOURCE.value);
  await fill("source_unit", SOURCE.unit);
  await fill("source_interpolation", SOURCE.interpolation);
}

const messages = (kind: string): (string | null)[] =>
  Array.from(container.querySelectorAll(`.message.${kind}`)).map((message) => message.textContent);

describe("an empty field", () => {
  it("offers to choose a sensor or to make a new series", async () => {
    await show({});
    expect(container.querySelector<HTMLInputElement>("input[role=combobox]")?.placeholder).toBe("sensor_or_value");
    expect(container.querySelector(".tokens .pill")?.textContent).toBe("build_from_sensors");
  });

  it("opens the dialog from the button without opening the list of sensors", async () => {
    await show({});
    await press("build_from_sensors");
    expect(container.querySelector("ha-dialog")).not.toBeNull();
    expect(container.querySelector("[role=listbox]")).toBeNull();
  });

  it("opens the dialog from the button while the list of sensors is open, and does not come back to the list", async () => {
    await show({});
    const input = container.querySelector<HTMLInputElement>("input[role=combobox]")!;
    await act(() => input.focus());
    expect(input.getAttribute("aria-expanded")).toBe("true");
    const down = new MouseEvent("mousedown", { bubbles: true, cancelable: true });
    await act(() => {
      button("build_from_sensors").dispatchEvent(down);
    });
    // The list closes only with the click, so the button is still under the pointer then
    expect(down.defaultPrevented).toBe(true);
    expect(input.getAttribute("aria-expanded")).toBe("true");

    await press("build_from_sensors");
    expect(container.querySelector("ha-dialog")).not.toBeNull();
    expect(input.getAttribute("aria-expanded")).toBe("false");
    await press("cancel");
    expect(document.activeElement).toBe(button("build_from_sensors"));
    expect(input.getAttribute("aria-expanded")).toBe("false");
  });

  it("makes room for what is typed", async () => {
    await show({});
    const input = container.querySelector<HTMLInputElement>("input[role=combobox]")!;
    await act(() => {
      input.value = "nord";
      input.dispatchEvent(new Event("input", { bubbles: true }));
    });
    expect(container.querySelector(".tokens .pill")).toBeNull();
  });

  it("offers no new series when the field takes none", async () => {
    await show({}, { attribute_units: undefined as unknown as string[] });
    expect(container.querySelector(".tokens .pill")).toBeNull();
  });

  it("makes a series from the one source, which is the base without asking", async () => {
    await show({});
    await press("build_from_sensors");
    expect(selectors().map((selector) => selector.label)).toEqual(["source_sensor"]);

    await fill("source_sensor", "sensor.a");
    expect(selectors().map((selector) => selector.label)).not.toContain("source_use_as");
    expect(
      selectors()
        .slice(1)
        .every(({ value }) => value === undefined)
    ).toBe(true);
    expect(button("add").disabled).toBe(true);
    await fillSource();
    expect(onChange).not.toHaveBeenCalled();
    await press("add");

    expect(onChange).toHaveBeenCalledWith({ type: "entity", value: ["sensor.a"], attributes: { "sensor.a": SOURCE } });
    expect(container.querySelector("ha-dialog")).toBeNull();
    expect(formEvents).toEqual([]);
  });
});

describe("the dialog of a source", () => {
  it("lists the attributes that hold a list or table, to tick one or more", async () => {
    await show({ "sensor.a": SOURCE });
    await press("edit Source A");
    expect(container.querySelector(".attributes legend")?.textContent).toBe("source_attribute");
    expect([attributeNames(), attributeNames(true)]).toEqual([["items"], ["items"]]);
    expect(box("source_unit").selector).toEqual({ select: { options: ["€/kWh", "€/MWh"], mode: "dropdown" } });
  });

  it("still shows an attribute and unit that were chosen but are not offered now", async () => {
    await show({ "sensor.a": { ...SOURCE, attribute: ["gone"], unit: "kr/kWh" } });
    await press("edit Source A");
    expect([attributeNames(), attributeNames(true)]).toEqual([["items", "gone"], ["gone"]]);
    await tick("items");
    expect(attributeNames(true)).toEqual(["items", "gone"]);
    await tick("gone");
    expect(attributeNames()).toEqual(["items"]);
    await tick("items");
    expect(attributeNames(true)).toEqual([]);
    expect(button("save").disabled).toBe(true);
    expect(box("source_unit").selector).toMatchObject({ select: { options: ["€/kWh", "€/MWh", "kr/kWh"] } });
  });

  it("says which lists are empty now, and that they can be chosen", async () => {
    await show({ "sensor.a": SOURCE }, {}, { tomorrow: [], table: {} });
    await press("edit Source A");
    expect(attributeNames()).toEqual(["items", "tomorrowempty_now", "tableempty_now"]);
    expect(container.querySelector(".attributes .source-item")?.textContent).toBe("empty_list");
    await tick("tomorrowempty_now");
    await press("save");
    expect(onChange.mock.lastCall?.[0]).toMatchObject({
      attributes: { "sensor.a": { attribute: ["items", "tomorrow"] } },
    });
  });

  it("does not speak of empty lists when there are none", async () => {
    await show({ "sensor.a": SOURCE });
    await press("edit Source A");
    expect(container.querySelector(".attribute-empty, .attributes .source-item")).toBeNull();
  });

  it("leaves out the field's other sensors and HAEO's own", async () => {
    await show({ "sensor.a": SOURCE });
    await press("add_source");
    expect(box("source_sensor").selector).toEqual({
      entity: { filter: [{ domain: "sensor" }], exclude_entities: ["sensor.a", "sensor.own"] },
    });
  });

  it("asks what happens with another source, and explains it", async () => {
    await show({ "sensor.a": SOURCE });
    await press("add_source");
    await fill("source_sensor", "sensor.b");
    await fillSource();
    expect(button("add").disabled).toBe(true);
    await fill("source_use_as", "append");

    expect(box("source_use_as").helper).toMatch(/^used_append Source A/);
    await press("add");
    expect(onChange).toHaveBeenCalledWith({
      type: "entity",
      value: ["sensor.a", "sensor.b"],
      attributes: { "sensor.a": SOURCE, "sensor.b": APPENDED },
    });
  });

  it("saves changes in the source's place, and drops them on cancel", async () => {
    await show({ "sensor.a": SOURCE, "sensor.b": APPENDED });
    await press("edit Source A");
    await fill("source_end", "{{ value.to }}");
    await press("cancel");
    expect(onChange).not.toHaveBeenCalled();

    await press("edit Source A");
    expect(box("source_end").value).toBeUndefined();
    await fill("source_end", "{{ value.to }}");
    await press("save");
    expect(onChange).toHaveBeenCalledWith({
      type: "entity",
      value: ["sensor.a", "sensor.b"],
      attributes: { "sensor.a": { ...SOURCE, end: "{{ value.to }}" }, "sensor.b": APPENDED },
    });
  });

  it("cannot be saved with an error, and says what it is", async () => {
    reports["sensor.a"] = described({ error: { key: "source_empty", placeholders: { attribute: "items" } } });
    await show({ "sensor.a": SOURCE });
    await press("edit Source A");
    expect(button("save").disabled).toBe(true);
    expect(messages("error")).toContain("error_source_empty items source_end");
  });

  it("can be saved with a warning", async () => {
    reports["sensor.a"] = described({ warnings: [{ key: "fill_without_end" }] });
    await show({ "sensor.a": SOURCE });
    await press("edit Source A");
    expect(messages("warning").length).toBeGreaterThan(0);
    expect(button("save").disabled).toBe(false);
  });

  it("cannot be saved until the latest change is checked", async () => {
    await show({ "sensor.a": SOURCE });
    await press("edit Source A");
    await act(() => {
      box("source_value").dispatchEvent(new CustomEvent("value-changed", { detail: { value: "{{ value.x }}" } }));
    });
    expect(button("save").disabled).toBe(true);
    await settle();
    expect(button("save").disabled).toBe(false);
  });

  it("says when HAEO cannot check the series", async () => {
    callWS.mockRejectedValue({ code: "unknown", message: "No connection" });
    await show({ "sensor.a": SOURCE });
    await press("edit Source A");
    expect(messages("error")).toContain("error_preview No connection");
    expect(button("save").disabled).toBe(true);
  });

  it("takes the focus when it opens, and gives it back when it closes", async () => {
    await show({ "sensor.a": SOURCE });
    button("edit Source A").focus();
    await press("edit Source A");
    container.querySelector("ha-dialog")?.dispatchEvent(new CustomEvent("opened"));
    expect(document.activeElement?.className).toBe("dialog-content");
    await press("cancel");
    expect(document.activeElement).toBe(button("edit Source A"));
  });

  it("titles and fills the dialog of newer versions of Home Assistant its own way", async () => {
    const newDialog = { prototype: { headerTitle: undefined } };
    vi.spyOn(customElements, "get").mockReturnValue(newDialog as unknown as CustomElementConstructor);
    await show({ "sensor.a": SOURCE });
    await press("edit Source A");
    expect(container.querySelector("ha-dialog")).toMatchObject({
      headerTitle: "Source A",
      preventScrimClose: true,
      open: true,
    });
    expect(container.querySelector(".dialog-actions")?.getAttribute("slot")).toBe("footer");
  });

  it("keeps its keys and events from the form, and closes on Escape and on its own close", async () => {
    await show({ "sensor.a": SOURCE });
    for (const close of [
      new KeyboardEvent("keydown", { key: "Escape", bubbles: true, composed: true }),
      new CustomEvent("closed", { bubbles: true, composed: true }),
    ]) {
      await press("edit Source A");
      const dialog = container.querySelector("ha-dialog");
      dialog?.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true, composed: true }));
      dialog?.dispatchEvent(new CustomEvent("opened", { bubbles: true, composed: true }));
      // A dropdown inside the dialog reports closing too, which is not the dialog's
      box("source_unit").dispatchEvent(new CustomEvent("closed", { bubbles: true, composed: true }));
      expect(container.querySelector("ha-dialog")).not.toBeNull();
      await act(() => {
        dialog?.dispatchEvent(close);
      });
      expect(container.querySelector("ha-dialog")).toBeNull();
    }
    expect(formEvents).toEqual([]);
  });
});

describe("the time, end, and value of a source", () => {
  const result = (): string | undefined => container.querySelector(".item-result")?.textContent ?? undefined;
  const names = (): (string | null)[] =>
    Array.from(container.querySelectorAll(".item-name")).map((name) => name.textContent);
  const editor = (): Selector => box("");

  it("are picked from the names an item has, with an example of each", async () => {
    await show({ "sensor.a": SOURCE });
    await press("edit Source A");
    for (const label of ["source_time", "source_end", "source_value"]) {
      expect(box(label).selector).toEqual({
        select: {
          mode: "dropdown",
          options: [
            { value: "{{ value.from }}", label: "from (2026-12-23)" },
            { value: "{{ value.amount }}", label: "amount (1)" },
          ],
        },
      });
    }
    expect(box("source_time").value).toBe("{{ value.from }}");
    expect(selectors().some((selector) => "template" in selector.selector)).toBe(false);
    expect(rendered).toEqual([]);
  });

  it("can be a template, which starts as the name that was picked", async () => {
    await show({ "sensor.a": SOURCE });
    await press("edit Source A");
    expect(button("template: source_value").title).toBe("template");
    await press("template: source_value");
    expect(button("pick_value: source_value").title).toBe("pick_value");
    expect(editor().value).toBe("{{ value.amount }}");
    expect(container.querySelector(".source-item")?.textContent).toBe('item {"from":"2026-12-23","amount":1}');

    await fill("", "{{ value.amount * 2 }}");
    await press("save");
    expect(onChange.mock.lastCall?.[0]).toMatchObject({
      attributes: { "sensor.a": { value: "{{ value.amount * 2 }}" } },
    });
  });

  it("go back from a template to a name, or to nothing", async () => {
    await show({ "sensor.a": { ...SOURCE, end: "{{ value.from }}x" } });
    await press("edit Source A");
    expect(editor().value).toBe("{{ value.from }}x");
    await press("pick_value: source_end");
    expect(box("source_end").value).toBeUndefined();
    expect(selectors().some((selector) => "template" in selector.selector)).toBe(false);
    await fill("source_end", "{{ value.from }}");

    // A template that is still only the name goes back to it
    await press("template: source_end");
    await press("pick_value: source_end");
    expect(box("source_end").value).toBe("{{ value.from }}");
    await fill("source_end", undefined);
    await press("save");
    expect(onChange.mock.lastCall?.[0]).toEqual({
      type: "entity",
      value: ["sensor.a"],
      attributes: { "sensor.a": SOURCE },
    });
  });

  it("show what a template gives for the first item, as Home Assistant renders it", async () => {
    await show({ "sensor.a": { ...SOURCE, value: "{{ value.amount * 2 }}" } });
    await press("edit Source A");
    expect(rendered.map(({ template }) => template)).toEqual([
      '{% set value = state_attr("sensor.a", "items")[0] %}{{ value.amount * 2 }}',
    ]);
    expect(result()).toBeUndefined();
    await act(() => rendered[0]?.answer({ result: 2 }));
    expect(result()).toBe("template_gives 2 €/kWh");
    // Calculating with fractions leaves a remainder that says nothing
    await act(() => rendered[0]?.answer({ result: 0.5977399999999999 }));
    expect(result()).toBe("template_gives 0.59774 €/kWh");
    await act(() => rendered[0]?.answer({ result: "2026-12-23T00:00:00+01:00" }));
    expect(result()).toBe("template_gives 2026-12-23T00:00:00+01:00 €/kWh");

    await act(() => {
      editor().dispatchEvent(new CustomEvent("value-changed", { detail: { value: "{{ value.amount * 3 }}" } }));
    });
    // The old result is not the new template's
    expect(result()).toBeUndefined();
    await settle();
    expect(stopped).toBe(1);
    await act(() => rendered[1]?.answer({ result: 3 }));
    expect(result()).toBe("template_gives 3 €/kWh");
    await press("cancel");
    expect(stopped).toBe(2);
  });

  it("say why a template fails while the source is not filled in, and leave it to HAEO after", async () => {
    await show({});
    await press("build_from_sensors");
    await fill("source_sensor", "sensor.a");
    await tick("items");
    await press("template: source_time");
    await fill("", "{{ value.form }}");
    await act(() => rendered[0]?.answer({ error: "no attribute 'form' at 105" }));
    expect(messages("error")).toEqual(["template_fails no attribute 'form'"]);

    await fill("source_value", SOURCE.value);
    await fill("source_unit", SOURCE.unit);
    await fill("source_interpolation", SOURCE.interpolation);
    expect(messages("error")).toEqual([]);
  });

  it("say why Home Assistant does not render a template", async () => {
    refuse = "Unexpected end";
    await show({});
    await press("build_from_sensors");
    await fill("source_sensor", "sensor.a");
    await tick("items");
    await press("template: source_time");
    await fill("", "{{ value");
    expect(messages("error")).toEqual(["template_fails Unexpected end"]);
    await press("cancel");
  });

  it("come back to the template and the name when switching between them", async () => {
    await show({ "sensor.a": SOURCE });
    await press("edit Source A");
    await press("template: source_value");
    await fill("", "{{ value.amount * 2 }}");
    await press("pick_value: source_value");
    expect(box("source_value").value).toBe(SOURCE.value);
    await fill("source_value", "{{ value.from }}");
    await press("template: source_value");
    expect(editor().value).toBe("{{ value.amount * 2 }}");
    await press("pick_value: source_value");
    expect(box("source_value").value).toBe("{{ value.from }}");
  });

  it("start the template as the picked name again once it was changed back to a name", async () => {
    await show({ "sensor.a": { ...SOURCE, value: "{{ value.amount * 2 }}" } });
    await press("edit Source A");
    await press("pick_value: source_value");
    await press("template: source_value");
    expect(editor().value).toBe("{{ value.amount * 2 }}");
    await fill("", SOURCE.value);
    await press("pick_value: source_value");
    await fill("source_value", "{{ value.from }}");
    await press("template: source_value");
    expect(editor().value).toBe("{{ value.from }}");
  });

  it("have a button for each name, which puts it in the template", async () => {
    await show({ "sensor.a": SOURCE });
    await press("edit Source A");
    await press("template: source_end");
    expect(names()).toEqual(["value.from", "value.amount"]);
    await press("value.from");
    expect(editor().value).toBe("{{ value.from }}");
    await press("value.amount");
    expect(editor().value).toBe("{{ value.from }}{{ value.amount }}");
  });

  it("put a name where the cursor is in Home Assistant's editor", async () => {
    await show({ "sensor.a": SOURCE });
    await press("edit Source A");
    await press("template: source_value");
    const codemirror = {
      state: { replaceSelection: (text: string) => `with ${text}` },
      dispatch: vi.fn(),
      focus: vi.fn(),
    };
    const template = document.createElement("ha-selector-template");
    template
      .attachShadow({ mode: "open" })
      .append(Object.assign(document.createElement("ha-code-editor"), { codemirror }));
    editor().attachShadow({ mode: "open" }).append(template);
    // The button must not take the focus from the editor
    const down = new MouseEvent("mousedown", { bubbles: true, cancelable: true });
    button("value.from").dispatchEvent(down);
    expect(down.defaultPrevented).toBe(true);
    await press("value.from");
    expect(codemirror.dispatch).toHaveBeenCalledWith("with value.from");
    expect(codemirror.focus).toHaveBeenCalled();
  });

  it("keep a template while the sensor has no items to show", async () => {
    await show({ "sensor.a": { ...SOURCE, attribute: ["gone"] } });
    await press("edit Source A");
    expect(editor().value).toBe(SOURCE.time);
    expect(container.querySelector("[aria-label^=pick_value]")).toBeNull();
    expect(names()).toEqual([]);
    expect(container.querySelector(".source-item")).toBeNull();
    expect(rendered).toEqual([]);
  });
});

describe("a field with sources", () => {
  it("shows a line for each with its rule and warnings, and the graph, instead of the search", async () => {
    reports["sensor.b"] = described({ warnings: [{ key: "adds_nothing" }] });
    await show({ "sensor.a": SOURCE, "sensor.b": APPENDED });

    expect(container.querySelector("input[role=combobox]")).toBeNull();
    expect(Array.from(container.querySelectorAll(".source-name")).map((name) => name.textContent)).toEqual([
      "Source A",
      "Source B",
    ]);
    expect(messages("warning")).toEqual(["warning_adds_nothing_append Source A"]);
    expect(container.querySelectorAll(".series-line")).toHaveLength(1);
    expect(container.querySelector(".series-axis")?.textContent).toContain("1 ~ 2 €/kWh");
    expect(callWS).toHaveBeenCalledWith({
      type: "haeo/sources_preview",
      entry_id: "hub",
      output_type: "price",
      non_negative: false,
      attributes: { "sensor.a": SOURCE, "sensor.b": APPENDED },
    });
  });

  it.each([
    [{ "sensor.a": APPENDED, "sensor.b": APPENDED }, "error_no_base"],
    [{ "sensor.a": SOURCE, "sensor.b": SOURCE }, "error_many_bases"],
  ])("says when there is not exactly one base", async (sources, expected) => {
    await show(sources);
    expect(messages("error")).toEqual([expected]);
  });

  it("empties when its last source is removed", async () => {
    await show({ "sensor.a": SOURCE });
    await press("remove Source A");
    expect(onChange).toHaveBeenCalledWith({ type: "none" });
  });
});

describe("removeSource", () => {
  it("makes the one source left the base", () => {
    expect(removeSource({ "sensor.a": SOURCE, "sensor.b": APPENDED }, "sensor.a")).toEqual({ "sensor.b": SOURCE });
  });

  it("leaves choosing a new base among several to the user", () => {
    const left = { "sensor.b": APPENDED, "sensor.c": APPENDED };
    expect(removeSource({ "sensor.a": SOURCE, ...left }, "sensor.a")).toEqual(left);
  });
});

describe("completeSource", () => {
  it("needs every box but the end", () => {
    expect(completeSource(SOURCE)).toEqual(SOURCE);
    expect(completeSource({ ...SOURCE, end: " " })).toEqual(SOURCE);
    for (const key of ["attribute", "time", "value", "unit", "interpolation", "use_as"] as const) {
      const rest = Object.fromEntries(Object.entries(SOURCE).filter(([name]) => name !== key));
      expect(completeSource(rest)).toBeNull();
    }
  });
});

describe("graphGeometry", () => {
  it("scales every piece to the whole series, down to zero", () => {
    const geometry = graphGeometry([
      {
        source: "a",
        points: [
          [0, 1],
          [50, 1],
        ],
      },
      {
        source: "b",
        points: [
          [50, 2],
          [100, 2],
        ],
      },
    ]);
    expect(geometry.lines).toEqual([
      { source: "a", points: "0.0,40.0 300.0,40.0" },
      { source: "b", points: "300.0,4.0 600.0,4.0" },
    ]);
    expect([geometry.start, geometry.end, geometry.min, geometry.max, geometry.zero]).toEqual([0, 100, 1, 2, 76]);
  });
});
