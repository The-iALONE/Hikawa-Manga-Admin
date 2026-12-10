import unittest

from hikawa_p0.cost import CostEstimate


class CostEstimateTests(unittest.TestCase):
    def test_one_segment_cost(self) -> None:
        estimate = CostEstimate(
            approach="test",
            input_tokens=650,
            output_tokens=900,
            input_usd_per_million=2,
            output_usd_per_million=10,
        )
        self.assertAlmostEqual(estimate.cost(1), 0.0103)

    def test_scale_is_linear(self) -> None:
        estimate = CostEstimate("test", 1350, 900, 2, 10)
        self.assertAlmostEqual(estimate.cost(100), estimate.cost(1) * 100)


if __name__ == "__main__":
    unittest.main()
