# GLM-4.5 API price: 5 providers compared

As of 2026-12-08, the cheapest listed price for GLM-4.5 is $0.6/$2.2 per million input/output tokens on NanoGPT, OpenRouter, Vercel AI Gateway, Z.AI and Zhipu AI; 5 providers listed.

Sorted by blended price on the chat preset. blended = (input% x input price + cacheRead% x cache-read price + output% x output price) / 100. Presets (input / cache read / output): chat 75/0/25, coding 20/70/10, long output 35/0/65. USD per 1M tokens. Canonical id: `zhipuai/glm-4.5`.

| # | Provider | Input | Output | Cache read | Chat | Coding | Long output | Context | Source | Fetched |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | NanoGPT (cheapest) | $0.6 | $2.2 | $0.11 | $1 | $0.417 | $1.64 | 128,000 | [models.dev](https://docs.nano-gpt.com) | 2026-12-08 |
| 1 | OpenRouter (cheapest) | $0.6 | $2.2 | $0.11 | $1 | $0.417 | $1.64 | 131,072 | [models.dev](https://openrouter.ai/models) | 2026-12-08 |
| 1 | Vercel AI Gateway (cheapest) | $0.6 | $2.2 | $0.11 | $1 | $0.417 | $1.64 | 128,000 | [models.dev](https://github.com/vercel/ai/tree/5eb85cc45a259553501f535b8ac79a77d0e79223/packages/gateway) | 2026-12-08 |
| 1 | Z.AI (cheapest) | $0.6 | $2.2 | $0.11 | $1 | $0.417 | $1.64 | 131,072 | [models.dev](https://docs.z.ai/guides/overview/pricing) | 2026-12-08 |
| 1 | Zhipu AI (China region) (cheapest) | $0.6 | $2.2 | $0.11 | $1 | $0.417 | $1.64 | 131,072 | [models.dev](https://docs.bigmodel.cn/cn/guide/start/pricing) | 2026-12-08 |

## FAQ

**Which provider is cheapest for GLM-4.5?**

As of 2026-12-08, NanoGPT, OpenRouter, Vercel AI Gateway, Z.AI and Zhipu AI: $0.6 input, $2.2 output, $0.11 cache read per 1M tokens, a blended $1 per 1M on the chat preset (75% input, 0% cache read, 25% output). Ranked among 5 providers.

**Which provider is cheapest for GLM-4.5 in coding agents with prompt caching?**

As of 2026-12-08, NanoGPT, OpenRouter, Vercel AI Gateway, Z.AI and Zhipu AI: $0.6 input, $2.2 output, $0.11 cache read per 1M tokens, a blended $0.417 per 1M on the coding preset (20% input, 70% cache read, 10% output). Ranked among 5 providers.

**Which provider is cheapest for GLM-4.5 when outputs are long?**

As of 2026-12-08, NanoGPT, OpenRouter, Vercel AI Gateway, Z.AI and Zhipu AI: $0.6 input, $2.2 output, $0.11 cache read per 1M tokens, a blended $1.64 per 1M on the long output preset (35% input, 0% cache read, 65% output). Ranked among 5 providers.

**What context window does GLM-4.5 have?**

Listed context windows range from 128,000 to 131,072 tokens across the 5 providers; check the table for each provider.

**How often are GLM-4.5 prices updated?**

The page is rebuilt daily from models.dev and BlockRun's live model feed. These prices were fetched on 2026-12-08 (data version 7f143ba933014a44).

Agents: `GET https://savingrabbit.com/api/v1/prices?model=glm-4.5&preset=chat|coding|long_output`
---
Web page: https://savingrabbit.com/prices/glm-4.5/ · This page as JSON: https://savingrabbit.com/prices/glm-4.5.json · Data version: 7f143ba933014a44 · Prices as of: 2026-12-08T02:02:53Z
SavingRabbit is run by BlockRun. Price data: models.dev (MIT) and https://api.blockrun.ai/v1/models.
