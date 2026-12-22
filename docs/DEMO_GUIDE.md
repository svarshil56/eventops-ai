# i.FEST SAARTHI Demo Guide

Run the app locally in explicit demo mode **without** Neon, Qdrant, Gemini, or Hugging Face credentials. Demo answers, event metrics, and alerts are synthetic fixtures; do not present them as live data.

## Quick Start

### Windows PowerShell
```powershell
./scripts/start_demo.ps1
```

### macOS / Linux
```bash
chmod +x scripts/start_demo.sh
./scripts/start_demo.sh
```

Open:
- Public landing page: `http://localhost:3000`
- Assistant: `http://localhost:3000/chat`
- Backend API: `http://localhost:8000/docs`

The current middleware redirects `/alerts`, `/knowledge`, `/intelligence`, and `/status` to the landing page. Demo alert queries can be tested through the assistant; alert lifecycle endpoints are available through the backend API docs, not a current frontend dashboard.

## Example Questions to Try
1. *"What are the registration rules for SYNAPSE?"* (`DOCUMENT_QUERY` with citations)
2. *"Compare registrations across all events."* (`DATABASE_QUERY` with aggregate table)
3. *"How many people have registered for SYNAPSE, and what are its registration rules?"* (`COMBINED_QUERY`)
4. *"Are any events approaching capacity?"* (`ALERT_QUERY` showing synthetic demo fixtures: SYNAPSE 87% and CODEFEST 85%)
5. *"What is the weather tomorrow?"* (`UNSUPPORTED_QUERY`)

## Resetting Demo State
```bash
cd backend
python -m app.demo.reset
```
Deletes only `data/demo/.state/` and restores the initial predictable demo fixtures. Never touches production credentials or databases.

## Shutting Down
Press `Ctrl+C` in both the backend and frontend terminal windows.
