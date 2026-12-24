import { useRef, useState, type FormEvent } from "react";
import { changePassword, deleteAccount, updateProfile } from "../api";
import { imageToAvatar } from "../lib/image";
import type { User } from "../types";
import { Avatar } from "./Avatar";

interface ProfilePageProps {
  user: User;
  /** Appelée avec le compte mis à jour (nom, photo) : l'application le garde en mémoire. */
  onUserChange: (user: User) => void;
  /** Appelée après la suppression du compte. */
  onDeleted: () => void;
}

type Message = { kind: "ok" | "error"; text: string } | null;

function Feedback({ message }: { message: Message }) {
  if (!message) return null;
  return (
    <p
      className={message.kind === "ok" ? "profile-ok" : "problem"}
      role={message.kind === "ok" ? "status" : "alert"}
    >
      {message.text}
    </p>
  );
}

export function ProfilePage({
  user,
  onUserChange,
  onDeleted,
}: ProfilePageProps) {
  const fileInput = useRef<HTMLInputElement>(null);
  const [firstName, setFirstName] = useState(user.first_name);
  const [lastName, setLastName] = useState(user.last_name);
  const [photoMessage, setPhotoMessage] = useState<Message>(null);
  const [nameMessage, setNameMessage] = useState<Message>(null);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [passwordMessage, setPasswordMessage] = useState<Message>(null);
  const [deletePassword, setDeletePassword] = useState("");
  const [deleteMessage, setDeleteMessage] = useState<Message>(null);
  const [busy, setBusy] = useState(false);

  async function choosePhoto(file: File | undefined) {
    if (!file) return;
    setPhotoMessage(null);
    if (!file.type.startsWith("image/")) {
      setPhotoMessage({
        kind: "error",
        text: "Choisissez un fichier image (JPG, PNG ou WebP).",
      });
      return;
    }
    setBusy(true);
    try {
      const avatar = await imageToAvatar(file);
      const outcome = await updateProfile({ avatar });
      if (outcome.ok) {
        onUserChange(outcome.data);
        setPhotoMessage({ kind: "ok", text: "Photo enregistrée." });
      } else {
        setPhotoMessage({ kind: "error", text: outcome.message });
      }
    } catch {
      setPhotoMessage({
        kind: "error",
        text: "Cette image ne peut pas être lue. Essayez un autre fichier.",
      });
    }
    setBusy(false);
    if (fileInput.current) fileInput.current.value = "";
  }

  async function removePhoto() {
    setBusy(true);
    const outcome = await updateProfile({ avatar: null });
    setBusy(false);
    if (outcome.ok) {
      onUserChange(outcome.data);
      setPhotoMessage({ kind: "ok", text: "Photo retirée." });
    } else {
      setPhotoMessage({ kind: "error", text: outcome.message });
    }
  }

  async function saveName(event: FormEvent) {
    event.preventDefault();
    if (busy) return;
    if (!firstName.trim() || !lastName.trim()) {
      setNameMessage({
        kind: "error",
        text: "Le prénom et le nom ne peuvent pas être vides.",
      });
      return;
    }
    setBusy(true);
    const outcome = await updateProfile({
      first_name: firstName.trim(),
      last_name: lastName.trim(),
    });
    setBusy(false);
    if (outcome.ok) {
      onUserChange(outcome.data);
      setNameMessage({ kind: "ok", text: "Nom enregistré." });
    } else {
      setNameMessage({ kind: "error", text: outcome.message });
    }
  }

  async function savePassword(event: FormEvent) {
    event.preventDefault();
    if (busy) return;
    if (newPassword.length < 8) {
      setPasswordMessage({
        kind: "error",
        text: "Le nouveau mot de passe doit avoir 8 caractères au minimum.",
      });
      return;
    }
    if (newPassword !== confirmation) {
      setPasswordMessage({
        kind: "error",
        text: "Les deux nouveaux mots de passe ne sont pas identiques.",
      });
      return;
    }
    setBusy(true);
    const outcome = await changePassword(currentPassword, newPassword);
    setBusy(false);
    if (outcome.ok) {
      setCurrentPassword("");
      setNewPassword("");
      setConfirmation("");
      setPasswordMessage({ kind: "ok", text: "Mot de passe changé." });
    } else {
      setPasswordMessage({ kind: "error", text: outcome.message });
    }
  }

  async function removeAccount(event: FormEvent) {
    event.preventDefault();
    if (busy || !deletePassword) return;
    if (
      !window.confirm(
        "Supprimer définitivement votre compte et tout votre historique ?",
      )
    )
      return;
    setBusy(true);
    const outcome = await deleteAccount(deletePassword);
    setBusy(false);
    if (outcome.ok) onDeleted();
    else setDeleteMessage({ kind: "error", text: outcome.message });
  }

  return (
    <div className="profile">
      <section className="dash-section profile-head">
        <Avatar
          src={user.avatar}
          firstName={user.first_name}
          lastName={user.last_name}
          size={96}
        />
        <div>
          <h1>Mon profil</h1>
          <p className="dash-intro">{user.email}</p>
          <div className="profile-actions">
            <input
              ref={fileInput}
              type="file"
              accept="image/png,image/jpeg,image/webp"
              className="visually-hidden"
              id="photo"
              onChange={(event) => void choosePhoto(event.target.files?.[0])}
            />
            <label htmlFor="photo" className="button secondary">
              {user.avatar ? "Changer la photo" : "Ajouter une photo"}
            </label>
            {user.avatar && (
              <button
                type="button"
                className="button ghost"
                disabled={busy}
                onClick={() => void removePhoto()}
              >
                Retirer la photo
              </button>
            )}
          </div>
          <Feedback message={photoMessage} />
        </div>
      </section>

      <section className="dash-section">
        <h2>Nom</h2>
        <form
          className="profile-form"
          onSubmit={(event) => void saveName(event)}
          noValidate
        >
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
          <button type="submit" className="button primary" disabled={busy}>
            Enregistrer
          </button>
          <Feedback message={nameMessage} />
        </form>
      </section>

      <section className="dash-section">
        <h2>Mot de passe</h2>
        <form
          className="profile-form"
          onSubmit={(event) => void savePassword(event)}
          noValidate
        >
          <label className="field">
            <span>Mot de passe actuel</span>
            <input
              type="password"
              autoComplete="current-password"
              value={currentPassword}
              onChange={(event) => setCurrentPassword(event.target.value)}
            />
          </label>
          <div className="field-row">
            <label className="field">
              <span>Nouveau mot de passe</span>
              <input
                type="password"
                autoComplete="new-password"
                value={newPassword}
                onChange={(event) => setNewPassword(event.target.value)}
              />
              <small>8 caractères au minimum.</small>
            </label>
            <label className="field">
              <span>Répéter le nouveau</span>
              <input
                type="password"
                autoComplete="new-password"
                value={confirmation}
                onChange={(event) => setConfirmation(event.target.value)}
              />
            </label>
          </div>
          <button
            type="submit"
            className="button primary"
            disabled={busy || !currentPassword}
          >
            Changer le mot de passe
          </button>
          <Feedback message={passwordMessage} />
        </form>
      </section>

      <section className="dash-section profile-danger">
        <h2>Supprimer mon compte</h2>
        {user.role === "admin" ? (
          <p className="dash-intro">
            Un compte administrateur ne peut pas être supprimé depuis cette
            page.
          </p>
        ) : (
          <form
            className="profile-form"
            onSubmit={(event) => void removeAccount(event)}
            noValidate
          >
            <p className="dash-intro">
              Votre compte et tout votre historique seront effacés. Cette action
              ne peut pas être annulée.
            </p>
            <label className="field">
              <span>Mot de passe</span>
              <input
                type="password"
                autoComplete="current-password"
                value={deletePassword}
                onChange={(event) => setDeletePassword(event.target.value)}
              />
            </label>
            <button
              type="submit"
              className="button danger"
              disabled={busy || !deletePassword}
            >
              Supprimer mon compte
            </button>
            <Feedback message={deleteMessage} />
          </form>
        )}
      </section>
    </div>
  );
}
