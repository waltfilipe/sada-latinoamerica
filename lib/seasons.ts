import type { LeagueId } from "@/lib/leagues";

/** Temporadas com dados no site (ano-calendário, como as ligas sul-americanas). */
export const SITE_SEASONS = ["2026", "2025", "2024"] as const;
export type SiteSeason = (typeof SITE_SEASONS)[number];

export const CURRENT_SEASON: SiteSeason = "2026";

/** Temporadas arquivadas de cada liga (snapshots em data/{league}/seasons/{ano}). */
const ARCHIVE_SEASONS: Partial<Record<LeagueId, readonly SiteSeason[]>> = {
  "arg-primera": ["2025", "2024"],
  "arg-nacional": ["2025", "2024"],
  "col-primera": ["2025", "2024"],
  "col-segunda": ["2025", "2024"],
  "uru-primera": ["2025", "2024"],
  "ecu-primera": ["2025", "2024"],
  "ecu-segunda": ["2025", "2024"],
  "chi-primera": ["2025", "2024"],
  "chi-ascenso": ["2025", "2024"],
  "par-primera": ["2025", "2024"],
  "par-segunda": ["2025", "2024"],
  "per-primera": ["2024"],
  "ven-primera": ["2024"],
  "bol-primera": ["2024"],
};

/** Com `season`: a liga tem aquele ano (a corrente sempre vale). Sem: tem algum arquivo. */
export function hasSeasonArchive(league: LeagueId, season?: string): boolean {
  const years = ARCHIVE_SEASONS[league];
  if (season === undefined) return Boolean(years?.length);
  return season === CURRENT_SEASON || Boolean((years as readonly string[] | undefined)?.includes(season));
}

export function parseSeasonParam(value: string | null | undefined): SiteSeason {
  if (value && (SITE_SEASONS as readonly string[]).includes(value)) {
    return value as SiteSeason;
  }
  return CURRENT_SEASON;
}

export function seasonQuery(season: string): string {
  return season === CURRENT_SEASON ? "" : `temporada=${season}`;
}

export function withSeasonQuery(path: string, season: string): string {
  if (season === CURRENT_SEASON) return path;
  const sep = path.includes("?") ? "&" : "?";
  return `${path}${sep}temporada=${season}`;
}

/** Per-player archive slice while hub season stays 2026. */
export const FICHA_TEMPORADA_PARAM = "ficha_temporada";

/** Season the athlete ficha was viewed at before opening an archive year. */
export const FICHA_ORIGEM_PARAM = "ficha_origem";

export function parseFichaSeasonParam(value: string | null | undefined): SiteSeason | null {
  if (value && (SITE_SEASONS as readonly string[]).includes(value) && value !== CURRENT_SEASON) {
    return value as SiteSeason;
  }
  return null;
}

export function parseFichaOrigemParam(value: string | null | undefined): SiteSeason {
  if (value && (SITE_SEASONS as readonly string[]).includes(value)) {
    return value as SiteSeason;
  }
  return CURRENT_SEASON;
}

export const HUB_SEASON_STORAGE_KEY = "sada-latam-hub-season";
/** Marca da sessão: o splash da capa aparece uma vez por sessão do navegador. */
export const INTRO_STORAGE_KEY = "sada-latam-intro-seen";
