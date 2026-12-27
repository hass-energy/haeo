import { render } from "preact";
import { act } from "preact/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { FoundSettings, SourceSettings } from "./source-settings";
import type { ItemKinds, SourcesReport, SourceReport } from "./sources-report";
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
  pieces: [
    {
      source: "sensor.a",
      published: true,
      points: [
        [3600, 1],
        [7200, 2],
      ],
    },
  ],
  used: [[3600, 7200]],
  warnings: [],
  ...more,
});

let container: HTMLElement;
let onChange: ReturnType<typeof vi.fn<(value: SchemaValue) => void>>;
/** The sensors that can be read, or null when Home Assistant does not say. */
let sensors: string[] | null;
let callWS: ReturnType<typeof vi.fn<(message: Record<string, unknown>) => Promise<unknown>>>;
/** What each sensor of the next preview is described as. */
let reports: Record<string, SourceReport>;
/** What the next preview says about the one series they make. */
let series: Partial<SourcesReport>;
/** How the next sensor that is chosen can be read, or null when Home Assistant fails to say. */
let settings: SourceSettings | null;
let formEvents: string[];
/** The templates Home Assistant renders, what it answers, and those it stopped rendering. */
let rendered: { template: string; answer: (event: Record<string, unknown>) => void }[];
let stopped: number;
let refuse: string | null;

const FORM_EVENTS = ["keydown", "value-changed", "closed", "opened", "expanded-will-change", "expanded-changed"];

