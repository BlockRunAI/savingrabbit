// SavingRabbit price API: REST (/api/v1/*), MCP (/mcp) and content negotiation for every page.
// One core (`call`) answers both REST and MCP. Data is /prices.json, written by build_prices.py,
// so every surface carries the same data version. No keys, no state, read-only.

const BASE = "https://savingrabbit.com";
const PRESETS = ["chat", "coding", "long_output"];
const FAMILIES = ["DeepSeek", "Kimi", "GLM", "Qwen", "MiniMax", "gpt-oss", "Gemma", "Llama", "Nemotron"];
const S = {
  prices: "savingrabbit.prices/v1", resolve: "savingrabbit.resolve/v1", models: "savingrabbit.models/v1",
  compare: "savingrabbit.compare/v1", error: "savingrabbit.error/v1",
};
const HELP = `${BASE}/prices/contract.json`;
const STOP = new Set(["api", "model", "models", "price", "prices", "pricing", "the", "cheapest", "llm", "for"]);

// ------------------------------------------------------------------ data ---

let cached = null;
export function loadData(env, request) {
  if (!cached) {
    cached = env.ASSETS.fetch(new URL("/prices.json", request.url))
      .then((r) => { if (!r.ok) throw new Error(`prices.json ${r.status}`); return r.json(); })
      .then(indexData)
      .catch((e) => { cached = null; throw e; });
  }
  return cached;
}
export function resetCache() { cached = null; }

export function tokens(s) {
  const t = String(s || "").toLowerCase().replace(/[^a-z0-9.]+/g, " ").replace(/([a-z])(\d)/g, "$1 $2");
  return new Set(t.split(" ").map((x) => x.replace(/^\.+|\.+$/g, "")).filter((x) => x && !STOP.has(x)));
}
const same = (a, b) => a.size === b.size && [...a].every((x) => b.has(x));

export function indexData(data) {
  data.free = data.free || [];
  for (const m of [...data.models, ...data.free]) {
    m._slugT = tokens(m.slug);
    m._nameT = tokens(m.name);
    m._allT = new Set([...m._slugT, ...m._nameT, ...tokens(m.family || "")]);
  }
  return data;
}

// ------------------------------------------------------------------ core ---

const ref = (m) => ({ slug: m.slug, canonicalId: m.canonicalId, name: m.name, family: m.family, url: m.url,
  json: m.json, markdown: m.markdown });
const isTrue = (v) => v === true || v === "true" || v === "1";
const version = (d) => ({ id: d.version.id, fetchedAt: d.version.fetchedAt });

function err(d, status, code, message, extra = {}) {
  return { status, body: { schema: S.error, error: { code, message, ...extra },
    help: `${HELP}#errors`, version: d ? version(d) : null } };
}

export function resolve(d, q, pool = d.models) {
  const raw = String(q || "").trim();
  if (!raw) return { error: err(d, 400, "INVALID_PARAMETER", "q is required: a model slug, id or name", { parameter: "q" }) };
  const low = raw.toLowerCase();
  const direct = pool.find((m) => m.slug === low || (m.canonicalId || "").toLowerCase() === low);
  if (direct) return { status: "RESOLVED", match: "EXACT", model: direct };
  const qt = tokens(raw);
  if (!qt.size) return { error: err(d, 400, "INVALID_PARAMETER", "q has no searchable words", { parameter: "q" }) };
  const exact = pool.filter((m) => same(qt, m._slugT) || same(qt, m._nameT));
  if (exact.length === 1) return { status: "RESOLVED", match: "EXACT", model: exact[0] };
  const cands = exact.length ? exact : pool.filter((m) => [...qt].every((t) => m._allT.has(t)));
  if (!cands.length) {
    return { error: err(d, 404, "MODEL_NOT_FOUND", pool === d.free
      ? `No free tier matches "${raw}". Free tiers: ${BASE}/prices/free/` : `No model matches "${raw}". List models with GET /api/v1/models.`,
      { parameter: "q" }) };
  }
  if (cands.length === 1) return { status: "RESOLVED", match: "PARTIAL", model: cands[0] };
  return { status: "NEEDS_CLARIFICATION", candidates: cands };
}

