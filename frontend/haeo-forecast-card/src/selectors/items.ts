/**
 * The items of a stored list, such as policy rules and connection segments.
 *
 * Each item has a name, which names its input entities, and a hidden identifier,
 * which keys them and its card. The editor gives an item its identifier when it
 * is added, and the item keeps it as it is renamed, moved, or edited.
 */

/** What every list item has. */
export interface ListItem {
  id: string;
  name: string;
}

/** Return a new identifier for an item being added. */
export function newItemId(): string {
  const bytes = crypto.getRandomValues(new Uint8Array(4));
  return Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
}

/** Return `base`, numbered from 2 when another item already has it. */
export function unusedName(base: string, items: ListItem[]): string {
  const names = new Set(items.map((item) => item.name));
  let number = 1;
  let name = base;
  while (names.has(name)) {
    number += 1;
    name = `${base} ${number}`;
  }
  return name;
}

/** Return the items with the one whose identifier is `id` replaced. */
export function replaced<T extends ListItem>(items: T[], id: string, item: T): T[] {
  return items.map((other) => (other.id === id ? item : other));
}

/** Return the items without the one whose identifier is `id`. */
export function removed<T extends ListItem>(items: T[], id: string): T[] {
  return items.filter((item) => item.id !== id);
}

/** Return the items with the one whose identifier is `id` moved `step` places later, or earlier when negative. */
export function moved<T extends ListItem>(items: T[], id: string, step: number): T[] {
  const from = items.findIndex((item) => item.id === id);
  const to = from + step;
  if (from === -1 || to < 0 || to >= items.length) {
    return items;
  }
  const next = [...items];
  const [item] = next.splice(from, 1);
  if (item !== undefined) {
    next.splice(to, 0, item);
  }
  return next;
}

/** Return the items with `item` inserted at `index`. */
export function inserted<T extends ListItem>(items: T[], index: number, item: T): T[] {
  return [...items.slice(0, index), item, ...items.slice(index)];
}
