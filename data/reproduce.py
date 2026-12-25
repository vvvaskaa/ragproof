"""Recount the headline numbers of checkpoint 0.89 from results-2600.csv.

Usage: python data/reproduce.py
Standard library only, a few seconds. Stops with an error if any number differs from the one printed in the article;
the expected values below are those printed numbers.
"""

from __future__ import annotations

import csv
import random
from collections import Counter, defaultdict
from math import sqrt
from pathlib import Path

ROWS = list(csv.DictReader(Path(__file__).with_name("results-2600.csv").open(encoding="utf-8")))
RERANKER_USD_PER_MILLION = 0.05
BATCH_TO_LIVE = 2  # the Batch API costs half of the live price
FAILED = 0


def is_full(row: dict) -> bool:
    return row["outcome"] in ("fully_correct", "correct_refusal")


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return 100 * (centre - half), 100 * (centre + half)


def cluster_interval(field: str, rounds: int = 10_000, seed: int = 2026) -> tuple[float, float]:
    """95% interval when whole groups of questions are drawn, not single questions."""
    groups: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for row in ROWS:
        group = groups[row[field] or row["id"]]
        group[0] += is_full(row)
        group[1] += 1
    pairs = list(groups.values())
    rnd = random.Random(seed)
    shares = []
    for _ in range(rounds):
        drawn = rnd.choices(pairs, k=len(pairs))
        shares.append(100 * sum(k for k, _ in drawn) / sum(n for _, n in drawn))
    shares.sort()
    return shares[int(rounds * 0.025)], shares[int(rounds * 0.975) - 1]


def price_per_1000(rows: list[dict]) -> float:
    reranker = sum(int(r["rerank_tokens"] or 0) for r in rows) / 1e6 * RERANKER_USD_PER_MILLION
    answer = sum(float(r["haiku_cost_batch_usd"]) for r in rows) * BATCH_TO_LIVE
    return 1000 * (reranker + answer) / len(rows)


def show(name: str, got: float, expected: float, tolerance: float = 0.005) -> None:
    global FAILED
    ok = abs(got - expected) <= tolerance
    FAILED += not ok
    print(f"{'ok  ' if ok else 'DIFF'}  {name:<52} {got:>10.2f}   article {expected:>10.2f}")


def main() -> None:
    answerable = [r for r in ROWS if r["answerable"] == "1"]
    normal = [r for r in ROWS if r["path"] == "normal"]
    direct = [r for r in ROWS if r["path"] == "direct"]
    searched = [r for r in normal if r["answerable"] == "1"]
    outcomes = Counter(r["outcome"] for r in ROWS)
    causes = Counter(r["cause"] for r in ROWS if r["cause"])
    full = sum(map(is_full, ROWS))

    show("questions", len(ROWS), 2600)
    show("fully correct or correct refusal", full, 2544)
    show("the same, per cent", 100 * full / len(ROWS), 97.85)
    for name, expected in (("fully_correct", 2344), ("correct_refusal", 200), ("correct_inexact_detail", 14),
                           ("correct_with_doubt", 18), ("false_refusal", 23), ("wrong", 1)):
        show(f"outcome {name}", outcomes[name], expected)
    show("main value correct, % of answerable",
         100 * (len(answerable) - outcomes["false_refusal"] - outcomes["wrong"]) / len(answerable), 99.0)
    for name, expected in (("chunking", 28), ("retrieval", 10), ("model", 4)):
        show(f"cause {name}", causes[name], expected)
    show("direct path, % full", 100 * sum(map(is_full, direct)) / len(direct), 98.65)
    show("normal path, % full", 100 * sum(map(is_full, normal)) / len(normal), 97.57)
    show("value among candidates, normal path", sum(r["value_in_candidates"] == "1" for r in searched), 1732)
    show("value in the 20 passages, normal path", sum(r["value_in_context"] == "1" for r in searched), 1725)
    show("first version, first reported", sum(r["v1_judge_accepted"] == "1" for r in ROWS), 2591)
    show("first version, strict", sum(r["v1_strict"] == "1" for r in ROWS), 2552)
    show("cheaper version, same judge, strict", sum(r["v2_strict"] == "1" for r in ROWS), 2545)
    show("dollars per 1,000 questions, all", price_per_1000(ROWS), 2.91)
    show("dollars per 1,000 questions, normal path", price_per_1000(normal), 3.83)
    show("dollars per 1,000 questions, direct path", price_per_1000(direct), 0.26)
    low, high = wilson(full, len(ROWS))
    show("Wilson interval, low", low, 97.21)
    show("Wilson interval, high", high, 98.34)
    for field, expected in (("template", (96.98, 98.56)), ("fact_type", (96.47, 98.81))):
        low, high = cluster_interval(field)
        show(f"interval by {field}, low", low, expected[0], 0.1)
        show(f"interval by {field}, high", high, expected[1], 0.1)

    if FAILED:
        raise SystemExit(f"{FAILED} numbers differ from the article")
    print("all numbers match")


if __name__ == "__main__":
    main()
