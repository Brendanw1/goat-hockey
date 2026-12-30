import Link from "next/link";
import { DataDate } from "@/components/DataDate";
import { getLinemates, getLinePairs } from "@/lib/data-hockey";
import { clubColor } from "@/lib/data-hockey";

export const metadata = { title: "Lines — shared-ice combinations" };
export const revalidate = 3600;

const cap = (s: string) => s.replace(/\b\w/g, (c) => c.toUpperCase());

/** Line combinations from shared on-ice time (league shiftcharts, complete
 *  2025-26 season + playoffs). The RAPM model sits on this same data (§9). */
export default async function LinesPage({
  searchParams,
}: {
  searchParams: Promise<{ team?: string }>;
}) {
  const { team } = await searchParams;
  const linemates = await getLinemates();
  const { teams, season, method } = linemates;
  const pairsDoc = await getLinePairs();
  const abbrs = Object.keys(teams).sort();
  const active = team && teams[team] ? team : abbrs[0];
  const pairs = teams[active] ?? [];

  return (
    <div className="py-6 space-y-5">
      <header>
        <h1 className="font-display text-3xl tracking-wide">LINES</h1>
        <p className="text-sm text-text-secondary mt-1 max-w-3xl">
          Who actually shares the ice: pairwise on-ice time from the league&apos;s
          shiftcharts, {season}. Goalies excluded; pairs under 5 shared minutes hidden.
        </p>
        <p className="text-[10px] text-text-dim mt-1">{method}</p>
        <DataDate doc={linemates} className="mt-1" />
      </header>

      <div className="flex flex-wrap gap-1.5">
        {abbrs.map((t) => (
          <Link key={t} href={`/lines?team=${t}`}
            className={`px-3 py-1.5 rounded text-xs border inline-flex items-center gap-1.5 ${
              t === active ? "border-ice text-ice bg-ice/10" : "border-border-subtle text-text-secondary hover:text-text-primary"
            }`}>
            <span className="w-2 h-2 rounded-sm" style={{ background: clubColor(t) }} />
            {t}
          </Link>
        ))}
      </div>

      <div className="tile-edge rounded border border-border-subtle bg-surface-2 divide-y divide-border-subtle">
        {pairs.map((pr) => {
          const max = pairs[0].toi_min;
          return (
            <div key={`${pr.a}|${pr.b}`} className="px-3 py-2">
              <div className="flex items-center gap-2 text-xs">
                <span className="font-semibold">{cap(pr.a)}</span>
                <span className="text-text-dim">+</span>
                <span className="font-semibold">{cap(pr.b)}</span>
                <span className="tabular ml-auto text-ice font-bold">{pr.toi_min.toLocaleString()} min</span>
              </div>
              <div className="mt-1 h-1.5 rounded-full bg-white/[0.04] overflow-hidden">
                <div className="h-full rounded-full"
                  style={{ width: `${(pr.toi_min / max) * 100}%`, background: clubColor(active), opacity: 0.7 }} />
              </div>
            </div>
          );
        })}
      </div>
      <section className="pt-4 space-y-3">
        <header>
          <h2 className="font-display text-xl tracking-wide">GOAT xG — qualified duos</h2>
          <p className="text-[11px] text-text-secondary mt-0.5 max-w-2xl">
            Together-xG/60 (EV on-net, GOAT xG v2 per-attempt summed while both on ice),
            top pairs by shared games, ≥300 shared minutes. Minutes are
            even-strength shared time in the games that have xG.
          </p>
          <DataDate doc={pairsDoc} className="mt-1" />
        </header>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-2">
          {pairsDoc.pairs.slice(0, 12).map((p, i) => (
            <div key={`${p.a}-${p.b}-${i}`}
              className="tile-edge rounded border border-border-subtle bg-surface-2 px-3 py-2">
              <div className="text-sm text-ice font-bold truncate">{p.a} <span className="text-text-dim">+</span> {p.b}</div>
              <div className="flex items-center justify-between mt-1">
                <span className="text-[10px] text-text-dim tabular">{p.toi_min.toFixed(0)} shared min</span>
                <span className="tabular text-lg font-bold text-lamp">{p.xg60_together.toFixed(2)}</span>
              </div>
              <div className="text-[9px] uppercase tracking-widest text-text-dim">xG / 60 together</div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}