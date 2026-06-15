const ACTION_LABELS: Record<string, string> = {
  review_out_of_scope: "Review Out of Scope",
  merge_duplicate_application: "Merge Duplicate",
  request_artifact: "Request Artifact",
  flag_weak_evidence: "Flag Weak Evidence",
  request_compensation_expectation: "Request Compensation",
  close_as_stale: "Close as Stale",
  follow_up_candidate: "Follow Up Candidate",
  retry_contact: "Retry Contact",
  verify_contact_route: "Verify Contact Route",
  retry_contact_route: "Retry Contact Route",
  escalate_school_route: "Escalate School Route",
  register_portal: "Register Portal",
  review_cost_blocker: "Review Cost Blocker",
  refresh_school_relationship: "Refresh Relationship",
};

const EVENT_LABELS: Record<string, string> = {
  worker_started: "Worker Started",
  action_generated: "Action Generated",
  action_deduplicated: "Action Deduplicated",
  actions_superseded: "Actions Superseded",
  route_retry_attempted: "Route Retry Attempted",
  worker_completed: "Worker Completed",
};

export function formatActionType(actionType: string): string {
  return (
    ACTION_LABELS[actionType] ??
    actionType
      .split("_")
      .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
      .join(" ")
  );
}

export function formatEventType(eventType: string): string {
  return EVENT_LABELS[eventType] ?? formatActionType(eventType);
}

export function isHighPriority(score: number): boolean {
  return score >= 70;
}

export function isUrgentAction(actionType: string, score: number): boolean {
  const urgentTypes = new Set([
    "merge_duplicate_application",
    "close_as_stale",
    "retry_contact",
    "retry_contact_route",
    "escalate_school_route",
    "verify_contact_route",
  ]);
  return urgentTypes.has(actionType) || score >= 80;
}

export function getActionCategory(actionType: string): string | null {
  if (actionType === "merge_duplicate_application") return "Duplicate";
  if (actionType === "close_as_stale" || actionType === "follow_up_candidate")
    return "Stale";
  if (
    actionType === "retry_contact" ||
    actionType === "retry_contact_route" ||
    actionType === "escalate_school_route" ||
    actionType === "verify_contact_route"
  )
    return "Bounced";
  if (actionType === "request_artifact" || actionType === "flag_weak_evidence")
    return "Evidence";
  return null;
}
