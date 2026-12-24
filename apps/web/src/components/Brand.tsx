import type { Role } from "../types";
import { Avatar } from "./Avatar";

export type View =
  "analysis" | "history" | "dashboard" | "admin" | "profile" | "help";

export function Brand() {
  return (
    <div className="brand-lockup">
      <span className="brand-mark" aria-hidden="true">
        د
      </span>
      <span className="brand-name">DarijaLens</span>
    </div>
  );
}

interface NavProps {
  view: View;
  onChange: (view: View) => void;
  role: Role;
}

export function Nav({ view, onChange, role }: NavProps) {
  const items: { id: View; label: string }[] = [
    { id: "analysis", label: "Analyse" },
    { id: "history", label: "Historique" },
    { id: "dashboard", label: "Tableau de bord" },
    { id: "help", label: "Aide" },
  ];
  if (role === "admin") items.push({ id: "admin", label: "Administration" });
  return (
    <nav className="nav" aria-label="Sections">
      {items.map((item) => (
        <button
          key={item.id}
          type="button"
          aria-current={view === item.id ? "page" : undefined}
          onClick={() => onChange(item.id)}
        >
          {item.label}
        </button>
      ))}
    </nav>
  );
}

interface UserBarProps {
  name: string;
  email: string;
  role: Role;
  avatar?: string | null;
  firstName: string;
  lastName: string;
  onProfile: () => void;
  onLogout: () => void;
}

export function UserBar({
  name,
  email,
  role,
  avatar,
  firstName,
  lastName,
  onProfile,
  onLogout,
}: UserBarProps) {
  return (
    <div className="user-bar">
      <button
        type="button"
        className="user-link"
        title={`${email} : ouvrir mon profil`}
        onClick={onProfile}
      >
        <Avatar
          src={avatar}
          firstName={firstName}
          lastName={lastName}
          size={28}
        />
        <span className="user-email">{name}</span>
      </button>
      <span className={role === "admin" ? "role-badge" : "role-badge plain"}>
        {role === "admin" ? "Admin" : "Utilisateur"}
      </span>
      <button type="button" className="link-light" onClick={onLogout}>
        Se déconnecter
      </button>
    </div>
  );
}

interface TopBarProps extends NavProps {
  name: string;
  email: string;
  avatar?: string | null;
  firstName: string;
  lastName: string;
  onProfile: () => void;
  onLogout: () => void;
  /** « panel » : dans le panneau bleu de l'analyse ; « page » : bandeau pleine largeur. */
  placement: "panel" | "page";
}

/** Logo, menu et compte connecté : la même barre sur toutes les pages. */
export function TopBar({
  placement,
  name,
  email,
  avatar,
  firstName,
  lastName,
  onProfile,
  onLogout,
  ...nav
}: TopBarProps) {
  return (
    <div className={`topbar ${placement}`}>
      <Brand />
      <Nav {...nav} />
      <UserBar
        name={name}
        email={email}
        role={nav.role}
        avatar={avatar}
        firstName={firstName}
        lastName={lastName}
        onProfile={onProfile}
        onLogout={onLogout}
      />
    </div>
  );
}
