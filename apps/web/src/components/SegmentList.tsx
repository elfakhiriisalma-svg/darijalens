import type { SegmentResult } from "../lib/segments";

const LABELS: Record<string, string> = {
  positive: "Positif",
  negative: "Négatif",
  uncertain: "Doute",
};

/** Détail du sentiment, partie par partie, pour les textes qui mélangent le bien et le mal. */
export function SegmentList({ segments }: { segments: SegmentResult[] }) {
  return (
    <div className="segments">
      <p className="segments-title">Détail par partie</p>
      <ul>
        {segments.map((segment) => (
          <li key={segment.text}>
            <span>{segment.text}</span>
            {segment.name ? (
              <strong className={`tone-${segment.name}`}>
                {LABELS[segment.name] ?? segment.name}
              </strong>
            ) : (
              <em>non analysé</em>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}
