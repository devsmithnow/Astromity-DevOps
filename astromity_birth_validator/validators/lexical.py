"""
Astromity Birth Data Validator — Stage 1: Lexical Normalizer
============================================================

This module satisfies Agent 2's mandate for "lightweight, modular
functional snippets". It performs one thing only: convert the four raw
input values into their target Python types (int for year/month/day,
str for utc_offset) while detecting missing or unparseable data.

Design Notes for Agent 3 (Debugger):
    • If a field is missing or unparseable, we record the error and do
      NOT insert the field into the `coerced` dict. This signals to
      downstream stages (temporal.py, cross_field.py) that they should
      skip semantic checks for that field.
    • We accept both `str` and `int` inputs for the numeric fields
      because upstream Groq-side callers may already have parsed them.
    • utc_offset is deliberately left as a string — its semantic
      validation (regex, hour/minute bounds) is delegated to offset.py.

Error Codes Emitted Here
------------------------
    MISSING_FIELD   — Key absent from raw_input.
    LEXICAL_ERROR   — Value present but cannot be coerced to the target
                      type (e.g. "abc" for year, or a dict object).

Context Sync: `.context/birth-validator-arch.md` v1.1.0
"""

from __future__ import annotations

from astromity_birth_validator.models import ErrorAccumulator
from astromity_birth_validator.constants import ERR_LEXICAL, ERR_MISSING


def _coerce_int(value: object) -> int | None:
    """
    Safely cast an arbitrary object to int.

    Rules:
        • int input  → returned as-is.
        • str input  → stripped of whitespace, then parsed via int().
        • float input → rejected (LEXICAL_ERROR; we do not want "3.14"
          silently truncated to 3).
        • None / other types → None.

    Parameters
    ----------
    value : object
        The raw value from the user's input dict.

    Returns
    -------
    int | None
        The coerced integer, or None if coercion is impossible.
    """
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            return None
        try:
            return int(stripped)
        except ValueError:
            return None
    if isinstance(value, float):
        # Explicit rejection of floats prevents silent truncation bugs.
        return None
    return None


def coerce_and_validate(
    raw_input: dict,
    errors: ErrorAccumulator,
    coerced: dict[str, int | str],
) -> None:
    """
    Stage 1 of the Collect-All pipeline: coerce raw strings to typed
    primitives and record lexical-level errors.

    Parameters
    ----------
    raw_input : dict
        The untrusted input map directly from the user.
    errors : ErrorAccumulator
        Mutable accumulator dict keyed by field name. This function
        writes `MISSING_FIELD` or `LEXICAL_ERROR` entries here.
    coerced : dict[str, int | str]
        Mutable registry of successfully parsed values. Only fields that
        pass coercion are inserted. Keys: "year", "month", "day" (int),
        "utc_offset" (str). Downstream stages check `key in coerced`
        before applying semantic checks.

    Side Effects
    ------------
    Mutates `errors` and `coerced` in-place. No return value — this is
    a procedural step in the stateless assembly line.
    """
    # ------------------------------------------------------------------
    # year
    # ------------------------------------------------------------------
    raw_year = raw_input.get("year")
    if raw_year is None:
        errors["year"] = ERR_MISSING
    else:
        parsed_year = _coerce_int(raw_year)
        if parsed_year is None:
            errors["year"] = ERR_LEXICAL
        else:
            coerced["year"] = parsed_year

    # ------------------------------------------------------------------
    # month
    # ------------------------------------------------------------------
    raw_month = raw_input.get("month")
    if raw_month is None:
        errors["month"] = ERR_MISSING
    else:
        parsed_month = _coerce_int(raw_month)
        if parsed_month is None:
            errors["month"] = ERR_LEXICAL
        else:
            coerced["month"] = parsed_month

    # ------------------------------------------------------------------
    # day
    # ------------------------------------------------------------------
    raw_day = raw_input.get("day")
    if raw_day is None:
        errors["day"] = ERR_MISSING
    else:
        parsed_day = _coerce_int(raw_day)
        if parsed_day is None:
            errors["day"] = ERR_LEXICAL
        else:
            coerced["day"] = parsed_day

    # ------------------------------------------------------------------
    # utc_offset — coercion here is trivial (keep as string), but we
    # validate presence so the error map is complete.
    # ------------------------------------------------------------------
    raw_offset = raw_input.get("utc_offset")
    if raw_offset is None:
        errors["utc_offset"] = ERR_MISSING
    elif not isinstance(raw_offset, str):
        # Reject dicts, ints, lists, etc. for the offset field.
        errors["utc_offset"] = ERR_LEXICAL
    else:
        coerced["utc_offset"] = raw_offset.strip()
