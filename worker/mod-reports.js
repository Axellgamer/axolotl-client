// Axolotl Client mod reports (Cloudflare Worker, module syntax).
//
// Players flag a mod as working or broken from the launcher or from the game.
// Reports stay pending until the dev confirms them with the dev password.
// Confirmed mods are public in GET /status so the launcher and the game show
// the green/red Working/Broken overlay without a new build.
//
// KV namespace bound as REPORTS:
//   report:<id>  pending or confirmed report
//   mod:<key>    confirmed mod alias -> { status, name, slug, updated, ... }
//
// Deploy with wrangler:
//   wrangler deploy --config <generated config with the REPORTS KV binding>
// The Pages workflow creates the KV namespace and deploys this Worker when the
// Cloudflare secrets are set.

const MAX_BODY_BYTES = 24000;
const MAX_REPORT_CHARS = 6000;
const MAX_LOG_CHARS = 8000;
const MAX_ITEMS = 500;
const KEY_REPORT = "report:";
const KEY_MOD = "mod:";
const DEFAULT_ADMIN_PASSWORD = "axolochiandfriends";

function corsHeaders(extra) {
  const headers = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Accept, X-Admin-Password",
    "Access-Control-Max-Age": "86400"
  };
  if (extra) {
    for (const key of Object.keys(extra)) {
      headers[key] = extra[key];
    }
  }
  return headers;
}

function jsonResponse(status, body) {
  return new Response(JSON.stringify(body), {
    status,
    headers: corsHeaders({ "Content-Type": "application/json; charset=utf-8" })
  });
}

function cleanText(value, max) {
  return String(value === null || value === undefined ? "" : value)
    .replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]+/g, " ")
    .replace(/\r\n?/g, "\n")
    .replace(/[ \t]+/g, " ")
    .trim()
    .slice(0, max);
}

function oneLine(value, max) {
  return cleanText(value, max).replace(/\s+/g, " ");
}

function normKey(value) {
  let s = String(value === null || value === undefined ? "" : value).toLowerCase();
  if (s.indexOf("cf:") === 0) {
    s = s.slice(3);
  }
  return s.replace(/[^a-z0-9]+/g, "").slice(0, 64);
}

function aliasKeys(raw) {
  const out = [];
  const seen = {};
  const add = function (value) {
    const key = normKey(value);
    if (key.length < 3 || seen[key]) {
      return;
    }
    seen[key] = true;
    out.push(key);
  };
  const list = [raw.slug, raw.title, raw.name, raw.modId, raw.projectId, raw.id];
  if (Array.isArray(raw.aliases)) {
    for (let i = 0; i < raw.aliases.length; i++) {
      list.push(raw.aliases[i]);
    }
  }
  for (let i = 0; i < list.length; i++) {
    add(list[i]);
  }
  return out;
}

function makeId() {
  try {
    if (typeof crypto !== "undefined" && crypto.randomUUID) {
      return String(crypto.randomUUID()).replace(/-/g, "").slice(0, 16);
    }
  } catch (e) {
  }
  return Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
}

function adminPassword(env) {
  const fromEnv = env && env.ADMIN_PASSWORD ? String(env.ADMIN_PASSWORD) : "";
  return fromEnv || DEFAULT_ADMIN_PASSWORD;
}

function givenPassword(request, body) {
  let value = "";
  try {
    value = request.headers.get("x-admin-password") || "";
  } catch (e) {
  }
  if (!value && body && typeof body === "object" && body.password) {
    value = String(body.password);
  }
  return String(value || "");
}

function isAdmin(env, supplied) {
  const want = adminPassword(env);
  const got = String(supplied || "");
  if (!got) {
    return false;
  }
  let diff = want.length ^ got.length;
  const n = Math.max(want.length, got.length);
  for (let i = 0; i < n; i++) {
    const a = i < want.length ? want.charCodeAt(i) : 0;
    const b = i < got.length ? got.charCodeAt(i) : 0;
    diff |= a ^ b;
  }
  return diff === 0;
}

async function readJsonBody(request) {
  let text;
  try {
    text = await request.text();
  } catch (e) {
    return { error: "Could not read the request" };
  }
  if (!text) {
    return { error: "Empty request" };
  }
  if (text.length > MAX_BODY_BYTES) {
    return { error: "Request is too large" };
  }
  try {
    const data = JSON.parse(text);
    if (!data || typeof data !== "object" || Array.isArray(data)) {
      return { error: "Request must be a JSON object" };
    }
    return { data };
  } catch (e) {
    return { error: "Request is not valid JSON" };
  }
}

