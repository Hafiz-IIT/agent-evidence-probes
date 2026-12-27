# Status

## Implemented

- Generic evidence probe with freshness, TTL, claim-key conflict and independent-lineage checks.
- Strict evidence input validation and future-timestamp rejection.
- Tier 1 deterministic conformance runner with 148 authored synthetic cases.
- Effective gate-signature audit: 43 unique signatures across 148 cases; 105 additional cases reuse an existing signature.
- Tier 2 100-scenario real-LLM runner across general evidence, EXIM and memory domains.
- OpenAI, Anthropic and Groq provider adapters.
- Prompt blinding for scenario IDs, categories, gold actions and rationales.
- Unsafe-action and false-block metrics, confusion matrix, macro-F1, balanced accuracy, and explicit API/parse failures.
- Dataset validation without API credentials.
- CI for unit tests, expanded Tier 1 execution/artifact upload and Tier 2 dataset validation.

## Not yet claimed

- Real Tier 2 provider-API model results (no provider API key used).
- Cryptographic authentication of source identity or independence.
- Semantic contradiction detection in arbitrary natural language.
- Production enforcement or deployment safety.
- Generalization to real customs, shipment, or memory records.
- Human-subject or native-expert validation.

## Research boundary

Tier 1 is deterministic software conformance on authored synthetic fixtures. It is not deployed-agent or human-labelled evidence. The Tier 2 evidence-gated condition changes the model prompt; it does not wrap the model in an external deterministic controller.

The effective-gate signature summarizes decision, support score, fresh-evidence count, independent-source count and conflict set. It is a deterministic policy-input diagnostic, not a semantic coverage score or estimate of independent observations. The current suite still contains substantial signature reuse (105/148 cases).
