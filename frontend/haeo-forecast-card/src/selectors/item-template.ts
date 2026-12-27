import type { KindValue } from "./sources-report";

/** The longest an example of a name's value is. */
const MAX_EXAMPLE_LENGTH = 40;

/** The longest an item is shown. */
const MAX_ITEM_LENGTH = 300;

/** Names a template finds on every item, before the item's own. */
const ITEM_METHODS = new Set([
  "clear",
  "copy",
  "fromkeys",
  "get",
  "items",
  "keys",
  "pop",
  "popitem",
  "setdefault",
  "update",
  "values",
]);

/** A name an item has, with the template that gives its value and an example of it. */
export interface ItemName {
  name: string;
  template: string;
  example: string;
}

/** The first item HAEO reads from an attribute, which a template knows as `value`. */
export function firstItem(attribute: unknown): unknown {
  if (Array.isArray(attribute)) {
    return attribute[0];
  }
  if (typeof attribute === "object" && attribute !== null) {
    const [line] = Object.entries(attribute);
    return line === undefined ? undefined : { time: line[0], value: line[1] as unknown };
  }
  return undefined;
}

/** An item as text, cut short when it is long. */
export function itemText(item: unknown): string {
  const text = item === undefined ? "" : JSON.stringify(item);
  return text.length > MAX_ITEM_LENGTH ? `${text.slice(0, MAX_ITEM_LENGTH)}…` : text;
}

/** How a template reads a name of the item. */
export function nameExpression(name: string): string {
  return /^[A-Za-z][A-Za-z0-9_]*$/.test(name) && !ITEM_METHODS.has(name)
    ? `value.${name}`
    : `value[${JSON.stringify(name)}]`;
}

/** The template that gives what an item has for a name. */
export function nameTemplate(name: string): string {
  return `{{ ${nameExpression(name)} }}`;
}

/** The name a template of {@link nameTemplate} was made for, or null when it is any other template. */
export function pickedName(template = ""): string | null {
  const [, plain, quoted] = /^\{\{ value(?:\.(\w+)|\["([^"\\]*)"\]) \}\}$/.exec(template) ?? [];
  const name = plain ?? quoted;
  return name !== undefined && nameTemplate(name) === template ? name : null;
}

/**
 * Every place a template reads the item, with the name it reads there.
 *
 * A place that does more than reading a name, such as `value.price.amount` or `value | tojson`, has none.
 */
const ITEM_USE = /(?<![\w.])value\b(?:(?:\.([A-Za-z_]\w*)|\["([^"\\]*)"\]|\['([^'\\]*)'\])(?![\w.[(]))?/g;

/** The one name of the item a template uses, or null when it uses none, several, or more than a name. */
export function usedName(template = ""): string | null {
  const names = new Set(
    Array.from(template.matchAll(ITEM_USE), ([, plain, double, single]) => plain ?? double ?? single)
  );
  const [name] = names;
  return names.size === 1 && name !== undefined ? name : null;
}

/** A template that uses one name of the item, made to use another. */
export function renamed(template: string, name: string): string {
  return template.replace(ITEM_USE, () => nameExpression(name));
}

/** The names an item has a single value for, which can be picked without writing a template. */
export function itemNames(item: unknown): ItemName[] {
  if (typeof item !== "object" || item === null || Array.isArray(item)) {
    return [];
  }
  return Object.entries(item)
    .filter(([, value]) => value !== null && typeof value !== "object")
    .map(([name, value]) => ({
      name,
      template: nameTemplate(name),
      example: String(value).slice(0, MAX_EXAMPLE_LENGTH),
    }));
}

/** The template that gives what `template` does for the first item of the attributes, with the item's real types. */
export function firstItemTemplate(entityId: string, attribute: string, isTable: boolean, template: string): string {
  const values = `state_attr(${JSON.stringify(entityId)}, ${JSON.stringify(attribute)})`;
  const item = isTable ? `dict(zip(["time", "value"], (${values}.items() | list)[0]))` : `${values}[0]`;
  return `{% set value = ${item} %}${template}`;
}

/** The template for a source with only estimated prices. */
export const ONLY_ESTIMATED = "{{ false }}";

/** The template that makes the items published in which a name has one of the values. Any other item is not. */
export function publishedTemplate(name: string, values: readonly KindValue[]): string {
  return values.length === 0
    ? ONLY_ESTIMATED
    : `{{ ${nameExpression(name)} | default(none) in ${JSON.stringify(values)} }}`;
}

/** The name and values a template of {@link publishedTemplate} was made with. */
export function publishedKinds(template = ""): { name: string; values: KindValue[] } | null {
  const match = /^\{\{ value(?:\.(\w+)|\["([^"\\]*)"\]) \| default\(none\) in (\[.+\]) \}\}$/.exec(template);
  if (match === null) {
    return null;
  }
  const [, plain, quoted, values] = match;
  return { name: (plain ?? quoted)!, values: JSON.parse(values!) as KindValue[] };
}
