# Contributing

## Changing a check
1. Edit the check in `scripts/rank_models.py`. Each check gives one status: OK, WARN or FAIL.
2. Update the matching rule in `SKILL.md` and the table in `references/eval-protocol.md` if the column meaning changed.
3. Run the checker on both samples. The sample must still score 100 and the bad sample must still fail.

## Adding a column
Add it to `REQUIRED` only if every results file must have it. Optional columns are read with `row.get`. Document the unit in the checker docstring.

## Testing
```sh
python -I scripts/rank_models.py scripts/examples/results.sample.csv --fallback frontier-b --min-score 0.85 --p95-limit-ms 2500 --cost-limit 3.00
python -I scripts/rank_models.py scripts/examples/results.bad.csv
```

## Style
Plain words. No em or en dashes in skill text, examples or the checker's messages. Keep checker output to ASCII so it prints on any console. Examples are invented and name no company or person.