beforeEach(() => {
  vi.useFakeTimers();
  reports = {};
  series = {};
  settings = { keeps: false, found: null };
  formEvents = [];
  rendered = [];
  stopped = 0;
  refuse = null;
  sensors = null;
  container = document.createElement("div");
  // Stands in for the form around the field, which must hear nothing from the dialog
  for (const name of FORM_EVENTS) {
    container.addEventListener(name, () => formEvents.push(name));
  }
  document.body.append(container);
  onChange = vi.fn<(value: SchemaValue) => void>();
  callWS = vi.fn<(message: Record<string, unknown>) => Promise<unknown>>((message) => {
    if (message["type"] === "haeo/source_sensors") {
      return sensors === null ? Promise.reject(new Error("No connection")) : Promise.resolve(sensors);
    }
    if (message["type"] === "haeo/source_settings") {
      return settings === null ? Promise.reject(new Error("No connection")) : Promise.resolve(settings);
    }
    const ids = Object.keys(message["attributes"] as object);
    const report: SourcesReport = {
      sources: Object.fromEntries(ids.map((id) => [id, reports[id] ?? described()])),
      pieces: described().pieces,
      warnings: [],
      kinds: Object.fromEntries(ids.map((id) => [id, []])),
      ...series,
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
  more: Record<string, unknown> = {},
  value = "0"
): NonNullable<SelectorHass["states"][string]> => ({
  entity_id: entityId,
  state: value,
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
  attributes: Record<string, unknown> = {},
  sensorState?: string
): Promise<void> {
  const ids = Object.keys(sources);
  const value: SchemaValue = ids.length === 0 ? { type: "none" } : { type: "entity", value: ids, attributes: sources };
  const hass: SelectorHass = {
    localize: () => "",
    language: "en",
    locale: { language: "en", time_zone: "server" },
    config: { time_zone: "UTC" },
    states: {
      "sensor.a": state("sensor.a", "Source A", attributes, sensorState),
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

type Panel = HTMLElement & { header: string; secondary: string; expanded: boolean; noCollapse: boolean };

const panel = (): Panel => container.querySelector<Panel>("ha-expansion-panel")!;

/** Open or close the panel, as Home Assistant reports it. */
async function toggle(expanded: boolean): Promise<void> {
  await act(() => {
    for (const name of ["expanded-will-change", "expanded-changed"]) {
      panel().dispatchEvent(new CustomEvent(name, { detail: { expanded }, bubbles: true, composed: true }));
    }
  });
}

const messages = (kind: string): (string | null)[] =>
  Array.from(container.querySelectorAll(`.message.${kind}`)).map((message) => message.textContent);

describe("an empty field", () => {
  it("offers to choose a sensor or to make a new series", async () => {
    await show({});
    expect(container.querySelector<HTMLInputElement>("input[role=combobox]")?.placeholder).toBe("sensor_or_value");
    expect(container.querySelector(".tokens .pill")?.textContent).toBe("configure_data");
  });

  it("opens the dialog from the button without opening the list of sensors", async () => {
    await show({});
    await press("configure_data");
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
      button("configure_data").dispatchEvent(down);
    });
    // The list closes only with the click, so the button is still under the pointer then
    expect(down.defaultPrevented).toBe(true);
    expect(input.getAttribute("aria-expanded")).toBe("true");

    await press("configure_data");
    expect(container.querySelector("ha-dialog")).not.toBeNull();
    expect(input.getAttribute("aria-expanded")).toBe("false");
    await press("cancel");
    expect(document.activeElement).toBe(button("configure_data"));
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
    await press("configure_data");
    expect(selectors().map((selector) => selector.label)).toEqual(["source_sensor"]);

    await fill("source_sensor", "sensor.a");
    expect(selectors().map((selector) => selector.label)).not.toContain("source_role");
    expect(
      selectors()
        .slice(1)
        .every(({ value }) => value === undefined)
    ).toBe(true);
    expect(button("add").disabled).toBe(true);
    await fillSource();
    expect(onChange).not.toHaveBeenCalled();
    expect(button("add").disabled).toBe(true);
    await fill("mark_as", "published");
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

  it("says which lists are empty now, which can be chosen", async () => {
    await show({ "sensor.a": SOURCE }, {}, { tomorrow: [], table: {} });
    await press("edit Source A");
    expect(attributeNames()).toEqual(["items", "tomorrowempty_now", "tableempty_now"]);
    await tick("tomorrowempty_now");
    await press("save");
    expect(onChange.mock.lastCall?.[0]).toMatchObject({
      attributes: { "sensor.a": { attribute: ["items", "tomorrow"] } },
    });
  });

  it("offers only the sensors that can be read, and the one it has", async () => {
    sensors = ["sensor.b"];
    const offered = (): unknown => (box("source_sensor").selector as { entity: object }).entity;
    await show({ "sensor.a": SOURCE });
    await press("edit Source A");
    expect(offered()).toMatchObject({ include_entities: ["sensor.b", "sensor.a"] });
    expect(callWS).toHaveBeenCalledWith({ type: "haeo/source_sensors", output_type: "price" });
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
    await fill("source_role", "append");

    expect(container.querySelector(".source-about")?.textContent).toMatch(/^used_append Source A/);
    await fill("mark_as", "published");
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

describe("the values of a source", () => {
  it("are open for a new source, and can be closed once they are filled in", async () => {
    await show({});
    await press("configure_data");
    await fill("source_sensor", "sensor.a");
    expect(panel()).toMatchObject({ header: "source_values", secondary: "", expanded: true, noCollapse: true });
    await fillSource();
    expect(panel()).toMatchObject({ expanded: true, noCollapse: false });

    await toggle(false);
    expect(panel()).toMatchObject({
      secondary: "items · from, amount · €/kWh · previous",
      expanded: false,
      noCollapse: false,
    });
    await toggle(true);
    expect(panel()).toMatchObject({ secondary: "", expanded: true });
    expect(formEvents).toEqual([]);
  });

  it("are closed for a source that has them, with what they are in one line", async () => {
    await show({ "sensor.a": { ...SOURCE, attribute: ["items", "gone"], value: "{{ value.amount * 2 }}" } });
    await press("edit Source A");
    expect(panel()).toMatchObject({
      secondary: "items, gone · from, source_template · €/kWh · previous",
      expanded: false,
      noCollapse: false,
    });
  });

  it("open for an error, and stay open once it is solved", async () => {
    reports["sensor.a"] = described({ error: { key: "source_empty", placeholders: { attribute: "items" } } });
    await show({ "sensor.a": SOURCE });
    await press("edit Source A");
    expect(panel()).toMatchObject({ expanded: true, noCollapse: true });
    reports = {};
    await fill("source_end", "{{ value.to }}");
    expect(panel()).toMatchObject({ expanded: true, noCollapse: false });
  });

  it("never hide a warning", async () => {
    reports["sensor.a"] = described({ warnings: [{ key: "fill_without_end" }] });
    await show({ "sensor.a": SOURCE });
    await press("edit Source A");
    expect(panel().expanded).toBe(false);
    const warnings = Array.from(container.querySelectorAll("ha-dialog .message.warning"));
    expect(warnings).toHaveLength(1);
    expect(warnings[0]?.closest("ha-expansion-panel")).toBeNull();
  });
});

describe("the time, end, and value of a source", () => {
  const result = (): string | undefined =>
    container.querySelector(".item-lines [role=status]")?.textContent ?? undefined;
  const editor = (): Selector => box("");
  const today = [{ from: "2026-12-23", amount: 1 }];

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
    expect(Array.from(container.querySelectorAll(".item-lines > *")).map((part) => part.textContent)).toEqual([
      "value",
      '{"from":"2026-12-23","amount":1}',
    ]);
    // What the name gives is in the item already
    await act(() => rendered[0]?.answer({ result: 1 }));
    expect(result()).toBeUndefined();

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
    expect(result()).toBe("1 → 2 €/kWh");
    // Calculating with fractions leaves a remainder that says nothing
    await act(() => rendered[0]?.answer({ result: 0.5977399999999999 }));
    expect(result()).toBe("1 → 0.59774 €/kWh");
    await act(() => rendered[0]?.answer({ result: "2026-12-23T00:00:00+01:00" }));
    expect(result()).toBe("1 → 2026-12-23T00:00:00+01:00 €/kWh");

    await act(() => {
      editor().dispatchEvent(new CustomEvent("value-changed", { detail: { value: "{{ value.amount * 3 }}" } }));
    });
    // The old result is not the new template's
    expect(result()).toBeUndefined();
    await settle();
    expect(stopped).toBe(1);
    await act(() => rendered[1]?.answer({ result: 3 }));
    expect(result()).toBe("1 → 3 €/kWh");
    await press("cancel");
    expect(stopped).toBe(2);
  });

  it.each([
    [{ value: "{{ value.amount + value.from | int }}" }, 5, "5 €/kWh"],
    [{ end: "{{ value.from }}T01:00" }, "2026-12-23T01:00", "2026-12-23 → 2026-12-23T01:00"],
  ])("show what the sensor has beside it when that is one value", async (changes, answer, expected) => {
    await show({ "sensor.a": { ...SOURCE, ...changes } });
    await press("edit Source A");
    await act(() => rendered[0]?.answer({ result: answer }));
    expect(result()).toBe(expected);
  });

  it("say why a template fails while the source is not filled in, and leave it to HAEO after", async () => {
    await show({});
    await press("configure_data");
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
    await press("configure_data");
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

  it("stay picked when only a list that is empty now is left, with the names of the sensor's other lists", async () => {
    await show(
      { "sensor.a": { ...SOURCE, attribute: ["items", "tomorrow"] } },
      {},
      { items: [1], tomorrow: [], today }
    );
    await press("edit Source A");
    await tick("items");
    for (const [label, value] of [
      ["source_time", SOURCE.time],
      ["source_end", undefined],
      ["source_value", SOURCE.value],
    ] as const) {
      expect(box(label).value).toBe(value);
      expect(box(label).selector).toMatchObject({
        select: { options: [{ label: "from (2026-12-23)" }, { label: "amount (1)" }] },
      });
    }
    expect(selectors().some((selector) => "template" in selector.selector)).toBe(false);
  });

  it("stay picked while no list is ticked or none has items", async () => {
    await show({ "sensor.a": SOURCE });
    await press("edit Source A");
    await tick("items");
    expect(box("source_time")).toMatchObject({
      value: SOURCE.time,
      selector: { select: { options: [{ value: SOURCE.time, label: "from" }] } },
    });
    expect(selectors().some((selector) => "template" in selector.selector)).toBe(false);
  });

  it("can go back from a template while the sensor has no items to show", async () => {
    await show({ "sensor.a": { ...SOURCE, value: "{{ value.amount * 2 }}" } }, {}, { items: [] });
    await press("edit Source A");
    expect(editor().value).toBe("{{ value.amount * 2 }}");
    expect(container.querySelector(".item-lines")).toBeNull();
    expect(rendered).toEqual([]);
    await press("pick_value: source_value");
    expect(box("source_value").value).toBeUndefined();
    await press("template: source_value");
    expect(editor().value).toBe("{{ value.amount * 2 }}");
  });
});

describe("a sensor that is chosen", () => {
  const FOUND: FoundSettings = {
    attribute: "items",
    time: "start",
    end: "end",
    value: "price",
    unit: "€/MWh",
    interpolation: "linear",
    more: [],
  };
  const NO_VALUE: FoundSettings = { attribute: "items", time: "start", end: "end", more: [] };
  const CALCULATED: SourceAttributes = { ...SOURCE, value: "{{ (value.amount + 0.1) * 1.21 }}", end: "{{ value.to }}" };
  const boxes = (): unknown[] =>
    ["source_time", "source_end", "source_value", "source_unit", "source_interpolation"].map(
      (label) => selectors().find((selector) => selector.label === label)?.value
    );
  const editor = (): Selector => box("");
  /** Choose a sensor. What it gives is described only once it is known how to read it. */
  const choose = async (entityId: string): Promise<void> => {
    await fill("source_sensor", entityId);
    await settle();
  };
  const title = (): unknown => container.querySelector<HTMLElement & { heading?: string }>("ha-dialog")?.heading;

  it("fills in the dialog, for the user to check", async () => {
    settings = { keeps: false, found: FOUND };
    await show({});
    await press("configure_data");
    await choose("sensor.a");
    expect(callWS).toHaveBeenCalledWith({
      type: "haeo/source_settings",
      entry_id: "hub",
      entity_id: "sensor.a",
      output_type: "price",
    });
    expect(attributeNames(true)).toEqual(["items"]);
    expect(boxes()).toEqual(["{{ value.start }}", "{{ value.end }}", "{{ value.price }}", "€/MWh", "linear"]);
    expect(messages("success")).toEqual(["filled_all"]);
    await fill("mark_as", "published");
    expect(button("add").disabled).toBe(false);
  });

  it("changes nothing when the settings from before read it", async () => {
    settings = { keeps: true, found: FOUND };
    await show({ "sensor.a": { ...CALCULATED, published: "{{ false }}" } });
    await press("edit Source A");
    await choose("sensor.b");
    expect(callWS).toHaveBeenCalledWith(
      expect.objectContaining({ entity_id: "sensor.b", before: { "sensor.b": CALCULATED } })
    );
    expect(editor().value).toBe(CALCULATED.value);
    expect(messages("success")).toEqual([]);
    await fill("mark_as", "published");
    await press("save");
    expect(onChange).toHaveBeenCalledWith({
      type: "entity",
      value: ["sensor.b"],
      attributes: { "sensor.b": CALCULATED },
    });
  });

  it("gets the user's calculation, and its own name as the title", async () => {
    settings = { keeps: false, found: FOUND };
    await show({ "sensor.a": CALCULATED });
    await press("edit Source A");
    expect(title()).toBe("Source A");
    await choose("sensor.b");
    expect(title()).toBe("Source B");
    expect(editor().value).toBe("{{ (value.price + 0.1) * 1.21 }}");
    expect(boxes()).toEqual(["{{ value.start }}", "{{ value.end }}", undefined, "€/MWh", "linear"]);
    expect(panel().expanded).toBe(false);
  });

  it("leaves a value that is not found to the user, and puts it in the calculation", async () => {
    settings = { keeps: false, found: NO_VALUE };
    await show({ "sensor.a": CALCULATED });
    await press("edit Source A");
    await choose("sensor.b");
    expect(messages("warning")).toEqual(["filled_no_value"]);
    expect(messages("error")).toEqual([]);
    expect(panel().expanded).toBe(true);
    expect(box("source_value").value).toBeUndefined();

    // Also after looking at nothing in between
    settings = null;
    await choose("");
    settings = { keeps: false, found: NO_VALUE };
    await choose("sensor.b");
    await fill("source_time", SOURCE.time);
    await fill("source_value", SOURCE.value);
    expect(editor().value).toBe(CALCULATED.value);
    expect(messages("warning")).toEqual([]);
  });

  it("forgets the calculation once another value is written", async () => {
    settings = { keeps: false, found: NO_VALUE };
    await show({ "sensor.a": CALCULATED });
    await press("edit Source A");
    await choose("sensor.b");
    await press("template: source_value");
    await fill("", "{{ 1 }}");
    await press("pick_value: source_value");
    await fill("source_value", SOURCE.value);
    expect(box("source_value").value).toBe(SOURCE.value);
  });

  it.each([
    [{}, "warning", "filled_unclear"],
    [{ items: null }, "error", "filled_nothing"],
    [{ items: [] }, "warning", "filled_no_data"],
  ])("says when it cannot be filled in", async (attributes, kind, expected) => {
    await show({}, {}, attributes);
    await press("configure_data");
    await choose("sensor.a");
    expect(messages(kind)).toEqual([expected]);
    expect(boxes()).toEqual([undefined, undefined, undefined, undefined, undefined]);
    expect(button("add").disabled).toBe(true);
  });

  it.each(["unavailable", "unknown"])("says that it has no data while it is %s", async (value) => {
    await show({}, {}, { items: null }, value);
    await press("configure_data");
    await choose("sensor.a");
    expect(messages("warning")).toEqual(["filled_no_data"]);
    expect(messages("error")).toEqual([]);
  });

  it.each([
    ["is empty", []],
    ["has nothing yet", null],
  ])("ticks tomorrow's list with today's while it %s, and warns when it is not", async (_, tomorrow) => {
    settings = { keeps: false, found: { ...FOUND, attribute: "items_today" } };
    const labels = (): unknown[] =>
      Array.from(container.querySelectorAll<HTMLLabelElement>(".attributes label")).map((label) => [
        label.textContent,
        label.querySelector("input")?.checked,
      ]);
    await show({}, {}, { items_tomorrow: tomorrow, items_today: [{ start: "2026-12-23", price: 1 }] });
    await press("configure_data");
    await choose("sensor.a");
    expect(labels()).toEqual([
      ["items", false],
      ["items_tomorrowempty_now", true],
      ["items_today", true],
    ]);
    expect(messages("warning")).toEqual([]);

    await tick("items_tomorrowempty_now");
    expect(labels()).toContainEqual(["items_tomorrowempty_now", false]);
    expect(messages("warning")).toEqual(["warning_no_tomorrow items_tomorrow"]);
  });

  it("warns of tomorrow's list when a source without it is opened again", async () => {
    const saved = { "sensor.a": { ...SOURCE, attribute: ["items_today"] } };
    await show(saved, {}, { items_today: [{ from: "2026-12-23", amount: 1 }], items_tomorrow: [] });
    await press("edit Source A");
    expect(messages("warning")).toEqual(["warning_no_tomorrow items_tomorrow"]);
    expect(container.querySelector(".message.warning")?.closest("ha-expansion-panel")).toBeNull();
  });

  it("says how to calculate with the value until a template does", async () => {
    await show({ "sensor.a": SOURCE });
    await press("edit Source A");
    expect(container.querySelector(".item-hint")?.textContent).toBe("template_hint {}");
    await press("template: source_value");
    expect(container.querySelector(".item-hint")).toBeNull();
  });

  it("points at the lists that can be added, until they are", async () => {
    settings = { keeps: false, found: { ...FOUND, more: ["tomorrow"] } };
    const hint = (): string | undefined =>
      container.querySelector(".attributes .source-item")?.textContent ?? undefined;
    await show({}, {}, { tomorrow: [{ from: "2026-12-24", amount: 1 }] });
    await press("configure_data");
    await choose("sensor.a");
    expect(hint()).toBe("more_lists");
    await tick("tomorrow");
    expect(hint()).toBeUndefined();
  });

  it("keeps the settings when Home Assistant does not answer", async () => {
    settings = null;
    await show({ "sensor.a": SOURCE });
    await press("edit Source A");
    await choose("sensor.b");
    expect(boxes()).toEqual([SOURCE.time, undefined, SOURCE.value, SOURCE.unit, SOURCE.interpolation]);
  });

  it("is filled in only for the one chosen last, and cannot be saved before", async () => {
    await show({ "sensor.a": SOURCE });
    await press("edit Source A");
    const answers: ((settings: SourceSettings) => void)[] = [];
    callWS.mockImplementation(() => new Promise((resolve) => void answers.push(resolve)));
    await choose("sensor.b");
    expect([box("source_sensor").value, title(), button("save").disabled]).toEqual(["sensor.b", "Source A", true]);
    await choose("sensor.a");
    await act(async () => {
      answers[1]!({ keeps: false, found: FOUND });
      answers[0]!({ keeps: false, found: null });
      await Promise.resolve();
    });
    expect([box("source_sensor").value, box("source_time").value]).toEqual(["sensor.a", "{{ value.start }}"]);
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

describe("which prices are published", () => {
  const DAY = 86400;
  const MARKET = '{{ value.source | default(none) in ["market"] }}';
  const SOURCES: ItemKinds = {
    name: "source",
    sections: [
      { value: "market", start: DAY, end: 2 * DAY },
      { value: "forecast", start: 2 * DAY, end: 8 * DAY + 3600 },
    ],
  };
  const FINAL: ItemKinds = {
    name: "final",
    sections: [
      { value: true, start: DAY, end: 2 * DAY },
      { value: false, start: 3 * DAY, end: 4 * DAY },
      { value: true, start: 4 * DAY, end: 5 * DAY },
    ],
  };
  /** The first and last time {@link described} gives. */
  const [START, END] = ["Jan 1 1:00 AM", "Jan 1 2:00 AM"];
  const ONE: ItemKinds = { name: "currency", sections: [{ value: "EUR", start: 0, end: DAY }] };
  const saved = (): unknown => {
    const value = onChange.mock.lastCall?.[0];
    return value?.type === "entity" ? value.attributes?.["sensor.a"] : undefined;
  };
  const sections = (): Element[] => Array.from(container.querySelectorAll(".timeline-section"));
  /** Each section's name, how it is marked, and the times below it. */
  const timeline = (): string[] =>
    sections().map((section) =>
      [
        section.querySelector(".timeline-name")?.textContent,
        section.querySelector(".timeline-kind")?.className.split(" ")[1],
        ...Array.from(section.querySelectorAll(".timeline-times span")).map((time) => time.textContent),
      ].join("|")
    );
  const mark = async (index: number, value: string): Promise<void> => {
    await act(() => {
      sections()
        [index]?.querySelector("ha-selector")
        ?.dispatchEvent(new CustomEvent("value-changed", { detail: { value }, bubbles: true, composed: true }));
    });
    await settle();
  };

  it("are all of them unless the source says otherwise", async () => {
    series = { kinds: { "sensor.a": [ONE] } };
    await show({ "sensor.a": SOURCE });
    expect(container.querySelector(".source-use")?.textContent).toBe("use_base · about_base");
    await press("edit Source A");
    expect(box("mark_as")).toMatchObject({
      value: "published",
      selector: { select: { options: [{ label: "prices_published" }, { label: "prices_estimated" }] } },
    });
    // One kind has one section, from the sensor's first time to its last
    expect(timeline()).toEqual([`kinds_all|published|${START}|${END}`]);
    expect(container.querySelector(".source-type .source-item")?.textContent).toBe("kinds_one");
    await press("save");
    expect(saved()).toEqual(SOURCE);
  });

  it("are asked only of a price", async () => {
    series = { kinds: { "sensor.a": [SOURCES] } };
    await show({ "sensor.a": SOURCE }, { preview: { output_type: "power", boundaries: false, non_negative: false } });
    await press("edit Source A");
    expect(timeline()).toEqual([]);
    expect(button("save").disabled).toBe(false);
  });

  it("are none of a source that estimates them", async () => {
    await show({ "sensor.a": SOURCE });
    await press("edit Source A");
    await mark(0, "estimated");
    expect(timeline()).toEqual([`kinds_all|estimated|${START}|${END}`]);
    await press("save");
    expect(saved()).toEqual({ ...SOURCE, published: "{{ false }}" });
  });

  it("are marked in a timeline of a new source once it can be read, each kind by the user", async () => {
    series = { kinds: { "sensor.a": [ONE, SOURCES] } };
    await show({});
    await press("configure_data");
    await fill("source_sensor", "sensor.a");
    expect(timeline()).toEqual([]);
    await fillSource();
    expect(timeline()).toEqual(["market|unmarked|Jan 2", "forecast|unmarked|Jan 3|Jan 9 1:00 AM"]);
    expect(container.querySelector(".source-type .source-item")?.textContent).toBe(
      "kinds_named list_and market forecast"
    );
    expect(container.querySelector(".source-type b")?.textContent).toBe("list_and market forecast");
    expect(button("add").disabled).toBe(true);

    await mark(1, "estimated");
    expect(button("add").disabled).toBe(true);
    // What is not marked yet does not keep the series from being described
    expect(callWS.mock.lastCall?.[0]).toMatchObject({ attributes: { "sensor.a": SOURCE } });
    await mark(0, "published");
    expect(timeline()).toEqual(["market|published|Jan 2", "forecast|estimated|Jan 3|Jan 9 1:00 AM"]);
    await press("add");
    expect(saved()).toEqual({ ...SOURCE, published: MARKET });
  });

  it("are marked for a new source also when they are all of one kind", async () => {
    await show({});
    await press("configure_data");
    await fill("source_sensor", "sensor.a");
    await fillSource();
    expect(timeline()).toEqual([`kinds_all|unmarked|${START}|${END}`]);
    expect(button("add").disabled).toBe(true);
    await mark(0, "estimated");
    await press("add");
    expect(saved()).toEqual({ ...SOURCE, published: "{{ false }}" });
  });

  it("have a timeline without times while the sensor cannot be read", async () => {
    reports["sensor.a"] = described({ error: { key: "source_unavailable", placeholders: {} }, pieces: [] });
    series = { kinds: {} };
    await show({ "sensor.a": SOURCE });
    await press("edit Source A");
    expect(timeline()).toEqual(["kinds_all|published|"]);
  });

  it("are marked also before the role next to other sources is chosen", async () => {
    series = { kinds: { "sensor.b": [SOURCES] } };
    await show({ "sensor.a": SOURCE });
    await press("add_source");
    await fill("source_sensor", "sensor.b");
    await fillSource();
    expect(box("source_role").value).toBeUndefined();
    // Read by itself, as what it does with the other source is not known yet
    expect(callWS.mock.lastCall?.[0]).toMatchObject({ attributes: { "sensor.b": SOURCE } });
    expect(Object.keys(callWS.mock.lastCall?.[0]["attributes"] as object)).toEqual(["sensor.b"]);
    expect(container.querySelector("ha-dialog .source-reads, .source-dialog .source-reads")).not.toBeNull();
    await mark(0, "published");
    await mark(1, "estimated");
    expect(button("add").disabled).toBe(true);
    await fill("source_role", "append");
    await fill("source_role", undefined);
    expect(timeline()).toHaveLength(2);
    expect(button("add").disabled).toBe(true);
    await fill("source_role", "append");
    await press("add");
    expect(onChange.mock.lastCall?.[0]).toMatchObject({
      attributes: { "sensor.a": SOURCE, "sensor.b": { ...APPENDED, published: MARKET } },
    });
  });

  it("are shown as they were saved, and change with the marks", async () => {
    series = { kinds: { "sensor.a": [SOURCES] } };
    await show({ "sensor.a": { ...SOURCE, published: MARKET } });
    await press("edit Source A");
    expect(timeline()).toEqual(["market|published|Jan 2", "forecast|estimated|Jan 3|Jan 9 1:00 AM"]);
    expect(button("save").disabled).toBe(false);
    await mark(0, "estimated");
    await press("save");
    expect(saved()).toEqual({ ...SOURCE, published: "{{ false }}" });
    await press("edit Source A");
    await mark(1, "published");
    // A kind the sensor adds later was never marked, so it is not in the list
    await press("save");
    expect(saved()).toEqual({ ...SOURCE, published: '{{ value.source | default(none) in ["market","forecast"] }}' });
  });

  it.each([
    [undefined, "published"],
    ["{{ false }}", "estimated"],
  ])("are the same for every kind of a source saved as a whole", async (published, expected) => {
    series = { kinds: { "sensor.a": [SOURCES] } };
    const source = { ...SOURCE, ...(published === undefined ? {} : { published }) };
    await show({ "sensor.a": source });
    await press("edit Source A");
    expect(timeline()).toEqual([`market|${expected}|Jan 2`, `forecast|${expected}|Jan 3|Jan 9 1:00 AM`]);
    await press("save");
    expect(saved()).toEqual(source);
  });

  it("are marked together for a kind that comes back", async () => {
    series = { kinds: { "sensor.a": [FINAL] } };
    await show({ "sensor.a": { ...SOURCE, published: "{{ false }}" } });
    await press("edit Source A");
    await mark(2, "published");
    expect(timeline()).toEqual(["true|published|Jan 2|Jan 3", "false|estimated|Jan 4", "true|published|Jan 5|Jan 6"]);
    await press("save");
    expect(saved()).toEqual({ ...SOURCE, published: "{{ value.final | default(none) in [true] }}" });
  });

  it("are told apart by the name the user picks when there are several", async () => {
    series = { kinds: { "sensor.a": [SOURCES, FINAL] } };
    await show({ "sensor.a": { ...SOURCE, published: MARKET } });
    await press("edit Source A");
    expect(box("kinds_by")).toMatchObject({ value: "source", selector: { select: { options: ["source", "final"] } } });
    await fill("kinds_by", "final");
    expect(timeline().map((section) => section.split("|")[1])).toEqual(["unmarked", "unmarked", "unmarked"]);
    expect(button("save").disabled).toBe(true);
    await fill("kinds_by", "source");
    expect(button("save").disabled).toBe(false);
    await fill("kinds_by", "source");
    await press("save");
    expect(saved()).toEqual({ ...SOURCE, published: MARKET });
  });

  it.each([
    [[], ["market|published|"]],
    [
      [{ name: "source", sections: [SOURCES.sections[1]!] }],
      ["forecast|estimated|Jan 3|Jan 9 1:00 AM", "market|published|"],
    ],
  ])("keep a marked kind while the sensor does not have it", async (kinds, expected) => {
    series = { kinds: { "sensor.a": kinds } };
    await show({ "sensor.a": { ...SOURCE, published: MARKET } });
    await press("edit Source A");
    expect(timeline()).toEqual(expected);
    await press("save");
    expect(saved()).toEqual({ ...SOURCE, published: MARKET });
  });

  it("are asked again when the source gets another sensor", async () => {
    series = { kinds: { "sensor.a": [SOURCES], "sensor.b": [SOURCES] } };
    await show({ "sensor.a": { ...SOURCE, published: MARKET } });
    await press("edit Source A");
    await fill("source_sensor", "sensor.b");
    expect(timeline().map((section) => section.split("|")[1])).toEqual(["unmarked", "unmarked"]);
    expect(button("save").disabled).toBe(true);
  });

  it.each([
    [[false], "source_estimated"],
    [[true, false], "source_both"],
  ])("are named on the source's line", async (published, name) => {
    const [piece] = described().pieces;
    reports["sensor.a"] = described({ pieces: published.map((is) => ({ ...piece!, published: is })) });
    await show({ "sensor.a": SOURCE });
    expect(container.querySelector(".source-use")?.textContent).toBe(`use_base · ${name} · about_base`);
  });

  const [piece] = described().pieces;
  it.each([
    [{ published_until: 0, pieces: [piece!, { ...piece!, published: false }] }, "published_until_estimated"],
    [{ published_until: 0 }, "published_until"],
    [{ published_until: null }, "published_never"],
    [{}, "about_base"],
  ])("say until when", async (more, expected) => {
    series = more;
    await show({ "sensor.a": SOURCE });
    const lines = Array.from(container.querySelectorAll(".source-use"));
    expect(lines.at(-1)?.textContent).toMatch(new RegExp(`${expected}( |$)`));
    expect(container.querySelectorAll(".series-line.estimated")).toHaveLength("pieces" in more ? 1 : 0);
  });
});

describe("graphGeometry", () => {
  it("scales every piece to the whole series, down to zero", () => {
    const geometry = graphGeometry([
      {
        source: "a",
        published: true,
        points: [
          [0, 1],
          [50, 1],
        ],
      },
      {
        source: "b",
        published: false,
        points: [
          [50, 2],
          [100, 2],
        ],
      },
    ]);
    expect(geometry.lines).toEqual([
      { source: "a", published: true, points: "0.0,40.0 300.0,40.0 300.0,4.0" },
      { source: "b", published: false, points: "300.0,4.0 600.0,4.0" },
    ]);
    expect([geometry.start, geometry.end, geometry.min, geometry.max, geometry.zero]).toEqual([0, 100, 1, 2, 76]);
  });

  it("leaves a hole between pieces open", () => {
    const { lines } = graphGeometry([
      {
        source: "a",
        published: true,
        points: [
          [0, 1],
          [300, 1],
        ],
      },
      {
        source: "b",
        published: true,
        points: [
          [360, 2],
          [600, 2],
        ],
      },
    ]);
    expect(lines.map(({ points }) => points)).toEqual(["0.0,40.0 300.0,40.0", "360.0,4.0 600.0,4.0"]);
  });
});
