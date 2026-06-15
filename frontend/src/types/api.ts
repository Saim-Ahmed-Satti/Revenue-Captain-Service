export interface HealthResponse {
  status: string;
  database: string;
  service: string;
}

export interface ActionItem {
  id: number;
  action_hash: string;
  action_type: string;
  target_type: "candidate" | "school_route";
  target_id: string;
  reason: string;
  priority_score: number;
  status: string;
  created_at: string;
  worker_run_id: string;
}

export interface ActionQueue {
  target_type: string;
  total_count: number;
  actions: ActionItem[];
}

export interface QueueResponse {
  candidate_queue: ActionQueue;
  school_route_queue: ActionQueue;
}

export interface AuditEvent {
  id: number;
  worker_run_id: string;
  event_type: string;
  target_type: string;
  target_id: string;
  detail: string;
  created_at: string;
}

export interface WorkerRunResponse {
  worker_run_id: string;
  started_at: string;
  completed_at: string;
  actions_generated: number;
  actions_deduplicated: number;
  applications_processed: number;
  school_routes_processed: number;
}

export type QueueKind = "candidate" | "school_route";
