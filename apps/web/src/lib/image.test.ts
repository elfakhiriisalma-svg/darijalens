import { describe, expect, it } from "vitest";
import { squareCrop } from "./image";

describe("squareCrop", () => {
  it("garde le centre d'une image large", () => {
    expect(squareCrop(400, 200)).toEqual({ x: 100, y: 0, side: 200 });
  });

  it("garde le centre d'une image haute", () => {
    expect(squareCrop(200, 500)).toEqual({ x: 0, y: 150, side: 200 });
  });

  it("ne change pas une image carrée", () => {
    expect(squareCrop(300, 300)).toEqual({ x: 0, y: 0, side: 300 });
  });
});

import { initials } from "../components/Avatar";

describe("initials", () => {
  it("prend la première lettre du prénom et du nom", () => {
    expect(initials("salma", "Elfakhiri")).toBe("SE");
  });

  it("gère un compte sans nom", () => {
    expect(initials("", "")).toBe("?");
  });
});
