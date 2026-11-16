/**
 * Client-safe constants + types shared by server fetchers and client
 * components. The fs/R2-backed fetchers live in data-hockey.ts (server
 * only); anything imported by a "use client" module must live here.
 */

export type ShotRow = {
  g: number; p: number; t: string; s: string; pid?: number;
  ty: "goal" | "sog" | "miss" | "block"; st: string | null;
  x: number; y: number; d: number; a: number; fl?: boolean; tm?: string;
  xg?: number | null; str?: string | null; en?: boolean | null;
};

/** NHL club colors, primary only — chips and dots, never judgment. */
const CLUB_COLORS: Record<string, string> = {
  ANA: "#B9975B", BOS: "#FFB81C", BUF: "#003087", CGY: "#D2001C", CAR: "#CC0000",
  CHI: "#CF0A2C", COL: "#6F263D", CBJ: "#002654", DAL: "#006847", DET: "#CE1126",
  EDM: "#041E42", FLA: "#C8102E", LAK: "#A2AAAD", MIN: "#154734", MTL: "#AF1E2D",
  NSH: "#FFB81C", NJD: "#CE1126", NYI: "#00539B", NYR: "#0038A8", OTT: "#C52032",
  PHI: "#F74902", PIT: "#FCB514", SJS: "#006D75", SEA: "#99D9F9", STL: "#002F87",
  TBL: "#002868", TOR: "#00205B", UTA: "#6CACE4", VAN: "#00205B", VGK: "#B4975A",
  WPG: "#041E42", WSH: "#C8102E",
};
export const clubColor = (abbr: string) => CLUB_COLORS[abbr] ?? "#5a6472";
