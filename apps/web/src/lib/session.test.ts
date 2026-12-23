import { afterEach, describe, expect, it, vi } from "vitest";
import { clearSession, loadSession, saveSession } from "./session";

const session = {
  token: "abc",
  user: {
    id: 1,
    email: "salma@example.com",
    first_name: "Salma",
    last_name: "Elfakhiri",
    warned: false,
    role: "user" as const,
    created_at: "2026-12-23T10:00:00Z",
  },
};

function fakeStorage() {
  const data = new Map<string, string>();
  return {
    getItem: (key: string) => data.get(key) ?? null,
    setItem: (key: string, value: string) => void data.set(key, value),
    removeItem: (key: string) => void data.delete(key),
  };
}

afterEach(() => vi.unstubAllGlobals());

describe("session storage", () => {
  it("returns null when the browser has no storage (private window, tests)", () => {
    vi.stubGlobal("localStorage", undefined);
    expect(loadSession()).toBeNull();
    expect(() => saveSession(session)).not.toThrow();
    expect(() => clearSession()).not.toThrow();
  });

  it("saves, reloads and clears a session", () => {
    vi.stubGlobal("localStorage", fakeStorage());
    saveSession(session);
    expect(loadSession()).toEqual(session);
    clearSession();
    expect(loadSession()).toBeNull();
  });

  it("ignores corrupted content", () => {
    const storage = fakeStorage();
    storage.setItem("darijalens.session", "{pas du json");
    vi.stubGlobal("localStorage", storage);
    expect(loadSession()).toBeNull();
    storage.setItem("darijalens.session", JSON.stringify({ token: 5 }));
    expect(loadSession()).toBeNull();
  });
});
