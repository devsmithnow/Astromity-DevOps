"""
Astromity Birth Data Validator — Public API Entrypoint
========================================================

This module exposes the single public function `validate_birth_data()`,
which serves as the entrypoint for the entire Collect-All validation
pipeline described in `.context/birth-validator-arch.md` (v1.1.0).

Architecture Alignment:
    • Agent 2 (Writer) mandate: Single lightweight entrypoint.
    • Agent 4 (Mentor) mandate: Every public symbol carries a verbose
docstring explaining its contract, its expected caller, and its
relationship to the system-profile directives.

Usage:
    >>> from astromity_birth_validator import validate_birth_data
    >>> result = validate_birth_data({
    ...     "year": "1990",
    ...     "month": "02",
    ...     "day": "29",
    ...     "utc_offset": "+00:00"
    ... })
    >>> print(result["is_valid"])
    False

Author: Agent-2 Assembly Line
Context Sync: `.context/birth-validator-arch.md` v1.1.0
"""

from __future__ import annotations

from astromity_birth_validator.pipeline import run_pipeline
from astromity_birth_validator.models import BirthDataInput, DiagnosticReport


def validate_birth_data(raw_input: dict) -> DiagnosticReport:
    """
    Validate birth-date components under the v1.1.0 operator contract.

    This is the sole public API surface of the package. It accepts a raw
    dictionary of user input, delegates to the Collect-All pipeline, and
    returns a DiagnosticReport dict that always contains exactly four
    field keys plus an `is_valid` boolean.

    Parameters
    ----------
    raw_input : dict
        Unvalidated user input. Expected keys (all optional at call-time;
        absence is treated as a validation failure, not a runtime KeyError):
        • "year"        — str or int, e.g. "1990"
        • "month"       — str or int, e.g. "12"
        • "day"         — str or int, e.g. "31"
        • "utc_offset"  — str, e.g. "+05:30" or "-00:00"

    Returns
    -------
    DiagnosticReport
        A dict with keys:
        • "is_valid" : bool
            True iff every field carries the status code "OK".
        • "fields"   : dict[str, str]
            Keys: "year", "month", "day", "utc_offset".
            Values: Either "OK" or a machine-readable error code
            documented in `validators/` modules.

    Guarantees
    ----------
    1. Collect-All behaviour — every field is evaluated regardless of
       intermediate failures. This satisfies the operator's post-risk
       review mandate to abandon Fail-Fast in favour of complete
       diagnostics.
    2. Stateless — no module-level mutable caches; safe for concurrent use
       in multi-agent Groq-side inference contexts.
    3. Rich diagnostics — the returned map is API-ready and can be
       serialized directly to JSON without further massaging.

    See Also
    --------
    pipeline.run_pipeline : The internal orchestrator that implements
        the four-stage assembly line (Lexer → Independent → Cross-Field
        → Reporter).
    """
    return run_pipeline(raw_input)
