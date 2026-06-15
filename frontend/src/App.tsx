import { useCallback, useEffect, useState } from "react";
import { Header } from "./components/Header";
import { SystemStatusCard } from "./components/SystemStatusCard";
import { SummaryCards } from "./components/SummaryCards";
import { QueueTable } from "./components/QueueTable";
import { EventLogSection } from "./components/EventLogSection";
import { getHealth, getQueue, getEvents, runWorker } from "./services/api";
import type {
  AuditEvent,
  HealthResponse,
  QueueResponse,
  WorkerRunResponse,
} from "./types/api";

type WorkerMessage =
  | { type: "success"; result: WorkerRunResponse }
  | { type: "idle"; text: string }
  | null;

export default function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [queue, setQueue] = useState<QueueResponse | null>(null);
  const [events, setEvents] = useState<AuditEvent[]>([]);
  const [lastRefreshed, setLastRefreshed] = useState<string | null>(null);
  const [fetchError, setFetchError] = useState<string | null>(null);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [isWorkerRunning, setIsWorkerRunning] = useState(false);
  const [workerMessage, setWorkerMessage] = useState<WorkerMessage>(null);

  const refreshData = useCallback(async () => {
    setIsRefreshing(true);
    setFetchError(null);
    try {
      const [healthData, queueData, eventsData] = await Promise.all([
        getHealth(),
        getQueue(),
        getEvents(),
      ]);
      setHealth(healthData);
      setQueue(queueData);
      setEvents(eventsData);
      setLastRefreshed(new Date().toISOString());
    } catch (err) {
      setFetchError(
        err instanceof Error ? err.message : "Failed to load dashboard data",
      );
    } finally {
      setIsRefreshing(false);
    }
  }, []);

  useEffect(() => {
    void refreshData();
  }, [refreshData]);

  const handleRunWorker = async () => {
    setIsWorkerRunning(true);
    setWorkerMessage(null);
    try {
      const result = await runWorker();
      await refreshData();

      if (result.actions_generated === 0) {
        setWorkerMessage({
          type: "idle",
          text: "No new actions generated. System state unchanged.",
        });
      } else {
        setWorkerMessage({ type: "success", result });
      }
    } catch (err) {
      setFetchError(
        err instanceof Error ? err.message : "Worker run failed",
      );
    } finally {
      setIsWorkerRunning(false);
    }
  };

  const candidateActions = queue?.candidate_queue.actions ?? [];
  const schoolActions = queue?.school_route_queue.actions ?? [];

  return (
    <div className="min-h-screen">
      <Header
        onRunWorker={() => void handleRunWorker()}
        onRefresh={() => void refreshData()}
        isWorkerRunning={isWorkerRunning}
        isRefreshing={isRefreshing}
      />

      <main className="mx-auto max-w-7xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">
        {workerMessage && (
          <div
            className={`rounded-lg border px-4 py-3 text-sm ${
              workerMessage.type === "idle"
                ? "border-blue-200 bg-blue-50 text-blue-800"
                : "border-emerald-200 bg-emerald-50 text-emerald-800"
            }`}
            role="status"
          >
            {workerMessage.type === "idle" ? (
              <p>
                <span className="font-medium">Idempotent run:</span>{" "}
                {workerMessage.text}
                {workerMessage.type === "idle" && events.some(
                  (e) => e.event_type === "action_deduplicated",
                ) && (
                  <span className="mt-1 block text-blue-700">
                    Event log shows deduplicated actions — no duplicate queue
                    entries were created.
                  </span>
                )}
              </p>
            ) : (
              <p>
                <span className="font-medium">Worker completed.</span> Generated{" "}
                {workerMessage.result.actions_generated} action
                {workerMessage.result.actions_generated === 1 ? "" : "s"}
                {workerMessage.result.actions_deduplicated > 0 &&
                  ` (${workerMessage.result.actions_deduplicated} deduplicated)`}
                . Processed {workerMessage.result.applications_processed}{" "}
                applications and {workerMessage.result.school_routes_processed}{" "}
                school routes.
              </p>
            )}
          </div>
        )}

        <SystemStatusCard
          health={health}
          lastRefreshed={lastRefreshed}
          error={fetchError}
        />

        <SummaryCards
          candidateActions={candidateActions}
          schoolActions={schoolActions}
        />

        <QueueTable
          title="Candidate Action Queue"
          actions={candidateActions}
          kind="candidate"
          emptyMessage="No candidate actions in the queue. Run the worker to evaluate applications."
        />

        <QueueTable
          title="School Route Queue"
          actions={schoolActions}
          kind="school_route"
          emptyMessage="No school route actions in the queue. Run the worker to evaluate routes."
        />

        <EventLogSection events={events} />
      </main>
    </div>
  );
}
