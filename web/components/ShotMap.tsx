"use client";

/**
 * Shot map over the rink: hex-binned density (MoneyPuck-style) with goals
 * as gold rings and blocks as hollow marks. Hex coloring is by the bin's
 * MEDIAN DISTANCE band — a distance proxy for danger, NOT xG.
 *
 * Hover: a card for a goal ring or a blocked shot (period, clock, distance,
 * strength, and GOAT xG v2 where that model scores the attempt: equal-strength
 * attempts not shot at an empty net, so never a blocked shot), and a card for
 * a hex bin (median distance, top shooters).
 * Coordinates arrive pre-normalized: every attempt attacks the +x net
 * (pipeline/build_shots_full.py).
 */
import { useMemo, useState } from "react";
import { Rink } from "@/components/Rink";
import type { ShotRow } from "@/lib/clubs";

type Hex = { cx: number; cy: number; n: number; medD: number; goals: number; members: ShotRow[] };

type Hover = { kind: "shot" | "hex"; row: ShotRow | Hex; clientX: number; clientY: number };

function hexbin(shots: ShotRow[], size = 5): Hex[] {
  const cells = new Map<string, ShotRow[]>();
  const W = size * Math.sqrt(3);
  const H = size * 1.5;
  for (const s of shots) {
    const row = Math.round((s.y + 42.5) / H);
    const col = Math.round((s.x - (row % 2 ? W / 2 : 0)) / W);
    const key = `${col}|${row}`;
    const arr = cells.get(key) ?? [];
    arr.push(s);
    cells.set(key, arr);
  }
  const out: Hex[] = [];
  for (const [key, members] of cells) {
    const [colS, rowS] = key.split("|");
    const col = Number(colS), row = Number(rowS);
    const cx = col * W + (row % 2 ? W / 2 : 0);
    const cy = row * H - 42.5;
    const ds = members.map((s) => s.d).sort((a, b) => a - b);
    out.push({
      cx, cy,
      n: members.length,
      medD: ds[Math.floor(ds.length / 2)],
      goals: members.filter((s) => s.ty === "goal").length,
      members,
    });
  }
  return out;
}

const hexPoints = (cx: number, cy: number, r: number) => {
  const pts: string[] = [];
  for (let i = 0; i < 6; i++) {
    const a = (Math.PI / 180) * (60 * i - 30);
    pts.push(`${(cx + r * Math.cos(a)).toFixed(1)},${(cy + r * Math.sin(a) * -1).toFixed(1)}`);
  }
  return pts.join(" ");
};

const dangerColor = (medD: number) =>
  medD < 20 ? "var(--color-neg)" : medD < 45 ? "var(--color-lamp)" : "var(--color-elite)";

const fmtFt = (ft: number) => `${Math.round(ft)} ft`;

/** The strength on a hover card. 6 on 5 and 5 on 6 are an extra attacker with no
 *  penalty between the teams: a situation of its own, not a power play (the
 *  owner's ruling of 2026-12-30). The old maps labelled these "PP"; the season's
 *  maps were rebuilt with the label of their own. */
const strengthWord = (str?: string | null) =>
  str === "PP" ? "Power play"
  : str === "SH" ? "Shorthanded"
  : str === "6v5" ? "6 on 5 · an extra attacker on"
  : str === "5v6" ? "5 on 6 · against an extra attacker"
  : "Even strength";

