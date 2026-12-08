# Qwen3 14B API price: 7 providers compared

As of 2026-12-08, the cheapest listed price for Qwen3 14B is $0.08/$0.24 per million input/output tokens on NanoGPT; 7 providers listed.

Sorted by blended price on the chat preset. blended = (input% x input price + cacheRead% x cache-read price + output% x output price) / 100. Presets (input / cache read / output): chat 75/0/25, coding 20/70/10, long output 35/0/65. USD per 1M tokens. Canonical id: `alibaba/qwen3-14b`.

| # | Provider | Input | Output | Cache read | Chat | Coding | Long output | Context | Source | Fetched |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | NanoGPT (cheapest) | $0.08 | $0.24 | $0.04 | $0.12 | $0.068 | $0.184 | 41,000 | [models.dev](https://docs.nano-gpt.com) | 2026-12-08 |
| 2 | SiliconFlow | $0.07 | $0.28 | — | $0.1225 | — | $0.2065 | 131,000 | [models.dev](https://cloud.siliconflow.com/models) | 2026-12-08 |
| 3 | SiliconFlow (China) (China region) | $0.07472374 | $0.29889496 | — | $0.1308 | — | $0.2204 | 131,000 | [models.dev](https://cloud.siliconflow.com/models) | 2026-12-08 |
| 4 | DeepInfra | $0.12 | $0.24 | — | $0.15 | — | $0.198 | 40,960 | [models.dev](https://deepinfra.com/models) | 2026-12-08 |
| 4 | Hugging Face | $0.12 | $0.24 | — | $0.15 | — | $0.198 | 40,960 | [models.dev](https://huggingface.co/docs/inference-providers) | 2026-12-08 |
| 4 | OpenRouter | $0.12 | $0.24 | — | $0.15 | — | $0.198 | 40,960 | [models.dev](https://openrouter.ai/models) | 2026-12-08 |
| 4 | Vercel AI Gateway | $0.12 | $0.24 | — | $0.15 | — | $0.198 | 40,960 | [models.dev](https://github.com/vercel/ai/tree/5eb85cc45a259553501f535b8ac79a77d0e79223/packages/gateway) | 2026-12-08 |

Not ranked on the coding preset (no cache-read price listed): SiliconFlow, SiliconFlow (China), DeepInfra, Hugging Face, OpenRouter, Vercel AI Gateway.

## FAQ

**Which provider is cheapest for Qwen3 14B?**

As of 2026-12-08, NanoGPT: $0.08 input, $0.24 output, $0.04 cache read per 1M tokens, a blended $0.12 per 1M on the chat preset (75% input, 0% cache read, 25% output). Ranked among 7 providers.

**Which provider is cheapest for Qwen3 14B in coding agents with prompt caching?**

As of 2026-12-08, NanoGPT: $0.08 input, $0.24 output, $0.04 cache read per 1M tokens, a blended $0.068 per 1M on the coding preset (20% input, 70% cache read, 10% output). Ranked among 7 providers.

**Which provider is cheapest for Qwen3 14B when outputs are long?**

As of 2026-12-08, NanoGPT: $0.08 input, $0.24 output, $0.04 cache read per 1M tokens, a blended $0.184 per 1M on the long output preset (35% input, 0% cache read, 65% output). Ranked among 7 providers.

**What context window does Qwen3 14B have?**

Listed context windows range from 40,960 to 131,000 tokens across the 7 providers; check the table for each provider.

**How often are Qwen3 14B prices updated?**

The page is rebuilt daily from models.dev and BlockRun's live model feed. These prices were fetched on 2026-12-08 (data version 7f143ba933014a44).

Agents: `GET https://savingrabbit.com/api/v1/prices?model=qwen3-14b&preset=chat|coding|long_output`
---
Web page: https://savingrabbit.com/prices/qwen3-14b/ · This page as JSON: https://savingrabbit.com/prices/qwen3-14b.json · Data version: 7f143ba933014a44 · Prices as of: 2026-12-08T02:02:53Z
SavingRabbit is run by BlockRun. Price data: models.dev (MIT) and https://api.blockrun.ai/v1/models.
