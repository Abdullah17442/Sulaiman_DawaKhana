# GeneralDoctor AI — backend

GeneralDoctor AI provides **medical guidance, not diagnosis**. It must not
diagnose, prescribe, or recommend medication changes.

## Current status (Phase 2)

Only the **Emergency Safety Engine** and the **safety gate** are implemented.
No other agents, APIs, Gemini integration, RAG, OCR, or disease models exist
yet.

> **Clinical status: DRAFT.** No emergency rule, synonym, threshold, context
> lexicon, or message has been clinically approved. See
> [docs/CLINICAL_REVIEW.md](../docs/CLINICAL_REVIEW.md).

## Run the tests

```bash
cd backend
python -m pip install "pytest>=8"
python -m pytest -q
```

The safety code uses only the Python standard library (3.11+) and has no
runtime dependencies.

## Layout

```
src/generaldoctor/safety/
  gate.py                    SafetyGate + checkpoints (GDM-S15)
  emergency/
    README.md                engine architecture
    config/emergency_rules.json   versioned DRAFT rules, lexicons, messages
    text.py                  raw-text tokenizer
    phrases.py               phrase grammar for rule dictionaries
    rules.py                 config loading + strict validation
    matcher.py               deterministic raw-text matcher (ConText-style)
    messages.py              message resolver + local generic fallback
    engine.py                fail-closed engine wrapper (self-test, timeout)
    audit.py                 hash-chained audit records
    models.py                inputs/results
tests/emergency/             unit + integration tests
```