function ShotTooltip({ row }: { row: ShotRow }) {
  const tone =
    row.ty === "goal" ? { c: "var(--color-lamp)", l: "GOAL" }
    : row.ty === "sog" ? { c: "var(--color-ice)", l: "SHOT ON GOAL" }
    : row.ty === "miss" ? { c: "var(--color-flag)", l: "MISSED" }
    : { c: "rgba(150,162,186,1)", l: "BLOCKED (at block point)" };
  return (
    <div className="min-w-[190px]">
      <div className="flex items-center justify-between gap-3">
        <span className="text-sm font-bold">{row.s || "Unknown shooter"}</span>
        <span className="text-[9px] font-bold uppercase tracking-widest px-1.5 py-0.5 rounded border"
          style={{ color: tone.c, borderColor: tone.c }}>
          {tone.l}
        </span>
      </div>
      <div className="text-[10px] text-text-dim mt-0.5 mb-1.5">P{row.p} · {row.tm ?? "—"} · {row.st ?? "unknown type"}</div>
      <div className="grid grid-cols-3 gap-1.5 text-center">
        <Cell label="Distance" value={fmtFt(row.d)} />
        <Cell label="Angle" value={`${row.a.toFixed(0)}°`} />
        <Cell label="Net loc" value={`(${row.x.toFixed(0)}, ${row.y.toFixed(0)})`} />
      </div>
      {row.xg != null && (
        <div className="mt-1.5 flex items-center justify-between text-[10px]">
          <span className="text-text-dim uppercase tracking-widest">
            {row.ty === "miss" ? "GOAT xG v2 (deserved — if on net)" : "GOAT xG v2"}
          </span>
          <span className="tabular font-bold text-lamp">{row.xg.toFixed(3)}</span>
        </div>
      )}
      {(row.str || row.en) && (
        <div className="text-[10px] text-text-dim mt-1">
          {strengthWord(row.str)}
          {row.en ? " · empty net" : ""}
        </div>
      )}
    </div>
  );
}

