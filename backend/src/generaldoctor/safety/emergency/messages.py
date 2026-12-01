"""Emergency message resolution (GDM-S14).

GENERIC_URGENT_MESSAGE lives in code, not in the rule file, so it is
available even when the rule configuration is missing or corrupt and with
no network or API of any kind.
"""

from __future__ import annotations

from .models import EvaluationStatus, MatchReport, ResolvedMessage
from .rules import RuleSet

GENERIC_URGENT_MESSAGE = ResolvedMessage(
    message_id="MSG-GENERIC-URGENT-FALLBACK",
    kind="urgent",
    text=(
        "If you may be experiencing a medical emergency, seek urgent medical care now "
        "or contact your local emergency services. Do not wait for this application "
        "to assess your symptoms."
    ),
    # Suggested wording from the Phase 2 brief. Not yet clinically approved.
    clinical_approval_status="draft",
    is_fallback=True,
)


class MessageResolutionError(Exception):
    """A rule matched but its message cannot be produced."""


def resolve_messages(report: MatchReport, ruleset: RuleSet) -> tuple[ResolvedMessage, ...]:
    if report.status is EvaluationStatus.MATCHED:
        outcomes, attr = report.matched, "urgent_message_id"
    elif report.status is EvaluationStatus.NEEDS_CLARIFICATION:
        outcomes, attr = report.clarifications, "clarification_message_id"
    else:
        return ()
    if not outcomes:
        raise MessageResolutionError(f"status {report.status.value} without rule outcomes")

    by_id: dict[str, list[str]] = {}
    for outcome in outcomes:                       # priority order preserved
        message_id = getattr(outcome, attr)
        if attr == "urgent_message_id" and outcome.experiencer == "other" \
                and outcome.third_person_urgent_message_id:
            message_id = outcome.third_person_urgent_message_id   # ER-04
        by_id.setdefault(message_id, []).append(outcome.rule_id)

    resolved = []
    for message_id, rule_ids in by_id.items():
        message = ruleset.messages.get(message_id)
        if message is None or not message.text.strip():
            raise MessageResolutionError(f"message {message_id!r} is missing")
        resolved.append(ResolvedMessage(
            message_id=message_id,
            kind=message.kind,
            text=message.text,
            clinical_approval_status=message.approval.status,
            rule_ids=tuple(rule_ids),
        ))
    return tuple(resolved)
