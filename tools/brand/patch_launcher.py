#!/usr/bin/env python3
"""Apply the build-29 launcher design, resource pack manager and file manager helpers.

The launcher scripts are tracked files; this runs during the Pages build before the
site is staged, so the design and pack code land in the page without touching the
game or the mod engine.
"""
import shutil
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
LS = REPO / "target_teavm_263" / "wasm-gc" / "launcher"
CSS = REPO / "target_teavm_263" / "wasm-gc" / "minecraft-web-launcher.css"

P2 = LS / "part2.js.part"
P3 = LS / "part3.js.part"
P4 = LS / "part4.js.part"


def edit(path, pairs, marker):
    text = path.read_text(encoding="utf-8")
    if marker in text:
        return False
    for old, new in pairs:
        if old not in text:
            raise SystemExit("patch_launcher: anchor missing in %s" % path.name)
        text = text.replace(old, new, 1)
    path.write_text(text, encoding="utf-8")
    return True


PART2 = [
    (
        '\t\tvar logo = h("div", { class: "ax-side-logo", title: "Axolotl Client" }, ["A"]);',
        '\t\tvar logo = h("button", { type: "button", class: "ax-side-logo", title: "Axolotl Client", onclick: function () { go("instance"); } }, ["A"]);',
    ),
    (
        '\t\tfor (var j = 0; j < bottomIds.length; j++) { side.appendChild(navBtn(bottomIds[j])); }\n\t\tpageHost = h("main", { class: "ax-main" });',
        '\t\tfor (var j = 0; j < bottomIds.length; j++) { side.appendChild(navBtn(bottomIds[j])); }\n'
        '\t\tside.appendChild(h("a", { class: "ax-nav ax-discord", href: "https://discord.gg/pWP7P7ujy", target: "_blank", rel: "noopener noreferrer", "data-tip": "Discord", "aria-label": "Discord" }, [iconEl("users")]));\n'
        '\t\tside.appendChild(h("button", { type: "button", class: "ax-nav ax-profile-nav", title: "Profile", "data-tip": "Profile", "aria-label": "Profile", onclick: function () { go("settings"); } }, [h("img", { src: "icon.png", alt: "" })]));\n'
        '\t\tpageHost = h("main", { class: "ax-main" });',
    ),
    (
        '\t\t\telse if (id === "resources") { renderSimple(pageEl, "Resource Packs", "Resource packs", "Resource packs are added from the in-game options or copied to /config/resourcepacks with the file manager.", "image"); }',
        '\t\t\telse if (id === "resources") { renderResources(pageEl); }',
    ),
    (
        '\t\t\th("div", null, [\n\t\t\t\th("div", { class: "ax-title-wrap" }, [\n\t\t\t\t\th("h1", { text: INSTANCE_NAME }),',
        '\t\t\th("div", null, [\n\t\t\t\th("img", { class: "ax-logo-wide", src: "title-logo.png", alt: "Axolotl Client" }),\n\t\t\t\th("div", { class: "ax-title-wrap" }, [\n\t\t\t\t\th("h1", { text: INSTANCE_NAME }),',
    ),
    (
        '\t\t\t\th("button", { type: "button", class: "ax-launch-ghost", title: "Relaunch from the launcher", onclick: function () { refreshGame(); } }, [iconEl("refresh")])\n\t\t\t])',
        '\t\t\t\th("button", { type: "button", class: "ax-launch-ghost", title: "Relaunch from the launcher", onclick: function () { refreshGame(); } }, [iconEl("refresh")]),\n'
        '\t\t\t\th("button", { type: "button", class: "ax-quit", title: "Quit the launcher", onclick: function () { try { window.close(); } catch (e) {} toast("Close this tab to quit."); } }, "Quit")\n\t\t\t])',
    ),
    (
        '\t\t\telse if (id === "multiplayer") { renderSimple(pageEl, "Multiplayer", "Multiplayer", "Join Java servers with your Minecraft account through the in-game multiplayer screen.", "users"); }',
        '\t\t\telse if (id === "multiplayer") { renderMultiplayer(pageEl); }\n\t\t\telse if (id === "screenshots") { renderScreenshots(pageEl); }',
    ),
]

