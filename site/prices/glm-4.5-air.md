# GLM-4.5-Air API price: 8 providers compared

As of 2026-12-08, the cheapest listed price for GLM-4.5-Air is $0.13/$0.85 per million input/output tokens on NanoGPT and Novita AI; 8 providers listed.

Sorted by blended price on the chat preset. blended = (input% x input price + cacheRead% x cache-read price + output% x output price) / 100. Presets (input / cache read / output): chat 75/0/25, coding 20/70/10, long output 35/0/65. USD per 1M tokens. Canonical id: `zhipuai/glm-4.5-air`.

| # | Provider | Input | Output | Cache read | Chat | Coding | Long output | Context | Source | Fetched |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | NanoGPT (cheapest) | $0.13 | $0.85 | $0.025 | $0.31 | $0.1285 | $0.598 | 128,000 | [models.dev](https://docs.nano-gpt.com) | 2026-12-08 |
| 1 | Novita AI (cheapest) | $0.13 | $0.85 | $0.025 | $0.31 | $0.1285 | $0.598 | 131,072 | [models.dev](https://novita.ai/docs/guides/introduction) | 2026-12-08 |
| 3 | Zhipu AI (China region) | $0.11952 | $0.89637 | $0.0239 | $0.3137 | $0.1303 | $0.6245 | 131,072 | [models.dev](https://docs.bigmodel.cn/cn/guide/start/pricing) | 2026-12-08 |
| 4 | SiliconFlow | $0.14 | $0.86 | — | $0.32 | — | $0.608 | 131,000 | [models.dev](https://cloud.siliconflow.com/models) | 2026-12-08 |
| 5 | SiliconFlow (China) (China region) | $0.14944748 | $0.89668487 | — | $0.3363 | — | $0.6352 | 131,000 | [models.dev](https://cloud.siliconflow.com/models) | 2026-12-08 |
| 6 | OpenRouter | $0.2 | $1.1 | $0.03 | $0.425 | $0.171 | $0.785 | 131,072 | [models.dev](https://openrouter.ai/models) | 2026-12-08 |
| 6 | Vercel AI Gateway | $0.2 | $1.1 | $0.03 | $0.425 | $0.171 | $0.785 | 128,000 | [models.dev](https://github.com/vercel/ai/tree/5eb85cc45a259553501f535b8ac79a77d0e79223/packages/gateway) | 2026-12-08 |
| 6 | Z.AI | $0.2 | $1.1 | $0.03 | $0.425 | $0.171 | $0.785 | 131,072 | [models.dev](https://docs.z.ai/guides/overview/pricing) | 2026-12-08 |

Not ranked on the coding preset (no cache-read price listed): SiliconFlow, SiliconFlow (China).

## FAQ

**Which provider is cheapest for GLM-4.5-Air?**

As of 2026-12-08, NanoGPT and Novita AI: $0.13 input, $0.85 output, $0.025 cache read per 1M tokens, a blended $0.31 per 1M on the chat preset (75% input, 0% cache read, 25% output). Ranked among 8 providers.

**Which provider is cheapest for GLM-4.5-Air in coding agents with prompt caching?**

As of 2026-12-08, NanoGPT and Novita AI: $0.13 input, $0.85 output, $0.025 cache read per 1M tokens, a blended $0.1285 per 1M on the coding preset (20% input, 70% cache read, 10% output). Ranked among 8 providers.

**Which provider is cheapest for GLM-4.5-Air when outputs are long?**

As of 2026-12-08, NanoGPT and Novita AI: $0.13 input, $0.85 output, $0.025 cache read per 1M tokens, a blended $0.598 per 1M on the long output preset (35% input, 0% cache read, 65% output). Ranked among 8 providers.

**What context window does GLM-4.5-Air have?**

Listed context windows range from 128,000 to 131,072 tokens across the 8 providers; check the table for each provider.

**How often are GLM-4.5-Air prices updated?**

The page is rebuilt daily from models.dev and BlockRun's live model feed. These prices were fetched on 2026-12-08 (data version 7f143ba933014a44).

Agents: `GET https://savingrabbit.com/api/v1/prices?model=glm-4.5-air&preset=chat|coding|long_output`
---
Web page: https://savingrabbit.com/prices/glm-4.5-air/ · This page as JSON: https://savingrabbit.com/prices/glm-4.5-air.json · Data version: 7f143ba933014a44 · Prices as of: 2026-12-08T02:02:53Z
SavingRabbit is run by BlockRun. Price data: models.dev (MIT) and https://api.blockrun.ai/v1/models.
