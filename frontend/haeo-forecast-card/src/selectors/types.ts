import type { SubscribingConnection } from "../frontend-version";
/** A configured input, as HAEO stores it and as the selector reports it. */
export type InputValue =
  | { type: "entity"; value: string[]; on_states?: string[]; off_states?: string[] }
  | { type: "constant"; value: number | boolean }
  | { type: "none" };

export type InputKind = InputValue["type"];

/** How to preview what a field's entities combine to: the `haeo/input_preview` command's arguments. */
export interface InputPreviewConfig {
  entry_id: string;
  output_type: string;
  boundaries: boolean;
  non_negative: boolean;
}

/** The `haeo_input` selector config the integration sends. */
export interface InputSelectorConfig {
  /** Kinds of value the field accepts. */
  kinds: InputKind[];
  /** Whether the constant is a number or an on/off value. */
  value_type: "number" | "boolean";
  /** Domains the field's entities come from. */
  domains: string[];
  /**
   * The offered entities the field reads as forecasts, each with a preview of its values from now,
   * empty when there is none to show. The field reads the rest as their current value.
   */
  forecasts: Record<string, number[]>;
  /** The entities the field offers when it narrows its domains, such as by unit. */
  entities?: string[];
  /** Set for a field feeding a time series input. */
  preview?: InputPreviewConfig;
  min?: number;
  max?: number;
  step?: number;
  unit?: string;
}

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
  localize: (key: string, values?: Record<string, string>) => string;
}

/** Look up a translated string by key, filling `{name}` placeholders. */
export type Translate = (key: string, values?: Record<string, string>) => string;

/** An element already connected to a connection target. */
export interface ConnectedElement {
  name: string;
  element_type: string;
}

/** An element a connection field can connect to, and what is already connected to it. */
export interface ConnectionTarget {
  name: string;
  element_type: string;
  /** The kind of bus the target is, when HAEO knows it: an inverter's DC bus, or the AC switchboard. */
  bus: "ac" | "dc" | null;
  elements: ConnectedElement[];
}

/** The `haeo_connection` selector config the integration sends. */
export interface ConnectionSelectorConfig {
  /** The kind of element being configured. */
  element_type: string;
  targets: ConnectionTarget[];
}

/** How the path element edits one kind of segment: the field it sets, through an input element. */
export interface SegmentTypeConfig {
  field: string;
  input: InputSelectorConfig;
}

/** The `haeo_connection_path` selector config the integration sends. */
export interface ConnectionPathConfig {
  /** The elements a connection can start or end at. */
  participants: ConnectedElement[];
  /** Each kind of segment, in the order the element offers them. */
  segment_types: Record<string, SegmentTypeConfig>;
}

/** An element a connection joins, as HAEO stores it. */
export interface ConnectionTargetValue {
  type: "connection_target";
  value: string;
}

/** One segment as HAEO stores it: its identifier, name, kind, and its one input under that kind's field. */
export type PathSegment = { id: string; name: string; segment_type: string } & Record<string, unknown>;

/** A connection's endpoints, and its segments in the order power passes through them, as HAEO stores them. */
export interface ConnectionPath {
  endpoints: { source: ConnectionTargetValue; target: ConnectionTargetValue };
  segments: PathSegment[];
}

/** A rule pattern an element's own price field stands for: the element on one side, any on the other. */
export interface SurfacedRule {
  owner: string;
  owner_type: string;
  source: string[] | null;
  target: string[] | null;
}

/** The `haeo_policy_rules` selector config the integration sends. */
export interface PolicyRulesConfig {
  sources: ConnectedElement[];
  targets: ConnectedElement[];
  price: InputSelectorConfig;
  surfaced: SurfacedRule[];
}

/**
 * One policy rule as HAEO stores it. An end naming no elements is left out and means any element.
 * Whether it is on is a constant, or a bare bool a rule was saved with before.
 */
export interface PolicyRule {
  id: string;
  name: string;
  enabled: { type: "constant"; value: boolean } | boolean;
  source?: string[];
  target?: string[];
  price: InputValue;
}
