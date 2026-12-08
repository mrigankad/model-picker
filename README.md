<p align="center"><img src="assets/logo.png" width="88" alt="model-picker logo"></p>
<h1 align="center">model-picker</h1>
<p align="center">Picks an LLM on evidence: the same eval on 3 to 5 models, ranked on quality, p95 latency and cost, with a fallback.</p>
<p align="center"><a href="https://github.com/mrigankad/model-picker/releases"><img src="https://img.shields.io/github/v/release/mrigankad/model-picker?color=111111&label=release" alt="release"></a> <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-111111" alt="MIT"></a> <img src="https://img.shields.io/badge/python-3.8%2B-111111?logo=python&logoColor=white" alt="python"> <img src="https://img.shields.io/badge/Claude%20Code-skill-111111?logo=anthropic&logoColor=white" alt="Claude Code skill"></p>
<p align="center"><img src="assets/hero.png" alt="model-picker"></p>
## What it does
Picks a language model for one task on evidence: a shared eval set, quality score, p50 and p95 latency, cost per 1k requests and context needs across 3 to 5 candidates. Ranks a results CSV, lists the Pareto-optimal models, chooses on the trade-off and names a fallback. Use when someone says "which model", "pick a model", "model comparison", "benchmark these models", "should we switch models", "cheaper model for this", or asks for a model choice for a feature.

## How it works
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

## Install
```sh
git clone https://github.com/mrigankad/model-picker ~/.claude/skills/model-picker
```
Restart Claude Code, then ask for it by name or run `/model-picker`.

## Check the output
Every run ends with a checker pass. You can also run it yourself, no dependencies:
```sh
python scripts/rank_models.py scripts/examples/results.bad.csv
```

## The rules (16)
| # | Rule |
|---|---|
| 1 | Define the metric before the models |
| 2 | Hard limits filter, the metric ranks |
| 3 | Same prompts, same settings |
| 4 | Keep a holdout |
| 5 | Shortlist three to five, from more than one tier |
| 6 | Percentiles, not averages |
| 7 | Cost per 1k requests from measured tokens |
| 8 | Context needs are a gate, with headroom |
| 9 | Name a fallback that fails differently |
| 10 | Check the grader before trusting the score |
| 11 | Keep raw outputs |
| 12 | Measure latency where the user waits |
| 13 | Pareto before preference |
| 14 | Re-run when something changes |
| 15 | Write the trade-off in one sentence |
| 16 | Stop when the eval set does not match traffic |

Full rules with examples are in [SKILL.md](SKILL.md).

## Repo layout
| Path | What |
|---|---|
| `SKILL.md` | the skill Claude loads |
| `references/eval-protocol.md` | eval protocol |
| `references/shortlist-and-tradeoffs.md` | shortlist and tradeoffs |
| `scripts/rank_models.py` | output checker |

## Part of a set
One of a family of Claude Code skills that ship with a checker and a designed README. See also [humanize](https://github.com/mrigankad/humanize).

## Contributing
See [CONTRIBUTING.md](CONTRIBUTING.md).

## License
[MIT](LICENSE)
