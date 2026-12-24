import RankBoard from "@/components/RankBoard";
import { getRankings } from "@/lib/data-hockey";

export const metadata = { title: "Rankings by position and age" };
export const revalidate = 900;

/** Players ranked inside their own position by expected goals per 60 even-strength
 *  minutes, with the rank under the old method beside it (§31). */
export default async function RankingsPage() {
  const doc = await getRankings();
  return (
    <div className="py-6 space-y-5">
      <header>
        <h1 className="font-display text-3xl tracking-wide">RANKINGS</h1>
        <p className="text-sm text-text-secondary mt-1 max-w-3xl">
          Chances a player creates with his own shots, ranked inside his position. Regular season,
          even strength. The &ldquo;was&rdquo; column is where he stood under the old method, which also counted
          power-play, penalty-kill and playoff minutes until December 2026.
        </p>
      </header>
      <RankBoard doc={doc} />
      <section className="grid md:grid-cols-3 gap-4 text-xs text-text-secondary">
        <p>
          <b className="text-text-primary">What it measures.</b> Expected goals (xG) is the number of goals an
          average shooter would score from the same shots. xG / 60 is that total for every 60 minutes at
          even strength.
        </p>
        <p>
          <b className="text-text-primary">What it leaves out.</b> Passing, defending, power plays, missed and
          blocked shots. A low rank here does not mean a poor player, above all for defensemen, so their
          table also shows RAPM: on-ice chances for and against per 82 games, from 2010 to 2026.
        </p>
        <p>
          <b className="text-text-primary">Goalies.</b> Goals saved is expected goals faced minus goals allowed at
          even strength. It moves a lot from season to season, so treat this season&apos;s order as early.
        </p>
      </section>
    </div>
  );
}
