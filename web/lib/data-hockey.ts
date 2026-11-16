/**
 * Server-side fetchers for the hockey surfaces — local bake files under
 * hockey_mart/data/export/web/. Same seam as the hoops sibling's R2
 * fetchers: swap `readDoc` for fetchGzippedJson when the docs move to R2
 * (env HOCKEY_DATA overrides the root; prod deploys set it).
 * Every number is a raw mart value or a plain rate; provenance lives in
 * meta.json.validation, stamped by pipeline/hockey_export.py.
 */
import { cache } from "react";
import fs from "fs/promises";
import path from "path";

const ROOT = process.env.HOCKEY_DATA
  ?? path.join(process.cwd(), "..", "hockey_mart", "data", "export", "web");

const readDoc = cache(async (name: string): Promise<unknown> => {
  const raw = await fs.readFile(path.join(ROOT, name), "utf8");
  return JSON.parse(raw);
});

export type Meta = {
  asof: string; season: number; seasons: number[];
  validation: Record<string, string>;
  note: string;
};
export const getMeta = cache(async () => (await readDoc("meta.json")) as Meta);

export type EraRow = {
  season: number; label: string; gp: number; gpg: number;
  home_win_pct: number; home_pts_share: number;
  ot_rate: number; so_rate: number; tie_rate: number;
};
export const getEra = cache(async () => (await readDoc("era.json")) as { rows: EraRow[] });

export type TeamRow = {
  abbr: string; name: string; id: number; conf: string | null; div: string | null;
  gp: number; w: number; l: number; otl: number; pts: number; rw: number; row: number;
  gf: number; ga: number; gd: number;
  b2b_count: number; avg_rest: number; rest_last10: number;
};
export const getTeams = cache(async () => (await readDoc("teams.json")) as { season: number; rows: TeamRow[] });

export type GameRow = {
  id: number; date: string; away: string; home: string;
  as: number; hs: number; ot: boolean; so: boolean;
};
export const getGames = cache(async () => (await readDoc("games.json")) as { season: number; games: GameRow[] });

export type Read = {
  id: string; title: string; verdict: string | null;
  preregistered: boolean; body: string;
};
export const getReads = cache(async () => (await readDoc("reads.json")) as { sections: Read[] });

export type PeriodTeam = {
  team: string; id: number;
  p1_gd: number; p2_gd: number; p3_gd: number;
  p1_gd_pg: number; p2_gd_pg: number; p3_gd_pg: number;
  p1_g_pg: number; p2_g_pg: number; p3_g_pg: number;
};
export type PeriodsDoc = {
  window: { seasons: string; games: number };
  league: { p1_g: number; p2_g: number; p3_g: number; p1_s: number; p2_s: number; p3_s: number };
  teams: PeriodTeam[];
  seasons: Array<{ season: number } & Record<string, number>>;
  validation: Record<string, string>;
};
export const getPeriods = cache(async () => (await readDoc("periods.json")) as PeriodsDoc);

export type SplitRec = { gp: number; w: number; l: number; otl: number; gf_pg: number; ga_pg: number } | null;

export type TeamStatsRow = {
  abbr: string; name: string; id: number; conf: string | null; div: string | null;
  gp: number; w: number; l: number; otl: number; pts: number; pts_pct: number;
  rw: number; row: number; ot_w: number; so_w: number; otl_n: number;
  gf: number; ga: number; gd: number; gpg: number; gapg: number; ppg_pct: number;
  home: SplitRec; away: SplitRec; b2b: SplitRec; rested: SplitRec; last10: SplitRec;
  streak: { type: string; n: number } | null;
  periods: Record<string, number>;
};
export const getTeamStats = cache(async () => (await readDoc("stats.json")) as { season: number; teams: TeamStatsRow[] });

export type LeaderEntry = { name: string; value: number; pos?: string; pid?: number; team?: string };
export const getLeaders = cache(async () => (await readDoc("leaders.json")) as {
  player: Record<string, LeaderEntry[]>;
  team: Record<string, LeaderEntry[]>;
});

export type OddsDoc = {
  seasons: string;
  coverage: { games_with_odds: number; games_scored: number; coverage_pct: number;
              vendors: Record<string, number>; avg_total: number | null };
  favorite_overall: { n: number; win_pct: number | null };
  by_season: Record<string, { n: number; fav_win_pct: number }>;
  calibration: Array<{ bucket: string; n: number; fav_win_pct: number; small_n: boolean }>;
  validation: Record<string, string>;
};
export const getOdds = cache(async () => (await readDoc("odds.json")) as OddsDoc);

/** NHL club colors, primary only — chips and dots, never judgment. */
const CLUB_COLORS: Record<string, string> = {
  ANA: "#B9975B", BOS: "#FFB81C", BUF: "#003087", CGY: "#D2001C", CAR: "#CC0000",
  CHI: "#CF0A2C", COL: "#6F263D", CBJ: "#002654", DAL: "#006847", DET: "#CE1126",
  EDM: "#041E42", FLA: "#C8102E", LAK: "#A2AAAD", MIN: "#154734", MTL: "#AF1E2D",
  NSH: "#FFB81C", NJD: "#CE1126", NYI: "#00539B", NYR: "#0038A8", OTT: "#C52032",
  PHI: "#F74902", PIT: "#FCB514", SJS: "#006D75", SEA: "#99D9F9", STL: "#002F87",
  TBL: "#002868", TOR: "#00205B", UTA: "#6CACE4", VAN: "#00205B", VGK: "#B4975A",
  WPG: "#041E42", WSH: "#C8102E",
};
export const clubColor = (abbr: string) => CLUB_COLORS[abbr] ?? "#5a6472";
