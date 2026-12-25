import { displayFormat, formatTime } from "../locale-format";
import type { SourceWarning, SourceError, SourceReport, Sources, Span } from "./sources-report";
import { shortNumber } from "./Readout";
import { describeEntity } from "./search";
import type { SelectorHass, SourceAttributes, SourceUse, Translate } from "./types";

const MINUTE = 60;
const HOUR = 3600;
const DAY = 24 * HOUR;

/** The most stretches of time, and changes of step, a text spells out. */
const MAX_SPELLED_OUT = 3;

/** Every way to use a source, in the order they are offered. */
export const USES: readonly SourceUse[] = ["base", "append", "fill_gaps", "average"];

/** The boxes a failing template can be in, besides End. */
const BOXES = ["source_time", "source_value", "source_type"] as const;

/** Writes what the integration reports about a field's sources in the user's words. */
export class SourceText {
  constructor(
    private readonly t: Translate,
    private readonly hass: SelectorHass | null,
    private readonly unit: string
  ) {}

  /** The name of a sensor, as Home Assistant shows it. */
  name(entityId: string): string {
    return describeEntity(this.hass, entityId).name;
  }

  /** The time zone times are shown in. */
  get timeZone(): string | undefined {
    return this.format().timeZone;
  }

  /** A date such as 24 Dec. */
  day(seconds: number): string {
    const format = this.format();
    return new Intl.DateTimeFormat(format.language || undefined, {
      day: "numeric",
      month: "short",
      timeZone: format.timeZone,
    }).format(seconds * 1000);
  }

  /** A date and time such as 24 Dec 00:00. */
  time(seconds: number): string {
    const format = this.format();
    const time = formatTime(seconds * 1000, format);
    // A 24-hour clock reads 00:00, as Home Assistant writes it
    return `${this.day(seconds)} ${format.hour12 === false ? time.padStart(5, "0") : time}`;
  }

  /** A date, with the time when it is not midnight. */
  moment(seconds: number): string {
    const midnight = formatTime(seconds * 1000, { ...this.format(), hour12: false });
    return /^0?0:00$/.test(midnight) ? this.day(seconds) : this.time(seconds);
  }

  /** A value with the field's unit. */
  value(value: number): string {
    return `${shortNumber(value, this.hass?.language)} ${this.unit}`.trim();
  }

  /** The lowest and highest value, such as 0.18 ~ 0.36 €/kWh. */
  range(min: number, max: number): string {
    return `${shortNumber(min, this.hass?.language)} ~ ${this.value(max)}`;
  }

  /** Stretches of time, such as from 24 Dec 00:00 to 30 Dec 00:00. */
  spans(spans: Span[]): string {
    const texts = spans
      .slice(0, MAX_SPELLED_OUT)
      .map(([start, end]) => this.t("input.options.span", { start: this.time(start), end: this.time(end) }));
    if (spans.length > MAX_SPELLED_OUT) {
      texts.push(this.t("input.options.spans_more", { count: String(spans.length - MAX_SPELLED_OUT) }));
    }
    return this.list(texts);
  }

  /** How often a value comes, such as every 15 minutes. */
  step(seconds: number): string {
    if (seconds === DAY) {
      return this.t("input.options.step_day");
    }
    if (seconds === HOUR) {
      return this.t("input.options.step_hour");
    }
    return seconds % HOUR === 0
      ? this.t("input.options.step_hours", { count: String(seconds / HOUR) })
      : this.t("input.options.step_minutes", { count: shortNumber(seconds / MINUTE, this.hass?.language) });
  }

  /** What HAEO reads from a source by itself. */
  reads(source: SourceReport): string {
    return this.t("input.options.reads", {
      count: String(source.count),
      steps: this.steps(source.steps.map(({ seconds }) => seconds)),
    });
  }

  /** What happens with a source: with the real names and times once they are known. */
  use(use: SourceUse, source: SourceReport | undefined, before: string[]): string {
    if (use === "base" || source === undefined || source.used.length === 0) {
      return this.t(`input.options.about_${use}`);
    }
    const base = this.names(before);
    return use === "average"
      ? this.t("input.options.used_average", { base })
      : this.t(`input.options.used_${use}`, { base, spans: this.spans(source.used) });
  }

  /** Why a source cannot be read, naming the box when a template is to blame. */
  error(error: SourceError, source: SourceAttributes): string {
    const { template, ...placeholders } = error.placeholders;
    const boxes = { source_time: source.time, source_value: source.value, source_type: source.published } as const;
    const box = BOXES.find((name) => template !== undefined && boxes[name] === template) ?? "source_end";
    // The integration's keys for these are the ones it raises, which its tests hold against the texts
    const translate = this.t as (key: string, values: Record<string, string>) => string;
    return translate(`input.options.error_${error.key}`, {
      ...placeholders,
      box: this.t(`input.options.${box}`),
    });
  }

  /** What may not be what the user means about a source, or about the whole series. */
  warning(warning: SourceWarning, use: SourceUse, before: string[]): string {
    const base = this.names(before);
    switch (warning.key) {
      case "adds_nothing":
        return this.t(`input.options.warning_adds_nothing_${use === "append" ? use : "fill_gaps"}`, { base });
      case "different_steps":
        return this.t(`input.options.warning_different_steps_${use === "base" ? "append" : use}`, {
          base,
          step: this.step(warning.steps[0]),
          other: this.step(warning.steps[1]),
        });
      case "differs":
        return this.t(`input.options.warning_differs_${warning.difference > 0 ? "higher" : "lower"}`, {
          base,
          difference: this.value(Math.abs(warning.difference)),
        });
      case "hole":
        return this.t("input.options.warning_hole", { spans: this.spans(warning.spans) });
      case "overlap":
        return this.t("input.options.warning_overlap", { base, spans: this.spans(warning.spans) });
      case "no_end":
      case "past":
        return this.t(`input.options.warning_${warning.key}`, { time: this.time(warning.until) });
      default:
        return this.t(`input.options.warning_${warning.key}`, { base });
    }
  }

  private names(entityIds: string[]): string {
    return this.list(entityIds.map((entityId) => this.name(entityId)));
  }

  private format(): ReturnType<typeof displayFormat> {
    return displayFormat(this.hass?.language ?? "", this.hass?.locale, this.hass?.config?.time_zone);
  }

  private steps(steps: number[]): string {
    const [first, ...rest] = steps.map((seconds) => this.step(seconds));
    if (rest.length >= MAX_SPELLED_OUT) {
      return this.t("input.options.steps_varied");
    }
    return rest.reduce((text, step) => this.t("input.options.steps_then", { steps: text, step }), first ?? "");
  }

  /** Texts as one enumeration, such as a, b and c. */
  list(texts: string[]): string {
    // In HAEO's own words, as its texts can be in another language than Home Assistant's
    const last = texts.at(-1) ?? "";
    return texts.length < 2 ? last : this.t("input.options.list_and", { items: texts.slice(0, -1).join(", "), last });
  }
}

/** The sources in the order they are applied: the base, then the others as listed. */
export function inOrder(sources: Sources): string[] {
  const ids = Object.keys(sources);
  const isBase = (entityId: string): boolean => sources[entityId]?.use_as === "base";
  return [...ids.filter(isBase), ...ids.filter((entityId) => !isBase(entityId))];
}

/** The sources applied before one, which its rule combines it with. */
export function appliedBefore(sources: Sources, entityId: string): string[] {
  const ordered = inOrder(sources);
  return ordered.slice(0, ordered.indexOf(entityId));
}
