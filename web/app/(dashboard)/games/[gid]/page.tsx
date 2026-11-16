import Link from "next/link";
import { notFound } from "next/navigation";
import { clubColor, getGames, getTeams } from "@/lib/data-hockey";

export const revalidate = 300;

/** Game report v1: the finals-only scoreboard, upgraded automatically when
 *  the plays pull lands (shot feed, Corsi run chart) — §2 gates that. */
export default async function GamePage({ params }: { params: Promise<{ gid: string }> }) {
  const { gid } = await params;
  const [games, teams] = await Promise.all([getGames(), getTeams()]);
  const game = games.games.find((g) => g.id === Number(gid));
  if (!game) notFound();
  const home = teams.rows.find((t) => t.abbr === game.home);
  const away = teams.rows.find((t) => t.abbr === game.away);

  return (
    <div className="py-6 space-y-6">
      <p className="text-xs text-text-dim">
        <Link href="/" className="hover:text-ice">← hub</Link>
      </p>

      {/* scoreboard */}
      <header className="scanlines tile-edge rounded-lg border border-border-default bg-surface-1 p-8">
        <div className="grid grid-cols-[1fr_auto_1fr] items-center gap-6 max-w-lg mx-auto">
          <TeamSide abbr={game.away} name={away?.name ?? game.away} score={game.as} won={game.as > game.hs} />
          <div className="text-center">
            <div className="font-display text-4xl text-text-dim">FINAL</div>
            <div className="text-[10px] uppercase tracking-widest text-flag mt-1 h-4">
              {game.so ? "SHOOTOUT" : game.ot ? "OVERTIME" : "REG"}
            </div>
            <div className="text-[10px] text-text-dim tabular mt-1">{game.date}</div>
          </div>
          <TeamSide abbr={game.home} name={home?.name ?? game.home} score={game.hs} won={game.hs > game.as} right />
        </div>
      </header>

      <section className="text-xs text-text-dim max-w-2xl">
        <p>
          Play-by-play for this game arrives with the plays backfill (2010+ coverage, in harvest).
          When §2 passes — plays-derived Corsi matching Natural Stat Trick — this page grows a shot
          feed, Corsi run chart, and strength-state breakdowns. Nothing renders before its gate.
        </p>
      </section>
    </div>
  );
}

function TeamSide({ abbr, name, score, won, right }: {
  abbr: string; name: string | undefined; score: number; won: boolean; right?: boolean;
}) {
  return (
    <div className={`flex flex-col ${right ? "items-end text-right" : "items-start"}`}>
      <div className="w-10 h-10 rounded tile-edge border border-border-default flex items-center justify-center font-display text-lg mb-1"
        style={{ background: `${clubColor(abbr)}22`, color: clubColor(abbr) }}>
        {abbr}
      </div>
      <div className="text-xs text-text-secondary">{name}</div>
      <div className="tabular text-4xl font-bold mt-1" style={{ color: won ? "var(--color-pos)" : "var(--color-text-secondary)" }}>
        {score}
      </div>
    </div>
  );
}
