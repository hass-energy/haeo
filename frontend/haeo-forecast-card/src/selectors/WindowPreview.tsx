import { useEffect, useRef, useState } from "preact/hooks";
import type { JSX } from "preact";

import { sectionData } from "./form-data";
import { shortNumber } from "./Readout";
import type { SelectorHass, Translate, WindowPreviewConfig } from "./types";

/** An event on the horizon with the value an input reads from it. */
export interface EventPreview {
  start: number;
  end: number;
  summary: string | null;
  /** The event's value in the field's unit, or null when it holds none the input can use. */
  value: number | null;
  /** The text the value was looked for in, or null when no field of the event holds a number. */
  text: string | null;
}

/** What the integration's `haeo/window_preview` command returns. */
export interface WindowPreviewResult {
  /** The horizon's first and last boundaries, in epoch seconds. */
  start: number;
  end: number;
  events: EventPreview[];
  /** How much the meters counted since the open window began, or null without meters. */
  done: number | null;
  /** The local midnights within the horizon. */
  days: number[];
}

export interface WindowPreviewProps {
  hass: SelectorHass | null;
  entryId: string;
  config: WindowPreviewConfig;
  entityIds: string[];
  /** Read the entities of the field counting what the open window has had. */
  readMeters: () => string[];
  t: Translate;
}

/** How long changes settle before the windows are fetched again. */
const DEBOUNCE_MS = 150;
const SECONDS_PER_HOUR = 3600;

/** Return the entities a section's meter field holds now, or none when it holds none or there is no form. */
export function meterEntities(host: Node | undefined, meterField: string | null): string[] {
  if (host === undefined || meterField === null) {
    return [];
  }
  const value = sectionData(host)?.[meterField];
  if (
    value === null ||
    typeof value !== "object" ||
    !("type" in value) ||
    value.type !== "entity" ||
    !("value" in value)
  ) {
    return [];
  }
  return Array.isArray(value.value) ? value.value.filter((entity): entity is string => typeof entity === "string") : [];
}

/** A percentage as a CSS length, rounded so float noise does not reach the style. */
function css(percent: number): string {
  return `${percent.toFixed(2)}%`;
}

/** Whether the window is open at the horizon's start. */
function isOpen(event: EventPreview, result: WindowPreviewResult): boolean {
  return event.start <= result.start && result.start < event.end;
}

/**
 * The window the meters count toward: the earliest open at the horizon's start.
 * Events open together chain into one window, which the meters count from its start.
 */
function countedWindow(result: WindowPreviewResult): EventPreview | undefined {
  return result.done === null ? undefined : result.events.find((event) => isOpen(event, result));
}

/** Return how to say when a window starts and ends, in Home Assistant's time zone, naming the end's day only when it differs. */
export function timeSpan(hass: SelectorHass | null): (start: number, end: number) => { start: string; end: string } {
  const timeZone = hass?.config?.time_zone;
  const withDay = new Intl.DateTimeFormat(hass?.language, {
    weekday: "short",
    hour: "numeric",
    minute: "2-digit",
    timeZone,
  });
  const clock = new Intl.DateTimeFormat(hass?.language, { hour: "numeric", minute: "2-digit", timeZone });
  const day = new Intl.DateTimeFormat("en-CA", { year: "numeric", month: "2-digit", day: "2-digit", timeZone });
  return (start, end) => {
    const [from, to] = [new Date(start * 1000), new Date(end * 1000)];
    return { start: withDay.format(from), end: (day.format(from) === day.format(to) ? clock : withDay).format(to) };
  };
}

/** Say what a window holds and when, for its bar's label. */
export function eventLabel(
  event: EventPreview,
  result: WindowPreviewResult,
  number: (value: number) => string,
  when: (start: number, end: number) => { start: string; end: string },
  t: Translate
): string {
  const span = when(event.start, event.end);
  if (event.value === null) {
    return event.text === null
      ? t("input.options.window_no_value", { summary: event.summary ?? "", ...span })
      : t("input.options.window_unreadable", { text: event.text, ...span });
  }
  if (result.done !== null && event === countedWindow(result)) {
    return t("input.options.window_done", { done: number(result.done), value: number(event.value), ...span });
  }
  return t("input.options.window", { value: number(event.value), ...span });
}

