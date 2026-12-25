// Axolotl Client CurseForge proxy (Cloudflare Worker, module syntax).
//
// Adds the private x-api-key header to CurseForge API requests so the key never
// reaches the public site or the single-file HTML download. Only the endpoints
// the launcher and the in-game Mods screen need are allowed.
//
// Deploy with wrangler:
//   wrangler deploy worker/curseforge-proxy.js --name axolotl-curseforge-proxy
// and set the Worker variable / secret CURSEFORGE_API_KEY in Cloudflare.

const API_BASE = "https://api.curseforge.com";

const ALLOWED_API_PATHS = [
  /^\/v1\/mods\/search$/,
  /^\/v1\/mods\/\d+$/,
  /^\/v1\/mods\/\d+\/files$/,
  /^\/v1\/mods\/\d+\/files\/\d+$/,
  /^\/v1\/mods\/\d+\/files\/\d+\/download-url$/
];

function isAllowedCdnHost(hostname) {
  const host = String(hostname || "").toLowerCase();
  return host === "edge.forgecdn.net"
    || host === "mediafilez.forgecdn.net"
    || host === "media.forgecdn.net"
    || host.endsWith(".forgecdn.net");
}

function corsHeaders(extra) {
  const headers = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, OPTIONS",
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

async function proxyDownload(requestUrl) {
  const target = requestUrl.searchParams.get("url") || "";
  let parsed;
  try {
    parsed = new URL(target);
  } catch (e) {
    return jsonResponse(400, { error: "Invalid download URL" });
  }
  if (parsed.protocol !== "https:" || !isAllowedCdnHost(parsed.hostname)) {
    return jsonResponse(403, { error: "Download host is not allowed" });
  }
  const upstream = await fetch(parsed.toString(), {
    method: "GET",
    headers: {
      "Accept": "application/octet-stream",
      "User-Agent": "AxolotlClient-CurseForgeProxy/1.0"
    }
  });
  if (!upstream.ok) {
    return jsonResponse(upstream.status === 404 ? 404 : 502, { error: "CurseForge CDN returned HTTP " + upstream.status });
  }
  const headers = corsHeaders({
    "Content-Type": upstream.headers.get("content-type") || "application/octet-stream"
  });
  const length = upstream.headers.get("content-length");
  if (length) {
    headers["Content-Length"] = length;
  }
  return new Response(upstream.body, { status: 200, headers });
}

export default {
  async fetch(request, env) {
    const requestUrl = new URL(request.url);
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: corsHeaders() });
    }
    if (request.method !== "GET") {
      return jsonResponse(405, { error: "Method not allowed" });
    }
    if (requestUrl.pathname === "/" || requestUrl.pathname === "/health") {
      return jsonResponse(200, {
        ok: true,
        service: "axolotl-curseforge-proxy",
        configured: !!env.CURSEFORGE_API_KEY
      });
    }
    if (requestUrl.pathname === "/cf/download") {
      return proxyDownload(requestUrl);
    }
    if (!ALLOWED_API_PATHS.some((pattern) => pattern.test(requestUrl.pathname))) {
      return jsonResponse(403, { error: "Endpoint not allowed" });
    }
    if (!env.CURSEFORGE_API_KEY) {
      return jsonResponse(500, { error: "CURSEFORGE_API_KEY is not configured on this Worker" });
    }
    const upstream = await fetch(API_BASE + requestUrl.pathname + requestUrl.search, {
      method: "GET",
      headers: {
        "Accept": "application/json",
        "x-api-key": env.CURSEFORGE_API_KEY,
        "User-Agent": "AxolotlClient-CurseForgeProxy/1.0"
      }
    });
    const body = await upstream.arrayBuffer();
    return new Response(body, {
      status: upstream.status,
      headers: corsHeaders({
        "Content-Type": upstream.headers.get("content-type") || "application/json; charset=utf-8"
      })
    });
  }
};
