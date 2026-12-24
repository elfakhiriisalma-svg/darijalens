/** Découpe un texte en parties (phrases, virgules, « mais »…) pour juger chaque partie à part. */

const MAX_SEGMENTS = 6;
const MIN_WORDS = 2;
const SPLITTER =
  /[.!?؟;,،\n]+|(?:^|\s)(?:mais|walakin|walakinn|walaken|lakin|wlakin|ولكن|لكن)(?=\s|$)/giu;

function wordCount(part: string): number {
  return part.split(/\s+/).filter(Boolean).length;
}

/** Retourne les parties du texte, ou [] s'il n'y en a qu'une (rien à détailler). */
export function splitSegments(text: string): string[] {
  const parts = text
    .split(SPLITTER)
    .map((part) => part.trim())
    .filter(Boolean);
  const merged: string[] = [];
  for (const part of parts) {
    const previous = merged.length - 1;
    if (wordCount(part) < MIN_WORDS && previous >= 0) {
      merged[previous] = `${merged[previous]} ${part}`;
    } else if (
      merged.length > 0 &&
      merged[previous] !== undefined &&
      wordCount(merged[previous]) < MIN_WORDS
    ) {
      merged[previous] = `${merged[previous]} ${part}`;
    } else {
      merged.push(part);
    }
  }
  while (merged.length > MAX_SEGMENTS) {
    const last = merged.pop() as string;
    merged[merged.length - 1] = `${merged[merged.length - 1]} ${last}`;
  }
  return merged.length >= 2 ? merged : [];
}

export interface SegmentResult {
  text: string;
  /** « positive », « negative » ou « uncertain » ; null si l'analyse de cette partie a échoué. */
  name: string | null;
}

/** Vrai si au moins une partie est positive et une autre négative. */
export function isMixed(segments: SegmentResult[]): boolean {
  const names = new Set(segments.map((segment) => segment.name));
  return names.has("positive") && names.has("negative");
}
