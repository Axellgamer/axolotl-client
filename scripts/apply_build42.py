import json, re

def resolve_version():
    p = "webcraft-version.json"
    s = open(p, encoding="utf-8").read()
    if "<<<<<<<" in s:
        m = re.search(r"<<<<<<< HEAD\n(.*?)=======\n(.*?)>>>>>>> [0-9a-f]+", s, re.S)
        head, up = m.group(1), m.group(2)
        date = re.search(r'"releaseDate": "([^"]+)"', up).group(1)
        head = re.sub(r'"releaseDate": "[^"]+"', '"releaseDate": "%s"' % date, head)
        s = s[:m.start()] + head + s[m.end():]
        open(p, "w", encoding="utf-8").write(s)
        return date
    return None

resolve_version()

def edit(path, pairs):
    s = open(path, encoding="utf-8").read()
    for old, new in pairs:
        if old not in s:
            raise SystemExit("missing snippet in %s: %r" % (path, old[:60]))
        s = s.replace(old, new, 1)
    open(path, "w", encoding="utf-8").write(s)

OG = {
  "schema": 1,
  "name": "og",
  "author": "AXOLOCHI",
  "description": "Classic Minecraft Java title screen: rotating panorama, chunky Axolotl Client logo, yellow splash, old full width menu rows, icon row and the bottom Options/Quit pair.",
  "background": {"style": "default", "color1": "#2b1d11", "color2": "#1b1209"},
  "title": {"text": "Axolotl Client", "x": 0.5, "y": 0.3, "color": "#ffffff", "show": False, "showLogo": False, "logoX": 0.5, "logoY": 0.14, "logoWidth": 0.34},
  "elements": [
    {"id": "og_logo", "type": "image", "image": "logo", "text": "", "x": 0.5, "y": 0.155, "w": 0.44, "h": 0.062, "color": "#ffffff", "size": 12, "visible": True, "animation": "none", "rotate": 0},
    {"id": "og_byline", "type": "text", "text": "by AXOLOCHI", "x": 0.5, "y": 0.208, "w": 0.2, "h": 0.03, "color": "#d8d8d8", "size": 9, "visible": True, "animation": "none", "rotate": 0},
    {"id": "og_splash", "type": "text", "text": "Woo, facepunch!", "x": 0.73, "y": 0.16, "w": 0.2, "h": 0.03, "color": "#ffff3c", "size": 13, "visible": True, "animation": "pulse", "rotate": -18}
  ],
  "buttons": [
    {"id": "singleplayer", "label": "Singleplayer", "x": 0.5, "y": 0.375, "w": 0.2, "h": 0.036, "visible": True, "custom": False, "action": "none", "value": ""},
    {"id": "multiplayer", "label": "Multiplayer", "x": 0.5, "y": 0.42, "w": 0.2, "h": 0.036, "visible": True, "custom": False, "action": "none", "value": ""},
    {"id": "realms", "label": "Minecraft Realms", "x": 0.5, "y": 0.465, "w": 0.2, "h": 0.036, "visible": True, "custom": False, "action": "none", "value": ""},
    {"id": "og_player", "label": "P", "x": 0.444, "y": 0.523, "w": 0.03, "h": 0.05, "visible": True, "custom": True, "action": "profile", "value": ""},
    {"id": "og_language", "label": "L", "x": 0.482, "y": 0.523, "w": 0.03, "h": 0.05, "visible": True, "custom": True, "action": "options", "value": ""},
    {"id": "og_accessibility", "label": "A", "x": 0.52, "y": 0.523, "w": 0.03, "h": 0.05, "visible": True, "custom": True, "action": "options", "value": ""},
    {"id": "og_news", "label": "N", "x": 0.558, "y": 0.523, "w": 0.03, "h": 0.05, "visible": True, "custom": True, "action": "url", "value": "https://github.com/Axellgamer/axolotl-client/releases"},
    {"id": "og_mods", "label": "Mods", "x": 0.46, "y": 0.575, "w": 0.0765, "h": 0.036, "visible": True, "custom": True, "action": "mods", "value": ""},
    {"id": "og_shaders", "label": "Shaders", "x": 0.54, "y": 0.575, "w": 0.0765, "h": 0.036, "visible": True, "custom": True, "action": "shaders", "value": ""},
    {"id": "options", "label": "Options...", "x": 0.46, "y": 0.62, "w": 0.0765, "h": 0.036, "visible": True, "custom": False, "action": "none", "value": ""},
    {"id": "quit", "label": "Quit Game", "x": 0.54, "y": 0.62, "w": 0.0765, "h": 0.036, "visible": True, "custom": False, "action": "none", "value": ""}
  ]
}

import os
os.makedirs("layouts", exist_ok=True)
with open("layouts/og.json", "w", encoding="utf-8") as f:
    json.dump(OG, f, indent=2)
    f.write("\n")

