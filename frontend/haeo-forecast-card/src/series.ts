import type { SubscribingConnection } from "./frontend-version";
import type { HassLocaleSettings } from "./locale-format";
import type {
  ForecastCardConfig,
  ForecastSeries,
  CardOutputType,
  ElementType,
  LaneType,
  SeriesSourceRole,
} from "./types";
import type { ConfigMode } from "./types";
import { discoverForecastEntityIds, resolveConfiguredHub } from "./hub-selection";
import { resolveTopology } from "./topology-card-utils";

interface HassEntityState {
  entity_id: string;
  state?: unknown;
  attributes: Record<string, unknown>;
}

interface EntityRegistryEntryLike {
  platform?: string;
  device_id?: string;
}

interface HassLike {
  states: Record<string, HassEntityState | undefined>;
  entities?: Record<string, EntityRegistryEntryLike | undefined>;
  devices?: Record<string, { config_entries: string[] } | undefined>;
  language?: string;
  locale?: HassLocaleSettings;
  config?: { time_zone?: string };
  connection?: SubscribingConnection;
}

export type { HassEntityState, HassLike };

function asString(value: unknown, fallback = ""): string {
  if (typeof value === "string") return value;
  if (typeof value === "number" || typeof value === "boolean") return String(value);
  return fallback;
}

function asNumber(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) {
    return value;
  }
  if (typeof value === "string") {
    const parsed = Number(value);
    if (Number.isFinite(parsed)) {
      return parsed;
    }
  }
  return null;
}

function parseForecastTimeMs(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) {
    return value > 1e12 ? value : value * 1000;
  }
  if (typeof value === "string" && value !== "") {
    const parsed = Date.parse(value);
    return Number.isFinite(parsed) ? parsed : null;
  }
  return null;
}

function inferLane(outputType: CardOutputType): LaneType {
  if (outputType === "power") {
    return "power";
  }
  if (outputType === "price") {
    return "price";
  }
  if (outputType === "window") {
    return "window";
  }
  return "soc";
}

function inferDrawType(outputType: CardOutputType): "step" | "line" {
  return outputType === "state_of_charge" ? "line" : "step";
}

function fallbackLabel(elementName: string, outputName: string, outputType: CardOutputType): string {
  const normalizedOutput = outputName.replace(/_/g, " ").trim();
  if (outputType === "state_of_charge") {
    return `${elementName} state of charge`.trim();
  }
  if (outputType === "power") {
    const stem = normalizedOutput.replace(/\bpower\b/gi, "").trim();
    if (!stem) {
      return elementName;
    }
    const el = elementName.toLowerCase();
    const st = stem.toLowerCase();
    if (el.includes(st) || st.includes(el)) {
      return elementName;
    }
    return `${elementName} ${stem}`.trim();
  }
  const stem = normalizedOutput.replace(/\bprice\b/gi, "").trim();
  return stem ? `${elementName} ${stem} price`.trim() : `${elementName} price`;
}

function hashString(value: string): number {
  let hash = 0;
  for (let idx = 0; idx < value.length; idx += 1) {
    hash = (hash * 31 + value.charCodeAt(idx)) >>> 0;
  }
  return hash;
}

