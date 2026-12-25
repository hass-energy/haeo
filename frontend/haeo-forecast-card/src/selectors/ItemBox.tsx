import { mdiCodeBraces, mdiFormatListBulleted } from "@mdi/js";
import type { JSX } from "preact";
import { useEffect, useRef, useState } from "preact/hooks";

import { HaSelector } from "./ha-elements";
import { Icon } from "./icons";
import { nameExpression, pickedName } from "./item-template";
import type { ItemName } from "./item-template";
import type { SelectorHass, Translate } from "./types";

/** How long typing settles before the template is rendered again. */
const DEBOUNCE_MS = 300;

/** Where in the text a template fails, which counts what is put before the user's template. */
const POSITION = / at \d+$/;

/** What a template gives, or why it fails. */
type Rendered = { result: string } | { error: string };

/** What Home Assistant answers to its ``render_template`` command. */
interface RenderedEvent {
  result?: unknown;
  error?: string;
}

/** The most decimals shown of a number, which leaves out what calculating with fractions adds, as in 0.1 + 0.2. */
const DECIMALS = 6;

/** What a template gives as text, with a number written as templates write it. */
function resultText(result: unknown): string {
  return String(typeof result === "number" ? Number(result.toFixed(DECIMALS)) : result);
}

/** Render a template in Home Assistant, again whenever it or an entity it reads changes. */
function useRendered(hass: SelectorHass | null, template: string | null): Rendered | null {
  const [rendered, setRendered] = useState<{ template: string; answer: Rendered } | null>(null);
  const connection = hass?.connection;
  useEffect(() => {
    if (connection === undefined || template === null) {
      return undefined;
    }
    let current = true;
    let unsubscribe: Promise<() => unknown> | undefined;
    const settle = (answer: Rendered): void => {
      if (current) {
        setRendered({ template, answer });
      }
    };
    const timer = setTimeout(() => {
      unsubscribe = connection.subscribeMessage<RenderedEvent>(
        ({ result, error }) =>
          settle(error === undefined ? { result: resultText(result) } : { error: error.replace(POSITION, "") }),
        { type: "render_template", template, strict: true, report_errors: true }
      );
      unsubscribe.catch((error: unknown) => settle({ error: (error as { message: string }).message }));
    }, DEBOUNCE_MS);
    return () => {
      current = false;
      clearTimeout(timer);
      unsubscribe?.then((stop) => stop()).catch(() => undefined);
    };
  }, [connection, template]);
  return template !== null && rendered?.template === template ? rendered.answer : null;
}

/** The part of Home Assistant's template editor that puts text where the cursor is. */
interface CodeEditor extends Element {
  codemirror?: {
    state: { replaceSelection: (text: string) => unknown };
    dispatch: (change: unknown) => void;
    focus: () => void;
  };
}

/** Find the editor inside Home Assistant's selector, however deep the selector nests it. */
function editorIn(root: ParentNode | null | undefined): CodeEditor["codemirror"] {
  for (const element of Array.from(root?.querySelectorAll<CodeEditor>("*") ?? [])) {
    const editor = element.codemirror ?? editorIn(element.shadowRoot);
    if (editor !== undefined) {
      return editor;
    }
  }
  return undefined;
}

export interface ItemBoxProps {
  hass: SelectorHass | null;
  t: Translate;
  label: string;
  /** The names the sensor's first item has, and the item itself as text. */
  names: ItemName[];
  item: string;
  /** The template that is filled in. */
  template: string | undefined;
  /** Make the template that gives the same for the first item, if there is one. */
  forFirstItem: ((template: string) => string) | null;
  /** The unit of what it gives. */
  unit?: string;
  /** Whether to say why the template fails, which the dialog does itself once every box is filled in. */
  showError: boolean;
  onChange: (template: string | undefined) => void;
}

/**
 * Where the time, end, or value of an item comes from: one of its names, or a template.
 *
 * Either is kept as a template, so picking a name is only a shorter way to write one.
 */