edit("worker/layout-store.js", [
("""const MAX_BODY_BYTES = 64000;""",
"""// Layouts that ship with the client. They are always listed, so "og" is
// available even when the KV namespace is empty or not configured.
const BUILTIN_LAYOUTS = [
  {
    id: "og",
    name: "og",
    source: "https://raw.githubusercontent.com/Axellgamer/axolotl-client/main/layouts/og.json"
  }
];

const MAX_BODY_BYTES = 64000;"""),
("""async function listLayouts(env) {""",
"""async function builtinLayouts() {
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

async function listLayouts(env) {"""),
("""    if (!env.LAYOUTS) {
      return jsonResponse(503, { error: "The layout store is not configured on this Worker" });
    }
    if (request.method === "GET" && url.pathname === "/layouts") {
      const layouts = await listLayouts(env);
      return jsonResponse(200, { layouts: layouts });
    }
    if (request.method === "GET" && url.pathname.indexOf("/layouts/") === 0) {
      const id = url.pathname.slice("/layouts/".length);
      if (!/^[A-Za-z0-9_-]{4,40}$/.test(id)) {
        return jsonResponse(400, { error: "Invalid layout id" });
      }
      const layout = await env.LAYOUTS.get(KEY_PREFIX + id, "json");
      if (!layout) {
        return jsonResponse(404, { error: "Layout not found" });
      }
      return jsonResponse(200, { id: id, layout: layout });
    }""",
"""    if (request.method === "GET" && url.pathname === "/layouts") {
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
    }"""),
])

PART3 = "target_teavm_263/wasm-gc/launcher/part3.js.part"
p3 = open(PART3, encoding="utf-8").read()
p3 = p3.replace("""\t\t\telements: Array.isArray(l.elements) ? l.elements.slice(0, 64) : []
\t\t};""", """\t\t\telements: Array.isArray(l.elements) ? l.elements.slice(0, 64) : [],
\t\t\trotate: function (e) { var n = Number(e && e.rotate); return isFinite(n) ? Math.max(-180, Math.min(180, n)) : 0; }
\t\t};""", 1)
line = """\t\telse if (l.background.style === "gradient") { box.style.background = "linear-gradient(180deg," + l.background.color1 + "," + l.background.color2 + ")"; }"""
p3 = p3.replace(line, line + """
\t\telse { box.style.background = "linear-gradient(180deg,#8fc7e8 0%,#cfe8f5 52%,#6f9c46 53%,#3a2a17 100%)"; }""", 1)
p3 = p3.replace("""\t\t\t\tnode.style.fontSize = Math.max(9, Math.round(numOr(e.size, 12) * 0.65)) + "px";
\t\t\t} else if (type === "rect") {""", """\t\t\t\tnode.style.fontSize = Math.max(9, Math.round(numOr(e.size, 12) * 0.65)) + "px";
\t\t\t\tif (l.rotate(e)) { node.style.transform = "translate(-50%, -50%) rotate(" + l.rotate(e) + "deg)"; }
\t\t\t} else if (type === "rect") {""", 1)

