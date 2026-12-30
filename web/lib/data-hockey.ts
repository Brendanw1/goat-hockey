/**
 * Server-side fetchers for the hockey surfaces. The docs are baked to
 * hockey_mart/data/export/web/ and mirrored to R2; r2.ts reads R2 in
 * production and the local export dir when USE_LOCAL_DATA=true.
 * Every number is a raw mart value or a plain rate; provenance lives in
 * meta.json.validation, stamped by pipeline/hockey_export.py.
 */
import { cache } from "react";

import type { ShotRow } from "./clubs";
export type { ShotRow } from "./clubs";
export { clubColor, clubInk } from "./clubs";

// §17 deployment: docs are mirrored to R2 (hockey/ prefix, .json.gz keys);
// USE_LOCAL_DATA=true reads the same local dir for dev (r2.ts handles both).
import { fetchGzippedJson } from "./r2";
// The data date on every document (pipeline/docstamp.py writes it; dates.ts words it)
export { seasonLabel, shortDate, type Stamp } from "./dates";
import type { Stamp } from "./dates";
const readDoc = (async (name: string): Promise<unknown> => {
  // R2 in prod; the local export dir when USE_LOCAL_DATA=true (r2.ts owns
  // both modes — keys are the .json.gz mirrors from hockey_mart/r2_sync.py)
  const doc = await fetchGzippedJson(`${name}.gz`);
  if (doc === null) throw new Error(`doc not found on R2: ${name}`);
  return doc;
});

/** "2026-12-22" -> "December 22"; a doc baked before dates were stamped has none. */
export const dayLabel = (iso: string | undefined) =>
  iso ? new Date(`${iso}T12:00:00Z`).toLocaleDateString("en-US", { month: "long", day: "numeric", timeZone: "UTC" }) : "an unknown date";

export type Meta = Stamp & {
  asof: string; season: number; through?: string; seasons: number[];
  validation: Record<string, string>;
  note: string;
};
export const getMeta = cache(async () => (await readDoc("meta.json")) as Meta);

export type EraRow = {
  season: number; label: string; gp: number; gpg: number;
  home_win_pct: number; home_pts_share: number;
  ot_rate: number; so_rate: number; tie_rate: number;
};
export const getEra = cache(async () => (await readDoc("era.json")) as Stamp & { rows: EraRow[] });

export type TeamRow = {
  abbr: string; name: string; id: number; conf: string | null; div: string | null;
  gp: number; w: number; l: number; otl: number; pts: number; rw: number; row: number;
  gf: number; ga: number; gd: number;
  b2b_count: number; avg_rest: number; rest_last10: number;
};
export const getTeams = cache(async () => (await readDoc("teams.json")) as Stamp & { season: number; through?: string; rows: TeamRow[] });

export type GameRow = {
  id: number; date: string; away: string; home: string;
  as: number; hs: number; ot: boolean; so: boolean;
};
export const getGames = cache(async () => (await readDoc("games.json")) as Stamp & { season: number; games: GameRow[] });

export type Read = {
  id: string; title: string; verdict: string | null;
  preregistered: boolean; body: string;
};
export const getReads = cache(async () => (await readDoc("reads.json")) as Stamp & { sections: Read[] });

