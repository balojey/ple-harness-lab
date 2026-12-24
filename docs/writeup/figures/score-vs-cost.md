# Efficiency & scaling (generated — do not edit)

Axis: **tokens (input + output)**. Mark on the final figure where accuracy plateaus.

| run | tokens (input + output) | mean score | tag |
|---|---|---|---|
| `alexandria-20261210-161626` | 4,809 | 0.000 | — |
| `alexandria-20261210-162157` | 165,876 | 0.000 | +first-measured |
| `alexandria-20261210-161706` | 379,483 | 0.000 | — |
| `alexandria-kimi-k3-1-20261215-163318` | 1,030,408 | 0.000 | +baseline-8 |
| `alexandria-deepseek-v3-2-20261217-110923` | 1,189,690 | 0.000 | +deepseek-v3.2-baseline |
| `alexandria-deepseek-v3-2-20261217-103346` | 1,202,203 | 0.000 | +deepseek-v3.2-baseline |
| `alexandria-nova-2-lite-20261217-114449` | 1,359,038 | 0.000 | +nova-2-lite-pilot |
| `alexandria-kimi-k3-1-20261215-174109` | 2,157,925 | 0.317 | +baseline-8 |
| `alexandria-deepseek-v3-2-20261217-101056` | 2,283,956 | 0.011 | +deepseek-v3.2-baseline |
| `alexandria-kimi-k3-1-20261210-171348` | 2,767,999 | 0.000 | — |
| `alexandria-deepseek-v3-2-20261217-110837` | 2,814,162 | 0.024 | +deepseek-v3.2-baseline |
| `alexandria-kimi-k3-1-20261215-153243` | 2,863,370 | 0.247 | +baseline-8 |
| `alexandria-deepseek-v3-2-20261217-101056-2` | 3,228,350 | 0.091 | +deepseek-v3.2-baseline |
| `alexandria-kimi-k3-1-20261215-164202` | 3,408,353 | 0.000 | +baseline-8 |
| `alexandria-kimi-k3-1-20261216-121855` | 3,917,056 | 0.329 | +v4-audit-pass |
| `alexandria-deepseek-v3-2-20261217-103010` | 4,852,318 | 0.000 | +deepseek-v3.2-baseline |
| `alexandria-kimi-k3-1-20261216-135331` | 5,251,960 | 0.286 | +v4-audit-pass |
| `alexandria-kimi-k3-1-20261215-171607` | 5,366,000 | 0.000 | +baseline-8 |
| `alexandria-deepseek-v3-2-20261217-104851` | 5,414,188 | 0.013 | +deepseek-v3.2-baseline |
| `alexandria-kimi-k3-1-20261215-161428` | 5,489,285 | 0.000 | +baseline-8 |
| `alexandria-kimi-k3-1-20261216-122143` | 5,639,798 | 1.000 | +v4-audit-pass |
| `alexandria-kimi-k3-1-20261220-194036-2` | 6,373,088 | 0.571 | +v16-generalization |
| `alexandria-deepseek-v3-2-20261217-104138` | 6,934,446 | 0.000 | +deepseek-v3.2-baseline |
| `alexandria-kimi-k3-1-20261220-194036` | 7,019,395 | 1.000 | +v16-generalization |
| `alexandria-kimi-k3-1-20261215-123714` | 7,494,262 | 0.154 | +baseline-8 |
| `alexandria-kimi-k3-1-20261211-163749` | 9,086,043 | 0.000 | — |
| `alexandria-kimi-k3-1-20261216-111821` | 11,661,988 | 0.057 | +v4-audit-pass |
| `alexandria-kimi-k3-1-20261215-235911` | 11,920,804 | 0.094 | +v3-all-families |
| `alexandria-kimi-k3-1-20261220-234021-2` | 13,657,547 | 0.512 | +v16-generalization |
| `alexandria-kimi-k3-1-20261216-004813` | 14,233,347 | 0.257 | +v4-audit-pass |
| `alexandria-kimi-k3-1-20261220-234021` | 16,031,655 | 0.258 | +v16-generalization |
| `alexandria-kimi-k3-1-20261214-095331` | 16,074,601 | 0.065 | +v2-early-write |
| `alexandria-kimi-k3-1-20261216-110429` | 16,114,301 | 0.000 | +v4-audit-pass |
| `alexandria-kimi-k3-1-20261215-163923` | 16,507,499 | 0.771 | +baseline-8 |
| `alexandria-kimi-k3-1-20261216-014343` | 16,541,669 | 0.198 | — |
| `alexandria-kimi-k3-1-20261216-162000` | 20,815,140 | 0.186 | +v7-aws-limits |
| `alexandria-kimi-k3-1-20261217-152422` | 22,488,245 | 0.192 | +v12-integrity-guard |
| `alexandria-kimi-k3-1-20261215-150421` | 24,574,413 | 0.193 | +baseline-8 |
| `alexandria-kimi-k3-1-20261211-102748` | 25,546,036 | 0.222 | — |
| `alexandria-kimi-k3-1-20261217-121443` | 25,931,233 | 0.162 | +v9-targeted-audit |
| `alexandria-kimi-k3-1-20261217-131706` | 27,647,682 | 0.222 | +v10-double-audit |
| `alexandria-kimi-k3-1-20261216-182955` | 27,751,091 | 0.149 | +v8-conformance-audit |
| `alexandria-kimi-k3-1-20261217-141428` | 28,484,703 | 0.260 | +v11-integrity-pass |
| `alexandria-kimi-k3-1-20261223-122743` | 33,676,225 | 0.656 | +v21-freeze-solar-les |
| `alexandria-kimi-k3-1-20261216-090630-2` | 35,824,037 | 0.267 | +v4-audit-pass |
| `alexandria-kimi-k3-1-20261218-144256` | 36,644,219 | 0.197 | +v18-footprint-normal |
| `alexandria-kimi-k3-1-20261218-093813` | 38,436,107 | 0.217 | +v14-geometry-pass |
| `alexandria-kimi-k3-1-20261218-115349` | 39,557,481 | 0.265 | +v16-analysis-pass |
| `alexandria-kimi-k3-1-20261216-090630` | 39,982,386 | 0.763 | +v4-audit-pass |
| `alexandria-kimi-k3-1-20261217-155646` | 43,180,627 | 0.233 | +v13-post-integrity-audit |
| `alexandria-kimi-k3-1-20261218-105640` | 45,115,170 | 0.192 | +v15-constrained-geometry |
| `alexandria-kimi-k3-1-20261218-133657` | 45,121,653 | 0.203 | +v17-design-pass |
| `alexandria-kimi-k3-1-20261221-085955` | 46,844,571 | 0.849 | +v19-generalization |
| `alexandria-kimi-k3-1-20261223-145727` | 67,603,468 | 0.271 | +v21-freeze-roof |
| `alexandria-kimi-k3-1-20261221-222343` | 83,447,178 | 0.271 | +v23-uplift-governing |
| `alexandria-kimi-k3-1-20261223-132448` | 89,102,265 | 0.677 | +v21-freeze-dc-lv |
| `alexandria-kimi-k3-1-20261222-085852` | 89,539,326 | 0.329 | +v24-narrow-repair |
| `alexandria-kimi-k3-1-20261221-165901` | 93,978,744 | 0.314 | +v22-chord-uplift |
| `alexandria-kimi-k3-1-20261216-162000-2` | 101,427,033 | 0.353 | +v7-aws-limits |
| `alexandria-kimi-k3-1-20261221-143928` | 108,704,241 | 0.343 | +v21-definition-check |
| `alexandria-kimi-k3-1-20261222-112943` | 109,062,182 | 0.420 | +v21-foundation-baseline |
| `alexandria-kimi-k3-1-20261218-164632-2` | 111,489,608 | 0.236 | +v16-generalization |
| `alexandria-kimi-k3-1-20261223-094355` | 143,791,293 | 0.267 | +v21-freeze-wind-heat |
| `alexandria-kimi-k3-1-20261221-085953` | 175,652,604 | 0.336 | +v19-generalization |
| `alexandria-kimi-k3-1-20261222-125919` | 325,444,258 | 0.331 | +v25-exhaustive-opt |
| `alexandria-kimi-k3-1-20261218-164632` | 441,431,585 | 0.336 | +v16-generalization |
| `alexandria-kimi-k3-1-20261223-155820` | 1,000,211,781 | 0.520 | +v19-generalization-6 |

- Plateau: **1.000**, first reached by `alexandria-kimi-k3-1-20261216-122143` at 5,639,798 tokens.
- Headroom: **0.000** of the 1.0 scale is still unclaimed.
- Every run above the plateau is paying for nothing; every run left of it is leaving score on the table. A harness improvement should move the whole curve, not one point.

Figure: `docs/writeup/figures/score-vs-cost.svg` (regenerate with `./x figures`; polish from `data/*.csv` if needed).
