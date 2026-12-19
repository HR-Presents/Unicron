# Architecture

The local development architecture separates the React workspace, application gateway, FastAPI orchestration, local vLLM inference, retrieval, analytics, external research and SQLite persistence.

```mermaid
flowchart TD
 Q[Question] --> R[Router]
 R --> L[Qwen via vLLM]
 R --> K[BGE-M3 and Qdrant retrieval]
 R --> A[Pandas and NumPy]
 R --> C{Consent}
 C -->|Authorized| W[Search and Gemini]
 K --> V[Evidence checks]
 W --> V
 V --> O[Answer or evidence fallback]
 L --> O
 A --> O
```

Knowledge: validate upload, extract text, chunk, embed, index, retrieve and rank evidence, assemble context, generate and validate. Hybrid retrieval combines semantic and lexical ranking. Research: plan queries, discover sources, deduplicate URLs, fetch and extract passages, rank evidence, synthesize or return evidence-only output. Voice: Faster Whisper transcription and Kokoro synthesis. Persistence: local document storage, vector index and SQLite conversation records.

Validation is conservative and not equivalent to semantic entailment. The audited source predates the latest local upgrade; confirm exact implementation against the release commit before publishing developer guarantees.
