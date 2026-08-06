# Evidence report: data corruption impact on RAG

> Valid comparison requires the same evaluation set, retrieval top-k, embedding model and LLM settings in all three states.

## RAG metric comparison

| Metric | Baseline | Corrupted | Repaired | Corruption delta | Recovery |
|---|---:|---:|---:|---:|---:|
| `retrieval_hit_rate` | 1.0000 | 0.6250 | 1.0000 | -0.3750 | 0.3750 |
| `mean_token_f1` | 1.0000 | 0.5104 | 1.0000 | -0.4896 | 0.4896 |
| `judge_accuracy` | 1.0000 | 0.5000 | 1.0000 | -0.5000 | 0.5000 |
| `mean_judge_score` | 5 | 3.0833 | 5 | -1.9167 | 1.9167 |

## Observable data signals

| State | Rows | Quality checks | Stale rows | Invalid timestamps | Fresh? |
|---|---:|---:|---:|---:|---|
| Corrupted | 23 | 5/10 | 3 | 0 | no |
| Repaired | 24 | 10/10 | 0 | 0 | yes |

## Evidence-based conclusion

- Corruption changed retrieval hit rate by **-0.3750**; repair changed it from corrupted by **+0.3750**.
- Treat association as causal only when all three runs use the identical test-set artifact and configuration.
- Inspect per-question answer artifacts to connect each missing/duplicated/stale document to retrieval misses and answer degradation.