PART3 = [
    (
        '\t\t\th("p", { text: "0 resource packs added in game" }),',
        '\t\t\th("p", { id: "ax-packs-count", text: "Loading resource packs..." }),',
    ),
    (
        '\t\t\th("p", { text: "Join Java servers with your Minecraft account through Wisp. 0 saved servers." }),',
        '\t\t\th("div", { class: "ax-server-mini" }, [h("img", { src: "server-banner.png", alt: "" }), h("div", null, [h("b", { text: "AXOLOCHI-SMP" }), h("span", { text: "pl2.plugged.host37808" })])]),',
    ),
    (
        '\t\tvar shotCard = h("div", { class: "ax-card ax-clickable", onclick: function () { go("axolothrinth"); } }, [\n'
        '\t\t\th("div", { class: "ax-card-head" }, [iconEl("globe"), h("h3", { text: "Axolothrinth" })]),\n'
        '\t\t\th("div", { class: "ax-shot" }, [\n'
        '\t\t\t\th("img", { src: "boot-bg.png", alt: "" }),\n'
        '\t\t\t\th("div", { class: "ax-shot-cap" }, [h("b", { text: "Download mods" }), h("span", { text: "Browse Modrinth and install in one click" })])\n'
        '\t\t\t]),\n'
        '\t\t\th("button", { type: "button", class: "ax-link", onclick: function (e) { e.stopPropagation(); go("axolothrinth"); }, text: "OPEN AXOLOTHRINTH" })\n'
        '\t\t]);',
        '\t\tvar shotCard = h("div", { class: "ax-card ax-card-tall ax-clickable", onclick: function () { go("screenshots"); } }, [\n'
        '\t\t\th("div", { class: "ax-card-head" }, [iconEl("image"), h("h3", { text: "Screenshots" })]),\n'
        '\t\t\th("div", { class: "ax-shot" }, [\n'
        '\t\t\t\th("img", { src: "shots-card.jpg", alt: "" }),\n'
        '\t\t\t\th("div", { class: "ax-shot-cap" }, [h("b", { text: "Wilderness Bound" }), h("span", { text: "Minecraft: Java Edition " + MC_VERSION })])\n'
        '\t\t\t]),\n'
        '\t\t\th("button", { type: "button", class: "ax-link", onclick: function (e) { e.stopPropagation(); go("screenshots"); }, text: "VIEW SCREENSHOTS" })\n'
        '\t\t]);',
    ),
    (
        '\t\trefreshInstanceSoon();\n\t}',
        '\t\trefreshInstanceSoon();\n\t\trefreshPackCount();\n\t}',
    ),
]

