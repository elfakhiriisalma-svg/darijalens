import { loadSession } from "./lib/session";
import type {
  AdminOverview,
  AdminUser,
  AdminUserDetail,
  AnalyzeResponse,
  ClassifierResponse,
  HistoryEntry,
  HistoryItem,
  HistoryPage,
  Outcome,
  StatsResponse,
  TargetCode,
  TokenResponse,
  TranslateResponse,
  User,
} from "./types";

export const API_URL: string = (import.meta.env.VITE_API_URL ?? "http://localhost:8000").replace(
  /\/$/,
  "",
);

const UNREACHABLE = `L'API ne répond pas (${API_URL}). Lancez-la avec uvicorn, puis réessayez.`;

/** Transforme une réponse d'erreur de l'API en phrase compréhensible. */
export function describeError(status: number, detail: unknown, about?: "auth"): string {
  if (status === 422) {
    return about === "auth"
      ? "Vérifiez l'adresse e-mail et le mot de passe (8 caractères au minimum)."
      : "Le texte est vide ou dépasse 5 000 caractères.";
  }
  if (typeof detail === "string" && detail) return detail;
  return `L'API a répondu par une erreur (code ${status}).`;
}

export type SessionLoss = "expired" | "blocked";
let onSessionLost: ((why: SessionLoss) => void) | null = null;

/** L'application dit ici quoi faire quand l'API refuse le jeton (session expirée ou compte bloqué). */
export function setSessionLostHandler(handler: ((why: SessionLoss) => void) | null): void {
  onSessionLost = handler;
}

async function call<T>(path: string, init?: RequestInit, about?: "auth"): Promise<Outcome<T>> {
  const token = about === "auth" ? null : (loadSession()?.token ?? null);
  const headers = new Headers(init?.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);

  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, { ...init, headers });
  } catch {
    return { ok: false, message: UNREACHABLE };
  }
  const body: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = (body as { detail?: unknown } | null)?.detail;
    if (token && response.status === 401) onSessionLost?.("expired");
    if (token && response.status === 403 && typeof detail === "string" && detail.includes("bloqué")) {
      onSessionLost?.("blocked");
    }
    return { ok: false, message: describeError(response.status, detail, about) };
  }
  return { ok: true, data: body as T };
}

function post<T>(path: string, payload: unknown, about?: "auth"): Promise<Outcome<T>> {
  return call<T>(
    path,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
    about,
  );
}

export const checkHealth = () => call<{ status: string }>("/health");

// Comptes
export const register = (firstName: string, lastName: string, email: string, password: string) =>
  post<TokenResponse>(
    "/auth/register",
    { first_name: firstName, last_name: lastName, email, password },
    "auth",
  );
export const login = (email: string, password: string) =>
  post<TokenResponse>("/auth/login", { email, password }, "auth");
export const getMe = () => call<User>("/auth/me");
export const updateProfile = (changes: {
  first_name?: string;
  last_name?: string;
  avatar?: string | null;
}) =>
  call<User>("/auth/me", {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(changes),
  });
export const changePassword = (currentPassword: string, newPassword: string) =>
  post<null>("/auth/password", { current_password: currentPassword, new_password: newPassword });
export const deleteAccount = (password: string) => post<null>("/auth/delete-account", { password });

// Analyse
export const analyze = (text: string) => post<AnalyzeResponse>("/analyze", { text });
export const sentiment = (text: string) => post<ClassifierResponse>("/sentiment", { text });
export const offensive = (text: string) => post<ClassifierResponse>("/offensive", { text });
export const translate = (text: string, targets: TargetCode[]) =>
  post<TranslateResponse>("/translate", { text, targets });

// Historique personnel
export const addHistory = (entry: HistoryEntry) => post<{ id: number }>("/history", entry);
export const getStats = () => call<StatsResponse>("/stats");
export const clearHistory = () => call<null>("/history", { method: "DELETE" });
export const getHistory = (limit: number, offset: number, q: string) =>
  call<HistoryPage>(`/history?limit=${limit}&offset=${offset}&q=${encodeURIComponent(q)}`);
export const deleteHistoryItem = (id: number) => call<null>(`/history/${id}`, { method: "DELETE" });

// Administration
export const getOverview = () => call<AdminOverview>("/admin/overview");
export const getAdminUsers = () => call<AdminUser[]>("/admin/users");
export const getAdminUser = (id: number, limit: number, offset: number) =>
  call<AdminUserDetail>(`/admin/users/${id}?limit=${limit}&offset=${offset}`);
export const blockUser = (id: number) => call<AdminUser>(`/admin/users/${id}/block`, { method: "POST" });
export const unblockUser = (id: number) => call<AdminUser>(`/admin/users/${id}/unblock`, { method: "POST" });
export const hideAnalysis = (id: number) =>
  call<HistoryItem>(`/admin/analyses/${id}/hide`, { method: "POST" });
export const unhideAnalysis = (id: number) =>
  call<HistoryItem>(`/admin/analyses/${id}/unhide`, { method: "POST" });
export const deleteAnalysis = (id: number) => call<null>(`/admin/analyses/${id}`, { method: "DELETE" });
