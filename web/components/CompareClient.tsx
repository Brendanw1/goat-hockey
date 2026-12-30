"use client";

import Link from "next/link";
import { useMemo, useState, type ReactNode } from "react";
import { clubColor, clubInk } from "@/lib/clubs";

export type Slim = {
  pid: number; name: string; team: string | null; pos: string | null;
  age: number | null; h: number | null; w: number | null;
  games: number; toi_min: number; toi_pg: number | null; shift_pg: number | null;
  cf_pct: number | null; gf_pct: number | null;
  ixg: number | null; ixg60: number | null; gf_minus_ixg: number | null;
  speed_max_mph: number | null; speed_pct: number | null;
  distance_mi: number | null; bursts: number | null;
};

const fmt = (v: number | null | undefined, unit = "", d = 1) =>
  v == null ? "—" : `${v.toFixed(d)}${unit}`;

function Picker({ players, value, onChange, accent }: {
  players: Slim[]; value: number | null; onChange: (pid: number) => void; accent: string;
}) {
  const [q, setQ] = useState("");
  const opts = useMemo(() => {
    const t = q.trim().toLowerCase();
    return t ? players.filter((p) => p.name.toLowerCase().includes(t)).slice(0, 12) : [];
  }, [q, players]);
  const sel = players.find((p) => p.pid === value);
  return (
    <div className="relative flex-1">
      {sel ? (
        <div className="tile-edge rounded border p-3 bg-surface-2 flex items-center gap-3">
          <div className="w-11 h-11 rounded tile-edge border border-border-default flex items-center justify-center font-display text-base"
            style={{ borderColor: sel.team ? clubColor(sel.team) : undefined, color: sel.team ? clubColor(sel.team) : undefined }}>
            {sel.name.split(" ").map((w) => w[0]).slice(-2).join("")}
          </div>
          <div className="flex-1 min-w-0">
            <div className="text-sm font-bold truncate">{sel.name}</div>
            <div className="text-[10px] text-text-dim uppercase">
              {sel.pos} · {sel.team ?? "—"} · {sel.age ?? "—"}y · {fmt(sel.toi_min)}m TOI
            </div>
          </div>
          <button onClick={() => setQ("")} className="text-[10px] text-text-dim hover:text-text-primary uppercase tracking-widest"
            onClickCapture={() => onChange(0)}>
            change
          </button>
        </div>
      ) : (
        <>
          <input value={q} onChange={(e) => setQ(e.target.value)} autoFocus
            placeholder="search player…"
            className="w-full px-3 py-2 rounded border border-border-subtle bg-surface-2 text-sm placeholder:text-text-dim focus:border-ice outline-none" />
          {opts.length > 0 && (
            <div className="absolute z-10 mt-1 w-full rounded border border-border-subtle bg-surface-2 divide-y divide-border-subtle max-h-64 overflow-y-auto">
              {opts.map((p) => (
                <button key={p.pid} onClick={() => { onChange(p.pid); setQ(""); }}
                  className="w-full flex items-center gap-2 px-3 py-1.5 text-xs hover:bg-surface-3 text-left">
                  <span className="flex-1 truncate">{p.name}</span>
                  {p.team && <span className="text-[9px]" style={{ color: clubInk(p.team) }}>{p.team}</span>}
                  <span className="text-[9px] text-text-dim">{p.pos}</span>
                </button>
              ))}
            </div>
          )}
          <p className="text-[10px] text-text-dim mt-1" style={{ color: accent }}>pick a player to compare</p>
        </>
      )}
    </div>
  );
}

