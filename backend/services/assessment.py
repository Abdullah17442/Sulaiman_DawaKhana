"""Turns a recorded model result into a plain-language next step.

The model's own label and confidence are never changed. This module decides what
people are told about them, using fixed rules rather than Gemini.

The questions, their points and the wording have NOT been clinically reviewed.
They need a clinician's approval before real use (DB-Structure.md section 9).
"""

import re
from dataclasses import dataclass
from typing import Any

COVID_LABELS = {"covid", "positive"}
QUESTIONS_ABOVE = 0.50
REPORTS_FROM = 0.70
COVID_ABOVE = 0.90
TEST_SOON_POINTS = 2

NOT_A_DIAGNOSIS = "This is a computer's estimate, not a confirmed diagnosis."


@dataclass(frozen=True)
class FollowUpQuestion:
    id: str
    text: str
    points: int = 0


FOLLOW_UP_QUESTIONS = (
    FollowUpQuestion(
        "warning_signs",
        "Right now, do you have trouble breathing, chest pain that won't go away, "
        "sudden confusion, or blue or grey lips?",
    ),
    FollowUpQuestion(
        "positive_test", "Have you had a positive COVID test in the last 10 days?", 3
    ),
    FollowUpQuestion(
        "smell_taste", "Have you recently lost your sense of smell or taste?", 2
    ),
    FollowUpQuestion(
        "close_contact",
        "In the last 14 days, have you spent time close to someone who had COVID?",
        1,
    ),
    FollowUpQuestion(
        "symptoms",
        "Do you have a new fever, cough or sore throat? If yes, when did it start?",
        1,
    ),
)

_ASSESSMENTS = {
    "covid": (
        "This looks like COVID-19",
        "The computer model is very sure about this result. Please stay away from others "
        "where you can, take a PCR test to confirm it, and talk to a doctor. "
        f"{NOT_A_DIAGNOSIS}",
    ),
    "reports": (
        "We need a bit more information",
        "The computer model saw some signs that need checking, but it is not sure enough to "
        "give you an answer. Please share a COVID-19 or other medical test report with the "
        "Add test report button, or a chest X-ray image with the Add image button, for "
        "additional context. A chest X-ray cannot confirm COVID-19, and uploading more "
        "information will not change this recorded result. If you have no report or image, "
        "a PCR test is the best next step. "
        f"{NOT_A_DIAGNOSIS}",
    ),
    "questions": (
        "We're not sure yet",
        "The computer model could not give a clear answer. Please answer a few short "
        "questions in the chat with yes, no or not sure, so we can suggest what to do next. "
        f"{NOT_A_DIAGNOSIS}",
    ),
    "unclear": (
        "No clear answer",
        "The computer model could not tell either way. Please take a PCR test or talk to a "
        f"doctor if you feel unwell or are worried. {NOT_A_DIAGNOSIS}",
    ),
    "urgent": (
        "Get medical help now",
        "What you described can be serious, whatever the cause. Please call your local "
        "emergency number or go to the nearest hospital now. Don't wait for a test.",
    ),
    "test_soon": (
        "Please get tested soon",
        "Your answers mean COVID-19 is possible, but we can't say that you have it. Please "
        "take a PCR test as soon as you can, stay away from others until you get the result, "
        f"and talk to a doctor. {NOT_A_DIAGNOSIS}",
    ),
    "watch": (
        "Keep an eye on how you feel",
        "Your answers don't point strongly to COVID-19, but we can't rule it out. Take a "
        "test if you want to be certain or if you start to feel unwell, and talk to a doctor "
        f"if you are worried. {NOT_A_DIAGNOSIS}",
    ),
}

