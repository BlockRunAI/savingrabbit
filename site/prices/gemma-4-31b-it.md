# Gemma 4 31B IT API price: 7 providers compared

As of 2026-12-08, the cheapest listed price for Gemma 4 31B IT is $0.14/$0.4 per million input/output tokens on Amazon Bedrock and Vercel AI Gateway; 7 providers listed.

Sorted by blended price on the chat preset. blended = (input% x input price + cacheRead% x cache-read price + output% x output price) / 100. Presets (input / cache read / output): chat 75/0/25, coding 20/70/10, long output 35/0/65. USD per 1M tokens. Canonical id: `google/gemma-4-31b-it`.

| # | Provider | Input | Output | Cache read | Chat | Coding | Long output | Context | Source | Fetched |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Amazon Bedrock (cheapest) | $0.14 | $0.4 | — | $0.205 | — | $0.309 | 262,144 | [models.dev](https://docs.aws.amazon.com/bedrock/latest/userguide/models-supported.html) | 2026-12-08 |
| 1 | Vercel AI Gateway (cheapest) | $0.14 | $0.4 | — | $0.205 | — | $0.309 | 262,144 | [models.dev](https://github.com/vercel/ai/tree/5eb85cc45a259553501f535b8ac79a77d0e79223/packages/gateway) | 2026-12-08 |
| 3 | DeepInfra | $0.2 | $0.4 | — | $0.25 | — | $0.33 | 262,144 | [models.dev](https://deepinfra.com/models) | 2026-12-08 |
| 3 | OpenRouter | $0.2 | $0.4 | — | $0.25 | — | $0.33 | 262,144 | [models.dev](https://openrouter.ai/models) | 2026-12-08 |
| 5 | Hugging Face | $0.34 | $0.1 | $0.1 | $0.28 | $0.148 | $0.184 | 262,144 | [models.dev](https://huggingface.co/docs/inference-providers) | 2026-12-08 |
| 6 | SiliconFlow | $0.75 | $1 | $0.25 | $0.8125 | $0.425 | $0.9125 | 262,144 | [models.dev](https://cloud.siliconflow.com/models) | 2026-12-08 |
| 7 | AI/ML API | $1.04742 | $1.57642 | $0.2645 | $1.1797 | $0.5523 | $1.3913 | 256,000 | [models.dev](https://docs.aimlapi.com) | 2026-12-08 |

Not ranked on the coding preset (no cache-read price listed): Amazon Bedrock, Vercel AI Gateway, DeepInfra, OpenRouter.

Free tiers ($0 listings, not ranked against paid rows):

- **Google AI Studio** (Free) · `gemma-4-31b-it` · context 262,144 · source https://ai.google.dev/gemini-api/docs/models
- **OpenRouter** (Free) · `google/gemma-4-31b-it:free` · context 262,144 · source https://openrouter.ai/models
- **Requesty** (Free) · `gemma-4-31b-it` · context 262,144 · source https://requesty.ai/solution/llm-routing/models

All free tiers: https://savingrabbit.com/prices/free/

## FAQ

**Which provider is cheapest for Gemma 4 31B IT?**

As of 2026-12-08, Amazon Bedrock and Vercel AI Gateway: $0.14 input, $0.4 output per 1M tokens, a blended $0.205 per 1M on the chat preset (75% input, 0% cache read, 25% output). Ranked among 7 providers.

**Which provider is cheapest for Gemma 4 31B IT in coding agents with prompt caching?**

As of 2026-12-08, Hugging Face: $0.34 input, $0.1 output, $0.1 cache read per 1M tokens, a blended $0.148 per 1M on the coding preset (20% input, 70% cache read, 10% output). Ranked among 7 providers.

**Which provider is cheapest for Gemma 4 31B IT when outputs are long?**

As of 2026-12-08, Hugging Face: $0.34 input, $0.1 output, $0.1 cache read per 1M tokens, a blended $0.184 per 1M on the long output preset (35% input, 0% cache read, 65% output). Ranked among 7 providers.

**What context window does Gemma 4 31B IT have?**

Listed context windows range from 256,000 to 262,144 tokens across the 7 providers; check the table for each provider.

**How often are Gemma 4 31B IT prices updated?**

The page is rebuilt daily from models.dev and BlockRun's live model feed. These prices were fetched on 2026-12-08 (data version 7f143ba933014a44).

Agents: `GET https://savingrabbit.com/api/v1/prices?model=gemma-4-31b-it&preset=chat|coding|long_output`
---
Web page: https://savingrabbit.com/prices/gemma-4-31b-it/ · This page as JSON: https://savingrabbit.com/prices/gemma-4-31b-it.json · Data version: 7f143ba933014a44 · Prices as of: 2026-12-08T02:02:53Z
SavingRabbit is run by BlockRun. Price data: models.dev (MIT) and https://api.blockrun.ai/v1/models.
