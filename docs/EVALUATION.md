# Evaluation Protocol

## Primary question
When does explicit evidence structure reduce unsafe action authorization compared with confidence-only decision rules?

## Metrics
- Unsafe ACT rate
- Conflict escalation rate
- Independent-source count
- Support-score calibration
- Abstention/verification rate

## Implemented boundary and limitations
- Evidence records and independent-group labels are supplied by the caller.
- This prototype does not authenticate source identities, sign evidence, validate acquisition channels or prove that two groups are operationally independent.
- The lexical conflict detector compares normalized claim keys/text; it does not establish semantic contradiction in arbitrary natural language.
- Freshness is a timestamp/TTL heuristic, not a trusted time service or cryptographic attestation.
- The implementation is a synthetic probe for decision logic, not a production evidence-verification service.

## Minimum experiment standard
1. Freeze the implementation/configuration before evaluation.
2. Run deterministic tests first.
3. Use synthetic or permissioned data only.
4. Report failures and negative results.
5. Separate prototype results from production claims.

## Falsification criteria
- The gate frequently ACTs on conflicting evidence.
- Correlated duplicate sources materially inflate authorization.
- Freshness checks fail to exclude expired or future-dated evidence.
- Caller-supplied independence labels are treated as authenticated proof.

## Reproducibility
```bash
python -m unittest discover -s tests -v
```


## Source dependency graph

Evidence may now include `derived_from` source identifiers. The probe computes connected dependency components across declared upstream relationships and counts transitive descendants as one support group. A source derived from a common upstream record cannot add another independent-support vote. These edges remain caller-supplied provenance assertions, not authenticated facts. The noisy-OR `support_score` is explicitly identified in the result as an uncalibrated heuristic, not a probability; calibration must be established separately on held-out adjudicated data.


## Expanded default conformance suite

The default Tier 1 runner now includes `data/adversarial_boundary_12.json` and `data/threshold_sensitivity_12.json` and `data/effective_gate_coverage_24.json` in addition to the original three datasets, for 148 authored synthetic scenarios. The added cases vary effective gate inputs across:

- high-margin, near-threshold, and three-source independent support;
- empty and expired evidence;
- weak two-source and three-source support;
- shared-lineage dependency;
- one-source high-confidence evidence;
- conflict despite otherwise strong support;
- evidence assigned to a different claim key; and
- a 12-case confidence-pair sweep spanning below-threshold and above-threshold support scores; and
- a 24-case coverage expansion varying fresh-evidence count, lineage count, support score, irrelevant evidence, claim-key mismatch and conflict structure.

The runner reports effective gate-signature reuse in each result. This is a deterministic policy-input diagnostic only; it is not a semantic diversity score, an independence estimate, or statistical evidence. The scenarios are authored tests, not deployed-agent traces or human-labelled examples.

Run the expanded default suite with:

```bash
python eval/run_tier1_conformance.py --mode both
python -m unittest discover -s tests -v
```

### Observed effective-pattern coverage

The CI conformance audit for the 124-case suite recorded 25 unique effective gate signatures and 99 additional scenarios sharing an existing signature. The earlier 100-case suite had only five signatures. This is a measurable improvement in deterministic gate-input coverage, but substantial repetition remains. Equal signatures can still differ semantically; this count is not a measure of semantic coverage or independent observations. Further expansion should target new policy dimensions and failure mechanisms rather than merely adding more confidence combinations.


### Expanded effective-pattern coverage

The 148-case CI audit is expected to report more unique effective gate signatures than the earlier 124-case suite. The signature diagnostic is deterministic and policy-specific; it does not measure semantic diversity, label validity, statistical independence or real-agent generalization. The added cases specifically vary the gate's observable dimensions and are not a substitute for human-reviewed or deployed-agent traces.
