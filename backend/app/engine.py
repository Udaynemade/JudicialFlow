
"""
Fuzzy inference and Genetic Algorithm schedule optimizer
with daily court scheduling constraints.

Research prototype only. This is not a validated court policy
and must not replace decisions by authorized court officials.
"""

from __future__ import annotations

import random
from typing import Any


# ---------------------------------------------------------
# 1. Default scheduling configuration
# ---------------------------------------------------------

DEFAULT_DAILY_CAPACITY_MINUTES = 360
DEFAULT_WORKING_DAYS = 5
DEFAULT_MAX_CASES_PER_DAY = 6
INFEASIBLE_PENALTY = 1_000_000_000_000.0

WEIGHTS = {
    "age_days": 0.25,
    "severity": 0.25,
    "complexity": 0.15,
    "public_interest": 0.15,
    "vulnerability": 0.20,
}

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

# Illustrative research rules, not legal rules.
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


# ---------------------------------------------------------
# 2. Fuzzy Logic priority scoring
# ---------------------------------------------------------

def _clamp(
    value: float,
    low: float = 0.0,
    high: float = 1.0,
) -> float:
    return max(low, min(high, value))


def _triangle(
    x: float,
    points: tuple[float, float, float],
) -> float:
    """Triangular membership function with shoulder support."""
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
    """Normalize case attributes to the [0, 1] range."""
    return {
        "age_days": _clamp(float(case.get("age_days", 0)) / 3650),
        "severity": _clamp(float(case.get("severity", 0)) / 10),
        "complexity": _clamp(float(case.get("complexity", 0)) / 10),
        "public_interest": _clamp(
            float(case.get("public_interest", 0)) / 10
        ),
        "vulnerability": _clamp(
            float(case.get("vulnerability", 0)) / 10
        ),
    }


def fuzzy_priority(case: dict[str, Any]) -> float:
    """
    Mamdani-style fuzzy inference:
    fuzzification -> min rule AND -> max aggregation -> centroid.
    Returns a priority score between 0 and 100.
    """
    inputs = _normalized_inputs(case)

    memberships = {
        name: {
            term: _triangle(value, points)
            for term, points in INPUT_TERMS.items()
        }
        for name, value in inputs.items()
    }

    output_grid = [float(value) for value in range(101)]
    aggregated = [0.0] * len(output_grid)

    for antecedents, consequent in FUZZY_RULES:
        activation = min(
            memberships[name][term]
            for name, term in antecedents
        )

        if activation <= 0:
            continue

        output_shape = OUTPUT_TERMS[consequent]

        for index, output_value in enumerate(output_grid):
            membership = _triangle(output_value, output_shape)
            clipped = min(activation, membership)
            aggregated[index] = max(aggregated[index], clipped)

    denominator = sum(aggregated)
    if denominator == 0:
        return 0.0

    numerator = sum(
        value * membership
        for value, membership in zip(output_grid, aggregated)
    )

    return round(
        _clamp(numerator / denominator, 0.0, 100.0),
        2,
    )


def priority_band(score: float) -> str:
    if score >= 70:
        return "High"
    if score >= 40:
        return "Medium"
    return "Standard"


def explain_score(case: dict[str, Any], score: float) -> str:
    inputs = _normalized_inputs(case)
    factors = sorted(
        inputs.items(),
        key=lambda item: item[1],
        reverse=True,
    )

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
        f"{top}. This score uses illustrative fuzzy rules and must be "
        "reviewed by an authorized court official."
    )


# ---------------------------------------------------------
# 3. Hearing duration and scheduling constraints
# ---------------------------------------------------------

def _hearing_duration(case: dict[str, Any]) -> int:
    """Return a validated positive hearing duration in minutes."""
    duration = int(case.get("hearing_minutes", 60))

    if duration <= 0:
        raise ValueError(
            f"Hearing duration must be positive for "
            f"'{case.get('title', 'unnamed case')}'."
        )

    return duration


