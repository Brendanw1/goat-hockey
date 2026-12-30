"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { clubInk } from "@/lib/clubs";
import { shortDate } from "@/lib/dates";
import type { RankDoc, RankGoalie, RankSkater } from "@/lib/data-hockey";

const GROUPS = [
  { k: "C", label: "Centers" }, { k: "L", label: "Left wings" }, { k: "R", label: "Right wings" },
  { k: "D", label: "Defensemen" }, { k: "G", label: "Goalies" },
] as const;
type Group = (typeof GROUPS)[number]["k"];
type Sort = "c60" | "x60" | "xa60" | "xg" | "gx" | "off";
const SORTS: { k: Sort; label: string }[] = [
  { k: "c60", label: "Created / 60" }, { k: "x60", label: "Own xG / 60" },
  { k: "xa60", label: "Expected assists / 60" }, { k: "xg", label: "Total xG" },
  { k: "gx", label: "Goals above xG" }, { k: "off", label: "RAPM offense" },
];
const SHOWN = 40;

const plus = (v: number | null, d = 1) => (v == null ? "—" : `${v > 0 ? "+" : ""}${v.toFixed(d)}`);
const pill = (on: boolean) =>
  `px-3 py-1.5 rounded text-xs border transition-colors ${
    on ? "border-ice text-ice bg-ice/10" : "border-border-subtle text-text-secondary hover:text-text-primary"}`;

/** Places gained or lost against the rank on own shots alone. */
function Move({ rk, was }: { rk: number; was: number }) {
  const d = was - rk;
  if (d === 0) return <span className="text-text-dim">=</span>;
  return <span className={d > 0 ? "text-pos" : "text-neg"}>{d > 0 ? `▲ ${d}` : `▼ ${-d}`}</span>;
}
const rate = (v: number | undefined) => (v == null ? "—" : v.toFixed(2));
const range = (lo: number | undefined, hi: number | undefined) =>
  lo == null || hi == null ? "—" : lo === hi ? String(lo) : `${lo} to ${hi}`;

function Name({ pid, name, team }: { pid: number | null; name: string; team: string }) {
  return (
    <span className="flex items-center gap-2">
      {pid ? <Link href={`/players/${pid}`} className="hover:text-ice">{name}</Link> : name}
      <span className="text-[10px] font-bold" style={{ color: clubInk(team) }}>{team}</span>
    </span>
  );
}

