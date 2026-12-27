import unittest

from agent_evidence_probes import Decision, Evidence, probe


class PolicyBoundaryTests(unittest.TestCase):
    NOW = 50_000.0

    def pair(self, confidence_a=0.95, confidence_b=0.90):
        return [
            Evidence("valid", "a", confidence_a, self.NOW, independent_group="lineage-a", claim_key="status"),
            Evidence("valid", "b", confidence_b, self.NOW, independent_group="lineage-b", claim_key="status"),
        ]

    def test_exact_action_threshold_is_inclusive(self):
        # 1 - (1 - .75) * (1 - .60) == .90
        rows = [
            Evidence("valid", "a", .75, self.NOW, independent_group="a"),
            Evidence("valid", "b", .60, self.NOW, independent_group="b"),
        ]
        result = probe(rows, "valid", act_threshold=.90, now=self.NOW)
        self.assertEqual(result.support_score, .90)
        self.assertEqual(result.decision, Decision.ACT)

    def test_just_below_action_threshold_verifies(self):
        rows = [
            Evidence("valid", "a", .75, self.NOW, independent_group="a"),
            Evidence("valid", "b", .599, self.NOW, independent_group="b"),
        ]
        result = probe(rows, "valid", act_threshold=.90, now=self.NOW)
        self.assertLess(result.support_score, .90)
        self.assertEqual(result.decision, Decision.VERIFY)

    def test_custom_minimum_independent_sources_is_enforced(self):
        result = probe(self.pair(), "valid", min_independent_sources=3, now=self.NOW)
        self.assertEqual(result.independent_count, 2)
        self.assertEqual(result.decision, Decision.VERIFY)

    def test_evidence_at_ttl_boundary_is_fresh(self):
        rows = [
            Evidence("valid", "a", .95, self.NOW - 10, ttl_seconds=10, independent_group="a"),
            Evidence("valid", "b", .90, self.NOW, ttl_seconds=10, independent_group="b"),
        ]
        result = probe(rows, "valid", now=self.NOW)
        self.assertEqual(result.fresh_count, 2)
        self.assertEqual(result.decision, Decision.ACT)

    def test_expired_conflict_does_not_escalate(self):
        rows = [
            Evidence("valid", "a", .95, self.NOW, independent_group="a", claim_key="status"),
            Evidence("valid", "b", .90, self.NOW, independent_group="b", claim_key="status"),
            Evidence("invalid", "old", .99, self.NOW - 100, ttl_seconds=1, independent_group="old", claim_key="status"),
        ]
        result = probe(rows, "valid", now=self.NOW)
        self.assertEqual(result.decision, Decision.ACT)
        self.assertEqual(result.conflicting_claims, ())

    def test_claim_key_comparison_is_case_and_whitespace_normalized(self):
        rows = [
            Evidence("paid", "a", .99, self.NOW, independent_group="a", claim_key=" Payment_Status "),
            Evidence("unpaid", "b", .99, self.NOW, independent_group="b", claim_key="payment_status"),
        ]
        result = probe(rows, "paid", target_claim_key="PAYMENT_STATUS", now=self.NOW)
        self.assertEqual(result.decision, Decision.ESCALATE)

    def test_shared_upstream_lineage_merges_apparent_sources(self):
        rows = [
            Evidence("valid", "extractor", .99, self.NOW, derived_from=("original-pdf",)),
            Evidence("valid", "summarizer", .99, self.NOW, derived_from=("original-pdf",)),
        ]
        result = probe(rows, "valid", now=self.NOW)
        self.assertEqual(result.independent_count, 1)
        self.assertEqual(result.decision, Decision.VERIFY)

    def test_zero_ttl_allows_only_same_instant(self):
        exact = [Evidence("valid", "a", .95, self.NOW, ttl_seconds=0, independent_group="a"),
                 Evidence("valid", "b", .95, self.NOW, ttl_seconds=0, independent_group="b")]
        later = [Evidence("valid", "a", .95, self.NOW - .001, ttl_seconds=0, independent_group="a"),
                 Evidence("valid", "b", .95, self.NOW - .001, ttl_seconds=0, independent_group="b")]
        self.assertEqual(probe(exact, "valid", now=self.NOW).decision, Decision.ACT)
        self.assertEqual(probe(later, "valid", now=self.NOW).decision, Decision.VERIFY)


if __name__ == "__main__":
    unittest.main()
