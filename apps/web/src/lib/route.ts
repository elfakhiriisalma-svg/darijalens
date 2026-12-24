import type { View } from "../components/Brand";

const HASHES: Record<View, string> = {
  analysis: "#/",
  history: "#/history",
  dashboard: "#/dashboard",
  admin: "#/admin",
  profile: "#/profile",
  help: "#/help",
};

/** La page demandée par l'adresse (la partie après #). Page d'analyse par défaut. */
export function viewFromHash(hash: string): View {
  const found = (Object.entries(HASHES) as [View, string][]).find(
    ([, value]) => value === hash,
  );
  return found ? found[0] : "analysis";
}

export function hashFor(view: View): string {
  return HASHES[view];
}
