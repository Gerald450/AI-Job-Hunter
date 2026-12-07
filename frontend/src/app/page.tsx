import { JobList } from "@/components/jobs/job-list";
import { PageHeader } from "@/components/layout/page-header";

export default function HomePage() {
  return (
    <>
      <PageHeader
        eyebrow="Today"
        title="Jobs"
        description="This week's roles. Open to sponsorship."
      />
      <JobList />
    </>
  );
}
