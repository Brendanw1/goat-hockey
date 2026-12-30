import Link from "next/link";
import { notFound } from "next/navigation";
import { DataDate } from "@/components/DataDate";
import { clubColor, clubInk, getGames, getSeasonGames, getTeams, shortDate } from "@/lib/data-hockey";

export const revalidate = 300;

/** A finished game's final score. An id resolves against the season's results
 *  (games.json, rebuilt nightly from the league's files) or, failing that, the
 *  league's own list of finished games. */
export default async function GamePage({ params }: { params: Promise<{ gid: string }> }) {
  const { gid } = await params;
  const id = Number(gid);
  const [games, teams, live] = await Promise.all([getGames(), getTeams(), getSeasonGames().catch(() => null)]);
  const game = games.games.find((g) => g.id === id) ?? live?.games.find((g) => g.id === id) ?? null;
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
            <div className="text-[10px] text-text-dim tabular mt-1">{shortDate(game.date)}</div>
          </div>
          <TeamSide abbr={game.home} name={home?.name ?? game.home} score={game.hs} won={game.hs > game.as} right />
        </div>
      </header>

      <section className="text-xs text-text-dim max-w-2xl space-y-2">
        <DataDate doc={live ?? games} lead="Results on this page · " />
        <p>
          This page is the final score. Shot charts with per-shot expected goals are on
          the {" "}<Link href="/shots" className="text-ice hover:underline">Shots</Link> page.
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
        style={{ background: `${clubColor(abbr)}22`, color: clubInk(abbr) }}>
        {abbr}
      </div>
      <div className="text-xs text-text-secondary">{name}</div>
      <div className="tabular text-4xl font-bold mt-1" style={{ color: won ? "var(--color-pos)" : "var(--color-text-secondary)" }}>
        {score}
      </div>
    </div>
  );
}