export default function CompareClient({ players, date }: { players: Slim[]; date?: ReactNode }) {
  const [a, setA] = useState<number | null>(null);
  const [b, setB] = useState<number | null>(null);
  const pa = players.find((p) => p.pid === a);
  const pb = players.find((p) => p.pid === b);

  const rows: Array<[string, (p: Slim) => string, (p: Slim) => number | null, boolean]> = [
    ["Games", (p) => String(p.games), (p) => p.games, false],
    ["TOI (min)", (p) => fmt(p.toi_min, "", 0), (p) => p.toi_min, false],
    ["TOI / game", (p) => fmt(p.toi_pg, "m", 1), (p) => p.toi_pg, false],
    ["Shifts / game", (p) => fmt(p.shift_pg, "", 1), (p) => p.shift_pg, false],
    ["CF%", (p) => fmt(p.cf_pct, "%", 1), (p) => p.cf_pct, true],
    ["GF%", (p) => fmt(p.gf_pct, "%", 1), (p) => p.gf_pct, true],
    ["ixG (GOAT v2)", (p) => fmt(p.ixg), (p) => p.ixg, false],
    ["ixG / 60", (p) => fmt(p.ixg60, "", 2), (p) => p.ixg60, false],
    ["G − ixG", (p) => p.gf_minus_ixg == null ? "—" : (p.gf_minus_ixg >= 0 ? `+${p.gf_minus_ixg.toFixed(1)}` : p.gf_minus_ixg.toFixed(1)),
      (p) => p.gf_minus_ixg, true],
    ["Max skating speed", (p) => fmt(p.speed_max_mph, " mph"), (p) => p.speed_max_mph, false],
    ["Speed league pct", (p) => p.speed_pct == null ? "—" : `${p.speed_pct}%`, (p) => p.speed_pct, true],
    ["Distance skated", (p) => fmt(p.distance_mi, " mi"), (p) => p.distance_mi, false],
    ["20+ mph bursts", (p) => p.bursts == null ? "—" : String(p.bursts), (p) => p.bursts, false],
  ];
  const better = (va: number | null, vb: number | null, higher: boolean) => {
    if (va == null || vb == null || va === vb) return 0;
    return (higher ? va > vb : va > vb) ? 1 : -1;
  };

  return (
    <div className="py-6 space-y-5">
      <header>
        <h1 className="font-display text-3xl tracking-wide">COMPARE</h1>
        <p className="text-sm text-text-secondary mt-1">
          Side-by-side from the baked mart — usage, on-ice impact, GOAT xG v2, EDGE skating.
        </p>
        {date}
      </header>

      <div className="flex gap-3 flex-col sm:flex-row">
        <Picker players={players} value={a} onChange={setA} accent="var(--color-ice)" />
        <Picker players={players} value={b} onChange={setB} accent="var(--color-lamp)" />
      </div>

      {pa && pb && (
        <div className="tile-edge rounded border border-border-subtle bg-surface-2 overflow-hidden">
          <div className="divide-y divide-border-subtle">
            {rows.map(([label, show, get, higher]) => {
              const w = better(get(pa), get(pb), higher);
              return (
                <div key={label} className="grid grid-cols-[1fr_auto_1fr] items-center px-3 py-2 text-xs">
                  <span className={`tabular text-right font-bold ${w === 1 ? "text-pos" : "text-text-secondary"}`}>
                    {show(pa)}
                  </span>
                  <span className="text-[9px] uppercase tracking-widest text-text-dim px-4 w-40 text-center">{label}</span>
                  <span className={`tabular font-bold ${w === -1 ? "text-pos" : "text-text-secondary"}`}>
                    {show(pb)}
                  </span>
                </div>
              );
            })}
          </div>
          <div className="px-3 py-2 border-t border-border-subtle flex items-center justify-between text-[10px] text-text-dim">
            <Link href={`/players/${pa.pid}`} className="hover:text-ice">{pa.name} profile →</Link>
            <span className="uppercase tracking-widest">green = edge on comparative stats</span>
            <Link href={`/players/${pb.pid}`} className="hover:text-ice">{pb.name} profile →</Link>
          </div>
        </div>
      )}
      {!pa && !pb && (
        <p className="text-[11px] text-text-dim">
          Pick two players above. Ordered by TOI; search covers all {players.length} tracked players.
        </p>
      )}
    </div>
  );
}