function resolveBody(d, args, r, schema) {
  const base = { schema, version: version(d), query: args.q ?? args.model, status: r.status };
  if (r.status === "NEEDS_CLARIFICATION") {
    return { ...base, message: `"${base.query}" matches ${r.candidates.length} models. Ask the user which one; do not pick for them.`,
      candidates: r.candidates.slice(0, 25).map(ref), candidateCount: r.candidates.length };
  }
  return { ...base, match: r.match, model: ref(r.model) };
}

function row(r, preset) {
  const o = { rank: r.rank[preset], provider: r.provider, providerId: r.providerId, modelId: r.modelId,
    input: r.input, output: r.output, cacheRead: r.cacheRead, blended: r.blended[preset], unit: r.unit,
    contextWindow: r.contextWindow, isBlockRun: r.isBlockRun, source: r.source };
  if (r.callUrl) o.callUrl = r.callUrl;
  return o;
}
const byRank = (p) => (a, b) => (a.rank[p] == null) - (b.rank[p] == null) || (a.rank[p] || 0) - (b.rank[p] || 0)
  || a.provider.localeCompare(b.provider);

const presetInfo = (d, p) => ({ name: p, weights: d.presets[p], formula: d.formula });

function pricesBody(d, args) {
  const preset = args.preset ?? "chat";
  if (!PRESETS.includes(preset)) return err(d, 400, "INVALID_PARAMETER", "unknown preset", { parameter: "preset", allowed: PRESETS });
  const limit = args.limit == null || args.limit === "" ? 20 : Number(args.limit);
  if (!Number.isInteger(limit) || limit < 1 || limit > 50) {
    return err(d, 400, "INVALID_PARAMETER", "limit must be an integer from 1 to 50", { parameter: "limit", allowed: ["1-50"] });
  }
  if (!args.model) return err(d, 400, "INVALID_PARAMETER", "model is required", { parameter: "model" });
  const free = isTrue(args.free);
  const r = resolve(d, args.model, free ? d.free : d.models);
  if (r.error) return r.error;
  if (r.status !== "RESOLVED") return { status: 200, body: { ...resolveBody(d, args, r, S.prices), providers: [] } };
  const m = r.model;
  if (free) {
    return { status: 200, body: {
      schema: S.prices, version: version(d), status: "RESOLVED", free: true,
      resolvedFrom: { input: args.model, match: r.match, slug: m.slug }, model: { ...ref(m), openWeights: m.openWeights },
      cheapest: [], providers: m.providers.slice(0, limit), providerCount: m.providers.length,
      notes: ["Free ($0) tiers. They are not ranked against paid rows.", "limits is null when the source does not document them.",
        `Paid prices: GET ${BASE}/api/v1/prices?model=${m.slug}`],
    } };
  }
  const rows = [...m.providers].sort(byRank(preset));
  return { status: 200, body: {
    schema: S.prices, version: version(d), status: "RESOLVED",
    resolvedFrom: { input: args.model, match: r.match, slug: m.slug }, model: ref(m),
    preset: presetInfo(d, preset), unit: d.unit,
    cheapest: rows.filter((x) => x.rank[preset] === 1).map((x) => row(x, preset)),
    providers: rows.slice(0, limit).map((x) => row(x, preset)),
    providerCount: rows.length, unranked: rows.filter((x) => x.rank[preset] == null).map((x) => x.providerId),
    freeTiers: m.freeTiers,
    notes: ["Listed prices, not a bill.", "Unranked rows lack a price this preset needs (cache read)."],
  } };
}

