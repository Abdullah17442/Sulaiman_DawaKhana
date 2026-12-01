"""ER-07: location-specific emergency numbers, shown only when verified."""

import json
from datetime import date, datetime, timedelta, timezone

import pytest

from generaldoctor.safety.emergency.contacts import (
    DEFAULT_CONTACTS_PATH,
    GENERIC_SERVICES_TEXT,
    ContactDirectory,
    load_contacts,
)
from generaldoctor.safety.emergency.engine import EmergencySafetyEngine
from generaldoctor.safety.emergency.models import EvaluationStatus as S
from generaldoctor.safety.gate import CaseSafetyContext, Checkpoint, SafetyGate
from generaldoctor.safety.emergency.models import InputSource

TODAY = date(2026, 12, 1)
CLOCK = lambda: datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)  # noqa: E731


@pytest.fixture
def raw():
    return json.loads(DEFAULT_CONTACTS_PATH.read_text(encoding="utf-8"))


def verified(raw, when="2026-11-01"):
    for s in raw["countries"]["PK"]["services"]:
        s.update({"source": "test fixture", "verified_by": "Test Verifier", "verified_at": when})
    return raw


def write(tmp_path, raw):
    p = tmp_path / "contacts.json"
    p.write_text(json.dumps(raw), encoding="utf-8")
    return p


def test_shipped_pakistan_entries_are_unverified_so_generic_wording_is_used():
    directory = load_contacts()
    assert directory.services_text("PK", TODAY) == GENERIC_SERVICES_TEXT


def test_verified_entry_is_used_for_that_country(raw):
    directory = ContactDirectory.from_dict(verified(raw))
    text = directory.services_text("PK", TODAY)
    assert "1122" in text and text != GENERIC_SERVICES_TEXT


@pytest.mark.parametrize("country", [None, "", "ZZ", "pk-invalid"])
def test_unknown_or_unsupported_location_uses_generic_wording(raw, country):
    assert ContactDirectory.from_dict(verified(raw)).services_text(country, TODAY) == GENERIC_SERVICES_TEXT


def test_expired_verification_falls_back_to_generic(raw):
    stale = (TODAY - timedelta(days=raw["max_age_days"] + 1)).isoformat()
    assert ContactDirectory.from_dict(verified(raw, stale)).services_text("PK", TODAY) == GENERIC_SERVICES_TEXT


def test_entry_missing_source_is_not_shown(raw):
    raw = verified(raw)
    for s in raw["countries"]["PK"]["services"]:
        s["source"] = None
    assert ContactDirectory.from_dict(raw).services_text("PK", TODAY) == GENERIC_SERVICES_TEXT


def test_urgent_message_includes_verified_number_for_users_country(raw, tmp_path):
    engine = EmergencySafetyEngine(contacts_path=write(tmp_path, verified(raw)), clock=CLOCK)
    result = engine.evaluate("I am coughing blood", country="PK")
    assert result.status is S.MATCHED
    assert "1122" in result.message.text
    assert "{" not in result.message.text


def test_message_without_country_uses_generic_wording(raw, tmp_path):
    engine = EmergencySafetyEngine(contacts_path=write(tmp_path, verified(raw)), clock=CLOCK)
    text = engine.evaluate("I am coughing blood").message.text
    assert GENERIC_SERVICES_TEXT in text and "1122" not in text


@pytest.mark.parametrize("content", [None, "{not json"])
def test_missing_or_corrupt_contacts_never_affect_emergency_detection(tmp_path, content):
    p = tmp_path / "contacts.json"
    if content is not None:
        p.write_text(content, encoding="utf-8")
    result = EmergencySafetyEngine(contacts_path=p).evaluate("I am coughing blood", country="PK")
    assert result.status is S.MATCHED
    assert GENERIC_SERVICES_TEXT in result.message.text


@pytest.mark.parametrize("text", ["I have chest pain", "I fainted yesterday", "My father experienced fainting",
                                  "I might have difficulty breathing", "my son is coughing blood"])
def test_no_resolved_message_contains_an_unfilled_placeholder(text):
    for m in EmergencySafetyEngine().evaluate(text).messages:
        assert "{" not in m.text and "}" not in m.text


def test_gate_passes_case_country_to_the_engine(raw, tmp_path):
    engine = EmergencySafetyEngine(contacts_path=write(tmp_path, verified(raw)), clock=CLOCK)
    case = CaseSafetyContext("c1", country="PK")
    case.add("I can't breathe", InputSource.USER_MESSAGE)
    assert "1122" in SafetyGate(engine).check(case, Checkpoint.FIRST_MESSAGE).user_message.text


def test_unknown_placeholder_in_message_is_invalid():
    from generaldoctor.safety.emergency.rules import DEFAULT_RULES_PATH, RuleConfigError, parse_ruleset
    raw = json.loads(DEFAULT_RULES_PATH.read_text(encoding="utf-8"))
    raw["messages"]["MSG-URGENT-EMR-001"]["text"] += " Call {phone_number}."
    with pytest.raises(RuleConfigError):
        parse_ruleset(raw)
