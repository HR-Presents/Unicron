# UNICRON — Installation Guide

## Release status

Engineering release candidate.
Validated on the original development workstation.
Fresh-machine installation is not yet certified.

## Target environment

- Windows 11 with WSL2
- Ubuntu 26.04 x86_64
- NVIDIA CUDA-compatible GPU
- At least 8 GB GPU memory
- At least 16 GB system memory available to Linux
- At least 60 GB free storage
- Python 3.12 and Python 3.14
- Node.js, npm and uv
- FFmpeg and eSpeak NG

These are target requirements, not certified minimums.

## Installation

Extract the source archive and enter the UNICRON directory.

Run the hardware and software preflight:

    ./install.sh --check

Provision dependencies and pinned models:

    ./install.sh --install

Verify the installation:

    ./install.sh --verify

Start the application:

    ./unicron start
    ./unicron open

## Workspace

http://127.0.0.1:5176/commercial.html

## Runtime management

    ./unicron status
    ./unicron restart
    ./unicron stop
    ./unicron logs

## Privacy

Local inference, document retrieval, conversation
storage and speech processing run locally.

External intelligence requires explicit consent.

Keep credentials and private runtime data outside
the source distribution.

## Known release limitations

- Fresh-machine installation remains unverified.
- Exact dependency resolution requires validation.
- Installation requires external package and model downloads.
- Third-party licensing review remains outstanding.
- This archive is not a standalone offline installer.
- Commercial redistribution is not yet cleared.