function colorForSeries(
  elementType: ElementType,
  outputType: CardOutputType,
  direction: "+" | "-" | null,
  elementName: string,
  variant: number
): string {
  if (outputType === "state_of_charge" && direction === "+") {
    const reserve = ["#ef4444", "#dc2626", "#f87171", "#b91c1c"];
    return reserve[variant % reserve.length] ?? "#ef4444";
  }
  if (outputType === "state_of_charge" && direction === "-") {
    const headroom = ["#a855f7", "#9333ea", "#c084fc", "#7e22ce"];
    return headroom[variant % headroom.length] ?? "#a855f7";
  }
  if (elementType === "battery") {
    const green = ["#22c55e", "#16a34a", "#15803d", "#4ade80"];
    return green[variant % green.length] ?? "#22c55e";
  }
  if (elementType === "grid") {
    const blue = ["#60a5fa", "#3b82f6", "#2563eb", "#1d4ed8", "#93c5fd"];
    return blue[variant % blue.length] ?? "#3b82f6";
  }
  if (elementType === "solar") {
    const solar = ["#f59e0b", "#fbbf24", "#f97316", "#facc15", "#ea580c"];
    return solar[variant % solar.length] ?? "#f59e0b";
  }
  if (elementType === "ev") {
    const ev = ["#00BCD4", "#0891b2", "#22d3ee", "#0e7490"];
    return ev[variant % ev.length] ?? "#00BCD4";
  }
  if (elementType === "load") {
    const load = ["var(--haeo-load-0)", "var(--haeo-load-1)", "var(--haeo-load-2)", "var(--haeo-load-3)"];
    return load[variant % load.length] ?? "var(--haeo-load-0)";
  }
  const hue = hashString(elementName) % 360;
  const lightVariants = [46, 54, 38, 62];
  const lightness = lightVariants[variant % lightVariants.length] ?? 50;
  return `hsl(${hue} 72% ${lightness}%)`;
}

// A record keyed by ElementType makes the compiler reject a missing member.
const ELEMENT_TYPE_KEYS: Record<ElementType, true> = {
  battery: true,
  battery_section: true,
  buffer: true,
  connection: true,
  deferrable_load: true,
  ev: true,
  grid: true,
  inverter: true,
  junction: true,
  load: true,
  node: true,
  solar: true,
  policy: true,
};

const ELEMENT_TYPES: ReadonlySet<string> = new Set(Object.keys(ELEMENT_TYPE_KEYS));

function isElementType(value: string): value is ElementType {
  return ELEMENT_TYPES.has(value);
}

function includeOutputType(outputType: string, direction: "+" | "-" | null): outputType is CardOutputType {
  if (outputType === "power") {
    // Plot power streams only when explicit directional metadata is present.
    if (direction !== "+" && direction !== "-") {
      return false;
    }
  }
  return (
    outputType === "power" || outputType === "price" || outputType === "state_of_charge" || outputType === "window"
  );
}

function sourceRoleForSeries(configMode: string | null, fieldName: string | null): SeriesSourceRole {
  if (configMode === null) {
    return "output";
  }
  return fieldName === "forecast" ? "forecast" : "limit";
}

/**
 * Return the battery each buffer held by a single battery belongs to, by buffer name.
 *
 * A buffer held by one battery is that battery's, so its series sit with the
 * battery's in the legend rather than as an element of their own.
 */
function bufferOwners(hass: HassLike, config: ForecastCardConfig): Map<string, string> {
  const owners = new Map<string, string>();
  const resolution = resolveTopology(
    {
      type: "custom:haeo-topology-card",
      ...(config.hub_entry_id === undefined ? {} : { hub_entry_id: config.hub_entry_id }),
    },
    hass
  );
  if (resolution.status !== "ok") {
    return owners;
  }
  for (const buffer of resolution.topology.buffers ?? []) {
    const batteries = new Set(buffer.storage.map((name) => name.split(":")[0] ?? name));
    const [battery] = batteries;
    if (batteries.size === 1 && battery !== undefined) {
      owners.set(buffer.name, battery);
    }
  }
  return owners;
}

