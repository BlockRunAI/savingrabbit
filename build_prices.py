#!/usr/bin/env python3
"""Open-model LLM API prices for savingrabbit.com, agent-first.

Fetches models.dev (MIT) and BlockRun's live model feed, snapshots both into
data/, joins provider listings to canonical open-weight models by exact id only,
ranks providers by blended price, and writes static files into site/:

  /prices/                      index (HTML + prices.md + prices.json)
  /prices/<slug>/               one page per model (+ <slug>.md + <slug>.json)
  /prices/methodology/          sources, normalization, presets, provider list
  /prices/contract.json         machine contract (endpoints, params, schemas, errors)
  /openapi.json, /.well-known/api-catalog, /.well-known/mcp.json, /llms.txt
  /sitemap.xml, /robots.txt, /_routes.json

The query API and MCP server (functions/ + lib/prices_api.mjs) read /prices.json,
so every surface carries the same data version.

    python3 build_prices.py            # fetch, snapshot, build
    python3 build_prices.py --offline  # rebuild from data/ snapshots

Standard library only. Apache License 2.0. Made by BlockRun (https://blockrun.ai).
"""
import csv, datetime as dt, hashlib, html, json, os, re, subprocess, sys, time, urllib.error, urllib.request
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "site")
DATA = os.path.join(HERE, "data")
BASE = "https://savingrabbit.com"
MODELS_DEV = "https://models.dev/api.json"
BLOCKRUN = "https://api.blockrun.ai/v1/models"
UA = "savingrabbit-prices/1 (+https://github.com/BlockRunAI/savingrabbit)"
UNIT = "USD_PER_1M_TOKENS"
MIN_PROVIDERS = 3  # a model gets a page only when at least this many providers list a paid price

# Blended-price presets, as Grandet defines them: percent of tokens that are input / cache read / output.
PRESETS = {"chat": (75, 0, 25), "coding": (20, 70, 10), "long_output": (35, 0, 65)}
PRESET_LABEL = {"chat": "Chat", "coding": "Coding", "long_output": "Long output"}

# Established providers (SEO plan 2026-12-08, section 3 / D7), as models.dev provider ids.
FIRST_PARTY = {"deepseek": "DeepSeek", "moonshotai": "Moonshot AI", "moonshotai-cn": "Moonshot AI (China)",
               "zai": "Z.AI", "zhipuai": "Zhipu AI", "alibaba": "Alibaba Cloud", "alibaba-cn": "Alibaba Cloud (China)",
               "minimax": "MiniMax", "minimax-cn": "MiniMax (China)", "google": "Google AI Studio",
               "meta": "Meta", "nvidia": "NVIDIA"}
HOSTS = {"openrouter": "OpenRouter", "togetherai": "Together AI", "deepinfra": "DeepInfra",
         "fireworks-ai": "Fireworks AI", "novita-ai": "Novita AI", "siliconflow": "SiliconFlow",
         "siliconflow-cn": "SiliconFlow (China)", "groq": "Groq", "baseten": "Baseten", "vercel": "Vercel AI Gateway",
         "azure": "Azure", "google-vertex": "Google Vertex AI", "amazon-bedrock": "Amazon Bedrock",
         "huggingface": "Hugging Face", "nebius": "Nebius", "requesty": "Requesty", "nano-gpt": "NanoGPT",
         "aimlapi": "AI/ML API"}
PROVIDERS = {**FIRST_PARTY, **HOSTS}
EXCLUDED_KINDS = ["shared-account / account-pool resellers", "reverse-engineered or 'uncensored' endpoints",
                  "New API / One-API relay sites", "subscription coding plans and token plans (not pay-per-token)",
                  "every provider not on the list above"]

# Families in scope: (family, canonical lab prefix, regex on the canonical model id).
FAMILIES = [("DeepSeek", "deepseek", r"^deepseek-.*(flash|pro)"), ("Kimi", "moonshotai", r"^kimi-"),
            ("GLM", "zhipuai", r"^glm-"), ("Qwen", "alibaba", r"^qwen"), ("MiniMax", "minimax", r"^minimax-"),
            ("gpt-oss", "openai", r"^gpt-oss-"), ("Gemma", "google", r"^gemma-"), ("Llama", "meta", r"^llama-"),
            ("Nemotron", "nvidia", r"nemotron")]
# BlockRun's free models: no key, no wallet (https://blockrun.ai/free). No numeric rate limit is published.
BR_FREE_DOC = "https://blockrun.ai/free"
BR_FREE_LIMITS = "No key, no wallet. Capacity is shared: when the model is busy, another free model answers and the response's model field names it."
BR_FREE_CURL = ('curl https://blockrun.ai/api/v1/chat/completions -H "Content-Type: application/json" '
                '-d \'{"model": "{model}", "messages": [{"role": "user", "content": "Hello"}]}\'')
# Official sites that serve the China region; shown with a "China region" label.
CHINA = {"alibaba-cn", "moonshotai-cn", "minimax-cn", "siliconflow-cn", "zhipuai"}

# BlockRun ids whose upstream model BlockRun's own feed or docs name unambiguously. Published at /prices/aliases.json.
ALIASES = {
    "deepseek/deepseek-chat": ("deepseek/deepseek-v4.1-flash",
        "BlockRun's feed names it 'DeepSeek Chat (V4.1 Flash)' and lists the same prices as deepseek/deepseek-v4.1-flash.", BLOCKRUN),
    "deepseek/deepseek-reasoner": ("deepseek/deepseek-v4.1-flash",
        "BlockRun's feed names it 'DeepSeek Reasoner (V4.1 Flash)' and lists the same prices as deepseek/deepseek-v4.1-flash.", BLOCKRUN),
    "nvidia/nemotron-3-ultra-550b": ("nvidia/nemotron-3-ultra-550b-a55b",
        "blockrun.ai/free describes it as Nemotron 3 Ultra 550B, 550B total / 55B active, which is the a55b checkpoint; models.dev has one Nemotron 3 Ultra 550B.",
        "https://blockrun.ai/free"),
}
ALIAS_REJECTED = {
    "nvidia/nemotron-3-super-120b": "The id says Nemotron 3; BlockRun's feed and docs say Nemotron 3.5 Super 120B with image input. models.dev has nemotron-3-super-120b-a12b, nemotron-3.5-super-120b-a12b and nemotron-3.5-super-vl-120b-a12b, so the upstream is not unambiguous.",
    "nvidia/nemotron-3.5-bolt": "BlockRun lists 131,072 tokens of context and image input; models.dev's only Bolt, nemotron-3.5-bolt-e4b, lists 65,536 tokens and text only. The evidence does not show they are the same model.",
    "moonshot/kimi-k3.1-pro-fast": "models.dev has no 'fast' Kimi K3.1 Pro; kimi-k3.1-pro-highspeed is a different name, so the upstream is not unambiguous.",
}

# Notes published on the methodology page.
NOTES = [
    "Hugging Face routes language-model requests through OpenRouter (since 2026-11-16), so their listed prices can be identical. Both rows are kept.",
    "China-region official sites (Alibaba Cloud China, Moonshot AI China, MiniMax China, SiliconFlow China, Zhipu AI bigmodel.cn) are kept and labelled 'China region'. Prices are in USD as models.dev lists them.",
    "AI/ML API: where it ranks first on DeepSeek models (V4.1 Flash, V4 Pro, V4 Flash Vision Exp), its own pricing page (https://aimlapi.com/ai-ml-api-pricing) was checked on 2026-12-08 and matches models.dev, so the rows are kept. None were excluded as unverifiable.",
]

FAMILY_WORDS = re.compile(r"deepseek|kimi|glm|qwen|minimax|gpt-oss|gemma|llama|nemotron")
NOT_CHAT = re.compile(r"embed|guard|rerank|safety|safeguard|ocr|-base$|diffusion|legal")
NO_SELL = re.compile(r"uncensored|abliterated")

SCHEMAS = {"dataset": "savingrabbit.prices-dataset/v1", "free": "savingrabbit.free/v1", "model": "savingrabbit.model-prices/v1",
           "prices": "savingrabbit.prices/v1", "resolve": "savingrabbit.resolve/v1", "models": "savingrabbit.models/v1",
           "error": "savingrabbit.error/v1", "contract": "savingrabbit.contract/v1",
           "methodology": "savingrabbit.methodology/v1"}

# ------------------------------------------------------------------ fetch ---

def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
        return json.load(r)

def now_iso():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def votes_of(md):
    """canonical id -> [listings marked open-weights, listings not], over every models.dev provider."""
    v = defaultdict(lambda: [0, 0])
    for p in md.values():
        for m in p["models"].values():
            if m.get("canonical_model_id"):
                v[m["canonical_model_id"]][0 if m.get("open_weights") else 1] += 1
    return dict(v)

def trim_models_dev(md):
    """Keep only what join() can use: established providers, and rows that are open-weight models or look like the families."""
    votes = votes_of(md)
    open_c = {c for c, (y, n) in votes.items() if y > n}
    open_t = {tail(c) for c in open_c}
    out = {}
    for pid, p in md.items():
        if pid not in PROVIDERS:
            continue
        keep = {mid: m for mid, m in p["models"].items()
                if (m.get("canonical_model_id") or "") in open_c
                or (not m.get("canonical_model_id") and (FAMILY_WORDS.search(f"{mid} {m.get('name', '')}".lower()) or tail(mid, pid) in open_t))}
        out[pid] = {k: p[k] for k in ("id", "name", "doc", "api") if k in p} | {"models": keep}
    return out, votes

def snapshot(offline=False):
    """Fetch both feeds into data/ (with fetch time), or read the last snapshot."""
    os.makedirs(DATA, exist_ok=True)
    out = {}
    for name, url in (("models.dev", MODELS_DEV), ("blockrun", BLOCKRUN)):
        path = os.path.join(DATA, f"{name}.json")
        if offline:
            out[name] = json.load(open(path))
            continue
        snap = {"url": url, "fetchedAt": now_iso(), "body": fetch(url)}
        if name == "models.dev":  # full file stays local (gitignored); the repo keeps the slice the build reads
            with open(os.path.join(DATA, "models.dev.full.json"), "w") as f:
                json.dump(snap, f, separators=(",", ":"), sort_keys=True)
            snap["body"], snap["openWeightsVotes"] = trim_models_dev(snap["body"])
        with open(path, "w") as f:
            json.dump(snap, f, indent=0 if name == "models.dev" else None, separators=(",", ":"), sort_keys=True)
        out[name] = snap
    return out

# ------------------------------------------------------------------- join ---

