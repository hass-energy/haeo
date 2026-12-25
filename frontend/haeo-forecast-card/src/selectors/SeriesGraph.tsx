import type { JSX } from "preact";

import type { Point, SeriesPiece } from "./sources-report";
import type { SourceText } from "./source-text";

const WIDTH = 600;
const HEIGHT = 80;
const PAD = 4;
/** How many seconds may lie between two pieces before there is a hole between them. */
const SAME_TIME = 60;

/** A piece's points, up to where the piece after it starts when that takes over there, so the step between them shows. */
function joined({ points }: SeriesPiece, after: SeriesPiece | undefined): Point[] {
  const last = points.at(-1);
  const next = after?.points[0];
  return last !== undefined && next !== undefined && next[0] - last[0] < SAME_TIME ? [...points, next] : points;
}

/** Each piece's line, scaled to the plot, and the plot's range and zero line. */
export function graphGeometry(pieces: SeriesPiece[]): {
  lines: { source: string; published: boolean; points: string }[];
  zero: number;
  start: number;
  end: number;
  min: number;
  max: number;
} {
  const points = pieces.flatMap((piece) => piece.points);
  const times = points.map(([time]) => time);
  const values = points.map(([, value]) => value);
  const start = Math.min(...times);
  const end = Math.max(...times);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const low = Math.min(0, min);
  const high = Math.max(0, max);
  const x = (time: number): number => ((time - start) / Math.max(end - start, 1)) * WIDTH;
  const y = (value: number): number => PAD + (1 - (value - low) / Math.max(high - low, 1e-9)) * (HEIGHT - 2 * PAD);
  return {
    lines: pieces.map((piece, index) => ({
      source: piece.source,
      published: piece.published,
      points: joined(piece, pieces[index + 1])
        .map(([time, value]) => `${x(time).toFixed(1)},${y(value).toFixed(1)}`)
        .join(" "),
    })),
    zero: y(0),
    start,
    end,
    min,
    max,
  };
}

/** A series from its start to its end, each source in its own color and estimated values dashed. */
export function SeriesGraph({
  pieces,
  colors,
  text,
}: {
  pieces: SeriesPiece[];
  colors: Record<string, string>;
  text: SourceText;
}): JSX.Element | null {
  if (pieces.length === 0) {
    return null;
  }
  const { lines, zero, start, end, min, max } = graphGeometry(pieces);
  return (
    <div class="series-graph">
      <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} preserveAspectRatio="none" aria-hidden="true">
        <line class="plot-zero" x1={0} x2={WIDTH} y1={zero} y2={zero} />
        {lines.map((line, index) => (
          <polyline
            key={index}
            class={line.published ? "series-line" : "series-line estimated"}
            style={{ stroke: colors[line.source] }}
            points={line.points}
          />
        ))}
      </svg>
      <div class="series-axis">
        <span>{text.time(start)}</span>
        <span>{text.range(min, max)}</span>
        <span>{text.time(end)}</span>
      </div>
    </div>
  );
}
