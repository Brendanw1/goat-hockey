import { DataDate } from "@/components/DataDate";
import { getOdds } from "@/lib/data-hockey";
import { shortDate } from "@/lib/dates";

export const metadata = { title: "Odds — a closed study of opening-line calibration" };
export const revalidate = 3600;

/** §5: opening moneyline calibration, per-game deduped. Verdict recorded
 * honestly: monotonic + spread PASS, n>=30 FAIL (coverage ~4%) — underpowered,
 * deferred. Small buckets wear the flag color, never judgment colors.
 *
 * A closed study (owner's plan, step 1.4): the odds came from a licensed feed
 * that ended, so this page is labelled and kept for the record, not taken down.
 * Its dates are read from the document (pipeline/docstamp.py), not typed here. */
export default async function OddsPage() {
  const d = await getOdds();
  const pass = d.validation.verdict === "PASS";

  return (
    <div className="py-6 space-y-6">
      <header>
        <h1 className="font-display text-3xl tracking-wide">ODDS</h1>
        <p className="text-sm text-text-secondary mt-1 max-w-2xl">
          Opening moneylines vs actual results, {d.seasons}. One observation per game
          (vendor-averaged implied probabilities, devigged). §5 pre-registered gates:
          monotonic buckets, ≥5pt spread, n≥30 per bucket.
        </p>
        <DataDate doc={d} className="mt-1" />
      </header>

      <p className="text-xs max-w-2xl rounded border border-border-subtle bg-surface-2 px-3 py-2">
        <span className="font-bold uppercase tracking-widest text-[10px] text-flag">Closed study. </span>
        These figures were built on {d.built_at ? shortDate(d.built_at.slice(0, 10)) : "an unknown date"} and cover{" "}
        {d.coverage.games_scored} scored games, {d.coverage.coverage_pct}% of the schedule, so this page
        does not update. It is kept for the record: the test failed on coverage, not on calibration.
      </p>

      <div className="flex items-center gap-3">
        <span className="text-[10px] font-bold uppercase tracking-widest px-2 py-1 rounded border"
          style={pass
            ? { color: "var(--color-pos)", borderColor: "var(--color-pos)" }
            : { color: "var(--color-neg)", borderColor: "var(--color-neg)" }}>
          §5 {d.validation.verdict}
        </span>
        <span className="text-xs text-text-secondary">{d.validation.note}</span>
      </div>

      <div className="grid sm:grid-cols-3 gap-3">
        <Stat label="Games with opening odds" value={String(d.coverage.games_with_odds)}
          sub={`${d.coverage.coverage_pct}% of games — sparse coverage`} />
        <Stat label="Favorite win rate (overall)" value={d.favorite_overall.win_pct ? `${d.favorite_overall.win_pct}%` : "—"}
          sub={`n=${d.favorite_overall.n} games`} />
        <Stat label="Average opening total" value={d.coverage.avg_total ? String(d.coverage.avg_total) : "—"}
          sub="goals, all vendors" />
      </div>

      <section>
        <h2 className="font-display text-xl mb-3">Calibration by implied-probability bucket</h2>
        <div className="tile-edge rounded border border-border-subtle bg-surface-2 overflow-hidden">
          <table className="w-full text-xs">
            <thead>
              <tr className="text-text-dim text-[10px] uppercase tracking-widest border-b border-border-subtle">
                <th className="text-left font-normal px-3 py-2">Favorite implied prob</th>
                <th className="text-right font-normal px-3">Games</th>
                <th className="text-right font-normal px-3">Actual win %</th>
                <th className="text-left font-normal px-3 w-1/2">vs implied</th>
              </tr>
            </thead>
            <tbody>
              {d.calibration.map((c) => {
                const mid = parseFloat(c.bucket.split("-")[1]) - 0.025;
                const diff = c.fav_win_pct - mid * 100;
                return (
                  <tr key={c.bucket} className="border-b border-border-subtle last:border-0">
                    <td className="px-3 py-2 font-semibold">{c.bucket}</td>
                    <td className="tabular text-right px-3 text-text-secondary">
                      {c.n}{c.small_n && <span className="text-flag ml-1" title="n < 30 — §5 gate (c) ">▲</span>}
                    </td>
                    <td className="tabular text-right px-3 font-bold">{c.fav_win_pct}%</td>
                    <td className="px-3">
                      <div className="flex items-center gap-2">
                        <div className="flex-1 h-4 bg-white/[0.04] rounded overflow-hidden relative">
                          <div className="h-full rounded"
                            style={{ width: `${c.fav_win_pct}%`,
                                     background: c.small_n ? "var(--color-flag)" : "var(--color-ice)" }} />
                        </div>
                        <span className="tabular text-[10px] w-14 text-right"
                          style={{ color: Math.abs(diff) < 5 ? "var(--color-text-secondary)" : "var(--color-flag)" }}>
                          {diff > 0 ? "+" : ""}{diff.toFixed(0)} vs mkt
                        </span>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <p className="text-[10px] text-text-dim mt-1">
          ▲ = fewer than 30 games (§5 gate c) — descriptive only, no conclusion drawn.
          Monotonicity and spread pass on their own; the read stays deferred until coverage grows.
        </p>
      </section>

      <div className="grid sm:grid-cols-2 gap-6">
        <section>
          <h2 className="font-display text-xl mb-2">By season</h2>
          <div className="tile-edge rounded border border-border-subtle bg-surface-2 divide-y divide-border-subtle">
            {Object.entries(d.by_season).map(([s, v]) => (
              <div key={s} className="flex items-center justify-between px-3 py-2 text-xs">
                <span className="tabular text-text-secondary">{s}</span>
                <span>{v.n} games · favorite {v.fav_win_pct}%</span>
              </div>
            ))}
          </div>
        </section>
        <section>
          <h2 className="font-display text-xl mb-2">Vendors</h2>
          <div className="tile-edge rounded border border-border-subtle bg-surface-2 divide-y divide-border-subtle">
            {Object.entries(d.coverage.vendors).map(([v, n]) => (
              <div key={v} className="flex items-center justify-between px-3 py-2 text-xs capitalize">
                <span>{v}</span>
                <span className="tabular text-text-secondary">{n} lines</span>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}

function Stat({ label, value, sub }: { label: string; value: string; sub?: string }) {
  return (
    <div className="scanlines tile-edge rounded border border-border-subtle bg-surface-2 p-3">
      <div className="tabular text-2xl font-bold text-ice">{value}</div>
      <div className="text-[10px] text-text-dim uppercase tracking-widest mt-0.5">{label}</div>
      {sub && <div className="text-[10px] text-text-dim mt-1 normal-case">{sub}</div>}
    </div>
  );
}
