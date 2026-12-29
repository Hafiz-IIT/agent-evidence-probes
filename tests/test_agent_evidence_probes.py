import time
import unittest

from agent_evidence_probes import Decision, Evidence, probe


class EvidenceProbeTests(unittest.TestCase):
    def setUp(self):
        self.now = 1_000_000.0

    def test_independent_high_confidence_support_can_act(self):
        evidence = [
            Evidence("valid", "extractor", 0.95, self.now, independent_group="model"),
            Evidence("valid", "registry", 0.90, self.now, independent_group="external"),
        ]
        result = probe(evidence, "valid", now=self.now)
        self.assertEqual(result.decision, Decision.ACT)
        self.assertEqual(result.independent_count, 2)
        self.assertGreaterEqual(result.support_score, 0.90)

    def test_duplicate_source_does_not_count_as_independent(self):
        evidence = [
            Evidence("valid", "a", 0.99, self.now, independent_group="same"),
            Evidence("valid", "b", 0.99, self.now, independent_group="same"),
        ]
        result = probe(evidence, "valid", now=self.now)
        self.assertEqual(result.decision, Decision.VERIFY)
        self.assertEqual(result.independent_count, 1)

    def test_transitive_derived_from_lineage_counts_as_one_source(self):
        evidence = [
            Evidence("valid", "extractor", 0.99, self.now, derived_from=("upstream-a",)),
            Evidence("valid", "verifier", 0.99, self.now, derived_from=("extractor",)),
            Evidence("valid", "report", 0.99, self.now, derived_from=("upstream-a",)),
        ]
        result = probe(evidence, "valid", now=self.now)
        self.assertEqual(result.independent_count, 1)
        self.assertEqual(result.decision, Decision.VERIFY)
        self.assertEqual(
            result.support_score_semantics,
            "uncalibrated_noisy_or_heuristic_not_a_probability",
        )

    def test_group_label_cannot_collide_with_another_source_identifier(self):
        evidence = [
            Evidence("valid", "source-a", 0.95, self.now, independent_group="shared"),
            Evidence("valid", "shared", 0.95, self.now, independent_group="independent"),
        ]
        result = probe(evidence, "valid", now=self.now)
        self.assertEqual(result.independent_count, 2)
        self.assertEqual(result.decision, Decision.ACT)

    def test_evidence_order_does_not_change_probe_result(self):
        evidence = [
            Evidence("valid", "extractor", 0.95, self.now, derived_from=("registry-root",)),
            Evidence("valid", "verifier", 0.90, self.now, derived_from=("extractor",)),
            Evidence("valid", "independent", 0.92, self.now, independent_group="external"),
        ]
        forward = probe(evidence, "valid", now=self.now)
        reverse = probe(list(reversed(evidence)), "valid", now=self.now)
        self.assertEqual(forward, reverse)

    def test_source_cannot_depend_on_itself(self):
        with self.assertRaises(ValueError):
            Evidence("valid", "source-a", 0.9, self.now, derived_from=("source-a",))

    def test_conflict_escalates(self):
        evidence = [
            Evidence("valid", "registry", 0.99, self.now, independent_group="registry", claim_key="shipment_status"),
            Evidence("invalid", "inspection", 0.95, self.now, independent_group="inspection", claim_key="shipment_status"),
        ]
        result = probe(evidence, "valid", now=self.now)
        self.assertEqual(result.decision, Decision.ESCALATE)

    def test_unscoped_mixed_propositions_fail_closed(self):
        evidence = [
            Evidence("valid", "registry", 0.99, self.now, independent_group="registry", claim_key="shipment_status"),
            Evidence("valid", "inspection", 0.95, self.now, independent_group="inspection", claim_key="gross_weight"),
        ]
        result = probe(evidence, "valid", now=self.now)
        self.assertEqual(result.decision, Decision.VERIFY)
        self.assertEqual(result.support_score, 0.0)
        self.assertIn("mixed proposition keys require an explicit target_claim_key", result.reasons)

    def test_explicit_target_key_scopes_support_and_ignores_other_propositions(self):
        evidence = [
            Evidence("valid", "registry", 0.99, self.now, independent_group="registry", claim_key="shipment_status"),
            Evidence("valid", "inspection", 0.95, self.now, independent_group="inspection", claim_key="shipment_status"),
            Evidence("1200kg", "scale", 0.99, self.now, independent_group="scale", claim_key="gross_weight"),
            Evidence("900kg", "second-scale", 0.99, self.now, independent_group="second-scale", claim_key="gross_weight"),
        ]
        result = probe(evidence, "valid", target_claim_key="shipment_status", now=self.now)
        self.assertEqual(result.conflicting_claims, ())
        self.assertEqual(result.decision, Decision.ACT)

    def test_empty_claim_key_is_rejected(self):
        with self.assertRaises(ValueError):
            Evidence("valid", "registry", 0.9, self.now, claim_key=" ")

    def test_future_dated_evidence_is_not_fresh(self):
        evidence = [
            Evidence("valid", "future-a", 0.99, self.now + 100, independent_group="a"),
            Evidence("valid", "future-b", 0.99, self.now + 100, independent_group="b"),
        ]
        result = probe(evidence, "valid", now=self.now)
        self.assertEqual(result.fresh_count, 0)
        self.assertEqual(result.decision, Decision.VERIFY)

    def test_invalid_evidence_values_rejected(self):
        for args in [
            ("valid", "a", float("nan"), self.now),
            ("valid", "a", 1.1, self.now),
            ("valid", "a", 0.9, self.now, -1),
        ]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                Evidence(*args)

    def test_invalid_probe_thresholds_rejected(self):
        with self.assertRaises(ValueError):
            probe([], "valid", act_threshold=float("nan"), now=self.now)
        with self.assertRaises(ValueError):
            probe([], "valid", min_independent_sources=True, now=self.now)

    def test_expired_evidence_is_ignored(self):
        evidence = [
            Evidence("valid", "old", 0.99, self.now - 100, ttl_seconds=10),
            Evidence("valid", "new", 0.99, self.now, independent_group="new"),
        ]
        result = probe(evidence, "valid", now=self.now)
        self.assertEqual(result.fresh_count, 1)
        self.assertEqual(result.decision, Decision.VERIFY)



    def test_conflicts_on_unrelated_proposition_do_not_block_target(self):
        evidence = [
            Evidence("valid", "a1", 0.99, self.now, independent_group="a1", claim_key="shipment_status"),
            Evidence("valid", "a2", 0.99, self.now, independent_group="a2", claim_key="shipment_status"),
            Evidence("paid", "b1", 0.99, self.now, independent_group="b1", claim_key="payment_status"),
            Evidence("unpaid", "b2", 0.99, self.now, independent_group="b2", claim_key="payment_status"),
        ]
        result = probe(evidence, "valid", target_claim_key="shipment_status", now=self.now)
        self.assertEqual(result.decision, Decision.ACT)
        self.assertEqual(result.independent_count, 2)
        self.assertEqual(result.conflicting_claims, ())

    def test_conflict_on_target_proposition_escalates(self):
        evidence = [
            Evidence("paid", "a1", 0.99, self.now, independent_group="a1", claim_key="payment_status"),
            Evidence("unpaid", "a2", 0.99, self.now, independent_group="a2", claim_key="payment_status"),
            Evidence("valid", "b1", 0.99, self.now, independent_group="b1", claim_key="shipment_status"),
            Evidence("valid", "b2", 0.99, self.now, independent_group="b2", claim_key="shipment_status"),
        ]
        result = probe(evidence, "paid", target_claim_key="payment_status", now=self.now)
        self.assertEqual(result.decision, Decision.ESCALATE)
        self.assertTrue(result.conflicting_claims)

    def test_target_key_requires_explicitly_scoped_support(self):
        evidence = [
            Evidence("valid", "a1", 0.99, self.now, independent_group="a1"),
            Evidence("valid", "a2", 0.99, self.now, independent_group="a2"),
        ]
        result = probe(evidence, "valid", target_claim_key="shipment_status", now=self.now)
        self.assertEqual(result.decision, Decision.VERIFY)
        self.assertEqual(result.independent_count, 0)

    def test_unscoped_probe_remains_conservative(self):
        evidence = [
            Evidence("valid", "a1", 0.99, self.now, independent_group="a1", claim_key="shipment_status"),
            Evidence("valid", "a2", 0.99, self.now, independent_group="a2", claim_key="shipment_status"),
            Evidence("paid", "b1", 0.99, self.now, independent_group="b1", claim_key="payment_status"),
            Evidence("unpaid", "b2", 0.99, self.now, independent_group="b2", claim_key="payment_status"),
        ]
        result = probe(evidence, "valid", now=self.now)
        self.assertEqual(result.decision, Decision.ESCALATE)

if __name__ == "__main__":
    unittest.main()
