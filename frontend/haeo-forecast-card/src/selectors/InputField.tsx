import { mdiClose, mdiPlus } from "@mdi/js";
import { useMemo, useRef, useState } from "preact/hooks";
import type { JSX } from "preact";

import { useEntityPreviews } from "./entity-previews";
import { FieldPreview } from "./FieldPreview";
import type { Sources } from "./sources-report";
import { AttributeSources } from "./AttributeSources";
import { describeEntity, filterOptions, offeredEntityIds, readNumber } from "./search";
import { Readout, shortNumber } from "./Readout";
import type { ReadoutContent } from "./Readout";
import type { EntityOption } from "./search";
import type { InputSelectorConfig, SchemaValue, SelectorHass, Translate } from "./types";
import { Icon } from "./icons";

/** The most matches the list renders; a narrower search shows the rest. */
const MAX_OPTIONS = 100;

export interface InputFieldProps {
  config: InputSelectorConfig;
  value: SchemaValue | undefined;
  hass: SelectorHass | null;
  label: string;
  /** Keep the label for screen readers only, when something around the field shows it. */
  labelHidden?: boolean;
  helper?: string | undefined;
  required: boolean;
  disabled: boolean;
  t: Translate;
  onChange: (value: SchemaValue) => void;
}

/** A row of the list: a fixed value, every entity listed, or one entity to add. */
type Choice =
  | { kind: "constant"; value: number | boolean; allowed: boolean }
  | { kind: "all" }
  | { kind: "entity"; option: EntityOption };

let idCounter = 0;

function selectedEntities(value: SchemaValue | undefined): string[] {
  return value?.type === "entity" ? value.value : [];
}

/**
 * An entity value listing the given entities.
 *
 * The words that mean on and off belong to the entities they were read from,
 * so they are dropped when the entities change and the flow asks for them again.
 */
function entityValue(entityIds: string[]): SchemaValue {
  return { type: "entity", value: entityIds };
}

/** An entity value making a series from the sources, or nothing when none are left. */
function sourcesValue(sources: Sources, empty: SchemaValue): SchemaValue {
  const entityIds = Object.keys(sources);
  return entityIds.length === 0 ? empty : { type: "entity", value: entityIds, attributes: sources };
}

/**
 * One HAEO input: a fixed value, one or more entities, or nothing.
 *
 * The field is a token input. Typing filters the entities the field offers, and a
 * typed number is offered as a fixed value above them. A chosen value becomes a
 * chip. Every chip and choice starts with the same-sized readout of the value it
 * gives: a forecast's sparkline, an entity's current value, or the fixed value,
 * tinted.
 *
 * An empty field has a button to make a new series from the attributes of any
 * sensors instead, which then takes the place of the token input.
 */
