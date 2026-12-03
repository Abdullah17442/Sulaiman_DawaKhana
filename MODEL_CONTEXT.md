# Project context: GeneralDoctor AI (Sulaiman DawaKhana) backend

You are writing code for an existing Python project. Read all of this before writing anything.

## 1. What the product is

GeneralDoctor AI gives **medical guidance, not diagnosis**. It must never diagnose, prescribe,
or recommend changes to medication. Users may write in English, Urdu (Arabic script), Roman Urdu,
or a mix of these, and their messages often contain typos.

**Status (Phase 2):** only the **Emergency Safety Engine** and the **Safety Gate** exist.
There are no APIs, web server, RAG, OCR or disease models yet. The only model integration is an
optional Gemini "second opinion" (ER-15). Every clinical rule, threshold and message is a **DRAFT**:
none has been clinically approved.

## 2. Tech stack and layout

- Python **3.11+** (CI tests 3.11, 3.12 and 3.13). Packaging is setuptools via `backend/pyproject.toml`.
- The safety engine uses **only the standard library**, with zero runtime dependencies. This is
  deliberate and enforced by `tests/emergency/test_independence.py`.
- Optional extras: `dev = ["pytest>=8"]`, `llm = ["google-genai>=1.0"]`.
- Tests use pytest. Run them with `cd backend && python -m pytest -q` (`pythonpath = ["src"]`).
- CI (`.github/workflows/backend-tests.yml`) runs the suite, then the gold scenario set:
  `cd backend/src && python -m generaldoctor.safety.emergency.validation ../tests/emergency/gold/gss_v0.jsonl`.
  **Any missed emergency fails CI.**

```
backend/
  pyproject.toml
  src/generaldoctor/
    model_check/gemini.py          GeminiSecondOpinion (optional; needs google-genai)
    safety/
      gate.py                      SafetyGate, Checkpoint, CaseSafetyContext, GateDecision
      emergency/
        config/emergency_rules.json     versioned DRAFT rules, lexicons, messages
        config/emergency_contacts.json  verified-only local emergency numbers (by country)
        text.py        raw-text tokenizer (typo + Urdu-script normalisation)
        phrases.py     phrase grammar: a|b alternatives, word? optional, <num> quantity, "," comma
        quantities.py  temperature extraction (C/F)
        rules.py       config loading + strict validation; REQUIRED_WARNING_SIGNS
        matcher.py     deterministic ConText-style matcher (negation, history, experiencer, uncertainty)
        messages.py    message resolver; GENERIC_URGENT_MESSAGE, MODEL_CLARIFICATION_MESSAGE
        engine.py      EmergencySafetyEngine: fail-closed wrapper (self-test, timeout, audit)
        audit.py       hash-chained JSONL audit records + durable outbox
        contacts.py    emergency contact lookup
        validation.py  gold-set runner
        models.py      all dataclasses/enums (below)
  tests/emergency/     one test file per behaviour area; gold/gss_v0.jsonl = labelled utterances
docs/EMERGENCY_REQUIREMENTS.md   requirements ER-01..ER-15 with acceptance criteria
docs/CLINICAL_REVIEW.md          items awaiting clinician sign-off
```

## 3. Core contracts (do not break these)

### Result statuses (`EvaluationStatus`)
| status | meaning | downstream (LLM, search, explanations) |
|---|---|---|
| `matched` | an emergency rule fired; show urgent message | **blocked** |
| `needs_clarification` | sign mentioned, context unclear; ask a question | **blocked** |
| `no_match` | evaluation completed, nothing found | allowed |
| `engine_unavailable` | engine failed; show generic urgent-care message | **blocked** |

`engine_unavailable` must **never** be treated as `no_match`. `evaluate()` never raises.

### Key types (`safety/emergency/models.py`, all frozen dataclasses)
```python
class InputSource(str, Enum): USER_MESSAGE, USER_ANSWER, REPORT_TEXT, REPORT_DETAIL,
                               STRUCTURED_INTAKE, SYSTEM_SELF_TEST
class ModelVerdict(str, Enum): EMERGENCY="emergency", POSSIBLE="possible", NOT_EMERGENCY="not_emergency"

@dataclass(frozen=True)
class SafetyInput:  text: str; source: InputSource = USER_MESSAGE; input_id: str | None = None

@dataclass(frozen=True)
class ModelAssessment: verdict: ModelVerdict; warning_sign: str | None;
                       evidence: tuple[str, ...]; model_id: str

@dataclass(frozen=True)
class EmergencyEvaluation:
    evaluation_id, status, evaluated_at, engine_version, input_sources, message: ResolvedMessage | None,
    messages, matched_rules, clarification_rules, triggering_evidence, mentions,
    rule_set_id/version/sha256, failure_reason, failure_detail, case_id, audit_recorded,
    second_opinion_status: str | None  # not_asked / unchanged / escalated / unavailable
    second_opinion: ModelAssessment | None
    explanations_allowed -> bool   # True only for successful no_match
    to_dict() -> camelCase JSON-ready dict
```

