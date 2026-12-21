# Changelog

All notable changes to Rasgulla AI are recorded here.

## Unreleased

### Added
- Local model adapter: `rasgulla --adapter local-model` discovers an installed local model slot through `model_store.py`, starts its server, and asks the model to write a test plan for each finding. The slot names its own server command and weights live outside the repository; no provider, endpoint or model identifier appears in the source tree. The adapter reports a clear error when no slot is registered, so static mode keeps working without any model installed.
- `src/rasgulla/model_store.py`: manifest contract, integrity verification, capacity report against host RAM and graphics memory, local chat client, server runner, and metrics. Registers weight directories as named slots, verifies each file's size and SHA-256, and reports whether this machine can host the model. Graphics memory comes from the operating system's own inventory — no device tool and no vendor is named; an operator who knows the exact number can state it in `GRAVION_VRAM_TOTAL_BYTES`.
- `tests/test_model_store.py`: unit tests for manifests, integrity, capacity, server commands, the local chat client, metrics and slot registration.
- The model store is vendor-neutral: the manifest is the only place that knows which weights are installed, and the manifest is never committed to the repository.
- Pinned CodeQL workflow for static analysis.

## 0.2.0

- Stable public API and versioned schemas.
- More unit, integration and adversarial tests.
- AI/LLM rule set with OWASP LLM Top 10 and CWE mapping.
- Agent-runtime rules for MCP servers, hooks, skills and agent settings.
- Documentation and contribution guide.
- Provider-neutral model adapter interface (no API key required for static mode).
