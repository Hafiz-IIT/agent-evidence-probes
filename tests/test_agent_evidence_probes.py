import unittest

from agent_evidence_probes import Decision, Evidence, detect_conflicts, probe, support_score


class EvidenceProbeTests(unittest.TestCase):
    def setUp(self):
        self.now = 1_000_000.0

    def test_independent_high_confidence_support_can_act(self):
        evidence = [
            Evidence("valid", "extractor", 0.95, self.now, independent_group="model"),
            Evidence("valid", "registry", 0.90, self.now, independent_group="external"),
        ]
        result = probe(evidence, "valid", now=self.now, source_group_resolver=lambda source: {"extractor": "model", "registry": "external"}.get(source))
        self.assertEqual(result.decision, Decision.ACT)
        self.assertEqual(result.independent_count, 2)
        self.assertGreaterEqual(result.support_score, 0.90)

    def test_duplicate_source_does_not_count_as_independent(self):
        evidence = [
            Evidence("valid", "a", 0.99, self.now, independent_group="same"),
            Evidence("valid", "b", 0.99, self.now, independent_group="same"),
        ]
        result = probe(evidence, "valid", now=self.now, source_group_resolver=lambda source: "same")
        self.assertEqual(result.decision, Decision.VERIFY)
        self.assertEqual(result.independent_count, 1)

    def test_one_source_cannot_mint_independence_with_multiple_group_labels(self):
        evidence = [
            Evidence("valid", "same-source", 0.99, self.now, independent_group="group-a"),
            Evidence("valid", "same-source", 0.99, self.now, independent_group="group-b"),
        ]
        result = probe(evidence, "valid", now=self.now, source_group_resolver=lambda source: "trusted-group")
        self.assertEqual(result.independent_count, 1)
        self.assertEqual(result.decision, Decision.VERIFY)

    def test_independence_threshold_must_be_a_positive_integer(self):
        for invalid in (True, 1.5, 0, -1):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                probe([], "valid", now=self.now, min_independent_sources=invalid)

    def test_keyed_conflict_escalates(self):
        evidence = [
            Evidence("valid", "registry", 0.99, self.now, independent_group="registry", claim_key="document.status"),
            Evidence("invalid", "inspection", 0.95, self.now, independent_group="inspection", claim_key="document.status"),
        ]
        result = probe(evidence, "valid", now=self.now)
        self.assertEqual(result.decision, Decision.ESCALATE)
        self.assertEqual(len(result.conflicting_claims), 2)

    def test_unrelated_unkeyed_claims_are_not_assumed_to_conflict(self):
        evidence = [
            Evidence("invoice-valid", "invoice", 0.99, self.now),
            Evidence("container-sealed", "inspection", 0.99, self.now),
        ]
        self.assertEqual(detect_conflicts(evidence), ())
        result = probe(evidence, "invoice-valid", now=self.now)
        self.assertNotEqual(result.decision, Decision.ESCALATE)

    def test_expired_evidence_is_ignored(self):
        evidence = [
            Evidence("valid", "old", 0.99, self.now - 100, ttl_seconds=10),
            Evidence("valid", "new", 0.99, self.now, independent_group="new"),
        ]
        result = probe(evidence, "valid", now=self.now)
        self.assertEqual(result.fresh_count, 1)
        self.assertEqual(result.decision, Decision.VERIFY)

    def test_future_dated_evidence_is_not_fresh(self):
        item = Evidence("valid", "future", 0.99, self.now + 10)
        self.assertFalse(item.is_fresh(self.now))
        self.assertEqual(support_score([item], "valid", self.now), 0.0)

    def test_invalid_confidence_ttl_and_timestamps_are_rejected(self):
        with self.assertRaises(ValueError):
            Evidence("valid", "source", float("nan"), self.now)
        with self.assertRaises(ValueError):
            Evidence("valid", "source", 1.1, self.now)
        with self.assertRaises(ValueError):
            Evidence("valid", "source", 0.9, self.now, ttl_seconds=-1)
        with self.assertRaises(ValueError):
            Evidence("valid", "source", 0.9, float("inf"))

    def test_invalid_policy_parameters_are_rejected(self):
        with self.assertRaises(ValueError):
            probe([], "valid", now=self.now, act_threshold=1.1)
        with self.assertRaises(ValueError):
            probe([], "valid", now=self.now, min_independent_sources=0)

    def test_caller_declared_independent_groups_cannot_authorize_without_registry(self):
        evidence = [
            Evidence("valid", "source-a", 0.99, self.now, independent_group="group-a"),
            Evidence("valid", "source-b", 0.99, self.now, independent_group="group-b"),
        ]
        result = probe(evidence, "valid", now=self.now)
        self.assertEqual(result.decision, Decision.VERIFY)
        self.assertEqual(result.independent_count, 0)
        self.assertEqual(result.support_score, 0.0)

    def test_trusted_registry_collapses_correlated_sources(self):
        evidence = [
            Evidence("valid", "camera-a", 0.99, self.now, independent_group="claimed-a"),
            Evidence("valid", "camera-b", 0.99, self.now, independent_group="claimed-b"),
        ]
        result = probe(evidence, "valid", now=self.now, source_group_resolver=lambda source: "same-camera-cluster")
        self.assertEqual(result.independent_count, 1)
        self.assertEqual(result.decision, Decision.VERIFY)


    def test_inconsistent_trusted_source_resolution_is_not_credited(self):
        evidence = [
            Evidence("valid", "same-source", 0.99, self.now),
            Evidence("valid", "same-source", 0.99, self.now),
            Evidence("valid", "independent-source", 0.99, self.now),
        ]
        resolutions = iter(("group-a", "group-b", "group-c"))
        result = probe(
            evidence,
            "valid",
            now=self.now,
            source_group_resolver=lambda source: next(resolutions),
        )
        self.assertEqual(result.independent_count, 1)
        self.assertEqual(result.decision, Decision.VERIFY)

    def test_non_callable_source_registry_is_rejected(self):
        evidence = [Evidence("valid", "source", 0.99, self.now)]
        with self.assertRaisesRegex(TypeError, "must be callable"):
            probe(evidence, "valid", now=self.now, source_group_resolver="untrusted")


if __name__ == "__main__":
    unittest.main()
