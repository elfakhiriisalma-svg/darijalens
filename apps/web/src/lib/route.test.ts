import { describe, expect, it } from "vitest";
import { hashFor, viewFromHash } from "./route";

describe("routes", () => {
  it("falls back to the analysis page", () => {
    expect(viewFromHash("")).toBe("analysis");
    expect(viewFromHash("#")).toBe("analysis");
    expect(viewFromHash("#/nimporte-quoi")).toBe("analysis");
  });

  it("round-trips every page", () => {
    for (const view of [
      "analysis",
      "history",
      "dashboard",
      "admin",
      "profile",
      "help",
    ] as const) {
      expect(viewFromHash(hashFor(view))).toBe(view);
    }
  });
});
