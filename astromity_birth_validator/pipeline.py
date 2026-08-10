"""
Astromity Birth Data Validator — Collect-All Pipeline Orchestrator
===================================================================

This module implements the central assembly-line logic that stitches the
four discrete validator stages together under the Collect-All philosophy
validated by the operator in v1.1.0.

Key Design Decisions (Documented for Agent 3 Debugger Reference):
    • We do NOT use a Result monad (Fail-Fast pattern) because the
      operator explicitly switched to Collect-All after risk review.
    • Instead, we pass a mutable `errors` dict (ErrorAccumulator) through
      every stage. Stages append their findings; the pipeline never
      short-circuits.
    • Cross-field validators are gated behind individual field-pass
      checks, NOT global short-circuits. If `day` failed syntactic bounds,
      we do not attempt month-day coherence for `day`, but we still
      evaluate `year`, `month`, and `utc_offset`.
    • The final `DiagnosticReport` is guaranteed to contain all four keys
      exactly once, satisfying the API stability contract.

Author: Agent-2 Assembly Line
Context Sync: `.context/birth-validator-arch.md` v1.1.0
"""

from __future__ import annotations

from astromity_birth_validator.models import (
    BirthDataInput,
    DiagnosticReport,
    ErrorAccumulator,
)
from astromity_birth_validator.constants import FIELD_KEYS, OK

# Import discrete validator stages — explicit submodule paths keep the
# dependency graph legible for Agent 3 debugging sessions.
from astromity_birth_validator.validators.lexical import coerce_and_validate
from astromity_birth_validator.validators.temporal import validate_temporal
from astromity_birth_validator.validators.offset import validate_offset
from astromity_birth_validator.validators.cross_field import validate_cross_field


def run_pipeline(raw_input: dict) -> DiagnosticReport:
    """
    Execute the four-stage Collect-All validation assembly line.

    Parameters
    ----------
    raw_input : dict
        Untrusted user input map. See `validate_birth_data()` docstring
        for expected shape.

    Returns
    -------
    DiagnosticReport
        A fully-populated diagnostic map per the v1.1.0 operator contract.
        `is_valid` is True iff every field status equals the literal OK.

    Stage Execution Order (Immutable)
    ---------------------------------
    1. Lexical Normalizer  — `coerce_and_validate()` attempts to turn raw
       strings into ints (year/month/day) and validates offset string
       shape. Populates `errors` with LEXICAL_ERROR or MISSING_FIELD.
    2. Temporal Validator  — `validate_temporal()` checks numeric bounds
       on the successfully coerced year/month/day values. If coercion
       failed for a field, that field is skipped here (its error is
       already recorded).
    3. Offset Validator    — `validate_offset()` checks regex match and
       numeric range of the utc_offset string.
    4. Cross-Field Validator — `validate_cross_field()` runs ONLY on fields
       that passed stages 1-3. It validates month-day coherence and
       leap-year logic.

    Thread Safety
    -------------
    This function is stateless; all mutation is local to the `errors`
    accumulator created inside the call. Safe for concurrent Groq
    inference loops without locks.
    """
    # ------------------------------------------------------------------
    # Initialise the error accumulator and a coerced-value registry.
    # coerced holds successfully parsed primitives so that downstream
    # stages do not re-parse strings.
    # ------------------------------------------------------------------
    errors: ErrorAccumulator = {}
    coerced: dict[str, int | str] = {}

    # ------------------------------------------------------------------
    # Stage 1: Lexical Normalizer (Agent 2 — lightweight coercion)
    # ------------------------------------------------------------------
    coerce_and_validate(raw_input, errors, coerced)

    # ------------------------------------------------------------------
    # Stage 2: Temporal Bounds (Agent 2 — independent field checks)
    # ------------------------------------------------------------------
    validate_temporal(errors, coerced)

    # ------------------------------------------------------------------
    # Stage 3: UTC Offset Validation (Agent 2 — strict numeric regex)
    # ------------------------------------------------------------------
    validate_offset(raw_input, errors)

    # ------------------------------------------------------------------
    # Stage 4: Cross-Field Coherence (Agent 3 — leap-year & month lengths)
    # ------------------------------------------------------------------
    # We pass the full raw_input so the cross-field stage can inspect
    # whether the original request contained IANA names (defensive check).
    validate_cross_field(errors, coerced, raw_input)

    # ------------------------------------------------------------------
    # Reporter: Assemble the guaranteed-shape DiagnosticReport.
    # ------------------------------------------------------------------
    fields: dict[str, str] = {}
    all_ok: bool = True

    for key in FIELD_KEYS:
        status = errors.get(key, OK)
        fields[key] = status
        if status != OK:
            all_ok = False

    return {
        "is_valid": all_ok,
        "fields": fields,
    }
