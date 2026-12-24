import { useCallback, useEffect, useState } from "react";
import {
  blockUser,
  deleteAnalysis,
  getAdminUser,
  getAdminUsers,
  getOverview,
  hideAnalysis,
  unblockUser,
  unhideAnalysis,
} from "../api";
import { displayName } from "../lib/name";
import { STATUS_LABELS, sharePercent, userStatus } from "../lib/admin";
import type {
  AdminOverview,
  AdminUser,
  AdminUserDetail,
  HistoryItem,
  Outcome,
} from "../types";
import { Entry, PAGE_SIZE, Pager } from "./HistoryPage";

function ShareMeter({
  user,
  threshold,
}: {
  user: AdminUser;
  threshold: number;
}) {
  const width = `${Math.round(user.offensive_share * 100)}%`;
  return (
    <div
      className="share-meter"
      role="img"
      aria-label={`${sharePercent(user.offensive_share)} de textes offensants, seuil d'alerte à ${sharePercent(threshold)}`}
    >
      <span className={user.flagged ? "over" : ""} style={{ width }} />
      <i style={{ left: `${Math.round(threshold * 100)}%` }} />
    </div>
  );
}

function StatusPill({ user }: { user: AdminUser }) {
  const status = userStatus(user);
  return (
    <span className={`pill pill-status-${status}`}>
      {STATUS_LABELS[status]}
    </span>
  );
}

interface ConfirmProps {
  label: string;
  confirmLabel: string;
  danger?: boolean;
  onConfirm: () => void;
}

/** Bouton en deux temps : on clique, puis on confirme. Évite un blocage par accident. */
function ConfirmButton({
  label,
  confirmLabel,
  danger,
  onConfirm,
}: ConfirmProps) {
  const [asking, setAsking] = useState(false);
  if (!asking) {
    return (
      <button
        type="button"
        className={`link${danger ? " danger" : ""}`}
        onClick={() => setAsking(true)}
      >
        {label}
      </button>
    );
  }
  return (
    <span className="confirm">
      <button
        type="button"
        className={`link ${danger ? "danger" : ""} strong`}
        onClick={() => {
          setAsking(false);
          onConfirm();
        }}
      >
        {confirmLabel}
      </button>
      <button type="button" className="link" onClick={() => setAsking(false)}>
        Annuler
      </button>
    </span>
  );
}

interface DetailProps {
  userId: number;
  threshold: number;
  onChanged: () => void;
  onClose: () => void;
}

function UserDetail({ userId, threshold, onChanged, onClose }: DetailProps) {
  const [detail, setDetail] = useState<Outcome<AdminUserDetail> | null>(null);
  const [offset, setOffset] = useState(0);
  const [onlyOffensive, setOnlyOffensive] = useState(false);

  const load = useCallback(async () => {
    setDetail(await getAdminUser(userId, PAGE_SIZE, offset));
  }, [userId, offset]);

  useEffect(() => {
    setOffset(0);
  }, [userId]);

  useEffect(() => {
    void load();
  }, [load]);

  async function act(task: Promise<Outcome<unknown>>) {
    const outcome = await task;
    if (!outcome.ok) {
      setDetail(outcome);
      return;
    }
    await load();
    onChanged();
  }

  if (!detail) return <p className="dash-intro">Chargement…</p>;
  if (!detail.ok) {
    return (
      <p className="form-error" role="alert">
        {detail.message}
      </p>
    );
  }

  const { user, analyses } = detail.data;
  const items: HistoryItem[] = onlyOffensive
    ? analyses.items.filter((item) => item.offensive === "offensive")
    : analyses.items;
  const canBlock = user.role !== "admin";

  return (
    <section
      className="admin-detail"
      aria-label={`Textes de ${displayName(user)}`}
    >
      <div className="dash-head">
        <div>
          <h3>{displayName(user)}</h3>
          <p className="detail-email">{user.email}</p>
          <p className="detail-line">
            <StatusPill user={user} /> {user.total}{" "}
            {user.total > 1 ? "textes" : "texte"}, dont {user.offensive}{" "}
            offensant{user.offensive > 1 ? "s" : ""} (
            {sharePercent(user.offensive_share)})
          </p>
        </div>
        <div className="dash-actions">
          {canBlock &&
            (user.is_blocked ? (
              <ConfirmButton
                label="Débloquer le compte"
                confirmLabel="Oui, débloquer"
                onConfirm={() => void act(unblockUser(user.id))}
              />
            ) : user.flagged ? (
              <ConfirmButton
                label="Bloquer le compte"
                confirmLabel="Oui, bloquer"
                danger
                onConfirm={() => void act(blockUser(user.id))}
              />
            ) : (
              <span className="hint">
                Le blocage n'est possible qu'après le seuil d'alerte.
              </span>
            ))}
          <button type="button" className="link" onClick={onClose}>
            Fermer
          </button>
        </div>
      </div>

      {user.flagged && !user.is_blocked && (
        <p className="alert-line">
          Ce compte dépasse le seuil d'alerte ({sharePercent(threshold)} de
          textes offensants). Le modèle peut se tromper : lisez les textes avant
          de décider.
        </p>
      )}

      <label className="check-line">
        <input
          type="checkbox"
          checked={onlyOffensive}
          onChange={(event) => setOnlyOffensive(event.target.checked)}
        />
        Afficher seulement les textes jugés offensants sur cette page
      </label>

      {items.length === 0 ? (
        <p className="dash-intro">
          {analyses.total === 0
            ? "Ce compte n'a rien analysé."
            : "Aucun texte offensant sur cette page."}
        </p>
      ) : (
        <ul className="entries">
          {items.map((item) => (
            <Entry
              key={item.id}
              item={item}
              action={
                <span className="confirm">
                  {item.hidden ? (
                    <button
                      type="button"
                      className="link"
                      onClick={() => void act(unhideAnalysis(item.id))}
                    >
                      Débloquer
                    </button>
                  ) : (
                    <button
                      type="button"
                      className="link danger"
                      onClick={() => void act(hideAnalysis(item.id))}
                    >
                      Bloquer ce commentaire
                    </button>
                  )}
                  <ConfirmButton
                    label="Supprimer"
                    confirmLabel="Oui, supprimer"
                    danger
                    onConfirm={() => void act(deleteAnalysis(item.id))}
                  />
                </span>
              }
            />
          ))}
        </ul>
      )}
      <Pager total={analyses.total} offset={offset} onChange={setOffset} />
    </section>
  );
}

