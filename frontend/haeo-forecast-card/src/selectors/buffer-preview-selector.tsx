import type { JSX } from "preact";

import { BufferPreviewField } from "./BufferPreviewField";
import type { FieldContext } from "./selector-element";
import type { BufferPreviewSelectorConfig } from "./types";

/**
 * Return the values of the outermost form around an element, crossing shadow roots.
 *
 * A selector is only given its own value, so the preview reads the rest of the
 * buffer's form from Home Assistant's form element, whose `data` holds them all.
 */
export function formData(start: Node): Record<string, unknown> | null {
  let found: Record<string, unknown> | null = null;
  let node: Node | null = start;
  while (node !== null) {
    if (node instanceof HTMLElement && node.localName === "ha-form" && "data" in node) {
      const data = (node as HTMLElement & { data: unknown }).data;
      if (data !== null && typeof data === "object") {
        found = data as Record<string, unknown>;
      }
    }
    node = node.parentNode ?? (node instanceof ShadowRoot ? node.host : null);
  }
  return found;
}

/** The buffer form's preview: what the buffer would do, planned from the rest of the form. */
export function BufferPreviewSelectorField(context: FieldContext<BufferPreviewSelectorConfig, null>): JSX.Element {
  return (
    <div class="field">
      <div class="label">{context.label}</div>
      <BufferPreviewField
        hass={context.hass}
        entryId={context.config.entry_id}
        replaces={context.config.replaces}
        readForm={() => formData(context.host)}
        t={context.t}
      />
    </div>
  );
}
