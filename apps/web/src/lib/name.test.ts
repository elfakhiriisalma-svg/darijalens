import { describe, expect, it } from "vitest";
import { displayName } from "./name";

describe("displayName", () => {
  it("joint le prénom et le nom", () => {
    expect(displayName({ first_name: "Salma", last_name: "Elfakhiri", email: "s@x.ma" })).toBe("Salma Elfakhiri");
  });
  it("retombe sur l'e-mail sans nom", () => {
    expect(displayName({ first_name: " ", last_name: "", email: "s@x.ma" })).toBe("s@x.ma");
  });
});
