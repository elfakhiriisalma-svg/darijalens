import { useCallback, useEffect, useState } from "react";
import {
  API_URL,
  addHistory,
  getMe,
  analyze,
  checkHealth,
  offensive,
  sentiment,
  setSessionLostHandler,
  translate,
} from "./api";
import { AdminPage } from "./components/AdminPage";
import { AuthPage } from "./components/AuthPage";
import { TopBar, type View } from "./components/Brand";
import { Dashboard } from "./components/Dashboard";
import { HelpPage } from "./components/HelpPage";
import { HistoryPage } from "./components/HistoryPage";
import { ProfilePage } from "./components/ProfilePage";
import { ReadingPane, type Lens } from "./components/ReadingPane";
import { ResultSection } from "./components/ResultSection";
import { SegmentList } from "./components/SegmentList";
import { Spectrum } from "./components/Spectrum";
import { TranslationPanel } from "./components/TranslationPanel";
import {
  offensiveVerdict,
  reconcileSentiment,
  sentimentVerdict,
  toHistoryEntry,
} from "./lib/format";
import { displayName } from "./lib/name";
import { hashFor, viewFromHash } from "./lib/route";
import { isMixed, splitSegments, type SegmentResult } from "./lib/segments";
import {
  clearSession,
  loadSession,
  saveSession,
  type StoredSession,
} from "./lib/session";
import { SAMPLES } from "./samples";
import type {
  AnalyzeResponse,
  ClassifierResponse,
  Outcome,
  TargetCode,
  TranslateResponse,
  User,
} from "./types";

const MAX_LENGTH = 5000;

interface Analysis {
  text: string;
  analysis: Outcome<AnalyzeResponse>;
  sentiment: Outcome<ClassifierResponse>;
  offensive: Outcome<ClassifierResponse>;
  /** Sentiment de chaque partie du texte (vide si le texte n'a qu'une partie). */
  segments: SegmentResult[];
}

type ApiStatus = "checking" | "up" | "down";

interface AnalysisViewProps {
  session: StoredSession;
  onNavigate: (view: View) => void;
  onLogout: () => void;
  /** Appelée après chaque texte enregistré : met à jour l'avertissement éventuel. */
  onSaved: () => void;
}

