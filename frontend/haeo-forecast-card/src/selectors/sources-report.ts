import { useEffect, useState } from "preact/hooks";

import type { InputPreviewConfig, SelectorHass, SourceAttributes } from "./types";

/** A stretch of time, in epoch seconds. */
export type Span = [start: number, end: number];

/** A time in epoch seconds, and the value then. */
export type Point = [time: number, value: number];

/** Why a sensor cannot be read, with what its text needs. */
export interface SourceError {
  key: string;
  placeholders: Record<string, string>;
}

/** Something that may not be what the user means, with what its text needs. */
export type SourceWarning =
  | { key: "adds_nothing" | "fill_without_end" | "never_meets" }
  | { key: "different_steps"; steps: [base: number, source: number] }
  | { key: "differs"; difference: number }
  | { key: "hole" | "overlap"; spans: Span[] }
  | { key: "no_end" | "past"; until: number };

/** What one sensor gives, and when the series uses it. */
export interface SourceReport {
  error?: SourceError;
  count: number;
  steps: { start: number; seconds: number }[];
  points: Point[];
  used: Span[];
  warnings: SourceWarning[];
}

/** A stretch of the series, and the sensor that gives it. */
export interface SeriesPiece {
  source: string;
  points: Point[];
}

/** What the integration's ``haeo/sources_preview`` command returns. */
export interface SourcesReport {
  sources: Record<string, SourceReport | undefined>;
  pieces: SeriesPiece[];
  warnings: SourceWarning[];
}

/** How each of a field's sensors is read, in the order they are applied. */
export type Sources = Record<string, SourceAttributes>;

/** What a field makes from its sensors. */
export interface SourcesConfig {
  entry_id: string;
  preview: InputPreviewConfig;
  /** The units a source's values can have, and the field's own. */
  units: string[];
  unit: string;
}

/** The latest report, and whether it is about the sources as they are now. */
export interface CurrentReport {
  report: SourcesReport | null;
  /** Why there is no report, or "". */
  error: string;
  current: boolean;
}

/** How long typing settles before the series is described again. */
const DEBOUNCE_MS = 300;

function errorText(error: unknown): string {
  return typeof error === "object" && error !== null && "message" in error ? String(error.message) : String(error);
}

/**
 * Describe the series the sources make, again whenever they or their sensors change.
 *
 * The previous report stays while the next is fetched, so nothing flickers while typing.
 */
export function useSourcesReport(hass: SelectorHass | null, config: SourcesConfig, sources: Sources): CurrentReport {
  const [answer, setAnswer] = useState<{ key: string; report: SourcesReport | null; error: string }>({
    key: "",
    report: null,
    error: "",
  });
  const callWS = hass?.callWS;
  const { entry_id: entryId, preview } = config;
  const ids = Object.keys(sources);
  const key = JSON.stringify([sources, ids.map((entityId) => hass?.states[entityId]?.last_updated)]);

  useEffect(() => {
    if (callWS === undefined || ids.length === 0) {
      return undefined;
    }
    let current = true;
    const settle = (report: SourcesReport | null, error: string): void => {
      if (current) {
        setAnswer({ key, report, error });
      }
    };
    const timer = setTimeout(() => {
      callWS<SourcesReport>({
        type: "haeo/sources_preview",
        output_type: preview.output_type,
        non_negative: preview.non_negative,
        entry_id: entryId,
        attributes: sources,
      }).then(
        (report) => settle(report, ""),
        (error: unknown) => settle(null, errorText(error))
      );
    }, DEBOUNCE_MS);
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [key, callWS, entryId, preview.output_type, preview.non_negative]);

  return { report: answer.report, error: answer.error, current: answer.key === key };
}
