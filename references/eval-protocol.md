# Eval protocol for model choice

Use this file when you build the eval set, grade outputs, time requests and compute cost. The same protocol runs for every candidate. Keep the run log next to `results.csv`.

## 1. Build the eval set

| Step | What to do | Done when |
|---|---|---|
| Sample real inputs | Take 300 to 500 real requests from logs or a pilot, anonymised. If no traffic exists, write 100 to 200 realistic items with a domain expert. | The set has a source note: "logs from weeks 1 to 4" or "written by the product owner on [date]". |
| Tag the hard cases | Tag items that are long, ambiguous, multilingual, adversarial or rare. Aim for 30 percent hard items if the real traffic has them. | Each item has a tag column. |
| Write the gold answer | For each item, the expected output or a rubric. Exact answers for extraction and classification. A rubric with 3 to 5 criteria for open generation. | Two people agree on 20 random gold answers. |
| Split | 75 percent dev, 25 percent holdout. Stratify by tag so both splits have the hard cases. | Holdout is never opened during prompt tuning. |
| Freeze | Save the set as a file with ids and a version number. Any change bumps the version. | The run log names the version. |

Item format (JSON Lines), one item per line:

```json
{"id": "q-0142", "tag": "long", "input": "...", "gold": "...", "rubric": ["cites the clause number", "no invented dates"]}
```

## 2. Grade the outputs

- Exact match or field match for extraction and classification. Report accuracy and the per-tag breakdown.
- Rubric for open output. Each criterion is pass or fail, scored 0 or 1, and the item score is the mean of its criteria. Report the mean over items.
- A model grader is allowed when exact grading is not possible. Before using it, label 30 items by hand, run the grader on the same 30, and report the agreement. Below 80 percent agreement, rewrite the rubric.
- Blind the grader to the model name. Shuffle the order of candidate outputs when grading side by side.
- Refusals and empty outputs score 0 unless the task asks for a refusal. Count them and report the refusal rate.

## 3. Time the requests

1. Warm-up: send 10 requests per model and drop them.
2. Timed run: at least 100 requests per model. Use the production region and the production client library.
3. Concurrency: run at the concurrency you expect at peak, and say what it is. Latency at concurrency 1 is not the number a user feels at peak.
4. Record per request: start time, first-token time, end time, status code, output tokens.
5. Compute p50 and p95 from end-to-end time for batch output, and report time to first token as its own column when the UI streams.

Percentile method: sort the timings, take the value at rank ceil(0.95 n). With 100 requests, p95 is the 95th value. Do not report p95 from fewer than 100 samples. Say the sample size next to the number.

## 4. Compute cost per 1k requests

```
cost_per_request = (avg_input_tokens * input_price_per_token) + (avg_output_tokens * output_price_per_token)
cost_per_1k      = cost_per_request * 1000
```

- Use measured token counts from the provider's usage fields on the timed run, not character estimates.
- Include retrieved context and system prompt in input tokens. They are billed.
- Include retries. A retry that doubles the call doubles the cost of that request.
- Prices come from the provider's price page on the run date. Write the date and the prices in `decision.md`. Prices change and the table goes stale.
- Count any batch or cache discount only if the production path uses it.

## 5. Run checklist

- [ ] Eval set version and split recorded
- [ ] Prompt version and settings recorded (temperature, output cap, tools, context)
- [ ] Same settings for every candidate
- [ ] Raw outputs saved with model name and timestamp
- [ ] Grader checked against 30 human labels (if model-graded)
- [ ] At least 100 timed requests per model after warm-up
- [ ] Token counts from usage fields
- [ ] Prices and their date written down
- [ ] `results.csv` written, checker run, FAIL lines fixed
- [ ] Holdout numbers reported, not dev numbers

## 6. Common ways the run goes wrong

- Different system prompts for different models, because one was tuned and the others were not. Fix: tune one prompt on dev for every model, or tune per model and say so.
- Latency measured from a laptop on a home network. Fix: measure from the production region.
- The fallback is never run. Fix: run the fallback through the same set, like any candidate.
- Scores reported to three decimals on 30 items. Fix: report the item count, and treat a gap under about 5 points on 30 items as noise.
