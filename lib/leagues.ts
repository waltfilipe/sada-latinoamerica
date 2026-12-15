import { LATAM_COUNTRIES, LATAM_LEAGUE_IDS, type LatamLeagueId } from "./latamHub";

export type LeagueId = LatamLeagueId;

export type LeagueInfo = {
  id: LeagueId;
  slug: LeagueId;
  name: string;
  /** Rótulo do pool de percentis quando difere do nome da liga (ex.: multi-ano). */
  poolName?: string;
  season: string;
  brand: string;
  tagline: string;
  /** País da liga (nome em PT). */
  country: string;
  /** ISO alfa-3 do país. */
  countryIso: string;
  /** Nacionalidade "da casa" (inglês, como no Wyscout) — filtro Nacionais × Estrangeiros. */
  nationality: string;
  tier: number;
  trophy?: string;
  heatmaps: boolean;
  physicalRun: boolean;
  logo: string;
};

/** Ligas com heatmaps SofaScore aplicados (scripts/apply_heatmaps_to_site.py). */
const HEATMAP_LEAGUES: ReadonlySet<string> = new Set([
  "arg-primera",
  "arg-nacional",
  "uru-primera",
  "uru-segunda",
  "col-primera",
  "col-segunda",
  "ecu-primera",
  "ecu-segunda",
  "per-primera",
  "ven-primera",
]);

/** Ligas publicadas no site, na ordem do catálogo (país → divisão). */
export const LEAGUES: LeagueInfo[] = LATAM_COUNTRIES.flatMap((country) =>
  country.members.map((member) => ({
    id: member.id,
    slug: member.id,
    name: member.name,
    poolName: member.poolName,
    season: member.season,
    brand: member.brand,
    tagline: country.name,
    country: country.name,
    countryIso: country.iso,
    nationality: country.nationality,
    tier: member.tier,
    heatmaps: HEATMAP_LEAGUES.has(member.id),
    physicalRun: false,
    logo: member.logo,
    trophy: member.trophy,
  })),
);

/** Primeiras divisões — os cards de destaque da capa. */
export const FEATURED_LEAGUES: LeagueInfo[] = LEAGUES.filter((league) => league.tier === 1);

export const DEFAULT_LEAGUE: LeagueId = "arg-primera";

export function isLeagueId(value: string): value is LeagueId {
  return (LATAM_LEAGUE_IDS as readonly string[]).includes(value);
}

export function getLeague(id: string): LeagueInfo | undefined {
  return LEAGUES.find((league) => league.id === id);
}

/** Divisão imediatamente abaixo no mesmo país (similares "mais baratos" no PDF). */
export function lowerLeagueOf(id: string): LeagueId | null {
  const league = getLeague(id);
  if (!league) return null;
  return LEAGUES.find((other) => other.country === league.country && other.tier === league.tier + 1)?.id ?? null;
}

/** Atleta da casa: nacionalidade igual à do país da liga (sem liga, a da liga padrão). */
export function isHomeNationality(nationality: string | null | undefined, league?: string | null): boolean {
  const home = (league ? getLeague(league) : undefined) ?? getLeague(DEFAULT_LEAGUE);
  return Boolean(nationality && home && nationality === home.nationality);
}

/** Prefix internal app paths with the active league segment. */
export function leaguePath(league: LeagueId, path: string): string {
  const normalized = path.startsWith("/") ? path : `/${path}`;
  if (normalized === "/") return `/${league}`;
  return `/${league}${normalized}`;
}
