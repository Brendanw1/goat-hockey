import { getRapm } from "@/lib/data-hockey";
import { clubColor } from "@/lib/data-hockey";

export const metadata = { title: "RAPM — player attribution" };
export const revalidate = 3600;

/** §12-b wired surface: B2 pooled career terms + v1-smooth response.
 *  Descriptive attribution — the stable, career-normalized view. */
export default async function RapmPage() {
  const r = await getRapm();
  const stamps = r.gates;
  return (
    <div className="py-6 space-y-5">
      <header>
        <h1 className="font-display text-3xl tracking-wide">RAPM</h1>
        <p className="text-sm text-text-secondary mt-1 max-w-3xl">
          Ridge-attributed above-average xG per 82 — {r.design}. {r.label}.
        </p>
        <div className="flex gap-1.5 mt-2 text-[9px] uppercase tracking-widest">
          <span className="px-1.5 py-0.5 rounded border text-pos border-pos">off-coef {stamps.stability_off}</span>
          <span className="px-1.5 py-0.5 rounded border text-flag border-flag">def-coef {r.stability.def_coef} (pred-level 0.99)</span>
          <span className="px-1.5 py-0.5 rounded border text-pos border-pos">YoY {stamps.yoy}</span>
          <span className="px-1.5 py-0.5 rounded border text-pos border-pos">McDavid #{stamps.mcdavid_rank}</span>
        </div>
      </header>
      <div className="tile-edge rounded border border-border-subtle bg-surface-2 divide-y divide-border-subtle">
        {r.players.slice(0, 60).map((p, i) => (
          <div key={`${p.nhl_pid}-${i}`} className="flex items-center gap-2.5 px-3 py-1.5 text-xs">
            <span className={`tabular w-6 text-right ${i === 0 ? "text-lamp font-bold" : i < 3 ? "text-elite" : "text-text-dim"}`}>
              {i + 1}
            </span>
            <span className="flex-1 min-w-0 truncate">{p.name}</span>
            <span className="text-text-dim w-6">{p.pos}</span>
            <span className="tabular text-text-dim w-14 text-right">{p.gp_career} gp</span>
            <span className={`tabular w-16 text-right ${p.off82 >= 0 ? "text-pos" : "text-neg"}`}>+{p.off82}</span>
            <span className={`tabular w-16 text-right ${p.def82 != null && p.def82 <= 0 ? "text-pos" : "text-neg"}`}>
              {p.def82 != null ? (p.def82 >= 0 ? `+${p.def82}` : String(p.def82)) : "—"}
            </span>
          </div>
        ))}
      </div>
      <p className="text-[10px] text-text-dim">
        Columns: off82 = above-average xG created / 82 (career rate); def82 = above-average
        xG allowed / 82 (lower = better). Pooled 2010-2026, EV on-net attempts. Coefficient
        trade-offs across linemates are inherent (see Methods §12-b).
      </p>
    </div>
  );
}
