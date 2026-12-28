import "server-only";

import fs from "fs";
import path from "path";
import { hasActionMap, type ActionLinks, type ActionMapFile, type ShotContext, type ShotTuple } from "./actionMap";

const ROOT = path.join(process.cwd(), "data", "action-maps");

type ActionMapIndex = { ss: Record<string, number>; ath: Record<string, string> };
const indexCache = new Map<string, ActionMapIndex | null>();
type ShotsFile = { meta: { has_xg: boolean }; p: Record<string, { s: ShotTuple[]; c: ShotContext }> };
const shotsCache = new Map<string, ShotsFile | null>();

/** Finalizações por atleta (scripts/build_shot_maps.py). */
function loadShots(dir: string): ShotsFile | null {
  if (!shotsCache.has(dir)) {
    try {
      shotsCache.set(dir, JSON.parse(fs.readFileSync(path.join(ROOT, dir, "shots.json"), "utf-8")));
    } catch {
      shotsCache.set(dir, null);
    }
  }
  return shotsCache.get(dir) ?? null;
}

type LinksFile = { p: Record<string, ActionLinks> };
const linksCache = new Map<string, LinksFile | null>();

/** Conduções → finalização e recuperações → progressão (scripts/build_action_links.py). */
function loadLinks(dir: string): LinksFile | null {
  if (!linksCache.has(dir)) {
    try {
      linksCache.set(dir, JSON.parse(fs.readFileSync(path.join(ROOT, dir, "links.json"), "utf-8")));
    } catch {
      linksCache.set(dir, null);
    }
  }
  return linksCache.get(dir) ?? null;
}

function loadIndex(dir: string): ActionMapIndex | null {
  if (!indexCache.has(dir)) {
    try {
      indexCache.set(dir, JSON.parse(fs.readFileSync(path.join(ROOT, dir, "index.json"), "utf-8")));
    } catch {
      indexCache.set(dir, null);
    }
  }
  return indexCache.get(dir) ?? null;
}

/**
 * Ações jogo a jogo do atleta na liga+temporada. Resolve pelo id SofaScore da linha e,
 * sem ele (ou sem mapa para ele), pela âncora do registro (`athlete_id` → ss no index).
 */
export function getActionMap(
  league: string,
  season: string,
  ss: string | null,
  athleteId: string | null,
): ActionMapFile | null {
  if (!hasActionMap(league, season)) return null;
  const dir = `${league}-${season}`;
  const index = loadIndex(dir);
  if (!index) return null;
  let id = ss && index.ss[ss] ? ss : null;
  if (!id && athleteId) id = index.ath[athleteId] ?? null;
  if (!id) return null;
  try {
    const map = JSON.parse(fs.readFileSync(path.join(ROOT, dir, `${id}.json`), "utf-8")) as ActionMapFile;
    const shots = loadShots(dir);
    const mine = shots?.p[id];
    map.shots = mine ? { ...mine, has_xg: shots.meta.has_xg } : null;
    map.links = loadLinks(dir)?.p[id] ?? null;
    return map;
  } catch {
    return null;
  }
}
