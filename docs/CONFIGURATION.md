# Configuration

Reference endpoints: inference 127.0.0.1:42516, backend 127.0.0.1:42517, workspace 127.0.0.1:5176. The reference model is Qwen3-1.7B served by vLLM, with BGE-M3 embeddings. Local keys have been stored under `~/.config/unicron/` (rag.key and gemini.key); keep directory permissions 700 and key permissions 600. Never commit keys or customer data. The local knowledge directory has been `data/universal_rag` under the project root.

Use `./unicron status` to inspect service readiness. Do not change ports, model names or storage locations independently without checking launcher and gateway compatibility. External provider credentials and quotas are managed separately from local inference. Exact configurable variables, defaults and supported model substitutions must be confirmed against the final release.
