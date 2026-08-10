"""
Astromity Birth Data Validator — Test Suite for Agent 3 (Debugger)
=====================================================================

This module provides deterministic, self-documenting unit tests for the
Collect-All pipeline. Every test asserts the exact shape of the
DiagnosticReport so that Agent 3 can diff expected vs actual maps when
a regression is reported.

Test Philosophy (Agent 2 / Agent 4 alignment):
    • One assertion per test function where possible — failures pinpoint
      the exact contract violation.
    • Parametrised via simple helper functions rather than heavy
      fixtures, keeping the test file readable without pytest plugins.
    • All error codes are imported from `constants.py` to detect renames
      at import-time rather than at assertion-time.

Run with: python -m pytest tests/test_pipeline.py -v
"""

from __future__ import annotations

import pytest

from astromity_birth_validator import validate_birth_data
from astromity_birth_validator.constants import (
    OK,
    ERR_MISSING,
    ERR_LEXICAL,
    ERR_YEAR_OUT_OF_RANGE,
    ERR_MONTH_OUT_OF_RANGE,
    ERR_DAY_OUT_OF_RANGE,
    ERR_OFFSET_FORMAT,
    ERR_OFFSET_RANGE,
    ERR_DAY_INVALID_MONTH,
    ERR_DAY_INVALID_LEAP,
    ERR_OFFSET_NAMED_TZ,
)


def _assert_report(result: dict, is_valid: bool, **field_expectations) -> None:
    """
    Helper to assert the exact DiagnosticReport shape.

    Parameters
    ----------
    result : dict
        The return value from `validate_birth_data()`.
    is_valid : bool
        Expected value of `result["is_valid"]`.
    **field_expectations
        Expected status strings for one or more of: year, month, day,
        utc_offset. Any omitted field defaults to OK.
    """
    assert result["is_valid"] is is_valid
    for key in ("year", "month", "day", "utc_offset"):
        expected = field_expectations.get(key, OK)
        actual = result["fields"][key]
        assert actual == expected, f"Field {key!r}: expected {expected!r}, got {actual!r}"


# ==========================================================================
# Happy Path Tests
# ==========================================================================

def test_valid_date_common() -> None:
    """A typical valid birth date should pass all stages."""
    result = validate_birth_data({
        "year": "1990",
        "month": "06",
        "day": "15",
        "utc_offset": "+00:00",
    })
    _assert_report(result, is_valid=True)


def test_valid_date_negative_offset() -> None:
    """Negative UTC offsets are valid under the Option A contract."""
    result = validate_birth_data({
        "year": 2000,
        "month": 1,
        "day": 1,
        "utc_offset": "-05:30",
    })
    _assert_report(result, is_valid=True)


def test_valid_date_extreme_positive_offset() -> None:
    """+14:00 is the maximum allowed offset per constants.py."""
    result = validate_birth_data({
        "year": 2020,
        "month": 12,
        "day": 31,
        "utc_offset": "+14:00",
    })
    _assert_report(result, is_valid=True)


# ==========================================================================
# Collect-All Behaviour Tests
# ==========================================================================

def test_collect_all_multiple_errors() -> None:
    """
    Operator mandate (v1.1.0): Collect-All must report every violation,
    not stop at the first failure.
    """
    result = validate_birth_data({
        "year": "1800",      # out of range
        "month": "13",      # out of range
        "day": "32",        # out of range
        "utc_offset": "bad", # format invalid
    })
    _assert_report(
        result,
        is_valid=False,
        year=ERR_YEAR_OUT_OF_RANGE,
        month=ERR_MONTH_OUT_OF_RANGE,
        day=ERR_DAY_OUT_OF_RANGE,
        utc_offset=ERR_OFFSET_FORMAT,
    )


# ==========================================================================
# Missing Field Tests
# ==========================================================================

def test_missing_all_fields() -> None:
    """Empty dict should yield MISSING_FIELD for every key."""
    result = validate_birth_data({})
    _assert_report(
        result,
        is_valid=False,
        year=ERR_MISSING,
        month=ERR_MISSING,
        day=ERR_MISSING,
        utc_offset=ERR_MISSING,
    )


def test_partial_missing_fields() -> None:
    """Missing fields should not mask validation of present fields."""
    result = validate_birth_data({
        "year": "1990",
        # month missing
        "day": "15",
        # utc_offset missing
    })
    _assert_report(
        result,
        is_valid=False,
        year=OK,
        month=ERR_MISSING,
        day=OK,
        utc_offset=ERR_MISSING,
    )


# ==========================================================================
# Lexical Error Tests
# ==========================================================================

def test_lexical_non_numeric_year() -> None:
    """Alphabetic year should emit LEXICAL_ERROR, not YEAR_OUT_OF_RANGE."""
    result = validate_birth_data({
        "year": "nineteen-ninety",
        "month": "06",
        "day": "15",
        "utc_offset": "+00:00",
    })
    _assert_report(result, is_valid=False, year=ERR_LEXICAL)


def test_lexical_float_year_rejected() -> None:
    """Float inputs must be rejected to prevent silent truncation."""
    result = validate_birth_data({
        "year": 1990.5,
        "month": "06",
        "day": "15",
        "utc_offset": "+00:00",
    })
    _assert_report(result, is_valid=False, year=ERR_LEXICAL)


