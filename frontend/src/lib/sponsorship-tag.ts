import type { Job } from "@/types/job";

/** Shown on every job that stays in the feed. Explicit refusals are omitted. */
export type SponsorshipTag = "Sponsors!" | "Recent Sponsor" | "Unknown";

export function sponsorshipTag(
  job: Pick<Job, "no_sponsorship" | "sponsorship_available" | "recent_sponsor">,
): SponsorshipTag | null {
  if (job.no_sponsorship || job.sponsorship_available === false) return null;
  if (job.sponsorship_available === true) return "Sponsors!";
  if (job.recent_sponsor) return "Recent Sponsor";
  return "Unknown";
}

export function sponsorshipTagClass(tag: SponsorshipTag): string {
  if (tag === "Sponsors!") {
    return "bg-emerald-50 text-emerald-800 ring-emerald-200";
  }
  if (tag === "Recent Sponsor") {
    return "bg-sky-50 text-sky-800 ring-sky-200";
  }
  return "bg-slate-100 text-slate-700 ring-slate-200";
}

export function sponsorshipTagTitle(
  tag: SponsorshipTag,
  job: Pick<
    Job,
    "sponsorship_match" | "recent_sponsor_filings" | "recent_sponsor_name"
  >,
): string {
  if (tag === "Sponsors!") {
    return job.sponsorship_match
      ? `Posting says: ${job.sponsorship_match}`
      : "Posting explicitly offers sponsorship";
  }
  if (tag === "Recent Sponsor") {
    const count = job.recent_sponsor_filings ?? 0;
    const filings =
      count === 1 ? "1 certified software H-1B" : `${count} certified software H-1Bs`;
    const legal = job.recent_sponsor_name ? ` (${job.recent_sponsor_name})` : "";
    return `${filings} in FY2026${legal}. This posting does not say. Verify on the listing.`;
  }
  return "Posting does not say whether they sponsor. Verify on the listing.";
}