export function AdminPage() {
  const [overview, setOverview] = useState<Outcome<AdminOverview> | null>(null);
  const [users, setUsers] = useState<Outcome<AdminUser[]> | null>(null);
  const [selected, setSelected] = useState<number | null>(null);

  const load = useCallback(async () => {
    const [overviewOutcome, usersOutcome] = await Promise.all([
      getOverview(),
      getAdminUsers(),
    ]);
    setOverview(overviewOutcome);
    setUsers(usersOutcome);
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const threshold = overview?.ok ? overview.data.flag_share : 0.3;

  const [actionError, setActionError] = useState<string | null>(null);

  /** Bloque ou débloque un compte depuis la liste, puis relit la liste. */
  async function changeBlock(task: Promise<Outcome<unknown>>) {
    const outcome = await task;
    setActionError(outcome.ok ? null : outcome.message);
    await load();
  }

  return (
    <main className="dash">
      <h1>Administration</h1>
      <p className="dash-intro">
        Surveillez les comptes, lisez les textes d'un utilisateur, et bloquez un
        commentaire ou un compte. Un compte est signalé quand une grande part de
        ses textes est jugée offensante ; le blocage reste votre décision.
      </p>

      {overview && !overview.ok && (
        <p className="form-error" role="alert">
          {overview.message}
        </p>
      )}

      {overview?.ok && (
        <dl className="admin-figures">
          <div>
            <dd>{overview.data.users}</dd>
            <dt>comptes</dt>
          </div>
          <div>
            <dd>{overview.data.analyses}</dd>
            <dt>textes analysés</dt>
          </div>
          <div>
            <dd>
              {overview.data.analyses > 0
                ? sharePercent(
                    overview.data.offensive_analyses / overview.data.analyses,
                  )
                : "0 %"}
            </dd>
            <dt>jugés offensants</dt>
          </div>
          <div className={overview.data.flagged_users > 0 ? "attention" : ""}>
            <dd>{overview.data.flagged_users}</dd>
            <dt>
              {overview.data.flagged_users > 1
                ? "comptes à surveiller"
                : "compte à surveiller"}
            </dt>
          </div>
          <div>
            <dd>{overview.data.blocked_users}</dd>
            <dt>
              {overview.data.blocked_users > 1
                ? "comptes bloqués"
                : "compte bloqué"}
            </dt>
          </div>
        </dl>
      )}

      <section className="dash-section">
        <div className="dash-head">
          <h2>Comptes</h2>
          <button type="button" className="link" onClick={() => void load()}>
            Actualiser
          </button>
        </div>
        <p className="dash-intro">
          Seuil d'alerte : {sharePercent(threshold)} de textes offensants, à
          partir de {overview?.ok ? overview.data.flag_min_texts : 10} textes.
          La barre montre la part du compte ; le trait marque le seuil.
        </p>

        {users && !users.ok && (
          <p className="form-error" role="alert">
            {users.message}
          </p>
        )}

        {actionError && (
          <p className="form-error" role="alert">
            {actionError}
          </p>
        )}

        {users?.ok && (
          <div className="table-wrap">
            <table className="recent admin-table">
              <thead>
                <tr>
                  <th scope="col">Compte</th>
                  <th scope="col">État</th>
                  <th scope="col">Textes</th>
                  <th scope="col">Part d'offensants</th>
                  <th scope="col">
                    <span className="visually-hidden">Actions</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {users.data.map((user) => (
                  <tr
                    key={user.id}
                    className={`${user.flagged && !user.is_blocked ? "flagged" : ""}${selected === user.id ? " selected" : ""}`}
                  >
                    <td className="account">
                      {displayName(user)}
                      <small>{user.email}</small>
                    </td>
                    <td>
                      <StatusPill user={user} />
                    </td>
                    <td className="num">{user.total}</td>
                    <td>
                      <div className="meter-cell">
                        <ShareMeter user={user} threshold={threshold} />
                        <span className="num">
                          {sharePercent(user.offensive_share)}
                        </span>
                      </div>
                    </td>
                    <td className="row-actions">
                      <button
                        type="button"
                        className="link"
                        onClick={() => setSelected(user.id)}
                      >
                        Voir les textes
                      </button>
                      {user.role !== "admin" &&
                        (user.is_blocked ? (
                          <ConfirmButton
                            label="Débloquer"
                            confirmLabel="Oui, débloquer"
                            onConfirm={() =>
                              void changeBlock(unblockUser(user.id))
                            }
                          />
                        ) : user.flagged ? (
                          <ConfirmButton
                            label="Bloquer"
                            confirmLabel="Oui, bloquer"
                            danger
                            onConfirm={() =>
                              void changeBlock(blockUser(user.id))
                            }
                          />
                        ) : null)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {selected !== null && (
        <UserDetail
          userId={selected}
          threshold={threshold}
          onChanged={() => void load()}
          onClose={() => setSelected(null)}
        />
      )}
    </main>
  );
}
