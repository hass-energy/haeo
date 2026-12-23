import { render } from "preact";
import { act as actAsync } from "preact/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { forgetEntityPreviews } from "./entity-previews";
import { InputField } from "./InputField";
import type { InputFieldProps } from "./InputField";
import { selectorElement } from "./selector-element";
import type { HaeoSelectorElement } from "./selector-element";
import type { InputSelectorConfig, SchemaValue, SelectorHass } from "./types";

const STRINGS: Record<string, string> = {
  "input.options.add_all": "Add all {count}",
  "input.options.current_value": "Current value {value}",
  "input.options.forecast": "Forecast",
  "input.options.enter_value": "{label}: enter a value",
  "input.options.fixed": "Fixed value",
  "input.options.fixed_value": "Fixed value {value}",
  "input.options.off": "Off",
  "input.options.on": "On",
  "input.options.remove": "Remove {name}",
  "input.options.search": "{label}: search entities or enter a value",
};

const t = (key: string, values: Record<string, string> = {}): string =>
  (STRINGS[key] ?? key).replace(/\{(\w+)\}/g, (_, name: string) => values[name] ?? "");

const hass: SelectorHass = {
  localize: () => "",
  states: {
    "sensor.east": {
      entity_id: "sensor.east",
      state: "3",
      attributes: { friendly_name: "East solar", unit_of_measurement: "kW" },
    },
    "sensor.west": {
      entity_id: "sensor.west",
      state: "2",
      attributes: { friendly_name: "West solar", unit_of_measurement: "kW" },
    },
    "sensor.load": {
      entity_id: "sensor.load",
      state: "1",
      attributes: { friendly_name: "House load", unit_of_measurement: "kW" },
    },
  },
};

const numberConfig: InputSelectorConfig = {
  kinds: ["entity", "constant", "none"],
  value_type: "number",
  domains: ["sensor"],
  entry_id: "hub",
  reads_forecasts: false,
  entities: ["sensor.east", "sensor.west", "sensor.load"],
  unit: "kW",
};

/** Run a synchronous update; act flushes it before returning. */
function act(callback: () => void): void {
  void actAsync(callback);
}

let container: HTMLElement;

beforeEach(() => {
  container = document.createElement("div");
  document.body.append(container);
});

afterEach(() => {
  forgetEntityPreviews();
  render(null, container);
  container.remove();
});

function show(overrides: Partial<InputFieldProps> = {}): ReturnType<typeof vi.fn> {
  const onChange = vi.fn();
  act(() => {
    render(
      <InputField
        config={numberConfig}
        value={{ type: "none" }}
        hass={hass}
        label="Forecast"
        required={false}
        disabled={false}
        t={t}
        onChange={onChange}
        {...overrides}
      />,
      container
    );
  });
  return onChange;
}

/** Show a field that reads forecasts, once the hub's previews have arrived. */
async function showForecasts(
  previews: Record<string, number[]>,
  overrides: Partial<InputFieldProps> = {}
): Promise<ReturnType<typeof vi.fn>> {
  const callWS = vi.fn().mockResolvedValue(previews);
  const onChange = show({
    hass: { ...hass, callWS: callWS as NonNullable<SelectorHass["callWS"]> },
    config: { ...numberConfig, reads_forecasts: true },
    ...overrides,
  });
  await actAsync(async () => {
    await new Promise((resolve) => setTimeout(resolve, 0));
  });
  expect(callWS).toHaveBeenCalledWith({ type: "haeo/entity_previews", entry_id: "hub" });
  return onChange;
}

function byLabel(label: string): HTMLElement {
  const element = container.querySelector<HTMLElement>(`[aria-label="${label}"]`);
  if (element === null) {
    throw new Error(`Nothing labelled ${label}`);
  }
  return element;
}

function field(): HTMLInputElement {
  const input = container.querySelector<HTMLInputElement>("input[role=combobox]");
  if (input === null) {
    throw new Error("No input");
  }
  return input;
}

function type(text: string): void {
  const input = field();
  act(() => input.dispatchEvent(new FocusEvent("focus")));
  act(() => {
    input.value = text;
    input.dispatchEvent(new Event("input", { bubbles: true }));
  });
}

function press(key: string): KeyboardEvent {
  const event = new KeyboardEvent("keydown", { key, bubbles: true, cancelable: true });
  act(() => field().dispatchEvent(event));
  return event;
}

function options(): HTMLElement[] {
  return Array.from(container.querySelectorAll<HTMLElement>("[role=option]"));
}

function clickOption(text: string): void {
  const option = options().find((element) => element.textContent.includes(text));
  if (option === undefined) {
    throw new Error(`No option ${text}`);
  }
  act(() => option.click());
}

