// Axolotl Client community configs (Cloudflare Worker, module syntax).
//
// A player sends a config from the launcher. It waits for the dev, then the dev
// approves it with the dev password. Approved configs are public in GET /list,
// so every launcher and every game shows them without a new build.
//
// KV namespace bound as CONFIGS:
//   cfg:<id>  one config record { id, status, created, config }
//
// Deploy with wrangler:
//   wrangler deploy worker/community-configs.js --name axolotl-community-configs
// Then set the repository variable COMMUNITY_CONFIGS_URL to the Worker URL, and
// put the same URL in branding/community-configs.txt for local builds.

const MAX_BODY_BYTES = 40000;
const MAX_NAME = 60;
const MAX_AUTHOR = 40;
const MAX_NOTES = 240;
const MAX_TAGS = 6;
const MAX_TAG_CHARS = 24;
const MAX_MODS = 80;
const MAX_PACKS = 20;
const KEY = "cfg:";
const DEFAULT_ADMIN_PASSWORD = "axolochiandfriends";

function cors(extra) {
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
    headers: cors({ "Content-Type": "application/json; charset=utf-8" })
  });
}

function cleanText(value, max) {
  return String(value === null || value === undefined ? "" : value)
    .replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]+/g, " ")
    .replace(/\r\n?/g, "\n")
    .replace(/\s+/g, " ")
    .trim()
    .slice(0, max);
}

function cleanTags(raw) {
  const out = [];
  const seen = {};
  const list = Array.isArray(raw) ? raw : [];
  for (const item of list) {
    const tag = cleanText(item, MAX_TAG_CHARS).toLowerCase().replace(/[^a-z0-9 -]/g, "");
    if (!tag || seen[tag] || out.length >= MAX_TAGS) {
      continue;
    }
    seen[tag] = true;
    out.push(tag);
  }
  return out;
}

function cleanSettings(raw) {
  const s = raw && typeof raw === "object" ? raw : {};
  const scale = String(s.scale === undefined || s.scale === null ? "" : s.scale);
  const renderScale = String(s.renderScale === undefined || s.renderScale === null ? "" : s.renderScale);
  const keepScale = /^(|0\.5|0\.75|1|1\.5|2)$/.test(scale);
  const keepRender = /^(|0\.5|0\.75|1)$/.test(renderScale);
  return {
    scale: keepScale ? scale : "",
    renderScale: keepRender ? renderScale : "",
    forceWebgl: !!s.forceWebgl,
    noShaderWarm: !!s.noShaderWarm,
    nomods: !!s.nomods,
    touch: !!s.touch,
    profiler: false
  };
}

function cleanMods(raw) {
  const out = [];
  const list = Array.isArray(raw) ? raw : [];
  for (const item of list) {
    if (out.length >= MAX_MODS) {
      break;
    }
    const slug = cleanText(item && (item.slug || item.project || item.title), 80);
    if (!slug) {
      continue;
    }
    out.push({ slug: slug, title: cleanText(item && item.title, 80) || slug });
  }
  return out;
}

function cleanPacks(raw) {
  const out = [];
  const list = Array.isArray(raw) ? raw : [];
  for (const item of list) {
    if (out.length >= MAX_PACKS) {
      break;
    }
    const name = cleanText(item && (item.name || item), 80);
    if (name) {
      out.push({ name: name });
    }
  }
  return out;
}

function cleanConfig(raw) {
  const c = raw && typeof raw === "object" ? raw : {};
  const name = cleanText(c.name, MAX_NAME);
  if (name.length < 3) {
    return null;
  }
  const out = {
    name: name,
    author: cleanText(c.author, MAX_AUTHOR) || "Anonymous",
    version: cleanText(c.version, 16),
    notes: cleanText(c.notes, MAX_NOTES),
    tags: cleanTags(c.tags),
    devices: cleanTags(c.devices),
    featured: false,
    recommended: false,
    settings: cleanSettings(c.settings),
    mods: cleanMods(c.mods),
    packs: cleanPacks(c.packs),
    options: c.options && typeof c.options === "object" ? c.options : {}
  };
  if (!out.tags.length) {
    out.tags = ["performance"];
  }
  return out;
}

function slugify(value) {
  return cleanText(value, 40).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
}

function randomId() {
  return Math.random().toString(36).slice(2, 8);
}

