import type { JSX } from "preact";

import { BufferPreviewField } from "./BufferPreviewField";
import { formData } from "./form-data";
import type { FieldContext } from "./selector-element";
import type { BufferPreviewSelectorConfig } from "./types";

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
