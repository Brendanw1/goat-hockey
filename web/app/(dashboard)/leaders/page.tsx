import Link from "next/link";
import { DataDate } from "@/components/DataDate";
import { getBoxSeason, getBoxSeasons, getLeaders, getXg, seasonLabel } from "@/lib/data-hockey";
import BoxBoards from "@/components/BoxBoards";
import { clubColor, clubInk } from "@/lib/data-hockey";
import XgBoards from "@/components/XgBoards";

export const metadata = { title: "Leaderboards" };
export const revalidate = 900;

/** Leaderboards, top to bottom: category tops counted from the league's box
 *  scores (last season and the one in progress); GOAT xG v2 for the
 *  completed 2025-26 season; box-score stats for any season on disk, the
 *  season in progress by default. Three documents with three dates: each
 *  section prints its own. */
export default async function LeadersPage({
  searchParams,
}: {
  searchParams: Promise<{ season?: string; scope?: string; type?: string; bs?: string }>;
}) {
  const params = await searchParams;
  const leaders = await getLeaders();
  const { player, team, gaa_floor } = leaders;
  const xg = await getXg();
  // box-score season: ?bs=<start year>, defaulting to the season in progress.
  // Only a season in the index is accepted, so it cannot name an arbitrary doc.
  const boxIndex = await getBoxSeasons();
  const wanted = Number(params.bs);
  const boxSeason = boxIndex.seasons.some((s) => s.season === wanted) ? wanted : boxIndex.current;
  const box = await getBoxSeason(boxSeason);
  const boxQuery = new URLSearchParams();
  for (const k of ["season", "scope", "type"] as const) if (params[k]) boxQuery.set(k, params[k]);
  const boxHref = (year: number) => {
    const q = new URLSearchParams(boxQuery);
    q.set("bs", String(year));
    return `/leaders?${q.toString()}`;
  };
  const season = params.season === "2025" ? 2025 : 2026;
  const scope = params.scope === "team" ? "team" : "player";

  const keys = Object.keys(scope === "player" ? player : team)
    .filter((k) => k.startsWith(String(season)))
    .sort();
  const activeKey = keys.includes(`${season}_${params.type}`) && params.type
    ? `${season}_${params.type}`
    : keys.includes(`${season}_points`) ? `${season}_points` : keys[0];
  const label = (k: string) => k.slice(5).replace(/_/g, " ");
  const entries = activeKey ? (scope === "player" ? player : team)[activeKey] ?? [] : [];

  const fmt = (v: number) => {
    const k = activeKey ?? "";
    if (k.includes("pctg") || k.includes("percentage")) return v.toFixed(3);
    if (k.includes("time_on_ice")) return `${Math.floor(v / 60)}:${String(Math.round(v % 60)).padStart(2, "0")}`;
    if (k.includes("average") || k.includes("per_game")) return v.toFixed(2);
    return String(v);
  };

  return (
    <div className="py-6 space-y-5">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="font-display text-3xl tracking-wide">LEADERS</h1>
          <p className="text-sm text-text-secondary mt-1">
            {seasonLabel(season)} regular season, counted from the league&apos;s
            box scores. {keys.length} categories.
          </p>
          {/* the league lists of last season are complete; the document's own date is this season's */}
          <DataDate doc={season === 2026 ? leaders : { status: "final", season_start: 2025, through: null }} className="mt-1" />
        </div>
        <div className="flex gap-1 text-xs">
          {[2026, 2025].map((s) => (
            <Link key={s} href={`/leaders?season=${s}&scope=${scope}${params.type ? `&type=${params.type}` : ""}`}
              className={`px-3 py-1.5 rounded border ${season === s ? "border-ice text-ice" : "border-border-subtle text-text-secondary"}`}>
              {s}-{String(s + 1).slice(2)}
            </Link>
          ))}
          <Link href={`/leaders?season=${season}&scope=${scope === "player" ? "team" : "player"}`}
            className={`px-3 py-1.5 rounded border ml-2 ${scope === "team" ? "border-lamp text-lamp" : "border-border-subtle text-text-secondary"}`}>
            {scope === "player" ? "Team leaders" : "Player leaders"}
          </Link>
        </div>
      </header>

      {/* category pills */}
      <div className="flex flex-wrap gap-1.5">
        {keys.map((k) => (
          <Link key={k} href={`/leaders?season=${season}&scope=${scope}&type=${label(k).replace(/ /g, "_")}`}
            className={`px-2.5 py-1 rounded text-xs border capitalize ${
              k === activeKey ? "border-ice text-ice bg-ice/10" : "border-border-subtle text-text-secondary hover:text-text-primary"}`}>
            {label(k)}
          </Link>
        ))}
      </div>

      {scope === "player" ? (
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-2">
          {entries.map((e, i) => {
            const inner = (
              <>
                <span className={`tabular text-sm w-6 text-right ${i === 0 ? "text-lamp font-bold" : i < 3 ? "text-elite" : "text-text-dim"}`}>
                  {i + 1}
                </span>
                <span className="flex-1 min-w-0">
                  <span className="block text-sm truncate">{e.name}</span>
                  <span className="text-[10px] text-text-dim uppercase flex items-center gap-1">
                    {e.pos && <span>{e.pos}</span>}
                    {e.team && (
                      <span className="inline-flex items-center gap-1">
                        <span className="w-3 h-3 rounded-sm inline-flex items-center justify-center text-[7px] font-bold"
                          style={{ background: `${clubColor(e.team)}30`, color: clubInk(e.team) }}>
                          {e.team}
                        </span>
                      </span>
                    )}
                  </span>
                </span>
                <span className="tabular text-lg font-bold text-ice">{fmt(e.value)}</span>
              </>
            );
            const cls = "tile-edge rounded border border-border-subtle bg-surface-2 px-3 py-2 flex items-center gap-3 hover:border-ice transition-colors";
            return e.pid ? (
              <Link key={`${e.pid}-${i}`} href={`/players/${e.pid}`} className={cls}>{inner}</Link>
            ) : (
              <div key={`${e.pid}-${i}`} className={cls}>{inner}</div>
            );
          })}
        </div>
      ) : (
        <div className="tile-edge rounded border border-border-subtle bg-surface-2 divide-y divide-border-subtle max-w-xl">
          {entries.map((e, i) => (
            <div key={`${e.name}-${i}`} className="flex items-center gap-3 px-3 py-2 text-xs">
              <span className={`tabular w-6 text-right ${i === 0 ? "text-lamp font-bold" : "text-text-dim"}`}>{i + 1}</span>
              <span className="flex-1 capitalize">{e.name.replace(/_/g, " ")}</span>
              <span className="tabular font-bold text-ice">{fmt(e.value)}</span>
            </div>
          ))}
        </div>
      )}

      <p className="text-[10px] text-text-dim">
        Top 50 in each category. The chip is the player&apos;s latest club that season. Goals-against average needs{" "}
        {gaa_floor ?? 25} games over a full season, scaled to the games played so far. Time on ice is minutes per game.
      </p>

      {/* GOAT xG boards: our own model (§12); rates per even-strength minute (§31) */}
      <section className="pt-4 space-y-3">
        <header className="flex flex-wrap items-end justify-between gap-2">
          <div>
            <h2 className="font-display text-xl tracking-wide">{xg.model.name.toUpperCase()}</h2>
            <p className="text-[11px] text-text-secondary mt-0.5 max-w-2xl">
              {xg.model.spec} — {xg.model.coverage}.
            </p>
            <DataDate doc={xg} className="mt-1" />
          </div>
          <span className="text-[9px] uppercase tracking-widest text-flag border border-flag rounded px-1.5 py-0.5">
            our model
          </span>
        </header>
        <XgBoards players={xg.players} />
      </section>

      {/* Box scores: counted stats for one season, from the league's gamecenter feed */}
      <section className="pt-4 space-y-3">
        <header className="flex flex-wrap items-end justify-between gap-2">
          <div>
            <h2 className="font-display text-xl tracking-wide">
              {box.season}{box.in_progress ? " (in progress)" : ""} — BOX STATS
            </h2>
            <p className="text-[11px] text-text-secondary mt-0.5 max-w-2xl">
              Counted regular-season stats from the league&apos;s gamecenter boxscores: {box.n_games.toLocaleString()} games,
              {" "}{box.n_player_games.toLocaleString()} player-games. The playoffs are not counted.
              {box.in_progress ? " Totals grow with the season; they are not prorated." : ""}
            </p>
            <DataDate doc={box} className="mt-1" />
          </div>
          <span className="text-[9px] uppercase tracking-widest text-text-dim border border-border-subtle rounded px-1.5 py-0.5">
            league feed
          </span>
        </header>
        <div className="flex flex-wrap gap-1">
          {boxIndex.seasons.map((s) => (
            <Link key={s.season} href={boxHref(s.season)}
              className={`px-2 py-1 rounded text-[10px] border transition-colors ${
                s.season === boxSeason ? "border-ice text-ice bg-ice/10" : "border-border-subtle text-text-secondary hover:text-text-primary"}`}>
              {s.label}
            </Link>
          ))}
        </div>
        <BoxBoards skaters={box.skaters} goalies={box.goalies}
          caption={`Players appear after ${box.min_gp} games. Select a column to rank by it.`} />
      </section>
    </div>
  );
}
