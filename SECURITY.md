# Security Policy

## Reporting a Vulnerability

Please open a private security advisory via GitHub, or contact the repository owner.
Do not disclose potential vulnerabilities in public issues.

## Scope

- This package runs locally over stdio; it reads audio files and a corpus JSONL you configure.
- It performs no network calls at runtime (model download by faster-whisper uses the local HF cache/mirror you configure).
- Do not point `YUE_CORPUS_PATH` at untrusted shared locations.
