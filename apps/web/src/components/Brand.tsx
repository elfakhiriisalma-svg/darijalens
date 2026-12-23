import type { Role } from "../types";

export type View = "analysis" | "history" | "dashboard" | "admin";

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
  onLogout: () => void;
}

export function UserBar({ name, email, role, onLogout }: UserBarProps) {
  return (
    <div className="user-bar">
      <span className="user-email" title={email}>
        {name}
      </span>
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
  onLogout: () => void;
  /** « panel » : dans le panneau bleu de l'analyse ; « page » : bandeau pleine largeur. */
  placement: "panel" | "page";
}

/** Logo, menu et compte connecté : la même barre sur toutes les pages. */
export function TopBar({ placement, name, email, onLogout, ...nav }: TopBarProps) {
  return (
    <div className={`topbar ${placement}`}>
      <Brand />
      <Nav {...nav} />
      <UserBar name={name} email={email} role={nav.role} onLogout={onLogout} />
    </div>
  );
}
