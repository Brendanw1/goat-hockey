"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { clubColor } from "@/lib/clubs";

export type StatRow = {
  pid: number; name: string; team: string | null; pos: string | null;
  toi_min: number; games: number; attempts: number; goals: number;
  ixg: number; ixg60: number | null; gf_minus_ixg: number;
  xg_per_att: number; avg_dist_ft: number;
  reb_share: number | null; reb60: number | null;
  rush60: number | null; early_share: number; early60: number | null;
};

type Col = {
  key: keyof StatRow; label: string; sub: string;
  fmt: (v: number | null) => string; higher: boolean; floor: number;
};

/** §12-era interactive explorer over the full per-player xG stat table:
 *  metric tabs, position/team filters, TOI floor, ranked by the active
 *  column. All data baked server-side; interactivity is client-only. */
const COLS: Col[] = [
  { key: "ixg", label: "ixG", sub: "individual xG total", fmt: (v) => (v as number).toFixed(1), higher: true, floor: 0 },
  { key: "ixg60", label: "ixG / 60", sub: "rate", fmt: (v) => v == null ? "—" : v.toFixed(2), higher: true, floor: 300 },
  { key: "gf_minus_ixg", label: "G − ixG", sub: "finishing vs expectation", fmt: (v) => (v as number) >= 0 ? `+${(v as number).toFixed(1)}` : (v as number).toFixed(1), higher: true, floor: 300 },
  { key: "goals", label: "Goals", sub: "counted, EV", fmt: (v) => String(v), higher: true, floor: 0 },
  { key: "attempts", label: "Attempts", sub: "EV on-net volume", fmt: (v) => String(v), higher: true, floor: 0 },
  { key: "xg_per_att", label: "xG / att", sub: "mean shot quality", fmt: (v) => (v as number).toFixed(3), higher: true, floor: 300 },
  { key: "avg_dist_ft", label: "Avg dist", sub: "shot distance, ft (closer = better)", fmt: (v) => (v as number).toFixed(1), higher: false, floor: 300 },
  { key: "reb_share", label: "Reb ixG%", sub: "share of ixG from rebounds", fmt: (v) => v == null ? "—" : `${v.toFixed(1)}%`, higher: true, floor: 300 },
  { key: "reb60", label: "Reb / 60", sub: "rebound attempts / 60", fmt: (v) => v == null ? "—" : v.toFixed(2), higher: true, floor: 300 },
  { key: "rush60", label: "Rush / 60", sub: "rush-flagged attempts / 60", fmt: (v) => v == null ? "—" : v.toFixed(2), higher: true, floor: 300 },
  { key: "early_share", label: "Early %", sub: "attempts in first 20s of shift", fmt: (v) => `${(v as number).toFixed(1)}%`, higher: true, floor: 300 },
  { key: "early60", label: "Early / 60", sub: "early-shift attempts / 60", fmt: (v) => v == null ? "—" : v.toFixed(2), higher: true, floor: 300 },
];

export default function XgBoards({ players }: { players: StatRow[] }) {
  const [colIx, setColIx] = useState(0);
  const [pos, setPos] = useState<"all" | "F" | "D">("all");
  const [team, setTeam] = useState("all");
  const [floor, setFloor] = useState(300);
  const col = COLS[colIx];

  const teams = useMemo(
    () => Array.from(new Set(players.map((p) => p.team).filter(Boolean) as string[])).sort(),
    [players]);
  const rows = useMemo(() => {
    const val = (p: StatRow) => (p[col.key] == null ? -Infinity : (p[col.key] as number));
    return players
      .filter((p) => p.toi_min >= floor
        && (pos === "all" || (pos === "F" ? p.pos !== "D" : p.pos === "D"))
        && (team === "all" || p.team === team))
      .sort((a, b) => (col.higher ? val(b) - val(a) : val(a) - val(b)));
  }, [players, col, pos, team, floor]);

  return (
    <div className="tile-edge rounded border border-border-subtle bg-surface-2">
      {/* metric tabs */}
      <div className="px-3 pt-2.5 pb-2 border-b border-border-subtle space-y-2">
        <div className="flex flex-wrap gap-1">
          {COLS.map((c, i) => (
            <button key={c.key} onClick={() => setColIx(i)}
              className={`px-2 py-1 rounded text-[10px] border transition-colors ${
                i === colIx ? "border-ice text-ice bg-ice/10" : "border-border-subtle text-text-secondary hover:text-text-primary"}`}>
              {c.label}
            </button>
          ))}
        </div>
        <div className="flex items-center gap-2 flex-wrap">
          <span className="text-[10px] text-text-dim uppercase tracking-widest">{col.sub}</span>
          <span className="flex-1" />
          {(["all", "F", "D"] as const).map((p) => (
            <button key={p} onClick={() => setPos(p)}
              className={`px-2 py-0.5 rounded text-[10px] border ${
                pos === p ? "border-lamp text-lamp" : "border-border-subtle text-text-dim"}`}>
              {p === "all" ? "ALL" : p === "F" ? "F" : "D"}
            </button>
          ))}
          <select value={team} onChange={(e) => setTeam(e.target.value)}
            className="px-2 py-0.5 rounded text-[10px] bg-surface-3 border border-border-subtle text-text-secondary">
            <option value="all">ALL TEAMS</option>
            {teams.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
          <select value={floor} onChange={(e) => setFloor(Number(e.target.value))}
            className="px-2 py-0.5 rounded text-[10px] bg-surface-3 border border-border-subtle text-text-secondary">
            {[0, 150, 300, 600].map((m) => (
              <option key={m} value={m}>{m === 0 ? "ANY TOI" : `${m}+ MIN`}</option>
            ))}
          </select>
          <span className="text-[10px] text-text-dim tabular">{rows.length}</span>
        </div>
      </div>
      <div className="divide-y divide-border-subtle max-h-[30rem] overflow-y-auto">
        {rows.slice(0, 60).map((p, i) => (
          <Link key={`${p.pid}-${i}`} href={`/players/${p.pid}`}
            className="flex items-center gap-2.5 px-3 py-1.5 text-xs hover:bg-surface-3 transition-colors">
            <span className={`tabular w-6 text-right ${i === 0 ? "text-lamp font-bold" : i < 3 ? "text-elite" : "text-text-dim"}`}>
              {i + 1}
            </span>
            <span className="flex-1 min-w-0 truncate">{p.name}</span>
            {p.team && (
              <span className="w-4 h-3.5 rounded-sm inline-flex items-center justify-center text-[7px] font-bold shrink-0"
                style={{ background: `${clubColor(p.team)}30`, color: clubColor(p.team) }}>
                {p.team}
              </span>
            )}
            <span className="tabular text-text-dim w-9 text-right">{p.pos}</span>
            <span className="tabular text-text-dim w-12 text-right">{p.toi_min}m</span>
            <span className="tabular text-text-dim w-10 text-right">{p.goals}G</span>
            <span className="tabular font-bold text-ice w-14 text-right">
              {col.fmt(p[col.key] as number | null)}
            </span>
          </Link>
        ))}
        {rows.length === 0 && (
          <div className="px-3 py-4 text-[11px] text-text-dim">no players match the filters</div>
        )}
      </div>
    </div>
  );
}