_OTHER_RESULTS = {
    "normal": (
        "No signs of COVID-19 found",
        "The computer model did not see signs of COVID-19 in this X-ray. It can miss things, "
        f"so talk to a doctor if you feel unwell. {NOT_A_DIAGNOSIS}",
    ),
    "negative": (
        "No signs of COVID-19 found",
        "The computer model did not find signs of COVID-19 in these blood results. It misses "
        "some people who do have it, so take a PCR test if you feel unwell. "
        f"{NOT_A_DIAGNOSIS}",
    ),
    "viral_pneumonia": (
        "This may be a different chest infection",
        "The X-ray looks more like a lung infection caused by another virus (viral "
        "pneumonia) than COVID-19. Please see a doctor soon to have it checked. "
        f"{NOT_A_DIAGNOSIS}",
    ),
}


def _result(level: str, wording: tuple[str, str]) -> dict[str, str]:
    return {"level": level, "title": wording[0], "message": wording[1]}


def is_covid_result(prediction: dict[str, Any]) -> bool:
    return str(prediction["prediction"]).lower() in COVID_LABELS


def assess(prediction: dict[str, Any]) -> dict[str, str]:
    label = str(prediction["prediction"]).lower()
    if label not in COVID_LABELS:
        return _result("other", _OTHER_RESULTS.get(label, _ASSESSMENTS["unclear"]))

    confidence = prediction.get("confidence")
    if confidence is None or confidence <= QUESTIONS_ABOVE:
        level = "unclear"
    elif confidence > COVID_ABOVE:
        level = "covid"
    elif confidence >= REPORTS_FROM:
        level = "reports"
    else:
        level = _outcome((prediction.get("follow_up") or {}).get("answers", {}))
    return _result(level, _ASSESSMENTS[level])


def explainable_result(prediction: dict[str, Any]) -> dict[str, str | None]:
    """The result as Gemini may see it.

    Below the COVID band Gemini gets the plain-language result instead of the raw
    label, so it cannot tell someone they have COVID-19.
    """
    assessment = assess(prediction)
    if is_covid_result(prediction) and assessment["level"] != "covid":
        return {"prediction": assessment["title"], "guidance": assessment["message"]}
    return {"prediction": prediction.get("prediction"), "guidance": prediction.get("guidance")}


def _outcome(answers: dict[str, str]) -> str:
    if answers.get("warning_signs") == "yes":
        return "urgent"
    if any(question.id not in answers for question in FOLLOW_UP_QUESTIONS):
        return "questions"
    points = sum(q.points for q in FOLLOW_UP_QUESTIONS if answers[q.id] == "yes")
    return "test_soon" if points >= TEST_SOON_POINTS else "watch"


def next_question(follow_up: dict[str, Any] | None) -> FollowUpQuestion | None:
    answers = (follow_up or {}).get("answers", {})
    if _outcome(answers) != "questions":
        return None
    return next(q for q in FOLLOW_UP_QUESTIONS if q.id not in answers)


def ask_next(follow_up: dict[str, Any] | None) -> dict[str, Any]:
    """Return the saved state with its next unanswered question marked as asked."""
    question = next_question(follow_up)
    return {
        "asked": question.id if question else None,
        "answers": dict((follow_up or {}).get("answers", {})),
    }


def record_answer(
    follow_up: dict[str, Any] | None, question_id: str, answer: str
) -> dict[str, Any]:
    answers = {**(follow_up or {}).get("answers", {}), question_id: answer}
    return ask_next({"answers": answers})


_UNSURE = re.compile(r"(not sure|unsure|maybe|no idea|idk|i (don'?t|do not) know)\b")
_YES = re.compile(r"(yes|yeah|yep|yup|y)\b")
_NO = re.compile(r"(no|nope|nah|n)\b")


def parse_answer(message: str) -> str | None:
    """Read yes / no / unsure from the start of a reply; None if it is neither."""
    text = message.strip().lower().replace("’", "'")
    if "?" in text:
        return None
    for pattern, answer in ((_UNSURE, "unsure"), (_YES, "yes"), (_NO, "no")):
        if pattern.match(text):
            return answer
    return None


def announcement(prediction: dict[str, Any]) -> str:
    """The chat message shown when a new result arrives."""
    assessment = assess(prediction)
    text = f"{assessment['title']}. {assessment['message']}"
    if assessment["level"] == "questions":
        text += f"\n\n{next_question(prediction.get('follow_up')).text}"
    return text