PACK_JS = r'''
	/* ---------- browser storage: resource packs and options ---------- */
	var PACK_MODE_KEY = "axolotl.packs.mode";
	var PACK_2D = "AxolochiSMP-ResourcePack-v13-Fixed.zip";
	var PACK_3D = "AxolochiSMP-ResourcePack-v15-3D-Weapons.zip";
	var BUNDLED_PACKS = [PACK_2D, PACK_3D];
	function lsGet(k) { try { return window.localStorage.getItem(k) || ""; } catch (e) { return ""; } }
	function lsSet(k, v) { try { window.localStorage.setItem(k, v); } catch (e) {} }
	function packMode() { var m = lsGet(PACK_MODE_KEY); return m === "2d" || m === "3d" || m === "off" ? m : "3d"; }
	function readOptionsText() {
		return getFileBytes("/options.txt").then(function (b) {
			return b ? utf8Decode(b) : "";
		}).catch(function () { return ""; });
	}
	function optionsPackList(text) {
		var lines = String(text || "").split(/\r?\n/);
		for (var i = 0; i < lines.length; i++) {
			if (lines[i].indexOf("resourcePacks:") === 0) {
				try { var v = JSON.parse(lines[i].slice("resourcePacks:".length)); return Array.isArray(v) ? v : []; } catch (e) { return []; }
			}
		}
		return [];
	}
	function withPackList(text, list) {
		var line = "resourcePacks:" + JSON.stringify(list);
		var lines = String(text || "").split(/\r?\n/);
		var found = false;
		for (var i = 0; i < lines.length; i++) {
			if (lines[i].indexOf("resourcePacks:") === 0) { lines[i] = line; found = true; }
		}
		if (!found) { lines.push(line); }
		return lines.join("\n").replace(/\n*$/, "\n");
	}
	function writeOptionsText(text) { return putFileBytes("/options.txt", utf8Encode(text)); }
	function setPackEnabled(name, on) {
		return readOptionsText().then(function (text) {
			var list = optionsPackList(text);
			var id = "file/" + name;
			var at = list.indexOf(id);
			if (on && at < 0) { list.push(id); }
			if (!on && at >= 0) { list.splice(at, 1); }
			return writeOptionsText(withPackList(text, list));
		});
	}
	function applyPackMode(mode) {
		lsSet(PACK_MODE_KEY, mode);
		return readOptionsText().then(function (text) {
			var list = optionsPackList(text);
			list = list.filter(function (id) { return id !== "file/" + PACK_2D && id !== "file/" + PACK_3D; });
			if (mode === "2d") { list.push("file/" + PACK_2D); }
			if (mode === "3d") { list.push("file/" + PACK_3D); }
			return writeOptionsText(withPackList(text, list));
		});
	}
	function ensureBundledPacks() {
		return listFiles().then(function (list) {
			var present = {};
			for (var i = 0; i < list.length; i++) {
				var m = /^(?:\u0001)?\/resourcepacks\/([^\/\u0001]+)(?:\u0001\d+)?$/.exec(list[i].key);
				if (m) { present[m[1]] = true; }
			}
			var chain = Promise.resolve();
			BUNDLED_PACKS.forEach(function (name) {
				if (present[name]) { return; }
				chain = chain.then(function () {
					return fetch("packs/" + encodeURIComponent(name)).then(function (r) {
						if (!r.ok) { return null; }
						return r.arrayBuffer();
					}).then(function (buf) {
						if (!buf) { return null; }
						return putFileBytes("/resourcepacks/" + name, new Uint8Array(buf));
					});
				}).catch(function () {});
			});
			return chain;
		});
	}
	function listPacks() {
		return ensureBundledPacks().then(function () {
			return listFiles();
		}).then(function (list) {
			var map = {};
			for (var i = 0; i < list.length; i++) {
				var m = /^(?:\u0001)?\/resourcepacks\/([^\/\u0001]+?)(?:\u0001\d+)?$/.exec(list[i].key);
				if (!m || !/\.zip$/i.test(m[1])) { continue; }
				var name = m[1];
				if (!map[name]) { map[name] = 0; }
				map[name] += list[i].size || 0;
			}
			return Object.keys(map).sort(function (a, b) { return a.toLowerCase() < b.toLowerCase() ? -1 : 1; }).map(function (n) {
				return { name: n, size: map[n], bundled: BUNDLED_PACKS.indexOf(n) >= 0 };
			});
		});
	}
	function refreshPackCount() {
		readOptionsText().then(function (text) {
			var list = optionsPackList(text);
			var n = 0;
			for (var i = 0; i < list.length; i++) { if (String(list[i]).indexOf("file/") === 0) { n++; } }
			var el = doc.getElementById("ax-packs-count");
			if (el) { el.textContent = n + (n === 1 ? " pack enabled" : " packs enabled"); }
		}).catch(function () {});
	}

	/* ---------- resource packs page ---------- */
	function renderResources(el) {
		el.appendChild(h("div", { class: "ax-page-head" }, [
			h("div", null, [h("h1", { text: "Resource Packs" }), h("p", { text: "Packs are kept in this browser. A saved change applies the next time the game launches." })])
		]));
		var modeRow = h("div", { class: "ax-pack-switch" }, [h("strong", { text: "AXOLOTCHISMP packs" })]);
		var modes = [["2d", "2D"], ["3d", "3D"], ["off", "Off"]];
		var buttons = {};
		function paintMode() {
			var cur = packMode();
			for (var k in buttons) { if (Object.prototype.hasOwnProperty.call(buttons, k)) { buttons[k].classList.toggle("on", k === cur); } }
		}
		modes.forEach(function (pair) {
			var b = h("button", { type: "button", text: pair[1], onclick: function () {
				applyPackMode(pair[0]).then(function () {
					paintMode();
					toast("AXOLOTCHISMP packs: " + pair[1] + ". Relaunch the game to apply.");
					renderPage("resources");
				}).catch(function (e) { toast("Could not save the pack switch: " + (e && e.message ? e.message : e)); });
			} });
			buttons[pair[0]] = b;
			modeRow.appendChild(b);
		});
		paintMode();
		var fileInput = h("input", { type: "file", accept: ".zip,application/zip", multiple: true, style: "display:none" });
		fileInput.addEventListener("change", function () {
			var files = fileInput.files, chain = Promise.resolve(), n = 0;
			for (var i = 0; i < files.length; i++) {
				(function (file) {
					chain = chain.then(function () {
						return file.arrayBuffer().then(function (buf) {
							var name = file.name.replace(/[\\\/]/g, "_").replace(/[\u0000-\u001f]/g, "");
							if (!/\.zip$/i.test(name)) { name += ".zip"; }
							return putFileBytes("/resourcepacks/" + name, new Uint8Array(buf)).then(function () { n++; });
						});
					});
				})(files[i]);
			}
			chain.then(function () {
				fileInput.value = "";
				toast("Added " + n + (n === 1 ? " pack. Relaunch the game to load it." : " packs. Relaunch the game to load them."));
				renderPage("resources");
			}).catch(function (e) { toast("Could not add the pack: " + (e && e.message ? e.message : e)); });
		});
		el.appendChild(h("div", { class: "ax-pack-bar" }, [modeRow, h("button", { type: "button", class: "ax-btn ax-primary", onclick: function () { fileInput.click(); } }, [iconEl("upload"), "Add Pack"]), fileInput]));
		el.appendChild(h("p", { class: "ax-note", text: "2D uses the v13 pack. 3D uses the v15 weapons pack. Off turns both off. Your own packs stay as you set them." }));
		var list = h("div", { class: "ax-list", style: "margin-top:14px" }, [h("div", { class: "ax-empty", text: "Loading packs..." })]);
		el.appendChild(list);
		Promise.all([listPacks(), readOptionsText()]).then(function (res) {
			if (page !== "resources") { return; }
			clear(list);
			var packs = res[0], selected = optionsPackList(res[1]);
			if (!packs.length) { list.appendChild(h("div", { class: "ax-empty", text: "No packs yet. Add a .zip pack, or use the AXOLOTCHISMP switch." })); }
			packs.forEach(function (p) {
				var toggle = h("input", { type: "checkbox" });
				toggle.checked = selected.indexOf("file/" + p.name) >= 0;
				toggle.addEventListener("change", function () {
					setPackEnabled(p.name, toggle.checked).then(function () {
						toast(p.name + (toggle.checked ? " enabled. Relaunch the game to apply." : " disabled. Relaunch the game to apply."));
						refreshPackCount();
					}).catch(function (e) { toast("Could not change the pack: " + (e && e.message ? e.message : e)); });
				});
				var ico = h("div", { class: "ax-icon-box" }, [iconEl("image")]);
				var sub = (p.bundled ? "Bundled \u00b7 " : "") + formatBytes(p.size);
				var remove = h("button", { type: "button", class: "ax-btn ax-danger", title: "Delete " + p.name, onclick: function () {
					deleteKey("/resourcepacks/" + p.name).then(function () { return setPackEnabled(p.name, false); }).then(function () {
						toast("Removed " + p.name);
						renderPage("resources");
					});
				} }, [iconEl("trash")]);
				list.appendChild(h("div", { class: "ax-row" }, [ico, h("div", { class: "ax-row-main" }, [h("div", { class: "ax-row-title", text: p.name }), h("div", { class: "ax-row-sub", text: sub })]), h("div", { class: "ax-row-actions" }, [h("label", { class: "ax-switch", title: "Enable or disable this pack" }, [toggle, h("span")]), remove])]));
			});
		}).catch(function (e) {
			clear(list);
			list.appendChild(h("div", { class: "ax-empty", text: "Could not read the pack store: " + (e && e.message ? e.message : e) }));
		});
	}

	/* ---------- multiplayer page ---------- */
	function renderMultiplayer(el) {
		el.appendChild(h("div", { class: "ax-page-head" }, [
			h("div", null, [h("h1", { text: "Multiplayer" }), h("p", { text: "The AXOLOCHI-SMP server is always first in the game's server list." })])
		]));
		el.appendChild(h("div", { class: "ax-server-card" }, [
			h("img", { src: "server-banner.png", alt: "AXOLOCHI-SMP banner" }),
			h("div", { class: "ax-server-body" }, [
				h("h3", { text: "AXOLOCHI-SMP" }),
				h("div", { class: "ax-row-sub", text: "pl2.plugged.host37808" }),
				h("p", { text: "3D weapons and buckets from the v15 pack turn on when you join. You can change this on the Resource Packs page." }),
				h("button", { type: "button", class: "ax-btn ax-primary", onclick: function () {
					applyPackMode(packMode() === "off" ? "3d" : packMode()).then(function () {
						launchGame();
					}).catch(function () { launchGame(); });
				} }, [iconEl("play"), "Launch and join AXOLOCHI-SMP"])
			])
		]));
		el.appendChild(h("p", { class: "ax-note", style: "margin-top:12px", text: "Select AXOLOCHI-SMP in the game's server list, then press Join Server." }));
	}

	/* ---------- screenshots page ---------- */
	function renderScreenshots(el) {
		el.appendChild(h("div", { class: "ax-page-head" }, [h("div", null, [h("h1", { text: "Screenshots" }), h("p", { text: "Pictures you take in the game are kept in this browser." })])]));
		var host = h("div", { class: "ax-grid" });
		el.appendChild(host);
		listFiles().then(function (list) {
			if (page !== "screenshots") { return; }
			var shots = [];
			for (var i = 0; i < list.length; i++) {
				var m = /^(?:\u0001)?\/screenshots\/([^\/\u0001]+)(?:\u0001\d+)?$/.exec(list[i].key);
				if (m && /\.png$/i.test(m[1])) { shots.push(m[1]); }
			}
			shots = shots.filter(function (v, i, a) { return a.indexOf(v) === i; }).sort();
			if (!shots.length) {
				clear(host);
				host.appendChild(h("div", { class: "ax-empty", style: "grid-column:1/-1", text: "No screenshots yet. Press F2 in the game to take one." }));
				return;
			}
			clear(host);
			shots.slice(-12).reverse().forEach(function (name) {
				var card = h("div", { class: "ax-card" }, [h("div", { class: "ax-shot" }, [h("img", { alt: name })])]);
				host.appendChild(card);
				getFileBytes("/screenshots/" + name).then(function (b) {
					if (!b || !b.length) { return; }
					try { card.querySelector("img").src = URL.createObjectURL(new Blob([b], { type: "image/png" })); } catch (e) {}
				}).catch(function () {});
			});
		}).catch(function () {
			clear(host);
			host.appendChild(h("div", { class: "ax-empty", style: "grid-column:1/-1", text: "Could not read the screenshots." }));
		});
	}

	/* ---------- start ---------- */
'''


