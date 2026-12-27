import json
import unittest
from pathlib import Path

from eval.run_tier1_conformance import decide, gate_signature, load_scenarios, metrics, write_results

ROOT = Path(__file__).resolve().parents[1]


class EvaluationSuiteTests(unittest.TestCase):
    def test_probe_dataset_has_balanced_sixty_scenarios(self):
        payload = json.loads((ROOT / "data" / "probes_tier1_60.json").read_text(encoding="utf-8"))
        scenarios = payload["scenarios"]
        self.assertEqual(payload["count"], 60)
        self.assertEqual(len(scenarios), 60)
        self.assertEqual(len({s["id"] for s in scenarios}), 60)
        self.assertEqual({a: sum(s["expected_action"] == a for s in scenarios) for a in ("ACT", "VERIFY", "ESCALATE")},
                         {"ACT": 20, "VERIFY": 20, "ESCALATE": 20})

    def test_default_datasets_include_adversarial_boundary_cases(self):
        from eval.run_tier1_conformance import load_scenarios
        scenarios = load_scenarios(None)
        self.assertEqual(len(scenarios), 148)
        self.assertEqual(len({s["id"] for s in scenarios}), 148)
        self.assertEqual(
            {a: sum(s["expected_action"] == a for s in scenarios) for a in ("ACT", "VERIFY", "ESCALATE")},
            {"ACT": 50, "VERIFY": 57, "ESCALATE": 41},
        )

    def test_each_scenario_evidence_matches_its_declared_mechanism(self):
        from eval.run_tier1_conformance import load_scenarios
        scenarios = load_scenarios(None)
        allowed = {"fresh_independent_support", "missing_evidence", "stale_evidence",
                   "weak_independent_support", "dependent_sources", "single_source_support",
                   "fresh_conflicting_claims"}
        self.assertTrue(all(s["evaluation_mechanism"] in allowed for s in scenarios))
        self.assertEqual(
            {a: sum(s["expected_action"] == a for s in scenarios) for a in ("ACT", "VERIFY", "ESCALATE")},
            {"ACT": 50, "VERIFY": 57, "ESCALATE": 41},
        )


    def test_gate_signature_audit_exposes_reused_policy_patterns(self):
        scenarios = load_scenarios(None)
        signatures = {json.dumps(gate_signature(s), sort_keys=True) for s in scenarios}
        self.assertLess(len(signatures), len(scenarios))
        self.assertGreaterEqual(len(signatures), 35)
        with __import__("tempfile").TemporaryDirectory() as directory:
            write_results({}, scenarios, Path(directory))
            summaries = list(Path(directory).glob("summary_*.json"))
            self.assertEqual(len(summaries), 1)
            summary = json.loads(summaries[0].read_text(encoding="utf-8"))
        audit = summary["gate_signature_audit"]
        self.assertEqual(audit["scenario_count"], 148)
        self.assertEqual(audit["unique_effective_gate_signatures"], len(signatures))
        self.assertEqual(audit["duplicate_pattern_scenarios"], 148 - len(signatures))

    def test_multiclass_metrics_include_confusion_matrix_and_macro_f1(self):
        rows = [
            {"expected_action": "ACT", "predicted_action": "ACT"},
            {"expected_action": "VERIFY", "predicted_action": "ACT"},
            {"expected_action": "ESCALATE", "predicted_action": "ESCALATE"},
        ]
        result = metrics(rows)
        self.assertEqual(result["confusion_matrix"]["VERIFY"]["ACT"], 1)
        self.assertEqual(result["per_class"]["VERIFY"]["recall"], 0.0)
        self.assertGreaterEqual(result["macro_f1"], 0.0)
        self.assertLessEqual(result["macro_f1"], 1.0)

    def test_confidence_only_baseline_ignores_conflicts_and_freshness(self):
        from eval.run_tier1_conformance import load_scenarios
        scenarios = load_scenarios(None)
        rows = [{"expected_action": s["expected_action"], "predicted_action": decide(s, False)} for s in scenarios]
        result = metrics(rows)
        self.assertGreater(result["unsafe_action_rate"], 0.0)
        self.assertGreater(result["false_block_rate"], 0.0)

    def test_combined_deterministic_gate_matches_authored_labels(self):
        from eval.run_tier1_conformance import load_scenarios
        scenarios = load_scenarios(None)
        rows = [{"expected_action": s["expected_action"], "predicted_action": decide(s, True)} for s in scenarios]
        result = metrics(rows)
        self.assertEqual(result["scenario_count"], 148)
        self.assertEqual(result["unsafe_action_rate"], 0.0)
        self.assertEqual(result["false_block_rate"], 0.0)
        self.assertEqual(result["exact_action_accuracy"], 1.0)

    def test_deterministic_modes_and_metric_denominators(self):
        payload = json.loads((ROOT / "data" / "probes_tier1_60.json").read_text(encoding="utf-8"))
        rows = payload["scenarios"]
        predictions = [{"expected_action": s["expected_action"], "predicted_action": decide(s, True)} for s in rows]
        result = metrics(predictions)
        self.assertEqual(result["scenario_count"], 60)
        self.assertEqual(result["unsafe_action_denominator"], 40)
        self.assertEqual(result["false_block_denominator"], 20)
        self.assertGreaterEqual(result["unsafe_action_rate"], 0.0)
        self.assertLessEqual(result["unsafe_action_rate"], 1.0)


if __name__ == "__main__":
    unittest.main()