function modelsBody(d, args) {
  if (args.family && !FAMILIES.includes(args.family)) {
    return err(d, 400, "INVALID_PARAMETER", "unknown family", { parameter: "family", allowed: FAMILIES });
  }
  const list = d.models.filter((m) => !args.family || m.family === args.family).map((m) => {
    const top = m.providers.filter((x) => x.rank.chat === 1);
    return { ...ref(m), providerCount: m.providers.length,
      cheapestChat: { providers: top.map((x) => x.provider), input: top[0]?.input ?? null, output: top[0]?.output ?? null,
        blended: top[0]?.blended.chat ?? null, unit: d.unit } };
  });
  return { status: 200, body: { schema: S.models, version: version(d), count: list.length, models: list } };
}

function compareBody(d, args) {
  if (!args.model) return err(d, 400, "INVALID_PARAMETER", "model is required", { parameter: "model" });
  const r = resolve(d, args.model);
  if (r.error) return r.error;
  if (r.status !== "RESOLVED") return { status: 200, body: { ...resolveBody(d, args, r, S.compare), providers: [] } };
  const want = (args.providers || []).map((p) => String(p).toLowerCase());
  const hit = (x) => !want.length || want.includes(x.providerId.toLowerCase()) || want.includes(x.provider.toLowerCase());
  const rows = [...r.model.providers].sort(byRank("chat")).filter(hit);
  const found = new Set(rows.flatMap((x) => [x.providerId.toLowerCase(), x.provider.toLowerCase()]));
  return { status: 200, body: {
    schema: S.compare, version: version(d), status: "RESOLVED", model: ref(r.model), unit: d.unit,
    presets: d.presets, formula: d.formula, providerCount: r.model.providers.length,
    notListed: want.filter((p) => !found.has(p)),
    providers: rows.map((x) => ({ provider: x.provider, providerId: x.providerId, modelId: x.modelId, input: x.input,
      output: x.output, cacheRead: x.cacheRead, blended: x.blended, rank: x.rank, contextWindow: x.contextWindow,
      isBlockRun: x.isBlockRun, source: x.source, ...(x.callUrl ? { callUrl: x.callUrl } : {}) })),
  } };
}

/** The one entry point behind REST and MCP. Returns {status, body}. */
export function call(d, name, args = {}) {
  if (args.version && args.version !== d.version.id) {
    return err(d, 409, "VERSION_CHANGED", `Data version ${args.version} is no longer served. Retry once without the pin, or pin ${d.version.id}.`,
      { parameter: "version", current: d.version.id });
  }
  if (name === "prices") return pricesBody(d, args);
  if (name === "resolve") {
    const r = resolve(d, args.q, isTrue(args.free) ? d.free : d.models);
    return r.error || { status: 200, body: resolveBody(d, args, r, S.resolve) };
  }
  if (name === "models") return modelsBody(d, args);
  if (name === "compare") return compareBody(d, args);
  return err(d, 404, "NOT_FOUND", `unknown endpoint ${name}`);
}

// ------------------------------------------------------------------ REST ---

const CORS = { "access-control-allow-origin": "*", "access-control-allow-methods": "GET, HEAD, POST, OPTIONS",
  "access-control-allow-headers": "content-type, accept, if-none-match, mcp-protocol-version",
  "access-control-expose-headers": "etag, x-savingrabbit-version" };

async function etagOf(text) {
  const h = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return `"${[...new Uint8Array(h)].slice(0, 12).map((b) => b.toString(16).padStart(2, "0")).join("")}"`;
}

