# Orchestration Architecture

```mermaid
flowchart TD
    UI["Frontend (/chat)"] --> API["POST /api/assistant/query"]
    API -->|Supported broad public overview| CAT["Curated facts + official links"]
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

Detailed rules and committee/core-member questions bypass the curated public catalogue and route to document RAG. In production/staging, the public assistant response omits internal execution and latency diagnostics. The orchestrator coordinates existing subsystems without duplicating business logic or introducing multi-agent frameworks.
