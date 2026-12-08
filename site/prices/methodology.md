# How the price tables are built

Prices fetched 2026-12-08T02:02:53Z, data version 7f143ba933014a44. 78 models, 28 providers, 636 ranked listings, 383 listings unmatched.

## Sources

- models.dev (MIT): https://models.dev/api.json
- BlockRun model feed: https://api.blockrun.ai/v1/models (BlockRun runs this site; one row, never pinned)

## Scope

Open-weight chat models: DeepSeek, Kimi, GLM, Qwen, MiniMax, gpt-oss, Gemma, Llama, Nemotron. Page when at least 3 providers list a paid price.

## Matching rules

1. A listing attaches to a model by models.dev's canonical_model_id when present.
2. Otherwise by exact id: lowercase the provider's model id and keep the part after the last '/'; it must equal the canonical model's id the same way. Fireworks ids read '5p3' as '5.3'.
3. A tail shared by two canonical models matches neither.
4. One listing per provider per model: the listing whose id matches exactly; if none, the provider's listings are used only when they all carry the same price; otherwise none is used.
5. $0 listings are free tiers: listed with a Free badge and on /prices/free/ (any open-weight chat model), never ranked against paid rows. BlockRun's free models are listed under BlockRun's own id when they do not match a models.dev model exactly.
6. Listings with no price and anything named uncensored/abliterated are not used. Everything not attached is in /prices.json under 'unmatched' with a reason code, never on a page.
7. Different checkpoints are different models (DeepSeek V4.1 Flash and V4.1 Flash 1017 are two pages).
8. Base price only: long-context surcharges and regional variants are not blended in.

## Blended price

`blended = (input% x input price + cacheRead% x cache-read price + output% x output price) / 100`

- Chat 75/0/25
- Coding 20/70/10
- Long output 35/0/65 (input / cache read / output %)

Competition ranking on blended price (ties share a rank). Presets that need a cache-read price leave providers without one unranked. 'Cheapest' marks rank 1 only, computed at build time.

## Notes on providers

- Hugging Face routes language-model requests through OpenRouter (since 2026-11-16), so their listed prices can be identical. Both rows are kept.
- China-region official sites (Alibaba Cloud China, Moonshot AI China, MiniMax China, SiliconFlow China, Zhipu AI bigmodel.cn) are kept and labelled 'China region'. Prices are in USD as models.dev lists them.
- AI/ML API: where it ranks first on DeepSeek models (V4.1 Flash, V4 Pro, V4 Flash Vision Exp), its own pricing page (https://aimlapi.com/ai-ml-api-pricing) was checked on 2026-12-08 and matches models.dev, so the rows are kept. None were excluded as unverifiable.

## BlockRun aliases

Attached only when BlockRun's own feed or docs name the upstream unambiguously. JSON: https://savingrabbit.com/prices/aliases.json

| BlockRun id | Attached to | Justification |
|---|---|---|
| `deepseek/deepseek-chat` | `deepseek/deepseek-v4.1-flash` | BlockRun's feed names it 'DeepSeek Chat (V4.1 Flash)' and lists the same prices as deepseek/deepseek-v4.1-flash. (https://api.blockrun.ai/v1/models) |
| `deepseek/deepseek-reasoner` | `deepseek/deepseek-v4.1-flash` | BlockRun's feed names it 'DeepSeek Reasoner (V4.1 Flash)' and lists the same prices as deepseek/deepseek-v4.1-flash. (https://api.blockrun.ai/v1/models) |
| `nvidia/nemotron-3-ultra-550b` | `nvidia/nemotron-3-ultra-550b-a55b` | blockrun.ai/free describes it as Nemotron 3 Ultra 550B, 550B total / 55B active, which is the a55b checkpoint; models.dev has one Nemotron 3 Ultra 550B. (https://blockrun.ai/free) |

Not attached:
- `nvidia/nemotron-3-super-120b`: The id says Nemotron 3; BlockRun's feed and docs say Nemotron 3.5 Super 120B with image input. models.dev has nemotron-3-super-120b-a12b, nemotron-3.5-super-120b-a12b and nemotron-3.5-super-vl-120b-a12b, so the upstream is not unambiguous.
- `nvidia/nemotron-3.5-bolt`: BlockRun lists 131,072 tokens of context and image input; models.dev's only Bolt, nemotron-3.5-bolt-e4b, lists 65,536 tokens and text only. The evidence does not show they are the same model.
- `moonshot/kimi-k3.1-pro-fast`: models.dev has no 'fast' Kimi K3.1 Pro; kimi-k3.1-pro-highspeed is a different name, so the upstream is not unambiguous.

## Providers

Included: DeepSeek, Moonshot AI, Moonshot AI (China), Z.AI, Zhipu AI, Alibaba Cloud, Alibaba Cloud (China), MiniMax, MiniMax (China), Google AI Studio, Meta, NVIDIA, OpenRouter, Together AI, DeepInfra, Fireworks AI, Novita AI, SiliconFlow, SiliconFlow (China), Groq, Baseten, Vercel AI Gateway, Azure, Google Vertex AI, Amazon Bedrock, Hugging Face, Nebius, Requesty, NanoGPT, AI/ML API, BlockRun.

Excluded:
- shared-account / account-pool resellers
- reverse-engineered or 'uncensored' endpoints
- New API / One-API relay sites
- subscription coding plans and token plans (not pay-per-token)
- every provider not on the list above

## Updates

Rebuilt daily. fetchedAt is when this site fetched the source, not when the provider changed its price.
---
Web page: https://savingrabbit.com/prices/methodology/ · This page as JSON: https://savingrabbit.com/prices/methodology.json · Data version: 7f143ba933014a44 · Prices as of: 2026-12-08T02:02:53Z
SavingRabbit is run by BlockRun. Price data: models.dev (MIT) and https://api.blockrun.ai/v1/models.
