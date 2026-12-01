import pytest

from generaldoctor.safety.emergency.matcher import RawTextMatcher
from generaldoctor.safety.emergency.models import InputSource, SafetyInput
from generaldoctor.safety.emergency.rules import load_ruleset


@pytest.fixture(scope="session")
def ruleset():
    return load_ruleset()


@pytest.fixture(scope="session")
def matcher(ruleset):
    return RawTextMatcher(ruleset)


@pytest.fixture
def evaluate(matcher):
    """Evaluate one or more user-message texts with the real draft rules."""

    def _evaluate(*texts, source=InputSource.USER_MESSAGE):
        return matcher.evaluate([SafetyInput(t, source) for t in texts])

    return _evaluate


def ids(outcomes):
    return {o.rule_id for o in outcomes}
