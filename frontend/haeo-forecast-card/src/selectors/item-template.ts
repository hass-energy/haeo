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

/** The names an item has a single value for, which can be picked without writing a template. */
export function itemNames(item: unknown): ItemName[] {
  if (typeof item !== "object" || item === null || Array.isArray(item)) {
    return [];
  }
  return Object.entries(item)
    .filter(([, value]) => value !== null && typeof value !== "object")
    .map(([name, value]) => ({
      name,
      template: `{{ ${nameExpression(name)} }}`,
      example: String(value).slice(0, MAX_EXAMPLE_LENGTH),
    }));
}

/** The template that gives what `template` does for the first item of the attributes, with the item's real types. */
export function firstItemTemplate(entityId: string, attribute: string, isTable: boolean, template: string): string {
  const values = `state_attr(${JSON.stringify(entityId)}, ${JSON.stringify(attribute)})`;
  const item = isTable ? `dict(zip(["time", "value"], (${values}.items() | list)[0]))` : `${values}[0]`;
  return `{% set value = ${item} %}${template}`;
}
