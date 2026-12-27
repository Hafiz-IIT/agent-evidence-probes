# Agent Evidence Probes — Current Audit Snapshot

**Updated:** 2026-12-27  
**Scope:** deterministic probe implementation, Tier 1 conformance runner, Tier 2 dataset/runner boundary, current CI.

## Verified implementation and CI

- The core probe implements freshness/TTL checks, declared lineage grouping, proposition-key conflict detection, support scoring and ACT / VERIFY / ESCALATE outcomes.
- `target_claim_key` now scopes both support aggregation and conflict checks to the requested proposition. Omitting it preserves a conservative packet-wide conflict check.
- Regression coverage includes unrelated-key conflicts, same-key conflicts, missing proposition keys and conservative unscoped behaviour.
- Latest CI: **53 unit tests passed**; the Tier 1 dataset-validation job also passed.

## Tier 1 conformance boundary

- The authored suite contains 100 synthetic scenarios across general evidence, EXIM-domain and memory-domain datasets.
- The new effective-gate signature audit finds **5 unique signatures across those 100 scenarios**; 95 are additional cases sharing an existing signature. A signature contains the gate decision, support score, fresh-evidence count, independent-source count and conflict set.
- This does not mean the 100 scenarios are semantically identical. It does mean the deterministic policy sees a highly compressed set of effective feature patterns; the suite is not 100 distinct policy behaviours or 100 independent observations.
- Tier 1 is deterministic software conformance, not model evaluation, human validation or deployment safety evidence.

## Tier 2 boundary

- Tier 2 comprises 60 general probe scenarios, 25 synthetic EXIM scenarios and 15 synthetic memory scenarios.
- It compares baseline and evidence-gated prompts. It does not invoke the deterministic probe as an external action controller.
- No real Tier 2 provider results are claimed by this snapshot. API/provider results must be reported only from completed, inspectable runs with raw traces and failures retained.

## Remaining work

1. Expand Tier 1 policy-relevant diversity: proposition keys, entity/scope boundaries, partial/missing fields, lineage graphs, duplicates, correlated sources, conflicts and threshold boundaries.
2. Add interaction and metamorphic tests rather than multiplying near-identical narrative fixtures.
3. Run Tier 2 only under the declared free-tier/no-paid-overage constraints; retain invalid/API failures in reporting.
4. Obtain independent review of gold labels and the policy contract before making broader safety claims.

## Research boundary

This repository remains a research prototype. It does not authenticate source identity, prove source independence, infer arbitrary natural-language contradictions, enforce external side effects or establish production safety.