function AnalysisView({
  session,
  onNavigate,
  onLogout,
  onSaved,
}: AnalysisViewProps) {
  const [text, setText] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<Analysis | null>(null);
  const [lens, setLens] = useState<Lens>("sentiment");
  const [targets, setTargets] = useState<TargetCode[]>(["fr", "en"]);
  const [translating, setTranslating] = useState(false);
  const [translation, setTranslation] =
    useState<Outcome<TranslateResponse> | null>(null);
  const [apiStatus, setApiStatus] = useState<ApiStatus>("checking");
  useEffect(() => {
    checkHealth().then((outcome) => setApiStatus(outcome.ok ? "up" : "down"));
  }, []);

  const trimmed = text.trim();

  async function runAnalysis() {
    if (!trimmed || loading) return;
    setLoading(true);
    const [analysisOutcome, rawSentimentOutcome, offensiveOutcome] =
      await Promise.all([
        analyze(trimmed),
        sentiment(trimmed),
        offensive(trimmed),
      ]);
    const sentimentOutcome = reconcileSentiment(
      rawSentimentOutcome,
      offensiveOutcome,
    );
    const parts = splitSegments(trimmed);
    const segments: SegmentResult[] = await Promise.all(
      parts.map(async (part) => {
        const outcome = await sentiment(part);
        return { text: part, name: outcome.ok ? outcome.data.name : null };
      }),
    );
    setResult({
      text: trimmed,
      analysis: analysisOutcome,
      sentiment: sentimentOutcome,
      offensive: offensiveOutcome,
      segments,
    });
    setApiStatus(
      analysisOutcome.ok || sentimentOutcome.ok || offensiveOutcome.ok
        ? "up"
        : "down",
    );
    const entry = toHistoryEntry(
      trimmed,
      analysisOutcome,
      sentimentOutcome,
      offensiveOutcome,
    );
    // L'historique est un plus : une erreur ne bloque pas l'analyse.
    if (entry) void addHistory(entry).then(onSaved);
    setTranslation(null);
    setLoading(false);
  }

  async function runTranslation() {
    if (!trimmed || translating || targets.length === 0) return;
    setTranslating(true);
    setTranslation(await translate(trimmed, targets));
    setTranslating(false);
  }

  return (
    <div className="layout">
      <main className="lens-panel">
        <header>
          <TopBar
            placement="panel"
            view="analysis"
            onChange={onNavigate}
            role={session.user.role}
            name={displayName(session.user)}
            email={session.user.email}
            avatar={session.user.avatar}
            firstName={session.user.first_name}
            lastName={session.user.last_name}
            onProfile={() => onNavigate("profile")}
            onLogout={onLogout}
          />
        </header>

        <div className="input-block">
          <h1>Collez un texte en darija</h1>
          <p className="intro">
            En lettres arabes, en arabizi (3jebni) ou un mélange des deux.
          </p>

          <label htmlFor="text" className="visually-hidden">
            Texte à analyser
          </label>
          <textarea
            id="text"
            dir="auto"
            value={text}
            maxLength={MAX_LENGTH}
            placeholder="Écrivez ou collez votre texte ici"
            onChange={(event) => setText(event.target.value)}
            onKeyDown={(event) => {
              if ((event.ctrlKey || event.metaKey) && event.key === "Enter")
                void runAnalysis();
            }}
          />
          <div className="input-foot">
            <div className="samples">
              <span>Essayer avec</span>
              {SAMPLES.map((sample) => (
                <button
                  key={sample.text}
                  type="button"
                  className="chip-light"
                  onClick={() => setText(sample.text)}
                >
                  {sample.label}
                </button>
              ))}
            </div>
            <span className="count">
              {text.length} / {MAX_LENGTH}
            </span>
          </div>

          <div className="actions">
            <button
              type="button"
              className="button primary"
              onClick={() => void runAnalysis()}
              disabled={!trimmed || loading}
            >
              {loading ? "Analyse en cours…" : "Analyser"}
            </button>
            {text && (
              <button
                type="button"
                className="button ghost"
                onClick={() => {
                  setText("");
                  setResult(null);
                  setTranslation(null);
                }}
              >
                Effacer
              </button>
            )}
          </div>
        </div>

        {result && (
          <ReadingPane
            analysis={result.analysis}
            sentiment={result.sentiment}
            offensive={result.offensive}
            lens={lens}
            onLensChange={setLens}
          />
        )}
      </main>

      <aside className="results-panel">
        <div className={`api-status ${apiStatus}`} role="status">
          <span className="dot" />
          {apiStatus === "checking" && "Connexion à l'API…"}
          {apiStatus === "up" && "API connectée"}
          {apiStatus === "down" && `API injoignable (${API_URL})`}
        </div>

        {!result ? (
          <div className="empty">
            <h2>Les résultats s'affichent ici</h2>
            <p>
              Écrivez un texte à gauche, puis cliquez sur Analyser (ou
              Ctrl+Entrée). Vous verrez le sentiment, le langage offensant et
              les mots qui ont pesé dans la décision.
            </p>
            <p>La traduction se lance à part, car le modèle est plus lent.</p>
          </div>
        ) : (
          <>
            <ResultSection
              title="Sentiment"
              question="Le texte est-il positif ou négatif ?"
              outcome={result.sentiment}
              verdict={(data) =>
                isMixed(result.segments)
                  ? {
                      title: "Mitigé",
                      detail:
                        "Le texte contient des parties positives et des parties négatives.",
                      tone: "uncertain",
                      model: data.model,
                    }
                  : sentimentVerdict(data)
              }
            >
              {(data) => (
                <>
                  <Spectrum
                    score={data.score}
                    ariaLabel={`Score de sentiment : ${data.score.toFixed(2)} sur 1`}
                    zones={[
                      { from: 0, to: 0.4, tone: "negative" },
                      { from: 0.4, to: 0.6, tone: "uncertain" },
                      { from: 0.6, to: 1, tone: "positive" },
                    ]}
                    ticks={[
                      { at: 0, label: "Négatif" },
                      { at: 0.5, label: "Doute" },
                      { at: 1, label: "Positif" },
                    ]}
                  />
                  {result.segments.length > 0 && (
                    <SegmentList segments={result.segments} />
                  )}
                </>
              )}
            </ResultSection>

            <ResultSection
              title="Langage offensant"
              question="Le texte contient-il des insultes ou des propos agressifs ?"
              outcome={result.offensive}
              verdict={offensiveVerdict}
            >
              {(data) => (
                <Spectrum
                  score={data.score}
                  ariaLabel={`Score de langage offensant : ${data.score.toFixed(2)} sur 1`}
                  zones={[
                    { from: 0, to: data.threshold ?? 0.5, tone: "positive" },
                    { from: data.threshold ?? 0.5, to: 1, tone: "negative" },
                  ]}
                  ticks={[
                    { at: 0, label: "Non offensant" },
                    { at: 1, label: "Offensant" },
                  ]}
                />
              )}
            </ResultSection>

            <TranslationPanel
              selected={targets}
              onSelectedChange={setTargets}
              onTranslate={() => void runTranslation()}
              loading={translating}
              canTranslate={Boolean(trimmed)}
              outcome={translation}
            />

            <details className="limits">
              <summary>Limites connues</summary>
              <ul>
                <li>
                  Le sentiment ne distingue que positif et négatif ; la zone de
                  doute signale un texte ambigu.
                </li>
                <li>
                  Certaines négations sont mal comprises, surtout « ماشي » suivi
                  d'un adjectif.
                </li>
                <li>
                  Le texte en arabizi est transcrit par des règles : des erreurs
                  d'orthographe sont possibles.
                </li>
              </ul>
            </details>
          </>
        )}
      </aside>
    </div>
  );
}

