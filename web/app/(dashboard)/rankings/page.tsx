import RankBoard from "@/components/RankBoard";
import { DataDate } from "@/components/DataDate";
import { getRankings } from "@/lib/data-hockey";

export const metadata = { title: "Rankings by chances created, position and age" };
export const revalidate = 900;

/** Skaters ranked inside their own position by chances created per 60 even-strength minute:
 *  own expected goals plus expected first assists (ledger §32). `was` is the rank on own
 *  shots alone, the method until 2026-12-29. The ranking missed one of its five registered
 *  tests and is published on the owner's ruling; the document carries the verdict, and the
 *  page prints it from there. */
export default async function RankingsPage() {
  const doc = await getRankings();
  const p = doc.passing;
  const failed = p ? Object.entries(p.gates).filter(([, mark]) => mark !== "PASS") : [];
  return (
    <div className="py-6 space-y-5">
      <header>
        <h1 className="font-display text-3xl tracking-wide">RANKINGS</h1>
        <p className="text-sm text-text-secondary mt-1 max-w-3xl">
          Chances a player creates at even strength, with his own shots and with his first pass,
          ranked inside his position. Regular season. The &ldquo;was&rdquo; column is where he stood
          on his own shots alone, the method until 29 December 2026.
        </p>
        {/* the season in progress, and why its date stands still: the document's own caveat */}
        <DataDate doc={doc} className="mt-1" />
      </header>

      {p && failed.length > 0 && (
        <p className="text-xs max-w-3xl rounded border border-border-subtle bg-surface-2 px-3 py-2">
          <span className="font-bold uppercase tracking-widest text-[10px] text-flag">One test missed its mark. </span>
          Five tests were written down before any number was computed (ledger {p.section}). Four passed:
          the estimate, the ranking, a second test on his team&apos;s goals, and the on-ice check. The count
          check did not: {p.p1}. The league changed the assists on 9 goals of 2026-27 after the
          play-by-play was pulled; its box scores are right. By the rule written first, nothing ships.
          It is published by {p.basis} of {p.published}, with that stated here.
        </p>
      )}

      <RankBoard doc={doc} />
      <section className="grid md:grid-cols-3 gap-4 text-xs text-text-secondary">
        <p>
          <b className="text-text-primary">What it measures.</b> Expected goals (xG) is the number of
          goals an average shooter would score from the same shots. Expected first assists apply the
          same idea to passing: the league names the passer only on goals, so a player&apos;s share of
          his teammates&apos; expected goals is estimated from his assists on their goals, pulled toward
          the average at his position. Created per 60 is his own xG plus his expected first assists,
          for every 60 minutes at even strength. One unit is one expected goal, from his shot or from
          his first pass.
        </p>
        <p>
          <b className="text-text-primary">How sure it is.</b> The likely range is where a rank lands
          in 8 of 10 resamplings of the season&apos;s games. For centers and defensemen it is 70 to 80
          places wide, so the top and bottom of a list mean more than the order in between, and the
          current season rests on half a season. Plain points per 60 is close behind this ranking as a
          predictor; the gain is over the old ranking, not over counting points. The rate still carries
          his teammates&apos; shots.
        </p>
        <p>
          <b className="text-text-primary">What it leaves out.</b> Finishing, defense, power plays, missed
          and blocked shots. A low rank here does not mean a poor player, above all for defensemen, so
          their table also shows RAPM: on-ice chances for and against per 82 games, from 2010 to 2026.
          A version that adds the power play is tested (ledger §33) and not published.
        </p>
      </section>
      <section className="text-xs text-text-secondary max-w-3xl">
        <b className="text-text-primary">Goalies.</b> Goals saved is expected goals faced minus goals
        allowed at even strength. It moves a lot from season to season, so treat this season&apos;s order
        as early.
      </section>
    </div>
  );
}
