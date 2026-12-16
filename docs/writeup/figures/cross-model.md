# Cross-model comparison (generated — do not edit)

| task | gpt-oss-120b | openai-compatible/kimi-k3.1 | spread |
|---|---|---|---|
| `foundation-strategy` | 0.00 | — | 0.00 |
| `solar-supplemental-review` | — | 0.29 | 0.00 |
| `wind-diaphragm-shear` | 0.00 | — | 0.00 |

| model | mean | tokens in/out | cost |
|---|---|---|---|
| gpt-oss-120b | **0.000** | 154334/11542 | — |
| openai-compatible/kimi-k3.1 | **0.286** | 5158857/93103 | — |

Read the `spread` column: tasks where one model wins big are the ones your harness is not making model-independent. Tasks both score 0 on are harness problems, not model problems.

Note: the runs compared different task counts (gpt-oss-120b: 2, kimi-k3.1: 1); a task missing from one model shows as —.
