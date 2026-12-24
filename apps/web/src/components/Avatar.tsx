interface AvatarProps {
  /** Photo (adresse data:), ou rien : on affiche alors les initiales. */
  src?: string | null;
  firstName: string;
  lastName: string;
  size?: number;
}

/** Initiales d'un nom (« Salma Elfakhiri » donne « SE »), ou « ? » si le compte n'a pas de nom. */
export function initials(firstName: string, lastName: string): string {
  const letters =
    `${firstName.trim().charAt(0)}${lastName.trim().charAt(0)}`.toUpperCase();
  return letters || "?";
}

export function Avatar({ src, firstName, lastName, size = 32 }: AvatarProps) {
  const style = { width: size, height: size, fontSize: Math.round(size * 0.4) };
  return src ? (
    <img className="avatar" src={src} alt="" style={style} />
  ) : (
    <span className="avatar avatar-initials" aria-hidden="true" style={style}>
      {initials(firstName, lastName)}
    </span>
  );
}
