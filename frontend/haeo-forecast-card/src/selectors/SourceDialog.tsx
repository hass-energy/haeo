import type { JSX } from "preact";
import { useEffect, useState } from "preact/hooks";

import { useSourcesReport } from "./sources-report";
import type { SourceReport, Sources, SourcesConfig, Span } from "./sources-report";
import { USES, appliedBefore } from "./source-text";
import type { SourceText } from "./source-text";
import { SeriesGraph } from "./SeriesGraph";
import { HaDialog, HaExpansionPanel, HaSelector } from "./ha-elements";
import { ItemBox } from "./ItemBox";
import { SourceType } from "./SourceType";
import { firstItem, firstItemTemplate, itemNames, itemText, pickedName } from "./item-template";
import { SourceMessages } from "./SourceMessages";
import type { SelectorHass, SourceAttributes, Translate } from "./types";

const MODES = ["linear", "previous", "next", "nearest"] as const;

/** What is filled in so far. */
type Draft = Partial<SourceAttributes>;

/** Whether every box that says how to read the values is filled in, besides the end, which can be left empty. */
function hasValues({ attribute = [], time = "", value = "", unit = "", interpolation = "" }: Draft): boolean {
  return attribute.length > 0 && [time, value, unit, interpolation].every((text) => text.trim() !== "");
}

/** The source a draft describes, once every box it needs to read the values is filled in. */
export function completeSource(draft: Draft): SourceAttributes | null {
  const { attribute = [], time = "", end = "", value = "", unit = "", interpolation = "", use_as: useAs } = draft;
  const { published } = draft;
  if (!hasValues(draft) || useAs === undefined) {
    return null;
  }
  const source: SourceAttributes = { attribute, time, value, unit, interpolation, use_as: useAs };
  return {
    ...source,
    ...(end.trim() === "" ? {} : { end }),
    ...(published === undefined || published === "" ? {} : { published }),
  };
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

/** From when to when a sensor has values. */
function wholeOf(source: SourceReport | undefined): Span | undefined {
  const times = (source?.pieces ?? []).flatMap(({ points }) => points.map(([time]) => time));
  const [start, end] = [times[0], times.at(-1)];
  return start === undefined || end === undefined ? undefined : [start, end];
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
    // A new source's prices are not marked yet
    ...(editing === null ? { published: "" } : sources[editing]),
    ...(alone ? { use_as: "base" } : {}),
  });

  const source = entityId === "" ? null : completeSource(draft);
  // The source in its place among the others, as saving would leave them
  // or by itself while its role among them is not chosen
  const read = entityId === "" ? null : completeSource({ ...draft, use_as: draft.use_as ?? "base" });
  const drafted =
    read === null ? {} : source === null ? { [entityId]: read } : replaceSource(sources, editing, entityId, source);
  const { report, error, current } = useSourcesReport(hass, config, drafted);
  const described = read === null ? undefined : report?.sources[entityId];
  const before = read === null ? others : appliedBefore(drafted, entityId);
  const kinds = report?.kinds[entityId];
  const isPrice = config.preview.output_type === "price";
  const marked = !isPrice || draft.published !== "";
  const ready = marked && source !== null && current && described !== undefined && described.error === undefined;

  const attributes = hass?.states[entityId]?.attributes ?? {};
  const lists = Object.keys(attributes).filter(
    (name) => typeof attributes[name] === "object" && attributes[name] !== null
  );
  // While the chosen lists are empty, another of the sensor's lists shows what their items will have
  const chosen = draft.attribute ?? [];
  const listed =
    chosen.find((name) => firstItem(attributes[name]) !== undefined) ??
    (chosen.length === 0 ? undefined : lists.find((name) => itemNames(firstItem(attributes[name])).length > 0));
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
      showError={read === null}
      onChange={(template) => setDraft((old) => ({ ...old, [key]: template }) as Draft)}
    />
  );
  const dropdown = (options: unknown[]): Record<string, unknown> => ({ select: { options, mode: "dropdown" } });
  const mode = MODES.find((name) => name === draft.interpolation);
  const asksUse = entityId !== "" && !alone;

  // Settings that are missing or wrong stay in view
  const needsValues = !hasValues(draft) || described?.error !== undefined;
  const [open, setOpen] = useState(editing === null);
  useEffect(() => {
    if (needsValues) {
      setOpen(true);
    }
  }, [needsValues]);
  const nameOf = (template = ""): string =>
    names.find((name) => name.template === template)?.name ??
    pickedName(template) ??
    t("input.options.source_template");
  const summary = [
    chosen.join(", "),
    `${nameOf(draft.time)}, ${nameOf(draft.value)}`,
    draft.unit,
    draft.interpolation,
  ].join(" · ");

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
        <div>
          <div class="source-sensor">
            <HaSelector
              hass={hass}
              selector={{
                entity: { filter: [{ domain: "sensor" }], exclude_entities: [...others, ...ownEntities(hass)] },
              }}
              label={t("input.options.source_sensor")}
              value={entityId}
              onChange={(value) => {
                setEntityId(typeof value === "string" ? value : "");
                // Another sensor has other kinds of prices
                setDraft((old) => ({ ...old, published: "" }));
              }}
            />
            {asksUse &&
              box(
                "use_as",
                t("input.options.source_role"),
                dropdown(USES.map((use) => ({ value: use, label: t(`input.options.use_${use}`) })))
              )}
          </div>
          {asksUse && draft.use_as !== undefined && (
            <div class="helper source-about">{text.use(draft.use_as, described, before)}</div>
          )}
        </div>
        {entityId !== "" && (
          <>
            <HaExpansionPanel
              header={t("input.options.source_values")}
              secondary={open ? "" : summary}
              expanded={open}
              collapsible={!needsValues}
              onToggle={setOpen}
            >
              <div class="source-values">
                <AttributeChoice
                  label={t("input.options.source_attribute")}
                  names={withChosen(lists, draft.attribute)}
                  empty={lists.filter((name) => firstItem(attributes[name]) === undefined)}
                  t={t}
                  chosen={chosen}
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
              </div>
            </HaExpansionPanel>
            {isPrice && (kinds !== undefined || draft.published !== "") && (
              <SourceType
                // Other kinds are marked anew, as far as they were not
                key={JSON.stringify([
                  entityId,
                  kinds?.map(({ name, sections }) => [name, ...new Set(sections.map(({ value }) => value))]),
                ])}
                hass={hass}
                t={t}
                text={text}
                color={color}
                kinds={kinds ?? []}
                whole={wholeOf(described)}
                published={draft.published}
                onChange={(published) => setDraft((old) => ({ ...old, published }) as Draft)}
              />
            )}
            {read !== null && (
              <>
                {described !== undefined && described.error === undefined && (
                  <div class="source-reads">{text.reads(described)}</div>
                )}
                <SourceMessages report={described} source={read} before={before} text={text} />
                {error !== "" && (
                  <div class="message error" role="alert">
                    {t("input.options.error_preview", { error })}
                  </div>
                )}
                <SeriesGraph pieces={described?.pieces ?? []} colors={{ [entityId]: color }} text={text} />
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
