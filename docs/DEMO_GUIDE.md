# Demo Guide (EventOps AI)

Run the entire EventOps AI MVP locally **without** Neon, Pinecone, or Hugging Face credentials.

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
- Frontend: `http://localhost:3000` (amber `DEMO ENVIRONMENT` banner visible)
- Chat Explorer: `http://localhost:3000/chat`
- Alerts Dashboard: `http://localhost:3000/alerts`
- Backend API: `http://localhost:8000/docs`

## Example Questions to Try
1. *"What are the registration rules for SYNAPSE?"* (`DOCUMENT_QUERY` with citations)
2. *"Compare registrations across all events."* (`DATABASE_QUERY` with aggregate table)
3. *"How many people have registered for SYNAPSE, and what are its registration rules?"* (`COMBINED_QUERY`)
4. *"Are any events approaching capacity?"* (`ALERT_QUERY` showing SYNAPSE 87% & CODEFEST 85%)
5. *"What is the weather tomorrow?"* (`UNSUPPORTED_QUERY`)

## Resetting Demo State
```bash
cd backend
python -m app.demo.reset
```
Deletes only `data/demo/.state/` and restores the initial predictable demo fixtures. Never touches production credentials or databases.

## Shutting Down
Press `Ctrl+C` in both the backend and frontend terminal windows.
