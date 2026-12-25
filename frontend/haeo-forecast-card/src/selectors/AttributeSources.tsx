import { mdiClose, mdiPencil, mdiPlus } from "@mdi/js";
import type { JSX } from "preact";
import { useState } from "preact/hooks";

import { useSourcesReport } from "./sources-report";
import type { Sources, SourcesConfig } from "./sources-report";
import { SourceText, appliedBefore } from "./source-text";
import { SeriesGraph } from "./SeriesGraph";
import { Icon } from "./icons";
import { SourceDialog, replaceSource } from "./SourceDialog";
import { SourceMessages } from "./SourceMessages";
import type { SelectorHass, Translate } from "./types";

/** The color of each source by its place in the list, starting over after the last. */
const COLORS = [
  "var(--blue-color, #2196f3)",
  "var(--orange-color, #ff9800)",
  "var(--green-color, #4caf50)",
  "var(--purple-color, #926bc7)",
  "var(--red-color, #f44336)",
];

export const colorAt = (index: number): string => COLORS[index % COLORS.length] ?? "";

export interface AttributeSourcesProps {
  config: SourcesConfig;
  hass: SelectorHass | null;
  disabled: boolean;
  t: Translate;
  sources: Sources;
  onChange: (sources: Sources) => void;
}

/** The sources left after removing one, the last of which is the base. */
export function removeSource(sources: Sources, entityId: string): Sources {
  const left = Object.entries(sources).filter(([id]) => id !== entityId);
  return Object.fromEntries(left.length === 1 ? left.map(([id, source]) => [id, { ...source, use_as: "base" }]) : left);
}

/**
 * A series made from the attributes of one or more sensors.
 *
 * Each source has a line saying what happens with it, and what may be wrong. Its
 * settings are in a dialog. The graph shows the one series they make.
 */
export function AttributeSources(props: AttributeSourcesProps): JSX.Element {
  const { config, hass, disabled, t, sources, onChange } = props;
  // The source whose dialog is open, null for a new one
  const [editing, setEditing] = useState<string | null | undefined>(undefined);
  const { report, error } = useSourcesReport(hass, config, sources);
  const text = new SourceText(t, hass, config.unit);
  const entries = Object.entries(sources);
  const bases = entries.filter(([, source]) => source.use_as === "base").length;
  const colors = Object.fromEntries(entries.map(([entityId], index) => [entityId, colorAt(index)]));

  const add = (
    <button
      type="button"
      class="pill"
      disabled={disabled}
      onClick={(event) => {
        // Not every browser focuses a button on a click, and the dialog gives the focus back to where it was
        event.currentTarget.focus();
        setEditing(null);
      }}
    >
      <Icon path={mdiPlus} />
      {t(entries.length === 0 ? "input.options.build_from_sensors" : "input.options.add_source")}
    </button>
  );
  return (
    <>
      {entries.length === 0 ? (
        add
      ) : (
        <div class="sources">
          {entries.map(([entityId, source]) => {
            const described = report?.sources[entityId];
            const before = appliedBefore(sources, entityId);
            const name = text.name(entityId);
            const published = new Set(described?.pieces.map((piece) => piece.published));
            return (
              <div class="source" key={entityId}>
                <div class="source-head">
                  <span class="source-color" style={{ background: colors[entityId] }} />
                  <div class="source-text">
                    <div class="source-name">{name}</div>
                    <div class="source-use">
                      <b>{t(`input.options.use_${source.use_as}`)}</b>
                      {published.has(false) &&
                        ` · ${t(`input.options.source_${published.has(true) ? "both" : "estimated"}`)}`}{" "}
                      · {text.use(source.use_as, described, before)}
                    </div>
                  </div>
                  <button
                    type="button"
                    class="path-control"
                    disabled={disabled}
                    aria-label={t("input.options.edit", { name })}
                    onClick={() => setEditing(entityId)}
                  >
                    <Icon path={mdiPencil} />
                  </button>
                  <button
                    type="button"
                    class="path-control"
                    disabled={disabled}
                    aria-label={t("input.options.remove", { name })}
                    onClick={() => onChange(removeSource(sources, entityId))}
                  >
                    <Icon path={mdiClose} />
                  </button>
                </div>
                <SourceMessages report={described} source={source} before={before} text={text} />
              </div>
            );
          })}
          {bases !== 1 && (
            <div class="message error" role="alert">
              {t(bases === 0 ? "input.options.error_no_base" : "input.options.error_many_bases")}
            </div>
          )}
          {error !== "" && (
            <div class="message error" role="alert">
              {t("input.options.error_preview", { error })}
            </div>
          )}
          {add}
          {report?.warnings.map((warning) => (
            <div key={warning.key} class="message warning" role="status">
              {text.warning(warning, "base", [])}
            </div>
          ))}
          <SeriesGraph pieces={report?.pieces ?? []} colors={colors} text={text} />
          {report?.published_until !== undefined && (
            <div class="source-use">
              {report.published_until === null
                ? t("input.options.published_never")
                : t(
                    `input.options.${report.pieces.some(({ published }) => !published) ? "published_until_estimated" : "published_until"}`,
                    { time: text.time(report.published_until) }
                  )}
            </div>
          )}
        </div>
      )}
      {editing !== undefined && (
        <SourceDialog
          config={config}
          hass={hass}
          t={t}
          text={text}
          sources={sources}
          editing={editing}
          color={editing === null ? colorAt(entries.length) : (colors[editing] ?? "")}
          onSave={(entityId, source) => {
            setEditing(undefined);
            onChange(replaceSource(sources, editing, entityId, source));
          }}
          onClose={() => setEditing(undefined)}
        />
      )}
    </>
  );
}
