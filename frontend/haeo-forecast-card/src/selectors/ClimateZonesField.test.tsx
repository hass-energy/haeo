import { render } from "preact";
import { act as actAsync } from "preact/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ClimateZonesField } from "./ClimateZonesField";
import type { FieldContext } from "./selector-element";
import type {
  ClimateWallValue,
  ClimateZoneValue,
  ClimateZones,
  ClimateZonesSelectorConfig,
  InputSelectorConfig,
} from "./types";

function act(callback: () => void): void {
  void actAsync(callback);
}

const STRINGS: Record<string, string> = {
  "climate_zones.options.add_wall": "Add a wall between {zone} and {other}",
  "climate_zones.options.add_zone": "Add zone",
  "climate_zones.options.new_zone": "Zone",
  "climate_zones.options.remove_wall": "Remove {wall}",
  "climate_zones.options.remove_zone": "Remove {zone}",
  "climate_zones.options.wall_conductance": "{wall} conductance",
  "climate_zones.options.walls": "Shared walls",
  "climate_zones.options.zone_name": "{zone} name",
  "climate_zones.options.temperature": "Temperature",
};

const t = (key: string, values: Record<string, string> = {}): string =>
  (STRINGS[key] ?? key).replace(/\{(\w+)\}/g, (_, name: string) => values[name] ?? "");

const input: InputSelectorConfig = {
  entry_id: "hub",
  kinds: ["entity", "constant"],
  value_type: "number",
  domains: ["sensor"],
  reads_forecasts: false,
};

const config: ClimateZonesSelectorConfig = {
  zone_fields: { temperature: input },
  required_zone_fields: ["temperature"],
  wall: input,
};

const NONE = { type: "none" } as const;

function zone(id: string, name: string): ClimateZoneValue {
  return {
    id,
    name,
    temperature: { type: "constant", value: 21 },
    heat_capacity: NONE,
    heat_loss: NONE,
    max_output: NONE,
    min_temperature: NONE,
    max_temperature: NONE,
    fresh_air: NONE,
  };
}

const LOUNGE = zone("lounge", "Lounge");
const BEDROOM = zone("bedroom", "Bedroom");
const STUDY = zone("study", "Study");
const WALL: ClimateWallValue = {
  id: "wall",
  name: "Lounge – Bedroom",
  zones: ["lounge", "bedroom"],
  conductance: { type: "constant", value: 0.3 },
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

function show(value: ClimateZones | undefined): ReturnType<typeof vi.fn> {
  const onChange = vi.fn();
  const context: FieldContext<ClimateZonesSelectorConfig, ClimateZones> = {
    config,
    value,
    hass: null,
    label: "Zones",
    helper: undefined,
    required: true,
    disabled: false,
    t,
    onChange,
    host: container,
  };
  act(() => {
    render(<ClimateZonesField {...context} />, container);
  });
  return onChange;
}

function labelled<T extends HTMLElement>(label: string): T {
  const found = container.querySelector<T>(`[aria-label="${label}"]`);
  if (found === null) {
    throw new Error(`Nothing labelled ${label}`);
  }
  return found;
}

describe("ClimateZonesField", () => {
  it("adds a zone named apart from the others, with no inputs set", () => {
    const onChange = show({ zones: [zone("one", "Zone")], walls: [] });
    act(() => container.querySelector<HTMLButtonElement>(".rule-add")?.click());
    const added = (onChange.mock.calls[0]?.[0] as ClimateZones).zones[1];
    expect(added?.name).toBe("Zone 2");
    expect(added?.temperature).toEqual(NONE);
  });

  it("shows no wall grid until there are two zones to share one", () => {
    show({ zones: [LOUNGE], walls: [] });
    expect(container.querySelector(".wall-grid")).toBeNull();
  });

  it("adds a wall between two zones from their empty cell", () => {
    const onChange = show({ zones: [LOUNGE, BEDROOM, STUDY], walls: [WALL] });
    act(() => labelled<HTMLButtonElement>("Add a wall between Lounge and Study").click());
    const walls = (onChange.mock.calls[0]?.[0] as ClimateZones).walls;
    expect(walls.map((wall) => [wall.name, wall.zones])).toEqual([
      ["Lounge – Bedroom", ["lounge", "bedroom"]],
      ["Lounge – Study", ["lounge", "study"]],
    ]);
  });

  it("shows a shared wall's conductance in the cell of its zones", () => {
    show({ zones: [LOUNGE, BEDROOM], walls: [WALL] });
    expect(container.querySelector(".wall-cell [aria-label='Remove Lounge – Bedroom']")).not.toBeNull();
  });

  it("removes a wall from its cell", () => {
    const onChange = show({ zones: [LOUNGE, BEDROOM], walls: [WALL] });
    act(() => labelled<HTMLButtonElement>("Remove Lounge – Bedroom").click());
    expect(onChange).toHaveBeenCalledWith({ zones: [LOUNGE, BEDROOM], walls: [] });
  });

  it("removes a zone with the walls it shares", () => {
    const onChange = show({ zones: [LOUNGE, BEDROOM], walls: [WALL] });
    act(() => labelled<HTMLButtonElement>("Remove Bedroom").click());
    expect(onChange).toHaveBeenCalledWith({ zones: [LOUNGE], walls: [] });
  });

  it("renames a zone", () => {
    const onChange = show({ zones: [LOUNGE], walls: [] });
    const name = labelled<HTMLInputElement>("Lounge name");
    act(() => {
      name.value = "Living";
      name.dispatchEvent(new Event("input", { bubbles: true }));
    });
    expect(onChange).toHaveBeenCalledWith({ zones: [{ ...LOUNGE, name: "Living" }], walls: [] });
  });

  it("opens empty for a new system", () => {
    show(undefined);
    expect(container.querySelectorAll(".zone")).toHaveLength(0);
  });
});
