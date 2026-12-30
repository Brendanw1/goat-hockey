import { DataDate } from "@/components/DataDate";
import { getPlayers } from "@/lib/data-hockey";
import CompareClient from "@/components/CompareClient";

export const metadata = { title: "Player comparison" };
export const revalidate = 3600;

/** Side-by-side player comparison from the baked players.json. Server
 *  trims the payload to the compared fields (bio/usage/impact/edge).
 *  The data date is rendered here, on the server, and passed into the client header. */
export default async function ComparePage() {
  const playersDoc = await getPlayers();
  const { players } = playersDoc;
  const slim = players
    .filter((p) => p.pid && p.usage?.toi_min)
    .sort((a, b) => (b.usage?.toi_min ?? 0) - (a.usage?.toi_min ?? 0))
    .map((p) => {
      const e = p.edge ? p.edge[Object.keys(p.edge).sort().pop() as string] : undefined;
      return {
        pid: p.pid as number, name: p.name, team: p.team, pos: p.pos,
        age: p.age, h: p.h, w: p.w,
        games: p.usage?.games ?? 0, toi_min: p.usage?.toi_min ?? 0,
        toi_pg: p.usage?.toi_pg, shift_pg: p.usage?.shift_pg,
        cf_pct: p.impact?.cf_pct ?? null, gf_pct: p.impact?.gf_pct ?? null,
        ixg: p.impact?.ixg ?? null, ixg60: p.impact?.ixg60 ?? null,
        gf_minus_ixg: p.impact?.gf_minus_ixg ?? null,
        speed_max_mph: e?.speed_max_mph ?? null,
        speed_pct: e?.speed_pct != null ? Math.round(e.speed_pct * 100) : null,
        distance_mi: e?.distance_mi ?? null,
        bursts: e?.bursts_20plus ?? null,
      };
    });
  return <CompareClient players={slim} date={<DataDate doc={playersDoc} className="mt-1" />} />;
}
