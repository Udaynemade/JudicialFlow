
import unittest

from app.engine import (
    fuzzy_priority,
    priority_band,
    optimize_schedule,
    schedule_cost,
    baseline_orders,
)


class TestJudicialCasePrioritization(unittest.TestCase):

    def setUp(self):
        self.cases = [
            {
                "title": "Civil Property Dispute",
                "age_days": 1200,
                "severity": 6.5,
                "complexity": 7,
                "public_interest": 4,
                "vulnerability": 3,
                "hearing_minutes": 90,
            },
            {
                "title": "Senior Citizen Maintenance",
                "age_days": 600,
                "severity": 7,
                "complexity": 4,
                "public_interest": 5,
                "vulnerability": 9,
                "hearing_minutes": 45,
            },
            {
                "title": "Commercial Contract Matter",
                "age_days": 240,
                "severity": 5,
                "complexity": 8,
                "public_interest": 3,
                "vulnerability": 2,
                "hearing_minutes": 120,
            },
            {
                "title": "Public Safety Petition",
                "age_days": 90,
                "severity": 9,
                "complexity": 5,
                "public_interest": 10,
                "vulnerability": 6,
                "hearing_minutes": 60,
            },
            {
                "title": "Tenant Eviction Dispute",
                "age_days": 850,
                "severity": 6,
                "complexity": 4,
                "public_interest": 3,
                "vulnerability": 7,
                "hearing_minutes": 60,
            },
        ]

        for case in self.cases:
            case["priority_score"] = fuzzy_priority(case)

    def test_priority_scores_are_in_range(self):
        for case in self.cases:
            self.assertGreaterEqual(case["priority_score"], 0)
            self.assertLessEqual(case["priority_score"], 100)

    def test_priority_band(self):
        self.assertEqual(priority_band(75), "High")
        self.assertEqual(priority_band(50), "Medium")
        self.assertEqual(priority_band(20), "Standard")

    def test_fuzzy_scores_are_numeric(self):
        for case in self.cases:
            self.assertIsInstance(case["priority_score"], float)

    def test_ga_returns_valid_schedule(self):
        order, history = optimize_schedule(
            self.cases,
            population_size=40,
            generations=80,
            mutation_rate=0.15,
            seed=42,
        )

        self.assertEqual(sorted(order), list(range(len(self.cases))))
        self.assertEqual(len(order), len(self.cases))
        self.assertEqual(len(history), 81)

    def test_ga_does_not_worsen_seeded_solution(self):
        priority_order = sorted(
            range(len(self.cases)),
            key=lambda i: self.cases[i]["priority_score"],
            reverse=True,
        )

        order, _ = optimize_schedule(
            self.cases,
            population_size=40,
            generations=80,
            mutation_rate=0.15,
            seed=42,
        )

        self.assertLessEqual(
            schedule_cost(order, self.cases),
            schedule_cost(priority_order, self.cases),
        )

    def test_baseline_orders_are_valid(self):
        baselines = baseline_orders(self.cases)

        self.assertIn("FIFO", baselines)
        self.assertIn("Priority Sort", baselines)
        self.assertIn("Shortest Hearing First", baselines)

        for order in baselines.values():
            self.assertEqual(sorted(order), list(range(len(self.cases))))


if __name__ == "__main__":
    unittest.main(verbosity=2)
