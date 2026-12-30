/**
 * The data date of a document (pipeline/docstamp.py): which games it covers, and when it
 * was built. Safe to import from a client component: nothing here reads the server's data.
 *
 * A document that says nothing about its coverage still gets a line on the page, in the
 * flag colour, because silence on a page is how a frozen table goes unnoticed.
 */
export type Stamp = {
  /** The last game the document covers, "YYYY-MM-DD", or null. */
  through?: string | null;
  /** live: the season in progress. final: a completed season. closed: a source that ended.
   *  none: a document with no data date of its own, the ledger. */
  status?: "live" | "final" | "closed" | "none";
  /** The first year of the season, or null for more than one season. */
  season_start?: number | null;
  /** What a visitor should know. On a live document it is the warning the check asks for. */
  caveat?: string | null;
  /** When the file was written, UTC. */
  built_at?: string;
};

/** 2026 -> "2026-27" */
export const seasonLabel = (start: number) => `${start}-${String(start + 1).slice(2)}`;

/** "2026-12-28" -> "28 Dec 2026", or "28 Dec" without the year. Never throws on junk. */
export const shortDate = (iso: string | null | undefined, year = true) => {
  if (!iso) return "an unknown date";
  const d = new Date(`${iso}T12:00:00Z`);
  if (Number.isNaN(d.getTime())) return "an unknown date";
  return d.toLocaleDateString("en-GB", year
    ? { day: "numeric", month: "short", year: "numeric" }
    : { day: "numeric", month: "short" });
};

export type DateKind = "live" | "final" | "closed" | "none" | "missing";

/** The wording of a data date. The same on every page. */
export function dataDateText(doc: Stamp | null | undefined): { kind: DateKind; text: string; title: string } {
  if (!doc || doc.through === undefined || doc.status === undefined) {
    return { kind: "missing", text: "no data date on this document yet", title: "The document does not say which games it covers." };
  }
  const through = doc.through ?? null;
  const last = through ? `last game ${shortDate(through)}` : "no last game recorded";
  const built = doc.built_at ? `built ${shortDate(doc.built_at.slice(0, 10))}` : "build time not recorded";
  const title = `${last}; ${built} (UTC)`;
  if (doc.status === "live" && through) return { kind: "live", text: `games through ${shortDate(through)}`, title };
  // a completed season is named by its seasons; its last game rides along in the hover title
  if (doc.status === "final") {
    return { kind: "final", text: doc.season_start ? `final: ${seasonLabel(doc.season_start)}` : "final", title };
  }
  if (doc.status === "closed" && through) return { kind: "closed", text: `closed study, data to ${shortDate(through)}`, title };
  return { kind: "none", text: "no single data date", title };
}
