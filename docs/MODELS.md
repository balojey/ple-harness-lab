# Model mapping: sponsored roster ↔ Bedrock account

Probed 2026-12-11 against account `800762439770` (us-east-1) with
`bedrock:ListFoundationModels` plus a one-token `Converse` call per candidate.

**The rule this table exists to serve.** The competition requires one
`model_api: google-cloud/<id>` in `submission.yaml`, and Stage 2 re-runs a random
dev sample live *with that model* against your committed `artifacts/`. So a
declared model is only safe if we can run **its own weights** locally and produce
reproducible artifacts. A "similar" model does not launder the declaration.

## Exact weights — defensible

| Sponsored id | Bedrock model | Access | On which roster |
|---|---|---|---|
| `google-cloud/gpt-oss-120b` | `openai.gpt-oss-120b-1:0` | ✅ works | kit's 11 **and** template's 13 |
| `google-cloud/deepseek-v3.2` | `deepseek.v3.2` | ✅ works | template's 13 only |
| `google-cloud/qwen3-next-80b` | `qwen.qwen3-next-80b-a3b` | ✅ works | template's 13 only |
| `google-cloud/kimi-k2-thinking` | `moonshot.kimi-k2-thinking` | ✅ works | template's 13 only |
| `google-cloud/minimax-m2` | `minimax.minimax-m2` | ✅ works | template's 13 only |
| `google-cloud/claude-opus-5-5` | `anthropic.claude-opus-5-5` | listed; Anthropic use-case form | kit's 11 |

The last row matters most: Opus 5.5 scores **0.483** on the reference leaderboard
and its exact weights are on this account. The only blocker is the Anthropic
questionnaire.

## Same family, different version — weak evidence, not safe

| Sponsored id | Closest on Bedrock | Verdict |
|---|---|---|
| `glm-5.2` | `zai.glm-5` ✅ (5.3 / 5.4 denied) | different version |
| `gemma-4-26b` | `google.gemma-3-27b-it` ✅ | different generation |
| `qwen3-coder-480b` | `qwen.qwen3-coder-next`, `qwen3-coder-30b` ✅ | different models |

## No equivalent

`gemini-4-argon`, `gemini-4-carbon`, `gemini-4-neon`, `gemini-4-hydrogen`,
`gemini-3.8-flash`, `gemini-3.1-pro-preview` — Google models are not on Bedrock.
`llama-4-maverick` — listed, but the account is denied (provider marks it legacy).

## Consequences

1. **Six defensible models, not two.** gpt-oss-120b was never the only option; it
   was the only one on the kit's 11-model list that also runs here.
2. **Four of them are only defensible if the portal accepts the template's
   13-model roster**, which the local kit rejects (D004). That is testable: a
   submission that fails validation before `running` returns its slot, so one
   attempt with `google-cloud/deepseek-v3.2` settles it at low cost — but only
   once the entry is otherwise ready.
3. **Do not interpolate across vendors.** Kimi K3.1 is Moonshot's model; Gemini
   3.1 is Google's. Similar version numbers are coincidence, not equivalence.
4. **Development models remain free of this constraint.** Any Bedrock model may
   be used to build and measure the harness; only the final declared model must
   be able to reproduce the artifacts.