def tail(model_id, provider=""):
    """Normalization for exact-id matching: lowercase, keep the part after the last '/',
    and for Fireworks only, read '5p3' as '5.3' (their naming for dots)."""
    t = str(model_id).lower().rsplit("/", 1)[-1]
    return re.sub(r"(\d)p(\d)", r"\1.\2", t) if provider == "fireworks-ai" else t

def dec(x):
    """Price as a Decimal, or None when not listed."""
    return None if x is None or x == "" else Decimal(str(x))

def s(d):
    """Decimal -> plain decimal string ('0.0042', never '4.2E-3')."""
    if d is None:
        return None
    t = format(d.normalize(), "f")
    return t if "." not in t else t.rstrip("0").rstrip(".") or "0"

def family_of(canonical):
    lab, _, model = canonical.lower().partition("/")
    for fam, prefix, rx in FAMILIES:
        if lab == prefix and re.search(rx, model) and not NOT_CHAT.search(model):
            return fam
    return None

def blend(row, preset):
    """(input% x input + cache% x cache_read + output% x output) / 100, in USD per 1M tokens.
    None when the preset needs a cache-read price the provider does not list."""
    wi, wc, wo = PRESETS[preset]
    if wc and row["cacheRead"] is None:
        return None
    total = wi * row["input"] + wo * row["output"] + (wc * row["cacheRead"] if wc else 0)
    return (total / 100).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)

def rank(rows):
    """Competition ranking per preset (ties share a rank). Unpriced rows get rank None and sort last."""
    for p in PRESETS:
        for r in rows:
            r.setdefault("blended", {})[p] = blend(r, p)
        priced = [r["blended"][p] for r in rows if r["blended"][p] is not None]
        for r in rows:
            b = r["blended"][p]
            r.setdefault("rank", {})[p] = None if b is None else 1 + sum(1 for x in priced if x < b)
    rows.sort(key=lambda r: (r["rank"]["chat"] is None, r["rank"]["chat"] or 0, r["provider"].lower()))
    return rows

def slugify(model_id):
    return re.sub(r"[^a-z0-9.]+", "-", model_id.lower().rsplit("/", 1)[-1]).strip("-")

def display_name(c, rows):
    """The first-party listing's name, else the most common human-looking name, else the id."""
    model = c.partition("/")[2]
    first = [r["name"] for r in rows if r["providerId"] in FIRST_PARTY and tail(r["modelId"], r["providerId"]) == tail(c)]
    common = defaultdict(int)
    for r in rows:
        if not re.search(r"[/:]", r["name"]) and (" " in r["name"] or r["name"] != r["name"].lower()):
            common[r["name"]] += 1
    name = (first or [max(common, key=lambda n: (common[n], " " in n, -len(n)), default=model)])[0]
    return re.sub(r"\s*\((free|thinking)\)\s*$", "", name, flags=re.I)

def join(snap):
    """Returns (models, unmatched, stats). A listing attaches to a model only by models.dev's
    canonical_model_id or by exact normalized id; everything else lands in `unmatched`."""
    md, md_at = snap["models.dev"]["body"], snap["models.dev"]["fetchedAt"]
    br_feed, br_at = snap["blockrun"]["body"], snap["blockrun"]["fetchedAt"]
    br = br_feed["data"] if isinstance(br_feed, dict) else br_feed

    # 1. which canonical models are in scope: right lab + family, chat, open weights by majority of listings
    weights = snap["models.dev"].get("openWeightsVotes") or votes_of(md)
    scope = {c: family_of(c) for c, (yes, no) in weights.items() if family_of(c) and yes > no}
    by_tail = defaultdict(list)
    for c in scope:
        by_tail[tail(c)].append(c)
    tails = {t: cs[0] for t, cs in by_tail.items() if len(cs) == 1}  # a tail shared by two models matches neither
    # free tiers cover any open-weight chat model, not only the nine paid families
    open_canon = {c for c, (yes, no) in weights.items() if yes > no and not NOT_CHAT.search(c.lower())}
    ob = defaultdict(list)
    for c in open_canon:
        ob[tail(c)].append(c)
    open_tails = {t: cs[0] for t, cs in ob.items() if len(cs) == 1}
    free_rows = defaultdict(list)

    # 2. listings from established providers, grouped by (model, provider)
    groups, unmatched = defaultdict(list), []
    def miss(source, pid, mid, reason):
        unmatched.append({"source": source, "providerId": pid, "modelId": mid, "reason": reason})

    for pid, p in sorted(md.items()):
        if pid not in PROVIDERS:
            continue
        for mid, m in sorted(p["models"].items()):
            c = m.get("canonical_model_id") or tails.get(tail(mid, pid))
            looks = FAMILY_WORDS.search(f"{mid} {m.get('name', '')}".lower())
            if NO_SELL.search(f"{mid} {m.get('name', '')}".lower()):
                if looks: miss("models.dev", pid, mid, "EXCLUDED_UNCENSORED")
                continue
            cost = m.get("cost") or {}
            if cost.get("input") == 0 and cost.get("output") == 0:  # a $0 listing: a free tier, never ranked
                fc = m.get("canonical_model_id") or open_tails.get(tail(mid, pid))
                mod = m.get("modalities") or {}
                text = "text" in (mod.get("input") or ["text"]) and "text" in (mod.get("output") or ["text"])
                if fc in open_canon and text:  # chat models only: text in, text out
                    free_rows[fc].append({"provider": PROVIDERS[pid], "providerId": pid, "modelId": mid, "name": m.get("name") or mid,
                                          "contextWindow": (m.get("limit") or {}).get("context"), "limits": None, "limitsSource": None,
                                          "source": "models.dev", "sourceUrl": p.get("doc") or MODELS_DEV, "fetchedAt": md_at,
                                          "isBlockRun": False, "exact": tail(mid, pid) == tail(fc)})
                continue
            if c not in scope:
                if looks and not m.get("canonical_model_id") and not NOT_CHAT.search(mid.lower()):
                    miss("models.dev", pid, mid, "NO_EXACT_ID_MATCH")
                continue
            groups[(c, pid)].append({
                "provider": PROVIDERS[pid], "providerId": pid, "modelId": mid, "name": m.get("name") or mid,
                "input": dec(cost.get("input")), "output": dec(cost.get("output")), "cacheRead": dec(cost.get("cache_read")),
                "contextWindow": (m.get("limit") or {}).get("context"), "source": "models.dev",
                "sourceUrl": p.get("doc") or MODELS_DEV, "fetchedAt": md_at, "isBlockRun": False})

    for m in br:
        if m.get("available") is False or "chat" not in (m.get("categories") or []):
            continue
        mid, p = m["id"], m.get("pricing") or {}
        if m.get("billing_mode") == "free":
            alias = ALIASES.get(mid, (None,))[0]
            fc = open_tails.get(tail(mid)) or (alias if alias in open_canon else None)  # exact id or a published alias
            free_rows[fc or "blockrun:" + mid].append({
                "provider": "BlockRun", "providerId": "blockrun", "modelId": mid, "name": m.get("name") or mid,
                "contextWindow": m.get("context_window"), "limits": BR_FREE_LIMITS, "limitsSource": BR_FREE_DOC,
                "source": "blockrun", "sourceUrl": BLOCKRUN, "fetchedAt": br_at, "isBlockRun": True, "exact": True,
                "noKey": True, "callUrl": BR_FREE_DOC, "call": BR_FREE_CURL.replace("{model}", mid)})
            continue
        alias = ALIASES.get(mid, (None,))[0]
        c = tails.get(tail(mid)) or (alias if alias in scope else None)
        if c is None:
            if FAMILY_WORDS.search(mid.lower()):
                miss("blockrun", "blockrun", mid, "NO_EXACT_ID_MATCH")
            continue
        groups[(c, "blockrun")].append({
            "provider": "BlockRun", "providerId": "blockrun", "modelId": mid, "name": m.get("name") or mid,
            "input": dec(p.get("input")), "output": dec(p.get("output")),
            "cacheRead": dec(p.get("cache_read")), "contextWindow": m.get("context_window"),
            "source": "blockrun", "sourceUrl": BLOCKRUN, "fetchedAt": br_at, "isBlockRun": True,
            "callUrl": "https://blockrun.ai/models/" + mid.replace("/", "-")})

    # 3. one listing per (model, provider): the exact-id one; else one price shared by all of them; else none
    per_model = defaultdict(list)
    for (c, pid), rows in sorted(groups.items()):
        unpriced = [r for r in rows if r["input"] is None or r["output"] is None]
        for r in unpriced:
            miss(r["source"], pid, r["modelId"], "NO_PRICE")
        rows = [r for r in rows if r not in unpriced]
        paid = rows
        if not paid:
            continue
        exact = [r for r in paid if tail(r["modelId"], pid) == tail(c)]
        price = lambda r: (r["input"], r["output"], r["cacheRead"])
        pool = exact or paid
        if len({price(r) for r in pool}) == 1:
            pick = sorted(pool, key=lambda r: r["modelId"])[0]
            per_model[c].append(pick)
            for r in paid:
                if r is not pick:
                    miss(r["source"], pid, r["modelId"], "OTHER_LISTING_SAME_PROVIDER" if r in pool else "SUPERSEDED_BY_EXACT_ID")
        else:
            for r in paid:
                miss(r["source"], pid, r["modelId"], "AMBIGUOUS_SAME_PROVIDER")

    # 4. models with enough providers get a page
    models, below = [], 0
    for c, rows in per_model.items():
        if len(rows) < MIN_PROVIDERS:
            below += 1
            continue
        models.append({"slug": slugify(c), "canonicalId": c, "name": display_name(c, rows),
                       "family": scope[c], "providers": rank(rows), "freeTiers": []})
    fam_order = [f for f, _, _ in FAMILIES]
    models.sort(key=lambda m: (fam_order.index(m["family"]), m["name"].lower()))
    assert len({m["slug"] for m in models}) == len(models), "slug collision"

    # 5. free tiers: one listing per (model, provider), exact id first; attached to the model page when there is one
    pages = {m["canonicalId"]: m for m in models}
    free, slugs = [], set()
    for key, rows in free_rows.items():
        per = {}
        for r in sorted(rows, key=lambda r: (not r["exact"], r["modelId"])):
            per.setdefault(r["providerId"], r)
        rows = sorted(per.values(), key=lambda r: r["provider"].lower())
        c = None if key.startswith("blockrun:") else key
        slug = slugify(c or key.split(":", 1)[1])
        if slug in slugs or (not c and slug in {slugify(x) for x in open_canon}):
            slug = "blockrun-" + slug
        slugs.add(slug)
        page_ = pages.get(c)
        if page_:
            page_["freeTiers"] = rows
        name = page_["name"] if page_ else (display_name(c, rows) if c else re.sub(r"\s*\(free\)\s*$", "", rows[0]["name"], flags=re.I))
        free.append({"slug": slug, "canonicalId": c, "name": name, "family": family_of(c) if c else None,
                     "openWeights": True if c else None, "modelPage": bool(page_),
                     "url": f"{BASE}/prices/{page_['slug']}/" if page_ else f"{BASE}/prices/free/#{slug}", "providers": rows})
    fo = fam_order + [None]
    free.sort(key=lambda f: (fo.index(f["family"]), f["name"].lower()))
    stats = {"modelsInScope": len(scope), "modelsWithPages": len(models), "modelsBelowThreshold": below,
             "providersMatched": len({r["providerId"] for m in models for r in m["providers"]}),
             "listingsRanked": sum(len(m["providers"]) for m in models), "unmatched": len(unmatched),
             "freeModels": len(free), "freeListings": sum(len(f["providers"]) for f in free),
             "freeProviders": len({r["providerId"] for f in free for r in f["providers"]})}
    unmatched.sort(key=lambda u: (u["reason"], u["providerId"], u["modelId"]))
    return models, unmatched, stats, free

