# Efficiency & scaling (generated — do not edit)

Axis: **tokens (input + output)**. Mark on the final figure where accuracy plateaus.

| run | tokens (input + output) | mean score | tag |
|---|---|---|---|
| `alexandria-20261210-161626` | 4,809 | 0.000 | — |
| `alexandria-20261210-162157` | 165,876 | 0.000 | +first-measured |
| `alexandria-20261210-161706` | 379,483 | 0.000 | — |

- Plateau: **0.000**, first reached by `alexandria-20261210-161626` at 4,809 tokens.
- Headroom: **1.000** of the 1.0 scale is still unclaimed.
- Every run above the plateau is paying for nothing; every run left of it is leaving score on the table. A harness improvement should move the whole curve, not one point.

Figure: `docs/writeup/figures/score-vs-cost.svg` (regenerate with `./x figures`; polish from `data/*.csv` if needed).
