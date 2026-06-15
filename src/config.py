"""Revenue Captain service configuration.

All configurable thresholds and settings are centralized here.
Values can be overridden via environment variables.
"""

from __future__ import annotations

import os
from pathlib import Path


# --- Paths ---
BASE_DIR: Path = Path(__file__).resolve().parent.parent
DATA_DIR: Path = BASE_DIR / "data"
DB_PATH: Path = BASE_DIR / "revenue_captain.db"

# --- Database ---
DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{DB_PATH}")

# --- Stale Candidate Thresholds ---
STALE_CANDIDATE_DAYS: int = int(os.getenv("STALE_CANDIDATE_DAYS", "5"))
VERY_STALE_CANDIDATE_MULTIPLIER: int = int(
    os.getenv("VERY_STALE_CANDIDATE_MULTIPLIER", "2")
)

# --- School Route Thresholds ---
MAX_SCHOOL_ROUTE_RETRIES: int = int(os.getenv("MAX_SCHOOL_ROUTE_RETRIES", "3"))
STALE_SCHOOL_ROUTE_DAYS: int = int(os.getenv("STALE_SCHOOL_ROUTE_DAYS", "30"))

# --- Academy Lane ---
ALLOWED_ACADEMY_LANES: frozenset[str] = frozenset({"entry_level"})

# --- Weak Evidence Keywords ---
# If technical_evidence contains any of these phrases (case-insensitive),
# it is flagged as weak.
WEAK_EVIDENCE_PHRASES: tuple[str, ...] = (
    "did not provide",
    "claims",
    "no tests",
    "did not include tests",
    "no rerun",
    "did not include rerun",
)
