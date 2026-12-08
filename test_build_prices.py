"""Self-check for the price build: blend math, exact joins, BlockRun never pinned, every page complete.
Also runs test_functions.mjs (API, MCP, negotiation) against the same fixture when node is installed.
Run: python3 test_build_prices.py"""
import glob, json, os, re, shutil, subprocess, tempfile
from decimal import Decimal
import build_prices as B

T0 = "2026-12-08T03:00:00Z"

def listing(mid, inp, out, cache=None, canon=None, name=None, ctx=1048576):
    m = {"id": mid, "name": name or mid, "open_weights": True, "limit": {"context": ctx},
         "cost": {"input": inp, "output": out, **({"cache_read": cache} if cache is not None else {})}}
    if canon:
        m["canonical_model_id"] = canon
    return m

def fixture(blockrun_price):
    F, F1017 = "deepseek/deepseek-v4.1-flash", "deepseek/deepseek-v4.1-flash-1017"
    md = {
        "deepseek": {"name": "DeepSeek", "doc": "https://api-docs.deepseek.com", "models": {
            "deepseek-flash": listing("deepseek-flash", 0.15, 0.6, 0.003, F1017, "DeepSeek V4.1 Flash 1017")}},
        "openrouter": {"name": "OpenRouter", "doc": "https://openrouter.ai/models", "models": {
            "deepseek/deepseek-v4.1-flash": listing("deepseek/deepseek-v4.1-flash", 0.05, 0.48, 0.018, F, "DeepSeek V4.1 Flash"),
            "deepseek/deepseek-v4.1-flash:free": listing("deepseek/deepseek-v4.1-flash:free", 0, 0, None, F),
            "deepseek/deepseek-v4.1-flash-1017": listing("deepseek/deepseek-v4.1-flash-1017", 0.02, 0.2, 0.001, F1017)}},
        "deepinfra": {"name": "Deep Infra", "doc": "https://deepinfra.com/models", "models": {
            # no canonical id: attaches by exact normalized id
            "deepseek-ai/DeepSeek-V4.1-Flash": listing("deepseek-ai/DeepSeek-V4.1-Flash", 0.14, 0.42, 0.0042),
            # no canonical id and not an exact id: must never reach a page
            "deepseek-ai/DeepSeek-V4.1-Flash-Turbo-X": listing("deepseek-ai/DeepSeek-V4.1-Flash-Turbo-X", 0.001, 0.001),
            "deepseek-ai/DeepSeek-V4.1-Flash-1017": listing("deepseek-ai/DeepSeek-V4.1-Flash-1017", 0.098, 0.294, 0.00294, F1017)}},
        "fireworks-ai": {"name": "Fireworks AI", "doc": "https://fireworks.ai/docs", "models": {
            "accounts/fireworks/models/deepseek-v4p1-flash": listing("accounts/fireworks/models/deepseek-v4p1-flash", 0.3, 1.2, 0.006, F),
            "accounts/fireworks/routers/deepseek-v4p1-flash-us": listing("accounts/fireworks/routers/deepseek-v4p1-flash-us", 0.45, 1.8, 0.009, F)}},
        "nano-gpt": {"name": "NanoGPT", "doc": "https://docs.nano-gpt.com", "models": {
            "deepseek-v4.1-flash-uncensored": listing("deepseek-v4.1-flash-uncensored", 0.0001, 0.0001)}},
        "sketchy-relay": {"name": "Relay", "doc": "https://relay.example", "models": {   # not an established provider
            "deepseek-v4.1-flash": listing("deepseek-v4.1-flash", 0.0001, 0.0001, None, F)}},
    }
    br = {"object": "list", "data": [
        {"id": "deepseek/deepseek-v4.1-flash", "name": "DeepSeek V4.1 Flash", "categories": ["chat"], "billing_mode": "paid",
         "available": True, "context_window": 1048576, "pricing": blockrun_price},
        {"id": "deepseek/deepseek-v4.1-flash-1017", "name": "DeepSeek V4.1 Flash 1017 (Free)", "categories": ["chat"],
         "billing_mode": "free", "available": True, "context_window": 1048576},
        {"id": "nvidia/not-in-models-dev-9b", "name": "Mystery 9B (Free)", "categories": ["chat"], "billing_mode": "free", "available": True},
        {"id": "deepseek/deepseek-chat", "name": "DeepSeek Chat (V4.1 Flash)", "categories": ["chat"], "billing_mode": "paid",
         "available": True, "pricing": {"input": 0.001, "output": 0.001}}]}
    return {"models.dev": {"url": B.MODELS_DEV, "fetchedAt": T0, "body": md},
            "blockrun": {"url": B.BLOCKRUN, "fetchedAt": T0, "body": br}}

def build(snap):
    site = os.path.join(tempfile.mkdtemp(), "site")
    return site, B.build(snap, site=site)