def test_lexical_offset_not_string() -> None:
    """Offset supplied as int should be LEXICAL_ERROR."""
    result = validate_birth_data({
        "year": "1990",
        "month": "06",
        "day": "15",
        "utc_offset": 500,
    })
    _assert_report(result, is_valid=False, utc_offset=ERR_LEXICAL)


# ==========================================================================
# Temporal Bounds Tests
# ==========================================================================

def test_year_boundary_min() -> None:
    """1900 is the inclusive lower bound."""
    result = validate_birth_data({
        "year": "1900",
        "month": "01",
        "day": "01",
        "utc_offset": "+00:00",
    })
    _assert_report(result, is_valid=True)


def test_year_boundary_min_minus_one() -> None:
    """1899 should fail with YEAR_OUT_OF_RANGE."""
    result = validate_birth_data({
        "year": "1899",
        "month": "01",
        "day": "01",
        "utc_offset": "+00:00",
    })
    _assert_report(result, is_valid=False, year=ERR_YEAR_OUT_OF_RANGE)


def test_year_boundary_max() -> None:
    """2100 is the inclusive upper bound."""
    result = validate_birth_data({
        "year": "2100",
        "month": "12",
        "day": "31",
        "utc_offset": "+00:00",
    })
    _assert_report(result, is_valid=True)


def test_year_boundary_max_plus_one() -> None:
    """2101 should fail with YEAR_OUT_OF_RANGE."""
    result = validate_birth_data({
        "year": "2101",
        "month": "01",
        "day": "01",
        "utc_offset": "+00:00",
    })
    _assert_report(result, is_valid=False, year=ERR_YEAR_OUT_OF_RANGE)


def test_month_zero() -> None:
    """Month 0 is out of range."""
    result = validate_birth_data({
        "year": "2000",
        "month": "0",
        "day": "15",
        "utc_offset": "+00:00",
    })
    _assert_report(result, is_valid=False, month=ERR_MONTH_OUT_OF_RANGE)


def test_day_zero() -> None:
    """Day 0 is syntactically out of range."""
    result = validate_birth_data({
        "year": "2000",
        "month": "01",
        "day": "0",
        "utc_offset": "+00:00",
    })
    _assert_report(result, is_valid=False, day=ERR_DAY_OUT_OF_RANGE)


# ==========================================================================
# Offset Format & Range Tests
# ==========================================================================

def test_offset_missing_sign() -> None:
    """Offset without leading + or - is malformed."""
    result = validate_birth_data({
        "year": "2000",
        "month": "01",
        "day": "01",
        "utc_offset": "05:00",
    })
    _assert_report(result, is_valid=False, utc_offset=ERR_OFFSET_FORMAT)


def test_offset_named_tz() -> None:
    """IANA names must be rejected per Option A contract."""
    result = validate_birth_data({
        "year": "2000",
        "month": "01",
        "day": "01",
        "utc_offset": "America/New_York",
    })
    _assert_report(result, is_valid=False, utc_offset=ERR_OFFSET_NAMED_TZ)


def test_offset_hour_15() -> None:
    """+15:00 exceeds the ±14:00 ceiling."""
    result = validate_birth_data({
        "year": "2000",
        "month": "01",
        "day": "01",
        "utc_offset": "+15:00",
    })
    _assert_report(result, is_valid=False, utc_offset=ERR_OFFSET_RANGE)


def test_offset_minute_60() -> None:
    """Minutes must be 00-59."""
    result = validate_birth_data({
        "year": "2000",
        "month": "01",
        "day": "01",
        "utc_offset": "+05:60",
    })
    _assert_report(result, is_valid=False, utc_offset=ERR_OFFSET_FORMAT)


# ==========================================================================
# Cross-Field Coherence Tests
# ==========================================================================

def test_april_31_invalid() -> None:
    """April has 30 days — day 31 must fail cross-field check."""
    result = validate_birth_data({
        "year": "2000",
        "month": "04",
        "day": "31",
        "utc_offset": "+00:00",
    })
    _assert_report(result, is_valid=False, day=ERR_DAY_INVALID_MONTH)


def test_feb_29_leap_year_2000() -> None:
    """2000 is a leap year (divisible by 400). Feb 29 is valid."""
    result = validate_birth_data({
        "year": "2000",
        "month": "02",
        "day": "29",
        "utc_offset": "+00:00",
    })
    _assert_report(result, is_valid=True)


def test_feb_29_non_leap_1900() -> None:
    """1900 is NOT a leap year (divisible by 100, not 400)."""
    result = validate_birth_data({
        "year": "1900",
        "month": "02",
        "day": "29",
        "utc_offset": "+00:00",
    })
    _assert_report(result, is_valid=False, day=ERR_DAY_INVALID_LEAP)


def test_feb_29_non_leap_2001() -> None:
    """2001 is not divisible by 4 — Feb 29 is invalid."""
    result = validate_birth_data({
        "year": "2001",
        "month": "02",
        "day": "29",
        "utc_offset": "+00:00",
    })
    _assert_report(result, is_valid=False, day=ERR_DAY_INVALID_LEAP)


def test_feb_30_always_invalid() -> None:
    """February never has 30 days — generic month-length failure."""
    result = validate_birth_data({
        "year": "2000",
        "month": "02",
        "day": "30",
        "utc_offset": "+00:00",
    })
    _assert_report(result, is_valid=False, day=ERR_DAY_INVALID_MONTH)
