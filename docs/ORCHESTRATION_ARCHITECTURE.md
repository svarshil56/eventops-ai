# Orchestration Architecture

```mermaid
flowchart TD
    UI["Frontend (/chat, /alerts, /)"] --> API["POST /api/assistant/query"]
    API --> IC["IntentClassifier + Context Resolver"]
    IC --> EP["ExecutionPlan"]
    EP -->|DATABASE_QUERY / COMBINED_QUERY| SQL["SQLIntelligenceTools (Read-Only)"]
    EP -->|DOCUMENT_QUERY / COMBINED_QUERY| RAG["HybridRetriever + GroundedAnswerGenerator"]
    EP -->|ALERT_QUERY| AL["AlertRepository / AlertEngine"]
    SQL --> RC["ResponseComposer"]
    RAG --> RC
    AL --> RC
    RC --> RESP["Unified Response (request_id, sources, execution, latencies)"]
```

The orchestrator coordinates existing subsystems cleanly without duplicating business logic or introducing multi-agent frameworks.
