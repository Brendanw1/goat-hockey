"use client";

/**
 * Shot map over the rink: hex-binned density (MoneyPuck-style) with goals
 * as gold rings and blocks as hollow marks. Hex coloring is by the bin's
 * MEDIAN DISTANCE band — a distance proxy for danger, NOT xG (xG arrives
 * when the plays backfill + model land; the legend says so in-text).
 *
 * Coordinates arrive pre-normalized: every shot attacks the +x net
 * (pipeline/build_shots.py §8), so the map reads left-to-right at one net.
 */
import { useMemo, useState } from "react";
import { Rink } from "@/components/Rink";
import type { ShotRow } from "@/lib/clubs";
import { clubColor } from "@/lib/clubs";

type Hex = { cx: number; cy: number; n: number; medD: number; goals: number };

function hexbin(shots: ShotRow[], size = 5): Hex[] {
  // pointy-top hex grid over the attacking half
  const cells = new Map<string, { xs: number[]; ys: number[]; goals: number }>();
  const W = size * Math.sqrt(3);
  const H = size * 1.5;
  for (const s of shots) {
    const row = Math.round((s.y + 42.5) / H);
    const col = Math.round((s.x - (row % 2 ? W / 2 : 0)) / W);
    const key = `${col}|${row}`;
    const cell = cells.get(key) ?? { xs: [], ys: [], goals: 0 };
    cell.xs.push(s.x);
    cell.ys.push(s.y);
    if (s.ty === "goal") cell.goals += 1;
    cells.set(key, cell);
  }
  const out: Hex[] = [];
  for (const [key, c] of cells) {
    const [colS, rowS] = key.split("|");
    const col = Number(colS), row = Number(rowS);
    const cx = col * W + (row % 2 ? W / 2 : 0);
    const cy = row * H - 42.5;
    const ds = c.xs.map((x, i) => Math.hypot(89 - x, c.ys[i])).sort((a, b) => a - b);
    out.push({ cx, cy, n: c.xs.length, medD: ds[Math.floor(ds.length / 2)], goals: c.goals });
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

export function ShotMap({
  shots,
  teamFilter,
  typeFilter,
}: {
  shots: ShotRow[];
  teamFilter: string | null;
  typeFilter: string | null;
}) {
  const [tilt, setTilt] = useState(true);
  const filtered = useMemo(
    () =>
      shots.filter(
        (s) =>
          (!teamFilter || s.t === teamFilter) &&
          (!typeFilter || s.ty === typeFilter),
      ),
    [shots, teamFilter, typeFilter],
  );
  const hexes = useMemo(() => hexbin(filtered.filter((s) => s.ty !== "block")), [filtered]);
  const blocks = useMemo(() => filtered.filter((s) => s.ty === "block"), [filtered]);
  const goals = useMemo(() => filtered.filter((s) => s.ty === "goal"), [filtered]);
  const maxN = Math.max(1, ...hexes.map((h) => h.n));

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
          {/* hex density */}
          {hexes.map((h) => (
            <polygon
              key={`${h.cx}|${h.cy}`}
              points={hexPoints(h.cx, -h.cy, 4.6)}
              fill={dangerColor(h.medD)}
              fillOpacity={0.12 + 0.5 * (h.n / maxN)}
              stroke="rgba(10,16,28,0.35)"
              strokeWidth={0.15}
            >
              <title>{`${h.n} shot${h.n > 1 ? "s" : ""} · median ${h.medD.toFixed(0)} ft · ${h.goals} goal${h.goals === 1 ? "" : "s"}`}</title>
            </polygon>
          ))}
          {/* blocks: hollow marks at the block point */}
          {blocks.map((b, i) => (
            <circle key={`b${i}`} cx={b.x} cy={-b.y} r={1.4} fill="none"
              stroke="rgba(120,134,160,0.8)" strokeWidth={0.35}>
              <title>{`${b.s || "unknown"} (BLK) — ${b.d} ft`}</title>
            </circle>
          ))}
          {/* goals: gold rings on top */}
          {goals.map((g, i) => (
            <g key={`g${i}`}>
              <circle cx={g.x} cy={-g.y} r={2.2} fill="none" stroke="var(--color-lamp)" strokeWidth={0.6} />
              <circle cx={g.x} cy={-g.y} r={0.9} fill="var(--color-lamp)" />
              <title>{`${g.s} (GOAL) — ${g.d} ft, ${g.st ?? "n/a"}, P${g.p}`}</title>
            </g>
          ))}
        </Rink>
      </div>

      {/* legend */}
      <div className="flex flex-wrap gap-x-5 gap-y-1 text-[10px] text-text-dim">
        <Legend swatch="var(--color-neg)" label="< 20 ft median (high-danger by distance)" />
        <Legend swatch="var(--color-lamp)" label="20–45 ft" />
        <Legend swatch="var(--color-elite)" label="45 ft +" />
        <Legend swatch="var(--color-lamp)" label="● goal" ring />
        <Legend swatch="rgba(120,134,160,0.8)" label="○ blocked (at block point)" ring />
        <span className="text-flag">distance proxy — NOT xG (xG lands with the model)</span>
      </div>
      {teamFilter && (
        <div className="text-[10px] text-text-dim">
          Team filter: <span style={{ color: clubColor(teamFilter) }}>{teamFilter}</span> — shots
          normalized to attack right regardless of period ends.
        </div>
      )}
    </div>
  );
}

function Legend({ swatch, label, ring }: { swatch: string; label: string; ring?: boolean }) {
  return (
    <span className="inline-flex items-center gap-1.5">
      <span
        className="inline-block w-3 h-3 rounded-[2px]"
        style={ring
          ? { border: `1.5px solid ${swatch}` }
          : { background: swatch, opacity: 0.75 }}
      />
      {label}
    </span>
  );
}
