import unittest

from calibration import calibration_report


class CalibrationTests(unittest.TestCase):
    def test_perfect_forecasts_have_zero_brier_and_ece(self):
        report = calibration_report([0.0, 1.0], [0, 1], bins=5)
        self.assertEqual(report.count, 2)
        self.assertAlmostEqual(report.brier_score, 0.0)
        self.assertAlmostEqual(report.expected_calibration_error, 0.0)

    def test_overconfident_forecasts_are_penalized(self):
        report = calibration_report([0.9, 0.9, 0.1, 0.1], [0, 0, 1, 1], bins=5)
        self.assertAlmostEqual(report.brier_score, 0.81)
        self.assertGreater(report.expected_calibration_error, 0.7)

    def test_probability_one_is_in_last_bin(self):
        report = calibration_report([1.0], [1], bins=10)
        self.assertEqual(report.bins[0]["bin"], 9)

    def test_rejects_mismatched_or_empty_inputs(self):
        for predictions, outcomes in [([], []), ([0.5], []), ([0.5, 0.4], [1])]:
            with self.subTest(predictions=predictions, outcomes=outcomes), self.assertRaises(ValueError):
                calibration_report(predictions, outcomes)

    def test_rejects_invalid_probabilities_and_labels(self):
        for predictions, outcomes in [([float("nan")], [1]), ([1.1], [1]), ([0.5], [2])]:
            with self.subTest(predictions=predictions, outcomes=outcomes), self.assertRaises(ValueError):
                calibration_report(predictions, outcomes)

    def test_rejects_invalid_bin_count(self):
        with self.assertRaises(ValueError):
            calibration_report([0.5], [1], bins=0)


if __name__ == "__main__":
    unittest.main()
