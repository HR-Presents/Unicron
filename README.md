<div align="center">

# U N I C R O N

### Your intelligence. Your knowledge. Your control.

**A private-first hybrid AI workspace for knowledge, research and analysis.**

Local inference · Private documents · Deterministic analytics · External research · Voice

![Status](https://img.shields.io/badge/Release-Preview-333333?style=flat-square)
![Python](https://img.shields.io/badge/Python-Backend-222222?style=flat-square&logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-Workspace-222222?style=flat-square&logo=react&logoColor=white)
![vLLM](https://img.shields.io/badge/vLLM-Inference-222222?style=flat-square)
![Qdrant](https://img.shields.io/badge/Qdrant-Retrieval-222222?style=flat-square)

[Capabilities](#capabilities) · [Architecture](#system-architecture) · [Validation](#engineering-validation) · [Documentation](#documentation)

Developed by [HR-Presents](https://github.com/HR-Presents)

</div>

---

> **Release preview:** This README describes the commercial development build tested locally on December 19, 2026. The corresponding application source has not yet been synchronized with this documentation branch. It is not an installation-ready commercial release.

## Intelligence without a single execution boundary

UNICRON brings local language models, private knowledge retrieval, programmatic data analysis and optional external intelligence into one persistent workspace. It is designed for technical professionals and knowledge workers who need to examine evidence, work with documents and control when external processing is used.

Instead of sending every task to a single language model, UNICRON separates retrieval, computation, generation and external research into distinct workflows. Users can inspect source passages, distinguish calculated statistics from generated commentary and authorize external requests individually.

| Design principle | Practical benefit |
|---|---|
| Local-first execution | Use provisioned local intelligence without a cloud generation request. |
| Evidence visibility | Inspect retrieved document passages and public web sources. |
| Deterministic computation | Calculate supported dataset statistics programmatically. |
| Explicit external consent | Decide when a question may leave the local environment. |
| Persistent workspace | Return to stored conversations and continue knowledge work. |

## Intelligence modes

| Mode | Purpose | Processing boundary |
|---|---|---|
| **Auto** | Route requests to appropriate local workflows | Local by default |
| **Local** | General conversation, explanations and reasoning | Local inference |
| **Knowledge** | Retrieve and analyze selected private documents | Local retrieval and inference |
| **Cloud** | General Gemini-assisted generation | Explicit external consent |
| **Research** | Discover public sources and retrieve evidence | External discovery; local or cloud synthesis |
| **Deep Research** | Plan multiple searches and aggregate evidence | External discovery; local or cloud synthesis |

External requests do not automatically include private document selections or conversation history. The current question and applicable public evidence may be transmitted externally. Users must avoid including confidential material in external queries unless authorized.

## Capabilities

### 01 — Private knowledge intelligence

Build a searchable local library from supported documents. UNICRON extracts text, creates embeddings, retrieves relevant passages and uses selected evidence to construct answers with citations.

- Supported formats: PDF, DOCX, TXT, Markdown, LOG, CSV, XLSX and JSON.
- Semantic retrieval with BGE-M3 embeddings and Qdrant vector storage.
- Hybrid retrieval and evidence ranking.
- Document-scoped questions and source passage inspection.
- Persistent document indexing and duplicate detection.

```mermaid
flowchart LR
    A[Documents] --> B[Extraction and chunking]
    B --> C[BGE-M3 embeddings]
    C --> D[(Qdrant)]
    E[Question] --> F[Hybrid retrieval]
    D --> F
    F --> G[Selected evidence]
    G --> H[Local generation]
    H --> I[Validation and citations]
```

### 02 — Document intelligence

Review reports, summarize selected material and compare documents using retrieved evidence. Document synthesis is bounded by processing limits; it is not a guarantee that every page or claim has been examined. Scanned PDFs may require external OCR preparation.

### 03 — Deterministic data intelligence

Analyze structured CSV, XLSX and JSON datasets through programmatic computation rather than relying on a language model to invent numerical results.

| Analysis | Example |
|---|---|
| Dataset profiling | Rows, columns and inferred types |
| Data quality | Missing values and duplicate records |
| Descriptive statistics | Counts, totals and distributions where supported |
| Numerical relationships | Supported correlation calculations |
| Interpretation | Generated commentary separated from calculated results |

Confirm units, data types and assumptions before using results in decisions. Unsupported or malformed datasets may require preprocessing.

### 04 — Web and deep research

Research workflows discover public sources, retrieve accessible webpages, rank passages and attempt evidence-grounded synthesis. Deep Research adds multi-query planning and parallel discovery within configured limits.

```mermaid
flowchart TD
    A[Research question] --> B{External consent}
    B -->|Denied| X[Request rejected]
    B -->|Granted| C[Query planning]
    C --> D[Search discovery]
    D --> E[URL deduplication]
    E --> F[Page retrieval and extraction]
    F --> G[Passage ranking]
    G --> H[Local or Gemini synthesis]
    H --> I{Validation}
    I -->|Accepted| J[Cited response]
    I -->|Not accepted| K[Evidence-only fallback]
```

**Current release limitation:** The latest extended smoke test retrieved evidence but did not produce accepted synthesized answers for Research and Deep Research. Evidence-only results are explicitly distinguished from accepted synthesis. Search coverage, source accessibility and provider availability are limited; this is not unlimited internet research.

### 05 — Local and hybrid inference

The reference implementation uses Qwen3-1.7B served through vLLM, with optional Gemini generation for explicitly authorized external workflows. Local inference reduces reliance on external generation services but remains constrained by model quality, context capacity and available hardware.

### 06 — Voice and persistent conversations

Interact through text or recorded speech, inspect transcriptions and play synthesized responses. The local speech pipeline uses faster-whisper and Kokoro. Conversations are stored locally for later recovery.

```mermaid
flowchart LR
    A[Microphone] --> B[Speech transcription]
    B --> C[Intelligence router]
    C --> D[Text response]
    D --> E[Speech synthesis]
    E --> F[Audio playback]
    D --> G[(Conversation history)]
```

Browser microphone permissions and local speech assets are required. Full browser acceptance remains pending.

## System architecture

```mermaid
flowchart TB
    UI[React workspace] --> GW[Local application gateway]
    GW --> API[FastAPI backend]
    API --> R[Intelligence router]
    API --> DB[(SQLite conversations)]
    R --> L[vLLM / Qwen3]
    R --> K[Knowledge retrieval]
    R --> A[Pandas / NumPy analytics]
    R --> C{External consent}
    K --> Q[(Qdrant)]
    K --> E[BGE-M3 embeddings]
    C -->|Authorized| W[Web discovery and extraction]
    C -->|Authorized| M[Gemini generation]
    C -->|Denied| X[Reject external request]
    L --> O[Response delivery]
    K --> O
    A --> O
    W --> V[Research validation]
    M --> O
    V --> O
    API --> S[Speech services]
    S --> O
```

*Logical architecture of the local commercial development build. Components are grouped by responsibility; this is not a multi-tenant deployment diagram.*

## Technology stack

| Layer | Technology |
|---|---|
| Local inference | vLLM, Qwen3-1.7B |
| Optional external generation | Google Gemini |
| Embeddings | BAAI BGE-M3, Sentence Transformers |
| Retrieval | Qdrant, dense retrieval, lexical ranking |
| Research | DDGS, HTTP retrieval, trafilatura |
| Data processing | Pandas, NumPy |
| Speech | faster-whisper, Kokoro |
| Backend | Python, FastAPI, Uvicorn |
| Persistence | SQLite, local document and vector storage |
| Workspace | React, Vite, Motion, Lucide |
| Reference runtime | Ubuntu on WSL 2, NVIDIA GPU |

Third-party components and model assets retain their respective licenses. Inclusion in this table does not establish commercial redistribution rights.

## Privacy and security

The commercial development build includes loopback-bound services, authenticated backend access, an application gateway with origin checks, explicit external consent, document validation and restricted web retrieval. These controls reduce specific risks but do not constitute a security certification.

- Private retrieval is separated from external intelligence requests.
- External modes reject private document selections.
- Web retrieval applies URL, network destination and response-size restrictions.
- Retrieved text is treated as untrusted input; evidence safeguards are not comprehensive prompt-injection protection.
- Deleting documents may not remove excerpts already stored in conversations.

Do not expose the local services directly to the internet. Multi-user isolation, independent penetration testing and a complete data-deletion review remain outstanding.

See [Security](SECURITY.md) and [Privacy disclosure draft](PRIVACY.md).

## Reference environment

| Component | Tested configuration |
|---|---|
| Operating system | Windows 11 Pro with WSL 2 Ubuntu |
| Processor | AMD Ryzen AI 9 HX 370 |
| Memory | 32 GB RAM |
| GPU | NVIDIA GeForce RTX 5070 Laptop GPU |
| GPU memory | 8 GB VRAM |
| Local model | Qwen3-1.7B |

This is a reference development configuration, not a minimum hardware specification. Clean-machine installation, storage requirements and compatibility across other hardware have not yet been validated.

## Getting started

The documentation branch does not provide a complete commercial installer. Cloning the repository alone will not provision the upgraded runtime, models or dependencies.

For an **existing, correctly provisioned commercial development installation**, the launcher supports:

```bash
./unicron start
./unicron status
./unicron open
./unicron restart
./unicron stop
```

The local workspace was served at `http://127.0.0.1:5176/commercial.html` in the tested environment. These commands are not guaranteed to work against the older remote application source.

See [Installation](docs/INSTALLATION.md), [Quick start](docs/QUICKSTART.md) and [Configuration](docs/CONFIGURATION.md).

## Engineering validation

**Local commercial upgrade — December 19, 2026**

| Test scope | Result |
|---|---:|
| Core live smoke checks | 16/16 passed |
| Extended live checks, including external intelligence | 17/19 passed |
| Gemini live generation | Passed |
| Research synthesized answer | Not accepted; evidence-only fallback |
| Deep Research synthesized answer | Not accepted; evidence-only fallback |

Core checks covered workspace availability, service status, origin protection, conversations, local routing, external consent, temporary document ingestion, cited retrieval, streaming, whole-document routing, dataset ingestion, deterministic analytics, speech synthesis, transcription and fixture cleanup.

These are smoke-test results from the local development environment, not independent certification, a performance benchmark across hardware or evidence that the remote branch contains the tested source.

## Release readiness

The next release gates are source synchronization, research synthesis improvement, full browser acceptance, clean installation and rollback testing, security review and commercial licensing approval. Product screenshots and a demonstration video will be added from the actual release workspace after visual acceptance.

## Documentation

| Resource | Description |
|---|---|
| [Quick start](docs/QUICKSTART.md) | First steps in a provisioned environment |
| [Installation](docs/INSTALLATION.md) | Deployment requirements and boundaries |
| [User guide](docs/USER_GUIDE.md) | Intelligence workflows and safe use |
| [Architecture](docs/ARCHITECTURE.md) | System components and data flow |
| [Technical overview](docs/TECHNICAL_OVERVIEW.md) | Preserved detailed engineering overview |
| [API reference](docs/API_REFERENCE.md) | Provisional interface contract |
| [Configuration](docs/CONFIGURATION.md) | Runtime settings |
| [Troubleshooting](docs/TROUBLESHOOTING.md) | Operational guidance |
| [Validation](docs/BENCHMARKS.md) | Development test record |
| [Known limitations](docs/KNOWN_LIMITATIONS.md) | Current constraints |
| [Roadmap](docs/ROADMAP.md) | Release priorities |
| [Changelog](CHANGELOG.md) | Development changes |
| [Support](SUPPORT.md) | Draft support policy |
| [Third-party notices](THIRD_PARTY_NOTICES.md) | Preliminary licensing audit worksheet |

## Commercial availability

UNICRON is in pre-release development. Pricing, distribution, customer support terms and commercial licensing have not been finalized. No new license or redistribution permission is granted by this README. Applicable third-party licenses and any executed customer agreement govern their respective rights.

---

<div align="center">

**U N I C R O N**

Your intelligence. Your knowledge. Your control.

[HR-Presents](https://github.com/HR-Presents) · [Repository](https://github.com/HR-Presents/Unicron)

</div>
