"""
Astromity Birth Data Validator — Stage 2: Temporal Bounds Validator
====================================================================

Validates the three calendar fields (year, month, day) independently
against their numeric bounds. This module does NOT know about leap years
or month lengths — those are cross-field concerns handled by
`cross_field.py` per the separation-of-stages doctrine.

Agent 2 Modularity Mandate:
    Each check is a pure function of (value, min, max) → error | None.
    This makes unit testing trivial and allows Agent 3 to patch bounds
    globally via `constants.py` without touching logic code.

Error Codes Emitted Here
------------------------
    YEAR_OUT_OF_RANGE  — Not in [1900, 2100] inclusive.
    MONTH_OUT_OF_RANGE — Not in [1, 12] inclusive.
    DAY_OUT_OF_RANGE   — Not in [1, 31] inclusive (syntactic ceiling).

Context Sync: `.context/birth-validator-arch.md` v1.1.0
"""

from __future__ import annotations

from astromity_birth_validator.models import ErrorAccumulator
from astromity_birth_validator.constants import (
    BOUNDS_YEAR_MIN,
    BOUNDS_YEAR_MAX,
    BOUNDS_MONTH_MIN,
    BOUNDS_MONTH_MAX,
    BOUNDS_DAY_MIN,
    BOUNDS_DAY_MAX,
    ERR_YEAR_OUT_OF_RANGE,
    ERR_MONTH_OUT_OF_RANGE,
    ERR_DAY_OUT_OF_RANGE,
)


def _check_bounds(value: int, lo: int, hi: int, err_code: str) -> str | None:
    """
    Generic inclusive bounds checker.

    Parameters
    ----------
    value : int
        The coerced integer to test.
    lo, hi : int
        Inclusive lower and upper bounds.
    err_code : str
        The machine-readable string to return on violation.

    Returns
    -------
    str | None
        `err_code` if value < lo or value > hi; otherwise None.
    """
    if value < lo or value > hi:
        return err_code
    return None


def validate_temporal(
    errors: ErrorAccumulator,
    coerced: dict[str, int | str],
) -> None:
    """
    Stage 2 of the Collect-All pipeline: independent temporal bounds.

    This function inspects the `coerced` registry produced by Stage 1.
    For each numeric calendar field present, it applies the hard bounds
    defined in `constants.py`. If a field is absent from `coerced`, that
    means Stage 1 already recorded an error (MISSING or LEXICAL), so we
    skip it to avoid overwriting the prior diagnostic with a confusing
    secondary error.

    Parameters
    ----------
    errors : ErrorAccumulator
        Mutable accumulator. We write `*_OUT_OF_RANGE` codes for fields
        that fail here.
    coerced : dict[str, int | str]
        Registry of successfully parsed primitives from lexical.py.

    Side Effects
    ------------
    Mutates `errors` in-place for any out-of-range values.
    """
    # ------------------------------------------------------------------
    # year
    # ------------------------------------------------------------------
    if "year" in coerced:
        year = int(coerced["year"])
        err = _check_bounds(year, BOUNDS_YEAR_MIN, BOUNDS_YEAR_MAX, ERR_YEAR_OUT_OF_RANGE)
        if err:
            errors["year"] = err

    # ------------------------------------------------------------------
    # month
    # ------------------------------------------------------------------
    if "month" in coerced:
        month = int(coerced["month"])
        err = _check_bounds(month, BOUNDS_MONTH_MIN, BOUNDS_MONTH_MAX, ERR_MONTH_OUT_OF_RANGE)
        if err:
            errors["month"] = err

    # ------------------------------------------------------------------
    # day
    # ------------------------------------------------------------------
    if "day" in coerced:
        day = int(coerced["day"])
        err = _check_bounds(day, BOUNDS_DAY_MIN, BOUNDS_DAY_MAX, ERR_DAY_OUT_OF_RANGE)
        if err:
            errors["day"] = err
