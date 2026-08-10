---
type: structural_context
project: "Astromity-DevOps"
component: "BirthDataValidator"
version: "1.1.1"
architecture: "Multi-Agent Stateless Assembly Line"
last_updated: 2026-08-07T14:20:00Z
---

## Validated Operator Requirements
1. **Validation Philosophy:** Collect-All (Option 2) — Accumulate every violation before returning.
2. **UTC Offset Contract:** Strict Numeric ±HH:MM (Option A) — ISO 8601 style only.
3. **Gregorian Boundaries:** Hard Year range [1900, 2100].
4. **Output Schema:** Rich diagnostic object with per-field status codes (e.g., `{"day": "INVALID_FOR_MONTH", "month": "OK"}`).
5. **Stack:** Python module leveraging native `datetime` / `zoneinfo`.
6. **Removed Constraints:** Leap-Second awareness and Historical Calendar Support are **obliterated** from scope. Standard proleptic Gregorian only.

## Architectural Resolution: Collect-All Pipeline
**Model:** Immutable Accumulator Pattern.
- Each validator receives the input map and a mutable (or copy-on-write) error accumulator.
- All independent field validators run to completion regardless of intermediate failures.
- Cross-field validators (leap-year day logic) run last, adding to the same accumulator.
- The pipeline always returns a full 4-field diagnostic map plus a top-level `is_valid` boolean.

## Stage Design (Agent 2 Modular Snippets)
### Stage 1: Lexical Normalizer
- Coerce raw strings to typed primitives (`int`, `str`).
- Non-numeric inputs emit `LEXICAL_ERROR` for that field and halt further *semantic* checks on that specific field only.

### Stage 2: Independent Field Validators (All run unconditionally)
| Validator | Bounds / Rule | Error Codes |
|-----------|--------------|-------------|
| `YearValidator` | int ∈ [1900, 2100] | `YEAR_OUT_OF_RANGE` |
| `MonthValidator` | int ∈ [1, 12] | `MONTH_OUT_OF_RANGE` |
| `DayValidator` | int ∈ [1, 31] (syntactic) | `DAY_OUT_OF_RANGE` |
| `UtcOffsetValidator` | regex `^[+-]([01]\d\|2[0-3]):[0-5]\d$` (syntactic; ±14:00 ceiling enforced in numeric pass) | `OFFSET_FORMAT_INVALID`, `OFFSET_OUT_OF_RANGE` |

### Stage 3: Cross-Field Validators (Run only if Stage 2 passed for relevant fields)
- **Month-Day Coherence:** Validate day against real calendar month lengths. Error: `DAY_INVALID_FOR_MONTH`.
- **Leap-Year Exception:** Allow Feb 29 only on leap years. Error: `DAY_INVALID_FOR_LEAP_YEAR`.
- **Offset Purity:** Ensure offset is clean ±HH:MM with no IANA names. Error: `OFFSET_NAMED_TZ_DISALLOWED` (defensive).

### Stage 4: Reporter
- Assembles final `DiagnosticReport`.
- Schema:
  ```json
  {
    "is_valid": false,
    "fields": {
      "year": "OK",
      "month": "OK",
      "day": "DAY_INVALID_FOR_MONTH",
      "utc_offset": "OK"
    }
  }
  ```
- On full success, all four field values are `"OK"` and `is_valid` is `true`.

## Module Structure
```
astromity_birth_validator/
├── __init__.py          # Public API: validate_birth_data(input_dict) -> DiagnosticReport
├── pipeline.py          # Collect-All orchestrator
├── validators/
│   ├── __init__.py
│   ├── lexical.py       # Coercion
│   ├── temporal.py      # Year, Month, Day bounds
│   ├── offset.py        # ±HH:MM parser
│   └── cross_field.py   # Leap-year & month-day coherence
├── models.py            # TypedDict / dataclass definitions
└── constants.py         # BOUNDS_YEAR_MIN, BOUNDS_YEAR_MAX, MONTH_DAYS, etc.
```

## Simplifications Achieved by Operator Revision
- **No Leap-Second Table:** Python `datetime.time` bounds (0-59) are now fully sufficient.
- **No Julian Calendar Logic:** Native `calendar.monthrange()` and `datetime` leap-year checks cover the entire 1900–2100 range.
- **Reduced Latency Budget:** Collect-All adds marginal compute cost, but without historical/leap-second complexity, the pipeline remains lightweight and Groq-friendly.

