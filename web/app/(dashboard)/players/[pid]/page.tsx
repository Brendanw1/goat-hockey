import Link from "next/link";
import { notFound } from "next/navigation";
import { ShotMap } from "@/components/ShotMap";
import { clubColor, getPlayers, getShots } from "@/lib/data-hockey";

export const revalidate = 900;

const IN = (inches: number | null) =>
  inches ? `${Math.floor(inches / 12)}'${inches % 12}"` : "—";

export default async function PlayerPage({ params }: { params: Promise<{ pid: string }> }) {
  const { pid } = await params;
  const [{ players }, { games, shots }] = await Promise.all([getPlayers(), getShots()]);
  const p = players.find((x) => String(x.pid) === pid);
  if (!p) notFound();

  const myShots = shots.filter((s) => s.pid === Number(pid));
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
          style={{ background: `${clubColor(p.team ?? "")}22`, color: clubColor(p.team ?? "") }}>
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
        </div>
        {p.team && (
          <Link href={`/teams/${p.team}`} className="text-xs text-ice hover:underline">team page →</Link>
        )}
      </header>

      {/* usage tiles */}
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
                <span className="tabular text-sm">{r.value}</span>
              </Link>
            ))}
          </div>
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

      {/* personal shot map */}
      {myShots.length > 0 && (
        <section>
          <h2 className="font-display text-xl mb-1">Shot map — pilot games</h2>
          <p className="text-xs text-text-dim mb-2">
            {myShots.length} shots in the {new Set(myShots.map((s) => s.g)).size} games currently
            in the shot-map pilot (full-season map lands with the plays backfill).
          </p>
          <ShotMap shots={myShots} teamFilter={null} typeFilter={null} />
        </section>
      )}
    </div>
  );
}

function Tile({ label, value, tone }: { label: string; value: string; tone?: "elite" }) {
  return (
    <div className="scanlines tile-edge rounded border border-border-subtle bg-surface-2 p-2.5 text-center">
      <div className="tabular text-xl font-bold" style={{ color: tone === "elite" ? "var(--color-elite)" : "var(--color-text-primary)" }}>
        {value}
      </div>
      <div className="text-[9px] text-text-dim uppercase tracking-widest mt-0.5">{label}</div>
    </div>
  );
}