CSS_EXTRA = """

/* build-29: Modrinth-style cards, pack switch and server card */
#ax-launcher .ax-logo-wide { display: block; height: 28px; width: auto; margin: 0 0 10px; }
#ax-launcher .ax-quit { border: 1px solid var(--ax-border); background: transparent; color: var(--ax-muted); border-radius: 10px; padding: 0 12px; font-size: 12px; cursor: pointer; }
#ax-launcher .ax-quit:hover { color: var(--ax-text); border-color: #3a3f4f; }
#ax-launcher .ax-card-tall { grid-row: span 2; }
#ax-launcher .ax-card-tall .ax-shot { flex: 1 1 auto; }
#ax-launcher .ax-card-tall .ax-shot img { height: 100%; min-height: 260px; }
#ax-launcher .ax-server-mini { display: flex; gap: 10px; align-items: center; margin: 2px 0; }
#ax-launcher .ax-server-mini img { width: 42px; height: 42px; border-radius: 9px; object-fit: cover; flex: 0 0 auto; }
#ax-launcher .ax-server-mini b { display: block; font-size: 13px; }
#ax-launcher .ax-server-mini span { display: block; color: var(--ax-muted); font-size: 11.5px; }
#ax-launcher .ax-pack-bar { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; margin-top: 14px; }
#ax-launcher .ax-pack-switch { display: flex; align-items: center; gap: 6px; background: var(--ax-panel); border: 1px solid var(--ax-border); border-radius: 12px; padding: 7px 10px; }
#ax-launcher .ax-pack-switch strong { font-size: 13px; margin-right: 6px; }
#ax-launcher .ax-pack-switch button { border: 1px solid var(--ax-border); background: var(--ax-panel-2); color: var(--ax-muted); border-radius: 8px; padding: 6px 12px; font-size: 12.5px; font-weight: 650; cursor: pointer; }
#ax-launcher .ax-pack-switch button.on { background: var(--ax-green); border-color: transparent; color: #06130b; }
#ax-launcher .ax-server-card { display: flex; gap: 16px; align-items: flex-start; background: var(--ax-panel); border: 1px solid var(--ax-border); border-radius: var(--ax-radius); padding: 16px; flex-wrap: wrap; }
#ax-launcher .ax-server-card img { width: 132px; height: 132px; border-radius: 12px; object-fit: cover; flex: 0 0 auto; }
#ax-launcher .ax-server-body { flex: 1 1 320px; min-width: 0; }
#ax-launcher .ax-server-body h3 { font-size: 19px; margin: 0 0 2px; }
#ax-launcher .ax-server-body p { color: var(--ax-muted); font-size: 13px; margin: 8px 0 12px; line-height: 1.45; }
#ax-launcher .ax-side-logo img { width: 100%; height: 100%; object-fit: cover; }
#ax-launcher .ax-profile-nav img { width: 22px; height: 22px; border-radius: 50%; object-fit: cover; display: block; }
#ax-launcher .ax-discord { color: #8b93ff; }
#ax-launcher .ax-discord:hover { color: #b6bcff; }
"""