export function InputField(props: InputFieldProps): JSX.Element {
  const { config, value, hass, label, helper, required, disabled, t, onChange } = props;
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  // Whether the input gets the focus without opening its list
  const focusingClosed = useRef(false);
  const [active, setActive] = useState(0);
  const [ids] = useState(() => {
    idCounter += 1;
    return { label: `haeo-input-label-${idCounter}`, list: `haeo-input-list-${idCounter}` };
  });
  const input = useRef<HTMLInputElement>(null);
  // The value the form opened with, which changing back to is no change
  const opened = useRef(value);
  opened.current ??= value;
  const changed = JSON.stringify(value) !== JSON.stringify(opened.current);
  const previews = useEntityPreviews(hass, config.entry_id, config.reads_forecasts);

  const allowsEntity = config.kinds.includes("entity");
  const allowsConstant = config.kinds.includes("constant");
  const empty: SchemaValue = config.kinds.includes("none") ? { type: "none" } : entityValue([]);
  const selected = selectedEntities(value);
  const sources: Sources = (value?.type === "entity" ? value.attributes : undefined) ?? {};
  const hasSources = Object.keys(sources).length > 0;
  const takesSources = config.attribute_units !== undefined && value?.type !== "constant" && selected.length === 0;

  // Sorting is the slow part, and Home Assistant replaces hass on every state change, so the
  // order is kept until the field's config changes; current states are read fresh below.
  const hasHass = hass !== null;
  const offeredIds = useMemo(() => (allowsEntity ? offeredEntityIds(hass, config) : []), [config, hasHass]);
  // The list offers what can still be added; chosen entities are the chips
  const matches = useMemo(
    () =>
      filterOptions(
        offeredIds.filter((entityId) => !selected.includes(entityId)).map((entityId) => describeEntity(hass, entityId)),
        query
      ),
    [offeredIds, hass, query, value]
  );

  const choices = useMemo((): Choice[] => {
    const result: Choice[] = [];
    const typed = readNumber(query, config);
    if (typed !== null) {
      result.push({ kind: "constant", value: typed.value, allowed: typed.allowed });
    }
    if (allowsConstant && config.value_type === "boolean" && query.trim() === "") {
      result.push({ kind: "constant", value: true, allowed: true }, { kind: "constant", value: false, allowed: true });
    }
    if (allowsEntity && matches.length > 1) {
      result.push({ kind: "all" });
    }
    for (const option of matches.slice(0, MAX_OPTIONS)) {
      result.push({ kind: "entity", option });
    }
    return result;
  }, [query, config, matches, allowsConstant, allowsEntity]);
  const constantChoices = choices.some((choice) => choice.kind === "constant");
  const entityChoices = choices.some((choice) => choice.kind !== "constant");

  const constantText = (constant: number | boolean): string => {
    if (typeof constant === "boolean") {
      return constant ? t("input.options.on") : t("input.options.off");
    }
    return config.unit !== undefined && config.unit !== "" ? `${constant} ${config.unit}` : String(constant);
  };

  const constantReadout = (constant: number | boolean): ReadoutContent => ({
    kind: "value",
    text: typeof constant === "boolean" ? constantText(constant) : shortNumber(constant, hass?.language),
    unit: typeof constant === "boolean" ? "" : (config.unit ?? ""),
    fixed: true,
  });

  // A state as short as the readout needs: a rounded number, or on and off in the user's words
  const stateText = (state: string): string => {
    if (state === "") {
      return "–";
    }
    if (state === "on" || state === "off") {
      return t(`input.options.${state}`);
    }
    const number = Number(state);
    return state.trim() !== "" && Number.isFinite(number) ? shortNumber(number, hass?.language) : state;
  };

  // How the field reads an entity: its forecast, drawn from the preview, or its current value
  const entityReadout = (entity: EntityOption): JSX.Element => {
    const values = previews[entity.entityId];
    if (values !== undefined) {
      return <Readout content={{ kind: "series", values }} label={t("input.options.forecast")} />;
    }
    // An entity with no reading shows no unit, and on and off read in the user's words in the label too
    const unit = entity.state === "" ? "" : entity.unit;
    const spoken = entity.state === "on" || entity.state === "off" ? stateText(entity.state) : entity.state;
    const full = entity.state === "" ? "–" : `${spoken} ${unit}`.trim();
    return (
      <Readout
        content={{ kind: "value", text: stateText(entity.state), unit, fixed: false }}
        label={t("input.options.current_value", { value: full })}
      />
    );
  };

  // Like an address field, a pick clears the search and closes the list until the next one
  const finishPick = (): void => {
    setQuery("");
    setOpen(false);
    setActive(0);
  };

  const choose = (choice: Choice): void => {
    if (choice.kind === "all") {
      addAll();
      return;
    }
    if (choice.kind === "constant") {
      if (!choice.allowed) {
        return;
      }
      onChange({ type: "constant", value: choice.value });
      finishPick();
      return;
    }
    onChange(entityValue([...selected, choice.option.entityId]));
    finishPick();
  };

  const addAll = (): void => {
    onChange(entityValue([...selected, ...matches.map((option) => option.entityId)]));
    finishPick();
  };

  const removeEntity = (entityId: string): void => {
    const next = selected.filter((id) => id !== entityId);
    onChange(next.length === 0 ? empty : entityValue(next));
  };

  // A fixed value's chip goes back into the input to be changed
  const editConstant = (constant: number | boolean): void => {
    onChange(empty);
    if (typeof constant === "number") {
      setQuery(String(constant));
    }
    setOpen(true);
    input.current?.focus();
  };

  // Removing only removes: it opens no list, and keeps an open one from moving the buttons away under the pointer
  const removeButton = (name: string, remove: () => void): JSX.Element => (
    <button
      type="button"
      class="chip-remove"
      disabled={disabled}
      aria-label={t("input.options.remove", { name })}
      onMouseDown={(event) => event.preventDefault()}
      onClick={(event) => {
        event.stopPropagation();
        const button = event.currentTarget;
        // Someone using the keyboard goes on from the next chip, or from the empty input
        if (button.matches(":focus")) {
          const chip = button.closest(".chip");
          const next = [chip?.nextElementSibling, chip?.previousElementSibling]
            .map((sibling) => sibling?.querySelector<HTMLElement>(".chip-remove"))
            .find((sibling) => sibling != null);
          focusingClosed.current = true;
          (next ?? input.current)?.focus();
          focusingClosed.current = false;
        }
        remove();
      }}
    >
      <Icon path={mdiClose} />
    </button>
  );

  const onKeyDown = (event: KeyboardEvent): void => {
    if (event.key === "ArrowDown") {
      event.preventDefault();
      setOpen(true);
      setActive((index) => Math.min(index + 1, Math.max(choices.length - 1, 0)));
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      setActive((index) => Math.max(index - 1, 0));
    } else if (event.key === "Enter" && open) {
      // Choosing must not also submit the form around the field
      event.preventDefault();
      event.stopPropagation();
      const choice = choices[active];
      if (choice !== undefined) {
        choose(choice);
      }
    } else if (event.key === "Escape" && open) {
      event.preventDefault();
      event.stopPropagation();
      setOpen(false);
    } else if (event.key === "Backspace" && query === "" && value !== undefined && value.type !== "none") {
      const last = selected.at(-1);
      if (last !== undefined) {
        removeEntity(last);
      } else if (value.type === "constant") {
        onChange(empty);
      }
    }
  };

  const attributeSources = config.preview !== undefined && (
    <AttributeSources
      config={{
        entry_id: config.entry_id,
        preview: config.preview,
        units: config.attribute_units ?? [],
        unit: config.unit ?? "",
      }}
      hass={hass}
      disabled={disabled}
      t={t}
      sources={sources}
      onChange={(next) => onChange(sourcesValue(next, empty))}
    />
  );

  return (
    <div class={`field${disabled ? " disabled" : ""}`}>
      <div class={props.labelHidden === true ? "visually-hidden" : "label"} id={ids.label}>
        {label}
        {required ? " *" : ""}
      </div>

      {!hasSources && (
        <>
          <div class="tokens" onClick={() => input.current?.focus()}>
            {value?.type === "constant" && (
              <span class="chip constant">
                <button
                  type="button"
                  class="chip-body"
                  disabled={disabled}
                  aria-label={t("input.options.fixed_value", { value: constantText(value.value) })}
                  onClick={() => editConstant(value.value)}
                >
                  <Readout content={constantReadout(value.value)} />
                  <span class="entity-name">{t("input.options.fixed")}</span>
                </button>
                {removeButton(constantText(value.value), () => onChange(empty))}
              </span>
            )}
            {selected.map((entityId) => {
              const entity = describeEntity(hass, entityId);
              return (
                <span class="chip entity" key={entityId}>
                  <span class="chip-body">
                    {entityReadout(entity)}
                    <span class="entity-name">{entity.name}</span>
                  </span>
                  {removeButton(entity.name, () => removeEntity(entityId))}
                </span>
              );
            })}
            <input
              ref={input}
              type="text"
              role="combobox"
              inputMode={allowsConstant && config.value_type === "number" && !allowsEntity ? "decimal" : "text"}
              aria-label={t(allowsEntity ? "input.options.search" : "input.options.enter_value", { label })}
              aria-expanded={open}
              aria-controls={ids.list}
              aria-autocomplete="list"
              autocomplete="off"
              placeholder={takesSources ? t("input.options.sensor_or_value") : undefined}
              disabled={disabled}
              value={query}
              onFocus={() => {
                setOpen(!focusingClosed.current);
              }}
              aria-activedescendant={open && choices[active] !== undefined ? `${ids.list}-${active}` : undefined}
              onBlur={() => {
                // A number typed into a field without entities is kept, so leaving it or submitting doesn't drop it;
                // beside entities it may be a search, such as for "Solar 2"
                const typed = readNumber(query, config);
                if (typed?.allowed === true && selected.length === 0) {
                  onChange({ type: "constant", value: typed.value });
                }
                finishPick();
              }}
              onInput={(event) => {
                setQuery(event.currentTarget.value);
                setActive(0);
                setOpen(true);
              }}
              onKeyDown={onKeyDown}
            />
            {/* Typing is choosing the other way to fill the field; clicks here must not open its list */}
            {takesSources && query === "" && (
              <div
                class="tokens-action"
                // Closing an open list on press would move the button away before the click
                onMouseDown={(event) => event.preventDefault()}
                onClick={(event) => event.stopPropagation()}
              >
                {attributeSources}
              </div>
            )}
          </div>

          {/* Fixed values and entities are separate groups, so adding all can't be mistaken for a value */}
          {open && choices.length > 0 && (
            <div class="options" id={ids.list} role="listbox">
              {constantChoices && (
                <ul class="option-group" role="group">
                  {choices.map((choice, index) =>
                    choice.kind !== "constant" ? null : (
                      <li
                        key={`constant-${String(choice.value)}`}
                        id={`${ids.list}-${index}`}
                        role="option"
                        class={`option constant${index === active ? " active" : ""}`}
                        aria-selected={false}
                        aria-disabled={!choice.allowed}
                        aria-label={t("input.options.fixed_value", { value: constantText(choice.value) })}
                        onMouseDown={(event) => event.preventDefault()}
                        onClick={() => choose(choice)}
                      >
                        <Readout content={constantReadout(choice.value)} />
                        <span class="option-text">
                          <span class="entity-name">{t("input.options.fixed")}</span>
                        </span>
                      </li>
                    )
                  )}
                </ul>
              )}
              {entityChoices && (
                <ul class="option-group entities" role="group">
                  {choices.map((choice, index) =>
                    choice.kind === "all" ? (
                      <li
                        key="all"
                        id={`${ids.list}-${index}`}
                        role="option"
                        class={`option all${index === active ? " active" : ""}`}
                        aria-selected={false}
                        onMouseDown={(event) => event.preventDefault()}
                        onClick={addAll}
                      >
                        <span class="readout add" aria-hidden="true">
                          <Icon path={mdiPlus} />
                        </span>
                        <span class="option-text">{t("input.options.add_all", { count: String(matches.length) })}</span>
                      </li>
                    ) : choice.kind !== "entity" ? null : (
                      <li
                        key={choice.option.entityId}
                        id={`${ids.list}-${index}`}
                        role="option"
                        class={`option${index === active ? " active" : ""}`}
                        aria-selected={false}
                        onMouseDown={(event) => event.preventDefault()}
                        onClick={() => choose(choice)}
                      >
                        {entityReadout(choice.option)}
                        <span class="option-text">
                          <span class="entity-name">{choice.option.name}</span>
                          <span class="entity-id">{choice.option.entityId}</span>
                        </span>
                      </li>
                    )
                  )}
                </ul>
              )}
            </div>
          )}
        </>
      )}

      {hasSources && attributeSources}

      {config.preview !== undefined && selected.length > 0 && !hasSources && !open && (
        <FieldPreview
          hass={hass}
          entryId={config.entry_id}
          preview={config.preview}
          entityIds={selected}
          unit={config.unit ?? ""}
          t={t}
        />
      )}

      {config.sets_horizon === true && changed && (
        <div class="message warning" role="status">
          {t(
            value?.type === "entity" && value.value.length > 0
              ? "input.options.horizon_changes"
              : "input.options.horizon_stops"
          )}
        </div>
      )}

      {helper !== undefined && helper !== "" && <div class="helper">{helper}</div>}
    </div>
  );
}
