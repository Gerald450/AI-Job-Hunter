import { describe, expect, it } from "vitest";

import { sponsorshipTag } from "@/lib/sponsorship-tag";

describe("sponsorshipTag", () => {
  it("tags an explicit offer as Sponsors!", () => {
    expect(
      sponsorshipTag({ no_sponsorship: false, sponsorship_available: true }),
    ).toBe("Sponsors!");
  });

  it("tags silence as Unknown so the company stays visible", () => {
    expect(
      sponsorshipTag({ no_sponsorship: false, sponsorship_available: null }),
    ).toBe("Unknown");
  });

  it("returns no tag when the posting explicitly refuses sponsorship", () => {
    expect(
      sponsorshipTag({
        no_sponsorship: true,
        sponsorship_available: false,
        recent_sponsor: true,
      }),
    ).toBeNull();
  });

  it("tags a silent posting as Recent Sponsor when filings match", () => {
    expect(
      sponsorshipTag({
        no_sponsorship: false,
        sponsorship_available: null,
        recent_sponsor: true,
      }),
    ).toBe("Recent Sponsor");
  });

  it("keeps an explicit offer as Sponsors! even when filings also match", () => {
    expect(
      sponsorshipTag({
        no_sponsorship: false,
        sponsorship_available: true,
        recent_sponsor: true,
      }),
    ).toBe("Sponsors!");
  });
});