helper = '''\tvar OG_LAYOUT_URL = "https://raw.githubusercontent.com/Axellgamer/axolotl-client/main/layouts/og.json";
\tfunction storeCard(layout, fallbackName, tag) {
\t\tvar norm = layoutNorm(layout);
\t\tvar name = norm.name || fallbackName || "Untitled layout";
\t\tvar author = norm.author || "";
\t\tvar desc = norm.description || "";
\t\treturn h("div", { class: "ax-store-card" }, [
\t\t\tlayoutPreview(layout),
\t\t\th("div", { class: "ax-store-meta" }, [
\t\t\t\th("div", { class: "ax-store-name", text: name }),
\t\t\t\th("div", { class: "ax-store-author", text: (author ? ("by " + author) : "by unknown") + (tag ? (" \\u00b7 " + tag) : "") }),
\t\t\t\tdesc ? h("div", { class: "ax-store-desc", text: desc }) : null,
\t\t\t\th("div", { class: "ax-row-actions", style: "margin-top:8px" }, [
\t\t\t\t\tbtnEl("Apply", function () {
\t\t\t\t\t\tif (!lsSet(LS_LAYOUT, JSON.stringify(layout))) { toast("Could not save the layout in this browser."); return; }
\t\t\t\t\t\ttoast("Layout applied. Launch the game to see it on the title screen.");
\t\t\t\t\t}, "primary"),
\t\t\t\t\tbtnEl("Download", function () {
\t\t\t\t\t\tvar blob = new Blob([JSON.stringify(layout, null, 2)], { type: "application/json" });
\t\t\t\t\t\tvar url = URL.createObjectURL(blob);
\t\t\t\t\t\tvar a = doc.createElement("a");
\t\t\t\t\t\ta.href = url;
\t\t\t\t\t\ta.download = "axolotl-layout-" + String(name).replace(/[^A-Za-z0-9_-]+/g, "_") + ".json";
\t\t\t\t\t\tdoc.body.appendChild(a); a.click(); doc.body.removeChild(a);
\t\t\t\t\t\tsetTimeout(function () { try { URL.revokeObjectURL(url); } catch (e) {} }, 2000);
\t\t\t\t\t}, "", "download")
\t\t\t\t])
\t\t\t])
\t\t]);
\t}
'''
p3 = p3.replace("\tfunction renderStorePage(el) {\n", helper + "\tfunction renderStorePage(el) {\n", 1)
start = p3.index("\t\tvar base = layoutStoreUrl();\n", p3.index("\tfunction renderStorePage(el) {"))
end = p3.index("\t\tloadStore();\n", start) + len("\t\tloadStore();\n")
p3 = p3[:start] + '''\t\tvar base = layoutStoreUrl();
\t\tvar builtin = h("div", { class: "ax-store-grid" }, [emptyEl("Loading the og layout...")]);
\t\tel.appendChild(h("h3", { text: "Built-in layouts" }));
\t\tel.appendChild(builtin);
\t\tfetch(OG_LAYOUT_URL, { headers: { Accept: "application/json" } }).then(function (r) {
\t\t\tif (!r.ok) { throw new Error("HTTP " + r.status); }
\t\t\treturn r.json();
\t\t}).then(function (layout) {
\t\t\tclear(builtin);
\t\t\tbuiltin.appendChild(storeCard(layout, "og", "built-in"));
\t\t}).catch(function (e) {
\t\t\tclear(builtin);
\t\t\tbuiltin.appendChild(emptyEl("Could not load the built-in og layout: " + (e && e.message ? e.message : e)));
\t\t});
\t\tel.appendChild(h("h3", { text: "Community layouts", style: "margin-top:18px" }));
\t\tvar list = h("div", { class: "ax-store-grid" }, [emptyEl("Loading layouts...")]);
\t\tel.appendChild(h("div", { class: "ax-row-actions", style: "margin-bottom:12px" }, [
\t\t\tbtnEl("Refresh", function () { loadStore(); }, "", "refresh")
\t\t]));
\t\tel.appendChild(list);
\t\tloadStore();
''' + p3[end:]
p3 = p3.replace('''\t\tfunction loadStore() {
\t\t\tclear(list);
\t\t\tlist.appendChild(emptyEl("Loading layouts..."));
''', '''\t\tfunction loadStore() {
\t\t\tclear(list);
\t\t\tif (!base) {
\t\t\t\tlist.appendChild(emptyEl("The community layout store is not configured yet. Set the LAYOUT_STORE_URL repository variable or deploy the layout store Worker to turn it on."));
\t\t\t\treturn;
\t\t\t}
\t\t\tlist.appendChild(emptyEl("Loading layouts..."));
''', 1)
i = p3.index("\t\t\t\titems.forEach(function (item) {", p3.index("function loadStore()"))
j = p3.index("\n\t\t\t\t});\n", i) + len("\n\t\t\t\t});\n")
p3 = p3[:i] + '''\t\t\t\titems.forEach(function (item) {
\t\t\t\t\tlist.appendChild(storeCard(item && item.layout ? item.layout : item, item && item.name, "community"));
\t\t\t\t});
''' + p3[j:]
open(PART3, "w", encoding="utf-8").write(p3)

