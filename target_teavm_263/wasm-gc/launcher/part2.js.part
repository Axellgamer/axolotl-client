				var names = [];
				for (var i = 0; i < meta.authors.length; i++) {
					var a = meta.authors[i];
					if (typeof a === "string") { names.push(a); }
					else if (a && a.name) { names.push(String(a.name)); }
				}
				out.authors = names.join(", ");
			}
			var icon = meta.icon;
			if (icon && typeof icon === "object") { icon = icon["1"] || icon["2"] || icon["128"] || icon["64"] || ""; }
			if (icon && typeof icon === "string") {
				return zipEntry(bytes, icon.replace(/^\//, "")).then(function (img) {
					if (img && img.length && typeof Blob === "function" && typeof URL !== "undefined" && URL.createObjectURL) {
						try { out.iconUrl = URL.createObjectURL(new Blob([img], { type: "image/png" })); } catch (e) {}
					}
					metaCache[name] = out;
					return out;
				});
			}
			metaCache[name] = out;
			return out;
		}, function () { return out; });
	}

	/* ---------- mods ---------- */
	var modsState = { mods: [], loaded: false };
	function modKeyRe(name) {
		var esc = name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
		return new RegExp("^(?:\\u0001)?/config/mods/" + esc + "(?:\\u0001\\d+)?$");
	}
	function sanitizeModName(name) {
		var n = String(name || "").replace(/[\\\/]/g, "_").replace(/[\u0000-\u001f]/g, "").trim();
		if (!n) { n = "mod.jar"; }
		if (!/\.(jar|mjs|js|zip)$/i.test(n)) { n += ".jar"; }
		return n;
	}
	function markJavaMods() {
		try { window.localStorage.setItem("minecraft.webmods.hasJavaMods", "1"); } catch (e) {}
	}
	function parseStateDisabled(text) {
		var off = {};
		if (!text) { return off; }
		var lines = String(text).split(/\r?\n/);
		for (var i = 0; i < lines.length; i++) {
			var l = lines[i].trim();
			if (l.indexOf("disabled=") === 0) { off[l.slice(9).trim()] = true; }
		}
		return off;
	}
	function serializeState(disabledMap) {
		var out = [];
		for (var k in disabledMap) {
			if (Object.prototype.hasOwnProperty.call(disabledMap, k) && disabledMap[k]) { out.push("disabled=" + k); }
		}
		return out.join("\n") + (out.length ? "\n" : "");
	}
	function loadMods(force) {
		if (modsState.loaded && !force) { return Promise.resolve(modsState); }
		return listFiles().then(function (list) {
			var map = {}, i, m, f;
			for (i = 0; i < list.length; i++) {
				f = list[i];
				m = /^(?:\u0001)?\/config\/mods\/([^\/\u0001]+)$/.exec(f.key);
				if (m && /\.(jar|mjs|js|zip)$/i.test(m[1])) {
					if (!map[m[1]]) { map[m[1]] = { file: m[1], size: 0 }; }
					if (f.size > map[m[1]].size) { map[m[1]].size = f.size; }
				}
			}
			var names = Object.keys(map).sort(function (a, b) { return a.toLowerCase() < b.toLowerCase() ? -1 : 1; });
			var stateP = getFileBytes("/config/mods/state.txt").then(function (b) {
				if (b) { return b; }
				return getFileBytes("\u0001/config/mods/state.txt");
			}).catch(function () { return null; });
			return stateP.then(function (stateBytes) {
				var disabled = parseStateDisabled(stateBytes ? utf8Decode(stateBytes) : "");
				var mods = [];
				var jobs = names.map(function (n) {
					var rec = { file: n, size: map[n].size, enabled: !disabled[n], id: "", name: n.replace(/\.[^.]+$/, ""), version: "", description: "", authors: "", iconUrl: "" };
					mods.push(rec);
					return getFileBytes("/config/mods/" + n).then(function (b) {
						if (!b) { return getFileBytes("\u0001/config/mods/" + n); }
						return b;
					}).then(function (b) {
						if (!b || !/\.(jar|zip)$/i.test(n)) { return null; }
						return readJarMeta(n, b).then(function (meta) {
							rec.id = meta.id; rec.name = meta.name || rec.name; rec.version = meta.version;
							rec.description = meta.description; rec.authors = meta.authors; rec.iconUrl = meta.iconUrl;
						});
					}).catch(function () {});
				});
				return Promise.all(jobs).then(function () { return mods; });
			});
		}).then(function (mods) {
			modsState = { mods: mods, loaded: true };
			return modsState;
		});
	}
	function deleteModKeys(name) {
		var re = modKeyRe(name);
		return listFiles().then(function (list) {
			var keys = [];
			for (var i = 0; i < list.length; i++) { if (re.test(list[i].key)) { keys.push(list[i].key); } }
			return deleteKeys(keys);
		});
	}
	function installModBytes(filename, bytes) {
		var name = sanitizeModName(filename);
		return deleteModKeys(name).then(function () {
			return putFileBytes("/config/mods/" + name, bytes);
		}).then(function () {
			markJavaMods();
			modsState.loaded = false;
			return name;
		});
	}
	function removeMod(name) {
		return deleteModKeys(name).then(function () { modsState.loaded = false; return loadMods(true); });
	}
	function setModEnabled(name, enabled) {
		return Promise.all([
			getFileBytes("/config/mods/state.txt").catch(function () { return null; }),
			getFileBytes("\u0001/config/mods/state.txt").catch(function () { return null; })
		]).then(function (res) {
			var key = "/config/mods/state.txt";
			var bytes = res[0] || res[1];
			if (!res[0] && res[1]) { key = "\u0001/config/mods/state.txt"; }
			var disabled = parseStateDisabled(bytes ? utf8Decode(bytes) : "");
			if (enabled) { delete disabled[name]; } else { disabled[name] = true; }
			var text = serializeState(disabled);
			return putFileBytes(key, utf8Encode(text)).then(function () {
				modsState.loaded = false;
				return loadMods(true);
			});
		});
	}
	function isJarFile(file) { return /\.(jar|zip)$/i.test(file.name || ""); }
	function addModsFromFiles(files) {
		var arr = [], p = Promise.resolve();
		for (var i = 0; i < files.length; i++) { if (isJarFile(files[i])) { arr.push(files[i]); } }
		if (!arr.length) { toast("Choose a Fabric .jar mod file."); return Promise.resolve(0); }
		arr.forEach(function (file) {
			p = p.then(function () {
				return file.arrayBuffer().then(function (buf) {
					return installModBytes(file.name, new Uint8Array(buf));
				});
			});
		});
		return p.then(function () {
			toast("Added " + arr.length + (arr.length === 1 ? " mod. Relaunch the game to load it." : " mods. Relaunch the game to load them."));
			return arr.length;
		}).catch(function (e) { toast("Could not add mod: " + (e && e.message ? e.message : e)); return 0; });
	}

	/* ---------- launch / game iframe ---------- */
	var settings = loadSettings();
	var gameStage = null, gameFrame = null, gameBar = null, gameActive = false;
	var page = "instance";
	var pageHost = null, navButtons = {};

	function buildGameStage() {
		if (gameStage) { return; }
		gameStage = h("div", { id: "ax-game-stage", hidden: true });
		gameBar = h("div", { id: "ax-game-bar", hidden: true }, [
			h("button", { type: "button", title: "Refresh: back to the launcher, then relaunch the game", onclick: function () { refreshGame(); } }, [iconEl("refresh"), "Refresh"]),
			h("button", { type: "button", title: "Close the game and return to the launcher", onclick: function () { exitToLauncher(); } }, [iconEl("back"), "Launcher"])
		]);
		doc.body.appendChild(gameStage);
		doc.body.appendChild(gameBar);
	}
	function playerUrl() {
		var q = [];
		if (settings.scale) { q.push("scale=" + encodeURIComponent(settings.scale)); }
		if (settings.renderScale) { q.push("renderscale=" + encodeURIComponent(settings.renderScale)); }
		if (settings.forceWebgl) { q.push("webgl=1"); }
		if (settings.noShaderWarm) { q.push("noshaderwarm=1"); }
		if (settings.nomods) { q.push("nomods=1"); }
		if (settings.touch) { q.push("touch=1"); }
		q.push("game=1");
		return q.join("&");
	}
	function stopGame() {
		gameActive = false;
		if (gameFrame) {
			try { gameFrame.src = "about:blank"; } catch (e) {}
			if (gameFrame.parentNode) { gameFrame.parentNode.removeChild(gameFrame); }
			gameFrame = null;
		}
		if (gameStage) { gameStage.hidden = true; }
		if (gameBar) { gameBar.hidden = true; }
	}
	function launchGame() {
		buildGameStage();
		hideLauncherRoot();
		if (gameFrame) {
			try { gameFrame.src = "about:blank"; } catch (e) {}
			if (gameFrame.parentNode) { gameFrame.parentNode.removeChild(gameFrame); }
			gameFrame = null;
		}
		gameFrame = h("iframe", {
			id: "ax-game-frame",
			title: "Axolotl Client",
			allow: "fullscreen; autoplay; clipboard-read; clipboard-write; gamepad; pointer-lock",
			allowfullscreen: true
		});
		gameStage.appendChild(gameFrame);
		gameStage.hidden = false;
		gameBar.hidden = false;
		gameActive = true;
		var base = location.pathname || "/";
		gameFrame.src = base + "?" + playerUrl() + "&_=" + Date.now();
		try {
			window.localStorage.setItem(LS_LAUNCHES, String(getLaunches() + 1));
			window.localStorage.setItem(LS_LAST, String(Date.now()));
		} catch (e) {}
		gameFrame.addEventListener("load", function () {
			try { gameFrame.contentWindow.addEventListener("keydown", onGameKey, true); } catch (e) {}
			try { gameFrame.contentWindow.focus(); } catch (e) {}
		});
		refreshInstanceSoon();
	}
	function onGameKey(e) {
		if (!gameActive || !e) { return; }
		if (e.key === "F5" || ((e.ctrlKey || e.metaKey) && (e.key === "r" || e.key === "R"))) {
			e.preventDefault();
			refreshGame();
		}
	}
	// Refresh without a real page reload: drop the game iframe, show the launcher, relaunch the game.
	function refreshGame() {
		stopGame();
		showLauncherRoot();
		setTimeout(function () { launchGame(); }, 220);
	}
	function exitToLauncher() {
		stopGame();
		showLauncherRoot();
		refreshInstanceSoon();
	}
	function hideLauncherRoot() { if (root) { root.hidden = true; } }
	function showLauncherRoot() {
		if (root) { root.hidden = false; }
		renderPage(page);
	}
	window.AxolotlLauncher = {
		launch: launchGame,
		refresh: refreshGame,
		exitToLauncher: exitToLauncher,
		showLauncher: exitToLauncher,
		settings: function () { return settings; }
	};
	window.addEventListener("message", function (e) {
		var d = e && e.data;
		if (!d || typeof d !== "object") { return; }
		if (d.type === "axolotl:refresh") { refreshGame(); }
		else if (d.type === "axolotl:launcher") { exitToLauncher(); }
	});
	window.addEventListener("keydown", onGameKey, true);

	/* ---------- shell ---------- */
	var NAV_ITEMS = [
		{ id: "instance", icon: "cube", tip: "Instance" },
		{ id: "mods", icon: "mods", tip: "Mods" },
		{ id: "axolothrinth", icon: "globe", tip: "Axolothrinth" },
		{ id: "files", icon: "folder", tip: "File manager" },
		{ id: "resources", icon: "image", tip: "Resource packs" },
		{ id: "saves", icon: "map", tip: "Saves" },
		{ id: "multiplayer", icon: "users", tip: "Multiplayer" },
		{ id: "shaders", icon: "layers", tip: "Shader pack" },
		{ id: "settings", icon: "gear", tip: "Settings", bottom: true }
	];
	function buildShell() {
		clear(root);
		var side = h("aside", { class: "ax-side" });
		var logo = h("div", { class: "ax-side-logo", title: "Axolotl Client" }, ["A"]);
		side.appendChild(logo);
		var topIds = ["instance", "mods", "axolothrinth", "files", "resources", "saves", "multiplayer", "shaders"];
		var bottomIds = ["settings"];
		function navBtn(id) {
			var item = null;
			for (var i = 0; i < NAV_ITEMS.length; i++) { if (NAV_ITEMS[i].id === id) { item = NAV_ITEMS[i]; } }
			var b = h("button", { type: "button", class: "ax-nav", "data-tip": item.tip, "aria-label": item.tip, onclick: function () { go(id); } }, [iconEl(item.icon)]);
			navButtons[id] = b;
			return b;
		}
		for (var i = 0; i < topIds.length; i++) { side.appendChild(navBtn(topIds[i])); }
		side.appendChild(h("div", { class: "ax-side-spacer" }));
		for (var j = 0; j < bottomIds.length; j++) { side.appendChild(navBtn(bottomIds[j])); }
		pageHost = h("main", { class: "ax-main" });
		root.appendChild(side);
		root.appendChild(pageHost);
	}
	function go(id) {
		page = id;
		renderPage(id);
	}
	function renderPage(id) {
		if (!pageHost) { return; }
		for (var k in navButtons) { if (Object.prototype.hasOwnProperty.call(navButtons, k)) { navButtons[k].classList.toggle("ax-active", k === id); } }
		clear(pageHost);
		var pageEl = h("div", { class: "ax-page" });
		pageHost.appendChild(pageEl);
		pageHost.scrollTop = 0;
		try {
			if (id === "instance") { renderInstance(pageEl); }
			else if (id === "mods") { renderMods(pageEl); }
			else if (id === "axolothrinth") { renderAxolothrinth(pageEl); }
			else if (id === "files") { renderFiles(pageEl); }
			else if (id === "settings") { renderSettings(pageEl); }
			else if (id === "resources") { renderSimple(pageEl, "Resource Packs", "Resource packs", "Resource packs are added from the in-game options or copied to /config/resourcepacks with the file manager.", "image"); }
			else if (id === "saves") { renderSimple(pageEl, "Saves", "Saves", "Worlds are saved in this browser. Start the game to create or open a world.", "map"); }
			else if (id === "multiplayer") { renderSimple(pageEl, "Multiplayer", "Multiplayer", "Join Java servers with your Minecraft account through the in-game multiplayer screen.", "users"); }
			else if (id === "shaders") { renderSimple(pageEl, "Shader Pack", "Shader pack", "Shaders aren't available in the browser build yet.", "layers"); }
			else { renderInstance(pageEl); }
		} catch (err) {
			pageEl.appendChild(h("div", { class: "ax-empty", text: "Could not show this page: " + (err && err.message ? err.message : err) }));
		}
	}

	/* ---------- instance page ---------- */
	function statChip(icon, label, value) {
		return h("div", { class: "ax-stat" }, [
			h("span", { class: "ax-stat-ico" }, [iconEl(icon)]),
			h("span", null, [h("small", { text: label }), h("b", { text: value })])
		]);
	}
	var instanceRefs = null;
	function renderInstance(el) {
		instanceRefs = {};
		el.appendChild(h("div", { class: "ax-head-row" }, [
			h("div", null, [
				h("div", { class: "ax-title-wrap" }, [
					h("h1", { text: INSTANCE_NAME }),
					h("span", { class: "ax-vers" }, [iconEl("box"), "Versions ", h("strong", { text: MC_VERSION + "-fabric-" + FABRIC_VERSION })])
				]),
				h("div", { class: "ax-stats", id: "ax-instance-stats" }, [
					statChip("cube", "Minecraft", MC_VERSION),
					statChip("mods", "Fabric", FABRIC_VERSION),
					statChip("bolt", "Launches", String(getLaunches())),
					statChip("clock", "Last Played", timeAgo(getLastPlayed()))
				])
			]),
			h("div", { class: "ax-launch-wrap" }, [
				h("button", { type: "button", class: "ax-launch", title: "Launch Minecraft with this instance", onclick: function () { launchGame(); } }, [iconEl("play"), "LAUNCH"]),
				h("button", { type: "button", class: "ax-launch-ghost", title: "Relaunch from the launcher", onclick: function () { refreshGame(); } }, [iconEl("refresh")])
			])
		]));

		var modsCard = h("div", { class: "ax-card ax-clickable", onclick: function () { go("mods"); } }, [
			h("div", { class: "ax-card-head" }, [iconEl("mods"), h("h3", { text: "Mods" })]),
			h("p", { id: "ax-mods-count", text: "Loading mods..." }),
			h("div", { class: "ax-dots", id: "ax-mod-dots" }),
			h("button", { type: "button", class: "ax-link", onclick: function (e) { e.stopPropagation(); go("mods"); }, text: "MANAGE MODS" })
		]);
		var resourcesCard = h("div", { class: "ax-card ax-clickable", onclick: function () { go("resources"); } }, [
			h("div", { class: "ax-card-head" }, [iconEl("image"), h("h3", { text: "Resource Packs" })]),
