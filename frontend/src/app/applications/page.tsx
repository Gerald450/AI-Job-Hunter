import { ApplicationsTracker } from "@/components/applications/applications-tracker";
import { PageHeader } from "@/components/layout/page-header";

export default function ApplicationsPage() {
  return (
    <>
      <PageHeader
        eyebrow="Pipeline"
        title="Applications"
        description="Jobs and conferences you're tracking."
      />
      <ApplicationsTracker />
    </>
  );
}