# --------------------------------------------------------------- dataset ---

def row_json(r):
    out = {"rank": r["rank"], "provider": r["provider"], "providerId": r["providerId"], "modelId": r["modelId"],
           "input": s(r["input"]), "output": s(r["output"]), "cacheRead": s(r["cacheRead"]), "unit": UNIT,
           "blended": {p: s(v) for p, v in r["blended"].items()}, "contextWindow": r["contextWindow"],
           "isBlockRun": r["isBlockRun"], "region": "CN" if r["providerId"] in CHINA else None,
           "source": {"dataset": r["source"], "url": r["sourceUrl"], "fetchedAt": r["fetchedAt"]}}
    if r.get("callUrl"):
        out["callUrl"] = r["callUrl"]
    return out

def cheapest(m, preset):
    rows = [r for r in m["providers"] if r["rank"][preset] == 1]
    return rows

def model_json(m):
    return {"slug": m["slug"], "canonicalId": m["canonicalId"], "name": m["name"], "family": m["family"],
            "url": f"{BASE}/prices/{m['slug']}/", "providerCount": len(m["providers"]),
            "cheapest": {p: [r["providerId"] for r in cheapest(m, p)] for p in PRESETS},
            "json": f"{BASE}/prices/{m['slug']}.json", "markdown": f"{BASE}/prices/{m['slug']}.md",
            "providers": [row_json(r) for r in m["providers"]], "freeTiers": [free_row_json(f) for f in m["freeTiers"]]}

def free_row_json(f):
    out = {"provider": f["provider"], "providerId": f["providerId"], "modelId": f["modelId"], "free": True,
           "contextWindow": f["contextWindow"], "limits": f["limits"], "limitsSource": f["limitsSource"],
           "isBlockRun": f["isBlockRun"], "region": "CN" if f["providerId"] in CHINA else None,
           "source": {"dataset": f["source"], "url": f["sourceUrl"], "fetchedAt": f["fetchedAt"]}}
    if f.get("noKey"):
        out.update(noKey=True, callUrl=f["callUrl"], call=f["call"])
    return out

def free_json(e):
    return {"slug": e["slug"], "canonicalId": e["canonicalId"], "name": e["name"], "family": e["family"],
            "openWeights": e["openWeights"], "url": e["url"], "json": f"{BASE}/prices/free.json", "markdown": f"{BASE}/prices/free.md",
            "modelPage": e["modelPage"], "providers": [free_row_json(f) for f in e["providers"]]}

def version_of(models, free=()):
    core = [[f["slug"], r["providerId"], r["modelId"], "free", r["contextWindow"]] for f in free for r in f["providers"]] + [[m["slug"], r["providerId"], r["modelId"], s(r["input"]), s(r["output"]), s(r["cacheRead"]), r["contextWindow"]]
            for m in models for r in m["providers"]]
    return hashlib.sha256(json.dumps(sorted(core, key=str), separators=(",", ":")).encode()).hexdigest()[:16]

def presets_json():
    return {p: {"input": w[0], "cacheRead": w[1], "output": w[2], "label": PRESET_LABEL[p]} for p, w in PRESETS.items()}

FORMULA = "blended = (input% x input price + cacheRead% x cache-read price + output% x output price) / 100"

# ------------------------------------------------------------- rendering ---

E = lambda x: html.escape(str(x), quote=True)
def money(x, places=None):
    """List prices print exactly as listed; only derived (blended) numbers are rounded."""
    if x is None:
        return "—"
    if places is None:
        return "$" + s(x)
    q = x.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP) if x.as_tuple().exponent < -places else x
    return "$" + s(q)
def ctx(n):
    return f"{n:,}" if isinstance(n, int) else "—"
def cn_tag(r):
    return ' <span class="tag cn">China region</span>' if r["providerId"] in CHINA else ""

def names(rows):
    n = [r["provider"] for r in rows]
    return n[0] if len(n) == 1 else ", ".join(n[:-1]) + " and " + n[-1]

CSS = """:root{--paper:#EEEAE1;--surface:#E3DED2;--line:#D3D1CA;--line-2:#A9ADAA;--ink:#0F1B24;--prose:#23303A;--dim:#505C65;--accent:#25466B;--bronze:#8C6A3F;--ok:#44603F;--body:"Manrope",system-ui,-apple-system,"Segoe UI",sans-serif;--mono:"Geist Mono","SF Mono",ui-monospace,Menlo,monospace}
@media (prefers-color-scheme:dark){:root{--paper:#1C1B19;--surface:#26241F;--line:#3A362F;--line-2:#4A453C;--ink:#EEEAE1;--prose:#D9D3C7;--dim:#BDB5A6;--accent:#8FB8D8;--bronze:#C9A25D;--ok:#9CC496;color-scheme:dark}}
*{box-sizing:border-box}html,body{margin:0}body{background:var(--paper);color:var(--prose);font-family:var(--body);font-size:16px;line-height:1.6;-webkit-font-smoothing:antialiased}
.wrap{max-width:1180px;margin:0 auto;padding:0 20px}a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
h1,h2{color:var(--ink);font-weight:600;letter-spacing:-.015em;line-height:1.15;text-wrap:balance}h1{font-size:clamp(30px,4.6vw,46px);margin:8px 0 16px}h2{font-size:24px;margin:40px 0 12px}
p{max-width:72ch}.lead{font-size:19px;color:var(--ink)}.dim{color:var(--dim);font-size:14px}.mono{font-family:var(--mono);font-variant-numeric:tabular-nums}
header.top{border-bottom:1px solid var(--line)}header.top .wrap{display:flex;align-items:center;justify-content:space-between;height:60px;gap:16px}
.brand{display:flex;align-items:center;gap:10px;color:var(--ink);font-weight:700}.brand img{width:28px;height:28px}nav a{margin-left:20px;color:var(--prose);font-size:15px}
.crumbs{font-size:14px;color:var(--dim);margin-top:28px}.box{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:14px 18px;margin:18px 0;font-size:15px}
.tbl{overflow-x:auto;border:1px solid var(--line);border-radius:12px;margin:12px 0}table{border-collapse:collapse;width:100%;font-size:14px}
th,td{padding:9px 12px;text-align:right;border-bottom:1px solid var(--line);white-space:nowrap;font-variant-numeric:tabular-nums}th{color:var(--dim);font-weight:600;background:var(--surface);position:sticky;top:0}
th:first-child,td:first-child,th.l,td.l{text-align:left}tr:last-child td{border-bottom:0}tr.br td{background:color-mix(in srgb,var(--accent) 7%,transparent)}
.tag{display:inline-block;font:600 11px var(--mono);letter-spacing:.04em;text-transform:uppercase;color:var(--ok);border:1px solid var(--ok);border-radius:999px;padding:1px 7px;margin-left:6px}
.tag.cn{color:var(--bronze);border-color:var(--bronze)}.tag.free{color:var(--accent);border-color:var(--accent)}.call{font-size:12px;margin-left:6px}td.wrap{white-space:normal;text-align:left;min-width:260px}.faq details{border-top:1px solid var(--line);padding:14px 0}.faq summary{cursor:pointer;color:var(--ink);font-weight:600}.faq p{margin:8px 0 0}
footer{margin-top:56px;border-top:1px solid var(--line);padding:28px 0 40px;font-size:14px;color:var(--dim)}footer p{margin:6px 0}
@media (max-width:700px){nav a.hide-sm{display:none}}"""

def page(path, title, desc, body, jsonld, version, fetched):
    md, js = twins(path)
    ld = "\n".join(f'<script type="application/ld+json">{json.dumps(j, separators=(",", ":"))}</script>' for j in jsonld)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{BASE}{path}">
