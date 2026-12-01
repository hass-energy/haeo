import { mdiCurrentAc, mdiCurrentDc } from "@mdi/js";
import { useState } from "preact/hooks";
import type { JSX } from "preact";

import type { FieldContext } from "./selector-element";
import type { ConnectionSelectorConfig, ConnectionTargetValue } from "./types";
import { elementIcon } from "./icons";

let idCounter = 0;

const BUS_LABELS = {
  ac: "connection.options.ac_bus",
  dc: "connection.options.dc_bus",
  unknown: "connection.options.bus",
} as const;

/**
 * Where an element connects: each element it can connect to is shown as a bus
 * with the elements already on it, and the new element appears on the chosen
 * one. A bus is marked AC or DC when HAEO knows its kind, and otherwise shows
 * its element's icon. Seeing where similar equipment sits shows where this one goes.
 */
export function ConnectionField(props: FieldContext<ConnectionSelectorConfig, ConnectionTargetValue>): JSX.Element {
  const { config, value, label, helper, required, disabled, t, onChange } = props;
  const [labelId] = useState(() => {
    idCounter += 1;
    return `haeo-connection-label-${idCounter}`;
  });
  const targets = config.targets;
  const selectedIndex = targets.findIndex((target) => target.name === value?.value);
  const choose = (name: string): void => onChange({ type: "connection_target", value: name });

  const onKeyDown = (event: KeyboardEvent): void => {
    const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key];
    if (step === undefined || targets.length === 0) {
      return;
    }
    event.preventDefault();
    const next = targets[(Math.max(selectedIndex, 0) + step + targets.length) % targets.length];
    if (next !== undefined) {
      choose(next.name);
      const root = (event.currentTarget as HTMLElement).querySelectorAll<HTMLElement>("[role=radio]");
      root[targets.indexOf(next)]?.focus();
    }
  };

  return (
    <div class={`field${disabled ? " disabled" : ""}`}>
      <div class="label" id={labelId}>
        {label}
        {required ? " *" : ""}
      </div>
      <div class="buses" role="radiogroup" aria-labelledby={labelId} onKeyDown={onKeyDown}>
        {targets.map((target, index) => {
          const checked = index === selectedIndex;
          return (
            <button
              key={target.name}
              type="button"
              role="radio"
              class={`bus${checked ? " selected" : ""}`}
              aria-checked={checked}
              aria-label={t(BUS_LABELS[target.bus ?? "unknown"], { name: target.name })}
              tabIndex={checked || (selectedIndex === -1 && index === 0) ? 0 : -1}
              disabled={disabled}
              onClick={() => choose(target.name)}
            >
              <span class="bus-head">
                {target.bus === null ? (
                  <span class="bus-icon" aria-hidden="true">
                    {elementIcon(target.element_type)}
                  </span>
                ) : (
                  <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
                    <path d={target.bus === "dc" ? mdiCurrentDc : mdiCurrentAc} />
                  </svg>
                )}
                <span class="bus-name">{target.name}</span>
              </span>
              <span class="bus-elements">
                {target.elements.map((element) => (
                  <span class="bus-element" key={element.name}>
                    <span aria-hidden="true">{elementIcon(element.element_type)}</span>
                    {element.name}
                  </span>
                ))}
                {checked && (
                  <span class="bus-element ghost" aria-hidden="true">
                    {elementIcon(config.element_type)}
                  </span>
                )}
              </span>
            </button>
          );
        })}
      </div>
      {helper !== undefined && helper !== "" && <div class="helper">{helper}</div>}
    </div>
  );
}