function adminPassword(env) {
  return String((env && env.ADMIN_PASSWORD) || DEFAULT_ADMIN_PASSWORD);
}

function isAdmin(request, env) {
  const given = String(request.headers.get("X-Admin-Password") || "");
  return given.length > 0 && given === adminPassword(env);
}

async function readJson(request) {
  const text = await request.text();
  if (text.length > MAX_BODY_BYTES) {
    throw new Error("Config is too big");
  }
  try {
    return text ? JSON.parse(text) : {};
  } catch (e) {
    throw new Error("Body is not valid JSON");
  }
}

function store(env) {
  return env && env.CONFIGS ? env.CONFIGS : null;
}

async function listAll(kv) {
  const out = [];
  let cursor = undefined;
  for (let page = 0; page < 20; page++) {
    const res = await kv.list({ prefix: KEY, cursor: cursor, limit: 100 });
    for (const key of res.keys) {
      const raw = await kv.get(key.name, "json");
      if (raw && raw.config) {
        out.push(raw);
      }
    }
    if (res.list_complete) {
      break;
    }
    cursor = res.cursor;
  }
  return out;
}

function sortConfigs(items) {
  return items.slice().sort((a, b) => {
    const fa = a.featured ? 1 : 0;
    const fb = b.featured ? 1 : 0;
    if (fa !== fb) {
      return fb - fa;
    }
    const ra = a.recommended ? 1 : 0;
    const rb = b.recommended ? 1 : 0;
    if (ra !== rb) {
      return rb - ra;
    }
    return String(a.name).toLowerCase() < String(b.name).toLowerCase() ? -1 : 1;
  });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const path = url.pathname.replace(/\/+$/, "") || "/";
    const kv = store(env);

    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: cors() });
    }
    if (!kv) {
      return jsonResponse(500, { error: "CONFIGS storage is not set up" });
    }

    if (request.method === "GET" && (path === "/" || path === "/list")) {
      const all = await listAll(kv);
      const configs = all
        .filter((rec) => rec.status === "published" && rec.config)
        .map((rec) => Object.assign({ id: rec.id }, rec.config));
      return jsonResponse(200, { schema: 1, configs: sortConfigs(configs) });
    }

    if (request.method === "GET" && path === "/pending") {
      if (!isAdmin(request, env)) {
        return jsonResponse(403, { error: "Wrong dev password" });
      }
      const all = await listAll(kv);
      const configs = all
        .filter((rec) => rec.status === "pending" && rec.config)
        .map((rec) => Object.assign({ id: rec.id }, rec.config));
      return jsonResponse(200, { configs: sortConfigs(configs) });
    }

    if (request.method === "POST" && path === "/submit") {
      let body;
      try {
        body = await readJson(request);
      } catch (e) {
        return jsonResponse(400, { error: String(e.message || e) });
      }
      const config = cleanConfig(body);
      if (!config) {
        return jsonResponse(400, { error: "Type a config name of at least 3 letters" });
      }
      const id = slugify(config.name) + "-" + randomId();
      await kv.put(KEY + id, JSON.stringify({
        id: id,
        status: "pending",
        created: Date.now(),
        config: config
      }));
      return jsonResponse(200, { ok: true, id: id });
    }

    if (request.method === "POST" && (path === "/approve" || path === "/reject")) {
      if (!isAdmin(request, env)) {
        return jsonResponse(403, { error: "Wrong dev password" });
      }
      let body;
      try {
        body = await readJson(request);
      } catch (e) {
        return jsonResponse(400, { error: String(e.message || e) });
      }
      const id = cleanText(body && body.id, 80);
      if (!id) {
        return jsonResponse(400, { error: "Missing config id" });
      }
      const key = KEY + id;
      const rec = await kv.get(key, "json");
      if (!rec || !rec.config) {
        return jsonResponse(404, { error: "No such config" });
      }
      if (path === "/reject") {
        await kv.delete(key);
        return jsonResponse(200, { ok: true, rejected: id });
      }
      rec.status = "published";
      rec.published = Date.now();
      if (body && body.recommended) {
        rec.config.recommended = true;
      }
      if (body && body.featured) {
        rec.config.featured = true;
      }
      await kv.put(key, JSON.stringify(rec));
      return jsonResponse(200, { ok: true, id: id });
    }

    return jsonResponse(404, { error: "Unknown path" });
  }
};
