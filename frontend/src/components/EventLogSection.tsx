import { StatusBadge } from "./StatusBadge";
import { EmptyState } from "./EmptyState";
import type { AuditEvent } from "../types/api";
import { formatTimestamp } from "../utils/format";
import { formatEventType } from "../utils/labels";

interface EventLogSectionProps {
  events: AuditEvent[];
}

const RECENT_LIMIT = 25;

export function EventLogSection({ events }: EventLogSectionProps) {
  const recent = [...events]
    .sort(
      (a, b) =>
        new Date(b.created_at).getTime() - new Date(a.created_at).getTime(),
    )
    .slice(0, RECENT_LIMIT);

  const eventVariant = (eventType: string) => {
    if (eventType === "action_generated") return "success" as const;
    if (eventType === "action_deduplicated") return "info" as const;
    if (eventType === "worker_completed" || eventType === "worker_started")
      return "neutral" as const;
    return "warning" as const;
  };

  return (
    <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
      <div className="border-b border-slate-100 px-5 py-4">
        <h2 className="text-lg font-semibold text-slate-900">Event Log</h2>
        <p className="mt-0.5 text-sm text-slate-500">
          Latest worker audit events (most recent {RECENT_LIMIT})
        </p>
      </div>

      {recent.length === 0 ? (
        <div className="p-5">
          <EmptyState message="No events recorded yet. Run the worker to generate audit entries." />
        </div>
      ) : (
        <div className="max-h-80 overflow-y-auto">
          <table className="min-w-full divide-y divide-slate-100 text-sm">
            <thead className="sticky top-0 bg-slate-50">
              <tr>
                <th className="px-4 py-3 text-left font-medium text-slate-600">
                  Timestamp
                </th>
                <th className="px-4 py-3 text-left font-medium text-slate-600">
                  Event Type
                </th>
                <th className="px-4 py-3 text-left font-medium text-slate-600">
                  Target
                </th>
                <th className="px-4 py-3 text-left font-medium text-slate-600">
                  Description
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {recent.map((event) => (
                <tr key={event.id} className="bg-white">
                  <td className="whitespace-nowrap px-4 py-3 text-slate-600">
                    {formatTimestamp(event.created_at)}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3">
                    <StatusBadge
                      label={formatEventType(event.event_type)}
                      variant={eventVariant(event.event_type)}
                    />
                  </td>
                  <td className="px-4 py-3">
                    <div className="font-medium text-slate-800">
                      {event.target_id}
                    </div>
                    <div className="text-xs text-slate-400">
                      {event.target_type}
                    </div>
                  </td>
                  <td className="max-w-lg px-4 py-3 text-slate-600">
                    {event.detail}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
