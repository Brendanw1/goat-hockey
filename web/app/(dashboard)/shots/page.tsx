import Link from "next/link";
import { DataDate } from "@/components/DataDate";
import { ShotMap } from "@/components/ShotMap";
import { getGameShots, getShotsIndex } from "@/lib/data-hockey";
import { clubColor } from "@/lib/data-hockey";

export const metadata = { title: "Shot maps — rink-accurate, ice-tilt" };
export const revalidate = 600;

/** Flagship viz: rink-accurate shot maps in flat + ice-tilt view: every regular-season
 *  game of 2025-26. Every coordinate passed the §8 normalization gauntlet. The index
 *  carries the data date for itself and for every per-game map. */
export default async function ShotsPage({
  searchParams,
}: {
  searchParams: Promise<{ game?: string; team?: string; type?: string }>;
}) {
  const params = await searchParams;
  const index = await getShotsIndex();
  const { games, source, validation } = index;
  const gid = Number(params.game ?? games[games.length - 1]?.id);
  const game = games.find((g) => g.id === gid) ?? games[games.length - 1];
  const gameShots = await getGameShots(String(game.id));
  const teams = [...new Set(gameShots.map((s) => s.t))];
  const teamFilter = params.team && teams.includes(params.team) ? params.team : null;
  const types = ["goal", "sog", "miss", "block"];
  const typeFilter = params.type && types.includes(params.type) ? params.type : null;

  const byType = (ty: string) => gameShots.filter((s) => s.ty === ty).length;
  const topShooter = (() => {
    const c = new Map<string, number>();
    for (const s of gameShots) if (s.s) c.set(s.s, (c.get(s.s) ?? 0) + 1);
    return [...c.entries()].sort((a, b) => b[1] - a[1]).slice(0, 3);
  })();

  return (
    <div className="py-6 space-y-5">
      <header>
        <h1 className="font-display text-3xl tracking-wide">SHOT MAPS</h1>
        <p className="text-sm text-text-secondary mt-1 max-w-3xl">
          Rink-accurate shot locations from league play-by-play — every shot normalized to
          attack the right net (§8: per-period direction inferred from offensive-zone event
          signs; verified unanimous). Toggle <span className="text-ice">Ice-tilt</span> for the
          broadcast angle.
        </p>
        <p className="text-[11px] text-flag mt-1">{validation.note}</p>
        <DataDate doc={index} lead={`${games.length.toLocaleString()} regular-season games · `} className="mt-1" />
        <p className="text-[10px] text-text-dim mt-1" title={source}>source: {source.slice(0, 96)}…</p>
      </header>

      {/* game selector */}
      <div className="flex flex-wrap gap-1.5">
        {games.slice(-14).reverse().map((g) => (
          <Link key={g.id} href={`/shots?game=${g.id}${teamFilter ? `&team=${teamFilter}` : ""}${typeFilter ? `&type=${typeFilter}` : ""}`}
            className={`px-3 py-1.5 rounded text-xs border tabular ${
              g.id === game?.id ? "border-ice text-ice bg-ice/10" : "border-border-subtle text-text-secondary hover:text-text-primary"
            }`}>
            {g.date} · {g.away}@{g.home}
          </Link>
        ))}
      </div>

      {/* game summary strip */}
      {game && (
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-2">
          <Mini label="Goals" value={String(byType("goal"))} tone="pos" />
          <Mini label="On goal" value={String(byType("sog"))} />
          <Mini label="Missed" value={String(byType("miss"))} />
          <Mini label="Blocked" value={String(byType("block"))} />
          <Mini label="Top shooter" value={topShooter[0]?.[1] ? `${topShooter[0][0]} (${topShooter[0][1]})` : "—"} small />
        </div>
      )}

      {/* team filter pills */}
      <div className="flex gap-1.5 text-xs">
        <Link href={`/shots?game=${gid}${typeFilter ? `&type=${typeFilter}` : ""}`}
          className={`px-3 py-1.5 rounded border ${!teamFilter ? "border-ice text-ice" : "border-border-subtle text-text-secondary"}`}>
          Both teams
        </Link>
        {teams.map((t) => (
          <Link key={t} href={`/shots?game=${gid}&team=${t}${typeFilter ? `&type=${typeFilter}` : ""}`}
            className={`px-3 py-1.5 rounded border inline-flex items-center gap-1.5 ${
              teamFilter === t ? "border-ice text-ice bg-ice/10" : "border-border-subtle text-text-secondary"
            }`}>
            <span className="w-2 h-2 rounded-sm" style={{ background: clubColor(t) }} />
            {t}
          </Link>
        ))}
        <span className="mx-1 text-border-subtle">|</span>
        {types.map((ty) => (
          <Link key={ty} href={`/shots?game=${gid}${teamFilter ? `&team=${teamFilter}` : ""}&type=${ty}`}
            className={`px-3 py-1.5 rounded border capitalize ${
              typeFilter === ty ? "border-lamp text-lamp" : "border-border-subtle text-text-secondary"
            }`}>
            {ty}
          </Link>
        ))}
        {typeFilter && (
          <Link href={`/shots?game=${gid}${teamFilter ? `&team=${teamFilter}` : ""}`}
            className="px-3 py-1.5 rounded border border-border-subtle text-text-dim hover:text-text-primary">
            × clear
          </Link>
        )}
      </div>

      {game && <ShotMap shots={gameShots} teamFilter={teamFilter} typeFilter={typeFilter} homeTeam={game.home} awayTeam={game.away} />}
    </div>
  );
}

function Mini({ label, value, tone, small }: { label: string; value: string; tone?: "pos"; small?: boolean }) {
  return (
    <div className="scanlines tile-edge rounded border border-border-subtle bg-surface-2 p-2.5 text-center">
      <div className={`tabular ${small ? "text-xs" : "text-xl"} font-bold`}
        style={{ color: tone === "pos" ? "var(--color-pos)" : "var(--color-text-primary)" }}>
        {value}
      </div>
      <div className="text-[9px] text-text-dim uppercase tracking-widest mt-0.5">{label}</div>
    </div>
  );
}