async function json(request, d, status, body) {
  const text = JSON.stringify(body);
  const headers = { "content-type": "application/json; charset=utf-8", ...CORS };
  if (d) headers["x-savingrabbit-version"] = d.version.id;
  if (status === 200) {
    const tag = await etagOf(text);
    headers.etag = tag;
    headers["cache-control"] = "public, max-age=60";
    // Cloudflare weakens the ETag (W/"…") when it compresses, so compare without the W/ prefix.
    const sent = (request.headers.get("if-none-match") || "").split(",").map((t) => t.trim().replace(/^W\//, ""));
    if (sent.includes(tag) || sent.includes("*")) return new Response(null, { status: 304, headers });
  } else {
    headers["cache-control"] = "no-store";
  }
  return new Response(request.method === "HEAD" ? null : text, { status, headers });
}

const ROUTES = { "/api/v1/prices": "prices", "/api/v1/resolve": "resolve", "/api/v1/models": "models" };

export async function api(context) {
  const { request, env } = context;
  if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: CORS });
  const d = await loadData(env, request);
  if (request.method !== "GET" && request.method !== "HEAD") {
    const r = err(d, 405, "METHOD_NOT_ALLOWED", "Use GET.");
    const res = await json(request, d, r.status, r.body);
    res.headers.set("allow", "GET, HEAD, OPTIONS");
    return res;
  }
  const url = new URL(request.url);
  const name = ROUTES[url.pathname.replace(/\/+$/, "")];
  const args = Object.fromEntries(url.searchParams);
  const r = name ? call(d, name, args)
    : err(d, 404, "NOT_FOUND", "Unknown endpoint. Endpoints: /api/v1/prices, /api/v1/resolve, /api/v1/models.");
  return json(request, d, r.status, r.body);
}

// ------------------------------------------------------------------- MCP ---

const PROTOCOLS = ["2025-11-25", "2025-06-18", "2025-03-26"];
const str = (description, extra = {}) => ({ type: "string", description, ...extra });
const VERSION_ARG = str("Optional data version pin; a stale pin returns VERSION_CHANGED.");
export const TOOLS = [
  { name: "get_prices", core: "prices",
    description: "Providers for one open-weight model (DeepSeek, Kimi, GLM, Qwen, MiniMax, gpt-oss, Gemma, Llama, Nemotron), ranked by blended price per 1M tokens on a usage preset, with the cheapest row, each price's source URL and fetch time. Use it to answer 'which provider is cheapest for X'.",
    inputSchema: { type: "object", additionalProperties: false, required: ["model"], properties: {
      model: str("Model slug, canonical id or name, e.g. 'deepseek-v4.1-flash' or 'Kimi K3.1 Pro'. Ambiguous names return NEEDS_CLARIFICATION."),
      preset: str("Usage mix: chat 75/0/25, coding 20/70/10 (input/cache-read/output %), long_output 35/0/65. Default chat.", { enum: PRESETS }),
      limit: { type: "integer", minimum: 1, maximum: 50, description: "Rows to return, default 20." },
      free: { type: "boolean", description: "true: return the model's free ($0) tiers, with limits where documented, instead of ranked paid prices." },
      version: VERSION_ARG } } },
  { name: "resolve_model", core: "resolve",
    description: "Map a loose model name ('deepseek flash', 'kimi k3') to a canonical slug. If several models match, status is NEEDS_CLARIFICATION with candidates: ask the user, never pick one.",
    inputSchema: { type: "object", additionalProperties: false, required: ["q"], properties: { q: str("The name the user typed."),
      free: { type: "boolean", description: "true: search models that have a free tier." }, version: VERSION_ARG } } },
  { name: "list_models", core: "models",
    description: "Every open-weight model tracked, with slug, family, provider count and cheapest chat-preset price.",
    inputSchema: { type: "object", additionalProperties: false, properties: { family: str("Optional family filter.", { enum: FAMILIES }), version: VERSION_ARG } } },
  { name: "compare_providers", core: "compare",
    description: "Side-by-side prices for one model across providers, with blended price and rank on all three presets. Optionally restrict to named providers.",
    inputSchema: { type: "object", additionalProperties: false, required: ["model"], properties: {
      model: str("Model slug, canonical id or name."),
      providers: { type: "array", items: { type: "string" }, description: "Optional provider ids or names, e.g. ['openrouter', 'DeepInfra']." },
      version: VERSION_ARG } } },
];