export default function RankBoard({ doc }: { doc: RankDoc }) {
  const years = Object.keys(doc.seasons).sort().reverse();
  const [year, setYear] = useState(years[years.length - 1]);
  const [group, setGroup] = useState<Group>("C");
  const [young, setYoung] = useState(false);
  const [sort, setSort] = useState<Sort>("c60");
  const [all, setAll] = useState(false);
  const s = doc.seasons[year];
  const isYoung = (age: number | null) => age != null && age < 25;

  const skaters = useMemo(() => {
    const rows = s.skaters.filter((r) => r.pos === group && (!young || isYoung(r.age)));
    return [...rows].sort((a, b) => (b[sort] ?? -Infinity) - (a[sort] ?? -Infinity));
  }, [s, group, young, sort]);
  const goalies = useMemo(() => s.goalies.filter((r) => !young || isYoung(r.age)), [s, young]);
  const n = group === "G" ? goalies.length : skaters.length;
  const cut = all ? n : SHOWN;
  const th = "font-normal px-2 py-2 text-right whitespace-nowrap";
  const td = "tabular px-2 py-1.5 text-right";

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-2 items-center">
        {years.map((y) => (
          <button key={y} type="button" aria-pressed={y === year} onClick={() => setYear(y)} className={pill(y === year)}>
            {doc.seasons[y].label}
          </button>
        ))}
        <span className="w-2" />
        {GROUPS.map((g) => (
          <button key={g.k} type="button" aria-pressed={g.k === group} onClick={() => { setGroup(g.k); setAll(false); }}
            className={pill(g.k === group)}>
            {g.label}
          </button>
        ))}
        <span className="w-2" />
        <button type="button" aria-pressed={young} onClick={() => setYoung(!young)} className={pill(young)}>Under 25</button>
      </div>
      <div className="flex flex-wrap gap-2 items-center text-xs text-text-dim">
        {group !== "G" && (
          <label className="flex items-center gap-2">
            Order by
            <select value={sort} onChange={(e) => setSort(e.target.value as Sort)}
              className="px-2 py-1 rounded bg-surface-3 border border-border-subtle text-text-secondary">
              {SORTS.map((x) => <option key={x.k} value={x.k}>{x.label}</option>)}
            </select>
          </label>
        )}
        <span>
          {n} players with {group === "G" ? `${s.shot_floor}+ shots faced` : `${s.min_floor}+ even-strength minutes`},{" "}
          games through {shortDate(s.through)}{s.status === "final" ? ` (${s.label}, final)` : ""}. Age on January 31.
        </span>
      </div>

      <div className="tile-edge rounded border border-border-subtle bg-surface-2 overflow-x-auto">
        <table className="w-full text-xs">
          {group === "G" ? (
            <>
              <thead>
                <tr className="text-text-dim text-[10px] uppercase tracking-widest border-b border-border-subtle">
                  <th className={th}>#</th><th className="font-normal px-2 text-left">Goalie</th><th className={th}>Age</th>
                  <th className={th}>Shots</th><th className={th}>Goals</th><th className={th}>xG faced</th>
                  <th className={th}>Save %</th><th className={th}>Goals saved</th>
                </tr>
              </thead>
              <tbody>
                {goalies.slice(0, cut).map((r: RankGoalie, i) => (
                  <tr key={`${r.name}-${r.team}`} className="border-b border-border-subtle last:border-0 hover:bg-white/[0.03]">
                    <td className={`${td} text-text-dim`}>{young ? i + 1 : r.rk}</td>
                    <td className="px-2"><Name {...r} /></td>
                    <td className={`${td} text-text-secondary`}>{r.age ?? "—"}</td>
                    <td className={`${td} text-text-secondary`}>{r.sa}</td><td className={td}>{r.ga}</td>
                    <td className={td}>{r.xga.toFixed(1)}</td><td className={td}>{r.sv.toFixed(3).slice(1)}</td>
                    <td className={`${td} font-bold text-ice`}>{plus(r.gsax)}</td>
                  </tr>
                ))}
              </tbody>
            </>
          ) : (
            <>
              <thead>
                <tr className="text-text-dim text-[10px] uppercase tracking-widest border-b border-border-subtle">
                  <th className={th}>#</th><th className="font-normal px-2 text-left">Player</th><th className={th}>Age</th>
                  <th className={th}>EV min</th><th className={th}>xG</th>
                  <th className={th}>Own xG / 60</th><th className={th}>Exp. assists / 60</th><th className={th}>Created / 60</th>
                  <th className={th}>Was</th><th className={th}>Move</th><th className={th}>Likely range</th>
                  <th className={th}>Goals − xG</th><th className={th}>RAPM off</th><th className={th}>RAPM def</th>
                </tr>
              </thead>
              <tbody>
                {skaters.slice(0, cut).map((r: RankSkater, i) => (
                  <tr key={`${r.name}-${r.team}-${r.pid}`} className="border-b border-border-subtle last:border-0 hover:bg-white/[0.03]">
                    <td className={`${td} text-text-dim`}>{i + 1}</td>
                    <td className="px-2"><Name {...r} /></td>
                    <td className={`${td} text-text-secondary`}>{r.age ?? "—"}</td>
                    <td className={`${td} text-text-secondary`}>{r.min}</td><td className={td}>{r.xg.toFixed(1)}</td>
                    <td className={td}>{rate(r.x60)}</td><td className={td}>{rate(r.xa60)}</td>
                    <td className={`${td} font-bold text-ice`}>{rate(r.c60)}</td>
                    <td className={`${td} text-text-dim`}>{r.was}</td><td className={td}><Move {...r} /></td>
                    <td className={`${td} text-text-secondary`}>{range(r.lo, r.hi)}</td>
                    <td className={td}>{plus(r.gx)}</td>
                    <td className={`${td} text-text-secondary`}>{plus(r.off)}</td>
                    <td className={`${td} text-text-secondary`}>{plus(r.def)}</td>
                  </tr>
                ))}
              </tbody>
            </>
          )}
        </table>
      </div>
      {n > SHOWN && (
        <button type="button" onClick={() => setAll(!all)} className="text-xs text-ice hover:underline">
          {all ? `Show the first ${SHOWN}` : `Show all ${n}`}
        </button>
      )}
      {group !== "G" && (
        <p className="text-[11px] text-text-dim">
          The number in the first column is the row&apos;s place in the order chosen above. Was and Move compare the rank on
          chances created with the rank on own shots alone, inside the same position. Likely range is where the rank on
          chances created lands in 8 of 10 resamplings of the season&apos;s games. RAPM defense counts chances allowed, so a
          minus is good. A dash means no RAPM for a player with too few games through 2025-26.
        </p>
      )}
    </div>
  );
}