export type PeriodTeam = {
  team: string; id: number;
  p1_gd: number; p2_gd: number; p3_gd: number;
  p1_gd_pg: number; p2_gd_pg: number; p3_gd_pg: number;
  p1_g_pg: number; p2_g_pg: number; p3_g_pg: number;
};
export type PeriodsDoc = Stamp & {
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
export const getTeamStats = cache(async () => (await readDoc("stats.json")) as Stamp & { season: number; through?: string; teams: TeamStatsRow[] });

export type LeaderEntry = { name: string; value: number; pos?: string; pid?: number; team?: string };
export const getLeaders = cache(async () => (await readDoc("leaders.json")) as Stamp & {
  player: Record<string, LeaderEntry[]>;
  team: Record<string, LeaderEntry[]>;
  through?: string; gaa_floor?: number;
});

export type OddsDoc = Stamp & {
  seasons: string;
  coverage: { games_with_odds: number; games_scored: number; coverage_pct: number;
              vendors: Record<string, number>; avg_total: number | null };
  favorite_overall: { n: number; win_pct: number | null };
  by_season: Record<string, { n: number; fav_win_pct: number }>;
  calibration: Array<{ bucket: string; n: number; fav_win_pct: number; small_n: boolean }>;
  validation: Record<string, string>;
};
export const getOdds = cache(async () => (await readDoc("odds.json")) as OddsDoc);

export type PlayerRow = {
  pid: number; nhl_pid: number | null; name: string; team: string | null;
  pos: string | null; shoots: string | null; h: number | null; w: number | null;
  birth: string | null; birthplace: string | null; age: number | null;
  usage: { games: number; toi_min: number; toi_pg: number | null; shifts: number;
           shift_pg: number | null; avg_shift_s: number; games_covered: number };
  game_toi: Array<[number, number]>;
  leaders: Record<string, { rank: number; value: number }>;
  shots_pilot: number;
  impact?: { cf: number; ca: number; cf_pct: number | null; gf: number; ga: number;
             gf_pct: number | null; xgf: number; xca: number; xg_share: number | null;
             on_toi_min: number;
             ixg?: number; ixg60?: number | null; gf_minus_ixg?: number;
             ixg_attempts?: number };
  edge?: Record<string, { speed_max_mph: number | null; speed_pct: number | null;
             speed_game: string | null; bursts_20plus: number | null; bursts_pct: number | null;
             distance_mi: number | null; distance_pct: number | null; top_shot_mph: number | null;
             gp?: number | null; top_shot_pct?: number | null; oz_ev_pct?: number | null;
             bursts_22?: number | null }>;
};
export type PlayersDoc = Stamp & {
  season: number; coverage: { games_pulled: number; note: string };
  players: PlayerRow[];
};
export const getPlayers = cache(async () => (await readDoc("players.json")) as PlayersDoc);


export type ShotsIndexEntry = { id: number; date: string | null; home: string; away: string; n: number; goals: number };
export type ShotsIndex = Stamp & {
  games: ShotsIndexEntry[];
  season: string;
  source: string;
  validation: Record<string, string>;
};
export const getShotsIndex = cache(async () => (await readDoc("shots_index.json")) as ShotsIndex);

export const getGameShots = cache(async (gid: string) => {
  const doc = await readDoc(`shots/game_${gid}.json`) as { shots: ShotRow[] };
  return doc.shots;
});

/** One player's attempts across the season's maps (pipeline/build_shots_full.py
 *  writes one file per league player id), with the map's own data date. Null
 *  when the player has no file: no attempt in the season's maps, so no map. */
export type PlayerShotsDoc = Stamp & { nhl_pid: number; name: string; shots: ShotRow[] };
export const getPlayerShots = cache(async (nhlPid: number) =>
  (await fetchGzippedJson<PlayerShotsDoc>(`shots_player/${nhlPid}.json.gz`)));


export type LinePair = { a: string; b: string; toi_min: number };
export type LinematePlayer = {
  pid: number | null; team: string;
  toi_by_period: Record<string, number>;
  linemates: Array<{ name: string; toi_min: number }>;
};
export type LinematesDoc = Stamp & {
  season: string; method: string;
  teams: Record<string, LinePair[]>;
  players: Record<string, LinematePlayer>;
  by_pid?: Record<string, LinematePlayer>; // keyed by player-page id; absent in docs built before 2026-12-24
};
export const getLinemates = cache(async () => (await readDoc("linemates.json")) as LinematesDoc);


export type RapmPlayer = {
  nhl_pid: number; pid: number | null; name: string; pos: string | null;
  gp_career: number; off82: number; def82: number | null;
};
export type RapmDoc = Stamp & {
  season: string; design: string; label: string;
  stability: { off_coef: number; def_coef: number; note: string };
  gates: { stability_off: number; yoy: number; mcdavid_rank: number; elite: string };
  players: RapmPlayer[];
};
export const getRapm = cache(async () => (await readDoc("rapm.json")) as RapmDoc);

export type XgBoardRow = {
  pid: number; name: string; team: string | null; pos: string | null;
  toi_min: number; ev_min: number; ixg: number; ixg60: number | null;
  gf_minus_ixg: number; attempts: number;
};
export type XgStatRow = {
  pid: number; name: string; team: string | null; pos: string | null;
  toi_min: number; ev_min: number; games: number; attempts: number; goals: number;
  ixg: number; ixg60: number | null; gf_minus_ixg: number;
  xg_per_att: number; avg_dist_ft: number;
  reb_share: number | null; reb60: number | null;
  rush60: number | null; early_share: number; early60: number | null;
};
export type XgDoc = Stamp & {
  season: string;
  model: { name: string; val_auc: number; spec: string; coverage: string };
  by_ixg: XgBoardRow[]; by_ixg60: XgBoardRow[]; by_finishing: XgBoardRow[];
  players: XgStatRow[];
};
export const getXg = cache(async () => (await readDoc("xg.json")) as XgDoc);

/** §32 player rankings: skaters by chances created per 60 even-strength minute, which is
 *  own xG plus expected first assists. `was` is the rank on own shots alone inside the same
 *  position, the method until 2026-12-29; `lo` and `hi` bound the rank's 80% range over
 *  resampled games. The four passing fields are absent in a doc built before that date.
 *  `off`/`def` are §24 RAPM, pooled over a career. */
export type RankSkater = {
  pid: number | null; name: string; team: string; pos: "C" | "L" | "R" | "D"; age: number | null;
  gp: number; min: number; g: number; xg: number; x60: number; gx: number;
  xa60?: number; c60?: number; lo?: number; hi?: number;
  rk: number; was: number; off: number | null; def: number | null;
};
export type RankGoalie = {
  pid: number | null; name: string; team: string; age: number | null; gp: number;
  sa: number; ga: number; xga: number; gsax: number; sv: number; rk: number;
};
export type RankSeason = Stamp & {
  label: string; through: string; games: number; min_floor: number; shot_floor: number;
  rank_by?: string;
  skaters: RankSkater[]; goalies: RankGoalie[];
};
/** What the ranking adds, and the gate it did not pass. Written by the bake from one
 *  place, so the page cannot describe it differently from the ledger. */
export type RankPassing = {
  section: string; method: string; published: string; basis: string;
  gates: Record<string, string>; p1: string;
};
export type RankDoc = Stamp & {
  generated: string; model: string; passing?: RankPassing;
  seasons: Record<string, RankSeason>;
};
export const getRankings = cache(async () => (await readDoc("rankings.json")) as RankDoc);

export type GarPlayer = {
  nhl_pid: number; pid: number | null; name: string; pos: string | null;
  gp_2025: number; gp_career: number;
  evo: number | null; evd: number | null; ppo: number | null; shd: number | null;
  fac: number | null; pen: number | null; gar82: number;
};
export type GarDoc = {
  season: string; composite: string; display_floor_gp: number;
  weights: Record<string, number>;
  stability: Record<string, number>;
  players: GarPlayer[];
};
export const getGar = cache(async () => (await readDoc("gar.json")) as GarDoc);

export type ClusterPlayer = {
  pid: number; name: string; team: string | null; pos: string | null;
  cluster: number; soft: number[]; hdbscan: number;
  x: number; y: number;
};
export type ClustersDoc = Stamp & {
  season: string; features: string[];
  forwards: { kmeans_k: number; silhouette: number; ari_kmeans: number;
              profiles: Record<string, { n: number; top: Array<{ feature: string; z: number; dir: string }> }>;
              players: ClusterPlayer[] };
  defensemen: { kmeans_k: number; silhouette: number; ari_kmeans: number;
                profiles: Record<string, { n: number; top: Array<{ feature: string; z: number; dir: string }> }>;
                players: ClusterPlayer[] };
};
export const getClusters = cache(async () => (await readDoc("clusters.json")) as ClustersDoc);


export type XgPair = {
  a: string; b: string; toi_min: number; xg60_together: number;
};
export const getLinePairs = cache(async () => (await readDoc("lines_xg.json")) as Stamp & {
  season: string; pairs: XgPair[];
});


/** One season's box-score totals (box_season_<year>.json). nhl_pid is the
 *  league's id; pid is the player page's id, or null when there is no page. */
export type BoxSkater = {
  nhl_pid: number; pid: number | null; name: string; team: string | null; pos: string | null;
  gp: number; goals: number; assists: number; points: number;
  plus_minus: number; pim: number; hits: number; blocks: number; shots: number;
  takeaways: number; giveaways: number; pp_goals: number; toi_min: number;
};
export type BoxGoalie = {
  nhl_pid: number; pid: number | null; name: string; team: string | null;
  gp: number; wins: number; saves: number; shots_against: number; ga: number;
  toi_min: number; save_pctg: number | null; gaa: number | null;
};
export type BoxSeasonDoc = Stamp & {
  season: string; in_progress: boolean; n_games: number; n_player_games: number; min_gp: number;
  skaters: BoxSkater[]; goalies: BoxGoalie[];
};
export type BoxSeasonsDoc = Stamp & {
  current: number;
  seasons: { season: number; label: string; in_progress: boolean; n_games: number;
             through?: string | null; status?: string;
             skaters: number; goalies: number; linked: number }[];
};
export const getBoxSeasons = cache(async () => (await readDoc("box_seasons.json")) as BoxSeasonsDoc);
export const getBoxSeason = cache(async (season: number) =>
  (await readDoc(`box_season_${season}.json`)) as BoxSeasonDoc);

/** Finished games of the season in progress, oldest first (league feed). */
export type SeasonGame = { id: number; date: string; home: string; away: string;
                           hs: number; as: number; ot: boolean; so: boolean };
export type SeasonGamesDoc = Stamp & { season: string; generated: string; games: SeasonGame[] };
export const getSeasonGames = cache(async () => (await readDoc("season_games.json")) as SeasonGamesDoc);

/** +9.07, -2.4, — when null: one format for every signed stat on the site. */
export const signed = (v: number | null | undefined) =>
  v == null ? "—" : v > 0 ? `+${v}` : String(v);

/** §26 + §28 team and coach style. Six traits, road games, 2010-11 on. */
export type StyleTrait = { k: string; label: string; unit: string; desc: string; r: number; rel: number; move: number };
export type StyleRow = {
  s: number; t: string; gp: number; main: string; bench: [string, number][];
  v: number[]; z: number[]; lo: number[]; hi: number[]; dz: number[] | null;
};
export type StyleDoc = Stamp & {
  generated: string; seasons: number[]; names: Record<string, string>; traits: StyleTrait[];
  league: Record<string, { avg: number[]; sd: number[] }>; rows: StyleRow[];
  moves: { coach: string; old: string; new: string; s0: number; s1: number; pct: number }[];
  tests: {
    median_r: number; match: number; coach_b: number; coach_ci: number[]; changes: number; pairs: number;
    move_pct: number; move_p: number; moves: number; similar: number;
  };
};
export const getStyles = cache(async () => (await readDoc("fingerprints.json")) as StyleDoc);