export function normalizeSeries(hass: HassLike | null, config: ForecastCardConfig): ForecastSeries[] {
  if (!hass) {
    return [];
  }
  const hub = resolveConfiguredHub(config, hass);
  if (hub.status !== "ok" || hub.hubEntryId === null) {
    return [];
  }
  const configured = config.entities ?? [];
  const entityIds = configured.length > 0 ? configured : discoverForecastEntityIds(hass, hub.hubEntryId);

  const result: ForecastSeries[] = [];
  const elementVariantCount = new Map<string, number>();
  const owners = bufferOwners(hass, config);

  for (const entityId of entityIds) {
    const state = hass.states[entityId];
    if (!state) {
      continue;
    }
    const attrs = state.attributes;
    const rawForecast = attrs["forecast"];
    if (!Array.isArray(rawForecast) || rawForecast.length < 2) {
      continue;
    }

    const points = (rawForecast as unknown[])
      .map((item) => {
        if (item === null || item === undefined || typeof item !== "object") {
          return null;
        }
        const row = item as Record<string, unknown>;
        const timeRaw = row["time"] ?? row["timestamp"];
        const time = parseForecastTimeMs(timeRaw);
        // An on/off input, such as a calendar window, forecasts true and false
        const rawValue = row["value"];
        const value = typeof rawValue === "boolean" ? Number(rawValue) : asNumber(rawValue);
        if (time === null || value === null) {
          return null;
        }
        return { time, value };
      })
      .filter((point): point is { time: number; value: number } => point !== null);

    if (points.length < 2) {
      continue;
    }
    const sortedPoints = points.sort((a, b) => a.time - b.time);
    const times = new Float64Array(sortedPoints.length);
    const values = new Float64Array(sortedPoints.length);
    for (let idx = 0; idx < sortedPoints.length; idx += 1) {
      const point = sortedPoints[idx];
      if (!point) {
        continue;
      }
      times[idx] = point.time;
      values[idx] = point.value;
    }

    const elementTypeRaw = asString(attrs["element_type"]);
    if (!isElementType(elementTypeRaw)) {
      continue;
    }
    const elementType = elementTypeRaw;
    const configModeRaw = asString(attrs["config_mode"]);
    const configMode: ConfigMode | null =
      configModeRaw === "editable" || configModeRaw === "driven" ? configModeRaw : null;
    const fixed = attrs["fixed"] === true;
    const fieldNameRaw = attrs["field_name"];
    const fieldName = typeof fieldNameRaw === "string" ? fieldNameRaw : null;
    const sourceRoleRaw = attrs["source_role"];
    const sourceRole =
      sourceRoleRaw === "output" || sourceRoleRaw === "forecast" || sourceRoleRaw === "limit"
        ? sourceRoleRaw
        : sourceRoleForSeries(configMode, fieldName);
    const priorityRaw = attrs["priority"];
    const priority = asNumber(priorityRaw);
    const fieldType = asString(attrs["field_type"], "other");
    // An input showing where a calendar's windows are open draws as windows
    const outputType =
      attrs["calendar_projection"] === "window_active" ? "window" : fieldType === "power_limit" ? "power" : fieldType;
    const ownName = asString(attrs["element_name"], entityId);
    const elementName = owners.get(ownName) ?? ownName;
    const outputName = asString(attrs["output_name"], fieldType);
    const directionRaw = attrs["direction"];
    const direction = directionRaw === "+" || directionRaw === "-" ? directionRaw : null;
    if (!includeOutputType(outputType, direction)) {
      continue;
    }
    const unit = asString(attrs["unit_of_measurement"]);
    const friendlyName = asString(attrs["friendly_name"]);
    // Variants count per element as configured, so moving a buffer under its battery keeps the battery's colors
    const variant = elementVariantCount.get(ownName) ?? 0;
    elementVariantCount.set(ownName, variant + 1);

    result.push({
      key: `${entityId}:${outputName}`,
      entityId,
      label: friendlyName !== "" ? friendlyName : fallbackLabel(ownName, outputName, outputType),
      elementName,
      elementType,
      outputName,
      outputType,
      configMode,
      fixed,
      direction,
      sourceRole,
      priority,
      lane: inferLane(outputType),
      drawType: inferDrawType(outputType),
      unit,
      // Windows take their element's main color, so they read as that element's
      color: colorForSeries(elementType, outputType, direction, elementName, outputType === "window" ? 0 : variant),
      times,
      values,
    });
  }

  return result.sort((a, b) => a.label.localeCompare(b.label));
}
