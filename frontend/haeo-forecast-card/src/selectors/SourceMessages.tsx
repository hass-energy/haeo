import type { JSX } from "preact";

import type { SourceReport } from "./sources-report";
import type { SourceText } from "./source-text";
import type { SourceAttributes } from "./types";

/** What is wrong with a source, or may not be what the user means. */
export function SourceMessages({
  report,
  source,
  before,
  text,
}: {
  report: SourceReport | undefined;
  source: SourceAttributes;
  /** The sources its rule combines it with. */
  before: string[];
  text: SourceText;
}): JSX.Element | null {
  if (report === undefined) {
    return null;
  }
  if (report.error !== undefined) {
    return (
      <div class="message error" role="alert">
        {text.error(report.error, source)}
      </div>
    );
  }
  return (
    <>
      {report.warnings.map((warning) => (
        <div key={warning.key} class="message warning" role="status">
          {text.warning(warning, source.use_as, before)}
        </div>
      ))}
    </>
  );
}