<link rel="alternate" type="text/markdown" href="{md}">
<link rel="alternate" type="application/json" href="{js}">
<meta name="savingrabbit-data-version" content="{version}">
<meta property="og:type" content="website"><meta property="og:url" content="{BASE}{path}"><meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}"><meta property="og:image" content="{BASE}/og.png">
<link rel="icon" href="/favicon.ico" sizes="any"><link rel="icon" href="/logo.svg" type="image/svg+xml">
<link rel="stylesheet" href="/prices/prices.css">
{ld}
</head>
<body>
<header class="top"><div class="wrap"><a class="brand" href="/"><img src="/logo.svg" alt="" width="28" height="28">SavingRabbit</a>
<nav><a href="/prices/">Model prices</a><a class="hide-sm" href="/prices/methodology/">Methodology</a><a class="hide-sm" href="/llms.txt">For agents</a></nav></div></header>
<main class="wrap">
{body}
</main>
<footer><div class="wrap">
<p>SavingRabbit is run by <a href="https://blockrun.ai">BlockRun</a>. Prices from <a href="https://models.dev">models.dev</a> (MIT) and <a href="{BLOCKRUN}">BlockRun's live model feed</a>, fetched {E(fetched)}. Data version <span class="mono">{version}</span>.</p>
<p>This page as <a href="{md}">Markdown</a> · <a href="{js}">JSON</a> · For agents: <a href="/llms.txt">llms.txt</a> · <a href="/prices/contract.json">contract.json</a> · <a href="/openapi.json">OpenAPI</a> · <a href="/.well-known/mcp.json">MCP server</a> · <a href="/.well-known/api-catalog">API catalog</a> · <a href="/prices/methodology/">Methodology</a></p>
</div></footer>
</body>
</html>
"""

def twins(path):
    """/prices/ -> /prices.md, /prices/x/ -> /prices/x.md (same for .json)."""
    stem = path.rstrip("/") or "/index"
    return stem + ".md", stem + ".json"

def md_footer(path, version, fetched):
    md, js = twins(path)
    return (f"\n---\nWeb page: {BASE}{path} · This page as JSON: {BASE}{js} · Data version: {version} · "
            f"Prices as of: {fetched}\nSavingRabbit is run by BlockRun. Price data: models.dev (MIT) and {BLOCKRUN}.\n")

def lead_sentence(m, date):
    top = cheapest(m, "chat")
    r = top[0]
    where = names(top)
    return (f"As of {date}, the cheapest listed price for {m['name']} is {money(r['input'])}/{money(r['output'])} "
            f"per million input/output tokens on {where}; {len(m['providers'])} providers listed.")

def faq(m, date, version):
    out, n = [], len(m["providers"])
    for p, q in (("chat", f"Which provider is cheapest for {m['name']}?"),
                 ("coding", f"Which provider is cheapest for {m['name']} in coding agents with prompt caching?"),
                 ("long_output", f"Which provider is cheapest for {m['name']} when outputs are long?")):
        top = cheapest(m, p)
        w = PRESETS[p]
        if not top:
            out.append((q, f"As of {date}, no listed provider publishes a cache-read price for {m['name']}, so the coding preset cannot rank them."))
            continue
        r = top[0]
        out.append((q, f"As of {date}, {names(top)}: {money(r['input'])} input, {money(r['output'])} output"
                       + (f", {money(r['cacheRead'])} cache read" if r["cacheRead"] is not None else "")
                       + f" per 1M tokens, a blended {money(r['blended'][p], 4)} per 1M on the {PRESET_LABEL[p].lower()} preset "
                       f"({w[0]}% input, {w[1]}% cache read, {w[2]}% output). Ranked among {n} providers."))
    cws = sorted({r["contextWindow"] for r in m["providers"] if r["contextWindow"]})
    if cws:
        out.append((f"What context window does {m['name']} have?",
                     f"All {n} providers list {ctx(cws[0])} tokens." if len(cws) == 1 else
                     f"Listed context windows range from {ctx(cws[0])} to {ctx(cws[-1])} tokens across the {n} providers; check the table for each provider."))
    out.append((f"How often are {m['name']} prices updated?",
                 f"The page is rebuilt daily from models.dev and BlockRun's live model feed. These prices were fetched on {date} (data version {version})."))
    return out

def render_model(m, version, fetched, date):
    path = f"/prices/{m['slug']}/"
    sentence = lead_sentence(m, date)
    n = len(m["providers"])
    rows = []
    for r in m["providers"]:
        prov = E(r["provider"]) + cn_tag(r)
        if r["rank"]["chat"] == 1:
            prov += ' <span class="tag">cheapest</span>'
        if r["isBlockRun"]:
            prov += f' <a class="call" href="{E(r["callUrl"])}">Call via BlockRun</a>'
        cls = ' class="br"' if r["isBlockRun"] else ""
        rows.append(f'<tr{cls}><td class="mono">{r["rank"]["chat"] or "—"}</td><td class="l">{prov}</td>'
                    f'<td>{money(r["input"])}</td><td>{money(r["output"])}</td><td>{money(r["cacheRead"])}</td>'
                    + "".join(f'<td>{money(r["blended"][p], 4)}</td>' for p in PRESETS)
                    + f'<td>{ctx(r["contextWindow"])}</td><td class="l"><a href="{E(r["sourceUrl"])}" rel="nofollow">{"BlockRun feed" if r["isBlockRun"] else "models.dev · provider docs"}</a></td>'
                    f'<td class="mono">{r["fetchedAt"][:10]}</td></tr>')
    for f in m["freeTiers"]:
        prov = E(f["provider"]) + cn_tag(f) + ' <span class="tag free">free</span>'
        if f.get("noKey"):
            prov += f' <a class="call" href="{E(f["callUrl"])}">Call free, no key</a>'
        cls = ' class="br"' if f["isBlockRun"] else ""
        rows.append(f'<tr{cls}><td class="mono">—</td><td class="l">{prov}</td><td>free</td><td>free</td><td>—</td>'
                    + '<td>—</td>' * len(PRESETS)
                    + f'<td>{ctx(f["contextWindow"])}</td><td class="l"><a href="{E(f["sourceUrl"])}" rel="nofollow">{"BlockRun feed" if f["isBlockRun"] else "models.dev · provider docs"}</a></td>'
                    f'<td class="mono">{f["fetchedAt"][:10]}</td></tr>')
    free = ('<p class="dim">Rows marked free are $0 listings (free tiers). They are true listings but are not ranked against paid rows. '
            'All free tiers: <a href="/prices/free/">free open-model APIs</a>.</p>' if m["freeTiers"] else "")
    unranked = [r["provider"] for r in m["providers"] if r["rank"]["coding"] is None]
    note = (f'<p class="dim">Not ranked on the coding preset because no cache-read price is listed: {E(", ".join(unranked))}.</p>' if unranked else "")
    qa = faq(m, date, version)
    body = f"""<p class="crumbs"><a href="/prices/">Model prices</a> / {E(m['family'])} / {E(m['name'])}</p>
<h1>{E(m['name'])} API price: {n} providers compared</h1>
<p class="lead">{E(sentence)}</p>
<div class="box">Sorted by blended price on the chat preset. {E(FORMULA)}. Presets (input / cache read / output): chat 75/0/25, coding 20/70/10, long output 35/0/65. Prices in USD per 1M tokens, as each provider lists them; canonical id <span class="mono">{E(m['canonicalId'])}</span>.</div>
<div class="tbl"><table>
<thead><tr><th>#</th><th class="l">Provider</th><th>Input</th><th>Output</th><th>Cache read</th><th>Chat</th><th>Coding</th><th>Long output</th><th>Context</th><th class="l">Source</th><th>Fetched</th></tr></thead>
<tbody>
{chr(10).join(rows)}
</tbody></table></div>
{note}
{free}
<h2>FAQ</h2>
<div class="faq">
{chr(10).join(f"<details open><summary>{E(q)}</summary><p>{E(a)}</p></details>" for q, a in qa)}
</div>
<p class="dim">How these numbers are collected and matched: <a href="/prices/methodology/">methodology</a>. Agents: <span class="mono">GET {BASE}/api/v1/prices?model={E(m['slug'])}</span></p>"""
    prices = [r for r in m["providers"]]
    blended = [r["blended"]["chat"] for r in prices]
    jsonld = [{"@context": "https://schema.org", "@type": "Product", "name": f"{m['name']} API",
               "description": sentence, "category": "LLM API", "url": f"{BASE}{path}",
               "offers": {"@type": "AggregateOffer", "priceCurrency": "USD", "offerCount": n,
                          "lowPrice": s(min(blended)), "highPrice": s(max(blended)),
                          "description": "Blended price per 1M tokens, chat preset (75% input, 25% output)",
                          "offers": [{"@type": "Offer", "seller": {"@type": "Organization", "name": r["provider"]},
                                      "url": r.get("callUrl") or r["sourceUrl"], "priceCurrency": "USD",
                                      "priceSpecification": [
                                          {"@type": "UnitPriceSpecification", "name": "input", "price": s(r["input"]), "priceCurrency": "USD", "unitText": "1M input tokens"},
                                          {"@type": "UnitPriceSpecification", "name": "output", "price": s(r["output"]), "priceCurrency": "USD", "unitText": "1M output tokens"}]}
                                     for r in prices]}},
              {"@context": "https://schema.org", "@type": "FAQPage",
               "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa]}]
    title = f"{m['name']} API Price: {n} Providers Compared ({date[:7]}) | SavingRabbit"
    html_ = page(path, title, sentence, body, jsonld, version, fetched)

    md = [f"# {m['name']} API price: {n} providers compared", "", sentence, "",
          f"Sorted by blended price on the chat preset. {FORMULA}. Presets (input / cache read / output): chat 75/0/25, coding 20/70/10, long output 35/0/65. USD per 1M tokens. Canonical id: `{m['canonicalId']}`.", "",
          "| # | Provider | Input | Output | Cache read | Chat | Coding | Long output | Context | Source | Fetched |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in m["providers"]:
        prov = r["provider"] + (" (China region)" if r["providerId"] in CHINA else "") + (" (cheapest)" if r["rank"]["chat"] == 1 else "") + (f" · [Call via BlockRun]({r['callUrl']})" if r["isBlockRun"] else "")
        md.append(f"| {r['rank']['chat'] or '—'} | {prov} | {money(r['input'])} | {money(r['output'])} | {money(r['cacheRead'])} | "
                  + " | ".join(money(r["blended"][p], 4) for p in PRESETS)
                  + f" | {ctx(r['contextWindow'])} | [{r['source']}]({r['sourceUrl']}) | {r['fetchedAt'][:10]} |")
    if unranked:
        md += ["", f"Not ranked on the coding preset (no cache-read price listed): {', '.join(unranked)}."]
    if m["freeTiers"]:
        md += ["", "Free tiers ($0 listings, not ranked against paid rows):", ""]
        for f in m["freeTiers"]:
            md.append(f"- **{f['provider']}**{' (China region)' if f['providerId'] in CHINA else ''} (Free) · `{f['modelId']}` · context {ctx(f['contextWindow'])}"
                      + (f" · {f['limits']}" if f["limits"] else "") + f" · source {f['sourceUrl']}"
                      + (f" · call with no key: `{f['call']}`" if f.get("noKey") else ""))
        md.append(f"\nAll free tiers: {BASE}/prices/free/")
    md += ["", "## FAQ", ""] + [f"**{q}**\n\n{a}\n" for q, a in qa]
    md.append(f"Agents: `GET {BASE}/api/v1/prices?model={m['slug']}&preset=chat|coding|long_output`")
    md_ = "\n".join(md) + md_footer(path, version, fetched)
    return path, html_, md_

def render_index(models, version, fetched, date, stats):
    path = "/prices/"
    fams = []
    for m in models:
        if m["family"] not in fams:
            fams.append(m["family"])
    provs = stats["providersMatched"]
    sentence = (f"As of {date}, {len(models)} open-weight models ({', '.join(fams)}) with prices from {provs} providers; "
                f"cheapest is by blended chat price (75% input, 25% output).")
    rows, mdrows = [], []
    for m in models:
        top = cheapest(m, "chat")
        r = top[0]
        rows.append(f'<tr><td class="l"><a href="/prices/{m["slug"]}/">{E(m["name"])}</a></td><td class="l">{E(m["family"])}</td>'
                    f'<td class="l">{E(names(top))}</td><td>{money(r["input"])}</td><td>{money(r["output"])}</td><td>{money(r["cacheRead"])}</td>'
                    f'<td>{len(m["providers"])}</td></tr>')
        mdrows.append(f"| [{m['name']}]({BASE}/prices/{m['slug']}/) | {m['family']} | {names(top)} | {money(r['input'])} | {money(r['output'])} | {money(r['cacheRead'])} | {len(m['providers'])} |")
    body = f"""<p class="crumbs">Model prices</p>
