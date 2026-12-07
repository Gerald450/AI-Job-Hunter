import { ConferenceList } from "@/components/conferences/conference-list";
import { PageHeader } from "@/components/layout/page-header";

export default function ConferencesPage() {
  return (
    <>
      <PageHeader
        eyebrow="Discover"
        title="Conferences"
        description="U.S. events with student funding."
      />
      <ConferenceList />
    </>
  );
}
