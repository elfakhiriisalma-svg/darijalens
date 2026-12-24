import type { AnalyzeResponse, ClassifierResponse, HistoryEntry, Outcome, TargetCode } from "../types";

export const SCRIPT_LABELS: Record<AnalyzeResponse["script"], string> = {
  arabic: "Arabe",
  latin: "Latin (arabizi)",
  mixed: "Mixte",
  unknown: "Inconnue",
};

export const TARGETS: { code: TargetCode; label: string; hint: string; rtl: boolean }[] = [
  { code: "fr", label: "Français", hint: "Traduction", rtl: false },
  { code: "en", label: "Anglais", hint: "Traduction", rtl: false },
  { code: "ar", label: "Darija en lettres arabes", hint: "Même phrase, autre alphabet", rtl: true },
  { code: "msa", label: "Arabe standard", hint: "Traduction", rtl: true },
];

export const percent = (value: number): string => `${Math.round(value * 100)} %`;

export interface Verdict {
  title: string;
  detail: string;
  tone: "positive" | "negative" | "uncertain";
  /** Modèle qui a répondu (DarijaBERT ou modèle simple), quand l'API le dit. */
  model?: string;
}

/**
 * Un texte offensant ne peut pas être « positif » : si le modèle de langage offensant le signale et
 * que le sentiment n'est pas négatif, on le passe en négatif (le score est borné par 1 - score offensant).
 */
export function reconcileSentiment(
  sentiment: Outcome<ClassifierResponse>,
  offensive: Outcome<ClassifierResponse>,
): Outcome<ClassifierResponse> {
  if (!sentiment.ok || !offensive.ok) return sentiment;
  if (offensive.data.name !== "offensive" || sentiment.data.name === "negative") return sentiment;
  return {
    ok: true,
    data: {
      ...sentiment.data,
      label: 0,
      name: "negative",
      score: Math.min(sentiment.data.score, 1 - offensive.data.score),
      adjusted: true,
    },
  };
}

/** Phrase de résultat du sentiment. `score` est la probabilité d'être positif. */
export function sentimentVerdict(result: ClassifierResponse): Verdict {
  const { name, score, model, adjusted } = result;
  if (adjusted) {
    return {
      title: "Négatif",
      detail: "Le texte est offensant : il est donc jugé négatif.",
      tone: "negative",
      model,
    };
  }
  if (name === "uncertain") {
    return {
      title: "Incertain",
      detail: `Le modèle hésite : score de ${score.toFixed(2)} sur 1.`,
      tone: "uncertain",
      model,
    };
  }
  if (name === "positive") {
    return { title: "Positif", detail: `${percent(score)} de probabilité d'être positif.`, tone: "positive", model };
  }
  return { title: "Négatif", detail: `${percent(1 - score)} de probabilité d'être négatif.`, tone: "negative", model };
}

/** Phrase de résultat du langage offensant. `score` est la probabilité d'être offensant. */
export function offensiveVerdict(result: ClassifierResponse): Verdict {
  const { name, score, threshold, model } = result;
  // Le seuil de détection est plus bas que 50 % : on affiche le score et le seuil, pour qu'un
  // « Offensant à 45 % » ne paraisse pas contradictoire.
  const detail =
    threshold === undefined
      ? `${percent(score)} de probabilité d'être offensant.`
      : `Score de ${percent(score)} ; le texte est signalé à partir de ${percent(threshold)}.`;
  if (name === "offensive") {
    return { title: "Offensant", detail, tone: "negative", model };
  }
  return { title: "Non offensant", detail, tone: "positive", model };
}

/** Prépare la ligne d'historique d'une analyse, ou null si rien n'est à enregistrer. */
export function toHistoryEntry(
  text: string,
  analysis: Outcome<AnalyzeResponse>,
  sentiment: Outcome<ClassifierResponse>,
  offensive: Outcome<ClassifierResponse>,
): HistoryEntry | null {
  if (!analysis.ok || (!sentiment.ok && !offensive.ok)) return null;
  const sentimentName = sentiment.ok ? sentiment.data.name : null;
  const offensiveName = offensive.ok ? offensive.data.name : null;
  return {
    text,
    script: analysis.data.script,
    sentiment:
      sentimentName === "positive" || sentimentName === "negative" || sentimentName === "uncertain"
        ? sentimentName
        : null,
    sentiment_score: sentiment.ok ? sentiment.data.score : null,
    offensive: offensiveName === "offensive" || offensiveName === "non_offensive" ? offensiveName : null,
    offensive_score: offensive.ok ? offensive.data.score : null,
  };
}
