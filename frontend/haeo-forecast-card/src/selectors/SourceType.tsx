import type { JSX } from "preact";
import { useState } from "preact/hooks";

import { HaSelector } from "./ha-elements";
import { ONLY_ESTIMATED, publishedKinds, publishedTemplate } from "./item-template";
import type { ItemKinds, KindSection, KindValue, Span } from "./sources-report";
import type { SourceText } from "./source-text";
import type { SelectorHass, Translate } from "./types";

type Prices = "published" | "estimated";

const PRICES: readonly Prices[] = ["published", "estimated"];

/** What a section is marked by: the kind of its prices, or null for a sensor that has only one. */
type SectionValue = KindValue | null;

/** A section of the timeline, which has no time when the sensor has none of its kind now. */
interface Section extends Partial<Omit<KindSection, "value">> {
  value: SectionValue;
}

/** The sections a name splits a sensor's prices in, or the one section without a name. */
interface Timeline {
  name: string | null;
  sections: Section[];
}

/** What the sections are, each once. */
const valuesOf = (sections: readonly Section[]): SectionValue[] => [...new Set(sections.map(({ value }) => value))];

/** The timelines to choose from: one for each name that tells kinds of prices apart, or the one with every price. */
function timelines(
  kinds: readonly ItemKinds[],
  published: string | undefined,
  whole: Span | undefined
): [Timeline, ...Timeline[]] {
  const marked = publishedKinds(published);
  // The name the prices were marked by shows also while the sensor does not have it
  const known = marked === null || kinds.some(({ name }) => name === marked.name) ? [] : [marked.name];
  const [first, ...rest] = [...kinds, ...known.map((name) => ({ name, sections: [] }))].flatMap(
    ({ name, sections }): Timeline[] => {
      if (name !== marked?.name) {
        return valuesOf(sections).length > 1 ? [{ name, sections }] : [];
      }
      const gone = marked.values.filter((value) => !valuesOf(sections).includes(value));
      return [{ name, sections: [...sections, ...gone.map((value) => ({ value }))] }];
    }
  );
  return first === undefined
    ? [{ name: null, sections: [{ value: null, ...(whole && { start: whole[0], end: whole[1] }) }] }]
    : [first, ...rest];
}

/** The template for the prices marked as published, which a source with only published prices has none of. */
function templateFor(name: string | null, published: readonly SectionValue[]): string | undefined {
  const values = published.filter((value) => value !== null);
  return name === null && published.length > 0 ? undefined : publishedTemplate(name ?? "", values);
}

export interface SourceTypeProps {
  hass: SelectorHass | null;
  t: Translate;
  text: SourceText;
  color: string;
  kinds: readonly ItemKinds[];
  /** From when to when the sensor has prices. */
  whole: Span | undefined;
  /** The template that says which prices are published, undefined when all are, or "" while some are not marked. */
  published: string | undefined;
  onChange: (published: string | undefined) => void;
}

/** A timeline of a source's prices, in which each kind is marked as published or estimated. */
export function SourceType(props: SourceTypeProps): JSX.Element {
  const { hass, t, text, color, kinds, whole, published, onChange } = props;
  const [opened] = useState(published);
  const [picked, setPicked] = useState(publishedKinds(opened)?.name);
  const [marks, setMarks] = useState<ReadonlyMap<SectionValue, Prices>>(new Map());
  const options = PRICES.map((value) => ({ value, label: t(`input.options.prices_${value}`) }));
  const choices = timelines(kinds, opened, whole);
  const shown = choices.find(({ name }) => name === picked) ?? choices[0];

  /** How a kind was marked before, if it was. */
  const before = (name: string | null, value: SectionValue): Prices | undefined => {
    if (opened === undefined) {
      return "published";
    }
    if (opened === ONLY_ESTIMATED) {
      return "estimated";
    }
    const marked = publishedKinds(opened);
    if (marked?.name !== name) {
      return undefined;
    }
    return marked.values.some((known) => known === value) ? "published" : "estimated";
  };
  const markOf = (value: SectionValue): Prices | undefined => marks.get(value) ?? before(shown.name, value);
  const change = ({ name, sections }: Timeline, changed: ReadonlyMap<SectionValue, Prices>): void => {
    setMarks(changed);
    const values = valuesOf(sections);
    const marked = values.map((value) => changed.get(value) ?? before(name, value));
    onChange(
      marked.includes(undefined)
        ? ""
        : templateFor(
            name,
            values.filter((_, index) => marked[index] === "published")
          )
    );
  };

  const kindNames = shown.name === null ? "" : text.list(valuesOf(shown.sections).map(String));
  const explanation =
    shown.name === null ? t("input.options.kinds_one") : t("input.options.kinds_named", { names: kindNames });
  const at = explanation.indexOf(kindNames);
  return (
    <div class="source-type">
      <div>{t("input.options.source_type")}</div>
      <div class="source-item">
        {explanation.slice(0, at)}
        <b>{kindNames}</b>
        {explanation.slice(at + kindNames.length)}
      </div>
      {choices.length > 1 && (
        <HaSelector
          hass={hass}
          selector={{ select: { mode: "dropdown", options: choices.map(({ name }) => name) } }}
          label={t("input.options.kinds_by")}
          required
          value={shown.name}
          onChange={(value) => {
            const next = choices.find(({ name }) => name === value);
            if (next !== undefined && next !== shown) {
              setPicked(String(value));
              change(next, new Map());
            }
          }}
        />
      )}
      <div class="timeline" style={{ "--source-color": color }}>
        {shown.sections.map(({ value, start, end }, index) => (
          <div
            key={index}
            class="timeline-section"
            // As long as it lasts, though never too narrow to choose in
            style={{ flexGrow: start === undefined || end === undefined ? 1 : end - start }}
          >
            <div class={`timeline-kind ${markOf(value) ?? "unmarked"}`}>
              <div class="timeline-name">{value === null ? t("input.options.kinds_all") : String(value)}</div>
              <HaSelector
                hass={hass}
                selector={{ select: { mode: "dropdown", options } }}
                label={t("input.options.mark_as")}
                required
                value={markOf(value)}
                onChange={(mark) => {
                  const prices = PRICES.find((name) => name === mark);
                  if (prices !== undefined) {
                    change(shown, new Map([...marks, [value, prices]]));
                  }
                }}
              />
            </div>
            <div class="timeline-times">
              <span>{start !== undefined && text.moment(start)}</span>
              {end !== undefined && shown.sections[index + 1]?.start !== end && <span>{text.moment(end)}</span>}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
