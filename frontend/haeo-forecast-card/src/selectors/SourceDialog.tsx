import type { JSX } from "preact";
import { useState } from "preact/hooks";

import { useSourcesReport } from "./sources-report";
import type { Sources, SourcesConfig } from "./sources-report";
import { USES, appliedBefore } from "./source-text";
import type { SourceText } from "./source-text";
import { SeriesGraph } from "./SeriesGraph";
import { HaDialog, HaSelector } from "./ha-elements";
import { ItemBox } from "./ItemBox";
import { firstItem, firstItemTemplate, itemNames, itemText } from "./item-template";
import { SourceMessages } from "./SourceMessages";
import type { SelectorHass, SourceAttributes, Translate } from "./types";

const MODES = ["linear", "previous", "next", "nearest"] as const;

/** What is filled in so far. */
type Draft = Partial<SourceAttributes>;

/** The source a draft describes, once every box but End is filled in. */
export function completeSource(draft: Draft): SourceAttributes | null {
  const { attribute = [], time = "", end = "", value = "", unit = "", interpolation = "", use_as: useAs } = draft;
  if (attribute.length === 0 || [time, value, unit, interpolation].some((text) => text.trim() === "")) {
    return null;
  }
  if (useAs === undefined) {
    return null;
  }
  const source: SourceAttributes = { attribute, time, value, unit, interpolation, use_as: useAs };
  return end.trim() === "" ? source : { ...source, end };
}

/** The options with those chosen before that are not offered now, so that they show. */
function withChosen(options: string[], chosen: readonly string[] = []): string[] {
  return [...new Set([...options, ...chosen])];
}

/** The attributes to read, next to each other, which Home Assistant's own list of checkboxes cannot do. */
function AttributeChoice(props: {
  label: string;
  names: string[];
  /** The ones without an item now, which may get them later. */
  empty: readonly string[];
  t: Translate;
  chosen: readonly string[];
  onChange: (chosen: string[]) => void;
}): JSX.Element {
  const { label, names, empty, t, chosen, onChange } = props;
  return (
    <fieldset class="attributes">
      <legend>{label}</legend>
      {names.map((name) => (
        <label key={name}>
          <input
            type="checkbox"
            checked={chosen.includes(name)}
            onChange={({ currentTarget: { checked } }) =>
              onChange(names.filter((other) => (other === name ? checked : chosen.includes(other))))
            }
          />
          {name}
          {empty.includes(name) && <span class="attribute-empty">{t("input.options.empty_now")}</span>}
        </label>
      ))}
      {empty.length > 0 && <div class="source-item">{t("input.options.empty_list")}</div>}
    </fieldset>
  );
}

/** HAEO's own sensors, which are made from the plan the series is for. */
function ownEntities(hass: SelectorHass | null): string[] {
  return Object.values(hass?.entities ?? {}).flatMap((entity) =>
    entity?.platform === "haeo" ? [entity.entity_id] : []
  );
}

export interface SourceDialogProps {
  config: SourcesConfig;
  hass: SelectorHass | null;
  t: Translate;
  text: SourceText;
  /** The field's sources, and the one to edit, or null to add one. */
  sources: Sources;
  editing: string | null;
  color: string;
  onSave: (entityId: string, source: SourceAttributes) => void;
  onClose: () => void;
}