async function listReports(env) {
  const listed = await env.REPORTS.list({ prefix: KEY_REPORT, limit: MAX_ITEMS });
  const keys = listed.keys || [];
  const items = await Promise.all(keys.map(async (entry) => {
    try {
      const rec = await env.REPORTS.get(entry.name, "json");
      if (!rec || typeof rec !== "object") {
        return null;
      }
      const meta = entry.metadata || {};
      return {
        id: String(entry.name).slice(KEY_REPORT.length),
        title: oneLine(meta.title || rec.title || "", 80),
        slug: oneLine(meta.slug || rec.slug || "", 80),
        modId: oneLine(meta.modId || rec.modId || "", 80),
        source: oneLine(meta.source || rec.source || "", 20),
        verdict: rec.verdict === "working" ? "working" : "broken",
        status: rec.status === "confirmed" ? "confirmed" : "pending",
        report: cleanText(rec.report || "", MAX_REPORT_CHARS),
        log: cleanText(rec.log || "", MAX_LOG_CHARS),
        created: Number(meta.created || rec.created || 0),
        confirmed: Number(rec.confirmed || 0)
      };
    } catch (e) {
      return null;
    }
  }));
  return items.filter(Boolean).sort((a, b) => (b.created || 0) - (a.created || 0));
}

async function listStatus(env) {
  const listed = await env.REPORTS.list({ prefix: KEY_MOD, limit: MAX_ITEMS });
  const keys = listed.keys || [];
  const items = await Promise.all(keys.map(async (entry) => {
    try {
      const rec = await env.REPORTS.get(entry.name, "json");
      if (!rec || typeof rec !== "object") {
        return null;
      }
      const meta = entry.metadata || {};
      const status = rec.status === "working" ? "working" : "broken";
      return {
        reportId: oneLine(rec.reportId || "", 40),
        name: oneLine(meta.name || rec.name || "", 80),
        slug: oneLine(meta.slug || rec.slug || "", 80),
        status: status,
        updated: Number(meta.updated || rec.updated || 0),
        aliases: Array.isArray(rec.aliases) ? rec.aliases.slice(0, 12) : []
      };
    } catch (e) {
      return null;
    }
  }));
  // Every alias key holds the same mod; return one entry per confirmed report.
  const seen = {};
  const clean = [];
  for (const item of items.filter(Boolean)) {
    const dedupe = item.reportId || (item.name + "|" + item.slug + "|" + item.status);
    if (seen[dedupe]) {
      continue;
    }
    seen[dedupe] = true;
    clean.push(item);
  }
  return clean;
}

async function confirmReport(env, id, action, verdict) {
  const rec = await env.REPORTS.get(KEY_REPORT + id, "json");
  if (!rec || typeof rec !== "object") {
    return { error: "Report not found", statusCode: 404 };
  }
  if (action === "reject") {
    await env.REPORTS.delete(KEY_REPORT + id);
    return { ok: true, action: "reject" };
  }
  const finalVerdict = verdict === "working" || verdict === "broken"
    ? verdict
    : (rec.verdict === "working" ? "working" : "broken");
  const updated = Date.now();
  const meta = {
    title: oneLine(rec.title || "", 80),
    slug: oneLine(rec.slug || "", 80),
    modId: oneLine(rec.modId || "", 80),
    source: oneLine(rec.source || "", 20),
    verdict: finalVerdict,
    status: "confirmed",
    created: Number(rec.created || updated),
    confirmed: updated
  };
  await env.REPORTS.put(KEY_REPORT + id, JSON.stringify(Object.assign({}, rec, meta)), { metadata: meta });

  const aliases = aliasKeys(rec);
  const storedAliases = [];
  for (let i = 0; i < aliases.length; i++) {
    const key = aliases[i];
    let old = null;
    try {
      old = await env.REPORTS.get(KEY_MOD + key, "json");
    } catch (e) {
      old = null;
    }
    let merged = old && Array.isArray(old.aliases) ? old.aliases.slice(0, 12) : [];
    for (let a = 0; a < aliases.length; a++) {
      if (merged.indexOf(aliases[a]) < 0 && merged.length < 12) {
        merged.push(aliases[a]);
      }
    }
    if (merged.indexOf(key) < 0) {
      merged.push(key);
    }
    if (old && old.status === finalVerdict && old.name === meta.title && old.slug === meta.slug) {
      storedAliases.push(key);
      continue;
    }
    const row = {
      name: meta.title,
      slug: meta.slug,
      status: finalVerdict,
      updated: updated,
      reportId: id,
      aliases: merged
    };
    await env.REPORTS.put(KEY_MOD + key, JSON.stringify(row), {
      metadata: {
        name: meta.title,
        slug: meta.slug,
        status: finalVerdict,
        updated: updated
      }
    });
    storedAliases.push(key);
  }
  return { ok: true, action: "confirm", verdict: finalVerdict, keys: storedAliases };
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: corsHeaders() });
    }
    if (url.pathname === "/" || url.pathname === "/health") {
      return jsonResponse(200, {
        ok: true,
        service: "axolotl-mod-reports",
        configured: !!env.REPORTS,
        hint: env.REPORTS ? "ready" : "REPORTS storage is not set up"
      });
    }
    if (!env.REPORTS) {
      return jsonResponse(503, { error: "REPORTS storage is not set up" });
    }
    try {
      return await handle(request, env, url);
    } catch (e) {
      return jsonResponse(503, {
        error: "REPORTS storage is not set up",
        detail: String((e && e.message) || e || "").slice(0, 160)
      });
    }
  }
};