const MESSAGES = {
  expired: "Votre session a expiré. Reconnectez-vous.",
  blocked: "Votre compte a été bloqué par l'administrateur.",
};

export function App() {
  const [session, setSession] = useState<StoredSession | null>(() =>
    loadSession(),
  );
  const [notice, setNotice] = useState<string | null>(null);
  const [view, setView] = useState<View>(() =>
    viewFromHash(window.location.hash),
  );

  useEffect(() => {
    const onHashChange = () => setView(viewFromHash(window.location.hash));
    window.addEventListener("hashchange", onHashChange);
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  const navigate = useCallback((next: View) => {
    window.location.hash = hashFor(next);
  }, []);

  const logout = useCallback((message: string | null = null) => {
    clearSession();
    setSession(null);
    setNotice(message);
    window.location.hash = hashFor("analysis");
  }, []);

  // L'API refuse le jeton (session expirée, compte bloqué) : retour à la page de connexion.
  useEffect(() => {
    setSessionLostHandler((why) => logout(MESSAGES[why]));
    return () => setSessionLostHandler(null);
  }, [logout]);

  // Relit le compte : met à jour l'avertissement. Si le compte vient d'être bloqué, l'appel
  // échoue en 403 et le gestionnaire ci-dessus renvoie à la page de connexion.
  const refreshMe = useCallback(async () => {
    const outcome = await getMe();
    if (!outcome.ok) return;
    setSession((current) => {
      if (!current || current.user.warned === outcome.data.warned)
        return current;
      const next = { ...current, user: outcome.data };
      saveSession(next);
      return next;
    });
  }, []);

  const updateUser = useCallback((user: User) => {
    setSession((current) => {
      if (!current) return current;
      const next = { ...current, user };
      saveSession(next);
      return next;
    });
  }, []);

  const signedIn = session !== null;
  useEffect(() => {
    if (!signedIn) return;
    void refreshMe();
    const timer = window.setInterval(() => void refreshMe(), 20_000);
    return () => window.clearInterval(timer);
  }, [signedIn, refreshMe]);

  if (!session) {
    return (
      <AuthPage
        notice={notice}
        onAuthenticated={(next) => {
          saveSession(next);
          setNotice(null);
          setSession(next);
        }}
      />
    );
  }

  // Seul un administrateur voit la page d'administration.
  const current: View =
    view === "admin" && session.user.role !== "admin" ? "analysis" : view;
  const topBar = (
    <TopBar
      placement="page"
      view={current}
      onChange={navigate}
      role={session.user.role}
      name={displayName(session.user)}
      email={session.user.email}
      avatar={session.user.avatar}
      firstName={session.user.first_name}
      lastName={session.user.last_name}
      onProfile={() => navigate("profile")}
      onLogout={() => logout()}
    />
  );

  return (
    <>
      {session.user.warned && (
        <div className="warning-banner" role="alert">
          <strong>
            Attention, {session.user.first_name || "votre compte"}.
          </strong>{" "}
          Une grande part de vos textes est jugée offensante. Si vous continuez,
          l'administrateur peut bloquer votre compte.
        </div>
      )}
      {/* L'analyse reste en mémoire quand on change de page : le texte et les résultats ne disparaissent pas. */}
      <div hidden={current !== "analysis"}>
        <AnalysisView
          session={session}
          onNavigate={navigate}
          onLogout={() => logout()}
          onSaved={() => void refreshMe()}
        />
      </div>
      {current === "history" && (
        <div className="dash-shell">
          <header className="dash-header">{topBar}</header>
          <HistoryPage onGoToAnalysis={() => navigate("analysis")} />
        </div>
      )}
      {current === "dashboard" && (
        <div className="dash-shell">
          <header className="dash-header">{topBar}</header>
          <Dashboard onGoToAnalysis={() => navigate("analysis")} />
        </div>
      )}
      {current === "profile" && (
        <div className="dash-shell">
          <header className="dash-header">{topBar}</header>
          <ProfilePage
            user={session.user}
            onUserChange={updateUser}
            onDeleted={() => logout("Votre compte a été supprimé.")}
          />
        </div>
      )}
      {current === "help" && (
        <div className="dash-shell">
          <header className="dash-header">{topBar}</header>
          <HelpPage />
        </div>
      )}
      {current === "admin" && (
        <div className="dash-shell">
          <header className="dash-header">{topBar}</header>
          <AdminPage />
        </div>
      )}
    </>
  );
}
