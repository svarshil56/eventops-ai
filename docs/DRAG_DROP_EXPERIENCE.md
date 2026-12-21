# Drag-and-Drop Experience

The upload UI remains in source but is not reachable in the current frontend because `/knowledge` redirects to `/`. The backend upload API is a separate authenticated capability.

- Implemented in `frontend/src/components/knowledge/DropZone.tsx`.
- Accepts files dragged directly from Desktop, File Explorer, or Finder (works in compact windows; keyboard accessible with `Enter`/`Space`).
- Validates file extensions (`.pdf`, `.txt`, `.md`), non-empty size, and `25 MB` max before queueing.
- Gives immediate border/surface drag highlight and queues directly into `UploadManagerContext` with zero blocking dialogs.
