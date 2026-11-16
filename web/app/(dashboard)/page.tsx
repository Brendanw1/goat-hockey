import Link from "next/link";
import { getEra, getGames, getMeta, getReads, getTeams } from "@/lib/data-hockey";
import { clubColor } from "@/lib/data-hockey";

export const metadata = { title: "GOAT Hockey — an NHL analytics research log" };
export const revalidate = 300;

/** The hub: scoreboard strip (recent finals), the era curve, standings,
 *  the B2B watch, and the ledger's latest verdicts. Every number rendered
 *  here passed §1; the stamps in the footer say so. */
export default async function HubPage() {
  const [meta, era, teams, games, reads] = await Promise.all([
    getMeta(), getEra(), getTeams(), getGames(), getReads(),
  ]);
  const recent = games.games.slice(0, 8);
  const leaders = teams.rows.slice(0, 8);
  const b2bWatch = [...teams.rows].sort((a, b) => a.rest_last10 - b.rest_last10).slice(0, 5);
  const eraRows = era.rows;
  const latestReads = reads.sections.filter((r) => r.verdict).slice(-3).reverse();

  // era curve: goals per game across 38 seasons, SVG, era-tinted
  const maxGpg = Math.max(...eraRows.map((r) => r.gpg));
  const minGpg = Math.min(...eraRows.map((r) => r.gpg));
  const W = 860, H = 150, PAD = 6;
  const pt = (i: number, v: number) =>
    `${PAD + (i / (eraRows.length - 1)) * (W - 2 * PAD)},${H - PAD - ((v - minGpg) / (maxGpg - minGpg)) * (H - 2 * PAD)}`;
  const pathD = eraRows.map((r, i) => `${i === 0 ? "M" : "L"}${pt(i, r.gpg)}`).join(" ");
  const hue = (label: string) =>
    label === "High-event" ? "var(--color-lamp)" :
    label === "Post-lockout" ? "var(--color-ice)" : "var(--color-elite)";

  return (
    <div className="py-6 space-y-8">
      {/* hero */}
      <header className="scanlines tile-edge rounded-lg border border-border-default bg-surface-1 p-6">
        <h1 className="font-display text-4xl tracking-wide glow-ice text-ice">GOAT HOCKEY</h1>
        <p className="mt-1 text-sm text-text-secondary max-w-2xl">
          NHL research on public data. {eraRows.length} seasons, {" "}
          <span className="tabular">{eraRows.reduce((s, r) => s + r.gp, 0).toLocaleString()}</span>{" "}
          validated games (1988–2026). Nothing renders that didn&apos;t pass its gate —
          see <Link href="/methods" className="text-ice hover:underline">Methods</Link>.
        </p>
        <div className="mt-3 flex flex-wrap gap-2 text-[10px] text-text-dim">
          {Object.values(meta.validation).map((v) => (
            <span key={v} className="tile-edge rounded px-2 py-1 bg-surface-2 max-w-full truncate" title={v}>
              ✓ {v.split(":")[0]}
            </span>
          ))}
        </div>
      </header>

      {/* scoreboard strip */}
      <section>
        <h2 className="font-display text-xl text-text-primary mb-3">Latest finals</h2>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
          {recent.map((g) => {
            const homeWon = g.hs > g.as;
            return (
              <Link key={g.id} href={`/games/${g.id}`}
                className="scanlines tile-edge rounded border border-border-subtle bg-surface-2 p-3 hover:border-border-emphasis transition-colors">
                <div className="flex items-center justify-between text-xs">
                  <span className="flex items-center gap-1.5" style={{ color: homeWon ? undefined : "var(--color-text-dim)" }}>
                    <span className="w-2 h-2 rounded-sm inline-block" style={{ background: clubColor(g.home) }} />
                    {g.home}
                  </span>
                  <span className="tabular text-lg font-semibold" style={{ color: homeWon ? "var(--color-pos)" : "var(--color-text-secondary)" }}>{g.hs}</span>
                </div>
                <div className="flex items-center justify-between text-xs mt-1">
                  <span className="flex items-center gap-1.5" style={{ color: !homeWon ? undefined : "var(--color-text-dim)" }}>
                    <span className="w-2 h-2 rounded-sm inline-block" style={{ background: clubColor(g.away) }} />
                    {g.away}
                  </span>
                  <span className="tabular text-lg font-semibold" style={{ color: !homeWon ? "var(--color-pos)" : "var(--color-text-secondary)" }}>{g.as}</span>
                </div>
                <div className="mt-1.5 text-[10px] text-text-dim flex justify-between">
                  <span>{g.date}</span>
                  <span className="uppercase tracking-wider text-flag">{g.so ? "SO" : g.ot ? "OT" : ""}</span>
                </div>
              </Link>
            );
          })}
        </div>
      </section>

      <div className="grid lg:grid-cols-2 gap-8">
        {/* era curve */}
        <section>
          <h2 className="font-display text-xl mb-1">Goals per game, 1988–2026</h2>
          <p className="text-xs text-text-dim mb-3">
            The dead puck is visible from orbit. Era tints: amber = high-event, ice = post-lockout, blue = modern.
          </p>
          <div className="tile-edge rounded border border-border-subtle bg-surface-2 p-3">
            <svg viewBox={`0 0 ${W} ${H}`} className="w-full">
              <path d={pathD} fill="none" stroke="var(--color-ice)" strokeWidth="1.5" opacity="0.9" />
              {eraRows.map((r, i) => (
                <circle key={r.season} cx={PAD + (i / (eraRows.length - 1)) * (W - 2 * PAD)}
                  cy={H - PAD - ((r.gpg - minGpg) / (maxGpg - minGpg)) * (H - 2 * PAD)}
                  r="2.5" fill={hue(r.label)}>
                  <title>{`${r.season}: ${r.gpg} GPG`}</title>
                </circle>
              ))}
            </svg>
            <div className="flex justify-between text-[10px] text-text-dim tabular">
              <span>1988 · {(eraRows[0]?.gpg ?? 0).toFixed(1)}</span>
              <span className="text-flag">dead puck ~5.4</span>
              <span>2026 · {(eraRows[eraRows.length - 1]?.gpg ?? 0).toFixed(1)}</span>
            </div>
          </div>
        </section>

        {/* standings top 8 */}
        <section>
          <h2 className="font-display text-xl mb-3">
            {teams.season} points race <Link href="/teams" className="text-xs text-ice hover:underline font-sans">all 32 →</Link>
          </h2>
          <div className="tile-edge rounded border border-border-subtle bg-surface-2 divide-y divide-border-subtle">
            {leaders.map((t, i) => (
              <Link key={t.abbr} href={`/teams/${t.abbr}`} className="flex items-center gap-2 px-3 py-1.5 text-xs hover:bg-white/[0.03]">
                <span className="tabular w-4 text-text-dim">{i + 1}</span>
                <span className="w-2 h-2 rounded-sm" style={{ background: clubColor(t.abbr) }} />
                <span className="w-9 font-semibold">{t.abbr}</span>
                <span className="tabular w-8 text-right text-text-secondary">{t.gp}</span>
                <span className="tabular w-7 text-right">{t.w}</span>
                <span className="tabular w-7 text-right text-text-dim">{t.l}</span>
                <span className="tabular w-7 text-right text-text-dim">{t.otl}</span>
                <span className="tabular w-8 text-right font-bold text-elite">{t.pts}</span>
                <span className="tabular w-8 text-right" style={{ color: t.gd > 0 ? "var(--color-pos)" : t.gd < 0 ? "var(--color-neg)" : undefined }}>
                  {t.gd > 0 ? "+" : ""}{t.gd}
                </span>
              </Link>
            ))}
          </div>
        </section>
      </div>

      <div className="grid lg:grid-cols-2 gap-8">
        {/* B2B watch */}
        <section>
          <h2 className="font-display text-xl mb-1">Fatigue watch — thinnest rest, last 10 games</h2>
          <p className="text-xs text-text-dim mb-3">
            §3(a): back-to-back teams win <span className="tabular text-neg">43.0%</span> of asymmetric matchups. These clubs live there.
          </p>
          <div className="tile-edge rounded border border-border-subtle bg-surface-2 divide-y divide-border-subtle">
            {b2bWatch.map((t) => (
              <Link key={t.abbr} href={`/teams/${t.abbr}`} className="flex items-center gap-3 px-3 py-2 text-xs hover:bg-white/[0.03]">
                <span className="w-2 h-2 rounded-sm" style={{ background: clubColor(t.abbr) }} />
                <span className="w-9 font-semibold">{t.abbr}</span>
                <span className="text-text-secondary flex-1 truncate">{t.name}</span>
                <span className="tabular text-neg">{t.rest_last10.toFixed(1)}d avg</span>
                <span className="tabular text-text-dim w-14 text-right">{t.b2b_count} B2B</span>
              </Link>
            ))}
          </div>
        </section>

        {/* ledger */}
        <section>
          <h2 className="font-display text-xl mb-3">
            Latest reads <Link href="/methods" className="text-xs text-ice hover:underline font-sans">full ledger →</Link>
          </h2>
          <div className="space-y-2">
            {latestReads.map((r) => (
              <div key={r.id} className="tile-edge rounded border border-border-subtle bg-surface-2 px-3 py-2">
                <div className="flex items-center justify-between">
                  <span className="tabular text-xs text-text-secondary">{r.id}</span>
                  <span className="text-[10px] uppercase tracking-widest px-1.5 py-0.5 rounded border"
                    style={r.verdict === "PASS"
                      ? { color: "var(--color-pos)", borderColor: "var(--color-pos)" }
                      : r.verdict === "FAIL"
                        ? { color: "var(--color-neg)", borderColor: "var(--color-neg)" }
                        : { color: "var(--color-flag)", borderColor: "var(--color-flag)" }}>
                    {r.verdict ?? "—"}
                  </span>
                </div>
                <div className="text-sm mt-0.5">{r.title.split("—")[0].trim()}</div>
              </div>
            ))}
          </div>
        </section>
      </div>

      <footer className="text-[10px] text-text-dim pt-4 border-t border-border-subtle">
        Baked {new Date(meta.asof).toISOString().slice(0, 16).replace("T", " ")}Z · source: balldontlie NHL v1 ·
        validation: {meta.validation.gate}
      </footer>
    </div>
  );
}
