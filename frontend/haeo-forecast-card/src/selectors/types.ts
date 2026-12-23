import type { SubscribingConnection } from "../frontend-version";
import type { HassLocaleSettings } from "../locale-format";
import type { ConnectionPath, PolicyRuleValue, SegmentType, SelectorStrings } from "./generated";
import type { ListItem } from "./items";

// The selectors' configs and values, generated from the integration's Python types
export type * from "./generated";

export interface EntityStateLike {
  entity_id: string;
  state: string;
  last_updated?: string;
  attributes: Record<string, unknown>;
}

export interface SelectorHass {
  states: Record<string, EntityStateLike | undefined>;
  /** The user's language, which numbers are formatted in. */
  language?: string;
  /** Call a websocket command, as Home Assistant's frontend does. */
  callWS?: <T>(message: Record<string, unknown>) => Promise<T>;
  connection?: SubscribingConnection;
  /** The user's localization settings. */
  locale?: HassLocaleSettings;
  config?: { time_zone?: string };
  /** The entity registry, as Home Assistant's frontend keeps it. */
  entities?: Record<string, { entity_id: string; platform?: string } | undefined>;
  localize: (key: string, values?: Record<string, string>) => string;
}

/** Look up a selector string by its key, filling in the placeholders it takes. */
export type Translate = <K extends keyof SelectorStrings>(
  key: K,
  values?: Record<SelectorStrings[K], string>
) => string;

/**
 * One segment as HAEO stores it: its identifier, name and type, and its one input
 * under the field its type names, which Python cannot spell as a type.
 */
export type PathSegment = ListItem & { segment_type: SegmentType } & Record<string, unknown>;

/** A connection's endpoints and segments, as the path editor edits them. */
export interface ConnectionPathValue extends Omit<ConnectionPath, "segments"> {
  segments: PathSegment[];
}

/** A policy rule as the editor reads it: stored rules can still hold whether they are on as a bare bool. */
export interface PolicyRule extends Omit<PolicyRuleValue, "enabled"> {
  enabled: PolicyRuleValue["enabled"] | boolean;
}
