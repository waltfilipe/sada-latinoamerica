/** Normalized slug for static logo paths under `/public/clubs/`. */
export function clubSlug(club: string): string {
  return club
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
}

/**
 * Escudos em `/public/clubs/<slug>.png` (um por clube das ligas, pelo nome do
 * Wyscout). Nomes oficiais do Transfermarkt ("CA Boca Juniors") apontam para o
 * mesmo arquivo.
 */
const LOGO_ALIASES: Record<string, string> = {
  "aa-argentinos-juniors": "argentinos-juniors",
  "aa-estudiantes-rio-cuarto": "estudiantes-rio-cuarto",
  "amsd-atletico-de-rafaela": "atletico-rafaela",
  "ca-acassuso": "acassuso",
  "ca-agropecuario": "agropecuario",
  "ca-aldosivi": "aldosivi",
  "ca-all-boys": "all-boys",
  "ca-banfield": "banfield",
  "ca-barracas-central": "barracas-central",
  "ca-belgrano": "belgrano",
  "ca-boca-juniors": "boca-juniors",
  "ca-central-cordoba-sde": "central-cordoba-sde",
  "ca-central-norte": "central-norte",
  "ca-chacarita-juniors": "chacarita-juniors",
  "ca-chaco-for-ever": "chaco-for-ever",
  "ca-colegiales": "colegiales",
  "ca-defensores-de-belgrano": "defensores-de-belgrano",
  "ca-ferrocarril-midland": "midland",
  "ca-gimnasia-y-esgrima-mendoza": "gimnasia-mendoza",
  "ca-huracan": "huracan",
  "ca-independiente": "independiente",
  "ca-lanus": "lanus",
  "ca-los-andes": "los-andes",
  "ca-newell-s-old-boys": "newell-s-old-boys",
  "ca-nueva-chicago": "nueva-chicago",
  "ca-patronato": "patronato",
  "ca-river-plate": "river-plate",
  "ca-rosario-central": "rosario-central",
  "ca-san-lorenzo-de-almagro": "san-lorenzo",
  "ca-san-telmo": "san-telmo",
  "ca-sarmiento-junin": "sarmiento",
  "ca-temperley": "temperley",
  "ca-union-santa-fe": "union-santa-fe",
  "ca-velez-sarsfield": "velez-sarsfield",
  "cd-godoy-cruz-antonio-tomba": "godoy-cruz",
  "club-almirante-brown": "almirante-brown",
  "club-atletico-gimnasia-y-esgrima-jujuy": "gimnasia-jujuy",
  "club-atletico-platense": "platense",
  "club-atletico-tucuman": "atletico-tucuman",
  "club-ciudad-de-bolivar": "ciudad-de-bolivar",
  "club-de-gimnasia-y-esgrima-la-plata": "gimnasia-la-plata",
  "club-de-gimnasia-y-tiro": "gimnasia-y-tiro",
  "club-deportivo-maipu": "deportivo-maipu",
  "club-deportivo-moron": "deportivo-moron",
  "club-deportivo-riestra": "deportivo-riestra",
  "club-estudiantes-de-la-plata": "estudiantes",
  "club-ferro-carril-oeste": "ferro-carril-oeste",
  "club-tristan-suarez": "tristan-suarez",
  "cs-deportivo-madryn": "deportivo-madryn",
  "cs-independiente-rivadavia": "independiente-rivadavia",
  "instituto-acc": "instituto",
  "quilmes-ac": "quilmes",
};

/**
 * Clubes homônimos entre ligas (River Plate e Colón no Uruguai e na
 * Argentina): na liga indicada, o slug aponta para o arquivo com sufixo do país.
 */
const LEAGUE_LOGOS: Record<string, Record<string, string>> = {
  "uru-segunda": { colon: "colon-uru", "river-plate": "river-plate-uru" },
};

export function clubLogoSrc(club: string, league?: string | null): string {
  const slug = clubSlug(club);
  const byLeague = league ? LEAGUE_LOGOS[league]?.[slug] : undefined;
  return `/clubs/${byLeague ?? LOGO_ALIASES[slug] ?? slug}.png`;
}

export function clubInitials(club: string): string {
  const words = club.replace(/\s+U20$/i, "").split(/\s+/).filter(Boolean);
  if (!words.length) return "?";
  if (words.length === 1) return words[0].slice(0, 2).toUpperCase();
  return (words[0][0] + words[words.length - 1][0]).toUpperCase();
}
