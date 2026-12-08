# Nemotron 3 Nano 30B A3B API price: 5 providers compared

As of 2026-12-08, the cheapest listed price for Nemotron 3 Nano 30B A3B is $0.06/$0.24 per million input/output tokens on Amazon Bedrock, Hugging Face, NanoGPT, Nebius and OpenRouter; 5 providers listed.

Sorted by blended price on the chat preset. blended = (input% x input price + cacheRead% x cache-read price + output% x output price) / 100. Presets (input / cache read / output): chat 75/0/25, coding 20/70/10, long output 35/0/65. USD per 1M tokens. Canonical id: `nvidia/nemotron-3-nano-30b-a3b`.

| # | Provider | Input | Output | Cache read | Chat | Coding | Long output | Context | Source | Fetched |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Amazon Bedrock (cheapest) | $0.06 | $0.24 | — | $0.105 | — | $0.177 | 262,144 | [models.dev](https://docs.aws.amazon.com/bedrock/latest/userguide/models-supported.html) | 2026-12-08 |
| 1 | Hugging Face (cheapest) | $0.06 | $0.24 | $0.012 | $0.105 | $0.0444 | $0.177 | 262,144 | [models.dev](https://huggingface.co/docs/inference-providers) | 2026-12-08 |
| 1 | NanoGPT (cheapest) | $0.06 | $0.24 | $0.012 | $0.105 | $0.0444 | $0.177 | 262,144 | [models.dev](https://docs.nano-gpt.com) | 2026-12-08 |
| 1 | Nebius (cheapest) | $0.06 | $0.24 | $0.012 | $0.105 | $0.0444 | $0.177 | 262,144 | [models.dev](https://docs.tokenfactory.nebius.com/) | 2026-12-08 |
| 1 | OpenRouter (cheapest) | $0.06 | $0.24 | $0.012 | $0.105 | $0.0444 | $0.177 | 262,144 | [models.dev](https://openrouter.ai/models) | 2026-12-08 |

Not ranked on the coding preset (no cache-read price listed): Amazon Bedrock.

## FAQ

**Which provider is cheapest for Nemotron 3 Nano 30B A3B?**

As of 2026-12-08, Amazon Bedrock, Hugging Face, NanoGPT, Nebius and OpenRouter: $0.06 input, $0.24 output per 1M tokens, a blended $0.105 per 1M on the chat preset (75% input, 0% cache read, 25% output). Ranked among 5 providers.

**Which provider is cheapest for Nemotron 3 Nano 30B A3B in coding agents with prompt caching?**

As of 2026-12-08, Hugging Face, NanoGPT, Nebius and OpenRouter: $0.06 input, $0.24 output, $0.012 cache read per 1M tokens, a blended $0.0444 per 1M on the coding preset (20% input, 70% cache read, 10% output). Ranked among 5 providers.

**Which provider is cheapest for Nemotron 3 Nano 30B A3B when outputs are long?**

As of 2026-12-08, Amazon Bedrock, Hugging Face, NanoGPT, Nebius and OpenRouter: $0.06 input, $0.24 output per 1M tokens, a blended $0.177 per 1M on the long output preset (35% input, 0% cache read, 65% output). Ranked among 5 providers.

**What context window does Nemotron 3 Nano 30B A3B have?**

All 5 providers list 262,144 tokens.

**How often are Nemotron 3 Nano 30B A3B prices updated?**

The page is rebuilt daily from models.dev and BlockRun's live model feed. These prices were fetched on 2026-12-08 (data version 7f143ba933014a44).

Agents: `GET https://savingrabbit.com/api/v1/prices?model=nemotron-3-nano-30b-a3b&preset=chat|coding|long_output`
---
Web page: https://savingrabbit.com/prices/nemotron-3-nano-30b-a3b/ · This page as JSON: https://savingrabbit.com/prices/nemotron-3-nano-30b-a3b.json · Data version: 7f143ba933014a44 · Prices as of: 2026-12-08T02:02:53Z
SavingRabbit is run by BlockRun. Price data: models.dev (MIT) and https://api.blockrun.ai/v1/models.
