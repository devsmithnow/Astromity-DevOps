"""
Astromity Birth Data Validator — Data Models
=============================================

This module defines the immutable-ish data contracts shared across the
validation pipeline. Because Python 3.9+ `TypedDict` offers lightweight
structural typing without runtime overhead, we favour it over dataclasses
or Pydantic for Agent-2’s speed mandate. These types are used for static
analysis (mypy/pyright) and inline documentation; they do NOT enforce
runtime validation — that responsibility is delegated to the validator
stages per the assembly-line separation of concerns.

Context Sync: `.context/birth-validator-arch.md` v1.1.0
Author: Agent-2 / Agent-4 Assembly Line
"""

from __future__ import annotations

from typing import TypedDict


class BirthDataInput(TypedDict, total=False):
    """
    Raw, unvalidated input envelope accepted by the public API.

    `total=False` means all keys are optional — the pipeline must handle
    missing fields gracefully (emitting MISSING_FIELD codes rather than
    raising KeyError). This design choice prevents untrusted upstream data
    from crashing the Groq-side inference loop.

    Fields
    ------
    year : str | int | None
        The calendar year as provided by the caller. Examples: "1990", 2000.
    month : str | int | None
        The month index (1–12). Examples: "03", 11.
    day : str | int | None
        The day of the month (1–31 syntactically, further refined by
        cross-field validators). Examples: "15", 7.
    utc_offset : str | None
        Strict numeric UTC offset in ±HH:MM form. Examples: "+00:00",
        "-05:30", "+14:00". IANA names (e.g. "America/New_York") are
        intentionally NOT part of this contract per the operator's
        validated Option A.
    """
    year: str | int | None
    month: str | int | None
    day: str | int | None
    utc_offset: str | None


class DiagnosticReport(TypedDict):
    """
    Immutable output envelope produced by the Collect-All pipeline.

    This type guarantees that every execution of `validate_birth_data()`
    returns a dictionary with exactly the same shape, satisfying the
    operator's requirement for a rich, API-friendly error schema.

    Fields
    ------
    is_valid : bool
        Convenience flag. Semantically equivalent to checking that all
        four entries in `fields` equal the literal string "OK". It is
        pre-computed by the Reporter stage to avoid forcing downstream
        consumers to iterate the map themselves.
    fields : dict[str, str]
        A fixed-size mapping with keys "year", "month", "day",
        "utc_offset". Values are either:
        • "OK" — the field passed all applicable stages.
        • A machine-readable error code — documented in the validator
          module that emits it (e.g. `YEAR_OUT_OF_RANGE`).

    Error Code Taxonomy (v1.1.0)
    ----------------------------
    Lexical layer (lexical.py)
        LEXICAL_ERROR        — Non-numeric or otherwise unparseable input.
        MISSING_FIELD        — Key absent from the raw input dict.

    Temporal layer (temporal.py)
        YEAR_OUT_OF_RANGE    — Not an integer or outside [1900, 2100].
        MONTH_OUT_OF_RANGE   — Not an integer or outside [1, 12].
        DAY_OUT_OF_RANGE     — Not an integer or outside [1, 31].

    Offset layer (offset.py)
        OFFSET_FORMAT_INVALID — Does not match ±HH:MM regex.
        OFFSET_OUT_OF_RANGE   — Hour magnitude exceeds 14 or minute > 59.

    Cross-field layer (cross_field.py)
        DAY_INVALID_FOR_MONTH      — Day exceeds month length (e.g. Apr 31).
        DAY_INVALID_FOR_LEAP_YEAR  — Feb 29 in a non-leap year.
    """
    is_valid: bool
    fields: dict[str, str]


# Convenience alias for the internal error accumulator used inside
# pipeline.py. Keys are field names; values are single error codes.
ErrorAccumulator = dict[str, str]
