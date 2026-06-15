import { StatusBadge } from "./StatusBadge";
import type { HealthResponse } from "../types/api";
import { formatTimestamp } from "../utils/format";

interface SystemStatusCardProps {
  health: HealthResponse | null;
  lastRefreshed: string | null;
  error: string | null;
}

export function SystemStatusCard({
  health,
  lastRefreshed,
  error,
}: SystemStatusCardProps) {
  const isHealthy =
    health?.status === "online" && health?.database === "healthy";

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
        System Status
      </h2>
      <div className="mt-4 flex flex-wrap items-center gap-4">
        <div className="flex items-center gap-2">
          <span
            className={`h-2.5 w-2.5 rounded-full ${
              isHealthy ? "bg-emerald-500" : "bg-red-500"
            }`}
            aria-hidden
          />
          <span className="text-base font-medium text-slate-900">
            {isHealthy ? "Healthy" : "Unhealthy"}
          </span>
          {health && (
            <StatusBadge
              label={health.database === "healthy" ? "DB OK" : "DB Error"}
              variant={health.database === "healthy" ? "success" : "danger"}
            />
          )}
        </div>
        {lastRefreshed && (
          <p className="text-sm text-slate-500">
            Last refreshed: {formatTimestamp(lastRefreshed)}
          </p>
        )}
        {error && (
          <p className="text-sm text-red-600" role="alert">
            {error}
          </p>
        )}
      </div>
    </section>
  );
}
