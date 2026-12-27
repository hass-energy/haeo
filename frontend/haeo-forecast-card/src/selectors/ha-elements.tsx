import type { ComponentChildren, JSX } from "preact";
import { useEffect, useLayoutEffect, useRef } from "preact/hooks";
import { h } from "preact";

import type { SelectorHass } from "./types";

export interface HaSelectorProps {
  hass: SelectorHass | null;
  /** The selector's config, as an integration would send it. */
  selector: Record<string, unknown>;
  label: string;
  helper?: string;
  disabled?: boolean;
  /** Whether it always has a value, and so cannot be emptied. */
  required?: boolean;
  value: unknown;
  onChange: (value: unknown) => void;
}

/** One of Home Assistant's own selectors. */
export function HaSelector({
  onChange,
  helper = "",
  disabled = false,
  required = false,
  ...properties
}: HaSelectorProps): JSX.Element {
  const holder = useRef<HTMLDivElement>(null);
  const element = useRef<HTMLElement | null>(null);
  const change = useRef(onChange);
  change.current = onChange;

  useLayoutEffect(() => {
    const selector = document.createElement("ha-selector");
    selector.addEventListener("value-changed", (event) => {
      // The form around the field would take it for the field's own value
      event.stopPropagation();
      change.current((event as CustomEvent<{ value: unknown }>).detail.value);
    });
    element.current = selector;
    holder.current?.append(selector);
    return () => selector.remove();
  }, []);
  useLayoutEffect(() => {
    if (element.current !== null) {
      Object.assign(element.current, { ...properties, helper, disabled, required });
    }
  });
  return <div class="ha-selector" ref={holder} />;
}

export interface HaExpansionPanelProps {
  header: string;
  /** The line below the header. */
  secondary: string;
  expanded: boolean;
  /** Whether it can be opened and closed. */
  collapsible: boolean;
  onToggle: (expanded: boolean) => void;
  children: ComponentChildren;
}

/** Home Assistant's own collapsible panel, which it shows the sections of a form in. */
export function HaExpansionPanel(props: HaExpansionPanelProps): JSX.Element {
  const { header, secondary, expanded, collapsible, onToggle, children } = props;
  const holder = useRef<HTMLDivElement>(null);
  const toggle = useRef(onToggle);
  toggle.current = onToggle;

  useLayoutEffect(() => {
    const panel = holder.current!.firstElementChild!;
    // The section of the form around the field listens for its own panel
    panel.addEventListener("expanded-will-change", (event) => event.stopPropagation());
    panel.addEventListener("expanded-changed", (event) => {
      event.stopPropagation();
      toggle.current((event as CustomEvent<{ expanded: boolean }>).detail.expanded);
    });
  }, []);
  useLayoutEffect(() => {
    const panel = holder.current!.firstElementChild!;
    Object.assign(panel, { header, secondary, expanded, noCollapse: !collapsible, outlined: true });
  });
  return (
    <div class="ha-expansion-panel" ref={holder}>
      {h("ha-expansion-panel", {}, children)}
    </div>
  );
}

export interface HaDialogProps {
  title: string;
  onClose: () => void;
  /** The buttons at the bottom. */
  actions: ComponentChildren;
  children: ComponentChildren;
}

/** What Home Assistant's dialogs report, which the dialog of the form around the field listens for too. */
const DIALOG_EVENTS = [
  "opening",
  "opened",
  "closing",
  "closed",
  "after-show",
  "after-hide",
  "wa-show",
  "wa-hide",
  "wa-after-show",
  "wa-after-hide",
];

/** Home Assistant's own dialog, on top of the form's dialog. */
export function HaDialog({ title, onClose, actions, children }: HaDialogProps): JSX.Element {
  const holder = useRef<HTMLDivElement>(null);
  const content = useRef<HTMLDivElement>(null);
  const close = useRef(onClose);
  close.current = onClose;
  // Newer versions of Home Assistant title the dialog and place its buttons in another way
  const titled = "headerTitle" in (customElements.get("ha-dialog")?.prototype ?? {});

  useEffect(() => {
    const element = holder.current!;
    const dialog = element.firstElementChild as HTMLElement;
    const root = element.getRootNode() as Document | ShadowRoot;
    const opener = root.activeElement as HTMLElement | null;
    for (const name of DIALOG_EVENTS) {
      element.addEventListener(name, (event) => event.stopPropagation());
    }
    // On the dialog itself, because not every version lets these events bubble
    dialog.addEventListener("closed", (event) => {
      if (event.target === dialog) {
        close.current();
      }
    });
    dialog.addEventListener("opened", (event) => {
      // The dialog hears the keyboard only while the focus is in it
      if (event.target === dialog && !element.contains(root.activeElement)) {
        content.current?.focus();
      }
    });
    element.addEventListener("keydown", (event) => {
      // Enter would submit the form, and Escape close its dialog
      if (event.key === "Enter" || event.key === "Escape") {
        event.stopPropagation();
      }
      if (event.key === "Escape" && !event.defaultPrevented) {
        close.current();
      }
    });
    Object.assign(
      dialog,
      titled ? { preventScrimClose: true, open: true } : { scrimClickAction: "", escapeKeyAction: "", open: true }
    );
    // Once the dialog is gone, so that the form around the field can have the focus again
    return () => void setTimeout(() => opener?.focus());
  }, []);
  useEffect(() => {
    Object.assign(holder.current!.firstElementChild!, titled ? { headerTitle: title } : { heading: title });
  }, [title, titled]);

  return (
    <div class="source-dialog" ref={holder}>
      {h("ha-dialog", {}, [
        <div key="content" class="dialog-content" tabIndex={-1} ref={content}>
          {children}
        </div>,
        <div key="actions" class="dialog-actions" slot={titled ? "footer" : "primaryAction"}>
          {actions}
        </div>,
      ])}
    </div>
  );
}
