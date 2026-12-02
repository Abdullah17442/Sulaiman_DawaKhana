"""Emergency message resolution (GDM-S14).

GENERIC_URGENT_MESSAGE lives in code, not in the rule file, so it is
available even when the rule configuration is missing or corrupt and with
no network or API of any kind.
"""

from __future__ import annotations

from .contacts import GENERIC_SERVICES_TEXT, SERVICES_PLACEHOLDER
from .models import EvaluationStatus, MatchReport, ResolvedMessage
from .rules import SYMPTOM_PLACEHOLDER, RuleSet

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


MODEL_CLARIFICATION_MESSAGE = ResolvedMessage(
    message_id="MSG-MODEL-CLARIFY",
    kind="clarification",
    text=(
        "Some of what you described could need urgent care. Is this happening now, and is it severe? "
        "If you are not sure, seek urgent medical care now or contact your local emergency services."
    ),
    # Shown when the model second opinion says "possible" (ER-15). Not yet clinically approved.
    clinical_approval_status="draft",
)


class MessageResolutionError(Exception):
    """A rule matched but its message cannot be produced."""


def resolve_messages(report: MatchReport, ruleset: RuleSet,
                     services_text: str = GENERIC_SERVICES_TEXT) -> tuple[ResolvedMessage, ...]:
    if report.status is EvaluationStatus.MATCHED:
        outcomes, attr = report.matched, "urgent_message_id"
    elif report.status is EvaluationStatus.NEEDS_CLARIFICATION:
        outcomes, attr = report.clarifications, "clarification_message_id"
    else:
        return ()
    if not outcomes:
        raise MessageResolutionError(f"status {report.status.value} without rule outcomes")

    rules = {r.rule_id: r for r in ruleset.rules}
    # resolved id -> (base message id, symptom label or None, rule ids)
    plan: dict[str, tuple[str, str | None, list[str]]] = {}
    for outcome in outcomes:                       # priority order preserved
        message_id, label = getattr(outcome, attr), None
        if attr == "urgent_message_id" and outcome.experiencer == "other" \
                and outcome.third_person_urgent_message_id:
            message_id = outcome.third_person_urgent_message_id   # ER-04
        if attr == "clarification_message_id" and outcome.clarification_reasons:
            template = ruleset.clarification_templates.get(outcome.clarification_reasons[0])
            rule = rules.get(outcome.rule_id)
            if template is not None:                               # ER-11
                if rule is None or not rule.clarification_label:
                    raise MessageResolutionError(f"no clarification label for {outcome.rule_id}")
                message_id, label = template, rule.clarification_label
        resolved_id = message_id if label is None else f"{message_id}:{outcome.rule_id}"
        plan.setdefault(resolved_id, (message_id, label, []))[2].append(outcome.rule_id)

    resolved = []
    for resolved_id, (message_id, label, rule_ids) in plan.items():
        message = ruleset.messages.get(message_id)
        if message is None or not message.text.strip():
            raise MessageResolutionError(f"message {message_id!r} is missing")
        text = message.text if label is None else message.text.replace(SYMPTOM_PLACEHOLDER, label)
        text = text.replace(SERVICES_PLACEHOLDER, services_text)      # ER-07
        resolved.append(ResolvedMessage(
            message_id=resolved_id,
            kind=message.kind,
            text=text,
            clinical_approval_status=message.approval.status,
            rule_ids=tuple(rule_ids),
        ))
    return tuple(resolved)
