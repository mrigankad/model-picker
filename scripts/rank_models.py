#!/usr/bin/env python3
"""Rank candidate models from a results CSV and find the Pareto-optimal ones.

Usage:
    python rank_models.py results.csv
    python rank_models.py results.csv --fallback frontier-b
    python rank_models.py results.csv --fallback frontier-b --min-score 0.85 \
        --p95-limit-ms 2500 --cost-limit 3.00

Required CSV columns (header row): model, score, p50_ms, p95_ms, cost_per_1k
Optional columns: context_tokens, fallback (yes/no, true/false, 1/0).
score is a fraction from 0 to 1. cost_per_1k is the cost of 1,000 requests in
one currency unit for every row.

Pareto: a model is dominated when another model has score >= , p95_ms <= and
cost_per_1k <= , with at least one of the three strictly better. The rest are
Pareto-optimal. Ranking: score (high first), then cost, then p95.

Checks: required columns, row values, p95 >= p50, duplicate names, at least 3
models, fallback named and present, fallback inside the limits, limits given,
at least one Pareto model inside the limits, context needs recorded.

Exit code is always 0. The output has a ranked table, the Pareto list, the
chosen model, OK/WARN/FAIL check lines and a score out of 100.
Score: OK counts 1, WARN counts 0.5, FAIL counts 0, divided by all checks.
"""
import argparse
import csv
import sys

REQUIRED = ["model", "score", "p50_ms", "p95_ms", "cost_per_1k"]
TRUE_WORDS = {"yes", "y", "true", "1"}
POINTS = {"OK": 1.0, "WARN": 0.5, "FAIL": 0.0}


class Parser(argparse.ArgumentParser):
    """Argument errors print a FAIL line and still exit 0."""

    def error(self, message):
        print(f"FAIL usage: {message}")
        sys.exit(0)


class Report:
    def __init__(self):
        self.checks = []

    def add(self, status, message):
        self.checks.append((status, message))

    def score(self):
        if not self.checks:
            return 0
        total = sum(POINTS[status] for status, _ in self.checks)
        return round(100 * total / len(self.checks))

    def print_checks(self):
        for status, message in self.checks:
            print(f"{status:<4} {message}")


def to_float(text):
    try:
        value = float(text)
    except (TypeError, ValueError):
        return None
    if value != value or abs(value) == float("inf"):
        return None
    return value


