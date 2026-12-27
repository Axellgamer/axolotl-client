// Axolotl Client layout store (Cloudflare Worker, module syntax).
//
// Title-screen layouts from the in-game Customize editor are stored in the KV
// namespace bound as LAYOUTS. The launcher Store page lists them with a preview
// and lets a player apply or download a layout.
//
// Deploy with wrangler:
//   wrangler deploy --config <generated config with the LAYOUTS KV binding>
// The Pages workflow creates the KV namespace and deploys this Worker when the
// Cloudflare secrets are set.

// Layouts that ship with the client. They are always listed, so "og" is
// available even when the KV namespace is empty or not configured.
const BUILTIN_LAYOUTS = [
  {
    id: "og",
    name: "og",
    source: "https://raw.githubusercontent.com/Axellgamer/axolotl-client/main/layouts/og.json"
  }
];

const MAX_BODY_BYTES = 64000;
const MAX_LAYOUTS = 60;
const KEY_PREFIX = "layout:";

function corsHeaders(extra) {
  const headers = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Accept",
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
    .replace(/[\u0000-\u001f\u007f]+/g, " ")
    .replace(/\s+/g, " ")
    .trim()
    .slice(0, max);
}

function normalizeLayout(raw) {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) {
    return null;
  }
  const layout = Object.assign({}, raw);
  layout.schema = 1;
  layout.name = cleanText(raw.name, 48) || "Untitled layout";
  layout.author = cleanText(raw.author, 32);
  layout.description = cleanText(raw.description, 200);
  if (!Array.isArray(layout.buttons)) {
    layout.buttons = [];
  }
  if (!Array.isArray(layout.elements)) {
    layout.elements = [];
  }
  layout.buttons = layout.buttons.slice(0, 64).filter((item) => item && typeof item === "object");
  layout.elements = layout.elements.slice(0, 64).filter((item) => item && typeof item === "object");
  return layout;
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

async function builtinLayouts() {
  const out = [];
  for (const entry of BUILTIN_LAYOUTS) {
    try {
      const res = await fetch(entry.source, { headers: { Accept: "application/json" } });
      if (!res.ok) {
        continue;
      }
      const layout = normalizeLayout(await res.json());
      if (!layout) {
        continue;
      }
      out.push({
        id: entry.id,
        name: cleanText(layout.name || entry.name, 48),
        author: cleanText(layout.author, 32),
        description: cleanText(layout.description, 200),
        created: 0,
        builtin: true,
        layout: layout
      });
    } catch (e) {
    }
  }
  return out;
}

async function listLayouts(env) {
  const listed = await env.LAYOUTS.list({ prefix: KEY_PREFIX, limit: MAX_LAYOUTS });
  const keys = listed.keys || [];
  const items = await Promise.all(keys.map(async (entry) => {
    try {
      const layout = await env.LAYOUTS.get(entry.name, "json");
      if (!layout || typeof layout !== "object") {
        return null;
      }
      const meta = entry.metadata || {};
      return {
        id: String(entry.name).slice(KEY_PREFIX.length),
        name: cleanText(meta.name || layout.name || "", 48),
        author: cleanText(meta.author || layout.author || "", 32),
        description: cleanText(meta.description || layout.description || "", 200),
        created: Number(meta.created || 0),
        layout: layout
      };
    } catch (e) {
      return null;
    }
  }));
  return items.filter(Boolean).sort((a, b) => (b.created || 0) - (a.created || 0));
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
        service: "axolotl-layout-store",
        configured: !!env.LAYOUTS
      });
    }
    if (request.method === "GET" && url.pathname === "/layouts") {
      const layouts = (await builtinLayouts()).concat(env.LAYOUTS ? await listLayouts(env) : []);
      return jsonResponse(200, { layouts: layouts });
    }
    if (request.method === "GET" && url.pathname.indexOf("/layouts/") === 0) {
      const id = url.pathname.slice("/layouts/".length);
      if (!/^[A-Za-z0-9_-]{4,40}$/.test(id)) {
        return jsonResponse(400, { error: "Invalid layout id" });
      }
      const builtin = (await builtinLayouts()).filter((item) => item.id === id)[0];
      if (builtin) {
        return jsonResponse(200, { id: id, layout: builtin.layout });
      }
      if (!env.LAYOUTS) {
        return jsonResponse(404, { error: "Layout not found" });
      }
      const layout = await env.LAYOUTS.get(KEY_PREFIX + id, "json");
      if (!layout) {
        return jsonResponse(404, { error: "Layout not found" });
      }
      return jsonResponse(200, { id: id, layout: layout });
    }
    if (!env.LAYOUTS) {
      return jsonResponse(503, { error: "The layout store is not configured on this Worker" });
    }
    if (request.method === "POST" && url.pathname === "/layouts") {
      let text;
      try {
        text = await request.text();
      } catch (e) {
        return jsonResponse(400, { error: "Could not read the layout" });
      }
      if (text.length === 0) {
        return jsonResponse(400, { error: "Empty layout" });
      }
      if (text.length > MAX_BODY_BYTES) {
        return jsonResponse(413, { error: "Layout is too large (limit 64 KB)" });
      }
      let raw;
      try {
        raw = JSON.parse(text);
      } catch (e) {
        return jsonResponse(400, { error: "Layout is not valid JSON" });
      }
      const layout = normalizeLayout(raw);
      if (!layout) {
        return jsonResponse(400, { error: "Layout must be a JSON object" });
      }
      const stored = JSON.stringify(layout);
      if (stored.length > MAX_BODY_BYTES) {
        return jsonResponse(413, { error: "Layout is too large (limit 64 KB)" });
      }
      const id = makeId();
      const created = Date.now();
      await env.LAYOUTS.put(KEY_PREFIX + id, stored, {
        metadata: {
          name: layout.name,
          author: layout.author,
          description: layout.description,
          created: created
        }
      });
      return jsonResponse(201, { ok: true, id: id, layout: layout });
    }
    return jsonResponse(405, { error: "Method not allowed" });
  }
};