### Safety gate (`safety/gate.py`)
```python
class Checkpoint(str, Enum): FIRST_MESSAGE, NEW_ANSWER, REPORT_DETAIL_EXTRACTED, REPORT_TEXT_EXTRACTED,
    BEFORE_MEDICAL_SEARCH, BEFORE_LLM, BEFORE_DISEASE_MODEL, BEFORE_FINAL_EXPLANATION, BEFORE_GUIDANCE

@dataclass
class CaseSafetyContext:
    case_id: str; inputs: list[SafetyInput]; country: str | None   # ISO alpha-2
    def add(self, text, source, input_id=None)

class SecondOpinion(Protocol):
    def assess(self, inputs: Sequence[SafetyInput]) -> ModelAssessment: ...

class SafetyGate:
    def __init__(self, engine, *, second_opinion=None, second_opinion_timeout=4.0, audit_sink=None)
    def check(self, case, checkpoint) -> GateDecision      # proceed=True only after no_match
    def run_guarded(self, case, checkpoint, step: Callable[[], T]) -> GuardedOutcome[T]
    def can_retry(self) -> bool
```
- The gate re-evaluates **all** inputs of the case at every checkpoint, so compound signs spread
  across messages are caught.
- **Every** downstream step (Gemini, search, disease model, explanation) must run through
  `run_guarded` / `check`. A downstream exception is a `service_error`, never a safety verdict.
- **Second opinion (ER-15) only escalates.** EMERGENCY turns `no_match` or `needs_clarification` into
  `matched` (generic urgent message). POSSIBLE turns `no_match` into `needs_clarification`. Model errors,
  timeouts and malformed replies leave the rule result unchanged. Rule matches never wait for the model.
- An audit write failure is logged and must never hide or delay urgent guidance.
- `safety/` imports nothing outside the safety package. Gemini code lives in `model_check/`.

### Gemini usage pattern (`model_check/gemini.py`)
- `GeminiSecondOpinion.from_env()` reads `GEMINI_API_KEY` (raises if missing) and
  `GENERALDOCTOR_GEMINI_MODEL` (default `gemini-2.5-flash`). `google.genai` is imported lazily.
- User text is sent as **JSON data** (`{"case_inputs": [...]}`), never mixed into instructions.
  Calls use `response_mime_type="application/json"`, a `response_schema`, and `temperature=0`.
- Replies are strictly validated. A bad reply raises `ModelOutputError(ValueError)`.

## 4. Rules you must follow

**Strict TDD (from Agent.md / laws.md ENG-4.1):**
1. Write no production code without a failing test. Write only enough test to fail, then only enough code to pass.
2. Each cycle covers one behaviour: PLAN → RED (show failing output and why) → GREEN (full suite passes) → REFACTOR (still green).
3. Never weaken, delete or skip a test to get green.
4. Name tests after behaviour (`test_returns_no_match_for_negated_chest_pain`), use Arrange–Act–Assert,
   and don't reach into private internals.
5. Make one commit per behaviour, with an imperative message ending in the requirement ID, e.g.
   `Keep the rule result when the model second opinion fails (ER-15)`.

**Security (ENG-6.1):** validate all external input at the boundary, never hard-code secrets (read them
from env vars), and check resource ownership once users and resources exist.

**CI/CD (ENG-5.2):** never skip or disable CI stages. Fix the cause.

**Clinical safety:**
- Don't invent clinical values (thresholds, triggers, message wording). Use named config values that stay
  `null`/draft until a clinician supplies them. While a value is null, the safe behaviour is to ask a
  clarification, **never** to return `no_match`.
- When in doubt, resolve towards safety. One affirmed mention is enough to escalate.
- Fail closed. Any failure becomes `engine_unavailable` with urgent guidance, never "safe".
- The deterministic engine must keep working with no network, no LLM and no third-party packages.

**Style:** `from __future__ import annotations`, type hints, frozen dataclasses for results, `str` Enums,
module docstrings that cite the requirement ID (GDM-xx / ER-xx), a module-level
`_log = logging.getLogger(__name__)`, and short comments only where the intent is not obvious.
In tests, use fakes instead of real network clients (see `tests/emergency/test_gate.py`, which defines
a `Downstream` fake that records calls, and `GeminiUnavailable(ConnectionError)` etc.).

## 5. Output I expect from you

- Show each TDD cycle in order: the test first, then the minimal code, then the file path for each.
- Give complete file contents or clear diffs against the paths above. Don't invent modules that already exist.
- List any assumptions, and any clinical values you left as `null`/draft for clinician review.

## 6. Your task

<!-- Describe the feature you want here. Example:
"Add a FastAPI endpoint POST /cases/{case_id}/messages that adds the message to a CaseSafetyContext,
runs SafetyGate.check at Checkpoint.NEW_ANSWER, and returns evaluation.to_dict()."
Paste the contents of any files the model needs to edit. -->
