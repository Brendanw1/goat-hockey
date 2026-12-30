import { DataDate } from "@/components/DataDate";
import { getMeta, getReads } from "@/lib/data-hockey";

export const metadata = { title: "Methods — the pre-registered reads ledger" };
export const revalidate = 3600;

/** The evidence ledger, rendered. §-sections with their verdicts; FAILs
 *  stay in history — that is what makes the PASSes believable. */
export default async function MethodsPage() {
  const [reads, meta] = await Promise.all([getReads(), getMeta()]);
  const { sections } = reads;
  const badge = (v: string | null) =>
  v === "PASS" ? { color: "var(--color-pos)", label: "PASS" }
    : v === "FAIL" ? { color: "var(--color-neg)", label: "FAIL" }
    : v ? { color: "var(--color-flag)", label: v }
    : { color: "var(--color-text-dim)", label: "OPEN" };

  return (
    <div className="py-6 space-y-6">
      <header>
        <h1 className="font-display text-3xl tracking-wide">METHODS</h1>
        <p className="text-sm text-text-secondary mt-1 max-w-2xl">
          Every model claim is pre-registered — hypothesis, gate, data window — before the run,
          then judged PASS/FAIL and never edited after the fact. {meta.note}
        </p>
        <DataDate doc={reads} className="mt-1" />
      </header>

      <div className="space-y-3">
        {sections.map((r) => {
          const b = badge(r.verdict);
          return (
            <section key={r.id} className="tile-edge rounded border border-border-subtle bg-surface-2 p-4">
              <div className="flex items-center justify-between gap-3 flex-wrap">
                <h2 className="tabular text-sm font-bold text-ice">{r.id} — {r.title.split("—")[0].trim()}</h2>
                <div className="flex items-center gap-2">
                  {r.preregistered && (
                    <span className="text-[9px] uppercase tracking-widest text-flag border border-flag rounded px-1.5 py-0.5">
                      pre-registered
                    </span>
                  )}
                  <span className="text-[10px] font-bold uppercase tracking-widest px-2 py-0.5 rounded border"
                    style={{ color: b.color, borderColor: b.color }}>
                    {b.label}
                  </span>
                </div>
              </div>
              <pre className="mt-3 text-xs text-text-secondary whitespace-pre-wrap font-sans leading-relaxed">
                {r.body}
              </pre>
            </section>
          );
        })}
      </div>
    </div>
  );
}
