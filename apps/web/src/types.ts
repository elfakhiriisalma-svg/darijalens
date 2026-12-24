/** Formats renvoyés par l'API DarijaLens (voir apps/api/app/schemas.py). */

export interface ExplanationItem {
  feature: string;
  weight: number;
}

export interface AnalyzeResponse {
  script: "arabic" | "latin" | "mixed" | "unknown";
  arabic_letters: number;
  latin_letters: number;
  normalized_text: string;
  arabic_text: string;
}

export interface ClassifierResponse {
  label: number;
  name: string;
  score: number;
  /** Seuil de décision (langage offensant seulement) : « offensant » à partir de ce score. */
  threshold?: number;
  /** Modèle qui a répondu (DarijaBERT ou modèle simple). */
  model?: string;
  /** Vrai si le sentiment a été corrigé en « négatif » parce que le texte est offensant. */
  adjusted?: boolean;
  explanation: ExplanationItem[];
}

export type TargetCode = "fr" | "en" | "ar" | "msa";

export interface TranslateResponse {
  translations: Partial<Record<TargetCode, string>>;
  source_used: string;
  transliterated: boolean;
}

/** Résultat d'un appel : soit les données, soit un message d'erreur lisible. */
export type Outcome<T> = { ok: true; data: T } | { ok: false; message: string };

export interface HistoryEntry {
  text: string;
  script: AnalyzeResponse["script"];
  sentiment: "positive" | "negative" | "uncertain" | null;
  sentiment_score: number | null;
  offensive: "offensive" | "non_offensive" | null;
  offensive_score: number | null;
}

export interface RecentAnalysis {
  id: number;
  created_at: string;
  text: string;
  script: string;
  sentiment: string | null;
  offensive: string | null;
}

export interface StatsResponse {
  total: number;
  sentiment: Record<string, number>;
  offensive: Record<string, number>;
  scripts: Record<string, number>;
  daily: { date: string; count: number }[];
  recent: RecentAnalysis[];
}

export type Role = "user" | "admin";

export interface User {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  /** Vrai quand trop de textes du compte sont jugés offensants : avertissement avant blocage. */
  warned: boolean;
  role: Role;
  created_at: string;
  /** Photo de profil (adresse data:), ou rien. */
  avatar?: string | null;
}

export interface TokenResponse {
  access_token: string;
  token_type: "bearer";
  user: User;
}

/** Une analyse de l'historique, avec le texte complet. */
export interface HistoryItem {
  id: number;
  created_at: string;
  text: string;
  script: string;
  sentiment: string | null;
  sentiment_score: number | null;
  offensive: string | null;
  offensive_score: number | null;
  /** Vrai si l'administrateur a bloqué ce commentaire. */
  hidden: boolean;
}

export interface HistoryPage {
  total: number;
  items: HistoryItem[];
}

export interface AdminUser {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  role: Role;
  is_blocked: boolean;
  created_at: string;
  total: number;
  offensive: number;
  offensive_share: number;
  flagged: boolean;
}

export interface AdminOverview {
  users: number;
  blocked_users: number;
  flagged_users: number;
  analyses: number;
  offensive_analyses: number;
  hidden_analyses: number;
  flag_share: number;
  flag_min_texts: number;
}

export interface AdminUserDetail {
  user: AdminUser;
  analyses: HistoryPage;
}