export function ItemBox(props: ItemBoxProps): JSX.Element {
  const { hass, t, label, names, item, template, forFirstItem, unit = "", showError, onChange } = props;
  const box = useRef<HTMLDivElement>(null);
  const [writing, setWriting] = useState(false);
  // The template and the name to come back to after switching between the two
  const lastWritten = useRef<string>();
  const lastPicked = useRef<string>();
  // A name that was picked shows also while no item has it
  const kept = names.some((name) => name.template === template) ? null : pickedName(template);
  const options = [
    ...names.map((name) => ({ value: name.template, label: `${name.name} (${name.example})` })),
    ...(kept === null ? [] : [{ value: template, label: kept }]),
  ];
  const picked = options.some(({ value }) => value === template);
  const usesTemplate = writing || (template !== undefined && !picked);
  const rendered = useRendered(
    hass,
    usesTemplate && forFirstItem !== null && template !== undefined && template.trim() !== ""
      ? forFirstItem(template)
      : null
  );

  const pick = (): void => {
    setWriting(false);
    lastWritten.current = picked ? undefined : template;
    if (!picked) {
      onChange(lastPicked.current);
    }
  };
  const write = (): void => {
    setWriting(true);
    lastPicked.current = template;
    // Without a template from before, it starts as the name that was picked
    if (lastWritten.current !== undefined) {
      onChange(lastWritten.current);
    }
  };
  const insert = (name: string): void => {
    const expression = nameExpression(name);
    const editor = editorIn(box.current);
    if (template === undefined || template.trim() === "") {
      onChange(`{{ ${expression} }}`);
    } else if (editor === undefined) {
      onChange(`${template}{{ ${expression} }}`);
    } else {
      editor.dispatch(editor.state.replaceSelection(expression));
      editor.focus();
    }
  };

  const switchLabel = t(usesTemplate ? "input.options.pick_value" : "input.options.template");
  return (
    <div class="item-box" ref={box}>
      {usesTemplate && <div class="item-label">{label}</div>}
      <div class="item-field">
        {usesTemplate ? (
          <HaSelector
            key="template"
            hass={hass}
            selector={{ template: {} }}
            label=""
            value={template}
            onChange={(value) => {
              setWriting(true);
              onChange(typeof value === "string" && value !== "" ? value : undefined);
            }}
          />
        ) : (
          <HaSelector
            key="names"
            hass={hass}
            selector={{ select: { mode: "dropdown", options } }}
            label={label}
            value={template}
            // An emptied box has nothing
            onChange={(value) => onChange(typeof value === "string" && value !== "" ? value : undefined)}
          />
        )}
        <button
          type="button"
          class="path-add item-switch"
          title={switchLabel}
          aria-label={`${switchLabel}: ${label}`}
          onClick={usesTemplate ? pick : write}
        >
          <Icon path={usesTemplate ? mdiFormatListBulleted : mdiCodeBraces} />
        </button>
      </div>
      {usesTemplate && (
        <>
          {names.length > 0 && (
            <div class="item-names">
              {names.map(({ name }) => (
                <button
                  key={name}
                  type="button"
                  class="item-name"
                  // Keeps the cursor in the editor
                  onMouseDown={(event) => event.preventDefault()}
                  onClick={() => insert(name)}
                >
                  {nameExpression(name)}
                </button>
              ))}
            </div>
          )}
          {item !== "" && <div class="source-item">{t("input.options.item", { item })}</div>}
          {rendered !== null && "result" in rendered && (
            <div class="item-result" role="status">
              {t("input.options.template_gives", { result: `${rendered.result} ${unit}`.trim() })}
            </div>
          )}
          {showError && rendered !== null && "error" in rendered && (
            <div class="message error" role="alert">
              {t("input.options.template_fails", { error: rendered.error })}
            </div>
          )}
        </>
      )}
    </div>
  );
}