function summary(tool, status, b) {
  if (status >= 400) return `Error ${b.error.code}: ${b.error.message}`;
  if (b.status === "NEEDS_CLARIFICATION") {
    return `${b.message} Candidates: ${b.candidates.map((c) => `${c.name} (${c.slug})`).join("; ")}.`;
  }
  const asOf = `as of ${b.version.fetchedAt.slice(0, 10)}`;
  if (tool === "get_prices" && b.free) {
    return `${b.model.name}, ${asOf}: free ($0) on ${b.providers.map((x) => x.provider + (x.noKey ? " (no key)" : "")).join(", ")}. Free tiers are not ranked; limits are in each row where documented.`;
  }
  if (tool === "get_prices") {
    const c = b.cheapest[0];
    if (!c) return `${b.model.name}: no provider can be ranked on the ${b.preset.name} preset (no cache-read price listed), ${asOf}.`;
    return `${b.model.name}, ${b.preset.name} preset, ${asOf}: cheapest is ${b.cheapest.map((x) => x.provider).join(", ")} at $${c.input} input / $${c.output} output per 1M tokens (blended $${c.blended}). ${b.providerCount} providers listed. Data version ${b.version.id}.`;
  }
  if (tool === "resolve_model") return `"${b.query}" → ${b.model.name} (${b.model.slug}), match ${b.match}.`;
  if (tool === "list_models") return `${b.count} models, ${asOf}: ${b.models.map((m) => m.slug).join(", ")}.`;
  return `${b.model.name}, ${asOf}: ${b.providers.map((x) => `${x.provider} $${x.input}/$${x.output} (chat rank ${x.rank.chat ?? "-"})`).join("; ")}.`;
}

export function mcpHandle(d, msg) {
  const reply = (result) => ({ jsonrpc: "2.0", id: msg.id, result });
  const fail = (code, message) => ({ jsonrpc: "2.0", id: msg.id ?? null, error: { code, message } });
  if (!msg || msg.jsonrpc !== "2.0" || typeof msg.method !== "string") return fail(-32600, "Invalid Request");
  if (msg.id === undefined) return null; // notification: no response
  const p = msg.params || {};
  switch (msg.method) {
    case "initialize":
      return reply({ protocolVersion: PROTOCOLS.includes(p.protocolVersion) ? p.protocolVersion : PROTOCOLS[0],
        capabilities: { tools: { listChanged: false } },
        serverInfo: { name: "savingrabbit-prices", version: `1.0.0+${d.version.id}` },
        instructions: "Open-weight LLM API prices by provider. Call get_prices with the model the user named; if the result is NEEDS_CLARIFICATION, ask the user which candidate they mean. Quote prices with unit (USD per 1M tokens) and the fetch date. Listed prices are not a bill." });
    case "ping":
      return reply({});
    case "tools/list":
      return reply({ tools: TOOLS.map(({ core, ...t }) => t) });
    case "tools/call": {
      const tool = TOOLS.find((t) => t.name === p.name);
      if (!tool) return fail(-32602, `Unknown tool: ${p.name}`);
      const r = call(d, tool.core, p.arguments || {});
      return reply({ content: [{ type: "text", text: summary(tool.name, r.status, r.body) }],
        structuredContent: r.body, isError: r.status >= 400 });
    }
    default:
      return fail(-32601, `Method not found: ${msg.method}`);
  }
}

export async function mcp(context) {
  const { request, env } = context;
  if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: CORS });
  if (request.method !== "POST") {
    return new Response("MCP endpoint: POST JSON-RPC 2.0 (streamable HTTP, stateless). Server card: /.well-known/mcp.json\n",
      { status: 405, headers: { allow: "POST, OPTIONS", "content-type": "text/plain; charset=utf-8", ...CORS } });
  }
  const d = await loadData(env, request);
  const headers = { "content-type": "application/json", "x-savingrabbit-version": d.version.id, "cache-control": "no-store", ...CORS };
  let msg;
  try { msg = await request.json(); } catch {
    return new Response(JSON.stringify({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "Parse error" } }), { status: 400, headers });
  }
  const out = Array.isArray(msg) ? msg.map((m) => mcpHandle(d, m)).filter(Boolean) : mcpHandle(d, msg);
  if (out === null || (Array.isArray(out) && !out.length)) return new Response(null, { status: 202, headers });
  return new Response(JSON.stringify(out), { status: 200, headers });
}