describe("InputField", () => {
  it("shows an unset field as an empty input with no text beyond its label", () => {
    show();
    expect(field().value).toBe("");
    expect(container.textContent).toBe("Forecast");
  });

  it("tells screen readers the field searches entities and takes a value", () => {
    show();
    expect(field().getAttribute("aria-label")).toBe("Forecast: search entities or enter a value");
    show({ config: { ...numberConfig, kinds: ["constant", "none"] } });
    expect(field().getAttribute("aria-label")).toBe("Forecast: enter a value");
  });

  it("offers a typed number as a fixed value above the entities, and picks it with Enter", () => {
    const onChange = show();
    type("0.8");
    expect(options()[0]?.getAttribute("aria-label")).toBe("Fixed value 0.8 kW");
    const enter = press("Enter");
    expect(onChange).toHaveBeenCalledWith({ type: "constant", value: 0.8 });
    expect(enter.defaultPrevented).toBe(true);
  });

  it("keeps the form from seeing the Enter that picks a choice", () => {
    show();
    type("0.8");
    const submitted = vi.fn();
    container.addEventListener("keydown", submitted);
    press("Enter");
    expect(submitted).not.toHaveBeenCalled();
  });

  it("lets Enter through untouched while the list is closed, rather than picking a choice no one can see", () => {
    const onChange = show();
    type("east");
    clickOption("East solar");
    onChange.mockClear();
    const enter = press("Enter");
    expect(onChange).not.toHaveBeenCalled();
    expect(enter.defaultPrevented).toBe(false);
  });

  it("keeps a number typed but not picked when the field loses focus", () => {
    const onChange = show();
    type("5");
    act(() => field().dispatchEvent(new FocusEvent("blur")));
    expect(onChange).toHaveBeenCalledWith({ type: "constant", value: 5 });
  });

  it("treats a number typed beside entities as a search, keeping the entities on blur", () => {
    const onChange = show({ value: { type: "entity", value: ["sensor.load"] } });
    type("2");
    act(() => field().dispatchEvent(new FocusEvent("blur")));
    expect(onChange).not.toHaveBeenCalled();
  });

  it("reaches the add-all row from the keyboard and names the active row for screen readers", () => {
    const onChange = show();
    type("solar");
    press("ArrowDown");
    const active = container.querySelector(`#${field().getAttribute("aria-activedescendant") ?? ""}`);
    expect(active?.textContent).toContain("East solar");
    press("ArrowUp");
    expect(container.querySelector(`#${field().getAttribute("aria-activedescendant") ?? ""}`)?.textContent).toBe(
      "Add all 2"
    );
    press("Enter");
    expect(onChange).toHaveBeenCalledWith({ type: "entity", value: ["sensor.east", "sensor.west"] });
  });

  it("offers a number outside the field's range without letting it be picked", () => {
    const onChange = show({ config: { ...numberConfig, min: 0, max: 10 } });
    type("12");
    expect(options()[0]?.getAttribute("aria-disabled")).toBe("true");
    press("Enter");
    expect(onChange).not.toHaveBeenCalled();
  });

  it("shows a fixed value as a chip with its unit, distinct from entity chips", () => {
    show({ value: { type: "constant", value: 0.8 } });
    expect(container.querySelector(".chip.constant .readout.fixed")?.textContent).toBe("0.8kW");
    expect(container.querySelector(".chip.constant")?.textContent).toBe("0.8kWFixed value");
    expect(container.querySelector(".chip.entity")).toBeNull();
  });

  it("puts a fixed value's chip back into the input to change it", () => {
    const onChange = show({ value: { type: "constant", value: 0.8 } });
    act(() => byLabel("Fixed value 0.8 kW").click());
    expect(onChange).toHaveBeenCalledWith({ type: "none" });
    expect(field().value).toBe("0.8");
  });

  it("removes a fixed value with its chip's remove button", () => {
    const onChange = show({ value: { type: "constant", value: 3 } });
    act(() => byLabel("Remove 3 kW").click());
    expect(onChange).toHaveBeenCalledWith({ type: "none" });
  });

  it("adds a picked entity as a chip after the ones already chosen", () => {
    const onChange = show({ value: { type: "entity", value: ["sensor.west"] } });
    type("east");
    clickOption("East solar");
    expect(onChange).toHaveBeenCalledWith({ type: "entity", value: ["sensor.west", "sensor.east"] });
  });

  it("shows chosen entities as chips led by their current values", () => {
    show({ value: { type: "entity", value: ["sensor.east"] } });
    expect(container.querySelector(".chip.entity")?.textContent).toBe("3kWEast solar");
  });

  it("rounds a current value to fit its readout, and tells screen readers the whole value", () => {
    const precise: SelectorHass = {
      ...hass,
      states: {
        "sensor.east": { entity_id: "sensor.east", state: "0.501000", attributes: { unit_of_measurement: "kW" } },
      },
    };
    show({ hass: precise, value: { type: "entity", value: ["sensor.east"] } });
    const readout = container.querySelector(".chip.entity .readout");
    expect(readout?.querySelector(".readout-value")?.textContent).toBe("0.501");
    expect(readout?.getAttribute("aria-label")).toBe("Current value 0.501000 kW");
  });

  it("shows an entity with no reading without a unit", () => {
    const unavailable: SelectorHass = {
      ...hass,
      states: {
        "sensor.east": { entity_id: "sensor.east", state: "unavailable", attributes: { unit_of_measurement: "kW" } },
      },
    };
    show({ hass: unavailable, value: { type: "entity", value: ["sensor.east"] } });
    const readout = container.querySelector(".chip.entity .readout");
    expect(readout?.textContent).toBe("–");
    expect(readout?.getAttribute("aria-label")).toBe("Current value –");
  });

  it("reads an on/off state in the user's words, seen and heard", () => {
    const switched: SelectorHass = {
      ...hass,
      states: { "switch.pump": { entity_id: "switch.pump", state: "on", attributes: {} } },
    };
    show({
      config: { ...numberConfig, value_type: "boolean", entities: ["switch.pump"] },
      hass: switched,
      value: { type: "entity", value: ["switch.pump"] },
    });
    const readout = container.querySelector(".chip.entity .readout");
    expect(readout?.textContent).toBe("On");
    expect(readout?.getAttribute("aria-label")).toBe("Current value On");
  });

  it("leads forecasts with a chart when there is no preview, and others with their current value", async () => {
    await showForecasts({ "sensor.west": [] }, { value: { type: "entity", value: ["sensor.east", "sensor.west"] } });
    const [east, west] = Array.from(container.querySelectorAll(".chip.entity"));
    expect(east?.querySelector("[role=img]")?.getAttribute("aria-label")).toBe("Current value 3 kW");
    expect(east?.textContent).toBe("3kWEast solar");
    expect(west?.querySelector("[role=img]")?.getAttribute("aria-label")).toBe("Forecast");
    expect(west?.querySelector(".readout svg.icon")).not.toBeNull();
    expect(west?.textContent).toBe("West solar");
  });

  it("draws a forecast's preview in place of its chart icon", async () => {
    await showForecasts({ "sensor.west": [1, 3, 2] }, { value: { type: "entity", value: ["sensor.west"] } });
    const readout = container.querySelector(".chip.entity .readout");
    expect(readout?.getAttribute("aria-label")).toBe("Forecast");
    expect(readout?.querySelector("polyline")?.getAttribute("points")).toBe("0.0,16.0 18.0,2.0 36.0,9.0");
  });

  it("lists forecasts and current values together, each marked by how the field reads it", async () => {
    await showForecasts({ "sensor.west": [] });
    type("solar");
    const marks = options()
      .filter((option) => !option.classList.contains("all"))
      .map((option) => option.querySelector("[role=img]")?.getAttribute("aria-label"));
    expect(marks).toEqual(["Current value 3 kW", "Forecast"]);
  });

  it("reads every entity as its current value in a field that does not read forecasts, without fetching previews", () => {
    const callWS = vi.fn();
    show({
      hass: { ...hass, callWS: callWS as NonNullable<SelectorHass["callWS"]> },
      value: { type: "entity", value: ["sensor.west"] },
    });
    expect(callWS).not.toHaveBeenCalled();
    expect(container.querySelector(".chip.entity [role=img]")?.getAttribute("aria-label")).toBe("Current value 2 kW");
  });

  it("replaces entities with a picked fixed value", () => {
    const onChange = show({ value: { type: "entity", value: ["sensor.east"] } });
    type("2");
    act(() => byLabel("Fixed value 2 kW").click());
    expect(onChange).toHaveBeenCalledWith({ type: "constant", value: 2 });
  });

  it("adds every listed entity with the add-all row, which says how many there are", () => {
    const onChange = show();
    type("solar");
    clickOption("Add all 2");
    expect(onChange).toHaveBeenCalledWith({ type: "entity", value: ["sensor.east", "sensor.west"] });
  });

  it("adds the listed entities after the ones already chosen, whatever the earlier search", () => {
    const onChange = show({ value: { type: "entity", value: ["sensor.load"] } });
    type("solar");
    clickOption("Add all 2");
    expect(onChange).toHaveBeenCalledWith({ type: "entity", value: ["sensor.load", "sensor.east", "sensor.west"] });
  });

  it("offers to add every entity the list shows, before any search", () => {
    show();
    act(() => field().dispatchEvent(new FocusEvent("focus")));
    expect(options().some((option) => option.textContent === "Add all 3")).toBe(true);
  });

  it("clears the search and closes the list after a pick", () => {
    show();
    type("east");
    clickOption("East solar");
    expect(field().value).toBe("");
    expect(options()).toHaveLength(0);
  });

  it("leaves chosen entities out of the list, as they are already chips", () => {
    show({ value: { type: "entity", value: ["sensor.east"] } });
    type("solar");
    expect(options().map((option) => option.textContent.includes("East solar"))).toEqual([false]);
  });

  it("drops the on and off words of entities that are replaced", () => {
    const onChange = show({
      value: { type: "entity", value: ["sensor.west"], on_states: ["Charging"], off_states: ["Idle"] },
    });
    type("east");
    clickOption("East solar");
    expect(onChange).toHaveBeenCalledWith({ type: "entity", value: ["sensor.west", "sensor.east"] });
  });

  it.each<[InputSelectorConfig["kinds"], SchemaValue]>([
    [["entity", "constant", "none"], { type: "none" }],
    [["entity", "constant"], { type: "entity", value: [] }],
  ])("removing the last entity of a field accepting %j leaves %j", (kinds, expected) => {
    const onChange = show({ config: { ...numberConfig, kinds }, value: { type: "entity", value: ["sensor.east"] } });
    act(() => byLabel("Remove East solar").click());
    expect(onChange).toHaveBeenCalledWith(expected);
  });

  describe("a chip's remove button", () => {
    const two: SchemaValue = { type: "entity", value: ["sensor.solar_today", "sensor.solar_tomorrow"] };
    const removes = (): HTMLButtonElement[] => Array.from(container.querySelectorAll("button.chip-remove"));

    it("removes its entity without opening the list", () => {
      const onChange = show({ value: two });
      const down = new MouseEvent("mousedown", { bubbles: true, cancelable: true });
      act(() => {
        removes()[0]!.dispatchEvent(down);
        removes()[0]!.click();
      });
      expect(onChange).toHaveBeenCalledWith({ type: "entity", value: ["sensor.solar_tomorrow"] });
      // The pointer does not move the focus, so an open list stays open and the buttons stay in place
      expect(down.defaultPrevented).toBe(true);
      expect(document.activeElement).toBe(document.body);
      expect(field().getAttribute("aria-expanded")).toBe("false");
    });

    it.each([
      [0, 1],
      [1, 0],
    ])("moves the keyboard's focus from chip %i to chip %i", (removed, next) => {
      show({ value: two });
      const buttons = removes();
      act(() => {
        buttons[removed]!.focus();
        buttons[removed]!.click();
      });
      expect(document.activeElement).toBe(buttons[next]);
    });

    it("moves the keyboard's focus from the last chip to the input, with its list closed", () => {
      const onChange = show({ value: { type: "entity", value: ["sensor.solar_today"] } });
      act(() => {
        removes()[0]!.focus();
        removes()[0]!.click();
      });
      expect(onChange).toHaveBeenCalledWith({ type: "none" });
      expect(document.activeElement).toBe(field());
      expect(field().getAttribute("aria-expanded")).toBe("false");
    });
  });

  it("removes the last chip with Backspace in an empty input", () => {
    const onChange = show({ value: { type: "entity", value: ["sensor.east", "sensor.west"] } });
    type("");
    press("Backspace");
    expect(onChange).toHaveBeenCalledWith({ type: "entity", value: ["sensor.east"] });
  });

  it("offers on and off as fixed values for an on/off field", () => {
    const onChange = show({ config: { ...numberConfig, value_type: "boolean" } });
    type("");
    expect(
      options()
        .slice(0, 2)
        .map((option) => option.getAttribute("aria-label"))
    ).toEqual(["Fixed value On", "Fixed value Off"]);
    clickOption("Off");
    expect(onChange).toHaveBeenCalledWith({ type: "constant", value: false });
  });

  it("closes the list with Escape without letting the dialog see the key", () => {
    show();
    type("");
    const closed = vi.fn();
    container.addEventListener("keydown", closed);
    press("Escape");
    expect(options()).toHaveLength(0);
    expect(closed).not.toHaveBeenCalled();
  });

  it("clears a fixed value with Backspace in an empty input", () => {
    const onChange = show({ value: { type: "constant", value: 5 } });
    act(() => field().dispatchEvent(new FocusEvent("focus")));
    press("Backspace");
    expect(onChange).toHaveBeenCalledWith({ type: "none" });
  });

  it("shows what a forecast field's entities combine to under its chips", async () => {
    const callWS = vi.fn().mockResolvedValue({ times: [0, 3600, 7200], values: [1, 2], days: [] });
    show({
      hass: { ...hass, callWS: callWS as NonNullable<SelectorHass["callWS"]> },
      config: { ...numberConfig, preview: { output_type: "power", boundaries: false, non_negative: true } },
      value: { type: "entity", value: ["sensor.east"] },
    });
    await actAsync(async () => {
      await new Promise((resolve) => setTimeout(resolve, 400));
    });
    expect(callWS).toHaveBeenCalledWith(expect.objectContaining({ type: "haeo/input_preview", entry_id: "hub" }));
    expect(container.querySelector(".preview-plot")).not.toBeNull();
  });
});

