# API reference — provisional

The audited backend exposes a FastAPI API at `http://127.0.0.1:42517`. Direct calls require `Authorization: Bearer <local key>`. Never expose the key in browser code, logs or public examples. The current release's OpenAPI schema is authoritative; the table below is based on the pre-upgrade source audit and requires release reconciliation.

| Method | Path | Purpose |
|---|---|---|
| GET | /api/rag/status | Service status |
| GET | /api/rag/intelligence/status | Intelligence availability |
| POST | /api/rag/upload | Multipart document upload |
| GET | /api/rag/documents | List documents |
| DELETE | /api/rag/documents/{digest} | Delete document |
| POST | /api/rag/search | Evidence retrieval |
| POST | /api/rag/ask | Answer request |
| POST | /api/rag/ask/stream | NDJSON response stream |
| GET, POST | /api/rag/conversations | List or create conversations |
| GET, DELETE | /api/rag/conversations/{identifier} | Read or delete conversation |
| POST | /api/rag/voice/speak | Synthesize text |
| POST | /api/rag/voice/transcribe | Transcribe uploaded audio |

Example local request body: `{"question":"Explain retrieval-augmented generation","mode":"local","external_consent":false}`. Optional fields include `conversation_id`, `document_ids` and `research_provider` (`local` or `gemini`). External modes require consent and reject private document selection. Handle 401 authentication, 403 consent, 422 validation and 503 service errors. Streaming clients must distinguish provisional deltas from final results and errors. Analytics routes and exact response schemas must be exported from the final runtime before API publication.
