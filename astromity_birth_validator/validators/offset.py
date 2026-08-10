"""
Astromity Birth Data Validator — Stage 3: UTC Offset Validator
===============================================================

Enforces the operator's validated Option A contract: **strict numeric**
UTC offsets only, in the canonical ISO 8601 extended format `±HH:MM`.
IANA timezone names (e.g. "America/New_York") are rejected even if
they would resolve to a valid offset, because the v1.1.0 contract
explicitly forbids named zones.

Implementation Notes:
    • We compile the regex once in `constants.py` to avoid repeated
      compilation cost during Groq high-throughput inference.
    • The regex checks syntactic shape; a secondary numeric pass enforces
      the ±14:00 absolute ceiling (real-world offsets never exceed +14:00).
    • Minutes are capped at 59 by the regex character class, but we also
      validate the hour magnitude explicitly for defence in depth.

Error Codes Emitted Here
--------------------------
    OFFSET_FORMAT_INVALID — String does not match ±HH:MM.
    OFFSET_OUT_OF_RANGE   — Hour > 14 or regex bypassed somehow.
    OFFSET_NAMED_TZ_DISALLOWED — Detected a '/' character implying an
                                 IANA name (defensive, caught by regex
                                 anyway but explicit for diagnostics).

Context Sync: `.context/birth-validator-arch.md` v1.1.0
"""

from __future__ import annotations

from astromity_birth_validator.models import ErrorAccumulator
from astromity_birth_validator.constants import (
    OFFSET_PATTERN,
    OFFSET_MAX_HOURS,
    OFFSET_MAX_MINUTES,
    ERR_OFFSET_FORMAT,
    ERR_OFFSET_RANGE,
    ERR_OFFSET_NAMED_TZ,
)


def validate_offset(raw_input: dict, errors: ErrorAccumulator) -> None:
    """
    Stage 3 of the Collect-All pipeline: strict numeric UTC offset checks.

    Parameters
    ----------
    raw_input : dict
        The original untrusted input map. We read "utc_offset" directly
        from here rather than `coerced` because lexical.py only strips
        whitespace — it does not validate shape.
    errors : ErrorAccumulator
        Mutable accumulator. Writes `OFFSET_FORMAT_INVALID`,
        `OFFSET_OUT_OF_RANGE`, or `OFFSET_NAMED_TZ_DISALLOWED` on failure.

    Side Effects
    ------------
    Mutates `errors` in-place if the offset is malformed or out of range.
    Skips silently if lexical.py already recorded a MISSING or LEXICAL
    error for this field.
    """
    # If Stage 1 already failed this field, do not overwrite.
    if "utc_offset" in errors:
        return

    raw_offset = raw_input.get("utc_offset")
    if raw_offset is None:
        # Should have been caught by lexical.py; defensive return.
        return

    if not isinstance(raw_offset, str):
        # Should have been caught by lexical.py; defensive return.
        return

    offset = raw_offset.strip()

    # Defensive early-exit: IANA names contain a slash. This is redundant
    # with the regex below but produces a clearer error code for debugging.
    if "/" in offset:
        errors["utc_offset"] = ERR_OFFSET_NAMED_TZ
        return

    # ------------------------------------------------------------------
    # Syntactic validation: strict ±HH:MM regex.
    # ------------------------------------------------------------------
    if not OFFSET_PATTERN.match(offset):
        errors["utc_offset"] = ERR_OFFSET_FORMAT
        return

    # ------------------------------------------------------------------
    # Semantic validation: enforce ±14:00 ceiling on hour magnitude.
    #
    # Design note (v1.1.1): the regex is intentionally permissive for
    # hours (00–23) so that values like +15:00 survive the syntactic
    # gate and reach this numeric check. The result is a precise
    # ERR_OFFSET_RANGE rather than a misleading ERR_OFFSET_FORMAT.
    # We test the absolute hour value, so negative offsets (e.g., -15:00)
    # are also caught by the same > 14 comparison.
    # ------------------------------------------------------------------
    hour_str, minute_str = offset[1:].split(":")
    hour = int(hour_str)
    minute = int(minute_str)

    if hour > OFFSET_MAX_HOURS:
        errors["utc_offset"] = ERR_OFFSET_RANGE
        return
    if minute > OFFSET_MAX_MINUTES:
        # Regex should prevent this, but defence in depth.
        errors["utc_offset"] = ERR_OFFSET_RANGE
        return

    # If we reach here, the offset is valid under the v1.1.0 contract.
    # No entry is written to `errors`, which the Reporter interprets as OK.
