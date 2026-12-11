# Model mapping: the 11 eligible models ↔ what this Bedrock account can run

The eligible set is **exactly 11**, from the competition overview: *"bringing the
total to 11 supported models."* Eligibility is not "any Google Cloud model", and
it is not "any model with similar weights". Anything outside these 11 cannot be
declared, so it cannot be submitted.

Probed 2026-12-11 against account `800762439770` (us-east-1):
`bedrock:ListFoundationModels` plus a one-token `Converse` per candidate.

## The 11, filtered by "can we run its own weights here?"

| # | Eligible `model_api` | Bedrock twin (same weights) | Access | Verdict |
|---|---|---|---|---|
| 1 | `gemini-4-argon` | none — Google models are not on Bedrock | — | ❌ not runnable |
| 2 | `gemini-4-carbon` | none | — | ❌ not runnable |
| 3 | `gemini-4-neon` | none | — | ❌ not runnable |
| 4 | `gemini-4-hydrogen` | none | — | ❌ not runnable |
| 5 | `gemini-3.8-flash` | none | — | ❌ not runnable |
| 6 | `gemini-3.1-pro-preview` | none | — | ❌ not runnable |
| 7 | `claude-opus-5-5` | `anthropic.claude-opus-5-5` | **denied** (needs Anthropic's use-case agreement) | ⚠️ runnable *if* the form is done |
| 8 | `gpt-oss-120b` | `openai.gpt-oss-120b-1:0` | ✅ works | ✅ **runnable now** |
| 9 | `glm-5.2` | none — only `zai.glm-5` (works), 5.3/5.4 denied | — | ❌ no exact weights |
| 10 | `gemma-4-26b` | none — only `google.gemma-3-27b-it` | — | ❌ no exact weights |
| 11 | `llama-4-maverick` | `us.meta.llama4-maverick-...` | **denied** (provider marks it legacy) | ❌ not runnable |

**Result: 1 of 11 is eligible and runnable today. 2 if the Anthropic form is
completed.**

## What that means

- **The submission is `gpt-oss-120b` or `claude-opus-5-5`.** Nothing else. The
  other nine are either absent from Bedrock or present only at a different
  version, and a different version cannot reproduce artifacts the evaluator
  re-runs with the declared model.
- **`deepseek-v3.2`, `qwen3-next-80b`, `kimi-k2-thinking`, `minimax-m2` are not
  eligible**, even though their exact weights run here. They appear only in the
  organisers' `submission-template` documentation, which contradicts the kit and
  the overview (D004). They are development tools, not candidates.
- **Capability proxy, not substitution.** A strong ineligible model tells us what
  a strong model does with our harness — useful for building the harness — but
  its scores are not submittable and do not transfer by weight.
- **Two testing stand-ins exist for eligible models that we cannot run**: `glm-5`
  for `glm-5.2`, `gemma-3-27b` for `gemma-4-26b`. Same family, different
  checkpoint, so any score from them is weak evidence about the declared model.

## The two endgames

| Endgame | Declared model | Cost | Reference score | Blocker |
|---|---|---|---|---|
| **A** | `gpt-oss-120b` | $0 | not on the reference table; we measured 0.000 with the template harness | none — works today |
| **B** | `claude-opus-5-5` | $0 (Bedrock credits, once enabled) | **0.483**, second best overall | the Anthropic use-case form |

Endgame B is the only route to a top-tier submission, and the form is a short
questions-and-answers step about intended use. The honest answer — evaluation of
agent harnesses on engineering benchmarks — is exactly what this is.