def read_rows(path, report):
    try:
        with open(path, newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            names = [(h or "").strip().lower() for h in (reader.fieldnames or [])]
            raw_rows = list(reader)
    except OSError as exc:
        report.add("FAIL", f"cannot read {path}: {exc.strerror}")
        return None, None
    missing = [c for c in REQUIRED if c not in names]
    if missing:
        report.add("FAIL", "missing required columns: " + ", ".join(missing))
        return None, None
    report.add("OK", "required columns present")
    rows = [
        {(k or "").strip().lower(): (v.strip() if isinstance(v, str) else "")
         for k, v in raw.items() if k}
        for raw in raw_rows
    ]
    return rows, names


def parse_rows(rows, report):
    models, seen, bad = [], set(), []
    for number, row in enumerate(rows, start=2):
        name = row.get("model", "")
        problems = []
        if not name:
            problems.append("model name is empty")
        score = to_float(row.get("score", ""))
        p50 = to_float(row.get("p50_ms", ""))
        p95 = to_float(row.get("p95_ms", ""))
        cost = to_float(row.get("cost_per_1k", ""))
        if score is None or not 0 <= score <= 1:
            problems.append("score must be a number from 0 to 1")
        if p50 is None or p50 < 0:
            problems.append("p50_ms must be a number, 0 or more")
        if p95 is None or p95 < 0:
            problems.append("p95_ms must be a number, 0 or more")
        if p50 is not None and p95 is not None and p95 < p50:
            problems.append("p95_ms is below p50_ms")
        if cost is None or cost < 0:
            problems.append("cost_per_1k must be a number, 0 or more")
        if name and name in seen:
            problems.append("duplicate model name")
        if problems:
            bad.append((number, name or "(blank)", "; ".join(problems)))
            continue
        seen.add(name)
        models.append({
            "model": name, "score": score, "p50": p50, "p95": p95, "cost": cost,
            "fallback": row.get("fallback", "").lower() in TRUE_WORDS,
            "pareto": False, "ok_limits": True,
        })
    for number, name, why in bad:
        report.add("FAIL", f"row {number} ({name}): {why}")
    if not bad:
        report.add("OK", f"all {len(rows)} rows valid")
    return models


def dominates(a, b):
    no_worse = a["score"] >= b["score"] and a["p95"] <= b["p95"] and a["cost"] <= b["cost"]
    better = a["score"] > b["score"] or a["p95"] < b["p95"] or a["cost"] < b["cost"]
    return no_worse and better


def within_limits(m, args):
    if args.min_score is not None and m["score"] < args.min_score:
        return False
    if args.p95_limit_ms is not None and m["p95"] > args.p95_limit_ms:
        return False
    if args.cost_limit is not None and m["cost"] > args.cost_limit:
        return False
    return True


def print_table(ranked):
    head = (f"{'rank':>4}  {'model':<22} {'score':>6} {'p50_ms':>8} "
            f"{'p95_ms':>8} {'cost_1k':>9}  {'pareto':<6} {'limits':<6}")
    print(head)
    print("-" * len(head))
    for i, m in enumerate(ranked, 1):
        print(f"{i:>4}  {m['model']:<22} {m['score']:>6.3f} {m['p50']:>8.0f} "
              f"{m['p95']:>8.0f} {m['cost']:>9.4f}  "
              f"{('yes' if m['pareto'] else 'no'):<6} {('in' if m['ok_limits'] else 'out'):<6}")
    print()


def run(args, report):
    rows, names = read_rows(args.csv_path, report)
    if rows is None:
        return
    models = parse_rows(rows, report)
    if not models:
        report.add("FAIL", "no valid rows to rank")
        return

    for m in models:
        m["pareto"] = not any(dominates(o, m) for o in models if o is not m)
        m["ok_limits"] = within_limits(m, args)
    ranked = sorted(models, key=lambda m: (-m["score"], m["cost"], m["p95"]))

    print(f"Results: {args.csv_path}")
    print_table(ranked)
    pareto = [m["model"] for m in ranked if m["pareto"]]
    dominated = [m["model"] for m in ranked if not m["pareto"]]
    print("INFO Pareto-optimal: " + (", ".join(pareto) if pareto else "none"))
    print("INFO dominated: " + (", ".join(dominated) if dominated else "none"))

    count = len(models)
    if count >= 3:
        report.add("OK", f"{count} models compared")
    else:
        report.add("WARN", f"only {count} model(s) compared; use 3 to 5 candidates")

    flagged = [m["model"] for m in models if m["fallback"]]
    if args.fallback:
        fallback = args.fallback
    elif flagged:
        fallback = flagged[0]
        if len(flagged) > 1:
            report.add("WARN", "more than one row is flagged as fallback; name one")
    else:
        fallback = None
    fb = next((m for m in models if m["model"] == fallback), None) if fallback else None
    if fallback is None:
        report.add("WARN", "no fallback named; pass --fallback NAME or set fallback=yes on one row")
    elif fb is None:
        report.add("FAIL", f"fallback '{fallback}' is not a valid model row")
    else:
        report.add("OK", f"fallback named: {fallback}")
        if not fb["ok_limits"]:
            report.add("WARN", f"fallback {fallback} is outside the hard limits")

    limits = []
    if args.min_score is not None:
        limits.append(f"score >= {args.min_score}")
    if args.p95_limit_ms is not None:
        limits.append(f"p95 <= {args.p95_limit_ms:g} ms")
    if args.cost_limit is not None:
        limits.append(f"cost <= {args.cost_limit:g} per 1k")
    if limits:
        report.add("OK", "hard limits: " + "; ".join(limits))
    else:
        report.add("WARN", "no hard limits given; the ranking is on quality only")

    eligible = [m for m in models if m["pareto"] and m["ok_limits"]]
    if eligible:
        chosen = min(eligible, key=lambda m: (m["cost"], -m["score"], m["p95"]))
        print(f"INFO chosen: {chosen['model']} (cheapest Pareto model inside the limits)")
        report.add("OK", f"a Pareto model meets the limits: {chosen['model']}")
    else:
        report.add("FAIL", "no Pareto model meets the limits; relax a limit or add candidates")

    if "context_tokens" in names:
        report.add("OK", "context_tokens recorded")
    else:
        report.add("WARN", "context_tokens column missing; record the longest input and window per model")


def main():
    parser = Parser(description="Rank candidate models from a results CSV.")
    parser.add_argument("csv_path", help="results CSV with model, score, p50_ms, p95_ms, cost_per_1k")
    parser.add_argument("--fallback", help="model name to use as the fallback")
    parser.add_argument("--min-score", type=float, help="hard limit: minimum score, 0 to 1")
    parser.add_argument("--p95-limit-ms", type=float, help="hard limit: maximum p95 latency in ms")
    parser.add_argument("--cost-limit", type=float, help="hard limit: maximum cost per 1k requests")
    args = parser.parse_args()

    report = Report()
    try:
        run(args, report)
    except Exception as exc:  # report the problem; the exit code stays 0
        report.add("FAIL", f"checker error: {exc}")
    report.print_checks()
    print(f"Score: {report.score()}/100")
    return 0


if __name__ == "__main__":
    sys.exit(main())