/**
 * The windows a calendar field's calendars hold over the hub's horizon, as its
 * inputs read them: a bar per event with the value read from it, the share of
 * the open window the meters have already counted, and the events no value
 * could be read from marked.
 */
export function WindowPreview({
  hass,
  entryId,
  config,
  entityIds,
  readMeters,
  t,
}: WindowPreviewProps): JSX.Element | null {
  const [result, setResult] = useState<WindowPreviewResult | null>(null);
  const read = useRef(readMeters);
  read.current = readMeters;
  const [meters, setMeters] = useState<string[]>(() => readMeters());
  const callWS = hass?.callWS;
  // A calendar's update can change its events, so the windows are fetched again; a meter's
  // update is not waited on, as reading its recorded totals again for every reading is costly
  const key = [
    ...entityIds.map((entityId) => `${entityId}@${hass?.states[entityId]?.last_updated ?? ""}`),
    ...meters,
  ].join(",");

  useEffect(() => {
    // The meter field is a sibling, which reports its changes with a composed value-changed event
    const update = (): void => {
      const next = read.current();
      setMeters((previous) => (previous.join(",") === next.join(",") ? previous : next));
    };
    document.addEventListener("value-changed", update);
    return () => document.removeEventListener("value-changed", update);
  }, []);

  useEffect(() => {
    if (callWS === undefined || entityIds.length === 0) {
      setResult(null);
      return undefined;
    }
    let current = true;
    const timer = setTimeout(() => {
      callWS<WindowPreviewResult>({
        type: "haeo/window_preview",
        entry_id: entryId,
        entity_ids: entityIds,
        output_type: config.output_type,
        meter_ids: meters,
      }).then(
        (answer) => {
          if (current) {
            setResult(answer);
          }
        },
        () => {
          if (current) {
            setResult(null);
          }
        }
      );
    }, DEBOUNCE_MS);
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [key, callWS, entryId, config.output_type]);

  if (result === null || result.end <= result.start) {
    return null;
  }
  const span = result.end - result.start;
  const percent = (time: number): number =>
    ((Math.min(Math.max(time, result.start), result.end) - result.start) / span) * 100;
  const number = (value: number): string => `${shortNumber(value, hass?.language)} ${config.unit}`.trim();
  const when = timeSpan(hass);
  const hours = String(Math.round(span / SECONDS_PER_HOUR));
  const counted = countedWindow(result);
  const label =
    result.events.length === 0 ? t("input.options.no_windows", { hours }) : t("input.options.windows", { hours });

  return (
    <div class="windows" role="list" aria-label={label}>
      {result.days.map((day) => (
        <span key={day} class="window-day" style={{ left: css(percent(day)) }} aria-hidden="true" />
      ))}
      {result.events.map((event) => {
        const left = percent(event.start);
        const done =
          event.value !== null && event.value > 0 && result.done !== null && event === counted
            ? Math.min(result.done / event.value, 1)
            : 0;
        return (
          <span
            key={`${event.start}-${event.end}-${event.summary ?? ""}`}
            role="listitem"
            class={`window${event.value === null ? " problem" : ""}${isOpen(event, result) ? " open" : ""}`}
            style={{ left: css(left), width: css(percent(event.end) - left) }}
            aria-label={eventLabel(event, result, number, when, t)}
          >
            {done > 0 && <span class="window-done" style={{ width: css(done * 100) }} aria-hidden="true" />}
            <span class="window-value" aria-hidden="true">
              {event.value === null ? "?" : number(event.value)}
            </span>
          </span>
        );
      })}
    </div>
  );
}
