---
name: model-picker
description: |
  Picks a language model for one task on evidence: a shared eval set, quality score, p50 and p95 latency, cost per 1k requests and context needs across 3 to 5 candidates.
  Ranks a results CSV, lists the Pareto-optimal models, chooses on the trade-off and names a fallback.
  Use when someone says "which model", "pick a model", "model comparison", "benchmark these models", "should we switch models", "cheaper model for this", or asks for a model choice for a feature.
metadata:
  version: "1.0.0"
---

# Model picker

## Why it exists
Model choices are often made from a leaderboard headline or from the last demo that looked good. Neither says how the model does on your inputs, how long the slowest one per hundred users waits, or what a million requests cost. Running the same eval set through three to five candidates and writing the numbers in one table answers all three questions in an afternoon.

Two facts drive the decision:
- The best model on quality is rarely the best on p95 latency and cost at once. The choice is a trade-off, and the table shows where the trade-off sits.
- Models change. Providers ship new versions, prices move, and prompts drift. A choice is a measurement with a date on it, so it has to be repeated.

## Working rules
- Evidence beats reputation. A model is chosen from a results file that someone can reproduce, not from a public score.
- One eval set, same prompts, same settings for every candidate. A comparison on different inputs is not a comparison.
- Name the success metric and the hard limits before running any model. If the task has no metric, stop and define one.
- Keep numbers in the file: score, p50_ms, p95_ms, cost_per_1k. Words like "fast", "good" or "cheap" do not go in the decision.
- Every chosen model has a named fallback that fails for different reasons.
- Plain words. No em or en dashes in the note or the table.
- Ask at most three questions before a run. If the answers do not come, use stated assumptions for the shortlist only, never for the metric or the limits.

## How to work
1. **Scope gate.** Confirm the task in one sentence, then answer these before any run:
   - Input: one real example of a request, and one output that would be a bad outcome.
   - Reader: who uses the output, and what they do with it next.
   - Cost of a bad output: minutes of rework, a wrong decision, a customer complaint, or a legal exposure.
   - Volume: requests per day and the peak per minute. Cost and latency numbers depend on both.
   - Data rule: where the data may be sent (region, hosting, retention) and which candidates it rules out.
   Confirm that a production eval set and a success metric exist or can be built. If they cannot, ask at most three questions. If the answers do not come, stop and report BLOCKED.
2. **Write the metric and the limits.** One primary metric with a threshold, for example "rubric mean at least 4.0 of 5 on 200 items". Add hard limits: p95 latency, cost per 1k requests, minimum score, context window. Limits filter the candidates; the metric ranks them. See `references/eval-protocol.md`.
3. **Shortlist three to five models.** Include one frontier model, one small model and one open-weights model, and a second model from any tier if one is in use. Read `references/shortlist-and-tradeoffs.md`. Record each model's context window and its input and output prices.
4. **Build the eval set.** 100 to 300 items from real traffic or realistic samples, with the hard cases over-represented. Split into a dev set for prompt tuning and a holdout for the final table. Store the items as a file with an id per item.
5. **Run every candidate on the same set.** Same system prompt, temperature, output token cap and retrieved context. Keep every raw output with its model name, prompt version and date. Send at least 100 timed requests per model for the latency numbers, with a warm-up pass first.
6. **Score and cost the outputs.** Use one grader for all models. If the grader is a model, check it against 30 human labels and report the agreement. Compute cost per 1k requests from measured token counts (see rule 7).
7. **Write the results CSV and run the checker.** Columns: `model,score,p50_ms,p95_ms,cost_per_1k`, plus optional `context_tokens` and `fallback`. Run `python -I scripts/rank_models.py results.csv --fallback NAME --min-score 0.85 --p95-limit-ms 2500 --cost-limit 3.00` with your own limits. Fix every FAIL. Decide each WARN and write down why it stays. Run again until there are no FAILs and the score is at least 90.
8. **Choose on the trade-off.** The checker prints the Pareto-optimal models and the cheapest one inside the limits. Check that choice against the metric threshold and against the reason the feature exists. Write one sentence on what the choice gives up.
9. **Name the fallback.** Pick the next Pareto model that meets the limits and comes from a different provider or tier, so one outage or one price change does not stop the feature. Confirm it inside the same run.
10. **Write the decision note and the re-run trigger.** The note has the table, the chosen model, the fallback, the limits met and the trigger for the next run: a new model in the shortlist tier, a price change, a quality incident, or a fixed date.

## Output spec
- `results.csv`: one row per candidate, with the columns above. Models are named by the team's own labels or the provider's model id, never by a guess. Example:

  ```csv
  model,score,p50_ms,p95_ms,cost_per_1k,context_tokens,fallback
  frontier-b,0.90,1100,2400,2.80,128000,yes
  small-d,0.86,510,1300,0.60,32000,no
  small-c,0.84,420,900,0.35,32000,no
  ```

- `decision.md`: under one page. Use this skeleton:

  ```
  Task and metric: ...           Limits: p95 <= 2,500 ms, cost <= 3.00 per 1k, score >= 0.85
  Shortlist: 5 models, 2 tiers, context gate passed for all
  Chosen: small-d (cheapest Pareto model inside the limits)
  Fallback: frontier-b (different tier, meets all limits)
  Trade-off: 0.04 below frontier-b on the rubric for 1.8x lower p95 and one fifth of the cost
  Re-run when: a new model enters the small tier, or a price moves more than 20 percent
  Checker: python -I scripts/rank_models.py results.csv ... Score: 100/100
  ```

- The results table, chosen model, fallback, limits met, the one-sentence trade-off, the re-run trigger, and the checker command with its output all live in that note.
- Checker output: ranked table, Pareto list, chosen model, OK/WARN/FAIL lines and a score out of 100.
- Status line at the end: DONE, DONE_WITH_CONCERNS or BLOCKED.

