/**
 * Catálogo das competições do SADA LatAm, agrupadas por país (mapa da capa).
 *
 * Para adicionar uma liga: inclua o id em LATAM_LEAGUE_IDS, a entrada no país
 * (members) e a configuração de dados em scripts/engine/leagues.py +
 * scripts/latam/competitions.json (ids SofaScore/Transfermarkt).
 */

export const LATAM_LEAGUE_IDS = [
  "arg-primera",
  "arg-nacional",
  "uru-primera",
  "uru-segunda",
  "chi-primera",
  "chi-ascenso",
  "col-primera",
  "col-segunda",
  "ecu-primera",
  "ecu-segunda",
  "per-primera",
  "ven-primera",
  "par-primera",
  "par-segunda",
  "bol-primera",
] as const;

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
        brand: "LPF",
        tier: 1,
        season: "2026",
      },
      {
        id: "arg-nacional",
        name: "Primera Nacional",
        short: "Primera Nacional",
        logo: "/competitions/arg-nacional.svg",
        brand: "PNA",
        tier: 2,
        season: "2026",
      },
    ],
  },
  {
    iso: "URY",
    name: "Uruguai",
    nationality: "Uruguay",
    confederation: "CONMEBOL",
    members: [
      {
        id: "uru-primera",
        name: "Liga AUF Uruguaya",
        short: "Primera División",
        logo: "/competitions/uru-primera.svg",
        brand: "AUF",
        tier: 1,
        season: "2026",
      },
      {
        id: "uru-segunda",
        name: "Segunda División",
        short: "Segunda División",
        logo: "/competitions/uru-segunda.svg",
        brand: "SDU",
        tier: 2,
        season: "2026",
      },
    ],
  },
  {
    iso: "CHL",
    name: "Chile",
    nationality: "Chile",
    confederation: "CONMEBOL",
    members: [
      {
        id: "chi-primera",
        name: "Liga de Primera",
        short: "Primera División",
        logo: "/competitions/chi-primera.svg",
        brand: "CHI",
        tier: 1,
        season: "2026",
      },
      {
        id: "chi-ascenso",
        name: "Liga de Ascenso",
        short: "Primera B",
        logo: "/competitions/chi-ascenso.svg",
        brand: "ASC",
        tier: 2,
        season: "2026",
      },
    ],
  },
  {
    iso: "COL",
    name: "Colômbia",
    nationality: "Colombia",
    confederation: "CONMEBOL",
    members: [
      {
        id: "col-primera",
        name: "Liga BetPlay",
        short: "Primera A",
        logo: "/competitions/col-primera.svg",
        brand: "COL",
        tier: 1,
        season: "2026",
      },
      {
        id: "col-segunda",
        name: "Primera B",
        short: "Primera B",
        logo: "/competitions/col-segunda.svg",
        brand: "COL2",
        tier: 2,
        season: "2026",
      },
    ],
  },
  {
    iso: "ECU",
    name: "Equador",
    nationality: "Ecuador",
    confederation: "CONMEBOL",
    members: [
      {
        id: "ecu-primera",
        name: "LigaPro Serie A",
        short: "Serie A",
        logo: "/competitions/ecu-primera.svg",
        brand: "ECU",
        tier: 1,
        season: "2026",
      },
      {
        id: "ecu-segunda",
        name: "LigaPro Serie B",
        short: "Serie B",
        logo: "/competitions/ecu-segunda.svg",
        brand: "ECU2",
        tier: 2,
        season: "2026",
      },
    ],
  },
  {
    iso: "PER",
    name: "Peru",
    nationality: "Peru",
    confederation: "CONMEBOL",
    members: [
      {
        id: "per-primera",
        name: "Liga 1",
        short: "Liga 1",
        logo: "/competitions/per-primera.svg",
        brand: "PER",
        tier: 1,
        season: "2026",
      },
    ],
  },
  {
    iso: "VEN",
    name: "Venezuela",
    nationality: "Venezuela",
    confederation: "CONMEBOL",
    members: [
      {
        id: "ven-primera",
        name: "Liga FUTVE",
        short: "Primera División",
        logo: "/competitions/ven-primera.svg",
        brand: "VEN",
        tier: 1,
        season: "2026",
      },
    ],
  },
  {
    iso: "PRY",
    name: "Paraguai",
    nationality: "Paraguay",
    confederation: "CONMEBOL",
    members: [
      {
        id: "par-primera",
        name: "Copa de Primera",
        short: "Primera División",
        logo: "/competitions/par-primera.svg",
        brand: "PAR",
        tier: 1,
        season: "2026",
      },
      {
        id: "par-segunda",
        name: "División Intermedia",
        short: "Intermedia",
        logo: "/competitions/par-segunda.svg",
        brand: "PAR2",
        tier: 2,
        season: "2026",
      },
    ],
  },
  {
    iso: "BOL",
    name: "Bolívia",
    nationality: "Bolivia",
    confederation: "CONMEBOL",
    members: [
      {
        id: "bol-primera",
        name: "División Profesional",
        short: "Primera División",
        logo: "/competitions/bol-primera.svg",
        brand: "BOL",
        tier: 1,
        season: "2026",
      },
    ],
  },
];

export const LATAM_LEAGUES: LatamLeague[] = LATAM_COUNTRIES.flatMap((country) => country.members);

export function countryOfLeague(id: string): LatamCountry | undefined {
  return LATAM_COUNTRIES.find((country) => country.members.some((member) => member.id === id));
}

/**
 * Ligas já catalogadas na capa, mas ainda sem dados: aparecem como "em breve"
 * (cards e mapa), sem link. Quando os dados chegarem, a liga sai daqui e entra
 * em LATAM_COUNTRIES/LATAM_LEAGUE_IDS com o id indicado.
 */
export type LatamUpcomingLeague = {
  /** Id que a liga terá ao entrar no catálogo (pasta data/<id>). */
  id: string;
  name: string;
  short: string;
  logo: string;
  brand: string;
  tier: number;
};

export type LatamUpcomingCountry = Omit<LatamCountry, "members"> & { members: LatamUpcomingLeague[] };

export const LATAM_UPCOMING: LatamUpcomingCountry[] = [];
