import { render } from "preact";
import { act as actAsync } from "preact/test-utils";
import { useState } from "preact/hooks";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ConnectionPathField } from "./ConnectionPathField";
import type { FieldContext } from "./selector-element";
import type { ConnectionPathValue, ConnectionPathSelectorConfig, InputSelectorConfig, PathSegment } from "./types";

function act(callback: () => void): void {
  void actAsync(callback);
}

const NAMES: Record<string, string> = {
  "input.options.remove": "Remove {name}",
  "connection_path.options.add_segment": "Add a segment here",
  "connection_path.options.cancel": "Cancel",
  "connection_path.options.power_limit": "Limit",
  "connection_path.options.pricing": "Price",
  "connection_path.options.efficiency": "Efficiency",
  "connection_path.options.source": "Source",
  "connection_path.options.target": "Target",
  "connection_path.options.move_earlier": "Move {segment} earlier",
  "connection_path.options.move_later": "Move {segment} later",
  "connection_path.options.remove_segment": "Remove {segment}",
};

const t = (key: string, values: Record<string, string> = {}): string =>
  (NAMES[key] ?? key).replace(/\{(\w+)\}/g, (_, name: string) => values[name] ?? "");

const input = (unit: string): InputSelectorConfig => ({
  kinds: ["entity", "constant"],
  value_type: "number",
  domains: ["sensor"],
  entry_id: "hub",
  reads_forecasts: false,
  entities: [],
  unit,
});

const config: ConnectionPathSelectorConfig = {
  participants: [
    { name: "Inverter", element_type: "inverter" },
    { name: "Switchboard", element_type: "junction" },
  ],
  segment_types: {
    power_limit: { field: "max_power", input: input("kW") },
    pricing: { field: "price", input: input("$/kWh") },
    efficiency: { field: "efficiency", input: input("%") },
  },
};

const LIMIT: PathSegment = {
  id: "fuse",
  name: "Fuse",
  segment_type: "power_limit",
  max_power: { type: "constant", value: 10 },
};
const LOSS: PathSegment = {
  id: "losses",
  name: "Transformer",
  segment_type: "efficiency",
  efficiency: { type: "constant", value: 95 },
};
const PATH: ConnectionPathValue = {
  endpoints: {
    source: { type: "connection_target", value: "Inverter" },
    target: { type: "connection_target", value: "Switchboard" },
  },
  segments: [LIMIT, LOSS],
};

let container: HTMLElement;

beforeEach(() => {
  container = document.createElement("div");
  document.body.append(container);
});

afterEach(() => {
  render(null, container);
  container.remove();
});

function show(value: ConnectionPathValue = PATH): ReturnType<typeof vi.fn> {
  const onChange = vi.fn();
  const context: FieldContext<ConnectionPathSelectorConfig, ConnectionPathValue> = {
    config,
    value,
    hass: null,
    label: "Connection",
    helper: undefined,
    required: true,
    disabled: false,
    t,
    onChange,
    host: container,
  };
  act(() => {
    render(<ConnectionPathField {...context} />, container);
  });
  return onChange;
}

function button(label: string, index = 0): HTMLButtonElement {
  const found = Array.from(container.querySelectorAll<HTMLButtonElement>("button")).filter(
    (element) => element.getAttribute("aria-label") === label || element.textContent === label
  )[index];
  if (found === undefined) {
    throw new Error(`No button ${label}`);
  }
  return found;
}

