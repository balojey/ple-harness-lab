# Efficiency & scaling (generated — do not edit)

Axis: **tokens (input + output)**. Mark on the final figure where accuracy plateaus.

| run | tokens (input + output) | mean score | tag |
|---|---|---|---|
| `alexandria-20261210-161626` | 4,809 | 0.000 | — |
| `alexandria-20261210-162157` | 165,876 | 0.000 | +first-measured |
| `alexandria-20261210-161706` | 379,483 | 0.000 | — |
| `alexandria-kimi-k3-1-20261210-171348` | 2,767,999 | 0.000 | — |
| `alexandria-kimi-k3-1-20261215-123714` | 7,494,262 | 0.154 | — |
| `alexandria-kimi-k3-1-20261211-163749` | 9,086,043 | 0.000 | — |
| `alexandria-kimi-k3-1-20261214-095331` | 16,074,601 | 0.065 | +v2-early-write |
| `alexandria-kimi-k3-1-20261211-102748` | 25,546,036 | 0.222 | — |

- Plateau: **0.222**, first reached by `alexandria-kimi-k3-1-20261211-102748` at 25,546,036 tokens.
- Headroom: **0.778** of the 1.0 scale is still unclaimed.
- Every run above the plateau is paying for nothing; every run left of it is leaving score on the table. A harness improvement should move the whole curve, not one point.

Figure: `docs/writeup/figures/score-vs-cost.svg` (regenerate with `./x figures`; polish from `data/*.csv` if needed).