## 1. Define the metric before the models
Before: "We will try a few models and see which one feels best."
After: "Metric: rubric score 1 to 5 on 200 items, mean at least 4.0. Limits: p95 under 2,500 ms, cost under 3.00 per 1k requests."

## 2. Hard limits filter, the metric ranks
A candidate that breaks a limit is out, however high its score. Filter first, then rank the rest.
Before: pick the top score, then notice the cost later.
After: rows that fail p95 or cost are marked "out" in the table and cannot be chosen.

## 3. Same prompts, same settings
The system prompt, temperature, output token cap, tool list and retrieved context must match for every model. Any difference is a confound. Record the settings in `decision.md`.
Good: "temperature 0, output cap 800 tokens, same 3 retrieved chunks per item, prompt v12."

## 4. Keep a holdout
Tune prompts on the dev split only. Report the final numbers on the holdout that nobody tuned on. A prompt tuned on the test set makes every candidate look better than it is.
Before: 200 items used for tuning and for the final table.
After: 150 dev items for tuning, 50 holdout items for the final table.

## 5. Shortlist three to five, from more than one tier
Fewer than three models compares two bets. More than five costs time without changing the answer. Always include one small model: it tells you whether the task needs a large model at all.

## 6. Percentiles, not averages
Averages hide the tail. Report p50 for the typical request and p95 for the user who waits longest.
Before: "average latency 800 ms."
After: "p50 780 ms, p95 2,300 ms over 200 timed requests."

## 7. Cost per 1k requests from measured tokens
Use the token counts you measured on your own prompts, not estimates from character counts. Cost per request is input tokens times the input price plus output tokens times the output price. Cost per 1k requests is that average times 1,000.
Worked example: 1,200 input and 300 output tokens on average, input at 2.00 per million and output at 8.00 per million. Per request: 1,200 x 2.00 / 1,000,000 + 300 x 8.00 / 1,000,000 = 0.0024 + 0.0024 = 0.0048. Per 1k requests: 4.80.

## 8. Context needs are a gate, with headroom
Measure the longest real input, including retrieved chunks and tool output, then check it against the window. Keep at least 20 percent of the window free for the output and for growth.
Before: "32k window, should be fine."
After: "Longest input 22k tokens against a 32k window: 31 percent free, passes. A 24k window would fail."

## 9. Name a fallback that fails differently
A fallback from the same provider and tier fails with the same outage and the same price change. Pick the next Pareto model from another provider or another tier that meets the limits. The checker warns when no fallback is named.

## 10. Check the grader before trusting the score
An automatic grader is a measuring tool. Compare it with 30 human labels. If agreement is low, fix the rubric before ranking anything.
Good: "Grader agrees with two reviewers on 27 of 30 items (90 percent). Disagreements were rubric wording, now fixed."

## 11. Keep raw outputs
Store every output with its model, prompt version, settings and date. Without them, the score cannot be recomputed when the rubric changes, and the choice cannot be audited.

## 12. Measure latency where the user waits
Measure from request sent to the last token for batch output, and to the first token for streamed output. Measure from the region where production runs, including network time. Drop the warm-up requests from the stats.

## 13. Pareto before preference
Keep only the models that no other candidate beats on all of score, p95 and cost at once. Choose among those. A model off the Pareto front has no reason to be chosen, unless it is the only one that meets a hard limit.

## 14. Re-run when something changes
Models are replaced, prices change and prompts drift. Re-run the whole table when a new model enters the shortlist tier, when a price changes, after a quality incident and on a fixed date each quarter.
Before: "We chose the model last year."
After: "Re-run on each new model in the shortlist tier and at each quarter end. Last run: this quarter, decision.md dated."

## 15. Write the trade-off in one sentence
The chosen model gives something up. Name it. "Chosen model is 0.04 lower on the rubric than the frontier option and 1,400 ms faster at p95 for one third of the cost."

## 16. Stop when the eval set does not match traffic
A ranking on the wrong inputs is confident and useless. If the eval set was written by the team without a look at real traffic, fix the set before you rank. Say so in the note.

## When not to act
- The task has no measurable output and nobody will grade it. Report that and ask for the metric.
- The request is a demo for a pitch with no production use. A short list of options with their trade-offs is enough, and no benchmark run is needed.
- A single model is required by contract or by policy. Report the constraint and measure only cost, latency and limits.
- The user wants only the public leaderboard number. Explain that public scores were not measured on their task, and offer to run the eval.
- The candidates are the same model at two settings. Test the settings with the same harness and do not frame it as a model choice.

## What to return
- Status line: DONE, DONE_WITH_CONCERNS (name each concern) or BLOCKED (name the missing input). Example: `DONE_WITH_CONCERNS: only 4 candidates; no re-run of the holdout after the prompt fix.`
- The chosen model, the fallback and the limits met, with the numbers from the table.
- The checker score, for example "Score: 92/100", and each WARN kept with one sentence on why.
- Evidence: the command run and the lines it printed, not a summary of them.
- The re-run trigger and the path to `decision.md` and `results.csv`.

## References
- `references/eval-protocol.md`: how to build the eval set, grade outputs, time requests and compute cost, with the run checklist.
- `references/shortlist-and-tradeoffs.md`: the three model tiers, how to pick candidates, a trade-off decision table and a worked example with numbers.
- `scripts/rank_models.py`: dependency-free checker for the results CSV. Run `python -I scripts/rank_models.py results.csv`. Samples are in `scripts/examples/`: `results.sample.csv` scores 100, `results.bad.csv` scores in the 40s.
