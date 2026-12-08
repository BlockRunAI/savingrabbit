# Nemotron 3 Ultra 550B A55B API price: 10 providers compared

As of 2026-12-08, the cheapest listed price for Nemotron 3 Ultra 550B A55B is $0.25/$2 per million input/output tokens on OpenRouter; 10 providers listed.

Sorted by blended price on the chat preset. blended = (input% x input price + cacheRead% x cache-read price + output% x output price) / 100. Presets (input / cache read / output): chat 75/0/25, coding 20/70/10, long output 35/0/65. USD per 1M tokens. Canonical id: `nvidia/nemotron-3-ultra-550b-a55b`.

| # | Provider | Input | Output | Cache read | Chat | Coding | Long output | Context | Source | Fetched |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | OpenRouter (cheapest) | $0.25 | $2 | $0.1 | $0.6875 | $0.32 | $1.3875 | 262,144 | [models.dev](https://openrouter.ai/models) | 2026-12-08 |
| 2 | DeepInfra | $0.5 | $2.2 | $0.1 | $0.925 | $0.39 | $1.605 | 262,144 | [models.dev](https://deepinfra.com/models) | 2026-12-08 |
| 2 | Hugging Face | $0.5 | $2.2 | $0.1 | $0.925 | $0.39 | $1.605 | 262,144 | [models.dev](https://huggingface.co/docs/inference-providers) | 2026-12-08 |
| 4 | NanoGPT | $0.5 | $2.5 | $0.15 | $1 | $0.455 | $1.8 | 512,288 | [models.dev](https://docs.nano-gpt.com) | 2026-12-08 |
| 4 | Requesty | $0.5 | $2.5 | — | $1 | — | $1.8 | 262,144 | [models.dev](https://requesty.ai/solution/llm-routing/models) | 2026-12-08 |
| 6 | Baseten | $0.6 | $2.4 | $0.12 | $1.05 | $0.444 | $1.77 | 202,800 | [models.dev](https://docs.baseten.co/inference/model-apis/overview) | 2026-12-08 |
| 6 | Fireworks AI | $0.6 | $2.4 | $0.12 | $1.05 | $0.444 | $1.77 | 262,144 | [models.dev](https://fireworks.ai/docs/) | 2026-12-08 |
| 6 | Vercel AI Gateway | $0.6 | $2.4 | $0.12 | $1.05 | $0.444 | $1.77 | 1,000,000 | [models.dev](https://github.com/vercel/ai/tree/5eb85cc45a259553501f535b8ac79a77d0e79223/packages/gateway) | 2026-12-08 |
| 9 | Azure | $0.66 | $2.64 | $0.13 | $1.155 | $0.487 | $1.947 | 262,144 | [models.dev](https://learn.microsoft.com/en-us/azure/ai-services/openai/concepts/models) | 2026-12-08 |
| 10 | Nebius | $1 | $3 | $0.12 | $1.5 | $0.584 | $2.3 | 1,048,576 | [models.dev](https://docs.tokenfactory.nebius.com/) | 2026-12-08 |

Not ranked on the coding preset (no cache-read price listed): Requesty.

Free tiers ($0 listings, not ranked against paid rows):

- **BlockRun** (Free) · `nvidia/nemotron-3-ultra-550b` · context 1,000,000 · No key, no wallet. Capacity is shared: when the model is busy, another free model answers and the response's model field names it. · source https://api.blockrun.ai/v1/models · call with no key: `curl https://blockrun.ai/api/v1/chat/completions -H "Content-Type: application/json" -d '{"model": "nvidia/nemotron-3-ultra-550b", "messages": [{"role": "user", "content": "Hello"}]}'`
- **NVIDIA** (Free) · `nvidia/nemotron-3-ultra-550b-a55b` · context 1,000,000 · source https://docs.api.nvidia.com/nim/
- **OpenRouter** (Free) · `nvidia/nemotron-3-ultra-550b-a55b:free` · context 1,000,000 · source https://openrouter.ai/models
- **Requesty** (Free) · `nemotron-3-ultra-550b-a55b` · context 1,048,576 · source https://requesty.ai/solution/llm-routing/models

All free tiers: https://savingrabbit.com/prices/free/

## FAQ

**Which provider is cheapest for Nemotron 3 Ultra 550B A55B?**

As of 2026-12-08, OpenRouter: $0.25 input, $2 output, $0.1 cache read per 1M tokens, a blended $0.6875 per 1M on the chat preset (75% input, 0% cache read, 25% output). Ranked among 10 providers.

**Which provider is cheapest for Nemotron 3 Ultra 550B A55B in coding agents with prompt caching?**

As of 2026-12-08, OpenRouter: $0.25 input, $2 output, $0.1 cache read per 1M tokens, a blended $0.32 per 1M on the coding preset (20% input, 70% cache read, 10% output). Ranked among 10 providers.

**Which provider is cheapest for Nemotron 3 Ultra 550B A55B when outputs are long?**

As of 2026-12-08, OpenRouter: $0.25 input, $2 output, $0.1 cache read per 1M tokens, a blended $1.3875 per 1M on the long output preset (35% input, 0% cache read, 65% output). Ranked among 10 providers.

**What context window does Nemotron 3 Ultra 550B A55B have?**

Listed context windows range from 202,800 to 1,048,576 tokens across the 10 providers; check the table for each provider.

**How often are Nemotron 3 Ultra 550B A55B prices updated?**

The page is rebuilt daily from models.dev and BlockRun's live model feed. These prices were fetched on 2026-12-08 (data version 7f143ba933014a44).

Agents: `GET https://savingrabbit.com/api/v1/prices?model=nemotron-3-ultra-550b-a55b&preset=chat|coding|long_output`
---
Web page: https://savingrabbit.com/prices/nemotron-3-ultra-550b-a55b/ · This page as JSON: https://savingrabbit.com/prices/nemotron-3-ultra-550b-a55b.json · Data version: 7f143ba933014a44 · Prices as of: 2026-12-08T02:02:53Z
SavingRabbit is run by BlockRun. Price data: models.dev (MIT) and https://api.blockrun.ai/v1/models.
