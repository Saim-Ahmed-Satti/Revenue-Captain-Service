"""Action Hash Generator.

Generates deterministic SHA-256 hashes for actions to guarantee idempotency.
"""

from __future__ import annotations

import hashlib


def generate_action_hash(
    action_type: str,
    target_type: str,
    target_id: str,
    reason: str,
) -> str:
    """Generate a deterministic SHA-256 hash for a computed action.

    Args:
        action_type: The type of action (e.g., 'request_artifact').
        target_type: The target entity type ('candidate' or 'school_route').
        target_id: The unique identifier of the target (application_id or source_lane_id).
        reason: The rule justification.

    Returns:
        A 64-character hex string representing the unique hash.
    """
    # Normalize strings (strip whitespace and convert to lowercase for matching fields)
    norm_action = action_type.strip().lower()
    norm_target_type = target_type.strip().lower()
    norm_target_id = target_id.strip()
    norm_reason = reason.strip()

    raw_string = f"{norm_action}:{norm_target_type}:{norm_target_id}:{norm_reason}"
    return hashlib.sha256(raw_string.encode("utf-8")).hexdigest()
