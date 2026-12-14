/**
 * Catálogo das competições do SADA LatAm, agrupadas por país (mapa da capa).
 *
 * Para adicionar uma liga: inclua o id em LATAM_LEAGUE_IDS, a entrada no país
 * (members) e a configuração de dados em scripts/engine/leagues.py +
 * scripts/latam/competitions.json (ids SofaScore/Transfermarkt).
 */

export const LATAM_LEAGUE_IDS = ["arg-primera", "arg-nacional"] as const;

export type LatamLeagueId = (typeof LATAM_LEAGUE_IDS)[number];

export type LatamLeague = {
  id: LatamLeagueId;
  name: string;
  /** Nome curto (cards, chips). */
  short: string;
  logo: string;
  /** Sigla curta para selos. */
  brand: string;
  /** 1 = primeira divisão do país. */
  tier: number;
  season: string;
  /** Imagem da taça nos cards da capa (sem arquivo, usa o logo). */
  trophy?: string;
  /** Rótulo do pool de percentis quando difere do nome (ex.: multi-ano). */
  poolName?: string;
};

export type LatamCountry = {
  /** ISO 3166-1 alfa-3 (casa com lib/latamMap.ts). */
  iso: string;
  name: string;
  /** Nacionalidade como vem no Wyscout/SofaScore (inglês) — filtro "Nacionais". */
  nationality: string;
  /** Confederação (CONMEBOL, CONCACAF). */
  confederation: "CONMEBOL" | "CONCACAF";
  members: LatamLeague[];
};

export const LATAM_COUNTRIES: LatamCountry[] = [
  {
    iso: "ARG",
    name: "Argentina",
    nationality: "Argentina",
    confederation: "CONMEBOL",
    members: [
      {
        id: "arg-primera",
        name: "Liga Profesional",
        short: "Primera División",
        logo: "/competitions/arg-primera.svg",
        brand: "ARG",
        tier: 1,
        season: "2026",
      },
      {
        id: "arg-nacional",
        name: "Primera Nacional",
        short: "Primera Nacional",
        logo: "/competitions/arg-nacional.svg",
        brand: "ARG2",
        tier: 2,
        season: "2026",
      },
    ],
  },
];

export const LATAM_LEAGUES: LatamLeague[] = LATAM_COUNTRIES.flatMap((country) => country.members);

export function countryOfLeague(id: string): LatamCountry | undefined {
  return LATAM_COUNTRIES.find((country) => country.members.some((member) => member.id === id));
}
