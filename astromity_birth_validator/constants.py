"""
Astromity Birth Data Validator — Constants Registry
====================================================

All hard-coded boundaries, regex patterns, and lookup tables are
centralised here so that Agent 3 (Debugger) can apply a global patch
without hunting through scattered validator modules. This satisfies the
modularity directive from `.context/system-profile.md`.

Version: 1.1.0 (Post-Risk-Review Simplified Edition)
Changes from v1.0.0:
    • Removed LEAP_SECOND_TABLE and JULIAN_TRANSITION_DATES.
    • Removed historical-calendar complexity per operator mandate.
    • Added OFFSET_MAX_HOURS to enforce the ±14:00 UTC boundary.

Author: Agent-2 Assembly Line
"""

from __future__ import annotations

import re

# ---------------------------------------------------------------------------
# Gregorian Boundary Constants
# ---------------------------------------------------------------------------
# The operator validated a HARD year range [1900, 2100] to prevent integer
# overflow and reject nonsensical birth dates. These bounds are inclusive.
BOUNDS_YEAR_MIN: int = 1900
BOUNDS_YEAR_MAX: int = 2100

# Month and day syntactic bounds (semantic refinement happens in cross_field).
BOUNDS_MONTH_MIN: int = 1
BOUNDS_MONTH_MAX: int = 12
BOUNDS_DAY_MIN: int = 1
BOUNDS_DAY_MAX: int = 31  # Syntactic ceiling; real ceiling varies by month.

# ---------------------------------------------------------------------------
# UTC Offset Contract (Option A — Strict Numeric)
# ---------------------------------------------------------------------------
# Regex: optional sign, hour 00-23, colon, minute 00-59.
# The regex is intentionally permissive (00-23) — the numeric range check
# in offset.py enforces the ±14:00 ceiling, so semantically out-of-range
# values (e.g., +15:00) receive ERR_OFFSET_RANGE rather than
# ERR_OFFSET_FORMAT, satisfying the diagnostic precision contract.
OFFSET_PATTERN: re.Pattern[str] = re.compile(
    r"^[+-]([01]\d|2[0-3]):[0-5]\d$"
)
OFFSET_MAX_HOURS: int = 14
OFFSET_MAX_MINUTES: int = 59

# ---------------------------------------------------------------------------
# Field Key Registry
# ---------------------------------------------------------------------------
# Centralised list guarantees the Reporter stage cannot accidentally omit
# a field or introduce typos when constructing the diagnostic map.
FIELD_KEYS: tuple[str, ...] = ("year", "month", "day", "utc_offset")

# ---------------------------------------------------------------------------
# Month-Day Lookup (Proleptic Gregorian Only)
# ---------------------------------------------------------------------------
# Index 0 is a dummy so that January == 1. February is handled dynamically
# via leap-year logic in cross_field.py rather than a static table, keeping
# the truth in one place.
MONTH_DAYS: tuple[int, ...] = (
    0,   # dummy
    31,  # Jan
    28,  # Feb (non-leap baseline; cross_field adjusts)
    31,  # Mar
    30,  # Apr
    31,  # May
    30,  # Jun
    31,  # Jul
    31,  # Aug
    30,  # Sep
    31,  # Oct
    30,  # Nov
    31,  # Dec
)

# ---------------------------------------------------------------------------
# Error Code String Constants
# ---------------------------------------------------------------------------
# Using string literals in-code is error-prone; centralising them allows
# Agent 3 to patch a typo globally and enables IDE autocompletion.
OK: str = "OK"

# Lexical / structural codes
ERR_LEXICAL: str = "LEXICAL_ERROR"
ERR_MISSING: str = "MISSING_FIELD"

# Independent validator codes
ERR_YEAR_OUT_OF_RANGE: str = "YEAR_OUT_OF_RANGE"
ERR_MONTH_OUT_OF_RANGE: str = "MONTH_OUT_OF_RANGE"
ERR_DAY_OUT_OF_RANGE: str = "DAY_OUT_OF_RANGE"
ERR_OFFSET_FORMAT: str = "OFFSET_FORMAT_INVALID"
ERR_OFFSET_RANGE: str = "OFFSET_OUT_OF_RANGE"

# Cross-field codes
ERR_DAY_INVALID_MONTH: str = "DAY_INVALID_FOR_MONTH"
ERR_DAY_INVALID_LEAP: str = "DAY_INVALID_FOR_LEAP_YEAR"
ERR_OFFSET_NAMED_TZ: str = "OFFSET_NAMED_TZ_DISALLOWED"
