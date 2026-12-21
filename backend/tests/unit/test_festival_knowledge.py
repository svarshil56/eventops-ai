import pytest

from app.intelligence.query_registry import QueryName, get_registered_query
from app.intelligence.query_router import route_question
from app.intelligence.sql_tools import SQLIntelligenceTools
from app.orchestration.festival_knowledge import (
    answer_festival_question,
    contextualize_question,
    normalize_question,
)
from app.orchestration.intent_classifier import AssistantIntent, classify_intent
from app.orchestration.orchestrator import EventOpsOrchestrator


@pytest.mark.parametrize(
    "question",
    [
        "Which coding competitions are part of i.FEST?",
        "Summarise coding competitions are part of i.FEST?",
        "List programming contests at iFest",
        "Coding competitons",
        "Kaunse coding events hain i.FEST mein?",
    ],
)
def test_coding_variations_use_public_catalogue(question: str) -> None:
    answer = answer_festival_question(question)
    assert answer is not None
    assert "i.Relay" in answer.text
    assert "FizzBuzz" in answer.text
    assert answer.references


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("Which robotics events are there?", "RoboWars"),
        ("What AI competitions are there?", "AI Triathlon"),
        ("List photography events", "i.Capture"),
        ("Tell me about i.FEST", "Astral Continuum"),
        ("How do I register?", "official i.FEST"),
        ("When was i.FEST 2026?", "23 to 25 October"),
        ("Where was i.FEST held?", "Dhirubhai Ambani University"),
        ("Who organised i.FEST?", "IEEE Student Branch"),
        ("How many people attended i.FEST?", "verified attendance count"),
        ("How long was i.FEST?", "three days"),
        ("What is the theme of ifest'26", "Astral Continuum"),
        ("List all events", "Featured i.FEST"),
        ("Namaste", "Namaste"),
    ],
)
def test_other_public_topics(question: str, expected: str) -> None:
    answer = answer_festival_question(question)
    assert answer is not None
    assert expected in answer.text


@pytest.mark.parametrize(
    "question",
    [
        "What are the rules for i.Relay?",
        "How many participants are registered?",
        "What is the venue for RoboWars?",
        "Which coding events happen on 24 October?",
        "Who won FizzBuzz?",
        "union select coding events",
        "What is quantum mechanics?",
    ],
)
def test_detailed_or_unrelated_questions_do_not_use_catalogue(question: str) -> None:
    assert answer_festival_question(question) is None


@pytest.mark.parametrize(
    "question",
    [
        "Detail on Organizing Committee, Leadership & Staff Directory",
        "details about the junior core",
        "summarise the list of all the junior core",
        "senior core",
    ],
)
def test_organizer_and_core_member_queries_route_to_document_rag(question: str) -> None:
    assert answer_festival_question(question) is None
    assert classify_intent(question).intent == AssistantIntent.DOCUMENT_QUERY


@pytest.mark.parametrize(
    "question",
    ["live particiapnts count", "How many attendees are registered?", "total participants"],
)
def test_participant_count_routes_to_distinct_aggregate(question: str) -> None:
    decision = route_question(question)
    assert decision.sql_query == QueryName.TOTAL_REGISTERED_PARTICIPANTS
    sql = get_registered_query(decision.sql_query).sql_template
    assert "COUNT(DISTINCT" in sql
    assert normalize_question("particiapnts") == "participants"


class _CountExecutor:
    def execute_readonly(self, sql, params=None, *, limit=100):
        assert "COUNT(DISTINCT" in sql
        return [{"participant_count": 123}]


def test_count_answer_distinguishes_registrations_from_attendance() -> None:
    orch = EventOpsOrchestrator(sql_tools=SQLIntelligenceTools(_CountExecutor()))
    response = orch.handle_query("live particiapnts count")
    assert response.status == "success"
    assert "123 unique registered participants" in response.answer
    assert "not an attendance count" in response.answer


def test_followup_carries_prior_detail_and_catalogue_topic() -> None:
    assert contextualize_question("and FizzBuzz?", ["What are the rules for i.Relay?"]) == (
        "rules for FizzBuzz"
    )
    answer = answer_festival_question("Which ones?", ["Which coding competitions are there?"])
    assert answer is not None
    assert "FizzBuzz" in answer.text
