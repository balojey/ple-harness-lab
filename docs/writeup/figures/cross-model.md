# Cross-model comparison (generated — do not edit)

| task | gpt-oss-120b | openai-compatible/deepseek-v3.2 | openai-compatible/kimi-k3.1 | openai-compatible/nova-2-lite | spread |
|---|---|---|---|---|---|
| `data-center-site-model` | — | 0.00 | 1.00 | — | 1.00 |
| `foundation-strategy` | 0.00 | — | 0.34 | — | 0.34 |
| `heat-rejection-life-cycle-cost` | — | — | 0.36 | — | 0.00 |
| `les-mesh-resolution` | — | — | 0.30 | — | 0.00 |
| `solar-supplemental-review` | — | — | 0.87 | — | 0.00 |
| `wind-diaphragm-shear` | 0.00 | — | 0.25 | 0.00 | 0.25 |

| model | mean | tokens in/out | cost |
|---|---|---|---|
| gpt-oss-120b | **0.000** | 154334/11542 | — |
| openai-compatible/deepseek-v3.2 | **0.000** | 1142093/47597 | — |
| openai-compatible/kimi-k3.1 | **0.520** | 998600521/1611260 | — |
| openai-compatible/nova-2-lite | **0.000** | 1292282/66756 | — |

Read the `spread` column: tasks where one model wins big are the ones your harness is not making model-independent. Tasks both score 0 on are harness problems, not model problems.

Note: the runs compared different task counts (gpt-oss-120b: 2, deepseek-v3.2: 1, kimi-k3.1: 6, nova-2-lite: 1); a task missing from one model shows as —.
