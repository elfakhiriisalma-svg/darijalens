import { describe, expect, it } from "vitest";
import { isMixed, splitSegments } from "./segments";

describe("splitSegments", () => {
  it("coupe sur les virgules et sur « walakin »", () => {
    expect(splitSegments("hadchi zwin bzaf, walakin ma3ndich flus")).toEqual([
      "hadchi zwin bzaf",
      "ma3ndich flus",
    ]);
  });

  it("ne coupe pas un texte d'une seule partie", () => {
    expect(splitSegments("hadchi zwin bzaf")).toEqual([]);
  });

  it("rattache une partie d'un seul mot à sa voisine", () => {
    expect(splitSegments("hadchi zwin bzaf, tfoo")).toEqual([]);
    expect(
      splitSegments("hadchi zwin bzaf, tfoo. ma3ndich flus kamlin"),
    ).toEqual(["hadchi zwin bzaf tfoo", "ma3ndich flus kamlin"]);
  });

  it("garde au plus 6 parties", () => {
    const text = Array.from(
      { length: 10 },
      (_, i) => `phrase numero ${i}`,
    ).join(". ");
    expect(splitSegments(text).length).toBe(6);
  });
});

describe("isMixed", () => {
  it("est vrai avec une partie positive et une négative", () => {
    expect(
      isMixed([
        { text: "a b", name: "positive" },
        { text: "c d", name: "negative" },
      ]),
    ).toBe(true);
  });

  it("est faux sans contraste", () => {
    expect(
      isMixed([
        { text: "a b", name: "positive" },
        { text: "c d", name: "uncertain" },
      ]),
    ).toBe(false);
  });
});
