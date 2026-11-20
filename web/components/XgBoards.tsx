"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { clubColor } from "@/lib/clubs";

type Row = {
  pid: number; name: string; team: string | null; pos: string | null;
  toi_min: number; ixg: number; ixg60: number | null;
  gf_minus_ixg: number; attempts: number;
};
type Board = readonly [string, string, Row[], (r: Row) => number, (v: number) => string];

/** §12-era interactive boards: full 50-row docs, sort by any column,
 *  filter by position/team. Server page passes the baked JSON; all
 *  interactivity is client-side. */
export default function XgBoards({ boards }: { boards: Board[] }) {
  const [boardIx, setBoardIx] = useState(0);
  const [pos, setPos] = useState<"all" | "F" | "D">("all");
  const [team, setTeam] = useState<string>("all");

  const [title, sub, rows, metric, fmt] = boards[boardIx];
  const teams = useMemo(
    () => Array.from(new Set(rows.map((r) => r.team).filter(Boolean) as string[])).sort(),
    [rows]);
  const filtered = useMemo(() => {
    let out = rows.filter(
      (r) => (pos === "all" || (pos === "F" ? r.pos !== "D" : r.pos === "D"))
        && (team === "all" || r.team === team));
    out = [...out].sort((a, b) => metric(b) - metric(a));
    return out;
  }, [rows, pos, team, metric]);

  return (
    <div className="tile-edge rounded border border-border-subtle bg-surface-2">
      <div className="px-3 pt-2.5 pb-2 border-b border-border-subtle space-y-2">
        <div className="flex items-center justify-between gap-2 flex-wrap">
          <div>
            <div className="text-xs font-bold uppercase tracking-widest text-ice">{title}</div>
            <div className="text-[10px] text-text-dim">{sub}</div>
          </div>
          <div className="flex gap-1">
            {boards.map(([t], i) => (
              <button key={t} onClick={() => setBoardIx(i)}
                className={`px-2 py-1 rounded text-[10px] border transition-colors ${
                  i === boardIx ? "border-ice text-ice bg-ice/10" : "border-border-subtle text-text-secondary hover:text-text-primary"}`}>
                {t}
              </button>
            ))}
          </div>
        </div>
        <div className="flex gap-1 flex-wrap">
          {(["all", "F", "D"] as const).map((p) => (
            <button key={p} onClick={() => setPos(p)}
              className={`px-2 py-0.5 rounded text-[10px] border ${
                pos === p ? "border-lamp text-lamp" : "border-border-subtle text-text-dim"}`}>
              {p === "all" ? "ALL" : p === "F" ? "FORWARDS" : "DEFENSE"}
            </button>
          ))}
          <select value={team} onChange={(e) => setTeam(e.target.value)}
            className="px-2 py-0.5 rounded text-[10px] bg-surface-3 border border-border-subtle text-text-secondary">
            <option value="all">ALL TEAMS</option>
            {teams.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
          <span className="text-[10px] text-text-dim self-center ml-auto tabular">
            {filtered.length} players
          </span>
        </div>
      </div>
      <div className="divide-y divide-border-subtle max-h-[28rem] overflow-y-auto">
        {filtered.slice(0, 50).map((b, i) => (
          <Link key={`${b.pid}-${i}`} href={`/players/${b.pid}`}
            className="flex items-center gap-2.5 px-3 py-1.5 text-xs hover:bg-surface-3 transition-colors">
            <span className={`tabular w-6 text-right ${i === 0 ? "text-lamp font-bold" : i < 3 ? "text-elite" : "text-text-dim"}`}>
              {i + 1}
            </span>
            <span className="flex-1 min-w-0 truncate">{b.name}</span>
            {b.team && (
              <span className="w-4 h-3.5 rounded-sm inline-flex items-center justify-center text-[7px] font-bold shrink-0"
                style={{ background: `${clubColor(b.team)}30`, color: clubColor(b.team) }}>
                {b.team}
              </span>
            )}
            <span className="tabular text-text-dim w-10 text-right">{b.toi_min}m</span>
            <span className="tabular font-bold text-ice w-14 text-right">{fmt(metric(b))}</span>
          </Link>
        ))}
        {filtered.length === 0 && (
          <div className="px-3 py-4 text-[11px] text-text-dim">no players match the filter</div>
        )}
      </div>
    </div>
  );
}
