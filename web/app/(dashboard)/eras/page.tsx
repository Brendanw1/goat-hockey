import { DataDate } from "@/components/DataDate";
import { getEra } from "@/lib/data-hockey";

export const metadata = { title: "Eras — 38 seasons of goals, home ice, and dead pucks" };
export const revalidate = 3600;

const eraTint = (label: string) =>
  label === "High-event" ? "var(--color-lamp)"
  : label === "Post-lockout" ? "var(--color-ice)"
  : "var(--color-elite)";

/** Level select: every season a cartridge. GPG is the difficulty dial;
 *  home points share and the OT/SO/tie rates are the era's ruleset. */
export default async function ErasPage() {
  const era = await getEra();
  const rows = era.rows;
  const maxGpg = Math.max(...rows.map((r) => r.gpg));
  const minGpg = Math.min(...rows.map((r) => r.gpg));
  const dial = (v: number) => ((v - minGpg) / (maxGpg - minGpg));

  return (
    <div className="py-6 space-y-6">
      <header>
        <h1 className="font-display text-3xl tracking-wide">ERAS</h1>
        <p className="text-sm text-text-secondary mt-1 max-w-2xl">
          Every season since 1988-89 as a cartridge. Amber = high-event, ice = post-lockout, blue = modern.
          The dial shows goals per game; the share is home ice&apos;s cut of points (§3d metric).
        </p>
        <DataDate doc={era} lead="The season in progress · " className="mt-1" />
      </header>

      <div className="grid grid-cols-3 sm:grid-cols-4 lg:grid-cols-6 gap-2">
        {rows.map((r) => (
          <div key={r.season}
            className="scanlines tile-edge rounded border border-border-subtle bg-surface-2 p-2.5 flex flex-col gap-1.5"
            style={{ borderLeft: `3px solid ${eraTint(r.label)}` }}>
            <div className="flex items-baseline justify-between">
              <span className="tabular text-sm font-bold">{r.season}<span className="text-text-dim text-[10px]">-{String(r.season + 1).slice(2)}</span></span>
              <span className="tabular text-[10px] text-text-dim">{(r.gp / 2).toFixed(0)}g</span>
            </div>
            {/* difficulty dial */}
            <div className="h-1.5 rounded-full bg-white/[0.04] overflow-hidden">
              <div className="h-full rounded-full" style={{ width: `${dial(r.gpg) * 100}%`, background: eraTint(r.label) }} />
            </div>
            <div className="grid grid-cols-3 gap-1 text-center">
              <Stat label="GPG" value={r.gpg.toFixed(1)} tone={r.gpg < 5.5 ? "neg" : r.gpg > 6.5 ? "pos" : undefined} />
              <Stat label="Hm%" value={`${(r.home_pts_share * 100).toFixed(1)}`} />
              <Stat label={r.tie_rate > 0.05 ? "TIE%" : r.so_rate > 0.03 ? "SO%" : "OT%"} 
                value={r.tie_rate > 0.05 ? `${(r.tie_rate * 100).toFixed(0)}` : r.so_rate > 0.03 ? `${(r.so_rate * 100).toFixed(0)}` : `${(r.ot_rate * 100).toFixed(0)}`}
                tone={r.tie_rate > 0.05 ? "flag" : undefined} />
            </div>
            <div className="text-[9px] uppercase tracking-widest" style={{ color: eraTint(r.label) }}>{r.label}</div>
          </div>
        ))}
      </div>

      <p className="text-xs text-text-dim">
        Missing 2005: the lockout cancelled the season (the spine shows 758 finals in 2004 — the year it died mid-flight).
        Short seasons 1995, 2013, 2021 (and 2026 in progress) carry fewer games.
      </p>
    </div>
  );
}

function Stat({ label, value, tone }: { label: string; value: string; tone?: "pos" | "neg" | "flag" }) {
  const color = tone === "pos" ? "var(--color-pos)"
    : tone === "neg" ? "var(--color-neg)"
    : tone === "flag" ? "var(--color-flag)"
    : "var(--color-text-primary)";
  return (
    <div className="rounded bg-white/[0.03] py-1">
      <div className="tabular text-xs" style={{ color }}>{value}</div>
      <div className="text-[8px] text-text-dim tracking-widest">{label}</div>
    </div>
  );
}
