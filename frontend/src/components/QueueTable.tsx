import { EmptyState } from "./EmptyState";
import { StatusBadge } from "./StatusBadge";
import type { ActionItem } from "../types/api";
import { formatInstitutionId, formatPriority } from "../utils/format";
import {
  formatActionType,
  getActionCategory,
  isUrgentAction,
} from "../utils/labels";

interface QueueTableProps {
  title: string;
  actions: ActionItem[];
  kind: "candidate" | "school_route";
  emptyMessage: string;
}

function CategoryBadge({ actionType }: { actionType: string }) {
  const category = getActionCategory(actionType);
  if (!category) return null;

  const variant =
    category === "Duplicate"
      ? "warning"
      : category === "Stale"
        ? "info"
        : category === "Bounced"
          ? "danger"
          : "neutral";

  return <StatusBadge label={category} variant={variant} />;
}

export function QueueTable({ title, actions, kind, emptyMessage }: QueueTableProps) {
  const sorted = [...actions].sort(
    (a, b) => b.priority_score - a.priority_score,
  );

  return (
    <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
      <div className="border-b border-slate-100 px-5 py-4">
        <h2 className="text-lg font-semibold text-slate-900">{title}</h2>
        <p className="mt-0.5 text-sm text-slate-500">
          {sorted.length} pending action{sorted.length === 1 ? "" : "s"}, ranked
          by priority
        </p>
      </div>

      {sorted.length === 0 ? (
        <div className="p-5">
          <EmptyState message={emptyMessage} />
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-100 text-sm">
            <thead className="bg-slate-50">
              <tr>
                <th className="px-4 py-3 text-left font-medium text-slate-600">
                  Priority
                </th>
                <th className="px-4 py-3 text-left font-medium text-slate-600">
                  {kind === "candidate" ? "Candidate / App ID" : "Institution"}
                </th>
                <th className="px-4 py-3 text-left font-medium text-slate-600">
                  Recommended Action
                </th>
                <th className="px-4 py-3 text-left font-medium text-slate-600">
                  Reason
                </th>
                <th className="px-4 py-3 text-left font-medium text-slate-600">
                  Status
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {sorted.map((action) => {
                const urgent = isUrgentAction(
                  action.action_type,
                  action.priority_score,
                );
                return (
                  <tr
                    key={action.id}
                    className={urgent ? "bg-amber-50/60" : "bg-white"}
                  >
                    <td className="whitespace-nowrap px-4 py-3 font-semibold text-slate-900">
                      {formatPriority(action.priority_score)}
                    </td>
                    <td className="px-4 py-3">
                      <div className="font-medium text-slate-900">
                        {kind === "school_route"
                          ? formatInstitutionId(action.target_id)
                          : action.target_id}
                      </div>
                      {kind === "school_route" && (
                        <div className="text-xs text-slate-400">
                          {action.target_id}
                        </div>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-medium text-slate-800">
                          {formatActionType(action.action_type)}
                        </span>
                        <CategoryBadge actionType={action.action_type} />
                      </div>
                    </td>
                    <td className="max-w-md px-4 py-3 text-slate-600">
                      {action.reason}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3">
                      <StatusBadge
                        label={action.status}
                        variant={
                          action.status === "pending" ? "warning" : "neutral"
                        }
                      />
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
