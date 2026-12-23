import { describe, expect, it } from "vitest";
import { sharePercent, userStatus } from "./admin";

describe("userStatus", () => {
  it("shows an administrator as such, whatever the flags", () => {
    expect(userStatus({ role: "admin", is_blocked: false, flagged: true })).toBe("admin");
  });

  it("puts blocking before the alert", () => {
    expect(userStatus({ role: "user", is_blocked: true, flagged: true })).toBe("blocked");
  });

  it("flags a user above the threshold, otherwise calls them active", () => {
    expect(userStatus({ role: "user", is_blocked: false, flagged: true })).toBe("flagged");
    expect(userStatus({ role: "user", is_blocked: false, flagged: false })).toBe("active");
  });
});

describe("sharePercent", () => {
  it("rounds a share to a whole percent", () => {
    expect(sharePercent(0.5)).toBe("50 %");
    expect(sharePercent(0.333)).toBe("33 %");
    expect(sharePercent(0)).toBe("0 %");
  });
});
