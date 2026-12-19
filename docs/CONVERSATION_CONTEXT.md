# Lightweight Conversation Context

Implemented in `backend/app/orchestration/intent_classifier.py` (`resolve_context_event`).

- Accepts up to **6** recent user messages (`context_messages`, bounded in both Pydantic schema and orchestrator).
- Resolves simple follow-up pronouns (`its`, `it`, `that event`, `this event`) to the most recent capitalized event name.
- Stores no sensitive participant data, no server-side session state, and no vector-based long-term memory.
- Gracefully leaves `event_name=None` when context is absent or ambiguous.
