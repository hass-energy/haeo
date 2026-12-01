/**
 * A selector is only given its own value, so a field that depends on other fields
 * reads them from Home Assistant's form elements around it, whose `data` holds
 * the values of the fields they render.
 */

/** Return the data of each form around an element, innermost first, crossing shadow roots. */
function formsAround(start: Node): Record<string, unknown>[] {
  const forms: Record<string, unknown>[] = [];
  let node: Node | null = start;
  while (node !== null) {
    if (node instanceof HTMLElement && node.localName === "ha-form" && "data" in node) {
      const data = (node as HTMLElement & { data: unknown }).data;
      if (data !== null && typeof data === "object") {
        forms.push(data as Record<string, unknown>);
      }
    }
    node = node.parentNode ?? (node instanceof ShadowRoot ? node.host : null);
  }
  return forms;
}

/** Return the values of the outermost form around an element: every field of the form. */
export function formData(start: Node): Record<string, unknown> | null {
  return formsAround(start).at(-1) ?? null;
}

/** Return the values of the innermost form around an element: the fields of the section it is in. */
export function sectionData(start: Node): Record<string, unknown> | null {
  return formsAround(start)[0] ?? null;
}
