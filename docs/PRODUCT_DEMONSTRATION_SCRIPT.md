# Product Demonstration Script (5–7 Minutes)

1. **The Problem (1 min):** Event organisers juggle static rulebook PDFs, live registration dashboards, and manual capacity checks. Traditional CRUD dashboards show tables — not answers or warnings.
2. **Environment Transparency (30s):** Show the public i.FEST landing page, then open `/chat` for the assistant workspace. Explain that demo mode uses synthetic fixtures rather than live Neon/Qdrant data.
3. **Policy RAG with Citations (1 min):** Ask *"What are the registration rules for SYNAPSE?"* Show the answer, expandable citation card, document name, and page reference.
4. **Live SQL Intelligence (1 min):** Ask *"Compare registrations across all events."* Show the assistant's read-only aggregate response. Do not describe the data as live Neon metrics in demo mode.
5. **Combined Query (1 min):** Ask *"How many people have registered for SYNAPSE, and what are its registration rules?"* Highlight separate SQL and document source attribution.
6. **Demo Capacity Alerts (1 min):** In explicit demo mode, ask *"Are any events approaching capacity?"* in `/chat` to show synthetic demo fixtures. The `/alerts` route currently redirects to `/`; alert lifecycle actions are available only through the backend API, not the current frontend.
7. **Abstention & Safety (30s):** Ask an out-of-scope question (*"What is the weather tomorrow?"*) and explain why SAARTHI refuses to fabricate policies or run unrestricted LLM-generated SQL.
