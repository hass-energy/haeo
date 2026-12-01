import { mdiArrowRight, mdiClose, mdiPlus } from "@mdi/js";
import type { JSX } from "preact";

import { InputField } from "./InputField";
import type { FieldContext } from "./selector-element";
import type { ConnectedElement, PolicyRule, PolicyRulesSelectorConfig, SurfacedRule } from "./types";
import { Icon, elementIcon } from "./icons";
import { newItemId, removed, replaced } from "./items";

function sameNames(names: string[] | null | undefined, other: string[] | undefined): boolean {
  const left = [...(names ?? [])].sort();
  const right = [...(other ?? [])].sort();
  return left.length === right.length && left.every((name, index) => name === right[index]);
}

/** The element whose own price field a rule stands for, if it is one. */
function surfacedOwner(rule: PolicyRule, surfaced: SurfacedRule[]): SurfacedRule | undefined {
  return surfaced.find((pattern) => sameNames(pattern.source, rule.source) && sameNames(pattern.target, rule.target));
}

/** Whether a rule is on, from the constant it stores or a bare bool it was saved with before. */
function isOn(rule: PolicyRule): boolean {
  return typeof rule.enabled === "boolean" ? rule.enabled : rule.enabled.value === true;
}

/** Return a rule's end as stored: left out when it names no elements, which means any element. */
function withEnd(rule: PolicyRule, end: "source" | "target", names: string[]): PolicyRule {
  const next = { ...rule, [end]: names };
  if (names.length === 0) {
    delete next[end];
  }
  return next;
}

/** A blank rule named apart from the others. */
function newRule(rules: PolicyRule[]): PolicyRule {
  const names = new Set(rules.map((rule) => rule.name));
  let number = rules.length + 1;
  while (names.has(`Rule ${number}`)) {
    number += 1;
  }
  return {
    id: newItemId(),
    name: `Rule ${number}`,
    enabled: { type: "constant", value: true },
    price: { type: "none" },
  };
}

interface EndProps {
  label: string;
  names: string[];
  options: ConnectedElement[];
  disabled: boolean;
  t: FieldContext<PolicyRulesSelectorConfig, PolicyRule[]>["t"];
  onChange: (names: string[]) => void;
}

/** One end of a rule: the elements it names as chips, or any element when it names none. */
function RuleEnd({ label, names, options, disabled, t, onChange }: EndProps): JSX.Element {
  const typeOf = (name: string): string => options.find((option) => option.name === name)?.element_type ?? "";
  const remaining = options.filter((option) => !names.includes(option.name));
  return (
    <div class="rule-end" role="group" aria-label={label}>
      <span class="rule-end-label">{label}</span>
      {names.length === 0 && <span class="bus-element rule-any">{t("policy_rules.options.any")}</span>}
      {names.map((name) => (
        <span key={name} class="chip">
          <span class="chip-body">
            <span aria-hidden="true">{elementIcon(typeOf(name))}</span>
            <span class="entity-name">{name}</span>
          </span>
          <button
            type="button"
            class="chip-remove"
            disabled={disabled}
            aria-label={t("input.options.remove", { name })}
            onClick={() => onChange(names.filter((other) => other !== name))}
          >
            <Icon path={mdiClose} />
          </button>
        </span>
      ))}
      {remaining.length > 0 && (
        <select
          class="rule-add-end"
          disabled={disabled}
          aria-label={t("policy_rules.options.add_endpoint", { end: label })}
          value=""
          onChange={(event) => {
            const name = event.currentTarget.value;
            if (name !== "") {
              onChange([...names, name]);
            }
          }}
        >
          <option value="">+</option>
          {remaining.map((option) => (
            <option key={option.name} value={option.name}>
              {elementIcon(option.element_type)} {option.name}
            </option>
          ))}
        </select>
      )}
    </div>
  );
}

/**
 * Every policy rule as a card: whether it is on, its name, the elements its power
 * comes from and goes to (any element when an end names none), and its price.
 * A rule an element's own price field stands for is marked with that element.
 */
export function PolicyRulesField(props: FieldContext<PolicyRulesSelectorConfig, PolicyRule[]>): JSX.Element {
  const { config, value, hass, label, helper, required, disabled, t, onChange } = props;
  const rules = value ?? [];

  const update = (rule: PolicyRule): void => onChange(replaced(rules, rule.id, rule));

  return (
    <div class={`field${disabled ? " disabled" : ""}`}>
      <div class="label">
        {label}
        {required ? " *" : ""}
      </div>
      {rules.map((rule) => {
        const owner = surfacedOwner(rule, config.surfaced);
        return (
          <div key={rule.id} class="rule">
            <div class="rule-head">
              <button
                type="button"
                role="switch"
                class={`rule-switch${isOn(rule) ? " on" : ""}`}
                aria-checked={isOn(rule)}
                aria-label={t("policy_rules.options.enabled", { rule: rule.name })}
                disabled={disabled}
                onClick={() => update({ ...rule, enabled: { type: "constant", value: !isOn(rule) } })}
              />
              <input
                type="text"
                class="rule-name"
                aria-label={t("policy_rules.options.rule_name", { rule: rule.name })}
                disabled={disabled}
                value={rule.name}
                onInput={(event) => update({ ...rule, name: event.currentTarget.value })}
              />
              {owner !== undefined && (
                <span class="bus-element rule-owner">
                  <span aria-hidden="true">{elementIcon(owner.owner_type)}</span>
                  {owner.owner}
                </span>
              )}
              <button
                type="button"
                class="path-control"
                disabled={disabled}
                aria-label={t("policy_rules.options.remove_rule", { rule: rule.name })}
                onClick={() => onChange(removed(rules, rule.id))}
              >
                <Icon path={mdiClose} />
              </button>
            </div>
            <div class="rule-ends">
              <RuleEnd
                label={t("policy_rules.options.from")}
                names={rule.source ?? []}
                options={config.sources}
                disabled={disabled}
                t={t}
                onChange={(names) => update(withEnd(rule, "source", names))}
              />
              <span class="rule-arrow" aria-hidden="true">
                <Icon path={mdiArrowRight} />
              </span>
              <RuleEnd
                label={t("policy_rules.options.to")}
                names={rule.target ?? []}
                options={config.targets}
                disabled={disabled}
                t={t}
                onChange={(names) => update(withEnd(rule, "target", names))}
              />
            </div>
            <InputField
              config={config.price}
              value={rule.price}
              hass={hass}
              label={t("policy_rules.options.price", { rule: rule.name })}
              labelHidden={true}
              required={true}
              disabled={disabled}
              t={t}
              onChange={(price) => update({ ...rule, price })}
            />
          </div>
        );
      })}
      <button
        type="button"
        class="path-kind rule-add"
        disabled={disabled}
        onClick={() => onChange([...rules, newRule(rules)])}
      >
        <Icon path={mdiPlus} />
        {t("policy_rules.options.add_rule")}
      </button>
      {helper !== undefined && helper !== "" && <div class="helper">{helper}</div>}
    </div>
  );
}
