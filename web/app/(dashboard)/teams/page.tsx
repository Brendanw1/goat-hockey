import Link from "next/link";
import { DataDate } from "@/components/DataDate";
import { clubColor, getTeams, seasonLabel, type TeamRow } from "@/lib/data-hockey";

export const metadata = { title: "Teams" };
export const revalidate = 300;

export default async function TeamsPage() {
  const teams = await getTeams();
  const { season, rows } = teams;
  const byConf = (conf: string) => rows.filter((r) => r.conf === conf);

  return (
    <div className="py-6 space-y-8">
      <header>
        <h1 className="font-display text-3xl tracking-wide">TEAMS</h1>
        <p className="text-sm text-text-secondary mt-1">
          {seasonLabel(season)} standings, rebuilt from the league&apos;s game results and checked
          against its own table. Rest is the average number of days between games over the last 10.
        </p>
        <DataDate doc={teams} className="mt-1" />
      </header>
      <div className="grid xl:grid-cols-2 gap-8">
        <Table title="Eastern" list={byConf("Eastern")} />
        <Table title="Western" list={byConf("Western")} />
      </div>
    </div>
  );
}

function Table({ title, list }: { title: string; list: TeamRow[] }) {
  return (
    <section>
      <h2 className="font-display text-xl mb-2">{title}</h2>
      <div className="tile-edge rounded border border-border-subtle bg-surface-2 overflow-hidden">
        <table className="w-full text-xs">
          <thead>
            <tr className="text-text-dim text-[10px] uppercase tracking-widest border-b border-border-subtle">
              <th className="text-left font-normal px-3 py-1.5">Team</th>
              <th className="text-right font-normal px-2">GP</th>
              <th className="text-right font-normal px-2">W</th>
              <th className="text-right font-normal px-2">L</th>
              <th className="text-right font-normal px-2">OTL</th>
              <th className="text-right font-normal px-2">Pts</th>
              <th className="text-right font-normal px-2">RW</th>
              <th className="text-right font-normal px-2">ROW</th>
              <th className="text-right font-normal px-2">GD</th>
              <th className="text-right font-normal px-3">Rest</th>
            </tr>
          </thead>
          <tbody>
            {list.map((t) => (
              <tr key={t.abbr} className="border-b border-border-subtle last:border-0 hover:bg-white/[0.03]">
                <td className="px-3 py-1.5">
                  <Link href={`/teams/${t.abbr}`} className="flex items-center gap-2 hover:text-ice">
                    <span className="w-2 h-2 rounded-sm" style={{ background: clubColor(t.abbr) }} />
                    <span className="font-semibold w-9">{t.abbr}</span>
                    <span className="text-text-secondary hidden sm:inline">{t.name}</span>
                  </Link>
                </td>
                <td className="tabular text-right px-2 text-text-secondary">{t.gp}</td>
                <td className="tabular text-right px-2">{t.w}</td>
                <td className="tabular text-right px-2 text-text-dim">{t.l}</td>
                <td className="tabular text-right px-2 text-text-dim">{t.otl}</td>
                <td className="tabular text-right px-2 font-bold text-elite">{t.pts}</td>
                <td className="tabular text-right px-2 text-text-dim">{t.rw}</td>
                <td className="tabular text-right px-2 text-text-dim">{t.row}</td>
                <td className="tabular text-right px-2"
                  style={{ color: t.gd > 0 ? "var(--color-pos)" : t.gd < 0 ? "var(--color-neg)" : undefined }}>
                  {t.gd > 0 ? "+" : ""}{t.gd}
                </td>
                <td className="tabular text-right px-3"
                  style={{ color: t.rest_last10 < 1.9 ? "var(--color-neg)" : t.rest_last10 > 2.4 ? "var(--color-pos)" : undefined }}>
                  {t.rest_last10.toFixed(1)}d
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
