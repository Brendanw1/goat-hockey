"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { clubColor, clubInk } from "@/lib/clubs";

type Skater = {
  nhl_pid: number; pid: number | null; name: string; team: string | null; pos: string | null;
  gp: number; goals: number; assists: number; points: number; plus_minus: number; pim: number;
  hits: number; blocks: number; shots: number; takeaways: number; giveaways: number;
  pp_goals: number; toi_min: number;
};
type Goalie = {
  nhl_pid: number; pid: number | null; name: string; team: string | null; gp: number;
  wins: number; saves: number; shots_against: number; ga: number; toi_min: number;
  save_pctg: number | null; gaa: number | null;
};
type Col = { key: string; label: string; asc?: boolean; decimals?: number; signed?: boolean };
type Row = Record<string, string | number | null>;

const SKATER_COLS: Col[] = [
  { key: "points", label: "Points" },
  { key: "goals", label: "Goals" },
  { key: "assists", label: "Assists" },
  { key: "ppg", label: "Points / game", decimals: 2 },
  { key: "plus_minus", label: "Plus / minus", signed: true },
  { key: "hits", label: "Hits" },
  { key: "blocks", label: "Blocks" },
  { key: "takeaways", label: "Takeaways" },
  { key: "giveaways", label: "Giveaways" },
  { key: "pp_goals", label: "PP goals" },
  { key: "pim", label: "PIM" },
  { key: "shots", label: "Shots on goal" },
  { key: "toi_min", label: "TOI (min)" },
];
const GOALIE_COLS: Col[] = [
  { key: "save_pctg", label: "SV%", decimals: 3 },
  { key: "gaa", label: "GAA", asc: true, decimals: 2 },
  { key: "wins", label: "Wins" },
  { key: "saves", label: "Saves" },
  { key: "shots_against", label: "Shots faced" },
  { key: "gp", label: "Games" },
  { key: "toi_min", label: "TOI (min)" },
];

const show = (v: number | null | undefined, c: Col) =>
  v == null ? "—"
  : c.decimals != null ? v.toFixed(c.decimals)
  : c.signed && v > 0 ? `+${v}`
  : String(v);

/** Counted box-score stats for one season: skaters or goalies, ranked by any
 *  column, filtered by team. `pid` is the player page's id; a row without one
 *  has no page and is shown without a link. */
export default function BoxBoards({ skaters, goalies, caption }: {
  skaters: Skater[]; goalies: Goalie[]; caption: string;
}) {
  const [group, setGroup] = useState<"skaters" | "goalies">("skaters");
  const [colIx, setColIx] = useState(0);
  const [team, setTeam] = useState("all");
  const cols = group === "skaters" ? SKATER_COLS : GOALIE_COLS;
  const col = cols[Math.min(colIx, cols.length - 1)];
  const teams = useMemo(
    () => Array.from(new Set([...skaters, ...goalies].map((p) => p.team).filter((t): t is string => !!t))).sort(),
    [skaters, goalies]);
  const rows: Row[] = useMemo(() => {
    const pool: Row[] = group === "skaters"
      ? skaters.map((s) => ({ ...s, ppg: s.points / s.gp }))
      : goalies.map((g) => ({ ...g }));
    const rank = (r: Row) =>
      r[col.key] == null ? (col.asc ? Infinity : -Infinity) : Number(r[col.key]);
    return pool
      .filter((r) => team === "all" || r.team === team)
      .sort((a, b) => (col.asc ? rank(a) - rank(b) : rank(b) - rank(a)));
  }, [group, skaters, goalies, team, col]);

  return (
    <div className="tile-edge rounded border border-border-subtle bg-surface-2">
      <div className="px-3 pt-2.5 pb-2 border-b border-border-subtle space-y-2">
        <div className="flex flex-wrap gap-1">
          {cols.map((c, i) => (
            <button key={c.key} onClick={() => setColIx(i)}
              className={`px-2 py-1 rounded text-[10px] border transition-colors ${
                i === colIx ? "border-ice text-ice bg-ice/10" : "border-border-subtle text-text-secondary hover:text-text-primary"}`}>
              {c.label}
            </button>
          ))}
        </div>
        <div className="flex items-center gap-2 flex-wrap">
          <span className="text-[10px] text-text-dim">{caption}</span>
          <span className="flex-1" />
          {(["skaters", "goalies"] as const).map((g) => (
            <button key={g} onClick={() => { setGroup(g); setColIx(0); }}
              className={`px-2 py-0.5 rounded text-[10px] border ${
                group === g ? "border-lamp text-lamp" : "border-border-subtle text-text-dim"}`}>
              {g === "skaters" ? "SKATERS" : "GOALIES"}
            </button>
          ))}
          <select value={team} onChange={(e) => setTeam(e.target.value)} aria-label="Team"
            className="px-2 py-0.5 rounded text-[10px] bg-surface-3 border border-border-subtle text-text-secondary">
            <option value="all">ALL TEAMS</option>
            {teams.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
          <span className="text-[10px] text-text-dim tabular">{rows.length}</span>
        </div>
      </div>
      <div className="divide-y divide-border-subtle max-h-[30rem] overflow-y-auto">
        {rows.slice(0, 75).map((r, i) => {
          const team = typeof r.team === "string" ? r.team : null;
          const line = (
            <>
              <span className={`tabular w-6 text-right shrink-0 ${i === 0 ? "text-lamp font-bold" : i < 3 ? "text-elite" : "text-text-dim"}`}>
                {i + 1}
              </span>
              <span className="flex-1 min-w-0 truncate">{r.name}</span>
              {team && (
                <span className="w-5 h-3.5 rounded-sm inline-flex items-center justify-center text-[7px] font-bold shrink-0"
                  style={{ background: `${clubColor(team)}30`, color: clubInk(team) }}>
                  {team}
                </span>
              )}
              <span className="tabular text-text-dim w-10 text-right shrink-0">{r.pos ?? "G"}</span>
              <span className="tabular text-text-dim w-10 text-right shrink-0">{r.gp} GP</span>
              <span className="tabular font-bold text-ice w-16 text-right shrink-0">
                {show(r[col.key] as number | null, col)}
              </span>
            </>
          );
          return r.pid ? (
            <Link key={r.nhl_pid} href={`/players/${r.pid}`}
              className="flex items-center gap-2.5 px-3 py-1.5 text-xs hover:bg-surface-3 transition-colors">
              {line}
            </Link>
          ) : (
            <div key={r.nhl_pid} className="flex items-center gap-2.5 px-3 py-1.5 text-xs">{line}</div>
          );
        })}
        {rows.length === 0 && (
          <div className="px-3 py-4 text-[11px] text-text-dim">no players match the filter</div>
        )}
      </div>
    </div>
  );
}
