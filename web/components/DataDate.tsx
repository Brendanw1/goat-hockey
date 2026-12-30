import type { ReactNode } from "react";
import { dataDateText, type Stamp } from "@/lib/dates";

/**
 * One document's data date, printed in a page header (plan, step 3). Three wordings: "games
 * through 28 Dec 2026" for the season in progress, "final: 2025-26" for a completed season,
 * "closed study, data to 16 Nov 2026" for a source that ended. A document that says nothing
 * gets a line in the flag colour instead of silence.
 *
 * A page built from several documents prints each block's own date, because they are not
 * the same: standings advance nightly, the model boards behind them do not.
 *
 * The caveat is always printed. On a live document it is the warning the nightly's data
 * date check requires before it will publish a document that is behind the league (a
 * standings table once froze for a week behind a fresh build time).
 */
export function DataDate({
  doc,
  lead,
  className = "",
}: {
  doc: Stamp | null | undefined;
  /** Words in front of the date, when a page needs its own sentence: lead + "final: 2025-26". */
  lead?: ReactNode;
  className?: string;
}) {
  const d = dataDateText(doc);
  // flag colour for a defect (no stamp at all) and for the staleness warning on a live document
  const warning = d.kind === "missing" || (doc?.status === "live" && !!doc?.caveat);
  return (
    <p data-datadate={d.kind} title={d.title} className={`text-xs text-text-dim ${className}`}>
      {lead}
      <span className={d.kind === "missing" ? "text-flag" : undefined}>{d.text}</span>
      {doc?.caveat ? (
        <span className={warning ? "text-flag" : "text-text-secondary"}> · {doc.caveat}</span>
      ) : null}
    </p>
  );
}
