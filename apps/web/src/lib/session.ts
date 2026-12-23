import type { User } from "../types";

const KEY = "darijalens.session";

export interface StoredSession {
  token: string;
  user: User;
}

/** Relit la connexion gardée dans le navigateur (null si absente, ou si le navigateur la refuse). */
export function loadSession(): StoredSession | null {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Partial<StoredSession> | null;
    return typeof parsed?.token === "string" && parsed.user ? (parsed as StoredSession) : null;
  } catch {
    return null;
  }
}

export function saveSession(session: StoredSession): void {
  try {
    localStorage.setItem(KEY, JSON.stringify(session));
  } catch {
    /* navigation privée ou stockage bloqué : la connexion durera jusqu'à la fermeture de la page */
  }
}

export function clearSession(): void {
  try {
    localStorage.removeItem(KEY);
  } catch {
    /* rien à effacer */
  }
}
