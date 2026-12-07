import type { ConferenceStats } from "@/types/conference";

function formatCount(value: number): string {
  return value.toLocaleString("en-US");
}

export function ConferenceStatsBar({ stats }: { stats: ConferenceStats }) {
  return (
    <div
      className="grid grid-cols-2 gap-3 sm:grid-cols-4"
      data-testid="conference-stats"
    >
      <StatCard
        label="Relevant conferences"
        value={stats.recommended}
        dot="bg-zinc-400"
      />
      <StatCard
        label="With student funding"
        value={stats.with_funding}
        dot="bg-amber-500"
      />
      <StatCard
        label="Deadlines this month"
        value={stats.deadlines_this_month}
        dot="bg-rose-500"
      />
      <StatCard label="Travel grants" value={stats.travel_grants} dot="bg-blue-500" />
    </div>
  );
}

function StatCard({
  label,
  value,
  dot,
}: {
  label: string;
  value: number;
  dot: string;
}) {
  return (
    <div className="rounded-2xl border border-zinc-200/80 bg-white px-4 py-3.5">
      <div className="flex items-start gap-2">
        <span className={`mt-1 size-1.5 shrink-0 rounded-full ${dot}`} aria-hidden />
        <p className="text-[11px] font-medium uppercase tracking-wide text-zinc-500">
          {label}
        </p>
      </div>
      <p className="mt-2 text-2xl font-semibold tabular-nums tracking-tight text-zinc-950">
        {formatCount(value)}
      </p>
    </div>
  );
}
