import Link from "next/link";
import { getLeaders, getXg } from "@/lib/data-hockey";
import { clubColor } from "@/lib/data-hockey";

export const metadata = { title: "Leaderboards" };
export const revalidate = 900;

/** Player + team leaderboards from the API's leaders endpoints (top-N per
 *  stat type). Full sortable player tables land with box scores; until then
 *  these are the published tops, not a substitute for the mart. */
export default async function LeadersPage({
  searchParams,
}: {
  searchParams: Promise<{ season?: string; scope?: string; type?: string }>;
}) {
  const params = await searchParams;
  const { player, team } = await getLeaders();
  const xg = await getXg();
  const season = params.season === "2025" ? 2025 : 2026;
  const scope = params.scope === "team" ? "team" : "player";

  const keys = Object.keys(scope === "player" ? player : team)
    .filter((k) => k.startsWith(String(season)))
    .sort();
  const activeKey = keys.includes(`${season}_${params.type}`) && params.type
    ? `${season}_${params.type}`
    : keys.includes(`${season}_points`) ? `${season}_points` : keys[0];
  const label = (k: string) => k.slice(5).replace(/_/g, " ");
  const entries = activeKey ? (scope === "player" ? player : team)[activeKey] ?? [] : [];

  const fmt = (v: number) => {
    const k = activeKey ?? "";
    if (k.includes("pctg") || k.includes("percentage")) return v.toFixed(3);
    if (k.includes("average") || k.includes("per_game")) return v.toFixed(2);
    return String(v);
  };

  return (
    <div className="py-6 space-y-5">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="font-display text-3xl tracking-wide">LEADERS</h1>
          <p className="text-sm text-text-secondary mt-1">
            Stat leaders from the BDL leaders endpoints — {keys.length} categories for {season}.
          </p>
        </div>
        <div className="flex gap-1 text-xs">
          {[2026, 2025].map((s) => (
            <Link key={s} href={`/leaders?season=${s}&scope=${scope}${params.type ? `&type=${params.type}` : ""}`}
              className={`px-3 py-1.5 rounded border ${season === s ? "border-ice text-ice" : "border-border-subtle text-text-secondary"}`}>
              {s}-{String(s + 1).slice(2)}
            </Link>
          ))}
          <Link href={`/leaders?season=${season}&scope=${scope === "player" ? "team" : "player"}`}
            className={`px-3 py-1.5 rounded border ml-2 ${scope === "team" ? "border-lamp text-lamp" : "border-border-subtle text-text-secondary"}`}>
            {scope === "player" ? "Team leaders" : "Player leaders"}
          </Link>
        </div>
      </header>

      {/* category pills */}
      <div className="flex flex-wrap gap-1.5">
        {keys.map((k) => (
          <Link key={k} href={`/leaders?season=${season}&scope=${scope}&type=${label(k).replace(/ /g, "_")}`}
            className={`px-2.5 py-1 rounded text-xs border capitalize ${
              k === activeKey ? "border-ice text-ice bg-ice/10" : "border-border-subtle text-text-secondary hover:text-text-primary"}`}>
            {label(k)}
          </Link>
        ))}
      </div>

      {scope === "player" ? (
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-2">
          {entries.map((e, i) => {
            const inner = (
              <>
                <span className={`tabular text-sm w-6 text-right ${i === 0 ? "text-lamp font-bold" : i < 3 ? "text-elite" : "text-text-dim"}`}>
                  {i + 1}
                </span>
                <span className="flex-1 min-w-0">
                  <span className="block text-sm truncate">{e.name}</span>
                  <span className="text-[10px] text-text-dim uppercase flex items-center gap-1">
                    {e.pos && <span>{e.pos}</span>}
                    {e.team && (
                      <span className="inline-flex items-center gap-1">
                        <span className="w-3 h-3 rounded-sm inline-flex items-center justify-center text-[7px] font-bold"
                          style={{ background: `${clubColor(e.team)}30`, color: clubColor(e.team) }}>
                          {e.team}
                        </span>
                      </span>
                    )}
                  </span>
                </span>
                <span className="tabular text-lg font-bold text-ice">{fmt(e.value)}</span>
              </>
            );
            const cls = "tile-edge rounded border border-border-subtle bg-surface-2 px-3 py-2 flex items-center gap-3 hover:border-ice transition-colors";
            return e.pid ? (
              <Link key={`${e.pid}-${i}`} href={`/players/${e.pid}`} className={cls}>{inner}</Link>
            ) : (
              <div key={`${e.pid}-${i}`} className={cls}>{inner}</div>
            );
          })}
        </div>
      ) : (
        <div className="tile-edge rounded border border-border-subtle bg-surface-2 divide-y divide-border-subtle max-w-xl">
          {entries.map((e, i) => (
            <div key={`${e.name}-${i}`} className="flex items-center gap-3 px-3 py-2 text-xs">
              <span className={`tabular w-6 text-right ${i === 0 ? "text-lamp font-bold" : "text-text-dim"}`}>{i + 1}</span>
              <span className="flex-1 capitalize">{e.name.replace(/_/g, " ")}</span>
              <span className="tabular font-bold text-ice">{fmt(e.value)}</span>
            </div>
          ))}
        </div>
      )}

      <p className="text-[10px] text-text-dim">
        Season {season} leaderboard top-N per category. Team chip = current registry
        affiliation. Full player tables with splits land when box scores finish
        pulling (~Thursday) — until then this page is the API&apos;s published tops,
        not mart-derived.
      </p>

      {/* GOAT xG v1 boards — our own validated model (§10 PASS) */}
      <section className="pt-4 space-y-3">
        <header className="flex flex-wrap items-end justify-between gap-2">
          <div>
            <h2 className="font-display text-xl tracking-wide">GOAT xG v1</h2>
            <p className="text-[11px] text-text-secondary mt-0.5 max-w-2xl">
              {xg.model.spec} — {xg.model.coverage}, {xg.season}.
            </p>
          </div>
          <span className="text-[9px] uppercase tracking-widest text-flag border border-flag rounded px-1.5 py-0.5">
            our model
          </span>
        </header>
        <div className="grid md:grid-cols-3 gap-3">
          {([
            { rows: xg.by_ixg, title: "Individual xG", sub: "total, EV on-net",
              fmt: (v: number) => v.toFixed(1) },
            { rows: xg.by_ixg60, title: "xG / 60", sub: "min 300 min",
              fmt: (v: number) => v.toFixed(2) },
            { rows: xg.by_finishing, title: "Goals − xG", sub: "finishing vs expectation",
              fmt: (v: number) => (v >= 0 ? `+${v.toFixed(1)}` : v.toFixed(1)) },
          ] as const).map(({ rows, title, sub, fmt }) => (
            <div key={title} className="tile-edge rounded border border-border-subtle bg-surface-2">
              <div className="px-3 pt-2.5 pb-1.5 border-b border-border-subtle">
                <div className="text-xs font-bold uppercase tracking-widest text-ice">{title}</div>
                <div className="text-[10px] text-text-dim">{sub}</div>
              </div>
              <div className="divide-y divide-border-subtle max-h-96 overflow-y-auto">
                {rows.slice(0, 25).map((b, i) => (
                  <Link key={`${b.pid}-${i}`} href={`/players/${b.pid}`}
                    className="flex items-center gap-2.5 px-3 py-1.5 text-xs hover:bg-surface-3 transition-colors">
                    <span className={`tabular w-5 text-right ${i === 0 ? "text-lamp font-bold" : "text-text-dim"}`}>
                      {i + 1}
                    </span>
                    <span className="flex-1 min-w-0 truncate">{b.name}</span>
                    {b.team && (
                      <span className="w-3.5 h-3 rounded-sm inline-flex items-center justify-center text-[7px] font-bold shrink-0"
                        style={{ background: `${clubColor(b.team)}30`, color: clubColor(b.team) }}>
                        {b.team}
                      </span>
                    )}
                    <span className="tabular font-bold text-ice w-12 text-right">
                      {fmt(title === "xG / 60" ? (b.ixg60 ?? 0) : title === "Individual xG" ? b.ixg : b.gf_minus_ixg)}
                    </span>
                  </Link>
                ))}
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