async function handle(request, env, url) {
  {
    if (request.method === "GET" && url.pathname === "/status") {
      const mods = await listStatus(env);
      return jsonResponse(200, { mods: mods });
    }
    if (request.method === "GET" && url.pathname === "/reports") {
      if (!isAdmin(env, givenPassword(request, null))) {
        return jsonResponse(401, { error: "Wrong dev password" });
      }
      const reports = await listReports(env);
      return jsonResponse(200, { reports: reports });
    }
    if (request.method === "POST" && url.pathname === "/admin/check") {
      const parsed = await readJsonBody(request);
      const supplied = givenPassword(request, parsed.error ? null : parsed.data);
      if (!isAdmin(env, supplied)) {
        return jsonResponse(401, { error: "Wrong dev password" });
      }
      return jsonResponse(200, { ok: true });
    }
    if (request.method === "POST" && url.pathname === "/reports") {
      const parsed = await readJsonBody(request);
      if (parsed.error) {
        return jsonResponse(400, { error: parsed.error });
      }
      const body = parsed.data;
      const title = oneLine(body.title || body.name || "", 80);
      const slug = oneLine(body.slug || "", 80);
      const modId = oneLine(body.modId || body.projectId || body.id || "", 80);
      const source = oneLine(body.source || "", 20).toLowerCase();
      const verdict = body.verdict === "working" ? "working" : (body.verdict === "broken" ? "broken" : "");
      const report = cleanText(body.report || body.text || "", MAX_REPORT_CHARS);
      const log = cleanText(body.log || "", MAX_LOG_CHARS);
      if (!title && !slug) {
        return jsonResponse(400, { error: "A mod name is required" });
      }
      if (!verdict) {
        return jsonResponse(400, { error: "Choose working or broken" });
      }
      if (report.length < 4) {
        return jsonResponse(400, { error: "Write a short report first" });
      }
      const listed = await env.REPORTS.list({ prefix: KEY_REPORT, limit: MAX_ITEMS });
      if (listed.keys && listed.keys.length >= MAX_ITEMS) {
        return jsonResponse(429, { error: "Too many open reports. Ask the dev to clear them." });
      }
      const id = makeId();
      const created = Date.now();
      const rec = {
        title: title || slug,
        slug: slug,
        modId: modId,
        source: source || "unknown",
        verdict: verdict,
        report: report,
        log: log,
        status: "pending",
        created: created
      };
      await env.REPORTS.put(KEY_REPORT + id, JSON.stringify(rec), {
        metadata: {
          title: rec.title,
          slug: rec.slug,
          modId: rec.modId,
          source: rec.source,
          verdict: verdict,
          created: created
        }
      });
      return jsonResponse(201, { ok: true, id: id });
    }
    if (request.method === "POST" && url.pathname === "/reports/confirm") {
      const parsed = await readJsonBody(request);
      if (parsed.error) {
        return jsonResponse(400, { error: parsed.error });
      }
      const body = parsed.data;
      if (!isAdmin(env, givenPassword(request, body))) {
        return jsonResponse(401, { error: "Wrong dev password" });
      }
      const id = oneLine(body.id || "", 40);
      const action = body.action === "reject" ? "reject" : "confirm";
      if (!/^[A-Za-z0-9_-]{4,40}$/.test(id)) {
        return jsonResponse(400, { error: "Invalid report id" });
      }
      const verdict = body.verdict === "working" ? "working" : (body.verdict === "broken" ? "broken" : "");
      const result = await confirmReport(env, id, action, verdict);
      if (result.error) {
        return jsonResponse(result.statusCode || 400, { error: result.error });
      }
      return jsonResponse(200, result);
    }
    return jsonResponse(405, { error: "Method not allowed" });
  }
}