<h1>Open-model API prices, one table</h1>
<p class="lead">{E(sentence)}</p>
<div class="box">Each row links to every provider for that model, ranked on three usage presets. Providers attach to a model only by exact model id; anything that does not match is left off the page. Prices in USD per 1M tokens. <a href="/prices/methodology/">Methodology</a> · <a href="/prices/free/">Free open-model APIs</a>.</div>
<div class="tbl"><table>
<thead><tr><th class="l">Model</th><th class="l">Family</th><th class="l">Cheapest provider</th><th>Input</th><th>Output</th><th>Cache read</th><th>Providers</th></tr></thead>
<tbody>
{chr(10).join(rows)}
</tbody></table></div>
<p class="dim">Whole dataset: <a href="/prices.json">/prices.json</a> · Query one model: <span class="mono">GET {BASE}/api/v1/prices?model=&lt;name&gt;</span></p>"""
    jsonld = [{"@context": "https://schema.org", "@type": "Dataset", "name": "Open-model LLM API prices by provider",
               "description": sentence, "url": f"{BASE}{path}", "dateModified": fetched, "temporalCoverage": fetched,
               "creator": {"@type": "Organization", "name": "SavingRabbit by BlockRun", "url": BASE},
               "isBasedOn": ["https://models.dev", BLOCKRUN],
               "variableMeasured": ["input price per 1M tokens (USD)", "output price per 1M tokens (USD)", "cache-read price per 1M tokens (USD)", "context window"],
               "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{BASE}/prices.json"},
                                {"@type": "DataDownload", "encodingFormat": "text/markdown", "contentUrl": f"{BASE}/prices.md"}]}]
    title = f"Open-Model LLM API Prices Compared: DeepSeek, Kimi, GLM, Qwen ({date[:7]}) | SavingRabbit"
    html_ = page(path, title, sentence, body, jsonld, version, fetched)
    md = ["# Open-model API prices, one table", "", sentence, "",
          "| Model | Family | Cheapest provider | Input | Output | Cache read | Providers |", "|---|---|---|---|---|---|---|"] + mdrows
    md += ["", f"Whole dataset: {BASE}/prices.json · Query: `GET {BASE}/api/v1/prices?model=<name>` · Methodology: {BASE}/prices/methodology/"]
    return path, html_, "\n".join(md) + md_footer(path, version, fetched)

def render_free(free, version, fetched, date, stats):
    path = "/prices/free/"
    sentence = (f"As of {date}, {stats['freeModels']} open-weight models have a free ($0) API listing from "
                f"{stats['freeProviders']} providers. Limits are shown where the provider documents them; free rows are not ranked.")
    rows, md = [], []
    for e in free:
        model = (f'<a href="{E(e["url"])}">{E(e["name"])}</a>' if e["modelPage"] else E(e["name"]))
        for i, f in enumerate(e["providers"]):
            prov = E(f["provider"]) + cn_tag(f) + ' <span class="tag free">free</span>'
            if f.get("noKey"):
                prov += f' <a class="call" href="{E(f["callUrl"])}">Call free, no key</a>'
            lim = E(f["limits"]) + (f' (<a href="{E(f["limitsSource"])}">source</a>)' if f["limitsSource"] else "") if f["limits"] else "Not listed in source"
            cls = ' class="br"' if f["isBlockRun"] else ""
            rows.append(f'<tr{cls}><td class="l"{" id=" + chr(34) + E(e["slug"]) + chr(34) if i == 0 else ""}>{model if i == 0 else ""}</td>'
                        f'<td class="l">{"yes" if e["openWeights"] else "not verified"}</td><td class="l">{prov}</td>'
                        f'<td class="l mono">{E(f["modelId"])}</td><td class="wrap">{lim}</td><td>{ctx(f["contextWindow"])}</td>'
                        f'<td class="l"><a href="{E(f["sourceUrl"])}" rel="nofollow">{"BlockRun feed" if f["isBlockRun"] else "models.dev · provider docs"}</a></td>'
                        f'<td class="mono">{f["fetchedAt"][:10]}</td></tr>')
            md.append(f"| {e['name'] if i == 0 else ''} | {'yes' if e['openWeights'] else 'not verified'} | {f['provider']} | `{f['modelId']}` | "
                      f"{f['limits'] or 'Not listed in source'} | {ctx(f['contextWindow'])} | {f['sourceUrl']} | {f['fetchedAt'][:10]} |")
    body = f"""<p class="crumbs"><a href="/prices/">Model prices</a> / Free</p>
<h1>Free open-model APIs</h1>
<p class="lead">{E(sentence)}</p>
<div class="box">A free row is a $0 listing from models.dev or a free model in BlockRun's feed. Open weights "yes" means most models.dev listings mark the model open-weight; "not verified" means the listing did not match a models.dev model by exact id. Paid prices for the same models: <a href="/prices/">model prices</a>.</div>
<div class="tbl"><table>
<thead><tr><th class="l">Model</th><th class="l">Open weights</th><th class="l">Provider</th><th class="l">Model id</th><th class="l">Limits</th><th>Context</th><th class="l">Source</th><th>Fetched</th></tr></thead>
<tbody>
{chr(10).join(rows)}
</tbody></table></div>
<p class="dim">Agents: <span class="mono">GET {BASE}/api/v1/prices?model=&lt;name&gt;&amp;free=true</span> · Whole list: <a href="/prices/free.json">/prices/free.json</a></p>"""
    jsonld = [{"@context": "https://schema.org", "@type": "Dataset", "name": "Free open-model LLM API tiers by provider",
               "description": sentence, "url": f"{BASE}{path}", "dateModified": fetched, "temporalCoverage": fetched,
               "creator": {"@type": "Organization", "name": "SavingRabbit by BlockRun", "url": BASE},
               "isBasedOn": ["https://models.dev", BLOCKRUN],
               "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{BASE}/prices/free.json"},
                                {"@type": "DataDownload", "encodingFormat": "text/markdown", "contentUrl": f"{BASE}/prices/free.md"}]}]
    html_ = page(path, f"Free Open-Model LLM APIs: {stats['freeModels']} Models, Free Tiers by Provider ({date[:7]}) | SavingRabbit",
                 sentence, body, jsonld, version, fetched)
    mdt = ["# Free open-model APIs", "", sentence, "",
           "| Model | Open weights | Provider | Model id | Limits | Context | Source | Fetched |", "|---|---|---|---|---|---|---|---|"] + md
    mdt += ["", f"Agents: `GET {BASE}/api/v1/prices?model=<name>&free=true` · JSON: {BASE}/prices/free.json"]
    return path, html_, "\n".join(mdt) + md_footer(path, version, fetched)

def methodology(stats, version, fetched):
    return {"schema": SCHEMAS["methodology"], "version": {"id": version, "fetchedAt": fetched},
            "sources": [{"name": "models.dev", "url": MODELS_DEV, "license": "MIT", "use": "provider listings and prices"},
                        {"name": "BlockRun model feed", "url": BLOCKRUN, "use": "BlockRun's own listing, one row like any other"}],
            "scope": {"families": [f for f, _, _ in FAMILIES], "openWeightsOnly": True,
                      "rule": "canonical model whose lab and name match a family, not an embedding/guard/OCR/base model, and marked open-weights by most models.dev listings",
                      "minProvidersForPage": MIN_PROVIDERS},
            "normalization": [
                "A listing attaches to a model by models.dev's canonical_model_id when present.",
                "Otherwise by exact id: lowercase the provider's model id and keep the part after the last '/'; it must equal the canonical model's id the same way. Fireworks ids read '5p3' as '5.3'.",
                "A tail shared by two canonical models matches neither.",
                "One listing per provider per model: the listing whose id matches exactly; if none, the provider's listings are used only when they all carry the same price; otherwise none is used.",
                "$0 listings are free tiers: listed with a Free badge and on /prices/free/ (any open-weight chat model), never ranked against paid rows. BlockRun's free models are listed under BlockRun's own id when they do not match a models.dev model exactly.",
                "Listings with no price and anything named uncensored/abliterated are not used. Everything not attached is in /prices.json under 'unmatched' with a reason code, never on a page.",
                "Different checkpoints are different models (DeepSeek V4.1 Flash and V4.1 Flash 1017 are two pages).",
                "Base price only: long-context surcharges and regional variants are not blended in."],
            "presets": presets_json(), "formula": FORMULA, "unit": UNIT,
            "ranking": "Competition ranking on blended price (ties share a rank). Presets that need a cache-read price leave providers without one unranked. 'Cheapest' marks rank 1 only, computed at build time.",
            "providers": {"included": [{"id": k, "name": v, "kind": "first-party" if k in FIRST_PARTY else "host or aggregator"} for k, v in PROVIDERS.items()]
                          + [{"id": "blockrun", "name": "BlockRun", "kind": "aggregator (runs this site; ranked like any other row)"}],
                          "excluded": EXCLUDED_KINDS},
            "notes": NOTES, "aliases": aliases_json()["aliases"], "aliasesRejected": aliases_json()["rejected"],
            "updates": "Rebuilt daily. fetchedAt is when this site fetched the source, not when the provider changed its price.",
            "stats": stats}

def aliases_json():
    return {"schema": "savingrabbit.aliases/v1",
            "rule": "A BlockRun id that does not match a models.dev model exactly is attached to one only when BlockRun's own feed or docs name the upstream model unambiguously.",
            "aliases": [{"blockrunId": k, "canonicalId": c, "justification": j, "source": src} for k, (c, j, src) in ALIASES.items()],
            "rejected": [{"blockrunId": k, "reason": r} for k, r in ALIAS_REJECTED.items()]}

def render_methodology(meta, version, fetched):
    path = "/prices/methodology/"
    inc = ", ".join(p["name"] for p in meta["providers"]["included"])
    li = lambda xs: "\n".join(f"<li>{E(x)}</li>" for x in xs)
    st = meta["stats"]
    body = f"""<p class="crumbs"><a href="/prices/">Model prices</a> / Methodology</p>
