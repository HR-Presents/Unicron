
<div align="center">

# U N I C R O N

### Private Intelligence. Autonomous Research. Evidence-Grounded Reasoning.

A unified hybrid AI intelligence workspace engineered for private knowledge retrieval, autonomous research, document intelligence, deterministic analytics, and conversational voice.

[![Organization](https://img.shields.io/badge/Organization-HR--Presents-111111?style=for-the-badge)](https://github.com/HR-Presents)
![Architecture](https://img.shields.io/badge/Architecture-Hybrid_AI-111111?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Active_Development-111111?style=for-the-badge)

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?style=flat-square&logo=react&logoColor=61DAFB)
![vLLM](https://img.shields.io/badge/vLLM-Inference-111111?style=flat-square)
![Qdrant](https://img.shields.io/badge/Qdrant-Vector_Search-DC244C?style=flat-square)
![NVIDIA](https://img.shields.io/badge/NVIDIA-GPU_Accelerated-76B900?style=flat-square&logo=nvidia&logoColor=white)

</div>

---

## Overview

**UNICRON** is a private-first hybrid artificial intelligence workspace designed to unify multiple intelligence capabilities within a single integrated system.

Rather than operating solely as a conversational interface to a language model, UNICRON combines local inference, retrieval-augmented generation, document understanding, external research, structured data analysis, persistent conversational context, and voice interaction.

Its architecture separates private knowledge processing from explicitly authorized external intelligence, enabling users to work with sensitive documents locally while selectively accessing cloud models and public information.

UNICRON is designed around five engineering principles:

- **Privacy by architecture:** Local processing for private knowledge workflows.
- **Evidence-grounded intelligence:** Retrieval, citations, and conservative response validation.
- **Hybrid inference:** Local and cloud intelligence within a unified workspace.
- **Deterministic computation:** Programmatic analysis for structured numerical data.
- **Transparent execution:** Explicit intelligence modes, provider information, evidence, and limitations.

---

## Core Capabilities

| Capability | Description |
| :--- | :--- |
| Local Intelligence | GPU-accelerated conversational inference using locally hosted language models. |
| Private Knowledge | Document ingestion, semantic retrieval, and evidence-grounded responses. |
| Document Intelligence | Document summarization, comparison, and structured evidence extraction. |
| Cloud Intelligence | Explicitly authorized access to Google Gemini models. |
| Web Research | Public information discovery, webpage extraction, ranking, and cited evidence. |
| Deep Research | Multi-query research planning and parallel information discovery. |
| Data Intelligence | Deterministic statistical analysis of structured datasets. |
| Voice Intelligence | Local speech recognition and speech synthesis. |
| Persistent Workspace | Conversation history, document management, and workspace recovery. |
| Intelligence Routing | Automatic task classification and explicit intelligence mode selection. |

---

## Intelligence Modes

UNICRON provides six primary intelligence modes through a unified interface.

| Mode | Execution | Purpose |
| :--- | :--- | :--- |
| **Auto** | Local routing | Select an appropriate intelligence workflow. |
| **Local** | Local inference | General conversation, explanations, and reasoning. |
| **Knowledge** | Private retrieval | Evidence-grounded answers from indexed documents. |
| **Cloud** | External inference | Authorized access to cloud language models. |
| **Research** | Public web | Discover and analyze relevant online information. |
| **Deep Research** | Multi-query web | Investigate complex topics through structured research planning. |

External intelligence modes require explicit user consent.

Private documents and conversation history are not automatically transmitted to external intelligence providers.

---

## System Architecture

```mermaid
flowchart TD
    U["User"] --> UI["UNICRON Intelligence Workspace"]

    UI --> G["Authenticated Application Gateway"]
    G --> API["FastAPI Intelligence Backend"]

    API --> R["Intelligent Request Router"]

    R --> L["Local Intelligence"]
    R --> K["Private Knowledge"]
    R --> A["Data Intelligence"]
    R --> E["External Intelligence Gateway"]

    L --> V["vLLM Inference Engine"]
    V --> Q["Qwen Language Model"]

    K --> H["Hybrid Retrieval Engine"]
    H --> B["BGE-M3 Embeddings"]
    H --> D["Qdrant Vector Database"]
    H --> X["Lexical Retrieval"]

    A --> P["Pandas and NumPy"]
    P --> S["Deterministic Statistics"]

    E --> C{"External Consent"}
    C -->|Authorized| CL["Gemini Intelligence"]
    C -->|Authorized| W["Web Research Engine"]
    C -->|Not Authorized| N["Request Rejected"]

    W --> DR["Deep Research Planner"]
    DR --> F["Web Evidence Collection"]

    Q --> EV["Response and Evidence Validation"]
    H --> EV
    S --> EV
    CL --> EV
    F --> EV

    EV --> O["Unified Intelligence Response"]
    O --> UI

    API <--> M["SQLite Conversation Storage"]
    UI <--> VO["Voice Intelligence"]
    VO --> STT["Faster Whisper"]
    VO --> TTS["Kokoro"]

    classDef primary fill:#161616,stroke:#888,color:#fff
    classDef engine fill:#263238,stroke:#607d8b,color:#fff
    classDef security fill:#203a30,stroke:#54866b,color:#fff

    class UI,API,R,O primary
    class L,K,A,V,H,W,DR,VO engine
    class G,C,EV security
```

UNICRON uses a modular architecture that separates presentation, intelligence orchestration, inference, knowledge retrieval, external research, computation, and persistence.

This separation allows individual intelligence components to evolve without requiring a complete redesign of the application.

---

## Private Knowledge Intelligence

UNICRON implements a local retrieval-augmented generation pipeline for interacting with private documents and structured knowledge.

The knowledge engine combines semantic embeddings, vector similarity, lexical retrieval, and evidence ranking to identify relevant information before generating a response.

### Supported Document Formats

| Category | Formats |
| :--- | :--- |
| Documents | PDF, DOCX |
| Structured Data | CSV, XLSX, JSON |
| Text | TXT, Markdown, LOG |

### Knowledge Processing Pipeline

```mermaid
flowchart LR
    A["Document Upload"] --> B["File Validation"]
    B --> C["Text Extraction"]
    C --> D["Document Chunking"]
    D --> E["BGE-M3 Embeddings"]
    E --> F["Qdrant Index"]

    Q["User Query"] --> G["Hybrid Retrieval"]
    F --> G

    G --> H["Evidence Ranking"]
    H --> I["Context Assembly"]
    I --> J["Local LLM"]
    J --> K["Evidence Validation"]
    K --> L["Cited Response"]

    classDef primary fill:#161616,stroke:#888,color:#fff
    class A,Q,L primary
```

### Knowledge Engine Features

- Persistent local document indexing.
- Semantic similarity search.
- Lexical retrieval and hybrid ranking.
- Document-scoped knowledge retrieval.
- Source citations and evidence excerpts.
- Whole-document analysis.
- Multi-document comparison.
- Document deduplication.
- Conservative handling of unsupported claims.
- Explicit insufficient-evidence responses.

The knowledge engine is designed to reduce unsupported generation by grounding responses in retrieved information rather than relying exclusively on model knowledge.

Evidence validation does not constitute a guarantee of factual correctness.

---

## Autonomous Research Intelligence

UNICRON includes an independent research pipeline capable of discovering public information, retrieving webpage content, ranking relevant evidence, and generating structured research responses.

The research engine supports both single-query investigation and multi-query deep research.

### Research Architecture

```mermaid
flowchart TD
    A["Research Question"] --> B["Consent Verification"]
    B --> C["Research Orchestrator"]

    C --> D{"Research Mode"}

    D -->|Standard| E["Search Query"]
    D -->|Deep| F["Research Planner"]

    F --> G["Subquery Generation"]
    G --> H["Parallel Discovery"]
    E --> H

    H --> I["Source Deduplication"]
    I --> J["Secure Webpage Retrieval"]
    J --> K["Content Extraction"]
    K --> L["Passage Segmentation"]
    L --> M["Semantic Evidence Ranking"]

    M --> N["Intelligence Provider"]
    N --> O["Citation and Evidence Validation"]

    O --> P{"Validation Result"}
    P -->|Accepted| Q["Synthesized Research"]
    P -->|Insufficient Support| R["Evidence-Only Response"]

    classDef primary fill:#161616,stroke:#888,color:#fff
    classDef security fill:#203a30,stroke:#54866b,color:#fff

    class A,C,Q,R primary
    class B,J,O security
```

### Research Capabilities

- Automated research query planning.
- Multi-query information discovery.
- Parallel search execution.
- Search result deduplication.
- Webpage content extraction.
- Semantic passage ranking.
- Source-linked evidence.
- Local and Gemini synthesis providers.
- Provider fallback mechanisms.
- Conservative evidence-only fallback.

The research system prioritizes preserving retrieved evidence when a generated synthesis cannot satisfy its validation requirements.

---

## Deterministic Data Intelligence

UNICRON separates numerical computation from language model generation.

Structured datasets are analyzed using programmatic statistical operations rather than relying on a language model to calculate values directly.

### Supported Analysis

| Category | Operations |
| :--- | :--- |
| Dataset Profiling | Dimensions, column types, completeness |
| Descriptive Statistics | Mean, median, minimum, maximum, standard deviation |
| Aggregation | Numerical totals and statistical summaries |
| Data Quality | Missing values and duplicate detection |
| Distribution Analysis | Quantiles and interquartile ranges |
| Anomaly Exploration | Statistical outlier identification |
| Relationships | Numerical correlation analysis |

Language models can provide explanatory commentary around computed results, while the underlying statistics are generated through deterministic operations.

This architecture reduces the risk of fabricated calculations and unsupported numerical conclusions.

---

## Local Inference Architecture

UNICRON integrates a locally hosted language model through the vLLM inference engine.

| Component | Implementation |
| :--- | :--- |
| Language Model | Qwen3-1.7B |
| Inference Engine | vLLM |
| Model Interface | OpenAI-compatible local API |
| Embedding Model | BAAI/bge-m3 |
| Vector Storage | Qdrant |
| Acceleration | NVIDIA CUDA |
| Conversation Storage | SQLite |

### Local Processing

Local intelligence enables:

- General conversational interaction.
- Technical explanations.
- Document-grounded question answering.
- Research query planning.
- Private knowledge processing.
- Context-aware conversation.

The local model provides an efficient inference configuration for consumer-grade GPU hardware.

Its reasoning capabilities remain dependent on model size, context availability, and task complexity.

---

## Hybrid Intelligence

UNICRON supports local and external intelligence providers through a controlled orchestration layer.

| Property | Local Intelligence | Cloud Intelligence |
| :--- | :--- | :--- |
| Execution | User-controlled machine | External provider |
| Private document processing | Supported | Not automatically transmitted |
| Internet requirement | Not required for local workflows after setup | Required |
| External API credentials | Not required | Required |
| External consent | Not required | Required |
| Model capability | Hardware-dependent | Provider-dependent |

Google Gemini integration extends the workspace with external model capabilities when explicitly authorized.

The system preserves local processing as a separate intelligence path rather than requiring every request to pass through a cloud provider.

---

## Voice Intelligence

UNICRON integrates local speech recognition and speech synthesis into the intelligence workspace.

```mermaid
flowchart LR
    A["Microphone"] --> B["Faster Whisper"]
    B --> C["Transcribed Request"]
    C --> D["Intelligence Router"]
    D --> E["Generated Response"]
    E --> F["Kokoro Speech Synthesis"]
    F --> G["Audio Playback"]
```

### Voice Features

- Microphone-based input.
- Local speech-to-text transcription.
- Conversational voice interaction.
- Text-to-speech response playback.
- Text and voice interaction within the same workspace.

The voice subsystem enables hands-free interaction without requiring cloud speech processing for the supported local workflow.

---

## Persistent Intelligence Workspace

The UNICRON workspace integrates intelligence execution and knowledge management into a unified application interface.

### Workspace Features

- Persistent conversation history.
- Streaming intelligence responses.
- Document upload and management.
- Document-scoped conversations.
- Intelligence mode selection.
- External provider selection.
- Research evidence inspection.
- Dataset analytics.
- Voice interaction.
- Light and dark appearance modes.
- Response cancellation.
- Conversation recovery.

The frontend is implemented using React and communicates with the intelligence backend through an authenticated application gateway.

---

## Security and Privacy

UNICRON incorporates security controls at multiple layers of the intelligence pipeline.

| Security Layer | Implementation |
| :--- | :--- |
| Network Boundary | Loopback-bound local services |
| API Authentication | Bearer-token authorization |
| Application Gateway | Origin validation and controlled API access |
| External Processing | Explicit user consent |
| Knowledge Isolation | Private document processing separated from external intelligence |
| Web Retrieval | URL validation, IP restrictions, and controlled redirects |
| Document Ingestion | File size, format, and archive validation |
| Evidence Security | Prompt-injection screening and evidence handling |
| Response Rendering | Restricted Markdown and external link handling |
| Credential Storage | Local configuration with restricted permissions |

### Privacy Model

Private documents are processed within the local knowledge pipeline.

External intelligence is explicitly authorized and does not automatically receive private document collections or historical conversation context.

Security controls reduce exposure to common application and retrieval risks but do not represent an independent security certification or guarantee protection against every adversarial input.

---

## Technology Stack

### Artificial Intelligence

| Technology | Responsibility |
| :--- | :--- |
| Qwen | Local language model |
| vLLM | High-performance inference serving |
| Google Gemini | External language model intelligence |
| BGE-M3 | Semantic embeddings |
| Sentence Transformers | Embedding generation and semantic ranking |

### Knowledge and Research

| Technology | Responsibility |
| :--- | :--- |
| Qdrant | Vector indexing and retrieval |
| BM25 | Lexical retrieval |
| Reciprocal Rank Fusion | Hybrid retrieval ranking |
| DDGS | Web information discovery |
| Trafilatura | Webpage content extraction |
| HTTPX | HTTP communication |

### Data and Persistence

| Technology | Responsibility |
| :--- | :--- |
| Pandas | Structured dataset processing |
| NumPy | Numerical computation |
| SQLite | Persistent conversation storage |

### Voice

| Technology | Responsibility |
| :--- | :--- |
| Faster Whisper | Speech recognition |
| Kokoro | Speech synthesis |
| SoundFile | Audio processing |

### Application Infrastructure

| Technology | Responsibility |
| :--- | :--- |
| Python | Intelligence backend |
| FastAPI | Application API |
| Uvicorn | ASGI serving |
| React | Workspace frontend |
| Vite | Frontend development and compilation |
| Motion | Interface animations |
| Lucide | Interface iconography |
| NVIDIA CUDA | GPU acceleration |
| Bash | Runtime orchestration |
| WSL 2 / Ubuntu | Development and execution environment |

---

## Runtime Architecture

UNICRON uses a coordinated launcher to manage its local intelligence services.

| Service | Default Endpoint |
| :--- | :--- |
| Local Model Inference | `127.0.0.1:42516` |
| Intelligence Backend | `127.0.0.1:42517` |
| Application Workspace | `127.0.0.1:5176` |

The runtime architecture incorporates service readiness checks, process management, centralized logging, and coordinated startup and shutdown.

---

## Getting Started

### Environment Requirements

The current development and validation environment uses:

- Windows 11 with WSL 2 and Ubuntu.
- Python runtime environments.
- Node.js and npm.
- NVIDIA GPU with CUDA support.
- Locally available language and embedding models.
- Optional Gemini API credentials for external intelligence.

The following commands assume that the required dependencies, model assets, configuration, and runtime environments have already been provisioned.

### Clone the Repository

```bash
git clone https://github.com/HR-Presents/Unicron.git
cd Unicron
```

### Start UNICRON

```bash
./unicron start
```

### Check Service Status

```bash
./unicron status
```

### Open the Workspace

```bash
./unicron open
```

Alternatively, open:

```text
http://127.0.0.1:5176/commercial.html
```

### Restart Services

```bash
./unicron restart
```

### Stop Services

```bash
./unicron stop
```

A fully automated clean-machine installation procedure remains under development.

---

## Reference Hardware

UNICRON has been developed and validated on a consumer-grade accelerated computing environment.

| Component | Configuration |
| :--- | :--- |
| Processor | AMD Ryzen AI 9 HX 370 |
| Graphics | NVIDIA GeForce RTX 5070 Laptop GPU |
| GPU Memory | 8 GB |
| System Memory | 32 GB |
| Operating System | Windows 11 Pro |
| Linux Environment | WSL 2 / Ubuntu |

This configuration represents the reference development environment rather than a formally established minimum hardware specification.

---

## Engineering Validation

### Latest Local Upgrade Validation

**Validation date:** December 19, 2026

| Test Category | Result |
| :--- | :--- |
| Local and Core Intelligence Smoke Tests | 16 / 16 |
| Extended Live Integration Smoke Tests | 17 / 19 |
| Local Smoke-Test Pass Rate | 100% |
| Extended Smoke-Test Pass Rate | 89.5% |

### Verified Workflows

| Workflow | Status |
| :--- | :--- |
| Production Workspace | PASS |
| RAG Service Availability | PASS |
| Application Origin Protection | PASS |
| Persistent Conversation Listing | PASS |
| Automatic Local Conversation | PASS |
| External Consent Enforcement | PASS |
| Document Ingestion | PASS |
| Scoped Cited Retrieval | PASS |
| Scoped Streaming and Deterministic Budget Retrieval | PASS |
| Whole-Document Routing | PASS |
| Dataset Ingestion | PASS |
| Deterministic Analytics | PASS |
| Speech Synthesis | PASS |
| Speech Transcription | PASS |
| Gemini Live Generation | PASS |
| Web Research Synthesis | Evidence-Only Fallback |
| Deep Research Synthesis | Evidence-Only Fallback |

Temporary validation fixtures were successfully removed following the test runs.

These results describe the locally upgraded development version. They should not be interpreted as independent production certification, comprehensive factual accuracy measurements, or confirmation that every upgrade is present in the current remote repository.

---

## Current Limitations

UNICRON is under active engineering development.

The following areas remain subject to continued improvement:

- Semantic verification of generated claims.
- Research synthesis acceptance and evidence coverage.
- Local language model reasoning limitations.
- Large-scale document processing.
- Comprehensive adversarial security testing.
- Clean-machine installation and distribution.
- Browser-level accessibility and acceptance testing.
- Formal performance and resource utilization benchmarks.

The system intentionally exposes limitations rather than presenting unverified intelligence as established fact.

---

## Development Roadmap

- [x] Local GPU-accelerated language model inference.
- [x] Persistent private knowledge indexing.
- [x] Hybrid semantic and lexical retrieval.
- [x] Document-grounded intelligence.
- [x] Whole-document processing.
- [x] Deterministic dataset analytics.
- [x] Persistent conversation storage.
- [x] Local speech recognition.
- [x] Local speech synthesis.
- [x] Gemini intelligence integration.
- [x] Web research pipeline.
- [x] Multi-query deep research pipeline.
- [x] Explicit external processing consent.
- [x] Authenticated application gateway.
- [x] Coordinated service orchestration.
- [ ] Improved semantic claim verification.
- [ ] Research synthesis reliability improvements.
- [ ] Comprehensive browser acceptance testing.
- [ ] Automated cross-environment installation.
- [ ] Independent security assessment.
- [ ] Stable production release.

Completed milestones reflect the current local development implementation. Repository synchronization and release publication may follow a separate schedule.

---

## Engineering Philosophy

UNICRON is built around the principle that artificial intelligence should be more than a text-generation interface.

An intelligence system should be capable of retrieving relevant knowledge, performing deterministic computation, preserving context, investigating external information, communicating uncertainty, and maintaining clear boundaries around private data.

By combining specialized intelligence components within a unified architecture, UNICRON explores a more controlled, transparent, and practical approach to AI-assisted knowledge work.

---

## Development

UNICRON is developed by **HR-Presents**, with a focus on applied artificial intelligence, intelligent systems engineering, automation, and practical software architecture.

**Repository:**  
https://github.com/HR-Presents/Unicron

**Organization:**  
https://github.com/HR-Presents

---

<div align="center">

## U N I C R O N

**Intelligence, engineered as a system.**

Developed by [HR-Presents](https://github.com/HR-Presents)

</div>
