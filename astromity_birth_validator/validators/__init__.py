"""
Astromity Birth Data Validator — Validator Sub-package
=======================================================

This directory houses the four discrete validation stages mandated by
the Multi-Agent Stateless Assembly Line architecture:

    1. lexical.py      — String-to-primitive coercion.
    2. temporal.py     — Independent bounds for year, month, day.
    3. offset.py       — Strict numeric ±HH:MM parsing.
    4. cross_field.py  — Leap-year coherence and month-day length checks.

Each module exposes a single stateless function that accepts the raw or
partially-coerced input map plus an error accumulator dict. The modules
are deliberately decoupled so that Agent 2 can swap implementations (e.g.
rewrite offset.py to use a compiled C-extension regex) without touching
the orchestrator in pipeline.py.

Import contract: pipeline.py imports these directly by submodule path
rather than through this `__init__.py` to keep the dependency graph
explicit and traceable during debugging.

Context Sync: `.context/birth-validator-arch.md` v1.1.0
"""