<h1>How the price tables are built</h1>
<p class="lead">Prices fetched {E(fetched)}, data version <span class="mono">{version}</span>. {st['modelsWithPages']} models, {st['providersMatched']} providers, {st['listingsRanked']} ranked listings, {st['unmatched']} listings left unmatched.</p>
<h2>Sources</h2>
<ul><li><a href="https://models.dev">models.dev</a> (MIT): provider listings, prices and context windows, <span class="mono">{MODELS_DEV}</span>.</li>
<li>BlockRun's live model feed, <span class="mono">{BLOCKRUN}</span>. BlockRun runs this site; its listing is one row, ranked by the same formula, never pinned.</li></ul>
<h2>Scope</h2>
<p>Open-weight chat models in these families: {E(", ".join(meta['scope']['families']))}. A model gets a page when at least {MIN_PROVIDERS} providers list a paid price.</p>
<h2>Matching rules</h2>
<ol>{li(meta['normalization'])}</ol>
<h2>Blended price</h2>
<p class="mono">{E(FORMULA)}</p>
<ul><li>Chat: 75% input, 0% cache read, 25% output.</li><li>Coding: 20% input, 70% cache read, 10% output.</li><li>Long output: 35% input, 0% cache read, 65% output.</li></ul>
<p>{E(meta['ranking'])}</p>
<h2>Notes on providers</h2>
<ul>{li(meta['notes'])}</ul>
<h2>BlockRun aliases</h2>
<p>A BlockRun id that does not match a models.dev model exactly is attached to one only when BlockRun's own feed or docs name the upstream model unambiguously. Machine-readable: <a href="/prices/aliases.json">/prices/aliases.json</a>.</p>
<div class="tbl"><table><thead><tr><th class="l">BlockRun id</th><th class="l">Attached to</th><th class="l">Justification</th></tr></thead><tbody>
{"".join(f'<tr><td class="l mono">{E(a["blockrunId"])}</td><td class="l mono">{E(a["canonicalId"])}</td><td class="wrap">{E(a["justification"])} (<a href="{E(a["source"])}">source</a>)</td></tr>' for a in meta["aliases"])}
</tbody></table></div>
<p>Not attached:</p><ul>{"".join(f'<li><span class="mono">{E(a["blockrunId"])}</span>: {E(a["reason"])}</li>' for a in meta["aliasesRejected"])}</ul>
<h2>Providers</h2>
<p>Included: {E(inc)}.</p>
<p>Excluded:</p><ul>{li(meta['providers']['excluded'])}</ul>
<h2>Updates</h2>
<p>{E(meta['updates'])}</p>"""
    jsonld = [{"@context": "https://schema.org", "@type": "WebPage", "name": "SavingRabbit price methodology", "url": f"{BASE}{path}", "dateModified": fetched}]
    html_ = page(path, "Methodology: How SavingRabbit Ranks LLM API Prices | SavingRabbit",
                 "Data sources, exact-id matching rules, blended-price presets and the provider list behind SavingRabbit's open-model API price tables.",
                 body, jsonld, version, fetched)
    md = ["# How the price tables are built", "", f"Prices fetched {fetched}, data version {version}. {st['modelsWithPages']} models, {st['providersMatched']} providers, {st['listingsRanked']} ranked listings, {st['unmatched']} listings unmatched.", "",
          "## Sources", "", f"- models.dev (MIT): {MODELS_DEV}", f"- BlockRun model feed: {BLOCKRUN} (BlockRun runs this site; one row, never pinned)", "",
          "## Scope", "", f"Open-weight chat models: {', '.join(meta['scope']['families'])}. Page when at least {MIN_PROVIDERS} providers list a paid price.", "",
          "## Matching rules", ""] + [f"{i}. {x}" for i, x in enumerate(meta["normalization"], 1)] + [
          "", "## Blended price", "", f"`{FORMULA}`", "", "- Chat 75/0/25", "- Coding 20/70/10", "- Long output 35/0/65 (input / cache read / output %)", "", meta["ranking"], "",
          "## Notes on providers", ""] + [f"- {x}" for x in meta["notes"]] + [
          "", "## BlockRun aliases", "", f"Attached only when BlockRun's own feed or docs name the upstream unambiguously. JSON: {BASE}/prices/aliases.json", "",
          "| BlockRun id | Attached to | Justification |", "|---|---|---|"] + [
          f"| `{a['blockrunId']}` | `{a['canonicalId']}` | {a['justification']} ({a['source']}) |" for a in meta["aliases"]] + [
          "", "Not attached:"] + [f"- `{a['blockrunId']}`: {a['reason']}" for a in meta["aliasesRejected"]] + [
          "", "## Providers", "", f"Included: {inc}.", "", "Excluded:"] + [f"- {x}" for x in meta["providers"]["excluded"]] + ["", "## Updates", "", meta["updates"]]
    return path, html_, "\n".join(md) + md_footer(path, version, fetched)

# ---------------------------------------------------------- agent files ---

ENDPOINTS = [
    {"name": "prices", "method": "GET", "path": "/api/v1/prices", "schema": SCHEMAS["prices"],
     "summary": "Providers for one model, ranked by blended price on a preset; includes the cheapest row.",
     "parameters": [{"name": "model", "required": True, "description": "slug, canonical id or model name; fuzzy names go through resolve"},
                    {"name": "preset", "required": False, "enum": list(PRESETS), "default": "chat"},
                    {"name": "limit", "required": False, "type": "integer", "minimum": 1, "maximum": 50, "default": 20},
                    {"name": "free", "required": False, "type": "boolean", "default": False, "description": "true: return the model's free ($0) tiers instead of ranked paid prices"},
                    {"name": "version", "required": False, "description": "pin a data version; a stale pin returns 409 VERSION_CHANGED"}]},
    {"name": "resolve", "method": "GET", "path": "/api/v1/resolve", "schema": SCHEMAS["resolve"],
     "summary": "Map a name like 'deepseek flash' to a canonical slug. Ambiguous names return status NEEDS_CLARIFICATION with candidates; nothing is guessed.",
     "parameters": [{"name": "q", "required": True}, {"name": "free", "required": False, "type": "boolean", "default": False, "description": "true: search models that have a free tier"}, {"name": "version", "required": False}]},
    {"name": "models", "method": "GET", "path": "/api/v1/models", "schema": SCHEMAS["models"],
     "summary": "Every canonical model with slug, family, provider count and cheapest chat price.",
     "parameters": [{"name": "family", "required": False, "enum": [f for f, _, _ in FAMILIES]}, {"name": "version", "required": False}]}]
ERRORS = {"INVALID_PARAMETER": 400, "MODEL_NOT_FOUND": 404, "NOT_FOUND": 404, "METHOD_NOT_ALLOWED": 405, "VERSION_CHANGED": 409}
MCP_TOOLS = ["get_prices", "resolve_model", "list_models", "compare_providers"]

def contract(version, fetched):
    return {"schema": SCHEMAS["contract"], "version": {"id": version, "fetchedAt": fetched}, "base": BASE,
            "summary": "Open-weight LLM API prices by provider, ranked by blended price. Free, anonymous, read-only.",
            "endpoints": ENDPOINTS, "presets": presets_json(), "formula": FORMULA, "units": [UNIT],
            "priceFormat": "decimal string, USD per 1M tokens; null means the provider lists no such price",
            "versioning": {"header": "x-savingrabbit-version", "pinParameter": "version", "conflictStatus": 409,
                           "onConflict": "re-read /api/v1/models (or this file) and retry once without the stale pin"},
            "caching": {"lists": "Cache-Control: public, max-age=60 and an ETag; send If-None-Match for 304"},
            "errors": {"schema": SCHEMAS["error"], "shape": {"schema": SCHEMAS["error"], "error": {"code": "...", "message": "...", "parameter": "...", "allowed": ["..."]}, "help": "url", "version": {}},
                       "codes": ERRORS},
            "statuses": {"RESOLVED": "one model matched", "NEEDS_CLARIFICATION": "several models match; ask the user which one, using candidates[]"},
            "mcp": {"url": f"{BASE}/mcp", "transport": "streamable-http (JSON responses, stateless)", "authentication": "none",
                    "tools": MCP_TOOLS, "serverCard": f"{BASE}/.well-known/mcp.json"},
            "files": {"dataset": f"{BASE}/prices.json", "free": f"{BASE}/prices/free.json", "aliases": f"{BASE}/prices/aliases.json", "modelJson": f"{BASE}/prices/{{slug}}.json", "modelMarkdown": f"{BASE}/prices/{{slug}}.md",
                      "llms": f"{BASE}/llms.txt", "openapi": f"{BASE}/openapi.json", "apiCatalog": f"{BASE}/.well-known/api-catalog",
                      "methodology": f"{BASE}/prices/methodology.json"},
            "contentNegotiation": "Any page answers Accept: text/markdown with its .md twin and Accept: application/json with its JSON twin.",
            "rules": ["Quote prices with their unit and fetchedAt date.", "Do not describe a listed price as what a user will actually pay.",
                      "'Cheapest' means rank 1 on the named preset at the given data version, nothing more."]}

def openapi(version):
    err = {"description": "typed error", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}}
    def params(ep):
        out = []
        for p in ep["parameters"]:
            sch = {"type": p.get("type", "string")}
            for k in ("enum", "default", "minimum", "maximum"):
                if k in p:
                    sch[k] = p[k]
            out.append({"name": p["name"], "in": "query", "required": p["required"], "schema": sch, "description": p.get("description", "")})
        return out
    paths = {ep["path"]: {"get": {"operationId": ep["name"], "summary": ep["summary"], "parameters": params(ep),
                                  "responses": {"200": {"description": ep["schema"], "content": {"application/json": {"schema": {"type": "object", "properties": {"schema": {"const": ep["schema"]}, "version": {"$ref": "#/components/schemas/Version"}}}}}},
                                                **{str(c): err for c in sorted({ERRORS[k] for k in ERRORS if k != "METHOD_NOT_ALLOWED"})}}}}
             for ep in ENDPOINTS}
    return {"openapi": "3.1.0", "info": {"title": "SavingRabbit open-model price API", "version": f"1.0.0+{version}",
                                         "description": "Free, anonymous, read-only. Prices are decimal strings in USD per 1M tokens."},
            "servers": [{"url": BASE}], "paths": paths,
            "components": {"schemas": {"Version": {"type": "object", "properties": {"id": {"type": "string"}, "fetchedAt": {"type": "string", "format": "date-time"}}},
                                       "Error": {"type": "object", "properties": {"schema": {"const": SCHEMAS["error"]}, "error": {"type": "object", "properties": {"code": {"enum": list(ERRORS)}, "message": {"type": "string"}}}, "help": {"type": "string"}}}}}}

def api_catalog():
    return {"linkset": [{"anchor": f"{BASE}/api/v1/",
                         "service-desc": [{"href": f"{BASE}/openapi.json", "type": "application/openapi+json"}],
                         "service-doc": [{"href": f"{BASE}/llms.txt", "type": "text/plain"}],
                         "service-meta": [{"href": f"{BASE}/prices/contract.json", "type": "application/json"}]},
                        {"anchor": f"{BASE}/mcp", "service-desc": [{"href": f"{BASE}/.well-known/mcp.json", "type": "application/json"}]}]}

def mcp_card(version):
    return {"protocolVersion": "2025-11-25", "serverInfo": {"name": "savingrabbit-prices", "version": f"1.0.0+{version}"},
            "description": "Open-weight LLM API prices by provider. Anonymous and read-only.",
            "transport": {"type": "streamable-http", "url": f"{BASE}/mcp"}, "authentication": {"required": False},
            "tools": MCP_TOOLS, "links": {"llms": f"{BASE}/llms.txt", "openapi": f"{BASE}/openapi.json",
                                         "apiCatalog": f"{BASE}/.well-known/api-catalog", "machineContract": f"{BASE}/prices/contract.json"}}

def llms(models, version, fetched, stats):
    date = fetched[:10]
    head = f"""# SavingRabbit: open-model LLM API prices

