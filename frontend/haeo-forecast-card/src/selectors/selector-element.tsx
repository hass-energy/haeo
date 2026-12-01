import { render } from "preact";
import type { JSX } from "preact";

import { watchFrontendVersion } from "../frontend-version";
import { registerCardElement } from "../register-card-element";
import { SELECTOR_STYLES } from "./styles";
import type { SelectorConfigs, SelectorHass, Translate } from "./types";

/** Where the integration's selector strings live in Home Assistant's translations. */
const TRANSLATION_PREFIX = "component.haeo.selector.";

/** What a selector element passes the field it renders. */
export interface FieldContext<Config, Value> {
  config: Config;
  value: Value | undefined;
  hass: SelectorHass | null;
  label: string;
  helper: string | undefined;
  required: boolean;
  disabled: boolean;
  t: Translate;
  onChange: (value: Value) => void;
  /** The selector element the field renders in, which sits in the form. */
  host: HTMLElement;
}

/** A selector's field: what it renders for the properties Home Assistant passes. */
export type SelectorField<Config, Value> = (context: FieldContext<Config, Value>) => JSX.Element | null;

/**
 * Return the element Home Assistant renders for a selector of type `selectorType`, showing `Field`.
 *
 * The element takes the properties `ha-selector` passes to every selector and
 * reports a change with a `value-changed` event, as Home Assistant's own
 * selectors do.
 */
export function selectorElement<Config, Value>(
  selectorType: string,
  Field: SelectorField<Config, Value>
): new () => HaeoSelectorElement<Config, Value> {
  return class extends HaeoSelectorElement<Config, Value> {
    protected readonly selectorType = selectorType;

    protected renderField(context: FieldContext<Config, Value>): JSX.Element | null {
      return <Field {...context} />;
    }
  };
}

/**
 * Register the element Home Assistant renders for a selector of type `selectorType`, showing `Field`.
 *
 * The field takes the config the integration sends a selector of that type.
 */
export function defineSelector<Type extends keyof SelectorConfigs, Value>(
  selectorType: Type,
  Field: SelectorField<SelectorConfigs[Type], Value>
): void {
  registerCardElement(`ha-selector-${selectorType}`, selectorElement(selectorType, Field));
}

/** A HAEO selector element, with the properties `ha-selector` sets on it. */
export abstract class HaeoSelectorElement<Config, Value> extends HTMLElement {
  protected abstract readonly selectorType: string;
  private _hass: SelectorHass | null = null;
  private _selector: Record<string, Config> | null = null;
  private _value: Value | undefined = undefined;
  private _label = "";
  private _helper: string | undefined = undefined;
  private _required = false;
  private _disabled = false;

  set hass(hass: SelectorHass | null) {
    this._hass = hass;
    watchFrontendVersion(hass);
    this.update();
  }
  set selector(selector: Record<string, Config> | null) {
    this._selector = selector;
    this.update();
  }
  get value(): Value | undefined {
    return this._value;
  }
  set value(value: Value | undefined) {
    this._value = value;
    this.update();
  }
  set label(label: string | undefined) {
    this._label = label ?? "";
    this.update();
  }
  set helper(helper: string | undefined) {
    this._helper = helper;
    this.update();
  }
  set required(required: boolean) {
    this._required = required;
    this.update();
  }
  set disabled(disabled: boolean) {
    this._disabled = disabled;
    this.update();
  }

  connectedCallback(): void {
    this.update();
  }

  /** Render the field for the selector's config and value. */
  protected abstract renderField(context: FieldContext<Config, Value>): JSX.Element | null;

  // hass.localize rather than the form's localizeValue, which older frontends call without placeholder values
  private readonly localizeKey: Translate = (key, values) => {
    const text = this._hass?.localize(`${TRANSLATION_PREFIX}${key}`, values) ?? "";
    return text === "" ? key : text;
  };

  private readonly onChange = (value: Value): void => {
    this._value = value;
    this.update();
    this.dispatchEvent(new CustomEvent("value-changed", { detail: { value }, bubbles: true, composed: true }));
  };

  private update(): void {
    const config = this._selector?.[this.selectorType];
    if (!this.isConnected || config === undefined) {
      return;
    }
    const root = this.shadowRoot ?? this.attachShadow({ mode: "open" });
    render(
      <>
        <style>{SELECTOR_STYLES}</style>
        {this.renderField({
          config,
          value: this._value,
          hass: this._hass,
          label: this._label,
          helper: this._helper,
          required: this._required,
          disabled: this._disabled,
          t: this.localizeKey,
          onChange: this.onChange,
          host: this,
        })}
      </>,
      root
    );
  }
}