edit("target_teavm_263/src/main/java/net/minecraft/client/web/AxolotlLayout.java", [
("""\tprivate static final String[][] DEFAULT_BUTTONS = {
\t\t{ "edit_profile", "Edit Profile" },""",
"""\tprivate static final String[][] DEFAULT_BUTTONS = {
\t\t{ "singleplayer", "Singleplayer" },
\t\t{ "multiplayer", "Multiplayer" },
\t\t{ "realms", "Minecraft Realms" },
\t\t{ "edit_profile", "Edit Profile" },"""),
("""\t\t{ "quit", "Quit" }
\t};""",
"""\t\t{ "quit", "Quit" }
\t};

\t/** Button ids that mean the same thing but carry a different label in each screen. */
\tprivate static final String[][] LABEL_ALIASES = {
\t\t{ "singleplayer", "singleplayer" },
\t\t{ "multiplayer", "multiplayer" },
\t\t{ "realms", "minecraft realms" },
\t\t{ "realms", "realms" },
\t\t{ "edit_profile", "edit profile" },
\t\t{ "edit_profile", "profile" },
\t\t{ "options", "options" },
\t\t{ "quit", "quit" },
\t\t{ "quit", "quit game" }
\t};"""),
("""\t\tpublic boolean visible = true;
\t\tpublic String animation = "none";
\t}""",
"""\t\tpublic boolean visible = true;
\t\tpublic String animation = "none";
\t\tpublic float rotate = 0.0F;
\t}"""),
("""\t\t\tn.visible = e.visible;
\t\t\tn.animation = e.animation;
\t\t\tout.elements.add(n);""",
"""\t\t\tn.visible = e.visible;
\t\t\tn.animation = e.animation;
\t\t\tn.rotate = e.rotate;
\t\t\tout.elements.add(n);"""),
("""\t\t\to.addProperty("visible", e.visible);
\t\t\to.addProperty("animation", e.animation);
\t\t\tels.add(o);""",
"""\t\t\to.addProperty("visible", e.visible);
\t\t\to.addProperty("animation", e.animation);
\t\t\to.addProperty("rotate", round4(e.rotate));
\t\t\tels.add(o);"""),
("""\t\t\t\t\te.visible = bool(o, "visible", true);
\t\t\t\t\te.animation = validAnimation(str(o, "animation", "none"));
\t\t\t\t\tout.elements.add(e);""",
"""\t\t\t\t\te.visible = bool(o, "visible", true);
\t\t\t\t\te.animation = validAnimation(str(o, "animation", "none"));
\t\t\t\t\te.rotate = clamp(num(o, "rotate", 0.0F), -180.0F, 180.0F);
\t\t\t\t\tout.elements.add(e);"""),
("""\tprivate static String idForLabel(final String label) {
\t\tif (label == null) {
\t\t\treturn null;
\t\t}
\t\tfor (int i = 0; i < DEFAULT_BUTTONS.length; i++) {
\t\t\tif (DEFAULT_BUTTONS[i][1].equals(label)) {
\t\t\t\treturn DEFAULT_BUTTONS[i][0];
\t\t\t}
\t\t}
\t\treturn null;
\t}""",
"""\tprivate static String idForLabel(final String label) {
\t\tString norm = normalizeLabel(label);
\t\tif (norm.isEmpty()) {
\t\t\treturn null;
\t\t}
\t\tfor (int i = 0; i < LABEL_ALIASES.length; i++) {
\t\t\tif (LABEL_ALIASES[i][1].equals(norm)) {
\t\t\t\treturn LABEL_ALIASES[i][0];
\t\t\t}
\t\t}
\t\tfor (int i = 0; i < DEFAULT_BUTTONS.length; i++) {
\t\t\tif (normalizeLabel(DEFAULT_BUTTONS[i][1]).equals(norm)) {
\t\t\t\treturn DEFAULT_BUTTONS[i][0];
\t\t\t}
\t\t}
\t\treturn null;
\t}

\tprivate static String normalizeLabel(final String label) {
\t\tif (label == null) {
\t\t\treturn "";
\t\t}
\t\tString s = label.trim().toLowerCase(Locale.ROOT);
\t\twhile (s.endsWith(".")) {
\t\t\ts = s.substring(0, s.length() - 1).trim();
\t\t}
\t\treturn s;
\t}"""),
])

edit("target_teavm_263/src/main/java/net/minecraft/client/web/AxolotlLayoutRenderer.java", [
("""\t\t\t} else {
\t\t\t\tComponent text = Component.literal(e.text == null ? "" : e.text);
\t\t\t\tint tw = font.width(text);
\t\t\t\tgraphics.text(font, text, Math.round(cx - tw / 2.0F), Math.round(cy) - 4, color);
\t\t\t}""",
"""\t\t\t} else {
\t\t\t\tComponent text = Component.literal(e.text == null ? "" : e.text);
\t\t\t\tint tw = font.width(text);
\t\t\t\tint tx = Math.round(cx - tw / 2.0F);
\t\t\t\tint ty = Math.round(cy) - 4;
\t\t\t\tif (e.rotate == 0.0F) {
\t\t\t\t\tgraphics.text(font, text, tx, ty, color);
\t\t\t\t} else {
\t\t\t\t\tgraphics.pose().pushMatrix();
\t\t\t\t\tgraphics.pose().rotateAbout((float) Math.toRadians(e.rotate), cx, cy);
\t\t\t\t\tgraphics.text(font, text, tx, ty, color);
\t\t\t\t\tgraphics.pose().popMatrix();
\t\t\t\t}
\t\t\t}"""),
])

edit(".github/workflows/pages.yml", [
("tag_name: build-41", "tag_name: build-42"),
("name: Axolotl Client build-41", "name: Axolotl Client build-42"),
("Single-file Axolotl Client HTML (build-41) on WebCraft 26.3.3-beta.90,", "Single-file Axolotl Client HTML (build-42) on WebCraft 26.3.3-beta.92,"),
("the layout store preview and downloads,", "the layout store preview and downloads (including the built-in og classic layout),"),
])

print("patched: og layout, layout store worker, launcher store page, title screen layout, release tag")
