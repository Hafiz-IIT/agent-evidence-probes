# Agent Evidence Probes

<p align="center">
  <strong>Evidence-Gated Autonomy for AI Agents</strong><br/>
  <sub>Testing whether an agent has enough fresh, proposition-scoped evidence to act.</sub>
</p>

<p align="center">
  <a href="https://github.com/Hafiz-IIT/agent-evidence-probes/actions"><img src="https://img.shields.io/github/actions/workflow/status/Hafiz-IIT/agent-evidence-probes/ci.yml?label=CI" alt="CI"/></a>
  <img src="https://img.shields.io/badge/status-research%20prototype-blue" alt="Research prototype"/>
  <img src="https://img.shields.io/badge/license-MIT-green" alt="MIT"/>
</p>

![Architecture](docs/architecture.svg)

## Research question

**When should an autonomous system trust its evidence enough to act—and when should it verify or escalate?**

This lab turns that question into executable probes around freshness, provenance labels, declared source grouping, proposition-scoped conflict detection and evidence sufficiency.

## The decision loop

    Evidence
       ↓
    Freshness + provenance metadata
       ↓
    Proposition-scoped conflict analysis
       ↓
    Heuristic support index
       ↓
    ACT ── VERIFY ── ESCALATE

More evidence is not automatically better evidence. Repeated or correlated sources can create false confidence, and different statements are not necessarily contradictions unless they address the same proposition.

## Try it

    python agent_evidence_probes.py
    python -m unittest discover -s tests -v

## What is implemented

- Evidence records with source, timestamp, TTL and optional proposition key
- Freshness filtering that rejects expired and future-dated evidence
- Caller-declared independence groups and `derived_from` lineage; connected declared dependency components prevent shared upstream sources from inflating support
- Conflict detection only for different values attached to the same explicit claim key
- Optional `target_claim_key` scopes support aggregation and conflict checks to one proposition; without it, mixed proposition identities are rejected conservatively rather than pooled
- Callers should encode entity, attribute and relevant scope in `claim_key`; the implementation does not infer semantic identity
- A saturating support heuristic that prevents duplicate evidence in one declared group from increasing the score
- Explicit ACT / VERIFY / ESCALATE outcomes
- Deterministic unit tests and CI
- Tier 1 expanded suite: 148 authored synthetic scenarios and 43 unique effective-gate signatures in CI; 105 cases reuse an existing signature, so scenario count is not distinct-pattern count or independent observations

## Executed Tier 1 conformance evaluation

The [29 December 2026 CI run](https://github.com/Hafiz-IIT/agent-evidence-probes/actions/runs/52567525742) evaluated 148 authored synthetic cases (43 distinct effective-gate signatures) using a confidence-only baseline and the deterministic evidence-gated policy. The baseline produced 72/98 unsafe ACT decisions, 12/50 false blocks and 43.24% exact action agreement. The evidence-gated policy produced 0/98 unsafe ACT, 0/50 false blocks and 148/148 exact action agreement on this authored conformance suite. This comparison checks policy conformance, not generalization, real-agent performance or independently reviewed labels.

## Interpretation and limitations

This is a research prototype, not a production agent-safety mechanism.

- **Conflict detection is schema-dependent.** The implementation does not infer semantic contradictions from arbitrary natural-language strings. Conflicts are detected only when evidence shares an explicit `claim_key`. Passing `target_claim_key` limits the probe to that proposition; omitting it retains a conservative packet-wide conflict check.
- **Independence is asserted, not proven.** `independent_group` and `derived_from` are caller-supplied metadata; connected components merge sources with declared common dependencies, but the implementation does not authenticate source identities or establish the completeness or truth of lineage.
- **The support score is not a probability.** Its noisy-OR-style aggregation assumes independence between declared groups; no calibration study currently supports probabilistic interpretation.
- **The benchmark is small and synthetic.** It is a software regression fixture, not an external model evaluation or a representative safety benchmark.
- **The decision labels are policy outputs.** They do not establish that an agent is safe to deploy or that an external action has been authorized.

## Next research milestones

1. Add a typed proposition schema with entity, attribute, value and scope.
2. Validate caller-declared source lineage against independently reviewed provenance records.
3. Evaluate support-score calibration before using probabilistic language.
4. Obtain blinded human review of scenario labels and add deployed-agent traces.
5. Compare direct-agent, threshold, verifier-voting and consequence-aware escalation baselines on a fresh holdout.

## Related work

[EXIM AI — Evidence-Gated Autonomy](https://github.com/Hafiz-IIT/EXIM-AI-Evidence-Gated-Autonomy) · [Memory Governor](https://github.com/Hafiz-IIT/memory-governor) · [Safe RL Action Gate](https://github.com/Hafiz-IIT/safe-rl-action-gate) · [HAFS OS Core](https://github.com/Hafiz-IIT/hafs-os-core)
