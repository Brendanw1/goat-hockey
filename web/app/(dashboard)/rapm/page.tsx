import Link from "next/link";
import { DataDate } from "@/components/DataDate";
import { getRapm, signed } from "@/lib/data-hockey";

export const metadata = { title: "RAPM — player attribution" };
export const revalidate = 3600;

/** §12-b wired surface: one pooled term per player over 2010-26 with the
 *  smooth v1 response. Descriptive attribution at even strength. One table,
 *  two orderings — by offensive impact (default) or by defensive impact —
 *  for all skaters or one position group. */
export default async function RapmPage({ searchParams }: { searchParams: Promise<{ by?: string; pos?: string }> }) {
  const params = await searchParams;
  const r = await getRapm();
  const by = params.by === "def" ? "def" : "off";
  const pos = params.pos === "F" || params.pos === "D" ? params.pos : "all";
  const isF = (p: { pos: string | null }) => !!p.pos && p.pos !== "D";
  const pool = r.players.filter((p) =>
    (pos === "all" ? true : pos === "D" ? p.pos === "D" : isF(p))
    && (by === "off" || p.def82 != null));
  // def82 is expected goals ALLOWED above average: lower is better
  const rows = [...pool].sort((a, b) =>
    by === "off" ? b.off82 - a.off82 : (a.def82 ?? 0) - (b.def82 ?? 0));
  const href = (next: { by?: string; pos?: string }) => {
    const q = new URLSearchParams();
    const b = next.by ?? by;
    const o = next.pos ?? pos;
    if (b !== "off") q.set("by", b);
    if (o !== "all") q.set("pos", o);
    const s = q.toString();
    return s ? `/rapm?${s}` : "/rapm";
  };
  const tab = (active: boolean) =>
    `px-2 py-1 rounded text-[10px] border transition-colors ${active ? "border-ice text-ice bg-ice/10" : "border-border-subtle text-text-secondary hover:text-text-primary"}`;
  const stamps = r.gates;

  return (
    <div className="py-6 space-y-5">
      <header>
        <h1 className="font-display text-3xl tracking-wide">RAPM</h1>
        <p className="text-sm text-text-secondary mt-1 max-w-3xl">
          What each skater&apos;s presence adds to expected goals for and against while on the ice,
          holding teammates, opponents, the opposing goalie, score, home ice and faceoff zone
          constant. {r.season}.
        </p>
        <DataDate doc={r} lead="Career totals · " className="mt-1" />
        <div className="flex flex-wrap gap-1.5 mt-2 text-[9px] uppercase tracking-widest">
          <span className="px-1.5 py-0.5 rounded border text-pos border-pos">offense stability {stamps.stability_off}</span>
          <span className="px-1.5 py-0.5 rounded border text-flag border-flag">defense stability {r.stability.def_coef}</span>
          <span className="px-1.5 py-0.5 rounded border text-pos border-pos">year-to-year {stamps.yoy}</span>
          <span className="px-1.5 py-0.5 rounded border border-border-subtle text-text-dim">McDavid #{stamps.mcdavid_rank} · elite in top 10: {stamps.elite}</span>
        </div>
      </header>

      <div className="flex flex-wrap gap-1">
        <Link href={href({ by: "off" })} className={tab(by === "off")}>OFFENSE</Link>
        <Link href={href({ by: "def" })} className={tab(by === "def")}>DEFENSE</Link>
        <span className="w-2" />
        <Link href={href({ pos: "all" })} className={tab(pos === "all")}>ALL SKATERS</Link>
        <Link href={href({ pos: "F" })} className={tab(pos === "F")}>FORWARDS</Link>
        <Link href={href({ pos: "D" })} className={tab(pos === "D")}>DEFENSEMEN</Link>
        <span className="ml-auto self-center text-[10px] text-text-dim tabular">{rows.length} players</span>
      </div>

      <div className="tile-edge rounded border border-border-subtle bg-surface-2 divide-y divide-border-subtle max-h-[36rem] overflow-y-auto">
        {rows.slice(0, 100).map((p, i) => {
          const line = (
            <>
              <span className={`tabular w-6 text-right shrink-0 ${i === 0 ? "text-lamp font-bold" : i < 3 ? "text-elite" : "text-text-dim"}`}>
                {i + 1}
              </span>
              <span className="flex-1 min-w-0 truncate">{p.name}</span>
              <span className="tabular text-text-dim w-6 shrink-0">{p.pos ?? ""}</span>
              <span className="tabular text-text-dim w-14 text-right shrink-0">{p.gp_career} gp</span>
              <span className={`tabular w-16 text-right shrink-0 font-bold ${by === "off" ? "text-ice" : "text-text-secondary"}`}>{signed(p.off82)}</span>
              <span className={`tabular w-16 text-right shrink-0 font-bold ${by === "def" ? "text-ice" : "text-text-secondary"}`}>{signed(p.def82)}</span>
            </>
          );
          return p.pid ? (
            <Link key={p.nhl_pid} href={`/players/${p.pid}`}
              className="flex items-center gap-2.5 px-3 py-1.5 text-xs hover:bg-surface-3 transition-colors">
              {line}
            </Link>
          ) : (
            <div key={p.nhl_pid} className="flex items-center gap-2.5 px-3 py-1.5 text-xs">{line}</div>
          );
        })}
      </div>

      <div className="max-w-3xl text-[10px] text-text-dim space-y-1">
        <p>
          <span className="text-ice">Offense</span>: expected goals created per 82 games, relative to
          the average player. <span className="text-text-secondary">Defense</span>: expected goals
          allowed per 82 games, relative to the average player, so a good defender is negative.
          Top 100 shown.
        </p>
        <p>
          Pooled 2010-26 at five-on-five. A skater&apos;s figure trades off with those of the
          linemates usually played with, which is why the stability figures above are what they are
          (Methods, §24). Skaters with under 100 career games are hidden.
        </p>
      </div>
    </div>
  );
}
