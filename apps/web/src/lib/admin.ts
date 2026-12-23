import type { AdminUser } from "../types";

export type UserStatus = "admin" | "blocked" | "flagged" | "active";

export const STATUS_LABELS: Record<UserStatus, string> = {
  admin: "Administrateur",
  blocked: "Bloqué",
  flagged: "À surveiller",
  active: "Actif",
};

/** L'état d'un compte tel que l'administrateur le lit : le blocage prime sur l'alerte. */
export function userStatus(user: Pick<AdminUser, "role" | "is_blocked" | "flagged">): UserStatus {
  if (user.role === "admin") return "admin";
  if (user.is_blocked) return "blocked";
  return user.flagged ? "flagged" : "active";
}

/** « 50 % » à partir d'une part entre 0 et 1. */
export function sharePercent(share: number): string {
  return `${Math.round(share * 100)} %`;
}