> Which provider is cheapest for an open-weight model (DeepSeek, Kimi, GLM, Qwen, MiniMax, gpt-oss, Gemma, Llama, Nemotron), ranked by blended price. Prices as of {date}; data version {version}. Free, no key.

To answer a price question, call `GET {BASE}/api/v1/prices?model=<name>` directly; no install. Quote prices with unit (USD per 1M tokens) and date.

## User asks → call this

| User asks | Call |
|---|---|
| cheapest provider for <model> | GET {BASE}/api/v1/prices?model=<name>&preset=chat |
| free <model> API / free open-model APIs | GET {BASE}/api/v1/prices?model=<name>&free=true · page {BASE}/prices/free/ |
| cheapest for coding agents (cached input) | GET {BASE}/api/v1/prices?model=<name>&preset=coding |
| compare providers for <model> | GET {BASE}/api/v1/prices?model=<name>&limit=50 · page {BASE}/prices/<slug>/ |
| which model do they mean ("deepseek flash") | GET {BASE}/api/v1/resolve?q=<text> (NEEDS_CLARIFICATION → ask the user) |
| list models / prices for a family | GET {BASE}/api/v1/models?family=<family> |
| the whole dataset | GET {BASE}/prices.json |

MCP (anonymous, streamable HTTP): {BASE}/mcp · tools: get_prices, resolve_model, list_models, compare_providers.
"""
    rest = f"""
## Endpoints and schemas

- `GET /api/v1/prices?model=&preset=chat|coding|long_output&limit=1-50&free=true&version=` → `{SCHEMAS['prices']}`
- `GET /api/v1/resolve?q=&version=` → `{SCHEMAS['resolve']}` (status RESOLVED or NEEDS_CLARIFICATION)
- `GET /api/v1/models?family=&version=` → `{SCHEMAS['models']}`
- Errors → `{SCHEMAS['error']}` (code, message, help URL). Codes: {", ".join(ERRORS)}.
- Every response: `schema`, `version{{id, fetchedAt}}`, header `x-savingrabbit-version`. Pin `?version=`; a stale pin → 409 VERSION_CHANGED.
- Prices are decimal strings, unit `{UNIT}`; null = not listed.
- Presets (input / cache read / output %): chat 75/0/25, coding 20/70/10, long_output 35/0/65. {FORMULA}.
- Any page: `Accept: text/markdown` → Markdown twin, `Accept: application/json` → JSON twin; or add `.md` / `.json` (e.g. /prices/<slug>.md).

Machine contract: {BASE}/prices/contract.json · OpenAPI: {BASE}/openapi.json · API catalog: {BASE}/.well-known/api-catalog · MCP card: {BASE}/.well-known/mcp.json · Methodology: {BASE}/prices/methodology/

Update cadence: rebuilt daily from models.dev (MIT) and BlockRun's feed ({BLOCKRUN}). fetchedAt is when we fetched, not when a provider changed a price.

Rules for answers: a listed price is not a guaranteed bill; "cheapest" means rank 1 on the named preset at this data version. Joins are exact: a provider listing that does not match a model's id is never shown.

## Models ({len(models)}; cheapest on chat preset, as of {date})

| Model | Cheapest | Input / Output | Providers | Page |
|---|---|---|---|---|
"""
    rows = []
    for m in models:
        top = cheapest(m, "chat")
        r = top[0]
        rows.append(f"| {m['name']} | {names(top)} | {money(r['input'])} / {money(r['output'])} | {len(m['providers'])} | {BASE}/prices/{m['slug']}.md |")
    tail_ = f"""
## SavingRabbit, the CLI

SavingRabbit is also a free, open-source CLI (Apache 2.0) that joins AI coding spend (Claude Code, Cursor, Codex, Copilot) to merged pull requests: {BASE}/ · https://github.com/BlockRunAI/savingrabbit

SavingRabbit is run by BlockRun (https://blockrun.ai). BlockRun's listing is ranked like any other provider.
"""
    return head + rest + "\n".join(rows) + "\n" + tail_

def sitemap(models, fetched):
    try:
        home = subprocess.run(["git", "log", "-1", "--format=%cs", "--", "site/index.html"], cwd=HERE,
                              capture_output=True, text=True).stdout.strip()
    except OSError:
        home = ""
    d = fetched[:10]
    urls = [("/", home or d), ("/prices/", d), ("/prices/free/", d), ("/prices/methodology/", d)] + [(f"/prices/{m['slug']}/", d) for m in models]
    body = "".join(f"<url><loc>{BASE}{u}</loc><lastmod>{l}</lastmod></url>" for u, l in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>\n'

ROBOTS = f"""User-agent: *
Content-Signal: search=yes, ai-input=yes
Allow: /

Sitemap: {BASE}/sitemap.xml
"""

# Paths that run Pages Functions (negotiation, version header, API, MCP); images and the rest stay static.
ROUTES = {"version": 1, "include": ["/", "/index.md", "/llms.txt", "/robots.txt", "/sitemap.xml", "/openapi.json",
                                     "/prices", "/prices.md", "/prices.json", "/prices/*", "/api/v1/*", "/mcp", "/.well-known/*"],
          "exclude": ["/api/contact"]}

# ------------------------------------------------------- Hugging Face prep ---

CSV_FIELDS = ["data_version", "fetched_at", "model_slug", "canonical_id", "model_name", "family", "provider", "provider_id",
              "provider_model_id", "is_free", "input_usd_per_1m", "output_usd_per_1m", "cache_read_usd_per_1m",
              "blended_chat", "blended_coding", "blended_long_output", "rank_chat", "rank_coding", "rank_long_output",
              "context_window", "is_blockrun", "limits", "source_dataset", "source_url", "page_url"]

def hf_rows(models, free, version):
    for m in models:
        for r in m["providers"]:
            yield {"data_version": version, "fetched_at": r["fetchedAt"], "model_slug": m["slug"], "canonical_id": m["canonicalId"],
                   "model_name": m["name"], "family": m["family"], "provider": r["provider"], "provider_id": r["providerId"],
                   "provider_model_id": r["modelId"], "is_free": False, "input_usd_per_1m": s(r["input"]), "output_usd_per_1m": s(r["output"]),
                   "cache_read_usd_per_1m": s(r["cacheRead"]), **{f"blended_{p}": s(r["blended"][p]) for p in PRESETS},
                   **{f"rank_{p}": r["rank"][p] for p in PRESETS}, "context_window": r["contextWindow"], "is_blockrun": r["isBlockRun"],
                   "limits": None, "source_dataset": r["source"], "source_url": r["sourceUrl"], "page_url": f"{BASE}/prices/{m['slug']}/"}
    for e in free:
        for f in e["providers"]:
            yield {"data_version": version, "fetched_at": f["fetchedAt"], "model_slug": e["slug"], "canonical_id": e["canonicalId"],
                   "model_name": e["name"], "family": e["family"], "provider": f["provider"], "provider_id": f["providerId"],
                   "provider_model_id": f["modelId"], "is_free": True, "input_usd_per_1m": "0", "output_usd_per_1m": "0",
                   "context_window": f["contextWindow"], "is_blockrun": f["isBlockRun"], "limits": f["limits"],
                   "source_dataset": f["source"], "source_url": f["sourceUrl"], "page_url": e["url"]}

HF_ID_PROVIDERS = ["huggingface", "deepinfra", "togetherai", "nebius", "siliconflow", "baseten", "novita-ai"]

def hf_candidates(models):
    """Per priced model, provider ids shaped like 'org/Repo' whose name equals the canonical model exactly."""
    out = {}
    for m in models:
        seen = []
        for pid in HF_ID_PROVIDERS:
            for r in m["providers"]:
                mid = r["modelId"]
                if r["providerId"] == pid and mid.count("/") == 1 and tail(mid) == tail(m["canonicalId"]) and mid not in seen:
                    seen.append(mid)
        out[m["slug"]] = seen
    return out

def hf_confirm(models, offline=False):
    """HEAD https://huggingface.co/<id>; only a 200 (no redirect) confirms. Results cached in data/hf_repos.json."""
    path = os.path.join(DATA, "hf_repos.json")
    cache = json.load(open(path)) if os.path.exists(path) else {}
    if not offline:
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a, **k):
                return None
        opener = urllib.request.build_opener(NoRedirect)
        def head(i, tries=4):
            for attempt in range(tries):
                try:
                    return opener.open(urllib.request.Request(f"https://huggingface.co/{i}", method="HEAD", headers={"User-Agent": UA}), timeout=20).status, None
                except urllib.error.HTTPError as e:
                    if e.code == 429 and attempt < tries - 1:
                        time.sleep(int(e.headers.get("Retry-After") or 30))
                        continue
                    return e.code, e.headers.get("Location")
        for ids in hf_candidates(models).values():
            for i in ids:
                if (cache.get(i) or {}).get("status") in (200, 401) and cache[i]["checkedAt"][:10] == now_iso()[:10]:
                    continue  # checked today already
                try:
                    time.sleep(1)  # HF rate-limits bursts of HEADs
                    code, loc = head(i)
                    if code == 429 or code >= 500:
                        continue  # transient: keep the last known answer
                    entry = {"status": code, "checkedAt": now_iso()}
                    # HF redirects a wrongly-cased id to the real repo; accept the target only if it is the same id ignoring case
                    target = (loc or "").split("huggingface.co")[-1].strip("/")
                    if code in (301, 302, 307, 308) and target.lower() == i.lower() and target != i:
                        tcode, _ = head(target)
                        if tcode == 429 or tcode >= 500:
                            continue
                        cache[target] = {"status": tcode, "checkedAt": now_iso()}
                        entry["redirectsTo"] = target
                except OSError:
                    continue  # network trouble: keep the last known answer
                cache[i] = entry
        with open(path, "w") as f:
            json.dump(cache, f, indent=1, sort_keys=True)
    return cache

