import type { JSX } from "preact";
import { useRef, useState } from "preact/hooks";

import { colorAt } from "./AttributeSources";
import { HaSelector } from "./ha-elements";
import type { FieldContext } from "./selector-element";
import { SourceText } from "./source-text";
import type { HorizonInput, HorizonInputOption, HorizonSelectorConfig, HorizonValue, Translate } from "./types";

/** The choices beside the presets: the end of the checked inputs, or a sensor that lists the times. */
const FOLLOW = "follow";
const SENSOR = "sensor";

const SECONDS_PER_HOUR = 3600;
const HOURS_PER_DAY = 24;
const SECONDS_PER_DAY = HOURS_PER_DAY * SECONDS_PER_HOUR;
/** The longest plan to start with. */
const LONGEST_DAYS = 7;

/** The kinds of input without an end as configured, rather than without data for now. */
const ENDLESS = new Set(["fixed", "current", "calendar", "empty"]);

const WIDTH = 100;
const HEIGHT = 28;
const PAD = 2;
/** How many days there is room for below the graphs, and how far apart they are at least. */
const MOST_DAYS = 5;
const DAYS_APART = 2;
/** How far to the right a day still has room for its label. */
const LAST_DAY_AT = 94;

/** A horizon that follows the inputs, as HAEO stores it: without `longest`, it has no limit. */
function followValue(
  config: HorizonSelectorConfig,
  follows: HorizonInput[],
  longest: number | undefined
): HorizonValue {
  const value = { type: "preset" as const, value: config.following_preset, follows };
  return longest === undefined ? value : { ...value, longest_days: longest };
}

function sameInput(one: HorizonInput, other: HorizonInput): boolean {
  return one.subentry === other.subentry && one.section === other.section && one.field === other.field;
}

/**
 * When a plan following the inputs ends, the one that ends it if any does before the longest plan, and if none can.
 *
 * The plan has no end when there is no limit and nothing to follow, not even something without data for now.
 */
export function planEnd(
  config: HorizonSelectorConfig,
  follows: HorizonInput[],
  longest: number | undefined
): { end: number | undefined; first: HorizonInputOption | undefined; endless: boolean } {
  const followed = config.inputs.filter((option) => follows.some((input) => sameInput(input, option.input)));
  const first = followed
    .filter((option) => option.end !== undefined)
    .sort((one, other) => (one.end ?? 0) - (other.end ?? 0))[0];
  if (first?.end === undefined) {
    const waiting = followed.some((option) => !ENDLESS.has(option.kind));
    const length = longest ?? (waiting ? config.following_days : undefined);
    const end = length === undefined ? undefined : config.now + length * SECONDS_PER_DAY;
    return { end, first: undefined, endless: true };
  }
  const limit = config.now + (longest ?? Infinity) * SECONDS_PER_DAY;
  return first.end < limit
    ? { end: first.end, first, endless: false }
    : { end: limit, first: undefined, endless: false };
}

/** A length of time in days and whole hours, such as 1 day 4 hours. */
function lengthText(seconds: number, t: Translate): string {
  const total = Math.max(1, Math.round(seconds / SECONDS_PER_HOUR));
  const days = Math.floor(total / HOURS_PER_DAY);
  const hours = total % HOURS_PER_DAY;
  const texts = [];
  if (days > 0) {
    texts.push(
      days === 1 ? t("horizon.options.length_day") : t("horizon.options.length_days", { count: String(days) })
    );
  }
  if (hours > 0) {
    texts.push(
      hours === 1 ? t("horizon.options.length_hour") : t("horizon.options.length_hours", { count: String(hours) })
    );
  }
  return texts.join(" ");
}

/** Evenly spaced values as the points of a line from the left of the graph to `right`, up to `to` and from there. */
export function splitLine(values: number[], right: number, to: number): { before: string; after: string } {
  const low = Math.min(0, ...values);
  const high = Math.max(0, ...values);
  const y = (value: number): number => PAD + (1 - (value - low) / Math.max(high - low, 1e-9)) * (HEIGHT - 2 * PAD);
  const points = values.map((value, index): [number, number] => [(index / (values.length - 1)) * right, y(value)]);
  const cut = Math.min(to, right);
  const next = points.findIndex(([x]) => x >= cut);
  const [endX, endY] = points[next] ?? [right, y(0)];
  const [startX, startY] = points[Math.max(next - 1, 0)] ?? [endX, endY];
  const share = endX === startX ? 0 : (cut - startX) / (endX - startX);
  const meeting: [number, number] = [cut, startY + share * (endY - startY)];
  const text = (line: [number, number][]): string => line.map(([x, y]) => `${x.toFixed(2)},${y.toFixed(1)}`).join(" ");
  return {
    before: text([...points.filter(([x]) => x < cut), meeting]),
    after: cut < right ? text([meeting, ...points.filter(([x]) => x > cut)]) : "",
  };
}

