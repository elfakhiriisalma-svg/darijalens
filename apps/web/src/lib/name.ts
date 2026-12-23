/** Prénom et nom à afficher ; l'e-mail si le compte n'a pas de nom (anciens comptes). */
export function displayName(person: { first_name: string; last_name: string; email: string }): string {
  const full = `${person.first_name} ${person.last_name}`.replace(/\s+/g, " ").trim();
  return full || person.email;
}