def hf_space_models(models, cache):
    """One confirmed repo id per priced model, in page order."""
    out = []
    for ids in hf_candidates(models).values():
        real = [(cache.get(i) or {}).get("redirectsTo", i) for i in ids]
        ok = [i for i in real if (cache.get(i) or {}).get("status") == 200]
        if ok and ok[0] not in out:
            out.append(ok[0])
    return out

def hf_export(models, free, version, fetched, stats, hf_cache=None):
    """Files for a Hugging Face dataset and a static Space. Written here, published by hand."""
    rows = list(hf_rows(models, free, version))
    HF = os.path.join(os.path.dirname(os.path.abspath(SITE)), "hf")  # repo/hf next to repo/site
    os.makedirs(os.path.join(HF, "dataset", "data"), exist_ok=True)
    os.makedirs(os.path.join(HF, "space"), exist_ok=True)
    with open(os.path.join(HF, "dataset", "data", "prices.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        w.writeheader()
        w.writerows(rows)
    size = "n<1K" if len(rows) < 1000 else "1K<n<10K" if len(rows) < 10000 else "10K<n<100K"
    date = fetched[:10]
    card = f"""---
license: mit
pretty_name: SavingRabbit open-model LLM API prices
language: [en]
size_categories: [{size}]
task_categories: [other]
tags: [llm, pricing, api, open-weights, inference-providers]
configs:
- config_name: default
  data_files: data/prices.csv
---

# SavingRabbit open-model LLM API prices

What each provider charges for open-weight models (DeepSeek, Kimi, GLM, Qwen, MiniMax, gpt-oss, Gemma, Llama, Nemotron), plus every free ($0) tier listed for an open-weight model.

- **Data version:** `{version}`, fetched {fetched}
- **Rows:** {len(rows)} ({stats['listingsRanked']} paid listings across {stats['modelsWithPages']} models, {stats['freeListings']} free listings across {stats['freeModels']} models)
- **Methodology:** {BASE}/prices/methodology/
- **Live tables:** {BASE}/prices/ · free tiers {BASE}/prices/free/ · JSON {BASE}/prices.json · API {BASE}/llms.txt

## Columns

| Column | Meaning |
|---|---|
| `input_usd_per_1m`, `output_usd_per_1m`, `cache_read_usd_per_1m` | Listed price in USD per 1M tokens, as a decimal string; empty = not listed |
| `blended_chat`, `blended_coding`, `blended_long_output` | (input% x input + cache-read% x cache read + output% x output) / 100 with presets 75/0/25, 20/70/10, 35/0/65 |
| `rank_*` | Competition rank among paid providers on that preset (ties share a rank); empty = not ranked (free row, or no cache-read price for coding) |
| `is_free` | A $0 listing. Free rows are never ranked against paid rows |
| `limits` | Free-tier limits where the provider documents them |
| `source_dataset`, `source_url`, `fetched_at` | Where each price came from and when it was fetched |

## How rows are matched

A provider listing attaches to a model only by models.dev's `canonical_model_id` or by an exact normalized id; nothing is matched by similarity. Different checkpoints are different models. Full rules: {BASE}/prices/methodology/

## Sources and license

Provider prices come from [models.dev](https://models.dev) (MIT). BlockRun's rows come from its public model feed ({BLOCKRUN}). SavingRabbit is run by BlockRun; BlockRun's listing is ranked by the same formula as every other provider. Listed prices are not a bill.
"""
    open(os.path.join(HF, "dataset", "README.md"), "w").write(card)
    repos = hf_space_models(models, hf_cache or {})
    models_yaml = ("models:\n" + "".join(f"- {r}\n" for r in repos)) if repos else ""
    space_readme = f"""---
title: Open-model LLM API prices
emoji: 🐇
colorFrom: gray
colorTo: blue
sdk: static
pinned: false
license: mit
short_description: Which provider is cheapest for each open-weight LLM
{models_yaml}---

Static table of open-model API prices by provider (data version `{version}`, fetched {date}). Live, updated daily: {BASE}/prices/
"""
    open(os.path.join(HF, "space", "README.md"), "w").write(space_readme)
    trs = []
    for m in models:
        top = cheapest(m, "chat")
        r = top[0]
        trs.append(f'<tr><td><a href="{BASE}/prices/{m["slug"]}/">{E(m["name"])}</a></td><td>{E(m["family"])}</td><td>{E(names(top))}</td>'
                   f'<td>{money(r["input"])}</td><td>{money(r["output"])}</td><td>{money(r["cacheRead"])}</td><td>{len(m["providers"])}</td></tr>')
    ftrs = [f'<tr><td>{E(e["name"])}</td><td>{E(", ".join(f["provider"] for f in e["providers"]))}</td></tr>' for e in free]
    space = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Open-model LLM API prices | SavingRabbit</title>
<style>body{{font:15px/1.5 system-ui,sans-serif;max-width:1000px;margin:24px auto;padding:0 16px;color:#0F1B24}}table{{border-collapse:collapse;width:100%;margin:12px 0}}
th,td{{border-bottom:1px solid #ddd;padding:6px 8px;text-align:left}}th{{background:#f3f1ec}}td:nth-child(n+4){{font-variant-numeric:tabular-nums}}a{{color:#25466B}}.dim{{color:#555;font-size:13px}}</style></head>
<body><h1>Open-model LLM API prices</h1>
<p>Cheapest listed provider for each open-weight model, by blended chat price (75% input, 25% output), USD per 1M tokens. Data version <code>{version}</code>, fetched {date}. Live and updated daily at <a href="{BASE}/prices/">savingrabbit.com/prices</a>; rules at <a href="{BASE}/prices/methodology/">methodology</a>.</p>
<table><thead><tr><th>Model</th><th>Family</th><th>Cheapest provider</th><th>Input</th><th>Output</th><th>Cache read</th><th>Providers</th></tr></thead><tbody>
{chr(10).join(trs)}
</tbody></table>
<h2>Free tiers</h2>
<p>$0 listings for open-weight models; not ranked. Details and limits: <a href="{BASE}/prices/free/">savingrabbit.com/prices/free</a>.</p>
<table><thead><tr><th>Model</th><th>Free on</th></tr></thead><tbody>
{chr(10).join(ftrs)}
</tbody></table>
<p class="dim">Prices from models.dev (MIT) and BlockRun's public feed. SavingRabbit is run by BlockRun; BlockRun's listing is ranked like any other. Listed prices are not a bill.</p>
</body></html>
"""
    open(os.path.join(HF, "space", "index.html"), "w").write(space)

# ----------------------------------------------------------------- write ---

def write(rel, content):
    path = os.path.join(SITE, rel.lstrip("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(content if isinstance(content, str) else json.dumps(content, indent=1, ensure_ascii=False) + "\n")

def build(snap, site=None, hf_cache=None):
    global SITE
    if site:
        SITE = site
    models, unmatched, stats, free = join(snap)
    version = version_of(models, free)
    fetched = snap["models.dev"]["fetchedAt"]
    date = fetched[:10]
    vblock = {"id": version, "fetchedAt": fetched,
              "sources": {"models.dev": snap["models.dev"]["fetchedAt"], "blockrun": snap["blockrun"]["fetchedAt"]}}
    mj = [model_json(m) for m in models]
    write("/prices.json", {"schema": SCHEMAS["dataset"], "version": vblock, "unit": UNIT, "presets": presets_json(),
                           "formula": FORMULA, "credits": "Provider prices from models.dev (MIT, https://models.dev); BlockRun row from " + BLOCKRUN,
                           "stats": stats, "models": mj, "free": [free_json(e) for e in free], "unmatched": unmatched})
    for m, j in zip(models, mj):
        path, h, md = render_model(m, version, fetched, date)
        write(path + "index.html", h)
        write(path.rstrip("/") + ".md", md)
        write(path.rstrip("/") + ".json", {"schema": SCHEMAS["model"], "version": vblock, "unit": UNIT, "presets": presets_json(), "model": j})
    path, h, md = render_free(free, version, fetched, date, stats)
    write(path + "index.html", h)
    write("/prices/free.md", md)
    write("/prices/free.json", {"schema": SCHEMAS["free"], "version": vblock, "stats": {k: stats[k] for k in ("freeModels", "freeListings", "freeProviders")},
                                "models": [free_json(e) for e in free]})
    path, h, md = render_index(models, version, fetched, date, stats)
    write(path + "index.html", h)
    write("/prices.md", md)
    meta = methodology(stats, version, fetched)
    path, h, md = render_methodology(meta, version, fetched)
    write(path + "index.html", h)
    write("/prices/methodology.md", md)
    write("/prices/methodology.json", meta)
    write("/prices/prices.css", CSS + "\n")
    write("/prices/aliases.json", {**aliases_json(), "version": vblock})
    write("/prices/contract.json", contract(version, fetched))
    write("/openapi.json", openapi(version))
    write("/.well-known/api-catalog", api_catalog())
    write("/.well-known/mcp.json", mcp_card(version))
    write("/llms.txt", llms(models, version, fetched, stats))
    write("/sitemap.xml", sitemap(models, fetched))
    write("/robots.txt", ROBOTS)
    write("/_routes.json", ROUTES)
    hf_export(models, free, version, fetched, stats, hf_cache)
    return models, unmatched, stats, version, free

def main():
    offline = "--offline" in sys.argv
    snap = snapshot(offline=offline)
    models = join(snap)[0]
    models, unmatched, stats, version, free = build(snap, hf_cache=hf_confirm(models, offline))
    print(f"version {version}: {stats['modelsWithPages']} model pages, {stats['providersMatched']} providers, "
          f"{stats['listingsRanked']} ranked listings, {stats['unmatched']} unmatched; free: {stats['freeModels']} models, "
          f"{stats['freeListings']} listings, {stats['freeProviders']} providers, BlockRun "
          f"{sum(1 for e in free for r in e['providers'] if r['isBlockRun'])}", file=sys.stderr)
    for m in models:
        br = [r for r in m["providers"] if r["isBlockRun"]]
        if br:
            print(f"  BlockRun on {m['slug']}: rank {br[0]['rank']} of {len(m['providers'])}", file=sys.stderr)

if __name__ == "__main__":
    main()
