/**
 * Shared pieces for /styles and /styles/coaches (server-rendered).
 * Ice = above league average, lamp = below. Brand accents on purpose: the
 * four semantic colors mean good or bad, and style is neither.
 */
import Link from "next/link";
import type { StyleDoc, StyleRow, StyleTrait } from "@/lib/data-hockey";

// One season label for the whole site ("2025-26", a hyphen). Until 2026-12-30 the style pages
// printed an en dash here, so the same season read two ways on one site.
import { seasonLabel } from "@/lib/dates";
export { seasonLabel };
export const fmt = (v: number, t: StyleTrait) => (t.unit === "%" ? `${v.toFixed(1)}%` : v.toFixed(1));
/** The band clears the league average, so the team really does differ. */
export const clear = (r: StyleRow, i: number) => (r.lo[i] > 0 ? 1 : r.hi[i] < 0 ? -1 : 0);
const SHORT: Record<string, string> = {
  for_pace: "Pace for", ag_pace: "Pace vs", for_dman: "D shots", ag_dman: "Opp D shots", for_slap: "Slap", for_wide: "Wide",
};
export const short = (t: StyleTrait) => SHORT[t.k] ?? t.label;

export function StyleTabs({ active }: { active: "teams" | "coaches" }) {
  const tab = (href: string, label: string, on: boolean) => (
    <Link href={href} aria-current={on ? "page" : undefined}
      className={`px-3 py-1.5 rounded text-xs border ${on ? "border-ice text-ice bg-ice/10" : "border-border-subtle text-text-secondary hover:text-text-primary"}`}>
      {label}
    </Link>
  );
  return <div className="flex gap-1.5">{tab("/styles", "Teams", active === "teams")}{tab("/styles/coaches", "Coaches", active === "coaches")}</div>;
}

export function Picker({ name, label, value, options }: {
  name: string; label: string; value: string; options: { v: string; label: string }[];
}) {
  return (
    <label className="text-[11px] text-text-secondary flex flex-col gap-1 min-w-0">
      {label}
      <select name={name} defaultValue={value} key={value}
        className="bg-surface-0 border border-border-default rounded px-2 py-1.5 text-sm text-text-primary max-w-full focus-visible:outline focus-visible:outline-2 focus-visible:outline-ice">
        {options.map((o) => <option key={o.v} value={o.v}>{o.label}</option>)}
      </select>
    </label>
  );
}

const SPAN = 3.4;
const pos = (z: number) => `${(Math.min(SPAN, Math.max(-SPAN, z)) + SPAN) / (2 * SPAN) * 100}%`;

export function TraitStrip({ row, i, peers, trait, avg }: { row: StyleRow; i: number; peers: StyleRow[]; trait: StyleTrait; avg: number }) {
  const c = clear(row, i);
  const color = c > 0 ? "var(--color-ice)" : c < 0 ? "var(--color-lamp)" : "var(--color-text-secondary)";
  const word = c > 0 ? "above league" : c < 0 ? "below league" : "near league";
  return (
    <div className="grid grid-cols-[1fr_auto] sm:grid-cols-[13rem_1fr_9rem] gap-x-4 gap-y-1.5 items-center px-3 py-3">
      <div>
        <div className="text-sm">{trait.label}</div>
        <div className="text-[11px] text-text-dim">{trait.desc}</div>
      </div>
      <div className="relative h-6 order-last sm:order-none col-span-2 sm:col-span-1" role="img"
        aria-label={`${trait.label}: ${fmt(row.v[i], trait)}, league average ${fmt(avg, trait)}, ${word}`}>
        <div className="absolute inset-x-0 top-1/2 h-px bg-border-default" />
        <div className="absolute inset-y-0 w-px left-1/2 bg-text-dim" />
        {peers.map((p) => (
          <span key={p.t} className="absolute top-1/2 h-2 w-px -mt-1 bg-text-dim/60" style={{ left: pos(p.z[i]) }} />
        ))}
        <span className="absolute top-1/2 h-2.5 -mt-[5px] rounded-sm opacity-40" style={{ left: pos(row.lo[i]), right: `calc(100% - ${pos(row.hi[i])})`, background: color }} />
        <span className="absolute top-1/2 h-3 w-3 -mt-1.5 -ml-1.5 rounded-full border-2 border-surface-0" style={{ left: pos(row.z[i]), background: color }} />
      </div>
      <div className="text-right">
        <div className="tabular text-base font-bold" style={{ color: c ? color : undefined }}>{fmt(row.v[i], trait)}</div>
        <div className="text-[11px] text-text-dim tabular">{word} {fmt(avg, trait)}</div>
      </div>
    </div>
  );
}

/** Season-by-trait table. A tinted cell means the band clears the league average. */
export function StyleTable({ doc, rows, first, firstLabel, caption }: {
  doc: StyleDoc; rows: StyleRow[]; first: (r: StyleRow) => React.ReactNode; firstLabel: string; caption: string;
}) {
  return (
    <div className="tile-edge rounded border border-border-subtle bg-surface-2 overflow-x-auto" tabIndex={0} role="region" aria-label={caption}>
      <table className="w-full text-xs">
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr className="text-text-dim text-[11px] border-b border-border-subtle">
            <th scope="col" className="text-left font-normal px-3 py-2">{firstLabel}</th>
            {doc.traits.map((t) => (
              <th key={t.k} scope="col" title={t.desc} className="text-right font-normal px-2 py-2 whitespace-nowrap">{short(t)}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={`${r.s}-${r.t}`} className="border-b border-border-subtle last:border-0">
              <th scope="row" className="text-left font-normal px-3 py-1.5 whitespace-nowrap">{first(r)}</th>
              {doc.traits.map((t, i) => {
                const c = clear(r, i);
                return (
                  <td key={t.k} className={`tabular text-right px-2 py-1.5 whitespace-nowrap ${c > 0 ? "bg-ice/15 text-ice" : c < 0 ? "bg-lamp/15 text-lamp" : "text-text-secondary"}`}>
                    {fmt(r.v[i], t)}{c > 0 ? <span aria-label="above league"> ▲</span> : c < 0 ? <span aria-label="below league"> ▼</span> : <span aria-hidden className="invisible"> ▲</span>}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function StyleNotes({ doc }: { doc: StyleDoc }) {
  const x = doc.tests;
  return (
    <section className="text-sm text-text-secondary space-y-2 max-w-3xl">
      <h2 className="font-display text-xl text-text-primary">How far to trust this</h2>
      <p>Style is not quality. A tinted cell says a team plays differently from the league, not better.</p>
      <p>
        We tested 22 style traits. As a set they failed: the typical trait barely repeats between odd and even road games
        (r = {x.median_r.toFixed(2)}, we required 0.50). These six repeat best, so they are the only ones shown. Where goals come
        from, rush shots and rebounds did not repeat.
        Rush goals timed from the NHL&apos;s own goal tracking (2023-24 to 2025-26) did not either (r = 0.17).
      </p>
      <p>
        On these six, a team&apos;s odd road games pick out its own even road games {Math.round(x.match * 100)}% of the time, against about 3%
        by chance. We also tried a &quot;most similar teams&quot; list. It missed its bar, so it is not here.
      </p>
      <p>
        Road games only, 5-on-5, regular season. Home rinks record shots differently, and that would look like style.
        {" "}{seasonLabel(doc.seasons[0])} to {seasonLabel(doc.seasons[doc.seasons.length - 1])}; the current season is not in the source files yet.
      </p>
    </section>
  );
}
