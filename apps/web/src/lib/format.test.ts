import { describe, expect, it } from "vitest";
import type { ClassifierResponse, Outcome } from "../types";
import { reconcileSentiment, sentimentVerdict } from "./format";

function result(name: string, score: number): Outcome<ClassifierResponse> {
  return { ok: true, data: { label: 0, name, score, explanation: [] } };
}

describe("reconcileSentiment", () => {
  it("passe un texte offensant jugé positif en négatif", () => {
    const merged = reconcileSentiment(result("positive", 0.74), result("offensive", 1));
    expect(merged.ok && merged.data.name).toBe("negative");
    expect(merged.ok && merged.data.score).toBe(0);
    expect(merged.ok && sentimentVerdict(merged.data).title).toBe("Négatif");
  });

  it("garde le sentiment d'un texte non offensant", () => {
    const sentiment = result("positive", 0.74);
    expect(reconcileSentiment(sentiment, result("non_offensive", 0.01))).toBe(sentiment);
  });

  it("garde un sentiment déjà négatif", () => {
    const sentiment = result("negative", 0.1);
    expect(reconcileSentiment(sentiment, result("offensive", 0.9))).toBe(sentiment);
  });

  it("ne fait rien si un des deux modèles a échoué", () => {
    const sentiment = result("positive", 0.7);
    expect(reconcileSentiment(sentiment, { ok: false, message: "erreur" })).toBe(sentiment);
  });
});