/** The local midnights to name below graphs that run from `start` to `end`. */
function midnightsToName(start: number, end: number, zone: string | undefined): number[] {
  const hourAt = new Intl.DateTimeFormat("en-GB", { hour: "2-digit", hourCycle: "h23", timeZone: zone });
  const midnights: number[] = [];
  for (let time = Math.ceil(start / 3600) * 3600; time < end; time += 3600) {
    if (Number(hourAt.format(time * 1000)) === 0) {
      midnights.push(time);
    }
  }
  const apart = Math.max(DAYS_APART, Math.ceil(midnights.length / MOST_DAYS));
  return midnights.filter((_, index) => index % apart === 0);
}

/** What the row of an input says about its end. */
function endText(option: HorizonInputOption, first: boolean, text: SourceText, t: Translate): string {
  if (option.kind === "ends" && option.end !== undefined) {
    const time = text.time(option.end);
    return first ? t("horizon.options.ends_first", { time }) : time;
  }
  if (option.end !== undefined) {
    return t("horizon.options.last_known", { time: text.time(option.end) });
  }
  return t(`horizon.options.no_end_${option.kind as "calendar" | "current" | "empty" | "fixed" | "unavailable"}`);
}

/** The inputs to follow, each with its graph, and one line through them where the plan ends. */
function FollowedInputs(
  props: FieldContext<HorizonSelectorConfig, HorizonValue> & {
    follows: HorizonInput[];
    longest: number | undefined;
    hasError: boolean;
    days: number;
    setDays: (days: number) => void;
  }
): JSX.Element {
  const { config, follows, longest, hasError, days, setDays, hass, disabled, t, onChange } = props;
  const text = new SourceText(t, hass, "");
  const [emptied, setEmptied] = useState(false);
  const { end, first, endless } = planEnd(config, follows, longest);
  // Every graph runs to the end of the longest, so what a limit leaves out shows too
  const right = Math.max(
    end ?? config.now + config.following_days * SECONDS_PER_DAY,
    ...config.inputs.map((option) => option.end ?? 0)
  );
  const at = (time: number): number =>
    Math.min(WIDTH, Math.max(0, ((time - config.now) / (right - config.now)) * WIDTH));
  const planAt = end === undefined ? WIDTH : at(end);
  const planLength = end === undefined ? t("horizon.options.length_none") : lengthText(end - config.now, t);
  const isFollowed = (option: HorizonInputOption): boolean => follows.some((input) => sameInput(input, option.input));
  const lost = config.inputs.filter((option) => isFollowed(option) && ENDLESS.has(option.kind));

  return (
    <div class="horizon">
      <div class="helper">{t("horizon.options.follow_help")}</div>
      <div class="horizon-longest">
        <input
          type="checkbox"
          aria-label={t("horizon.options.limit")}
          checked={longest !== undefined}
          disabled={disabled}
          onChange={(event) => {
            setEmptied(false);
            onChange(followValue(config, follows, event.currentTarget.checked ? days : undefined));
          }}
        />
        <HaSelector
          hass={hass}
          selector={{ number: { min: 1, step: 1, mode: "box", unit_of_measurement: t("horizon.options.days") } }}
          label={t("horizon.options.longest")}
          helper={
            longest === undefined
              ? t("horizon.options.no_limit")
              : emptied
                ? t("horizon.options.longest_empty", { days: lengthText(longest * SECONDS_PER_DAY, t) })
                : t("horizon.options.longest_help")
          }
          required={false}
          disabled={disabled || longest === undefined}
          value={emptied ? undefined : days}
          onChange={(entered) => {
            setEmptied(typeof entered !== "number");
            if (typeof entered === "number") {
              const whole = Math.max(1, Math.round(entered));
              setDays(whole);
              onChange(followValue(config, follows, whole));
            }
          }}
        />
        <div class="horizon-length" role="status">
          <span class="horizon-end">{t("horizon.options.plan_length")}</span>
          <span>{planLength}</span>
        </div>
      </div>
      {endless && !hasError && (
        <div class="helper horizon-endless">
          {end === undefined
            ? t("horizon.options.no_end_unlimited")
            : longest === undefined
              ? t("horizon.options.no_end_waiting", { days: planLength })
              : t("horizon.options.no_end_limited")}
        </div>
      )}
      {lost.length > 0 && (
        <div class="message warning" role="status">
          {t("horizon.options.not_followed", { inputs: text.list(lost.map((option) => option.label)) })}
        </div>
      )}
      <div class="horizon-rows">
        {config.inputs.map((option, index) => {
          const checked = isFollowed(option);
          const usable = option.end !== undefined;
          const color = checked ? { stroke: colorAt(index) } : {};
          const line =
            option.values === undefined || option.end === undefined
              ? undefined
              : splitLine(option.values, at(option.end), checked ? planAt : WIDTH);
          return (
            <label class={`horizon-row${usable ? "" : " unusable"}`} key={Object.values(option.input).join()}>
              <input
                type="checkbox"
                checked={checked}
                disabled={disabled || !usable}
                onChange={(event) => {
                  const others = follows.filter((input) => !sameInput(input, option.input));
                  const checkedNow = event.currentTarget.checked ? [...others, option.input] : others;
                  onChange(followValue(config, checkedNow, longest));
                }}
              />
              <span>
                <span class="horizon-name">{option.label}</span>
                <span class="horizon-end">{endText(option, option === first, text, t)}</span>
              </span>
              {line !== undefined && (
                <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} preserveAspectRatio="none" aria-hidden="true">
                  <polyline class={`series-line${checked ? "" : " horizon-off"}`} style={color} points={line.before} />
                  {line.after !== "" && (
                    <polyline class="series-line horizon-after" style={color} points={line.after} />
                  )}
                </svg>
              )}
            </label>
          );
        })}
        <div class="horizon-days" aria-hidden="true">
          {midnightsToName(config.now, right, text.timeZone)
            .filter((day) => at(day) <= LAST_DAY_AT)
            .map((day) => (
              <span key={day} style={{ left: `${at(day)}%` }}>
                {text.day(day)}
              </span>
            ))}
        </div>
        {end !== undefined && (
          <div class="horizon-overlay">
            <span class="horizon-line" style={{ left: `${planAt}%` }} />
            <span
              class="horizon-plan"
              style={planAt > WIDTH / 2 ? { right: `${WIDTH - planAt}%` } : { left: `${planAt}%` }}
            >
              {t("horizon.options.plan_ends", { time: text.time(end) })}
            </span>
          </div>
        )}
      </div>
    </div>
  );
}

