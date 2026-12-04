import type { JSX } from "preact";

import { NODE_STYLES } from "../element-styles";

/** A Material Design icon from its SVG path. */
export function Icon({ path }: { path: string }): JSX.Element {
  return (
    <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
      <path d={path} />
    </svg>
  );
}

/** The emoji an element type is drawn with, as the topology card draws it. */
export function elementIcon(elementType: string): string {
  return (NODE_STYLES[elementType] ?? NODE_STYLES["unknown"])?.icon ?? "";
}
