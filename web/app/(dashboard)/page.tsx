import Link from "next/link";
import { DataDate } from "@/components/DataDate";
import {
  getBoxSeason, getBoxSeasons, getEra, getGames, getLinePairs, getMeta, getReads, getSeasonGames,
  getTeams, getXg, seasonLabel, shortDate, type SeasonGame,
} from "@/lib/data-hockey";
import { clubColor, clubInk } from "@/lib/data-hockey";

export const metadata = { title: "GOAT Hockey — an NHL analytics research log" };
export const revalidate = 300;

const nightLabel = (iso: string) =>
  new Date(`${iso}T12:00:00Z`).toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric", timeZone: "UTC" });

/** The hub: the last three nights of results, the model leaderboards, notable
 *  stat callouts, the era curve, standings, the B2B watch, and the ledger's
 *  latest verdicts. Results follow the season in progress; the model boards
 *  cover the completed 2025-26 season and say so. Each block prints the data
 *  date of its own document, because they are not the same date. */
export default async function HubPage() {
  const [meta, era, teams, games, reads, xg, pairs, boxIndex] = await Promise.all([
    getMeta(), getEra(), getTeams(), getGames(), getReads(),
    getXg(), getLinePairs(), getBoxSeasons(),
  ]);
  // counted stats for the season in progress (the default on /leaders)
  const boxNow = await getBoxSeason(boxIndex.current);
  // Recap source: the season in progress from the league feed (its doc holds
  // finished games only). If that doc is missing, fall back to the frozen BDL
  // spine, which is stored newest first — so order is set here, never assumed.
  const today = new Date().toISOString().slice(0, 10);
  const live = await getSeasonGames().catch(() => null);
  const byTime = (a: SeasonGame, b: SeasonGame) =>
    a.date === b.date ? a.id - b.id : a.date < b.date ? -1 : 1;
  const recap: SeasonGame[] = live ? live.games
    : games.games
        .filter((g) => g.date <= today && (g.as ?? 0) + (g.hs ?? 0) > 0)
        .map((g) => ({ id: g.id, date: g.date, home: g.home, away: g.away, hs: g.hs, as: g.as, ot: g.ot, so: g.so }))
        .sort(byTime);
  const latestDate = recap.length ? recap[recap.length - 1].date : null;
  const nights = new Map<string, SeasonGame[]>();
  for (const g of recap) {
    const list = nights.get(g.date);
    if (list) list.push(g); else nights.set(g.date, [g]);
  }
  const recentNights = [...nights].sort((a, b) => (a[0] < b[0] ? 1 : -1)).slice(0, 3);
  const leaders = teams.rows.slice(0, 8);
  const b2bWatch = [...teams.rows].sort((a, b) => a.rest_last10 - b.rest_last10).slice(0, 5);
  const eraRows = era.rows;
  const latestReads = reads.sections.filter((r) => r.verdict).slice(-3).reverse();

  // boards: scoring leaders for the season in progress, then the model boards
  const pointsNow = boxNow.skaters.slice(0, 5);
  const ixg60 = xg.by_ixg60.slice(0, 5);
  const finishing = xg.by_finishing.slice(0, 5);
  const duos = [...pairs.pairs].sort((a, b) => b.xg60_together - a.xg60_together).slice(0, 5);
  const notableFin = xg.by_finishing[0];
  const notableHot = xg.by_ixg60[0];
  // the season the model boards cover, read from the document rather than typed here
  const modelSeason = xg.season_start ? seasonLabel(xg.season_start) : xg.season;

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
        <DataDate doc={teams} lead="Standings and results · " className="mt-2" />
      </header>

      {/* recap: the last three nights that had games, newest first */}
      <section>
        <div className="flex items-end justify-between mb-3">
          <h2 className="font-display text-xl text-text-primary">Recent finals</h2>
          <span className="text-[10px] text-text-dim tabular">
            {latestDate ? `through ${nightLabel(latestDate)} · ${live ? "league feed" : "frozen BDL spine"}` : "no results yet"}
          </span>
        </div>
        {recentNights.map(([date, list]) => (
          <div key={date} className="mb-3 last:mb-0">
            <div className="text-[10px] uppercase tracking-widest text-flag mb-1.5">
              {nightLabel(date)} · {list.length} {list.length === 1 ? "game" : "games"}
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-2">
              {list.map((g) => {
                const homeWon = g.hs > g.as;
                const side = (team: string, score: number, won: boolean) => (
                  <span className="flex items-center justify-between text-xs"
                    style={{ color: won ? "var(--color-text-primary)" : "var(--color-text-dim)" }}>
                    <span className="flex items-center gap-1.5">
                      <span className="w-2 h-2 rounded-sm inline-block" style={{ background: clubColor(team) }} />
                      {team}
                    </span>
                    <span className={`tabular text-lg font-semibold ${won ? "text-pos" : ""}`}>{score}</span>
                  </span>
                );
                return (
                  <Link key={g.id} href={`/games/${g.id}`}
                    className="tile-edge rounded border border-border-subtle bg-surface-2 px-3 py-2 hover:border-border-emphasis transition-colors">
                    {side(g.away, g.as, !homeWon)}
                    {side(g.home, g.hs, homeWon)}
                    <div className="mt-1 text-right text-[9px] uppercase tracking-wider text-flag h-3">
                      {g.so ? "SO" : g.ot ? "OT" : ""}
                    </div>
                  </Link>
                );
              })}
            </div>
          </div>
        ))}
      </section>

      {/* leaderboards: the season in progress, then the model boards */}
      <section className="space-y-3">
        <header className="flex flex-wrap items-end justify-between gap-2">
          <h2 className="font-display text-xl text-text-primary">Leaderboards</h2>
          <span className="px-1.5 py-0.5 rounded border text-pos border-pos text-[9px] uppercase tracking-widest">
            xG v2 passed its gates
          </span>
        </header>
        <p className="text-[11px] text-text-secondary max-w-3xl">
          The points board and the results above follow the season in progress. The three model
          boards and the best duos cover the completed {modelSeason} season; <Link href="/rankings" className="text-ice hover:underline">Rankings</Link> has both seasons by position and age.
        </p>
        <DataDate doc={boxNow} lead="Points board · " className="mt-1" />
        <DataDate doc={xg} lead="Model boards and best duos · " className="mt-0.5" />
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-2">
          {([
            { title: "Points", sub: "regular season, counted from box scores", rows: pointsNow.map((s) => ({ pid: s.pid, name: s.name, team: s.team, val: String(s.points) })), href: "/leaders" },
            { title: "ixG / 60", sub: "GOAT xG v2 · min 300 EV min", rows: ixg60.map((b) => ({ pid: b.pid, name: b.name, team: b.team, val: (b.ixg60 ?? 0).toFixed(2) })), href: "/leaders" },
            { title: "Finishing (G − ixG)", sub: "goals above expectation", rows: finishing.map((b) => ({ pid: b.pid, name: b.name, team: b.team, val: (b.gf_minus_ixg >= 0 ? `+${b.gf_minus_ixg.toFixed(1)}` : b.gf_minus_ixg.toFixed(1)) })), href: "/leaders" },
            { title: "Best duos", sub: "together xG / 60, ≥300 min", rows: duos.map((p) => ({ pid: null, name: `${p.a} + ${p.b}`, team: null, val: p.xg60_together.toFixed(2) })), href: "/lines" },
          ] as const).map(({ title, sub, rows, href }) => (
            <div key={title} className="tile-edge rounded border border-border-subtle bg-surface-2">
              <div className="px-3 pt-2.5 pb-1.5 border-b border-border-subtle">
                <div className="text-xs font-bold uppercase tracking-widest text-ice">{title}</div>
                <div className="text-[10px] text-text-dim">{sub}</div>
              </div>
              <div className="divide-y divide-border-subtle">
                {rows.map((r, i) => (
                  <Link key={`${r.pid ?? r.name}-${i}`} href={r.pid ? `/players/${r.pid}` : href}
                    className="flex items-center gap-2 px-3 py-1.5 text-xs hover:bg-white/[0.03]">
                    <span className={`tabular w-4 text-right ${i === 0 ? "text-lamp font-bold" : "text-text-dim"}`}>{i + 1}</span>
                    <span className="flex-1 min-w-0 truncate">{r.name}</span>
                    {r.team && (
                      <span className="w-3 h-3 rounded-sm inline-flex items-center justify-center text-[7px] font-bold shrink-0"
                        style={{ background: `${clubColor(r.team)}30`, color: clubInk(r.team) }}>
                        {r.team}
                      </span>
                    )}
                    <span className="tabular font-bold text-ice">{r.val}</span>
                  </Link>
                ))}
              </div>
              <Link href={href} className="block px-3 py-1.5 text-[10px] text-ice hover:underline border-t border-border-subtle">
                full board →
              </Link>
            </div>
          ))}
        </div>
      </section>

      {/* notable stat callouts */}
      <section className="grid sm:grid-cols-2 gap-2">
        {notableFin && (
          <div className="scanlines tile-edge rounded border border-border-subtle bg-surface-1 p-4">
            <div className="text-[10px] uppercase tracking-widest text-flag mb-1">Notable: finishing</div>
            <p className="text-sm">
              <Link href={`/players/${notableFin.pid}`} className="text-ice font-bold hover:underline">{notableFin.name}</Link>{" "}
              led the {modelSeason} season at <span className="tabular text-pos font-bold">{notableFin.gf_minus_ixg >= 0 ? `+${notableFin.gf_minus_ixg.toFixed(1)}` : notableFin.gf_minus_ixg.toFixed(1)}</span>{" "}
              goals above GOAT xG v2 expectation.
            </p>
          </div>
        )}
        {notableHot && (
          <div className="scanlines tile-edge rounded border border-border-subtle bg-surface-1 p-4">
            <div className="text-[10px] uppercase tracking-widest text-flag mb-1">Notable: chance engine</div>
            <p className="text-sm">
              <Link href={`/players/${notableHot.pid}`} className="text-ice font-bold hover:underline">{notableHot.name}</Link>{" "}
              paced the {modelSeason} season at <span className="tabular text-ice font-bold">{(notableHot.ixg60 ?? 0).toFixed(2)}</span> ixG/60
              on <span className="tabular">{notableHot.attempts}</span> EV attempts — shot quality, not just volume.
            </p>
          </div>
        )}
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
            {seasonLabel(teams.season)} points race <Link href="/teams" className="text-xs text-ice hover:underline font-sans">all 32 →</Link>
            <span className="block text-[10px] text-text-dim font-sans">standings · games through {shortDate(teams.through)}</span>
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
        Built {meta.built_at ? `${shortDate(meta.built_at.slice(0, 10))} ${meta.built_at.slice(11, 16)} UTC` : "at an unknown time"} ·
        sources: the NHL&apos;s public APIs for the season in progress, and balldontlie NHL v1
        (through 21 Nov 2026) for the seasons before it · validation: {meta.validation.gate}
      </footer>
    </div>
  );
}
