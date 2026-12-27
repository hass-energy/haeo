import { firstItem, itemNames, nameTemplate, pickedName, renamed, usedName } from "./item-template";
import type { SourcesConfig } from "./sources-report";
import type { SelectorHass, SourceAttributes } from "./types";

/** What is filled in so far. */
export type Draft = Partial<SourceAttributes>;

/** How to read a sensor from what its lists hold, by the names their items have. */
export interface FoundSettings {
  attribute: string;
  time: string;
  end?: string;
  /** Left out when the sensor does not say which one it is. */
  value?: string;
  unit?: string;
  interpolation?: string;
  /** The attributes with the same names at other times. */
  more: string[];
}

/** What the integration's ``haeo/source_settings`` command returns. */
export interface SourceSettings {
  /** Whether the settings from before read the sensor. */
  keeps: boolean;
  found: FoundSettings | null;
}

/** Ask which sensors have lists that can be read. */
export function fetchSensors(callWS: NonNullable<SelectorHass["callWS"]>, config: SourcesConfig): Promise<string[]> {
  return callWS<string[]>({ type: "haeo/source_sensors", output_type: config.preview.output_type });
}

/** Ask how a sensor that was just chosen can be read, and whether the settings from before do. */
export function fetchSettings(
  callWS: NonNullable<SelectorHass["callWS"]>,
  config: SourcesConfig,
  entityId: string,
  before: SourceAttributes | null
): Promise<SourceSettings> {
  return callWS<SourceSettings>({
    type: "haeo/source_settings",
    entry_id: config.entry_id,
    entity_id: entityId,
    output_type: config.preview.output_type,
    ...(before === null ? {} : { before: { [entityId]: before } }),
  });
}

/** The template that calculates the value from one name of the item, or undefined when it does not. */
export function calculation(template: string | undefined): string | undefined {
  return pickedName(template) === null && usedName(template) !== null ? template : undefined;
}

/** A sensor's attributes by name. */
type Attributes = Readonly<Record<string, unknown>>;

/** Whether an attribute holds a list or table that can have times, or none of its items yet. */
function canHaveTimes(attribute: unknown): boolean {
  if (typeof attribute !== "object" || attribute === null) {
    return false;
  }
  if (Array.isArray(attribute)) {
    // A plain number or text has no time beside it
    return attribute.length === 0 || (typeof attribute[0] === "object" && attribute[0] !== null);
  }
  // A table has its times as names, where one of other things has words
  return Object.keys(attribute).every((name) => /^\d/.test(name));
}

/** A sensor's attributes to choose from: those that can be read, now or once they are not empty. */
export function readableLists(attributes: Attributes): string[] {
  return Object.keys(attributes).filter((name) => {
    // An empty list for tomorrow gets the same items as the one for today
    const today = attributes[name.replace("tomorrow", "today").replace("Tomorrow", "Today")] ?? [];
    return canHaveTimes(attributes[name]) && (firstItem(attributes[name]) !== undefined || canHaveTimes(today));
  });
}

/**
 * The attributes for tomorrow that go with chosen ones for today and are not chosen.
 *
 * They are told by their name, because they are empty until their data arrives.
 * One that has items already must have the same names in them.
 */
export function missingTomorrow(attributes: Attributes, chosen: readonly string[]): string[] {
  const namesIn = (attribute: string): string =>
    JSON.stringify(itemNames(firstItem(attributes[attribute])).map(({ name }) => name));
  return chosen.flatMap((today) => {
    const tomorrow = today.replace("today", "tomorrow").replace("Today", "Tomorrow");
    const list = attributes[tomorrow];
    const goesWith =
      list === null ||
      (typeof list === "object" && (firstItem(list) === undefined || namesIn(tomorrow) === namesIn(today)));
    return goesWith && !chosen.includes(tomorrow) ? [tomorrow] : [];
  });
}

/** The boxes filled in with what was found, and with the user's own calculation, which keeps only the role. */
export function filledIn(
  draft: Draft,
  found: FoundSettings | null,
  calculates: string | undefined,
  attributes: Attributes
): Draft {
  const role = draft.use_as === undefined ? {} : { use_as: draft.use_as };
  // Another sensor has other kinds of prices
  if (found === null) {
    return { ...role, published: "" };
  }
  const { attribute, time, end, value, unit, interpolation } = found;
  return {
    ...role,
    published: "",
    attribute: [attribute, ...missingTomorrow(attributes, [attribute])],
    time: nameTemplate(time),
    ...(end === undefined ? {} : { end: nameTemplate(end) }),
    ...(value === undefined
      ? {}
      : { value: calculates === undefined ? nameTemplate(value) : renamed(calculates, value) }),
    ...(unit === undefined ? {} : { unit }),
    ...(interpolation === undefined ? {} : { interpolation }),
  };
}