def test():
    # blended math: (75*0.05 + 25*0.48)/100 etc.
    r = {"input": Decimal("0.05"), "output": Decimal("0.48"), "cacheRead": Decimal("0.018")}
    assert B.blend(r, "chat") == Decimal("0.1575")
    assert B.blend(r, "coding") == Decimal("0.0706")
    assert B.blend(r, "long_output") == Decimal("0.3295")
    assert B.blend({**r, "cacheRead": None}, "coding") is None and B.blend({**r, "cacheRead": None}, "chat") == Decimal("0.1575")
    assert B.s(Decimal("4.2E-3")) == "0.0042" and B.s(Decimal("2.000")) == "2"
    assert B.tail("accounts/fireworks/models/deepseek-v4p1-flash", "fireworks-ai") == "deepseek-v4.1-flash"
    assert B.tail("x/model-v4p1", "openrouter") == "model-v4p1"

    # --- scenario 1: BlockRun is expensive
    site, (models, unmatched, stats, version, free) = build(fixture({"input": 0.6, "output": 2.0}))
    by = {m["slug"]: m for m in models}
    assert set(by) == {"deepseek-v4.1-flash", "deepseek-v4.1-flash-1017"}, set(by)  # checkpoints stay separate
    flash = by["deepseek-v4.1-flash"]
    got = [(r["providerId"], r["modelId"]) for r in flash["providers"]]
    assert got == [("openrouter", "deepseek/deepseek-v4.1-flash"), ("deepinfra", "deepseek-ai/DeepSeek-V4.1-Flash"),
                   ("fireworks-ai", "accounts/fireworks/models/deepseek-v4p1-flash"), ("blockrun", "deepseek/deepseek-v4.1-flash")], got
    assert [r["rank"]["chat"] for r in flash["providers"]] == [1, 2, 3, 4]
    br = flash["providers"][-1]
    assert br["isBlockRun"] and br["rank"]["coding"] is None  # no cache price listed -> unranked, never guessed
    assert [f["providerId"] for f in flash["freeTiers"]] == ["openrouter"]
    reasons = {(u["providerId"], u["modelId"]): u["reason"] for u in unmatched}
    assert reasons[("deepinfra", "deepseek-ai/DeepSeek-V4.1-Flash-Turbo-X")] == "NO_EXACT_ID_MATCH"
    assert reasons[("fireworks-ai", "accounts/fireworks/routers/deepseek-v4p1-flash-us")] == "SUPERSEDED_BY_EXACT_ID"
    assert reasons[("nano-gpt", "deepseek-v4.1-flash-uncensored")] == "EXCLUDED_UNCENSORED"
    # deepseek-chat is a published alias of V4.1 Flash; BlockRun's exact-id row wins, the alias never shows its own price
    assert reasons[("blockrun", "deepseek/deepseek-chat")] == "SUPERSEDED_BY_EXACT_ID"
    al = json.load(open(os.path.join(site, "prices/aliases.json")))
    assert {a["blockrunId"] for a in al["aliases"]} == set(B.ALIASES) and all(a["justification"] and a["source"] for a in al["aliases"])
    assert "nvidia/nemotron-3-super-120b" in {a["blockrunId"] for a in al["rejected"]}
    assert "China region" in B.cn_tag({"providerId": "alibaba-cn"}) and B.cn_tag({"providerId": "alibaba"}) == ""
    assert "BlockRun aliases" in open(os.path.join(site, "prices/methodology/index.html")).read()

    # join exactness: nothing unmatched or from an unlisted provider appears on any page
    pages = {p: open(p).read() for p in glob.glob(os.path.join(site, "**", "*.html"), recursive=True)
             + glob.glob(os.path.join(site, "**", "*.md"), recursive=True)}
    for path_, text in pages.items():
        for bad in ("Turbo-X", "flash-uncensored", "Relay", "routers/deepseek", "0.0001", "0.001/"):
            assert bad not in text, bad
        if "methodology" not in path_:  # the alias table names deepseek-chat; no price page may
            assert "deepseek-chat" not in text, path_
    model_html = open(os.path.join(site, "prices/deepseek-v4.1-flash/index.html")).read()
    lead = re.search(r'<p class="lead">(.*?)</p>', model_html).group(1)
    assert lead == ("As of 2026-12-08, the cheapest listed price for DeepSeek V4.1 Flash is $0.05/$0.48 per million "
                    "input/output tokens on OpenRouter; 4 providers listed."), lead

    # BlockRun is not pinned and not called cheapest when it is not #1; the call link is on its row only
    rows = [r for r in re.findall(r"<tr[^>]*>.*?</tr>", model_html.split("<tbody>")[1], re.S) if 'tag free' not in r]
    assert "BlockRun" in rows[-1] and "BlockRun" not in "".join(rows[:-1])
    assert "cheapest" not in rows[-1] and "cheapest" in rows[0]
    assert model_html.count("Call via BlockRun") == 1 and "Call via BlockRun" in rows[-1]

    # every page: unique title, canonical, JSON-LD, .md and .json twins, BlockRun footer
    titles = set()
    for p in glob.glob(os.path.join(site, "prices", "**", "index.html"), recursive=True):
        h = open(p).read()
        path = "/" + os.path.relpath(os.path.dirname(p), site) + "/"
        t = re.search(r"<title>(.+?)</title>", h).group(1)
        assert t not in titles, t
        titles.add(t)
        assert f'<link rel="canonical" href="{B.BASE}{path}">' in h, path
        assert '<meta name="description" content="' in h and 'application/ld+json' in h, path
        assert "SavingRabbit is run by" in h and "BlockRun" in h
        for twin in B.twins(path):
            assert os.path.exists(os.path.join(site, twin.lstrip("/"))), twin
    assert len(titles) == 5  # index, free, methodology, two models
    ld = [json.loads(x) for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>', model_html)]
    assert {j["@type"] for j in ld} == {"Product", "FAQPage"} and ld[0]["offers"]["@type"] == "AggregateOffer"
    idx = open(os.path.join(site, "prices/index.html")).read()
    assert '"@type":"Dataset"' in idx

    data = json.load(open(os.path.join(site, "prices.json")))
    assert data["version"]["id"] == version and data["schema"] == "savingrabbit.prices-dataset/v1"
    p0 = data["models"][0]["providers"][0]
    assert isinstance(p0["input"], str) and p0["source"]["fetchedAt"] == T0 and p0["source"]["url"]
    assert "Content-Signal: search=yes, ai-input=yes" in open(os.path.join(site, "robots.txt")).read()
    llms = open(os.path.join(site, "llms.txt")).read()
    assert "User asks → call this" in llms[:2048] and "/api/v1/resolve" in llms[:2048]
    assert "<lastmod>2026-12-08</lastmod>" in open(os.path.join(site, "sitemap.xml")).read()

    # free tiers: listed with a badge, never ranked; BlockRun's free row carries the no-key call
    fl = {e["slug"]: e for e in free}
    assert [r["providerId"] for r in fl["deepseek-v4.1-flash"]["providers"]] == ["openrouter"]
    assert [r["providerId"] for r in fl["deepseek-v4.1-flash-1017"]["providers"]] == ["blockrun"]
    assert fl["not-in-models-dev-9b"]["canonicalId"] is None and fl["not-in-models-dev-9b"]["openWeights"] is None
    h1017 = open(os.path.join(site, "prices/deepseek-v4.1-flash-1017/index.html")).read()
    frow = [r for r in re.findall(r"<tr[^>]*>.*?</tr>", h1017.split("<tbody>")[1], re.S) if "BlockRun" in r]
    assert len(frow) == 1 and 'tag free">free' in frow[0] and "Call free, no key" in frow[0] and "cheapest" not in frow[0]
    assert frow[0].startswith('<tr class="br"><td class="mono">—')
    assert 'tag free">free' in model_html and "OpenRouter" in model_html  # OpenRouter's :free tier on the V4.1 Flash page
    fj = json.load(open(os.path.join(site, "prices/free.json")))
    assert fj["schema"] == "savingrabbit.free/v1" and len(fj["models"]) == 3
    assert "Mystery 9B" in open(os.path.join(site, "prices/free/index.html")).read()
    assert "free <model> API" in llms[:2048]
    # Hugging Face files sit next to site/
    hf = os.path.join(os.path.dirname(site), "hf")
    card = open(os.path.join(hf, "dataset/README.md")).read()
    assert version in card and "/prices/methodology/" in card
    csv_rows = open(os.path.join(hf, "dataset/data/prices.csv")).read().splitlines()
    assert len(csv_rows) == 1 + stats["listingsRanked"] + stats["freeListings"]
    assert "sdk: static" in open(os.path.join(hf, "space/README.md")).read()
    assert "savingrabbit.com/prices/" in open(os.path.join(hf, "space/index.html")).read()

    # HF Space models: only ids whose HEAD returned 200 (directly or after a case-only redirect)
    cache = {"deepseek-ai/DeepSeek-V4.1-Flash": {"status": 200}, "deepseek-ai/DeepSeek-V4.1-Flash-1017": {"status": 401}}
    assert B.hf_space_models(models, cache) == ["deepseek-ai/DeepSeek-V4.1-Flash"]
    assert B.hf_space_models(models, {}) == []
    assert "models:" not in open(os.path.join(hf, "space/README.md")).read()  # nothing confirmed in the fixture build

    # --- scenario 2: BlockRun is cheapest -> it ranks first and only then gets the word
    site2, (models2, *_rest) = build(fixture({"input": 0.01, "output": 0.1, "cache_read": 0.001}))
    f2 = next(m for m in models2 if m["slug"] == "deepseek-v4.1-flash")
    assert f2["providers"][0]["isBlockRun"] and f2["providers"][0]["rank"]["chat"] == 1
    h2 = open(os.path.join(site2, "prices/deepseek-v4.1-flash/index.html")).read()
    first = re.findall(r"<tr[^>]*>.*?</tr>", h2.split("<tbody>")[1], re.S)[0]
    assert "BlockRun" in first and "cheapest" in first

    # API, MCP and negotiation run in node against the scenario-1 site
    if shutil.which("node"):
        subprocess.run(["node", os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_functions.mjs"), site], check=True)
    else:
        print("node not found: skipped test_functions.mjs")
    for d in (site, site2):
        shutil.rmtree(os.path.dirname(d))
    print("ok: blend math, exact joins, BlockRun unpinned, pages complete")

if __name__ == "__main__":
    test()
