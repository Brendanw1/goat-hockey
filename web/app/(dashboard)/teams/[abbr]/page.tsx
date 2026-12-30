import Link from "next/link";
import { notFound } from "next/navigation";
import { DataDate } from "@/components/DataDate";
import { clubColor, clubInk, getGames, getTeams } from "@/lib/data-hockey";

export const revalidate = 300;

export default async function TeamPage({ params }: { params: Promise<{ abbr: string }> }) {
  const { abbr } = await params;
  const abbrU = abbr.toUpperCase();
  const [teams, games] = await Promise.all([getTeams(), getGames()]);
  const team = teams.rows.find((t) => t.abbr === abbrU);
  if (!team) notFound();
  const mine = games.games.filter((g) => g.home === abbrU || g.away === abbrU).slice(0, 12);

  return (
    <div className="py-6 space-y-6">
      <header className="flex items-center gap-4">
        <div className="w-12 h-12 rounded tile-edge border border-border-default flex items-center justify-center font-display text-xl"
          style={{ background: `${clubColor(abbrU)}22`, color: clubInk(abbrU) }}>
          {abbrU}
        </div>
        <div>
          <h1 className="font-display text-3xl">{team.name}</h1>
          <p className="text-xs text-text-dim mt-0.5">
            {team.conf} · {team.div} · {teams.season}–{String(teams.season + 1).slice(2)}
          </p>
          <DataDate doc={teams} className="mt-1" />
        </div>
      </header>

      {/* stat tiles */}
      <div className="grid grid-cols-3 sm:grid-cols-6 gap-2">
        <Tile label="Points" value={String(team.pts)} tone="elite" />
        <Tile label="Record" value={`${team.w}–${team.l}–${team.otl}`} />
        <Tile label="RW" value={String(team.rw)} />
        <Tile label="ROW" value={String(team.row)} />
        <Tile label="GD" value={`${team.gd > 0 ? "+" : ""}${team.gd}`} tone={team.gd > 0 ? "pos" : team.gd < 0 ? "neg" : undefined} />
        <Tile label="Avg rest" value={`${team.avg_rest.toFixed(1)}d`} tone={team.rest_last10 < 1.9 ? "neg" : undefined} />
      </div>

      <Link href={`/styles?team=${abbrU}`} className="inline-block text-sm text-ice hover:underline">How they play: style against the league →</Link>

      {/* schedule */}
      <section>
        <h2 className="font-display text-xl mb-2">Recent games</h2>
        <div className="tile-edge rounded border border-border-subtle bg-surface-2 divide-y divide-border-subtle">
          {mine.map((g) => {
            const isHome = g.home === abbrU;
            const us = isHome ? g.hs : g.as, them = isHome ? g.as : g.hs;
            const won = us > them;
            return (
              <Link key={g.id} href={`/games/${g.id}`} className="flex items-center gap-3 px-3 py-1.5 text-xs hover:bg-white/[0.03]">
                <span className="tabular w-20 text-text-dim">{g.date}</span>
                <span className="text-text-secondary w-28">{isHome ? "vs" : "@"} {isHome ? g.away : g.home}</span>
                <span className="tabular ml-auto">{us}–{them}</span>
                <span className="uppercase tracking-widest text-[10px] w-8 text-right"
                  style={{ color: won ? "var(--color-pos)" : "var(--color-neg)" }}>
                  {won ? "W" : g.so ? "SOL" : g.ot ? "OTL" : "L"}
                </span>
              </Link>
            );
          })}
        </div>
      </section>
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
      <div className="tabular text-xl font-bold" style={{ color }}>{value}</div>
      <div className="text-[9px] text-text-dim uppercase tracking-widest mt-0.5">{label}</div>
    </div>
  );
}
