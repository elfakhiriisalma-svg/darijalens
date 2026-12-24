import { useState, type FormEvent } from "react";
import { API_URL, login, register } from "../api";
import type { StoredSession } from "../lib/session";
import { Brand } from "./Brand";

type Mode = "login" | "register";

interface AuthPageProps {
  /** Phrase affichée en haut du formulaire (par exemple : session expirée). */
  notice: string | null;
  onAuthenticated: (session: StoredSession) => void;
}

export function AuthPage({ notice, onAuthenticated }: AuthPageProps) {
  const [mode, setMode] = useState<Mode>("login");
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [accepted, setAccepted] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const registering = mode === "register";
  const ready =
    email.trim() !== "" &&
    password.length >= 1 &&
    (!registering ||
      (accepted && firstName.trim() !== "" && lastName.trim() !== ""));

  function switchMode(next: Mode) {
    setMode(next);
    setError(null);
    setAccepted(false);
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!ready || busy) return;
    setBusy(true);
    setError(null);
    const outcome = registering
      ? await register(
          firstName.trim(),
          lastName.trim(),
          email.trim(),
          password,
        )
      : await login(email.trim(), password);
    setBusy(false);
    if (!outcome.ok) {
      setError(outcome.message);
      return;
    }
    onAuthenticated({
      token: outcome.data.access_token,
      user: outcome.data.user,
    });
  }

  return (
    <div className="auth">
      <aside className="auth-aside">
        <Brand />
        <div className="auth-pitch">
          <h1>Lisez la darija comme elle s'écrit</h1>
          <p>
            Sentiment, langage offensant et traduction, pour l'arabe, l'arabizi
            et les textes qui mélangent les deux.
          </p>
          <figure className="specimen">
            <p dir="auto" className="specimen-text">
              <mark
                className="word-good"
                style={{ ["--strength" as string]: 0.9 }}
              >
                3jbatni
              </mark>{" "}
              had tomobil, walakin{" "}
              <mark
                className="word-bad"
                style={{ ["--strength" as string]: 0.7 }}
              >
                ghalya
              </mark>{" "}
              bzaf
            </p>
            <figcaption>
              Les mots qui ont pesé dans la décision sont surlignés.
            </figcaption>
          </figure>
        </div>
        <p className="auth-credit">
          Projet de traitement automatique du langage.
        </p>
      </aside>

      <main className="auth-main">
        <form
          className="auth-form"
          onSubmit={(event) => void submit(event)}
          noValidate
        >
          <h2>{registering ? "Créer un compte" : "Connexion"}</h2>
          <p className="auth-sub">
            {registering
              ? "Un compte vous donne votre propre historique et votre tableau de bord."
              : "Retrouvez vos analyses, votre historique et votre tableau de bord."}
          </p>

          {notice && (
            <p className="form-notice" role="status">
              {notice}
            </p>
          )}

          {registering && (
            <div className="field-row">
              <label className="field">
                <span>Prénom</span>
                <input
                  type="text"
                  autoComplete="given-name"
                  value={firstName}
                  maxLength={60}
                  onChange={(event) => setFirstName(event.target.value)}
                />
              </label>
              <label className="field">
                <span>Nom</span>
                <input
                  type="text"
                  autoComplete="family-name"
                  value={lastName}
                  maxLength={60}
                  onChange={(event) => setLastName(event.target.value)}
                />
              </label>
            </div>
          )}

          <label className="field">
            <span>Adresse e-mail</span>
            <input
              type="email"
              autoComplete="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="vous@exemple.com"
            />
          </label>

          <label className="field">
            <span>Mot de passe</span>
            <input
              type="password"
              autoComplete={registering ? "new-password" : "current-password"}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
            {registering && <small>8 caractères au minimum.</small>}
          </label>

          {registering && (
            <label className="consent">
              <input
                type="checkbox"
                checked={accepted}
                onChange={(event) => setAccepted(event.target.checked)}
              />
              <span>
                Je comprends que mes textes sont conservés en entier et que
                l'administrateur peut les lire. Je n'y mets pas de données
                personnelles.
              </span>
            </label>
          )}

          {error && (
            <p className="form-error" role="alert">
              {error}
            </p>
          )}

          <button
            type="submit"
            className="button primary wide"
            disabled={!ready || busy}
          >
            {busy
              ? "Un instant…"
              : registering
                ? "Créer mon compte"
                : "Se connecter"}
          </button>

          <p className="auth-switch">
            {registering
              ? "Vous avez déjà un compte ?"
              : "Pas encore de compte ?"}{" "}
            <button
              type="button"
              className="link"
              onClick={() => switchMode(registering ? "login" : "register")}
            >
              {registering ? "Se connecter" : "Créer un compte"}
            </button>
          </p>
          <p className="auth-api">API : {API_URL}</p>
        </form>
      </main>
    </div>
  );
}
