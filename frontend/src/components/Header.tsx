interface HeaderProps {
  onRunWorker: () => void;
  onRefresh: () => void;
  isWorkerRunning: boolean;
  isRefreshing: boolean;
}

export function Header({
  onRunWorker,
  onRefresh,
  isWorkerRunning,
  isRefreshing,
}: HeaderProps) {
  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-7xl flex-col gap-4 px-4 py-6 sm:flex-row sm:items-center sm:justify-between sm:px-6 lg:px-8">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
            Revenue Captain Dashboard
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Operational prioritization for candidate and school workflows.
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          <button
            type="button"
            onClick={onRefresh}
            disabled={isRefreshing || isWorkerRunning}
            className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {isRefreshing ? "Refreshing…" : "Refresh Data"}
          </button>
          <button
            type="button"
            onClick={onRunWorker}
            disabled={isWorkerRunning}
            className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {isWorkerRunning ? "Running Worker…" : "Run Worker"}
          </button>
        </div>
      </div>
    </header>
  );
}
