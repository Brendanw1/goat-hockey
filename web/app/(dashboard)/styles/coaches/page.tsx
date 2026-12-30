import Link from "next/link";
import { DataDate } from "@/components/DataDate";
import { getStyles } from "@/lib/data-hockey";
import { Picker, StyleNotes, StyleTable, StyleTabs, seasonLabel } from "@/components/StyleParts";

export const metadata = { title: "Coach style" };
export const revalidate = 300;

/** Coach histories: each season a man was the main coach, with the team's six traits. */
export default async function CoachStylesPage({ searchParams }: { searchParams: Promise<{ coach?: string }> }) {
  const [{ coach }, doc] = await Promise.all([searchParams, getStyles()]);
  const by = new Map<string, typeof doc.rows>();
  for (const r of doc.rows) by.set(r.main, [...(by.get(r.main) ?? []), r]);
  const names = [...by.keys()].sort((a, b) => a.split(" ").slice(-1)[0].localeCompare(b.split(" ").slice(-1)[0]) || a.localeCompare(b));
  const teams = (n: string) => new Set(by.get(n)!.map((r) => r.t)).size;
  const who = coach && by.has(coach) ? coach : [...names].sort((a, b) => teams(b) - teams(a) || by.get(b)!.length - by.get(a)!.length)[0];
  const mine = [...by.get(who)!].sort((a, b) => b.s - a.s);
  const moves = doc.moves.filter((m) => m.coach === who).sort((a, b) => b.s1 - a.s1);
  const x = doc.tests;

  return (
    <div className="py-6 space-y-8">
      <header className="space-y-3">
        <h1 className="font-display text-3xl tracking-wide">COACH STYLE</h1>
        <p className="text-sm text-text-secondary max-w-3xl">
          The style of every team a coach has run since {seasonLabel(doc.seasons[0])}. Use it to look for habits that follow him, with the caution below.
        </p>
        <DataDate doc={doc} lead={`Coaching records ${seasonLabel(doc.seasons[0])} to ${seasonLabel(doc.seasons[doc.seasons.length - 1])} · `} />
        <StyleTabs active="coaches" />
      </header>

      <form method="get" className="flex flex-wrap items-end gap-3">
        <Picker name="coach" label="Coach" value={who} options={names.map((n) => ({ v: n, label: `${n} (${by.get(n)!.length} ${by.get(n)!.length === 1 ? "season" : "seasons"})` }))} />
        <button className="px-4 py-1.5 rounded text-sm border border-ice text-ice bg-ice/10 hover:bg-ice/20">Show</button>
      </form>

      <section className="space-y-2">
        <h2 className="font-display text-2xl">{who}</h2>
        {coach && coach !== who && <p className="text-xs text-lamp">No season on file with that name as main coach.</p>}
        <StyleTable doc={doc} rows={mine} firstLabel="Season and team" caption={`${who} by season`}
          first={(r) => (
            <Link href={`/styles?team=${r.t}&season=${r.s}`} className="hover:text-ice">
              <span className="tabular">{seasonLabel(r.s)}</span><span className="font-semibold ml-2">{r.t}</span>
              {r.bench.length > 1 && <span className="text-text-dim ml-2">{r.bench.find(([c]) => c === who)?.[1]} of {r.bench.reduce((n, b) => n + b[1], 0)} games</span>}
            </Link>
          )} />
        <p className="text-[11px] text-text-dim max-w-3xl">
          A season is listed under the coach with the most games, and the numbers cover the whole season. ▲ or ▼ marks a team that differs from the league that year.
        </p>
      </section>

      {moves.length > 0 && (
        <section className="space-y-2">
          <h2 className="font-display text-xl">When he changed teams</h2>
          <ul className="tile-edge rounded border border-border-subtle bg-surface-2 divide-y divide-border-subtle text-sm">
            {moves.map((m) => (
              <li key={`${m.old}${m.new}${m.s1}`} className="px-3 py-2">
                {m.old} {seasonLabel(m.s0)} to {m.new} {seasonLabel(m.s1)}: the new team was closer to his old one than{" "}
                <span className="tabular font-bold">{Math.round((1 - m.pct) * 100)}%</span> of the league.
              </li>
            ))}
          </ul>
          <p className="text-[11px] text-text-dim">50% is what chance gives.</p>
        </section>
      )}

      <section className="text-sm text-text-secondary space-y-2 max-w-3xl">
        <h2 className="font-display text-xl text-text-primary">Does style follow the coach?</h2>
        <p>
          A little, on average. Teams change style more when they change coach ({x.changes} changes, a clear effect but a small one). Over {x.moves} moves,
          a coach&apos;s new team was closer to his old team than {Math.round((1 - x.move_pct) * 100)}% of the league, where chance gives 50% (p = {x.move_p.toFixed(2)}).
        </p>
        <p>That is too weak to predict one hire. Rosters, injuries and score also change with the coach, and we cannot separate them here.</p>
      </section>

      <StyleNotes doc={doc} />
    </div>
  );
}
