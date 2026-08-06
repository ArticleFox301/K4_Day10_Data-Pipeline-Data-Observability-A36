# Evidence report: data corruption impact on RAG

> Valid comparison requires the same evaluation set, retrieval top-k, embedding model and LLM settings in all three states.

## RAG metric comparison

| Metric | Baseline | Corrupted | Repaired | Corruption delta | Recovery |
|---|---:|---:|---:|---:|---:|
| `retrieval_hit_rate` | 1.0000 | 0.8750 | 1.0000 | -0.1250 | 0.1250 |
| `mean_token_f1` | 1.0000 | 0.7674 | 1.0000 | -0.2326 | 0.2326 |
| `judge_accuracy` | 1.0000 | 0.7639 | 1.0000 | -0.2361 | 0.2361 |
| `mean_judge_score` | 5 | 4.0556 | 5 | -0.9444 | 0.9444 |

## Observable data signals

| State | Rows | Quality checks | Stale rows | Invalid timestamps | Fresh? |
|---|---:|---:|---:|---:|---|
| Corrupted | 23 | 5/10 | 3 | 0 | no |
| Repaired | 24 | 10/10 | 0 | 0 | yes |

## Evidence-based conclusion

- Corruption changed retrieval hit rate by **-0.1250**; repair changed it from corrupted by **+0.1250**.
- Treat association as causal only when all three runs use the identical test-set artifact and configuration.
- Inspect per-question answer artifacts to connect each missing/duplicated/stale document to retrieval misses and answer degradation.