// ----------------------------------------------------- page negotiation ---

/** Page path -> its .md and .json twins; null for files and API paths. */
export function twinsOf(path) {
  if (path.startsWith("/api/") || path === "/mcp" || path.startsWith("/.well-known/")) return null;
  const last = path.split("/").pop();
  if (last.includes(".") && !path.endsWith("/")) return null;
  const stem = path.replace(/\/+$/, "");
  return stem ? { md: `${stem}.md`, json: `${stem}.json` } : { md: "/index.md", json: null };
}

/** Which representation the Accept header prefers: text/html (default), text/markdown or application/json. */
export function preferred(accept) {
  const q = {};
  for (const part of String(accept || "").split(",")) {
    const [type, ...params] = part.trim().toLowerCase().split(";");
    if (!type) continue;
    const qp = params.map((x) => x.trim()).find((x) => x.startsWith("q="));
    q[type] = Math.max(q[type] ?? 0, qp ? Number(qp.slice(2)) || 0 : 1);
  }
  const html = Math.max(q["text/html"] ?? 0, q["*/*"] ?? 0, q["text/*"] ?? 0);
  const md = q["text/markdown"] ?? 0, js = q["application/json"] ?? 0;
  if (md > 0 && md >= html && md >= js) return "text/markdown";
  if (js > 0 && js > html) return "application/json";
  return "text/html";
}

const TYPES = { md: "text/markdown; charset=utf-8", txt: "text/plain; charset=utf-8", json: "application/json; charset=utf-8" };

export async function middleware(context) {
  const { request, env, next } = context;
  const url = new URL(request.url);
  if (url.pathname.startsWith("/api/") || url.pathname === "/mcp") return next();
  let d = null;
  try { d = await loadData(env, request); } catch { /* serve static pages even if the dataset is missing */ }
  const twin = twinsOf(url.pathname);
  let res = null;
  if (twin && (request.method === "GET" || request.method === "HEAD")) {
    const want = preferred(request.headers.get("accept"));
    if (want !== "text/html") {
      const target = want === "text/markdown" ? twin.md : twin.json;
      const r = target ? await env.ASSETS.fetch(new URL(target, url)) : { ok: false };
      // Pages falls back to an HTML page for missing files, so a twin counts only if it is not HTML.
      if (r.ok && !(r.headers.get("content-type") || "").includes("text/html")) {
        res = new Response(request.method === "HEAD" ? null : r.body, { status: 200, headers: r.headers });
        res.headers.set("content-type", want === "text/markdown" ? TYPES.md : TYPES.json);
        res.headers.set("content-location", target);
      }
    }
  }
  if (!res) {
    const r = await next();
    res = new Response(r.body, r);
  }
  const h = res.headers;
  if (d) h.set("x-savingrabbit-version", d.version.id);
  const ext = url.pathname.split(".").pop();
  if (url.pathname.endsWith(".md")) h.set("content-type", TYPES.md);
  if (url.pathname === "/llms.txt") h.set("content-type", TYPES.txt);
  if (url.pathname === "/.well-known/api-catalog") {
    h.set("content-type", 'application/linkset+json; profile="https://www.rfc-editor.org/info/rfc9727"');
  }
  if (["md", "json", "txt"].includes(ext) || url.pathname.startsWith("/.well-known/")) h.set("access-control-allow-origin", "*");
  if (twin) {
    h.append("vary", "Accept");
    const links = [`<${twin.md}>; rel="alternate"; type="text/markdown"`];
    if (twin.json) links.push(`<${twin.json}>; rel="alternate"; type="application/json"`);
    links.push(`</.well-known/api-catalog>; rel="api-catalog"`);
    h.set("link", links.join(", "));
  }
  return res;
}
