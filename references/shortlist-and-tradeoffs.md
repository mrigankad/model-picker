# Shortlist and trade-offs

Use this file to pick the candidates and to choose among the Pareto-optimal models. The tiers are roles, not brands. Name the models by their provider's model id in the real run.

## 1. The three tiers

| Tier | What it buys | What it costs | Put it in the shortlist when |
|---|---|---|---|
| Frontier (large, hosted) | Best quality on hard reasoning, long context, unclear inputs | Highest cost per request, usually the slowest p95, dependence on one provider | The task has hard cases that a smaller model fails in a first try |
| Small (hosted or self-run) | Low cost, low latency, easy to run many calls | Lower quality on hard items, more prompt work | Always. It shows whether the task needs a larger model at all |
| Open-weights (self-hosted or third-party host) | Control over data location, price per token on own hardware, no single-provider outage | Ops work, GPU capacity to size, quality varies by size | Data must stay in your environment, or volume makes self-hosting cheaper |

A shortlist of three to five covers at least two tiers. Three frontier models that differ by two percent on quality tell you little. One small model that is fifteen times cheaper, if it passes the metric, changes the decision.

## 2. How to pick the candidates

1. Start from the hard limits. Remove any model whose context window is below the longest real input plus 20 percent.
2. Remove models that cannot meet the data rule (for example, data must stay in region).
3. From what remains, take the best model in each tier by your team's current knowledge. Do not pick by the newest release only.
4. Add one model you already run in production. It is the baseline the others must beat.
5. Stop at five. Write down the models you dropped and why.

## 3. Trade-off decision table

Read the Pareto list from the checker, then use this table to pick one.

| Situation | Choose | Why |
|---|---|---|
| Several models pass the metric and limits | The cheapest of them, with the best p95 as tie-break | Cost is the only thing that differs once quality is enough |
| Only the frontier model passes the metric | The frontier model, and record the cost in the note | Quality is the requirement; ask whether the metric is too strict |
| The small model passes the metric but misses p95 | Check whether a shorter prompt or a streamed UI closes the gap before dropping it | Latency often moves with output length and context size |
| A cheaper model misses the metric by under 2 points | Re-run on a second dev set before deciding | At 30 to 100 items the gap is often noise |
| Nothing meets the limits | Relax one limit explicitly, with a reason, or split the task | Do not hide the miss by changing the metric after the run |
| Two models tie on metric and cost | Pick the one with the lower p95, then the one with better context headroom | Tail latency and headroom are the usual failure modes |

Write the chosen row and the reason in `decision.md`.

## 4. Worked example

Task: classify and summarise inbound support tickets for a team of 40 agents. Metric: rubric mean at least 4.0 of 5 on 200 holdout tickets. Limits: p95 under 2,500 ms, cost under 3.00 per 1k requests, context at least 32k tokens, longest ticket plus thread 22k tokens.

Shortlist after the context gate: five models, one frontier-a, one frontier-b, one small-c, one small-d and one open-e. Results (from the sample file in `scripts/examples/results.sample.csv`):

| Model | Score | p95 ms | Cost per 1k | Pareto | Limits |
|---|---|---|---|---|---|
| frontier-a | 0.91 | 3,200 | 4.20 | yes | out (p95, cost) |
| frontier-b | 0.90 | 2,400 | 2.80 | yes | in |
| small-d | 0.86 | 1,300 | 0.60 | yes | in |
| small-c | 0.84 | 900 | 0.35 | yes | out (score) |
| open-e | 0.80 | 2,000 | 0.90 | no (dominated by small-d) | out (score) |

Reading it:
- frontier-a has the top score but fails two limits. Out.
- open-e is dominated: small-d has a higher score, a lower p95 and a lower cost. Drop it from the choice, and say why in the note.
- small-c is cheapest and fastest but misses the score limit. Out, unless the score limit moves, which needs a reason written down.
- Inside the limits, small-d is the cheapest Pareto model. It is chosen. Its trade-off: 0.04 below frontier-b on the rubric in exchange for about 1.8 times lower p95 (1,300 ms against 2,400 ms) and about one fifth of the cost.
- Fallback: frontier-b. It meets all limits and comes from a different tier, so a small-tier problem does not stop the feature.

Re-run trigger: a new model enters the small tier, or the price of small-d changes by more than 20 percent.

## 5. Common mistakes in the shortlist

- Five models from one provider. A shortlist should test the market, not one vendor's range.
- A baseline missing from the table. The current production model must be in the run, or nobody knows what the change buys.
- Picking the cheapest model without checking the context window. Long inputs fail at the edge, not in the average.
- A fallback that is the same model at a lower setting. It fails with the same outage.
- Reporting the frontier model's score as the target for the small model. Set the metric from the feature's need, not from the best model.
