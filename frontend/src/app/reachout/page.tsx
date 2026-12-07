import { PageHeader } from "@/components/layout/page-header";
import { ReachoutTracker } from "@/components/reachout/reachout-tracker";

export default function ReachoutPage() {
  return (
    <>
      <PageHeader
        eyebrow="Network"
        title="Reach out"
        description="People worth a message."
      />
      <ReachoutTracker />
    </>
  );
}