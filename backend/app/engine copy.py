
"""
Fuzzy inference and Genetic Algorithm schedule optimizer.

Research prototype only. This is not a validated court policy
and must not replace decisions by authorized court officials.
"""

from __future__ import annotations

import random
from typing import Any


# ---------------------------------------------------------
# 1. Fuzzy membership functions
# ---------------------------------------------------------

INPUT_TERMS = {
    "low": (0.0, 0.0, 0.5),
    "medium": (0.25, 0.5, 0.75),
    "high": (0.5, 1.0, 1.0),
}

OUTPUT_TERMS = {
    "low": (0.0, 0.0, 30.0),
    "medium": (20.0, 50.0, 75.0),
    "high": (60.0, 80.0, 95.0),
    "very_high": (85.0, 100.0, 100.0),
}

WEIGHTS = {
    "age_days": 0.25,
    "severity": 0.25,
    "complexity": 0.15,
    "public_interest": 0.15,
    "vulnerability": 0.20,
}


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _triangle(x: float, points: tuple[float, float, float]) -> float:
    """Triangular membership function, including shoulder functions."""
    a, b, c = points

    if x < a or x > c:
        return 0.0

    if x == b:
        return 1.0

    if x < b:
        if a == b:
            return 1.0
        return (x - a) / (b - a)

    if b == c:
        return 1.0

    return (c - x) / (c - b)


def _normalized_inputs(case: dict[str, Any]) -> dict[str, float]:
    """Convert case attributes to the [0, 1] input range."""
    return {
        "age_days": _clamp(float(case.get("age_days", 0)) / 3650, 0, 1),
        "severity": _clamp(float(case.get("severity", 0)) / 10, 0, 1),
        "complexity": _clamp(float(case.get("complexity", 0)) / 10, 0, 1),
        "public_interest": _clamp(
            float(case.get("public_interest", 0)) / 10, 0, 1
        ),
        "vulnerability": _clamp(
            float(case.get("vulnerability", 0)) / 10, 0, 1
        ),
    }


# Each rule contains antecedents and one output category.
# These are illustrative research rules, not legal rules.
FUZZY_RULES = [
    ((("severity", "high"), ("vulnerability", "high")), "very_high"),
    ((("severity", "high"), ("public_interest", "high")), "very_high"),
    ((("severity", "high"),), "high"),
    ((("vulnerability", "high"), ("age_days", "high")), "high"),
    ((("public_interest", "high"),), "high"),
    ((("vulnerability", "high"),), "high"),
    ((("age_days", "high"), ("severity", "medium")), "high"),
    ((("severity", "medium"), ("vulnerability", "medium")), "medium"),
    ((("public_interest", "medium"),), "medium"),
    ((("age_days", "medium"),), "medium"),
    ((("complexity", "high"),), "medium"),
    (
        (
            ("severity", "low"),
            ("vulnerability", "low"),
            ("public_interest", "low"),
        ),
        "low",
    ),
    ((("severity", "low"), ("vulnerability", "low")), "low"),
    ((("age_days", "low"), ("severity", "low")), "low"),
]


def fuzzy_priority(case: dict[str, Any]) -> float:
    """
    Mamdani-style fuzzy inference:
    fuzzification -> min rule AND -> max aggregation -> centroid.
    Returns a priority score between 0 and 100.
    """
    inputs = _normalized_inputs(case)

    # Fuzzification
    memberships = {
        name: {
            term: _triangle(value, points)
            for term, points in INPUT_TERMS.items()
        }
        for name, value in inputs.items()
    }

    # Rule evaluation and output aggregation
    output_grid = [float(x) for x in range(101)]
    aggregated = [0.0] * len(output_grid)

    for antecedents, consequent in FUZZY_RULES:
        activation = min(
            memberships[name][term] for name, term in antecedents
        )

        if activation <= 0:
            continue

        output_shape = OUTPUT_TERMS[consequent]

        for i, output_value in enumerate(output_grid):
            output_membership = _triangle(output_value, output_shape)
            clipped = min(activation, output_membership)
            aggregated[i] = max(aggregated[i], clipped)

    # Centroid defuzzification
    denominator = sum(aggregated)
    if denominator == 0:
        return 0.0

    numerator = sum(
        value * membership
        for value, membership in zip(output_grid, aggregated)
    )

    return round(_clamp(numerator / denominator, 0.0, 100.0), 2)


def priority_band(score: float) -> str:
    if score >= 70:
        return "High"
    if score >= 40:
        return "Medium"
    return "Standard"


