import Link from "next/link";
import { notFound } from "next/navigation";
import { DataDate } from "@/components/DataDate";
import { ShotMap } from "@/components/ShotMap";
import {
  clubColor, clubInk, getClusters, getLeaders, getLinemates, getPlayerShots, getPlayers, getRapm, signed, seasonLabel,
} from "@/lib/data-hockey";

export const revalidate = 900;

const IN = (inches: number | null) =>
  inches ? `${Math.floor(inches / 12)}'${inches % 12}"` : "—";

/** A player's page. Four documents with four dates, each printed where it is used:
 *  the season totals (a finished season), the leaderboard ranks (refreshed nightly),
 *  NHL EDGE (its own seasons), and the player's own shot map (the season's maps). */
export default async function PlayerPage({ params }: { params: Promise<{ pid: string }> }) {
  const { pid } = await params;
  const playersDoc = await getPlayers();
  const { players } = playersDoc;
  const pidNum = Number(pid);
  const p = players.find((x) => String(x.pid) === pid);
  if (!p) notFound();
  // the player's map is filed under their league id; null when the season's maps hold none of their attempts
  const [playerShots, linemates, clusters, rapm, leaders] = await Promise.all([
    p.nhl_pid ? getPlayerShots(p.nhl_pid) : Promise.resolve(null),
    getLinemates(), getClusters(), getRapm(), getLeaders(),
  ]);
  const group = pidNum && clusters
    ? (clusters.defensemen.players.some((c) => c.pid === pidNum)
        ? clusters.defensemen : clusters.forwards)
    : undefined;
  const cp = group?.players.find((c) => c.pid === pidNum);
  const profile = cp && group ? group.profiles[String(cp.cluster)] : null;
  // model rows carry both ids; the page is keyed by the player-page id
  const rapmP = rapm?.players.find((x) => x.pid === pidNum);
  const normKey = (p.name || "").toLowerCase().replace(/[.\-]/g, " ").replace(/[\u0300-\u036f]/g, "").split(/\s+/).join(" ").trim();
  // by id first: two players can share a name (the two Elias Petterssons)
  const lm = linemates.by_pid ? linemates.by_pid[pid] : linemates.players[normKey];

  const leaderCats = Object.entries(p.leaders ?? {})
    .sort((a, b) => a[1].rank - b[1].rank)
    .slice(0, 6);
  const u = p.usage;
  const toiBars = p.game_toi ?? [];
  const maxToi = Math.max(1, ...toiBars.map(([, m]) => m));

  return (
    <div className="py-6 space-y-6">
      {/* header */}
      <header className="flex flex-wrap items-center gap-4">
        <div className="w-14 h-14 rounded tile-edge border border-border-default flex items-center justify-center font-display text-xl"
          style={{ background: `${clubColor(p.team ?? "")}22`, color: clubInk(p.team ?? "") }}>
          {p.team ?? "—"}
        </div>
        <div className="flex-1 min-w-0">
          <h1 className="font-display text-3xl">{p.name}</h1>
          <p className="text-xs text-text-dim mt-0.5 flex flex-wrap gap-x-3">
            {p.pos && <span>{p.pos}</span>}
            {p.shoots && <span>{p.shoots === "L" ? "Left" : p.shoots === "R" ? "Right" : ""} shot/catch</span>}
            {p.age && <span>{p.age} yrs</span>}
            <span>{IN(p.h)}, {p.w ?? "—"} lbs</span>
            {p.birthplace && <span>{p.birthplace}</span>}
          </p>
          <DataDate doc={playersDoc} className="mt-1" />
        </div>
        {p.team && (
          <Link href={`/teams/${p.team}`} className="text-xs text-ice hover:underline">team page →</Link>
        )}
      </header>

      {/* usage tiles */}
      {u.games === 0 && (
        <p className="text-xs text-text-dim">No NHL ice time in 2025-26, the season these totals cover.</p>
      )}
      <div className="grid grid-cols-3 sm:grid-cols-6 gap-2">
        <Tile label="Games" value={String(u.games)} />
        <Tile label="TOI (min)" value={u.toi_min.toLocaleString()} tone="elite" />
        <Tile label="TOI / game" value={u.toi_pg ? u.toi_pg.toFixed(1) : "—"} />
        <Tile label="Shifts" value={String(u.shifts)} />
        <Tile label="Shifts / game" value={u.shift_pg ? u.shift_pg.toFixed(1) : "—"} />
        <Tile label="Avg shift" value={`${u.avg_shift_s}s`} />
      </div>

      {/* leaderboard appearances */}
      {leaderCats.length > 0 && (
        <section>
          <h2 className="font-display text-xl mb-2">
            Leaderboard appearances <Link href="/leaders" className="text-xs text-ice hover:underline font-sans">all boards →</Link>
          </h2>
          <div className="flex flex-wrap gap-2">
            {leaderCats.map(([cat, r]) => (
              <Link key={cat} href={`/leaders?season=${cat.slice(0, 4)}&scope=player&type=${cat.slice(5).replace(/_/g, "_")}`}
                className="tile-edge rounded border border-border-subtle bg-surface-2 px-3 py-2 flex items-center gap-3 hover:border-ice transition-colors">
                <span className={`tabular font-bold ${r.rank <= 3 ? "text-lamp" : "text-elite"}`}>#{r.rank}</span>
                <span className="text-xs capitalize text-text-secondary">{cat.slice(5).replace(/_/g, " ")}</span>
                <span className="text-[10px] text-text-dim">{seasonLabel(Number(cat.slice(0, 4)))}</span>
                <span className="tabular text-sm">{r.value}</span>
              </Link>
            ))}
          </div>
          <DataDate doc={leaders} lead="Ranks on the league&apos;s boards · " className="mt-2" />
        </section>
      )}

      {/* TOI bars */}
      {toiBars.length > 0 && (
        <section>
          <h2 className="font-display text-xl mb-1">Time on ice, recent games</h2>
          <p className="text-xs text-text-dim mb-2">
            Minutes per game, last {toiBars.length} (2025-26 season, league shiftcharts).
          </p>
          <div className="tile-edge rounded border border-border-subtle bg-surface-2 p-3">
            <div className="flex items-end gap-1 h-24">
              {toiBars.map(([g, m]) => (
                <div key={g} className="flex-1 rounded-t min-w-[3px] relative group"
                  style={{ height: `${(m / maxToi) * 100}%`, background: "var(--color-ice)", opacity: 0.85 }}>
                  <span className="absolute -top-5 left-1/2 -translate-x-1/2 text-[9px] tabular text-text-dim opacity-0 group-hover:opacity-100 whitespace-nowrap">
                    {m}m
                  </span>
                </div>
              ))}
            </div>
          </div>
        </section>
      )}

      {(cp || rapmP) && (
        <section>
          <h2 className="font-display text-xl mb-1">Model output</h2>
          {cp && (
            <p className="text-xs text-text-secondary mb-1">
              Closest style group{" "}
              <span className="text-flag font-bold">
                {profile ? profile.top.filter((t) => t.feature !== "rush/60").map((t) => `${t.feature} ${t.dir}`).join(" · ") : `group ${cp.cluster}`}
              </span>
              {" "}— {group === clusters?.forwards ? "forward" : "defensemen"} group {cp.cluster + 1} of {group?.kmeans_k}
              <span className="text-text-dim"> (2025-26; descriptive only. The groups are not well separated, so this is a label, not a finding — Methods, §15)</span>
            </p>
          )}
          {rapmP && (
            <p className="text-xs text-text-secondary mt-1">
              RAPM{" "}
              <span className={`font-bold tabular ${rapmP.off82 >= 0 ? "text-pos" : "text-neg"}`}>{signed(rapmP.off82)}</span>
              <span className="text-text-dim"> created · </span>
              <span className={`font-bold tabular ${rapmP.def82 != null && rapmP.def82 <= 0 ? "text-pos" : "text-neg"}`}>{signed(rapmP.def82)}</span>
              <span className="text-text-dim"> allowed, per 82 games</span>
              <span className="text-text-dim"> — expected goals while on ice relative to the average player, so less
              allowed is better. Pooled 2010-26 at five-on-five; the allowed figure is the less stable of
              the two (Methods, §24).</span>
            </p>
          )}
        </section>
      )}
      {/* on-ice impact descriptives */}
      {p.impact && (
        <section>
          <h2 className="font-display text-xl mb-1">On-ice impact</h2>
          <p className="text-xs text-text-dim mb-2">
            Shot attempts and goals with him on the ice, 2025-26 regular season, all 1,312 games (league
            play-by-play). The xG share is the scraped external model (fastRhockey/hockeyR), not GOAT xG.{" "}
            {p.impact.on_toi_min < 300 ? "⚠ small sample — treat as descriptive only." : ""}
          </p>
          <div className="grid grid-cols-3 sm:grid-cols-6 gap-2">
            <Tile label="CF%" value={p.impact.cf_pct ? `${p.impact.cf_pct}%` : "—"} tone={p.impact.cf_pct && p.impact.cf_pct > 50 ? "pos" : "neg"} />
            <Tile label="GF%" value={p.impact.gf_pct ? `${p.impact.gf_pct}%` : "—"} tone={p.impact.gf_pct && p.impact.gf_pct > 50 ? "pos" : "neg"} />
            <Tile label="xG share" value={p.impact.xg_share ? `${p.impact.xg_share}%` : "—"} />
            <Tile label="CF" value={String(p.impact.cf)} />
            <Tile label="CA" value={String(p.impact.ca)} />
            <Tile label="On-ice TOI" value={`${p.impact.on_toi_min}m`} />
          </div>
          {p.impact.ixg != null && (
            <div className="mt-2">
              <p className="text-[10px] text-text-dim mb-1.5 uppercase tracking-widest">
                GOAT xG v2 — own shots on goal at even strength, 2025-26 regular season ({p.impact.ixg_attempts ?? 0})
              </p>
              <div className="grid grid-cols-3 gap-2">
                <Tile label="ixG" value={String(p.impact.ixg)} />
                <Tile label="ixG / 60" value={p.impact.ixg60 != null ? String(p.impact.ixg60) : "—"} />
                <Tile label="G − ixG" value={String(p.impact.gf_minus_ixg ?? 0)}
                  tone={(p.impact.gf_minus_ixg ?? 0) > 0 ? "pos" : (p.impact.gf_minus_ixg ?? 0) < 0 ? "neg" : undefined} />
              </div>
            </div>
          )}
        </section>
      )}

      {/* skating speed (NHL EDGE) */}
      {p.edge && Object.keys(p.edge).length > 0 && (
        <section>
          <h2 className="font-display text-xl mb-1">Skating speed <span className="text-[10px] text-text-dim font-sans uppercase tracking-widest">NHL EDGE</span></h2>
          <p className="text-xs text-text-dim mb-2">
            League-tracked skating metrics, regular season,{" "}
            {(() => {
              const s = Object.keys(p.edge ?? {}).sort();
              return `${seasonLabel(Number(s[0]))} to ${seasonLabel(Number(s[s.length - 1]))}`;
            })()}. Percentiles against all NHL skaters.
          </p>
          {(() => {
            const seasons = Object.keys(p.edge).sort().reverse();
            const season = seasons[0];
            const e = p.edge[season];
            if (!e) return null;
            return (
              <div className="space-y-2">
                <div className="grid grid-cols-2 sm:grid-cols-5 gap-2">
                  <Tile label="Top speed" value={e.speed_max_mph ? `${e.speed_max_mph.toFixed(1)} mph` : "—"}
                    tone={e.speed_pct != null && e.speed_pct >= 0.9 ? "elite" : undefined} />
                  <Tile label="Speed pct" value={e.speed_pct != null ? `${Math.round(e.speed_pct * 100)}th` : "—"} />
                  <Tile label="Bursts 20+ mph" value={e.bursts_20plus != null ? String(e.bursts_20plus) : "—"}
                    tone={e.bursts_pct != null && e.bursts_pct >= 0.9 ? "elite" : undefined} />
                  <Tile label="Distance" value={e.distance_mi ? `${Math.round(e.distance_mi)} mi` : "—"} />
                  <Tile label="Top shot" value={e.top_shot_mph ? `${e.top_shot_mph.toFixed(1)} mph` : "—"} />
                </div>
                {e.speed_game && (
                  <p className="text-[10px] text-text-dim">
                    {season}-{String(Number(season) + 1).slice(2)} · top speed recorded {e.speed_game}
                    {e.distance_pct != null ? ` · distance ${Math.round(e.distance_pct * 100)}th percentile` : ""}
                  </p>
                )}
                {seasons.length > 1 && (
                  <p className="text-[10px] text-text-dim">Also available: {seasons.slice(1).join(", ")}</p>
                )}
              </div>
            );
          })()}
        </section>
      )}

      {/* linemates + period usage */}
      <div className="grid lg:grid-cols-2 gap-6">
        {lm && lm.linemates.length > 0 && (
          <section>
            <h2 className="font-display text-xl mb-1">
              Top linemates <Link href="/lines" className="text-xs text-ice hover:underline font-sans">line combos →</Link>
            </h2>
            <p className="text-xs text-text-dim mb-2">Shared on-ice time, {linemates.season.split("(")[0].trim()}.</p>
            <div className="tile-edge rounded border border-border-subtle bg-surface-2 divide-y divide-border-subtle">
              {lm.linemates.map((m) => {
                const max = lm.linemates[0].toi_min;
                return (
                  <div key={m.name} className="px-3 py-2">
                    <div className="flex items-center justify-between text-xs">
                      <span>{m.name.replace(/\b\w/g, (c) => c.toUpperCase())}</span>
                      <span className="tabular text-ice font-bold">{m.toi_min.toLocaleString()} min</span>
                    </div>
                    <div className="mt-1 h-1.5 rounded-full bg-white/[0.04] overflow-hidden">
                      <div className="h-full rounded-full" style={{ width: `${(m.toi_min / max) * 100}%`, background: "var(--color-ice)", opacity: 0.75 }} />
                    </div>
                  </div>
                );
              })}
            </div>
          </section>
        )}
        {lm && Object.keys(lm.toi_by_period).length > 0 && (
          <section>
            <h2 className="font-display text-xl mb-1">TOI by period</h2>
            <p className="text-xs text-text-dim mb-2">Full season + playoffs, minutes.</p>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
              {Object.entries(lm.toi_by_period).map(([k, v]) => (
                <div key={k} className="scanlines tile-edge rounded border border-border-subtle bg-surface-2 p-2.5 text-center">
                  <div className="tabular text-xl font-bold text-ice">{v}</div>
                  <div className="text-[9px] text-text-dim uppercase tracking-widest mt-0.5">
                    {k === "p1" ? "1st" : k === "p2" ? "2nd" : k === "p3" ? "3rd" : k === "p4" ? "OT" : k.toUpperCase()}
                  </div>
                </div>
              ))}
            </div>
          </section>
        )}
      </div>

      {/* personal shot map: every attempt of theirs in the season's maps, built on 2026-12-30 in
          place of a two-game pilot (the owner's ruling) */}
      {playerShots && playerShots.shots.length > 0 && (
        <section>
          <h2 className="font-display text-xl mb-1">Shot map</h2>
          <p className="text-xs text-text-dim mb-1">
            {playerShots.shots.length} attempts in {new Set(playerShots.shots.map((s) => s.g)).size} games,{" "}
            {playerShots.season_start ? `${seasonLabel(playerShots.season_start)} regular season` : "the season on the map"}.
            {" "}A goal is a gold ring and a blocked shot a hollow mark; hex colour is a distance band, not xG.
          </p>
          <DataDate doc={playerShots} className="mb-2" />
          <ShotMap shots={playerShots.shots} teamFilter={null} typeFilter={null} />
        </section>
      )}
    </div>
  );
}

function Tile({ label, value, tone }: { label: string; value: string; tone?: "pos" | "neg" | "elite" }) {
  const color = tone === "pos" ? "var(--color-pos)"
    : tone === "neg" ? "var(--color-neg)"
    : tone === "elite" ? "var(--color-elite)"
    : "var(--color-text-primary)";
  return (
    <div className="scanlines tile-edge rounded border border-border-subtle bg-surface-2 p-2.5 text-center">
      <div className="tabular text-xl font-bold" style={{ color }}>
        {value}
      </div>
      <div className="text-[9px] text-text-dim uppercase tracking-widest mt-0.5">{label}</div>
    </div>
  );
}