/**
 * The planning horizon: a preset, the end of the hub's prices and solar, or a sensor that lists its times.
 *
 * One dropdown has every choice. The inputs to follow, or the sensor, are chosen below it.
 */
export function HorizonField(props: FieldContext<HorizonSelectorConfig, HorizonValue>): JSX.Element {
  const { config, value, hass, label, helper, required, disabled, t, onChange } = props;
  const follows = value?.type === "preset" ? value.follows : undefined;
  const choice = value?.type === "entity" ? SENSOR : follows !== undefined ? FOLLOW : (value?.value ?? "");
  // What was chosen under each option stays until the form closes, to come back to
  const chosenBefore = useRef(new Map<string, HorizonValue>());
  if (value) {
    chosenBefore.current.set(choice, value);
  }
  // So does the number of days while there is no limit
  const [days, setDays] = useState((value?.type === "preset" ? value.longest_days : undefined) ?? LONGEST_DAYS);

  // The error is about what was submitted, so it goes away with any other choice
  const error = JSON.stringify(value) === JSON.stringify(config.rejected?.value) ? config.rejected?.error : undefined;

  const choose = (chosen: unknown): void => {
    // Choosing the same again must not empty it
    if (typeof chosen !== "string" || chosen === "" || chosen === choice) {
      return;
    }
    const before = chosenBefore.current.get(chosen);
    if (before !== undefined) {
      onChange(before);
    } else if (chosen === FOLLOW) {
      onChange(followValue(config, [], LONGEST_DAYS));
    } else {
      onChange(chosen === SENSOR ? { type: "entity", value: [] } : { type: "preset", value: chosen });
    }
  };

  return (
    <div class={`field${disabled ? " disabled" : ""}`}>
      <HaSelector
        hass={hass}
        selector={{
          select: {
            mode: "dropdown",
            options: [
              ...config.presets,
              ...(config.inputs.length > 0 || follows !== undefined
                ? [{ value: FOLLOW, label: t("horizon.options.follow") }]
                : []),
              { value: SENSOR, label: t("horizon.options.sensor") },
            ],
          },
        }}
        label={label}
        helper={follows === undefined ? (helper ?? "") : ""}
        required={required}
        disabled={disabled}
        value={choice}
        onChange={choose}
      />
      {error !== undefined && (
        <div class="message error" role="alert">
          {error}
        </div>
      )}
      {follows !== undefined && (
        <FollowedInputs
          {...props}
          follows={follows}
          hasError={error !== undefined}
          days={days}
          setDays={setDays}
          longest={value?.type === "preset" ? value.longest_days : undefined}
        />
      )}
      {value?.type === "entity" && (
        <HaSelector
          hass={hass}
          selector={{ entity: { filter: [{ domain: "sensor" }] } }}
          label={t("horizon.options.sensor")}
          disabled={disabled}
          value={value.value[0] ?? ""}
          onChange={(entityId) =>
            onChange({ type: "entity", value: typeof entityId === "string" && entityId !== "" ? [entityId] : [] })
          }
        />
      )}
    </div>
  );
}