def explain_score(case: dict[str, Any], score: float) -> str:
    inputs = _normalized_inputs(case)
    factors = sorted(inputs.items(), key=lambda item: item[1], reverse=True)
    labels = {
        "age_days": "case age",
        "severity": "severity",
        "complexity": "complexity",
        "public_interest": "public interest",
        "vulnerability": "vulnerability",
    }
    top = ", ".join(labels[name] for name, _ in factors[:2])

    return (
        f"Fuzzy priority score {score:.1f}/100 "
        f"({priority_band(score)}). The strongest normalized inputs are "
        f"{top}. The score is produced by illustrative fuzzy rules and "
        "requires review by an authorized court official."
    )


# ---------------------------------------------------------
# 2. Genetic Algorithm fitness function
# ---------------------------------------------------------

def schedule_cost(order: list[int], cases: list[dict[str, Any]]) -> float:
    """
    Minimize priority-weighted waiting time.
    Lower cost is better under this prototype's assumptions.
    """
    elapsed = 0.0
    cost = 0.0

    for idx in order:
        case = cases[idx]
        priority = float(
            case.get("priority_score", fuzzy_priority(case))
        )
        duration = max(5, int(case.get("hearing_minutes", 60)))

        cost += (elapsed / 60.0) * (priority + 1.0)
        elapsed += duration

    return round(cost, 6)


def _order_crossover(
    parent_a: list[int],
    parent_b: list[int],
    rng: random.Random,
) -> list[int]:
    """Order-preserving crossover for schedule permutations."""
    n = len(parent_a)
    left, right = sorted(rng.sample(range(n), 2))

    child: list[int | None] = [None] * n
    child[left:right + 1] = parent_a[left:right + 1]

    remaining = [gene for gene in parent_b if gene not in child]
    iterator = iter(remaining)

    for position in range(n):
        if child[position] is None:
            child[position] = next(iterator)

    return [int(gene) for gene in child]


def optimize_schedule(
    cases: list[dict[str, Any]],
    population_size: int = 40,
    generations: int = 80,
    mutation_rate: float = 0.15,
    seed: int = 42,
):
    """
    Genetic Algorithm with tournament selection, order crossover,
    swap mutation and elitism. Every chromosome is a case permutation.
    """
    n = len(cases)

    if n == 0:
        return [], []

    if population_size < 4:
        raise ValueError("population_size must be at least 4")

    if generations < 1:
        raise ValueError("generations must be at least 1")

    if not 0.0 <= mutation_rate <= 1.0:
        raise ValueError("mutation_rate must be between 0 and 1")

    rng = random.Random(seed)

    def fitness(order: list[int]) -> float:
        return schedule_cost(order, cases)

    # Seed the population with a priority-based solution.
    priority_order = sorted(
        range(n),
        key=lambda i: cases[i].get(
            "priority_score", fuzzy_priority(cases[i])
        ),
        reverse=True,
    )

    population = [priority_order]

    while len(population) < population_size:
        chromosome = list(range(n))
        rng.shuffle(chromosome)
        population.append(chromosome)

    history: list[float] = []

    def tournament() -> list[int]:
        candidates = rng.sample(
            population, min(3, len(population))
        )
        winner = min(candidates, key=fitness)
        return winner[:]

    for _ in range(generations):
        population.sort(key=fitness)
        history.append(round(fitness(population[0]), 2))

        # Elitism: carry the two best solutions forward unchanged.
        next_population = [chromosome[:] for chromosome in population[:2]]

        while len(next_population) < population_size:
            parent_a = tournament()
            parent_b = tournament()

            if n >= 2:
                child = _order_crossover(parent_a, parent_b, rng)

                if rng.random() < mutation_rate:
                    i, j = rng.sample(range(n), 2)
                    child[i], child[j] = child[j], child[i]
            else:
                child = parent_a[:]

            next_population.append(child)

        population = next_population

    best = min(population, key=fitness)[:]
    history.append(round(fitness(best), 2))

    return best, history


# ---------------------------------------------------------
# 3. Baseline scheduling strategies
# ---------------------------------------------------------

def baseline_orders(cases: list[dict[str, Any]]):
    return {
        "Priority Sort": sorted(
            range(len(cases)),
            key=lambda i: cases[i].get(
                "priority_score", fuzzy_priority(cases[i])
            ),
            reverse=True,
        ),
        "FIFO": sorted(
            range(len(cases)),
            key=lambda i: cases[i].get("age_days", 0),
            reverse=True,
        ),
        "Shortest Hearing First": sorted(
            range(len(cases)),
            key=lambda i: cases[i].get("hearing_minutes", 60),
        ),
    }