def _validate_constraints(
    cases: list[dict[str, Any]],
    daily_capacity: int,
    working_days: int,
    max_cases_per_day: int = DEFAULT_MAX_CASES_PER_DAY,
    max_daily_workload_minutes: int | None = None,
) -> None:
    if daily_capacity <= 0:
        raise ValueError("Daily capacity must be greater than zero.")

    if working_days <= 0:
        raise ValueError("Working days must be greater than zero.")

    if max_cases_per_day <= 0:
        raise ValueError("Maximum cases per day must be positive.")

    workload_limit = (
        daily_capacity
        if max_daily_workload_minutes is None
        else max_daily_workload_minutes
    )

    if workload_limit <= 0:
        raise ValueError("Maximum daily workload must be positive.")

    effective_capacity = min(daily_capacity, workload_limit)

    for case in cases:
        duration = _hearing_duration(case)

        if duration > effective_capacity:
            raise ValueError(
                f"Case '{case.get('title', 'unnamed case')}' requires "
                f"{duration} minutes, exceeding the effective daily "
                f"capacity of {effective_capacity} minutes."
            )

    total_capacity = effective_capacity * working_days
    total_duration = sum(_hearing_duration(c) for c in cases)
    case_capacity = max_cases_per_day * working_days

    if total_duration > total_capacity:
        raise ValueError(
            f"Total hearing time ({total_duration} minutes) exceeds "
            f"the available capacity ({total_capacity} minutes)."
        )

    if len(cases) > case_capacity:
        raise ValueError(
            f"{len(cases)} cases exceed the total limit of "
            f"{case_capacity} cases across {working_days} working days."
        )


def build_daily_schedule(
    order: list[int],
    cases: list[dict[str, Any]],
    daily_capacity: int = DEFAULT_DAILY_CAPACITY_MINUTES,
    working_days: int = DEFAULT_WORKING_DAYS,
    max_cases_per_day: int = DEFAULT_MAX_CASES_PER_DAY,
    max_daily_workload_minutes: int | None = None,
) -> list[dict[str, Any]]:
    """
    Assign cases to consecutive working days in the supplied order.
    A hearing is not split across days.
    """
    _validate_constraints(
        cases,
        daily_capacity,
        working_days,
        max_cases_per_day,
        max_daily_workload_minutes,
    )

    if sorted(order) != list(range(len(cases))):
        raise ValueError(
            "Order must contain every case index exactly once."
        )

    effective_capacity = min(
        daily_capacity,
        daily_capacity
        if max_daily_workload_minutes is None
        else max_daily_workload_minutes,
    )

    schedule = []
    day = 1
    minutes_used = 0
    cases_today = 0

    for position, index in enumerate(order, start=1):
        case = cases[index]
        duration = _hearing_duration(case)

        if (
            cases_today >= max_cases_per_day
            or minutes_used + duration > effective_capacity
        ):
            day += 1
            minutes_used = 0
            cases_today = 0

        if day > working_days:
            raise ValueError(
                "This order cannot fit within the configured "
                "working days and daily limits."
            )

        minutes_used += duration
        cases_today += 1

        schedule.append({
            **case,
            "schedule_position": position,
            "scheduled_day": day,
            "hearing_minutes": duration,
            "day_minutes_used": minutes_used,
            "daily_case_count": cases_today,
            "remaining_daily_minutes": effective_capacity - minutes_used,
        })

    return schedule


# ---------------------------------------------------------
# 4. GA fitness / objective function
# ---------------------------------------------------------

def schedule_cost(
    order: list[int],
    cases: list[dict[str, Any]],
    daily_capacity: int = DEFAULT_DAILY_CAPACITY_MINUTES,
    working_days: int = DEFAULT_WORKING_DAYS,
    max_cases_per_day: int = DEFAULT_MAX_CASES_PER_DAY,
    max_daily_workload_minutes: int | None = None,
) -> float:
    """
    Minimize priority-weighted waiting time.
    Invalid orders receive a large penalty.
    """
    if sorted(order) != list(range(len(cases))):
        return INFEASIBLE_PENALTY

    try:
        daily_schedule = build_daily_schedule(
            order,
            cases,
            daily_capacity,
            working_days,
            max_cases_per_day,
            max_daily_workload_minutes,
        )
    except (ValueError, TypeError, OverflowError):
        return INFEASIBLE_PENALTY

    elapsed = 0
    cost = 0.0

    for item in daily_schedule:
        priority = float(
            item.get("priority_score", fuzzy_priority(item))
        )

        cost += (elapsed / 60.0) * (priority + 1.0)
        elapsed += item["hearing_minutes"]

    return round(cost, 6)


# ---------------------------------------------------------
# 5. Genetic Algorithm operators
# ---------------------------------------------------------

def _order_crossover(
    parent_a: list[int],
    parent_b: list[int],
    rng: random.Random,
) -> list[int]:
    """Order crossover (OX), preserving a valid permutation."""
    n = len(parent_a)

    if n < 2:
        return parent_a[:]

    left, right = sorted(rng.sample(range(n), 2))

    child: list[int | None] = [None] * n
    child[left:right + 1] = parent_a[left:right + 1]

    remaining = [
        gene for gene in parent_b
        if gene not in child
    ]
    iterator = iter(remaining)

    for position in range(n):
        if child[position] is None:
            child[position] = next(iterator)

    return [int(gene) for gene in child]