function HexTooltip({ hex }: { hex: Hex }) {
  const shooters = new Map<string, number>();
  for (const m of hex.members) if (m.s) shooters.set(m.s, (shooters.get(m.s) ?? 0) + 1);
  const top = [...shooters.entries()].sort((a, b) => b[1] - a[1]).slice(0, 3);
  return (
    <div className="min-w-[190px]">
      <div className="flex items-center justify-between">
        <span className="text-sm font-bold">
          {hex.n} shot{hex.n > 1 ? "s" : ""}
        </span>
        {hex.goals > 0 && (
          <span className="text-[9px] font-bold uppercase tracking-widest text-lamp">
            {hex.goals} goal{hex.goals > 1 ? "s" : ""}
          </span>
        )}
      </div>
      <div className="grid grid-cols-2 gap-1.5 mt-1.5">
        <Cell label="Median dist" value={fmtFt(hex.medD)} />
        <Cell label="Danger band" value={hex.medD < 20 ? "High" : hex.medD < 45 ? "Mid" : "Low"} />
      </div>
      {top.length > 0 && (
        <div className="mt-1.5 pt-1.5 border-t border-border-subtle">
          <div className="text-[9px] uppercase tracking-widest text-text-dim mb-0.5">Shooters</div>
          {top.map(([n, c]) => (
            <div key={n} className="flex justify-between text-xs">
              <span>{n}</span>
              <span className="tabular text-text-dim">{c}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function Cell({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded bg-white/[0.05] px-1.5 py-1">
      <div className="tabular text-xs font-semibold">{value}</div>
      <div className="text-[8px] text-text-dim uppercase tracking-widest">{label}</div>
    </div>
  );
}

export function ShotMap({
  shots,
  teamFilter,
  typeFilter,
  homeTeam,
  awayTeam,
}: {
  shots: ShotRow[];
  teamFilter: string | null;
  typeFilter: string | null;
  homeTeam?: string;
  awayTeam?: string;
}) {
  const [tilt, setTilt] = useState(true);
  const [hover, setHover] = useState<Hover | null>(null);
  const filtered = useMemo(
    () =>
      shots.filter(
        (s) =>
          (!teamFilter || s.t === teamFilter) &&
          (!typeFilter || s.ty === typeFilter),
      ),
    [shots, teamFilter, typeFilter],
  );
  const bothTeams = !teamFilter;
  // Both-teams colors: the design system's two accents, guaranteed distinct
  // (club primaries can collide — e.g. CHI vs FLA are both red).
  const bothColor = (team: string) =>
    team === homeTeam ? "var(--color-lamp)" : "var(--color-ice)";
  const teamHexes = useMemo(() => {
    if (!bothTeams) return [];
    const teams = [...new Set(filtered.map((s) => s.t))];
    return teams.map((t) => ({
      team: t,
      hexes: hexbin(filtered.filter((s) => s.t === t && s.ty !== "block")),
    }));
  }, [filtered, bothTeams]);
  const teamMax = useMemo(() => {
    const m: Record<string, number> = {};
    for (const th of teamHexes) for (const h of th.hexes) m[th.team] = Math.max(m[th.team] ?? 0, h.n);
    return m;
  }, [teamHexes]);
  const hexes = useMemo(() => hexbin(filtered.filter((s) => s.ty !== "block")), [filtered]);
  const blocks = useMemo(() => filtered.filter((s) => s.ty === "block"), [filtered]);
  const goals = useMemo(() => filtered.filter((s) => s.ty === "goal"), [filtered]);
  const maxN = Math.max(1, ...hexes.map((h) => h.n));

  const onEnter = (kind: Hover["kind"], row: ShotRow | Hex) => (e: React.MouseEvent) => {
    setHover({ kind, row, clientX: e.clientX, clientY: e.clientY });
  };

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <div className="text-xs text-text-secondary">
          <span className="tabular font-bold text-text-primary">{filtered.length}</span> shots
          <span className="text-text-dim"> · {goals.length} goals · {blocks.length} blocked (hollow)</span>
        </div>
        <button
          onClick={() => setTilt((t) => !t)}
          className={`px-3 py-1.5 rounded border text-xs transition-colors ${
            tilt ? "border-ice text-ice bg-ice/10" : "border-border-subtle text-text-secondary hover:text-text-primary"
          }`}
        >
          {tilt ? "🧊 Ice-tilt" : "□ Flat"}
        </button>
      </div>

      <div className="tile-edge rounded border border-border-subtle bg-surface-2 p-2">
        <Rink tilt={tilt} className="w-full">
          {/* hex density — rendered at -cy so the hex layer shares the
              marker convention (NHL +y maps up; both layers agree) */}
          {(bothTeams
            ? teamHexes.flatMap((th) =>
                th.hexes.map((h) => (
                  <polygon
                    key={`t${th.team}-${h.cx}|${h.cy}`}
                    points={hexPoints(h.cx, -h.cy, 4.6)}
                    fill={bothColor(th.team)}
                    fillOpacity={0.16 + 0.42 * (h.n / (teamMax[th.team] ?? 1))}
                    stroke={hover?.kind === "hex" && hover.row === h ? "var(--color-text-primary)" : "rgba(10,16,28,0.3)"}
                    strokeWidth={hover?.kind === "hex" && hover.row === h ? 0.5 : 0.15}
                    onMouseEnter={onEnter("hex", h)}
                    onMouseLeave={() => setHover(null)}
                    style={{ cursor: "crosshair" }}
                  />
                )))
            : hexes.map((h) => (
              <polygon
                key={`h${h.cx}|${h.cy}`}
                points={hexPoints(h.cx, -h.cy, 4.6)}
                fill={dangerColor(h.medD)}
                fillOpacity={0.12 + 0.5 * (h.n / maxN)}
                stroke={hover?.kind === "hex" && hover.row === h ? "var(--color-text-primary)" : "rgba(10,16,28,0.35)"}
                strokeWidth={hover?.kind === "hex" && hover.row === h ? 0.5 : 0.15}
                onMouseEnter={onEnter("hex", h)}
                onMouseLeave={() => setHover(null)}
                style={{ cursor: "crosshair" }}
              />
            )))}
          {/* blocks: hollow marks at the block point */}
          {blocks.map((b, i) => (
            <circle key={`b${i}`} cx={b.x} cy={-b.y} r={1.4} fill="none"
              stroke="rgba(120,134,160,0.8)" strokeWidth={0.35}
              onMouseEnter={onEnter("shot", b)}
              onMouseLeave={() => setHover(null)}
              style={{ cursor: "crosshair" }} />
          ))}
          {/* goals: gold rings on top */}
          {goals.map((g, i) => (
            <g key={`g${i}`}
              onMouseEnter={onEnter("shot", g)}
              onMouseLeave={() => setHover(null)}
              style={{ cursor: "crosshair" }}>
              <circle cx={g.x} cy={-g.y} r={2.6} fill="rgba(0,0,0,0.001)" />
              <circle cx={g.x} cy={-g.y} r={2.2} fill="none" stroke={bothTeams ? bothColor(g.t) : "var(--color-lamp)"} strokeWidth={0.6} />
              <circle cx={g.x} cy={-g.y} r={0.9} fill={bothTeams ? bothColor(g.t) : "var(--color-lamp)"} />
            </g>
          ))}
        </Rink>
      </div>

      {/* tooltip: fixed-position card, follows the hovered element */}
      {hover && (
        <div
          className="fixed z-50 pointer-events-none tile-edge rounded-lg border border-border-emphasis bg-surface-1/95 backdrop-blur px-3 py-2.5 shadow-2xl"
          style={{
            left: Math.min(hover.clientX + 14, (typeof window !== "undefined" ? window.innerWidth : 1280) - 240),
            top: Math.min(hover.clientY + 12, (typeof window !== "undefined" ? window.innerHeight : 900) - 160),
          }}
        >
          {hover.kind === "shot"
            ? <ShotTooltip row={hover.row as ShotRow} />
            : <HexTooltip hex={hover.row as Hex} />}
        </div>
      )}

      {/* legend */}
      <div className="flex flex-wrap gap-x-5 gap-y-1 text-[10px] text-text-dim">
        {bothTeams ? (
          <>
            {homeTeam && (
              <span className="inline-flex items-center gap-1.5">
                <span className="inline-block w-3 h-3 rounded-[2px]" style={{ background: "var(--color-lamp)", opacity: 0.75 }} />
                {homeTeam} (home) — amber
              </span>
            )}
            {awayTeam && (
              <span className="inline-flex items-center gap-1.5">
                <span className="inline-block w-3 h-3 rounded-[2px]" style={{ background: "var(--color-ice)", opacity: 0.75 }} />
                {awayTeam} (away) — ice
              </span>
            )}
            <span className="uppercase tracking-widest text-text-secondary">hex opacity = volume · hover a goal ring for GOAT xG v2, a hex for its shooters · 6 on 5 / 5 on 6 = an extra attacker, no penalty</span>
          </>
        ) : (
          <>
        <span className="inline-flex items-center gap-1.5">
          <span className="inline-block w-3 h-3 rounded-[2px]" style={{ background: "var(--color-neg)", opacity: 0.75 }} /> &lt; 20 ft median (high-danger by distance)
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="inline-block w-3 h-3 rounded-[2px]" style={{ background: "var(--color-lamp)", opacity: 0.75 }} /> 20–45 ft
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="inline-block w-3 h-3 rounded-[2px]" style={{ background: "var(--color-elite)", opacity: 0.75 }} /> 45 ft +
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="inline-block w-3 h-3 rounded-full" style={{ border: "1.5px solid var(--color-lamp)" }} /> goal
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="inline-block w-3 h-3 rounded-full" style={{ border: "1.5px solid rgba(120,134,160,0.8)" }} /> blocked (at block point)
        </span>
        <span className="text-flag">hex colour is a distance band, not xG · hover a goal ring for GOAT xG v2 where the model scores it · 6 on 5 / 5 on 6 = an extra attacker, no penalty</span>
          </>
        )}
      </div>
      {teamFilter && (
        <div className="text-[10px] text-text-dim">
          Team filter: <span className="text-text-primary">{teamFilter}</span> — shots normalized to
          attack right regardless of period ends.
        </div>
      )}
    </div>
  );
}
