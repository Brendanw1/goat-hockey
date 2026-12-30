import Link from "next/link";
import { DataDate } from "@/components/DataDate";
import { clubColor, getTeamStats, seasonLabel } from "@/lib/data-hockey";

export const metadata = { title: "Team statistics — splits included" };
export const revalidate = 300;

/** Team statistics with the splits we can defend from current data:
 *  venue, rest and period. Power-play and penalty-kill rates are on /leaders. */
export default async function StatsPage({
  searchParams,
}: {
  searchParams: Promise<{ conf?: string }>;
}) {
  const { conf } = await searchParams;
  const stats = await getTeamStats();
  const { season, teams } = stats;
  const show = conf === "Eastern" || conf === "Western" ? teams.filter((t) => t.conf === conf) : teams;
  const confTabs = [null, "Eastern", "Western"];

  return (
    <div className="py-6 space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="font-display text-3xl tracking-wide">TEAM STATS</h1>
          <p className="text-sm text-text-secondary mt-1">
            {seasonLabel(season)}, from the league&apos;s game results. Splits are wins, regulation
            losses and overtime or shootout losses.
          </p>
          <DataDate doc={stats} className="mt-1" />
        </div>
        <div className="flex gap-1 text-xs">
          {confTabs.map((c) => (
            <Link key={c ?? "all"} href={c ? `/stats?conf=${c}` : "/stats"}
              className={`px-3 py-1.5 rounded border ${conf === c || (!conf && !c)
                ? "border-ice text-ice" : "border-border-subtle text-text-secondary hover:text-text-primary"}`}>
              {c ?? "All"}
            </Link>
          ))}
        </div>
      </header>

      {/* main table */}
      <div className="tile-edge rounded border border-border-subtle bg-surface-2 overflow-x-auto">
        <table className="w-full text-xs">
          <thead>
            <tr className="text-text-dim text-[10px] uppercase tracking-widest border-b border-border-subtle">
              <th className="text-left font-normal px-3 py-2">Team</th>
              <th className="text-right font-normal px-2">GP</th>
              <th className="text-right font-normal px-2">W</th>
              <th className="text-right font-normal px-2">L</th>
              <th className="text-right font-normal px-2">OTL</th>
              <th className="text-right font-normal px-2">Pts</th>
              <th className="text-right font-normal px-2">P%</th>
              <th className="text-right font-normal px-2">GF/G</th>
              <th className="text-right font-normal px-2">GA/G</th>
              <th className="text-right font-normal px-2">GD</th>
              <th className="text-right font-normal px-2">RW</th>
              <th className="text-right font-normal px-2">ROW</th>
              <th className="text-right font-normal px-2">OTW</th>
              <th className="text-right font-normal px-2">SOW</th>
              <th className="text-right font-normal px-2">L10</th>
              <th className="text-right font-normal px-3">Strk</th>
            </tr>
          </thead>
          <tbody>
            {show.map((t) => (
              <tr key={t.abbr} className="border-b border-border-subtle last:border-0 hover:bg-white/[0.03]">
                <td className="px-3 py-1.5">
                  <Link href={`/teams/${t.abbr}`} className="flex items-center gap-2 hover:text-ice">
                    <span className="w-2 h-2 rounded-sm" style={{ background: clubColor(t.abbr) }} />
                    <span className="font-semibold w-9">{t.abbr}</span>
                    <span className="text-text-secondary hidden md:inline">{t.name}</span>
                  </Link>
                </td>
                <td className="tabular text-right px-2 text-text-secondary">{t.gp}</td>
                <td className="tabular text-right px-2">{t.w}</td>
                <td className="tabular text-right px-2 text-text-dim">{t.l}</td>
                <td className="tabular text-right px-2 text-text-dim">{t.otl}</td>
                <td className="tabular text-right px-2 font-bold text-elite">{t.pts}</td>
                <td className="tabular text-right px-2 text-text-secondary">{t.pts_pct.toFixed(3).slice(1)}</td>
                <td className="tabular text-right px-2">{t.gpg.toFixed(2)}</td>
                <td className="tabular text-right px-2">{t.gapg.toFixed(2)}</td>
                <td className="tabular text-right px-2"
                  style={{ color: t.gd > 0 ? "var(--color-pos)" : t.gd < 0 ? "var(--color-neg)" : undefined }}>
                  {t.gd > 0 ? "+" : ""}{t.gd}
                </td>
                <td className="tabular text-right px-2 text-text-dim">{t.rw}</td>
                <td className="tabular text-right px-2 text-text-dim">{t.row}</td>
                <td className="tabular text-right px-2 text-text-dim">{t.ot_w}</td>
                <td className="tabular text-right px-2 text-text-dim">{t.so_w}</td>
                <td className="tabular text-right px-2 text-text-secondary">
                  {t.last10 ? `${t.last10.w}-${t.last10.l}-${t.last10.otl}` : "—"}
                </td>
                <td className="tabular text-right px-3"
                  style={{ color: t.streak?.type === "W" ? "var(--color-pos)" : t.streak?.type === "OT" ? "var(--color-flag)" : "var(--color-neg)" }}>
                  {t.streak ? `${t.streak.type}${t.streak.n}` : "—"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* splits grid */}
      <section className="space-y-3">
        <h2 className="font-display text-xl">Splits</h2>
        <div className="grid md:grid-cols-3 gap-4">
          <SplitTable title="Venue" rows={show} split={(t) => t.home} other={(t) => t.away}
            labelA="Home" labelB="Away" />
          <SplitTable title="Rest" rows={show} split={(t) => t.rested} other={(t) => t.b2b}
            labelA="3+ days" labelB="Back-to-back" />
          <SplitTable title="Period goal diff / game" rows={show} split={null} other={null}
            periodSplit />
        </div>
        <p className="text-[10px] text-text-dim">
          Teams on a back-to-back win 43% of games against a rested opponent (Methods, §3). Power-play and
          penalty-kill rates are on the team tab of Leaders.
        </p>
      </section>
    </div>
  );
}

function SplitTable({ title, rows, split, other, labelA, labelB, periodSplit }: {
  title: string;
  rows: Array<import("@/lib/data-hockey").TeamStatsRow>;
  split: ((t: import("@/lib/data-hockey").TeamStatsRow) => import("@/lib/data-hockey").SplitRec) | null;
  other: ((t: import("@/lib/data-hockey").TeamStatsRow) => import("@/lib/data-hockey").SplitRec) | null;
  labelA?: string; labelB?: string; periodSplit?: boolean;
}) {
  return (
    <div className="tile-edge rounded border border-border-subtle bg-surface-2 overflow-hidden">
      <div className="text-text-dim text-[10px] uppercase tracking-widest px-3 py-1.5 border-b border-border-subtle">
        {title}
      </div>
      <table className="w-full text-xs">
        <tbody>
          {rows.map((t) => (
            <tr key={t.abbr} className="border-b border-border-subtle last:border-0">
              <td className="px-3 py-1 w-12">
                <span className="inline-flex items-center gap-1.5">
                  <span className="w-1.5 h-1.5 rounded-sm" style={{ background: clubColor(t.abbr) }} />
                  <span className="font-semibold">{t.abbr}</span>
                </span>
              </td>
              {periodSplit ? (
                <td className="tabular text-right px-2">
                  {([1, 2, 3] as const).map((p) => {
                    const v = t.periods[`p${p}_gdpg`] ?? 0;
                    return (
                      <span key={p} className="ml-2"
                        style={{ color: v > 0.03 ? "var(--color-pos)" : v < -0.03 ? "var(--color-neg)" : "var(--color-text-dim)" }}>
                        P{p} {v > 0 ? "+" : ""}{v.toFixed(2)}
                      </span>
                    );
                  })}
                </td>
              ) : (
                <>
                  <td className="tabular text-right px-2">
                    <span className="text-text-dim text-[10px] mr-1">{labelA}</span>
                    {split!(t) ? `${split!(t)!.w}-${split!(t)!.l}-${split!(t)!.otl}` : "—"}
                  </td>
                  <td className="tabular text-right px-3">
                    <span className="text-text-dim text-[10px] mr-1">{labelB}</span>
                    {other!(t) ? `${other!(t)!.w}-${other!(t)!.l}-${other!(t)!.otl}` : "—"}
                  </td>
                </>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
