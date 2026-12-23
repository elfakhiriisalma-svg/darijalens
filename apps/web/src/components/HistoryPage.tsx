import { useCallback, useEffect, useState } from "react";
import { deleteHistoryItem, getHistory } from "../api";
import { SCRIPT_LABELS } from "../lib/format";
import type { HistoryItem, HistoryPage as Page, Outcome } from "../types";

const PAGE_SIZE = 15;
const SENTIMENT_NAMES: Record<string, string> = { positive: "Positif", negative: "Négatif", uncertain: "Incertain" };
const OFFENSIVE_NAMES: Record<string, string> = { offensive: "Offensant", non_offensive: "Non offensant" };

export function when(iso: string): string {
  return new Date(iso).toLocaleString("fr-FR", {
    day: "numeric",
    month: "long",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

interface EntryProps {
  item: HistoryItem;
  action?: React.ReactNode;
}

/** Une analyse : date, pastilles de résultat, texte complet. Réutilisée par la page Administration. */
export function Entry({ item, action }: EntryProps) {
  return (
    <li className={`entry${item.hidden ? " is-hidden" : ""}`}>
      <div className="entry-meta">
        <time dateTime={item.created_at}>{when(item.created_at)}</time>
        <span>{SCRIPT_LABELS[item.script as keyof typeof SCRIPT_LABELS] ?? item.script}</span>
        {item.sentiment && <span className={`pill pill-${item.sentiment}`}>{SENTIMENT_NAMES[item.sentiment]}</span>}
        {item.offensive && <span className={`pill pill-${item.offensive}`}>{OFFENSIVE_NAMES[item.offensive]}</span>}
        {item.hidden && <span className="pill pill-blocked">Bloqué par l'administrateur</span>}
        {action && <span className="entry-action">{action}</span>}
      </div>
      <p className="entry-text" dir="auto">
        {item.text}
      </p>
    </li>
  );
}

interface PagerProps {
  total: number;
  offset: number;
  onChange: (offset: number) => void;
}

export function Pager({ total, offset, onChange }: PagerProps) {
  if (total <= PAGE_SIZE) return null;
  const last = Math.min(offset + PAGE_SIZE, total);
  return (
    <div className="pager">
      <button type="button" className="button outline" disabled={offset === 0} onClick={() => onChange(offset - PAGE_SIZE)}>
        Précédents
      </button>
      <span>
        {offset + 1} à {last} sur {total}
      </span>
      <button type="button" className="button outline" disabled={last >= total} onClick={() => onChange(offset + PAGE_SIZE)}>
        Suivants
      </button>
    </div>
  );
}

export { PAGE_SIZE };

interface HistoryPageProps {
  onGoToAnalysis: () => void;
}

export function HistoryPage({ onGoToAnalysis }: HistoryPageProps) {
  const [query, setQuery] = useState("");
  const [search, setSearch] = useState("");
  const [offset, setOffset] = useState(0);
  const [page, setPage] = useState<Outcome<Page> | null>(null);

  // On attend une courte pause dans la frappe avant de chercher.
  useEffect(() => {
    const timer = window.setTimeout(() => {
      setSearch(query.trim());
      setOffset(0);
    }, 300);
    return () => window.clearTimeout(timer);
  }, [query]);

  const load = useCallback(async () => {
    setPage(await getHistory(PAGE_SIZE, offset, search));
  }, [offset, search]);

  useEffect(() => {
    void load();
  }, [load]);

  async function remove(id: number) {
    const outcome = await deleteHistoryItem(id);
    if (!outcome.ok) {
      setPage(outcome);
      return;
    }
    if (page?.ok && page.data.items.length === 1 && offset > 0) setOffset(offset - PAGE_SIZE);
    else await load();
  }

  return (
    <main className="dash">
      <h1>Historique</h1>
      <p className="dash-intro">Tous les textes que vous avez analysés, du plus récent au plus ancien.</p>

      <div className="history-tools">
        <label className="search">
          <span className="visually-hidden">Chercher dans vos textes</span>
          <input
            type="search"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Chercher un mot dans vos textes"
          />
        </label>
        {page?.ok && (
          <span className="history-count">
            {page.data.total} {page.data.total > 1 ? "textes" : "texte"}
            {search ? " trouvés" : ""}
          </span>
        )}
      </div>

      {page && !page.ok && (
        <p className="form-error" role="alert">
          {page.message}
        </p>
      )}

      {page?.ok && page.data.total === 0 && (
        <div className="dash-empty">
          <p>{search ? "Aucun texte ne contient ce mot." : "Vous n'avez encore rien analysé."}</p>
          {!search && (
            <button type="button" className="button secondary" onClick={onGoToAnalysis}>
              Analyser un texte
            </button>
          )}
        </div>
      )}

      {page?.ok && page.data.total > 0 && (
        <>
          <ul className="entries">
            {page.data.items.map((item) => (
              <Entry
                key={item.id}
                item={item}
                action={
                  <button type="button" className="link danger" onClick={() => void remove(item.id)}>
                    Supprimer
                  </button>
                }
              />
            ))}
          </ul>
          <Pager total={page.data.total} offset={offset} onChange={setOffset} />
        </>
      )}
    </main>
  );
}
