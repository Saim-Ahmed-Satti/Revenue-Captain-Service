"""Priority Scoring Engine.

Computes urgency scores for candidate and school route actions.
"""

from __future__ import annotations

from datetime import datetime, timezone
import re
import logging

from src.config import WEAK_EVIDENCE_PHRASES

logger = logging.getLogger(__name__)


def parse_ct_overlap_hours(ct_overlap: str | None) -> int:
    """Parse time range overlap strings (e.g. '08:00-13:00 CT') to compute hour count.

    Returns:
        The number of overlapping hours, or 0 if format is unrecognized.
    """
    if not ct_overlap:
        return 0

    # Match time formats like 08:00-13:00, 8:00-14:00, etc.
    match = re.match(r"(\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})", ct_overlap)
    if not match:
        return 0

    try:
        sh, sm, eh, em = map(int, match.groups())
        start_min = sh * 60 + sm
        end_min = eh * 60 + em

        if end_min < start_min:
            # Handles overnight overlap if applicable, though usually day-time CT
            end_min += 24 * 60

        return (end_min - start_min) // 60
    except ValueError:
        return 0


def calculate_candidate_score(
    academy_lane: str,
    has_artifact: bool,
    technical_evidence: str | None,
    has_compensation: bool,
    email_bounced: bool,
    is_stale: bool,
    ct_overlap: str | None,
    earliest_start: str | None,
    current_time: datetime | None = None,
) -> float:
    """Compute candidate priority score based on credentials and status.

    Higher scores represent higher processing urgency.
    """
    if current_time is None:
        current_time = datetime.now(timezone.utc)

    score = 100.0

    # 1. Artifact URL Modifier
    if has_artifact:
        score += 20.0
    else:
        score -= 30.0

    # 2. Technical Evidence Quality
    if technical_evidence:
        ev_lower = technical_evidence.lower()
        if any(phrase in ev_lower for phrase in WEAK_EVIDENCE_PHRASES):
            score -= 20.0

    # 3. Missing Compensation Expectations
    if not has_compensation:
        score -= 15.0

    # 4. Email Bounced (needs quick manual redirection)
    if email_bounced:
        score += 25.0

    # 5. Stale Candidate (needs follow-up attention)
    if is_stale:
        score += 15.0

    # 6. Out-of-scope Academy Lane
    if academy_lane.strip().lower() != "entry_level":
        score -= 50.0

    # 7. Core Timezone Overlap Modifier (>= 4 hours)
    overlap_hours = parse_ct_overlap_hours(ct_overlap)
    if overlap_hours >= 4:
        score += 10.0 * overlap_hours

    # 8. Earliest Start Modifier
    if earliest_start:
        try:
            # Parse YYYY-MM-DD
            start_date = datetime.strptime(earliest_start, "%Y-%m-%d").replace(
                tzinfo=timezone.utc
            )
            days_until_start = (start_date - current_time).days
            if days_until_start <= 14:
                score += 5.0
        except ValueError:
            pass

    return max(0.0, score)


def calculate_school_route_score(
    status: str,
    portal_required: bool,
    cost_blocker: bool,
    is_stale_relationship: bool,
    retry_count: int,
) -> float:
    """Compute school route urgency score."""
    score = 50.0

    # 1. Bounced Route Modifier
    if status.strip().lower() == "bounced_route":
        score += 30.0

    # 2. Portal Required Modifier
    if portal_required:
        score += 20.0

    # 3. Cost Blocker Modifier
    if cost_blocker:
        score += 25.0

    # 4. Stale Relationship Modifier
    if is_stale_relationship:
        score += 10.0

    # 5. Retry Penalty (Diminishing urgency for repeatedly failing contacts)
    score -= 5.0 * retry_count

    return max(0.0, score)