def main():
    changed = edit(P2, PART2, "ax-logo-wide")
    changed |= edit(P3, PART3, "shots-card.jpg")
    if "AXOLOTCHISMP packs" not in P4.read_text(encoding="utf-8"):
        text = P4.read_text(encoding="utf-8")
        marker = "\t/* ---------- start ---------- */"
        if marker not in text:
            raise SystemExit("patch_launcher: part4 start marker missing")
        text = text.replace(marker, PACK_JS, 1)
        old = 'if (!/^\\/config\\//.test(k) && !/^\\/saves\\/|^\\/resourcepacks\\/|^\\/shaderpacks\\//.test(k)) { continue; }'
        new = 'if (!/^\\/config\\//.test(k) && !/^\\/saves\\/|^\\/resourcepacks\\/|^\\/shaderpacks\\//.test(k) && !/^\\/(options\\.txt|servers\\.dat)$/.test(k)) { continue; }'
        if old in text:
            text = text.replace(old, new, 1)
        old2 = 'el.appendChild(h("div", { id: "ax-files-table-wrap" }, [h("div", { class: "ax-empty", text: "Loading files..." })]));'
        chips = ('el.appendChild(h("div", { class: "ax-folder-chips" }, [\n'
                 '\t\t\th("button", { type: "button", class: "ax-btn", text: "/config", onclick: function () { filesState.filter = "/config/"; renderPage("files"); } }),\n'
                 '\t\t\th("button", { type: "button", class: "ax-btn", text: "/resourcepacks", onclick: function () { filesState.filter = "/resourcepacks/"; renderPage("files"); } }),\n'
                 '\t\t\th("button", { type: "button", class: "ax-btn", text: "/mods", onclick: function () { filesState.filter = "/config/mods/"; renderPage("files"); } })\n'
                 '\t\t]));\n\t\t')
        if old2 in text:
            text = text.replace(old2, chips + old2, 1)
        P4.write_text(text, encoding="utf-8")
        changed = True
    css = CSS.read_text(encoding="utf-8")
    if "build-29: Modrinth-style cards" not in css:
        css += CSS_EXTRA
        CSS.write_text(css, encoding="utf-8")
        changed = True
    site = REPO / "site"
    if site.is_dir():
        logo = REPO / "brand" / "title-logo.png"
        if logo.is_file():
            shutil.copyfile(logo, site / "title-logo.png")
        packs = REPO / "branding" / "packs"
        if packs.is_dir():
            dst = site / "packs"
            dst.mkdir(exist_ok=True)
            for zip_path in sorted(packs.glob("*.zip")):
                shutil.copyfile(zip_path, dst / zip_path.name)
        print("launcher assets copied to site")
    print("launcher patched" if changed else "launcher already patched")


if __name__ == "__main__":
    main()
