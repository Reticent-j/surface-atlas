"""Evaluate how many views to inspect and how to audit the remaining queue."""

from collections import defaultdict
from math import comb, sqrt
import random


def ordered(rows, key):
    return sorted(rows, key=lambda r: (-r[key], r["position"]))


def select_audit(rows, budget, seed, field="score"):
    if budget < 1 or not rows:
        raise ValueError("A nonempty component and positive budget are required")
    ranked = ordered(rows, field)
    k = min(budget, len(ranked))
    fixed, pool = ranked[: k - 1], ranked[k - 1 :]
    pick = random.Random(seed).choice(pool)
    return [dict(r, inclusion_probability=1.0, reason="rank") for r in fixed] + [
        dict(pick, inclusion_probability=1 / len(pool), reason="audit")
    ]


def evaluate(rows, field, budget):
    if budget < 1 or not rows:
        raise ValueError("A nonempty population and positive budget are required")
    by_item = defaultdict(list)
    for r in rows:
        by_item[r["component_id"]].append(r)
    found = reviews = 0
    uniform = mixed = expected_marked = count_variance = 0.0
    for group in by_item.values():
        group = ordered(group, field)
        n, marked = len(group), sum(r["positive"] for r in group)
        k = min(n, budget)
        fixed, pool = group[: k - 1], group[k - 1 :]
        fixed_hits = sum(r["positive"] for r in fixed)
        p = sum(r["positive"] for r in pool) / len(pool)
        found += int(any(r["positive"] for r in group[:k]))
        reviews += k
        uniform += 1 - comb(n - marked, k) / comb(n, k)
        mixed += 1.0 if fixed_hits else p
        expected_marked += fixed_hits + p
        # One uniform draw estimates the entire remainder via inverse inclusion weighting.
        count_variance += len(pool) ** 2 * p * (1 - p)
    return {
        "budget": budget,
        "reviewed": reviews,
        "components": len(by_item),
        "found": found,
        "uniform_expected": uniform,
        "audit_expected": mixed,
        "naive_reviewed_share": expected_marked / reviews,
        "ht_share_sd": sqrt(count_variance) / len(rows),
    }


def estimate(batch):
    """Estimate the marked-view fraction after reviewers label the sampled views."""
    if not batch:
        raise ValueError("At least one component queue is required")
    total = weighted = 0
    for component in batch:
        selected = component["selected"]
        n = component["eligible_views"]
        if not (1 <= len(selected) <= n) or len(
            {r["position"] for r in selected}
        ) != len(selected):
            raise ValueError("Invalid sample size or duplicate view")
        if sum(r["reason"] == "audit" for r in selected) != 1:
            raise ValueError("One audit draw per component is required")
        for r in selected:
            pi = 1 / (n - len(selected) + 1) if r["reason"] == "audit" else 1
            if (
                r["positive"] not in (0, 1)
                or r["reason"] not in ("rank", "audit")
                or r["inclusion_probability"] != pi
            ):
                raise ValueError(
                    "Invalid label, selection reason, or inclusion probability"
                )
            weighted += r["positive"] / pi
        total += n
    return {
        "eligible_views": total,
        "weighted_marked_views": weighted,
        "estimated_share": weighted / total,
    }
