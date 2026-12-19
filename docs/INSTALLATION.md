# Installation and deployment

**Pre-release procedure — existing provisioned environments only.**

Reference environment: Windows 11 Pro, WSL 2 Ubuntu, Ryzen AI 9 HX 370, 32 GB RAM, RTX 5070 Laptop GPU (8 GB). Required components include Python environments for the backend and vLLM, Node/npm, CUDA-compatible drivers, cached Qwen3-1.7B and BGE-M3 assets, local speech assets and application configuration. Gemini credentials are optional for local workflows.

Before distribution, HR-Presents must publish a versioned release with dependency locks, model asset instructions, checksums, supported OS/driver versions, storage requirements and a tested installer. Cloning the repository alone does not provision these components.

For existing installations, back up the project, local data and configuration securely before applying a release. Run `./unicron status`, stop services with `./unicron stop`, apply only the approved release procedure, then `./unicron start` and `./unicron open`. Verify local conversation, document retrieval and analytics before restoring normal use. Keep backups until acceptance passes. Do not overwrite a customer database with development fixtures.

Keep services loopback-bound; internet-facing and multi-user deployment are not supported by this procedure. A clean-machine install, upgrade and rollback must be demonstrated before general commercial distribution.