def _greedy_feasible_order(
    cases: list[dict[str, Any]],
    daily_capacity: int,
    working_days: int,
    max_cases_per_day: int,
    max_daily_workload_minutes: int | None,
) -> list[int]:
    """
    Construct a feasible seed by packing longer hearings first.
    This is a seed heuristic, not a guarantee of global optimality.
    """
    effective_capacity = min(
        daily_capacity,
        daily_capacity
        if max_daily_workload_minutes is None
        else max_daily_workload_minutes,
    )

    remaining = sorted(
        range(len(cases)),
        key=lambda i: _hearing_duration(cases[i]),
        reverse=True,
    )

    days = [[] for _ in range(working_days)]
    used_minutes = [0] * working_days

    for index in remaining:
        duration = _hearing_duration(cases[index])
        placed = False

        for day_index in range(working_days):
            if (
                len(days[day_index]) < max_cases_per_day
                and used_minutes[day_index] + duration <= effective_capacity
            ):
                days[day_index].append(index)
                used_minutes[day_index] += duration
                placed = True
                break

        if not placed:
            raise ValueError(
                "Unable to construct a feasible schedule with the "
                "current daily capacity, workload, case-count and "
                "working-day limits. Increase capacity or working days."
            )

    # Keep day boundaries contiguous in the resulting permutation.
    return [index for day in days for index in day]


def optimize_schedule(
    cases: list[dict[str, Any]],
    population_size: int = 40,
    generations: int = 80,
    mutation_rate: float = 0.15,
    seed: int = 42,
    daily_capacity: int = DEFAULT_DAILY_CAPACITY_MINUTES,
    working_days: int = DEFAULT_WORKING_DAYS,
    max_cases_per_day: int = DEFAULT_MAX_CASES_PER_DAY,
    max_daily_workload_minutes: int | None = None,
):
    """
    GA with tournament selection, order crossover, swap mutation,
    elitism and daily scheduling constraints.

    Returns (best_order, convergence_history), preserving the
    original return structure.
    """
    n = len(cases)

    if n == 0:
        return [], []

    if population_size < 4:
        raise ValueError("population_size must be at least 4.")

    if generations < 1:
        raise ValueError("generations must be at least 1.")

    if not 0.0 <= mutation_rate <= 1.0:
        raise ValueError("Mutation rate must be between 0 and 1.")

    _validate_constraints(
        cases,
        daily_capacity,
        working_days,
        max_cases_per_day,
        max_daily_workload_minutes,
    )

    rng = random.Random(seed)

    def fitness(order: list[int]) -> float:
        return schedule_cost(
            order,
            cases,
            daily_capacity,
            working_days,
            max_cases_per_day,
            max_daily_workload_minutes,
        )

    priority_order = sorted(
        range(n),
        key=lambda i: cases[i].get(
            "priority_score", fuzzy_priority(cases[i])
        ),
        reverse=True,
    )

    feasible_seed = _greedy_feasible_order(
        cases,
        daily_capacity,
        working_days,
        max_cases_per_day,
        max_daily_workload_minutes,
    )

    population = [feasible_seed]

    # Include priority-first only if it satisfies the constraints.
    if fitness(priority_order) < INFEASIBLE_PENALTY:
        population.append(priority_order)

    while len(population) < population_size:
        chromosome = feasible_seed[:]
        rng.shuffle(chromosome)
        population.append(chromosome)

    history: list[float] = []

    def tournament() -> list[int]:
        candidates = rng.sample(
            population,
            min(3, len(population)),
        )
        return min(candidates, key=fitness)[:]

    for _ in range(generations):
        population.sort(key=fitness)
        history.append(round(fitness(population[0]), 2))

        # Preserve the best two chromosomes (elitism).
        next_population = [
            chromosome[:]
            for chromosome in population[:2]
        ]

        while len(next_population) < population_size:
            parent_a = tournament()
            parent_b = tournament()
            child = _order_crossover(parent_a, parent_b, rng)

            if n >= 2 and rng.random() < mutation_rate:
                i, j = rng.sample(range(n), 2)
                child[i], child[j] = child[j], child[i]

            next_population.append(child)

        population = next_population

    best = min(population, key=fitness)[:]
    history.append(round(fitness(best), 2))

    # Verify the returned solution is feasible.
    build_daily_schedule(
        best,
        cases,
        daily_capacity,
        working_days,
        max_cases_per_day,
        max_daily_workload_minutes,
    )

    return best, history


# ---------------------------------------------------------
# 6. Baseline scheduling strategies
# ---------------------------------------------------------

def baseline_orders(cases: list[dict[str, Any]]):
    """Return the original baseline comparison strategies."""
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