describe("ConnectionPathField", () => {
  it("reads from the source through each segment in order to the target", () => {
    show();
    const order = Array.from(container.querySelectorAll(".path-endpoint select, .path-segment-name")).map((element) =>
      element instanceof HTMLSelectElement || element instanceof HTMLInputElement ? element.value : element.textContent
    );
    expect(order).toEqual(["Inverter", "Fuse", "Transformer", "Switchboard"]);
  });

  it("inserts a segment of the chosen kind where its link's (+) is, named for its kind apart from the others", () => {
    const priced = { ...PATH, segments: [{ ...LIMIT, name: "Price" }, LOSS] };
    const onChange = show(priced);
    act(() => button("Add a segment here", 1).click());
    act(() => button("Price").click());
    const changed = onChange.mock.lastCall?.[0] as ConnectionPathValue;
    const added = changed.segments[1];
    expect(added?.id).toMatch(/^[0-9a-f]{8}$/);
    expect(changed).toEqual({
      ...priced,
      segments: [{ ...LIMIT, name: "Price" }, { id: added?.id, segment_type: "pricing", name: "Price 2" }, LOSS],
    });
  });

  it("renames a segment, keeping its identifier", () => {
    const onChange = show();
    const name = container.querySelector<HTMLInputElement>(".path-segment-name");
    if (name === null) {
      throw new Error("No name");
    }
    act(() => {
      name.value = "Main fuse";
      name.dispatchEvent(new Event("input", { bubbles: true }));
    });
    expect(onChange).toHaveBeenLastCalledWith({ ...PATH, segments: [{ ...LIMIT, name: "Main fuse" }, LOSS] });
  });

  it("moves a segment earlier or later, and removes it", () => {
    const onChange = show();
    act(() => button("Move Transformer earlier").click());
    expect(onChange).toHaveBeenLastCalledWith({ ...PATH, segments: [LOSS, LIMIT] });
    act(() => button("Remove Fuse").click());
    expect(onChange).toHaveBeenLastCalledWith({ ...PATH, segments: [LOSS] });
  });

  it("can't move the first segment earlier or the last later", () => {
    show();
    expect(button("Move Fuse earlier").disabled).toBe(true);
    expect(button("Move Transformer later").disabled).toBe(true);
  });

  it("changes an endpoint", () => {
    const onChange = show();
    const source = container.querySelector<HTMLSelectElement>("select[aria-label=Source]");
    act(() => {
      if (source !== null) {
        source.value = "Switchboard";
        source.dispatchEvent(new Event("change", { bubbles: true }));
      }
    });
    expect(onChange).toHaveBeenCalledWith({
      ...PATH,
      endpoints: { ...PATH.endpoints, source: { type: "connection_target", value: "Switchboard" } },
    });
  });

  it("edits a segment's input with its own input field", () => {
    const onChange = show();
    act(() => button("Remove 10 kW").click());
    expect(onChange).toHaveBeenLastCalledWith({
      ...PATH,
      segments: [{ ...LIMIT, max_power: { type: "entity", value: [] } }, LOSS],
    });
  });

  it("keeps a segment's half-typed search with it when it moves", () => {
    function Stateful(): preact.JSX.Element {
      const [path, setPath] = useState(PATH);
      return (
        <ConnectionPathField
          config={config}
          value={path}
          hass={null}
          label="Connection"
          helper={undefined}
          required={true}
          disabled={false}
          t={t}
          host={container}
          onChange={setPath}
        />
      );
    }
    act(() => {
      render(<Stateful />, container);
    });
    const searches = (): HTMLInputElement[] => Array.from(container.querySelectorAll("input[role=combobox]"));
    act(() => {
      const efficiency = searches()[1];
      if (efficiency !== undefined) {
        efficiency.value = "9";
        efficiency.dispatchEvent(new Event("input", { bubbles: true }));
      }
    });
    act(() => button("Move Transformer earlier").click());
    expect(searches().map((search) => search.value)).toEqual(["9", ""]);
  });

  it("opens a new connection on the first two elements, with no segments", () => {
    act(() => {
      render(
        <ConnectionPathField
          config={config}
          value={undefined}
          hass={null}
          label="Connection"
          helper={undefined}
          required={true}
          disabled={false}
          t={t}
          onChange={vi.fn()}
          host={container}
        />,
        container
      );
    });
    const ends = Array.from(container.querySelectorAll<HTMLSelectElement>(".path-endpoint select"), (end) => end.value);
    expect(ends).toEqual(["Inverter", "Switchboard"]);
    expect(container.querySelectorAll(".path-segment")).toHaveLength(0);
  });

  it("leaves out a stored segment of a type the editor does not offer", () => {
    const offered = {
      power_limit: { field: "max_power", input: input("kW") },
      pricing: { field: "price", input: input("$/kWh") },
    };
    const onChange = vi.fn();
    act(() => {
      render(
        <ConnectionPathField
          config={{ ...config, segment_types: offered }}
          value={PATH}
          hass={null}
          label="Connection"
          helper={undefined}
          required={true}
          disabled={false}
          t={t}
          onChange={onChange}
          host={container}
        />,
        container
      );
    });
    expect(
      Array.from(container.querySelectorAll<HTMLInputElement>(".path-segment-name"), (name) => name.value)
    ).toEqual(["Fuse"]);
  });
});
