import {
  mdiArrowDown,
  mdiArrowUp,
  mdiClose,
  mdiCurrencyUsd,
  mdiPercentOutline,
  mdiPlus,
  mdiSnowflake,
  mdiSpeedometer,
  mdiThermometerChevronUp,
  mdiWallFire,
} from "@mdi/js";
import { useState } from "preact/hooks";
import type { JSX } from "preact";

import { InputField } from "./InputField";
import type { FieldContext } from "./selector-element";
import type {
  ConnectionPathValue,
  ConnectionPathSelectorConfig,
  SchemaValue,
  PathSegment,
  ConnectionTargetValue,
  SegmentType,
} from "./types";
import { Icon, elementIcon } from "./icons";
import { inserted, moved, newItemId, removed, replaced, unusedName } from "./items";

/** Each kind of segment's icon; the kind's name comes from the integration's translations. */
const SEGMENT_ICONS: Record<string, string> = {
  power_limit: mdiSpeedometer,
  pricing: mdiCurrencyUsd,
  efficiency: mdiPercentOutline,
  extraction: mdiSnowflake,
  conduction: mdiWallFire,
  level_limit: mdiThermometerChevronUp,
};

/**
 * A connection as a chain, read top to bottom in the direction power flows: the
 * source, each segment in the order it applies, then the target. Each segment
 * is a card holding its one input, which can be moved earlier or later or
 * removed, and the (+) on each link inserts a new segment at that point.
 */
export function ConnectionPathField(
  props: FieldContext<ConnectionPathSelectorConfig, ConnectionPathValue>
): JSX.Element {
  const { config, value, hass, label, helper, required, disabled, t, onChange } = props;
  const [adding, setAdding] = useState<number | null>(null);
  const first = (index: number): ConnectionTargetValue => ({
    type: "connection_target",
    value: config.participants[index]?.name ?? "",
  });
  const path: ConnectionPathValue = value ?? { endpoints: { source: first(0), target: first(1) }, segments: [] };
  const segments = path.segments;
  // The segment types the integration offers, in its order; the keys are its segment types
  const kinds = Object.keys(config.segment_types) as SegmentType[];
  const kindName = (kind: SegmentType): string => t(`connection_path.options.${kind}`);

  const setSegments = (next: PathSegment[]): void => {
    setAdding(null);
    onChange({ ...path, segments: next });
  };

  const insert = (index: number, kind: SegmentType): void => {
    const field = config.segment_types[kind]?.field ?? "";
    const segment: PathSegment = {
      id: newItemId(),
      name: unusedName(kindName(kind), segments),
      segment_type: kind,
      [field]: undefined,
    };
    setSegments(inserted(segments, index, segment));
  };

  const endpoint = (role: "source" | "target"): JSX.Element => {
    const selected = path.endpoints[role].value;
    const participant = config.participants.find((item) => item.name === selected);
    return (
      <label class="path-endpoint">
        <span class="path-endpoint-icon" aria-hidden="true">
          {elementIcon(participant?.element_type ?? "")}
        </span>
        <select
          aria-label={t(`connection_path.options.${role}`)}
          disabled={disabled}
          value={selected}
          onChange={(event) =>
            onChange({
              ...path,
              endpoints: { ...path.endpoints, [role]: { type: "connection_target", value: event.currentTarget.value } },
            })
          }
        >
          {config.participants.map((item) => (
            <option key={item.name} value={item.name}>
              {item.name}
            </option>
          ))}
        </select>
      </label>
    );
  };

  const link = (index: number): JSX.Element => (
    <div class="path-link">
      <div class="path-line" aria-hidden="true" />
      {adding === index ? (
        <div class="path-kinds">
          {kinds.map((kind) => (
            <button key={kind} type="button" class="path-kind" disabled={disabled} onClick={() => insert(index, kind)}>
              <Icon path={SEGMENT_ICONS[kind] ?? mdiPlus} />
              {kindName(kind)}
            </button>
          ))}
          <button
            type="button"
            class="path-control"
            aria-label={t("connection_path.options.cancel")}
            onClick={() => setAdding(null)}
          >
            <Icon path={mdiClose} />
          </button>
        </div>
      ) : (
        <button
          type="button"
          class="path-add"
          disabled={disabled}
          aria-label={t("connection_path.options.add_segment")}
          onClick={() => setAdding(index)}
        >
          <Icon path={mdiPlus} />
        </button>
      )}
      <div class="path-line path-arrow" aria-hidden="true" />
    </div>
  );

  return (
    <div class={`field${disabled ? " disabled" : ""}`}>
      <div class="label">
        {label}
        {required ? " *" : ""}
      </div>
      <div class="path">
        {endpoint("source")}
        {link(0)}
        {segments.map((segment, index) => {
          const kind = config.segment_types[segment.segment_type];
          const name = segment.name !== "" ? segment.name : kindName(segment.segment_type);
          // A stored segment of a type the integration no longer offers is left out
          if (kind === undefined) {
            return null;
          }
          return (
            <div key={segment.id} class="path-step">
              <div class="path-segment">
                <div class="path-segment-head">
                  <Icon path={SEGMENT_ICONS[segment.segment_type] ?? mdiPlus} />
                  <input
                    type="text"
                    class="path-segment-name"
                    aria-label={t("connection_path.options.segment_name", { segment: name })}
                    disabled={disabled}
                    value={segment.name}
                    onInput={(event) =>
                      setSegments(replaced(segments, segment.id, { ...segment, name: event.currentTarget.value }))
                    }
                  />
                  <div class="path-controls">
                    <button
                      type="button"
                      class="path-control"
                      disabled={disabled || index === 0}
                      aria-label={t("connection_path.options.move_earlier", { segment: name })}
                      onClick={() => setSegments(moved(segments, segment.id, -1))}
                    >
                      <Icon path={mdiArrowUp} />
                    </button>
                    <button
                      type="button"
                      class="path-control"
                      disabled={disabled || index === segments.length - 1}
                      aria-label={t("connection_path.options.move_later", { segment: name })}
                      onClick={() => setSegments(moved(segments, segment.id, 1))}
                    >
                      <Icon path={mdiArrowDown} />
                    </button>
                    <button
                      type="button"
                      class="path-control"
                      disabled={disabled}
                      aria-label={t("connection_path.options.remove_segment", { segment: name })}
                      onClick={() => setSegments(removed(segments, segment.id))}
                    >
                      <Icon path={mdiClose} />
                    </button>
                  </div>
                </div>
                <InputField
                  config={kind.input}
                  value={segment[kind.field] as SchemaValue | undefined}
                  hass={hass}
                  label={name}
                  labelHidden={true}
                  required={true}
                  disabled={disabled}
                  t={t}
                  onChange={(input) => setSegments(replaced(segments, segment.id, { ...segment, [kind.field]: input }))}
                />
              </div>
              {link(index + 1)}
            </div>
          );
        })}
        {endpoint("target")}
      </div>
      {helper !== undefined && helper !== "" && <div class="helper">{helper}</div>}
    </div>
  );
}
