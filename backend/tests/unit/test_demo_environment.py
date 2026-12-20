"""Unit & end-to-end tests for the isolated local DemoEnvironment."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.demo.environment import DemoEnvironment, get_demo_environment
from app.main import create_app


def test_demo_environment_initializes_and_runs_all_scenarios() -> None:
    demo = DemoEnvironment()

    # Ingested synthetic corpus (3 demo docs)
    assert demo.ingestion_report.documents_processed == 3
    assert demo.ingestion_report.chunks_generated >= 3
    assert demo.ingestion_report.documents_failed == 0

    # Alerts: SYNAPSE (87%) and CODEFEST (85%) trigger; ROBOWARS (45%), null, and 0 skipped/below
    active = demo.alert_repository.list_active()
    active_names = {a.event_name for a in active}
    assert active_names == {"SYNAPSE", "CODEFEST"}

    # Repeated monitoring cycle does NOT duplicate alerts
    rerun = demo.alert_engine.run_evaluation()
    assert rerun.alerts_created == 0
    assert len(demo.alert_repository.list_active()) == 2

    # Scenario 1: Policy question -> RAG + citation + page number
    s1 = demo.orchestrator.handle_query("What are the registration rules for SYNAPSE?")
    assert s1.intent == "DOCUMENT_QUERY"
    assert s1.status == "success"
    assert s1.sources["documents"]["citations"][0]["page_number"] >= 1
    assert "[DEMO PROVIDER]" in s1.answer

    # Scenario 2: Live intelligence -> SQL comparison
    s2 = demo.orchestrator.handle_query("Compare registrations across all events.")
    assert s2.intent == "DATABASE_QUERY"
    assert s2.status == "success"
    assert len(s2.sources["database"]["metrics"]) >= 3

    # Scenario 3: Combined intelligence -> SQL + RAG
    s3 = demo.orchestrator.handle_query(
        "How many people have registered for SYNAPSE, and what are its registration rules?"
    )
    assert s3.intent == "COMBINED_QUERY"
    assert s3.status == "success"
    assert s3.execution["database_executed"] is True
    assert s3.execution["rag_executed"] is True
    assert "870" in s3.answer

    # Scenario 5: Unsupported question
    s5 = demo.orchestrator.handle_query("Tell me the weather forecast tomorrow.")
    assert s5.intent == "UNSUPPORTED_QUERY"
    assert s5.status == "unsupported"


def test_demo_mode_api_endpoints_never_require_production_creds() -> None:
    get_demo_environment.cache_clear()
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None,
        app_env="demo",
        demo_mode=True,
        database_url=None,
        pinecone_api_key=None,
        hf_token=None,
    )
    client = TestClient(app)

    status_resp = client.get("/api/system/status")
    assert status_resp.status_code == 200
    svcs = {s["name"]: s for s in status_resp.json()["services"]}
    assert svcs["Backend API"]["detail"] == "DEMO ENVIRONMENT"
    assert svcs["Neon PostgreSQL"]["detail"] == "Simulated (Demo JSON)"

    alerts_resp = client.get("/api/alerts/active")
    assert alerts_resp.status_code == 200
    assert alerts_resp.json()["monitoring_status"] == "demo_mode"
    assert len(alerts_resp.json()["alerts"]) == 2

    ask_resp = client.post(
        "/api/assistant/query",
        json={"question": "How many registrations does SYNAPSE currently have?"},
    )
    assert ask_resp.status_code == 200
    assert ask_resp.json()["status"] == "success"
    assert "870" in ask_resp.json()["answer"]
    get_demo_environment.cache_clear()
