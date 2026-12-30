import Link from "next/link";
import { DataDate } from "@/components/DataDate";
import { getStyles } from "@/lib/data-hockey";
import { Picker, StyleNotes, StyleTable, StyleTabs, TraitStrip, clear, seasonLabel } from "@/components/StyleParts";

export const metadata = { title: "Team style" };
export const revalidate = 300;

const coachHref = (c: string) => `/styles/coaches?coach=${encodeURIComponent(c)}`;

/** §26/§28: the six style traits that repeat, one team against its league. */
export default async function StylesPage({ searchParams }: { searchParams: Promise<{ season?: string; team?: string }> }) {
  const [{ season, team }, doc] = await Promise.all([searchParams, getStyles()]);
  const s = doc.seasons.includes(Number(season)) ? Number(season) : doc.seasons[doc.seasons.length - 1];
  const rows = doc.rows.filter((r) => r.s === s).sort((a, b) => doc.names[a.t].localeCompare(doc.names[b.t]));
  const odd = (r: (typeof rows)[number]) => r.z.reduce((n, z, i) => n + (clear(r, i) ? Math.abs(z) : 0), 0);
  const me = rows.find((r) => r.t === team?.toUpperCase()) ?? [...rows].sort((a, b) => odd(b) - odd(a))[0];
  const missing = team && me.t !== team.toUpperCase();
  const lg = doc.league[String(s)];
  const past = doc.rows.filter((r) => r.t === me.t).sort((a, b) => b.s - a.s);
  const changed = me.dz ? doc.traits.filter((t, i) => Math.abs(me.dz![i]) > t.move) : [];

  return (
    <div className="py-6 space-y-8">
      <header className="space-y-3">
        <h1 className="font-display text-3xl tracking-wide">TEAM STYLE</h1>
        <p className="text-sm text-text-secondary max-w-3xl">
          How each team shoots and what it gives up, on the six traits that hold up from one set of games to the next.
        </p>
        <DataDate doc={doc} lead={`Team seasons ${seasonLabel(doc.seasons[0])} to ${seasonLabel(doc.seasons[doc.seasons.length - 1])} · `} />
        <StyleTabs active="teams" />
      </header>

      <form method="get" className="flex flex-wrap items-end gap-3">
        <Picker name="team" label="Team" value={me.t} options={rows.map((r) => ({ v: r.t, label: doc.names[r.t] }))} />
        <Picker name="season" label="Season" value={String(s)} options={[...doc.seasons].reverse().map((y) => ({ v: String(y), label: seasonLabel(y) }))} />
        <button className="px-4 py-1.5 rounded text-sm border border-ice text-ice bg-ice/10 hover:bg-ice/20">Show</button>
      </form>

      <section className="space-y-2">
        <h2 className="font-display text-2xl">{doc.names[me.t]}, {seasonLabel(s)}</h2>
        {missing && <p className="text-xs text-lamp">{team?.toUpperCase()} did not play in {seasonLabel(s)}. Showing the most distinctive team instead.</p>}
        <p className="text-xs text-text-secondary">
          {me.bench.length > 1 ? "Coaches" : "Coach"}:{" "}
          {me.bench.map(([c, g], i) => (
            <span key={c}>{i > 0 && ", "}{doc.rows.some((r) => r.main === c)
              ? <Link href={coachHref(c)} className="text-ice hover:underline">{c}</Link> : c} ({g} games)</span>
          ))}
        </p>
        <div className="tile-edge rounded border border-border-subtle bg-surface-2 divide-y divide-border-subtle">
          {doc.traits.map((t, i) => <TraitStrip key={t.k} row={me} i={i} peers={rows} trait={t} avg={lg.avg[i]} />)}
        </div>
        <p className="text-[11px] text-text-dim max-w-3xl">
          Dot: this season. Shaded band: where the team&apos;s repeatable level probably sits (95%), pulled toward the league because one
          season is noisy. Center line: league average. Small ticks: the other teams. Blue or amber means the band clears the average.
        </p>
        {me.dz && (
          <p className="text-xs text-text-secondary">
            Against the season before: {changed.length
              ? `${changed.map((t) => t.label.toLowerCase()).join(", ")} moved by more than chance explains.`
              : "no trait moved by more than chance explains."}
          </p>
        )}
      </section>

      <section className="space-y-2">
        <h2 className="font-display text-xl">{doc.names[me.t]} by season</h2>
        <StyleTable doc={doc} rows={past} firstLabel="Season and coach" caption={`${doc.names[me.t]} style by season`}
          first={(r) => (
            <><Link href={`/styles?team=${r.t}&season=${r.s}`} className="tabular hover:text-ice">{seasonLabel(r.s)}</Link>
              <span className="text-text-dim ml-2">{r.main}</span></>
          )} />
      </section>

      <section className="space-y-2">
        <h2 className="font-display text-xl">Every team, {seasonLabel(s)}</h2>
        <StyleTable doc={doc} rows={rows} firstLabel="Team" caption={`All teams, ${seasonLabel(s)}`}
          first={(r) => (
            <Link href={`/styles?team=${r.t}&season=${s}`} className="hover:text-ice">
              <span className="font-semibold">{r.t}</span><span className="text-text-dim ml-2 hidden sm:inline">{r.main}</span>
            </Link>
          )} />
        <p className="text-[11px] text-text-dim">▲ or ▼ marks a team that differs from the league. Pace is unblocked attempts per 60 minutes; the rest are shares of attempts.</p>
      </section>

      <StyleNotes doc={doc} />
    </div>
  );
}
