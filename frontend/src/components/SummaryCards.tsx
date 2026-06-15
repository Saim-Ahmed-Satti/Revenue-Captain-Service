import { isHighPriority } from "../utils/labels";
import type { ActionItem } from "../types/api";

interface SummaryCardsProps {
  candidateActions: ActionItem[];
  schoolActions: ActionItem[];
}

interface SummaryCardProps {
  label: string;
  value: number;
  hint?: string;
}

function SummaryCard({ label, value, hint }: SummaryCardProps) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <p className="text-sm font-medium text-slate-500">{label}</p>
      <p className="mt-2 text-3xl font-semibold text-slate-900">{value}</p>
      {hint && <p className="mt-1 text-xs text-slate-400">{hint}</p>}
    </div>
  );
}

export function SummaryCards({ candidateActions, schoolActions }: SummaryCardsProps) {
  const allActions = [...candidateActions, ...schoolActions];
  const highPriorityCount = allActions.filter((a) =>
    isHighPriority(a.priority_score),
  ).length;

  return (
    <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <SummaryCard
        label="Candidate Actions"
        value={candidateActions.length}
        hint="Pending candidate workflows"
      />
      <SummaryCard
        label="School Route Actions"
        value={schoolActions.length}
        hint="Pending school office workflows"
      />
      <SummaryCard
        label="Total Actions"
        value={allActions.length}
        hint="Combined queue size"
      />
      <SummaryCard
        label="High Priority"
        value={highPriorityCount}
        hint="Score ≥ 70"
      />
    </section>
  );
}