describe("the input selector element", () => {
  it("reports a change as a composed value-changed event, with text from the integration's translations", () => {
    customElements.define("test-haeo-input", selectorElement("haeo_input", InputField));
    const element = document.createElement("test-haeo-input") as HaeoSelectorElement<InputSelectorConfig, SchemaValue>;
    const localize = vi.fn((key: string, values?: Record<string, string>) =>
      key === "component.haeo.selector.input.options.fixed_value" ? `Fixed ${values?.["value"] ?? ""}` : ""
    );
    element.hass = { ...hass, localize };
    element.selector = { haeo_input: numberConfig };
    element.value = { type: "none" };
    element.label = "Forecast";
    const changed = vi.fn();
    document.body.addEventListener("value-changed", changed);
    act(() => {
      document.body.append(element);
    });

    const input = element.shadowRoot?.querySelector<HTMLInputElement>("input[role=combobox]");
    act(() => input?.dispatchEvent(new FocusEvent("focus")));
    act(() => {
      if (input !== null && input !== undefined) {
        input.value = "2";
        input.dispatchEvent(new Event("input", { bubbles: true }));
      }
    });
    const option = element.shadowRoot?.querySelector<HTMLElement>("[aria-label='Fixed 2 kW']");
    act(() => option?.click());

    const event = changed.mock.calls[0]?.[0] as CustomEvent<{ value: SchemaValue }>;
    expect(event.detail.value).toEqual({ type: "constant", value: 2 });
    expect(element.value).toEqual({ type: "constant", value: 2 });
    document.body.removeEventListener("value-changed", changed);
    element.remove();
  });

  it("shows the label, helper, and whether the field is required or disabled, as Home Assistant sets them", () => {
    customElements.define("test-haeo-input-state", selectorElement("haeo_input", InputField));
    const element = document.createElement("test-haeo-input-state") as HaeoSelectorElement<
      InputSelectorConfig,
      SchemaValue
    >;
    element.hass = hass;
    element.selector = { haeo_input: numberConfig };
    element.label = "Capacity";
    element.helper = "The battery's usable capacity";
    element.required = true;
    element.disabled = true;
    act(() => {
      document.body.append(element);
    });

    const root = element.shadowRoot;
    expect(root?.querySelector(".label")?.textContent).toBe("Capacity *");
    expect(root?.querySelector(".helper")?.textContent).toBe("The battery's usable capacity");
    expect(root?.querySelector<HTMLInputElement>("input[role=combobox]")?.disabled).toBe(true);
    element.remove();
  });
});

describe("a field the planning horizon follows", () => {
  const config: InputSelectorConfig = { ...numberConfig, sets_horizon: true };
  const opened: SchemaValue = { type: "entity", value: ["sensor.east"] };
  const warning = (): string | undefined => container.querySelector(".message.warning")?.textContent ?? undefined;

  it.each<[string, SchemaValue, string | undefined]>([
    ["nothing changed", { type: "entity", value: ["sensor.east"] }, undefined],
    ["another sensor", { type: "entity", value: ["sensor.west"] }, "input.options.horizon_changes"],
    ["a fixed value", { type: "constant", value: 0.3 }, "input.options.horizon_stops"],
    ["nothing", { type: "none" }, "input.options.horizon_stops"],
  ])("warns when it changes to something else: %s", (_, value, expected) => {
    show({ config, value: opened });
    expect(warning()).toBeUndefined();
    show({ config, value });
    expect(warning()).toBe(expected);
  });

  it("says nothing about a field the horizon does not follow", () => {
    show({ value: opened });
    show({ value: { type: "none" } });
    expect(warning()).toBeUndefined();
  });
});
