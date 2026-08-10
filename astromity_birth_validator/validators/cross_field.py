"""
Astromity Birth Data Validator — Stage 4: Cross-Field Coherence Validator
=========================================================================

This module handles validations that require awareness of multiple fields
simultaneously — specifically month-day coherence and leap-year
exceptions. It is the final stage of the Collect-All pipeline and runs
only after the independent validators (lexical, temporal, offset) have
had their say.

Agent 2 Modularity Mandate:
    We import `calendar.monthrange` from the Python standard library
    rather than maintaining a static lookup table. This keeps the module
    lightweight and delegates leap-year knowledge to the well-tested
    CPython runtime.

Agent 3 Debugger Note:
    If a cross-field bug is reported (e.g. "Feb 29 2000 rejected"), the
    fix is either here or in the runtime's `calendar.monthrange()`. This
    module is the first place to inspect because it gates the call with
    `if "year" in coerced and "month" in coerced and "day" in coerced`.

Error Codes Emitted Here
--------------------------
    DAY_INVALID_FOR_MONTH     — Day exceeds the real month length
                                (e.g. April 31, non-leap February 29).
    DAY_INVALID_FOR_LEAP_YEAR — February 29 in a non-leap year. This
                                is emitted instead of the generic
                                DAY_INVALID_FOR_MONTH to give API
                                consumers a precise leap-year signal.

Context Sync: `.context/birth-validator-arch.md` v1.1.0
"""

from __future__ import annotations

import calendar

from astromity_birth_validator.models import ErrorAccumulator
from astromity_birth_validator.constants import ERR_DAY_INVALID_MONTH, ERR_DAY_INVALID_LEAP


def validate_cross_field(
    errors: ErrorAccumulator,
    coerced: dict[str, int | str],
    raw_input: dict,
) -> None:
    """
    Stage 4 of the Collect-All pipeline: month-day coherence and leap-year
    checks.

    Gating Logic
    ------------
    We only run cross-field checks when all three calendar fields passed
    Stage 1 (lexical) and Stage 2 (temporal). If any of year/month/day is
    absent from `coerced` or already carries an error, we skip to avoid
    cascading noise (e.g. reporting "April has 30 days" when month=99).

    Parameters
    ----------
    errors : ErrorAccumulator
        Mutable accumulator. May receive `DAY_INVALID_FOR_MONTH` or
        `DAY_INVALID_FOR_LEAP_YEAR` on failure.
    coerced : dict[str, int | str]
        Registry of successfully parsed primitives. We expect integer
        entries for "year", "month", and "day".
    raw_input : dict
        Original untrusted map. Present for symmetry with other stages
        and to allow future extensions (e.g. inspecting a "calendar_mode"
        flag if the operator ever reinstates historical support).

    Side Effects
    ------------
    Mutates `errors` in-place if the day is incoherent with the
    year-month pair.
    """
    # If any of the three calendar fields already failed earlier stages,
    # abort cross-field analysis to prevent confusing secondary errors.
    if not all(k in coerced and k not in errors for k in ("year", "month", "day")):
        return

    year = int(coerced["year"])   # type: ignore[arg-type]
    month = int(coerced["month"]) # type: ignore[arg-type]
    day = int(coerced["day"])     # type: ignore[arg-type]

    # ------------------------------------------------------------------
    # monthrange returns (weekday_of_first_day, number_of_days).
    # For February in a leap year this yields 29; non-leap yields 28.
    # ------------------------------------------------------------------
    _, days_in_month = calendar.monthrange(year, month)

    if day > days_in_month:
        # Distinguish leap-year failures from generic month-length failures
        # to give API consumers a precise signal.
        if month == 2 and day == 29:
            errors["day"] = ERR_DAY_INVALID_LEAP
        else:
            errors["day"] = ERR_DAY_INVALID_MONTH
