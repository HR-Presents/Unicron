<div align="center">

# UNICRON

**Your intelligence. Your knowledge. Your control.**

A private-first hybrid AI workspace for document intelligence, research, data analysis and conversational voice.

![Status](https://img.shields.io/badge/Status-Pre--release-555555) ![Runtime](https://img.shields.io/badge/Runtime-Local%20%2B%20Cloud-222222)

Developed by [HR-Presents](https://github.com/HR-Presents).

</div>

## One workspace, multiple intelligence workflows

UNICRON combines local AI with private knowledge retrieval and optional external intelligence. Work with your documents, inspect evidence, analyze datasets and interact through text or voice without automatically sending your private library to a cloud model.

| Capability | Customer benefit |
|---|---|
| Local intelligence | Ask questions using a locally hosted model. |
| Private knowledge | Search supported documents and inspect cited evidence. |
| Document intelligence | Summarize and compare selected documents. |
| Data intelligence | Obtain programmatically calculated statistics. |
| Cloud intelligence | Access Gemini with explicit authorization. |
| Web and deep research | Discover public sources and inspect retrieved evidence. |
| Voice | Use local transcription and speech synthesis. |
| Persistent workspace | Return to stored conversations. |

## Designed for practical knowledge work

- Review technical manuals and internal reports using private retrieval.
- Explore CSV, XLSX and JSON datasets with deterministic statistics.
- Investigate public information using standard or multi-query research.
- Work through technical questions using local or explicitly authorized cloud intelligence.

## Privacy and control

Local knowledge workflows are separated from external processing. External requests require consent; the current question and, where applicable, retrieved public evidence may be sent to external services. Do not include confidential information in external queries unless authorized. Local processing is not a guarantee of anonymity or complete security.

## Architecture

```mermaid
flowchart LR
 U[Workspace] --> G[Application gateway] --> R[Intelligence router]
 R --> L[Local inference]
 R --> K[Private retrieval]
 R --> A[Deterministic analytics]
 R --> C{External consent}
 C -->|Authorized| E[Cloud and research]
 L --> O[Response]
 K --> O
 A --> O
 E --> O
```

## Availability and requirements

UNICRON is in pre-release development. The reference environment is Windows 11 with WSL 2 Ubuntu, 32 GB RAM and an NVIDIA RTX 5070 Laptop GPU with 8 GB VRAM. This is a tested configuration, not a minimum specification. A clean-machine installer has not yet been validated. Commercial availability, pricing and support terms have not been finalized.

## Validation

The local upgrade tested on December 19, 2026 passed 16/16 core smoke checks and 17/19 extended checks. Web and deep research returned evidence-only fallbacks rather than accepted synthesized answers. These are local development results, not a certification or confirmation of the remote repository version.

## Documentation

- [Detailed technical overview](docs/TECHNICAL_OVERVIEW.md) — architecture, intelligence engines and engineering details.

- [Quick start](docs/QUICKSTART.md) · [Installation](docs/INSTALLATION.md) · [User guide](docs/USER_GUIDE.md)
- [Architecture](docs/ARCHITECTURE.md) · [API reference](docs/API_REFERENCE.md) · [Configuration](docs/CONFIGURATION.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md) · [Validation](docs/BENCHMARKS.md) · [Limitations](docs/KNOWN_LIMITATIONS.md)
- [Privacy](PRIVACY.md) · [Security](SECURITY.md) · [Support](SUPPORT.md)

## Commercial rights

Commercial terms and third-party redistribution rights are pending review. No new license is granted by this README. Refer to the applicable repository license and executed customer agreement, if any.
