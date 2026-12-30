import { DataDate } from "@/components/DataDate";
import { getPeriods } from "@/lib/data-hockey";
import { clubColor } from "@/lib/data-hockey";

export const metadata = { title: "Periods — the shape of a game" };
export const revalidate = 3600;

/** §4: goals rise across periods, shots do NOT — P2 is the volume peak and
 *  P3 dips below P1 (lead protection). The scoreboard pushes while the shot
 *  ledger sits down. Fast starters / closers ranked by period GD per game. */
export default async function PeriodsPage() {
  const p = await getPeriods();
  const { p1_g, p2_g, p3_g, p1_s, p2_s, p3_s } = p.league;
  const starters = p.teams.slice(0, 6);
  const closers = [...p.teams].sort((a, b) => b.p3_gd_pg - a.p3_gd_pg).slice(0, 6);
  const slow = p.teams.slice(-3);

  return (
    <div className="py-6 space-y-8">
      <header>
        <h1 className="font-display text-3xl tracking-wide">PERIODS</h1>
        <p className="text-sm text-text-secondary mt-1 max-w-2xl">
          The shape of a game, {p.window.seasons} ({p.window.games.toLocaleString()} games).
          Goals rise across periods — but shots peak in the <em>second</em>. Third periods are
          decided by conversion and game state, not by firing more.
        </p>
        <DataDate doc={p} lead="Seasons before the one in progress are complete · " className="mt-1" />
      </header>

      {/* league shape */}
      <div className="grid md:grid-cols-2 gap-4">
        <section className="tile-edge rounded border border-border-subtle bg-surface-2 p-4 space-y-2">
          <h2 className="font-display text-lg mb-3">Goals per period <span className="text-xs text-pos font-sans">§4a PASS</span></h2>
          <RateBar label="P1" value={p1_g} max={Math.max(p1_g, p2_g, p3_g)} tint="var(--color-ice)" />
          <RateBar label="P2" value={p2_g} max={Math.max(p1_g, p2_g, p3_g)} tint="var(--color-ice)" />
          <RateBar label="P3" value={p3_g} max={Math.max(p1_g, p2_g, p3_g)} tint="var(--color-lamp)" />
          <p className="text-[10px] text-text-dim pt-1">team goals · P3 includes empty-net pushes</p>
        </section>
        <section className="tile-edge rounded border border-border-subtle bg-surface-2 p-4 space-y-2">
          <h2 className="font-display text-lg mb-3">Shots per period <span className="text-xs text-neg font-sans">§4b REFUTED</span></h2>
          <RateBar label="P1" value={p1_s} max={Math.max(p1_s, p2_s, p3_s)} tint="var(--color-elite)" />
          <RateBar label="P2" value={p2_s} max={Math.max(p1_s, p2_s, p3_s)} tint="var(--color-elite)" />
          <RateBar label="P3" value={p3_s} max={Math.max(p1_s, p2_s, p3_s)} tint="var(--color-neg)" />
          <p className="text-[10px] text-text-dim pt-1">team SOG · P3 dips below P1 in 10/12 seasons — lead protection trades volume for control</p>
        </section>
      </div>

      <div className="grid lg:grid-cols-2 gap-8">
        {/* fast starters */}
        <section>
          <h2 className="font-display text-xl mb-1">Fast starters <span className="text-xs text-text-dim font-sans">P1 goal diff / game</span></h2>
          <p className="text-xs text-text-dim mb-2">First-period teeth — set the tone before adjustments.</p>
          <Rank rows={starters} keyName="p1_gd_pg" />
        </section>
        {/* closers */}
        <section>
          <h2 className="font-display text-xl mb-1">Closers <span className="text-xs text-text-dim font-sans">P3 goal diff / game</span></h2>
          <p className="text-xs text-text-dim mb-2">Third-period goal differential — the §4c push, weaponized.</p>
          <Rank rows={closers} keyName="p3_gd_pg" />
        </section>
      </div>

      {/* full table */}
      <section>
        <h2 className="font-display text-xl mb-2">All teams, period GD per game <span className="text-xs text-text-dim font-sans">{p.window.seasons} pooled</span></h2>
        <div className="tile-edge rounded border border-border-subtle bg-surface-2 overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="text-text-dim text-[10px] uppercase tracking-widest border-b border-border-subtle">
                <th className="text-left font-normal px-3 py-1.5">Team</th>
                <th className="text-right font-normal px-3">P1</th>
                <th className="text-right font-normal px-3">P2</th>
                <th className="text-right font-normal px-3">P3</th>
                <th className="text-right font-normal px-3">P1 G/g</th>
                <th className="text-right font-normal px-3">P2 G/g</th>
                <th className="text-right font-normal px-3">P3 G/g</th>
              </tr>
            </thead>
            <tbody>
              {[...p.teams].sort((a, b) => (b.p1_gd_pg + b.p2_gd_pg + b.p3_gd_pg) - (a.p1_gd_pg + a.p2_gd_pg + a.p3_gd_pg)).map((t) => (
                <tr key={t.team} className="border-b border-border-subtle last:border-0 hover:bg-white/[0.03]">
                  <td className="px-3 py-1.5">
                    <span className="inline-flex items-center gap-2">
                      <span className="w-2 h-2 rounded-sm" style={{ background: clubColor(t.team) }} />
                      <span className="font-semibold">{t.team}</span>
                    </span>
                  </td>
                  {[t.p1_gd_pg, t.p2_gd_pg, t.p3_gd_pg].map((v, i) => (
                    <td key={i} className="tabular text-right px-3"
                      style={{ color: v > 0.05 ? "var(--color-pos)" : v < -0.05 ? "var(--color-neg)" : undefined }}>
                      {v > 0 ? "+" : ""}{v.toFixed(2)}
                    </td>
                  ))}
                  {[t.p1_g_pg, t.p2_g_pg, t.p3_g_pg].map((v, i) => (
                    <td key={`g${i}`} className="tabular text-right px-3 text-text-dim">{v.toFixed(2)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {slow.length > 0 && (
          <p className="text-[10px] text-text-dim mt-1">
            Slowest out of the gate: {slow.map((t) => t.team).join(", ")} — the P1 basement.
          </p>
        )}
      </section>
    </div>
  );
}

function Rank({ rows, keyName }: { rows: Array<{ team: string; [k: string]: unknown }>; keyName: string }) {
  return (
    <div className="tile-edge rounded border border-border-subtle bg-surface-2 divide-y divide-border-subtle">
      {rows.map((t) => (
        <div key={t.team} className="flex items-center gap-3 px-3 py-1.5 text-xs">
          <span className="w-2 h-2 rounded-sm" style={{ background: clubColor(t.team) }} />
          <span className="w-9 font-semibold">{t.team}</span>
          <span className="tabular ml-auto font-bold"
            style={{ color: Number(t[keyName]) > 0 ? "var(--color-pos)" : "var(--color-neg)" }}>
            {Number(t[keyName]) > 0 ? "+" : ""}{Number(t[keyName]).toFixed(2)}
          </span>
        </div>
      ))}
    </div>
  );
}

function RateBar({ label, value, max, tint }: { label: string; value: number; max: number; tint: string }) {
  return (
    <div className="flex items-center gap-3">
      <span className="w-8 text-[10px] uppercase tracking-widest text-text-dim">{label}</span>
      <div className="flex-1 h-5 rounded bg-white/[0.04] overflow-hidden">
        <div className="h-full flex items-center justify-end pr-2 rounded"
          style={{ width: `${(value / max) * 100}%`, background: tint }}>
          <span className="tabular text-[10px] font-bold text-surface-0">{value.toFixed(2)}</span>
        </div>
      </div>
    </div>
  );
}