/** The dialog with the settings of one source. Nothing changes in the field until it is saved. */
export function SourceDialog(props: SourceDialogProps): JSX.Element {
  const { config, hass, t, text, sources, editing, color, onSave, onClose } = props;
  const others = Object.keys(sources).filter((entityId) => entityId !== editing);
  const alone = others.length === 0;
  const [entityId, setEntityId] = useState(editing ?? "");
  const [draft, setDraft] = useState<Draft>({
    ...(editing === null ? {} : sources[editing]),
    ...(alone ? { use_as: "base" } : {}),
  });

  const source = entityId === "" ? null : completeSource(draft);
  // The source in its place among the others, as saving would leave them
  const drafted = source === null ? {} : replaceSource(sources, editing, entityId, source);
  const { report, error, current } = useSourcesReport(hass, config, drafted);
  const described = source === null ? undefined : report?.sources[entityId];
  const before = source === null ? others : appliedBefore(drafted, entityId);
  const ready = source !== null && current && described !== undefined && described.error === undefined;

  const attributes = hass?.states[entityId]?.attributes ?? {};
  const lists = Object.keys(attributes).filter(
    (name) => typeof attributes[name] === "object" && attributes[name] !== null
  );
  const listed = draft.attribute?.find((name) => firstItem(attributes[name]) !== undefined);
  const item = listed === undefined ? undefined : firstItem(attributes[listed]);
  const names = itemNames(item);

  const box = <Key extends keyof SourceAttributes>(
    key: Key,
    label: string,
    selector: Record<string, unknown>,
    helper = ""
  ): JSX.Element => (
    <HaSelector
      hass={hass}
      selector={selector}
      label={label}
      helper={helper}
      value={draft[key]}
      onChange={(value) =>
        setDraft((old) => ({ ...old, [key]: value === null || value === "" ? undefined : value }) as Draft)
      }
    />
  );
  const itemBox = (key: "time" | "end" | "value", label: string, unit = ""): JSX.Element => (
    <ItemBox
      // Another sensor's items have other names
      key={`${key} ${entityId}`}
      hass={hass}
      t={t}
      label={label}
      names={names}
      item={itemText(item)}
      template={draft[key]}
      forFirstItem={
        listed === undefined
          ? null
          : (template) => firstItemTemplate(entityId, listed, !Array.isArray(attributes[listed]), template)
      }
      unit={unit}
      showError={source === null}
      onChange={(template) => setDraft((old) => ({ ...old, [key]: template }) as Draft)}
    />
  );
  const dropdown = (options: unknown[]): Record<string, unknown> => ({ select: { options, mode: "dropdown" } });
  const mode = MODES.find((name) => name === draft.interpolation);

  return (
    <HaDialog
      title={editing === null ? t("input.options.add_source") : text.name(editing)}
      onClose={onClose}
      actions={
        <>
          <button type="button" class="pill" onClick={onClose}>
            {t("input.options.cancel")}
          </button>
          <button
            type="button"
            class="pill filled"
            disabled={!ready}
            onClick={() => {
              if (source !== null) {
                onSave(entityId, source);
              }
            }}
          >
            {t(editing === null ? "input.options.add" : "input.options.save")}
          </button>
        </>
      }
    >
      <div class="source-form">
        <HaSelector
          hass={hass}
          selector={{ entity: { filter: [{ domain: "sensor" }], exclude_entities: [...others, ...ownEntities(hass)] } }}
          label={t("input.options.source_sensor")}
          value={entityId}
          onChange={(value) => setEntityId(typeof value === "string" ? value : "")}
        />
        {entityId !== "" && (
          <>
            {!alone &&
              box(
                "use_as",
                t("input.options.source_use_as"),
                dropdown(USES.map((use) => ({ value: use, label: t(`input.options.use_${use}`) }))),
                draft.use_as === undefined ? "" : text.use(draft.use_as, described, before)
              )}
            <AttributeChoice
              label={t("input.options.source_attribute")}
              names={withChosen(lists, draft.attribute)}
              empty={lists.filter((name) => firstItem(attributes[name]) === undefined)}
              t={t}
              chosen={draft.attribute ?? []}
              onChange={(attribute) => setDraft((old) => ({ ...old, attribute }))}
            />
            <div class="source-row">
              {itemBox("time", t("input.options.source_time"))}
              {itemBox("end", t("input.options.source_end"))}
            </div>
            {itemBox("value", t("input.options.source_value"), draft.unit)}
            <div class="source-row">
              {box(
                "unit",
                t("input.options.source_unit"),
                dropdown(withChosen(config.units, draft.unit === undefined ? [] : [draft.unit]))
              )}
              {box(
                "interpolation",
                t("input.options.source_interpolation"),
                dropdown([...MODES]),
                mode === undefined ? "" : t(`input.options.interpolation_${mode}`)
              )}
            </div>
            {source !== null && (
              <>
                {described !== undefined && described.error === undefined && (
                  <div class="source-reads">{text.reads(described)}</div>
                )}
                <SourceMessages report={described} source={source} before={before} text={text} />
                {error !== "" && (
                  <div class="message error" role="alert">
                    {t("input.options.error_preview", { error })}
                  </div>
                )}
                {described !== undefined && described.points.length > 0 && (
                  <SeriesGraph
                    pieces={[{ source: entityId, points: described.points }]}
                    colors={{ [entityId]: color }}
                    text={text}
                  />
                )}
              </>
            )}
          </>
        )}
      </div>
    </HaDialog>
  );
}

/** The sources with one replaced in its place, or added at the end. */
export function replaceSource(
  sources: Sources,
  editing: string | null,
  entityId: string,
  source: SourceAttributes
): Sources {
  const entries = Object.entries(sources).map((entry) =>
    entry[0] === editing ? ([entityId, source] as const) : entry
  );
  return Object.fromEntries(editing === null ? [...entries, [entityId, source] as const] : entries);
}
