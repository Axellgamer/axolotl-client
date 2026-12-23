						])
					]),
					h("div", { class: "ax-result-desc", text: String(p.description || "") }),
					tags
				]),
				h("div", { class: "ax-result-side" }, [installBtn])
			]));
		});
	}
	function drawAxoPager(pager) {
		clear(pager);
		var pages = Math.max(1, Math.ceil(axoState.total / 20));
		var cur = axoState.pageIndex + 1;
		pager.hidden = pages <= 1;
		if (pages <= 1) { return; }
		var prev = h("button", { type: "button", class: "ax-btn", text: "Previous" });
		prev.disabled = cur <= 1;
		prev.addEventListener("click", function () { if (axoState.pageIndex > 0) { axoState.pageIndex--; axoRun(currentAxoPage()); } });
		var next = h("button", { type: "button", class: "ax-btn", text: "Next" });
		next.disabled = cur >= pages;
		next.addEventListener("click", function () { if (axoState.pageIndex + 1 < pages) { axoState.pageIndex++; axoRun(currentAxoPage()); } });
		pager.appendChild(prev);
		pager.appendChild(h("span", { text: "Page " + cur + " of " + pages + " (" + axoState.total + " mods)" }));
		pager.appendChild(next);
	}
	function currentAxoPage() { return pageHost ? pageHost.querySelector(".ax-page") : null; }
	function pickModrinthVersion(versions) {
		if (!versions || !versions.length) { return null; }
		var exact = null, release = null, any = null;
		for (var i = 0; i < versions.length; i++) {
			var v = versions[i];
			if (!v || !v.files || !v.files.length) { continue; }
			if (any === null) { any = v; }
			var gv = v.game_versions || [];
			if (gv.indexOf(MC_VERSION) >= 0) {
				if (exact === null || (exact.version_type !== "release" && v.version_type === "release")) { exact = v; }
			}
			if (v.version_type === "release" && release === null) { release = v; }
		}
		return exact || release || any;
	}
	function modrinthFile(version) {
		if (!version || !version.files || !version.files.length) { return null; }
		for (var i = 0; i < version.files.length; i++) { if (version.files[i].primary) { return version.files[i]; } }
		return version.files[0];
	}
	function installFromModrinth(project) {
		var id = project.project_id || project.id || project.slug;
		var vUrl = "https://api.modrinth.com/v2/project/" + encodeURIComponent(id) + "/version?loaders=" + encodeURIComponent('["fabric"]');
		return fetch(vUrl, { headers: { Accept: "application/json" } }).then(function (r) {
			if (!r.ok) { throw new Error("Modrinth versions HTTP " + r.status); }
			return r.json();
		}).then(function (versions) {
			var v = pickModrinthVersion(versions);
			if (!v) { throw new Error("No Fabric file for this project"); }
			var file = modrinthFile(v);
			if (!file || !file.url) { throw new Error("No downloadable file"); }
			return fetch(file.url, { headers: { Accept: "application/java-archive" } }).then(function (r) {
				if (!r.ok) { throw new Error("Download HTTP " + r.status); }
				return r.arrayBuffer();
			}).then(function (buf) {
				return installModBytes(file.filename || ((project.slug || id) + ".jar"), new Uint8Array(buf));
			});
		});
	}

	/* ---------- file manager ---------- */
	var filesState = { filter: "", editing: null, text: "" };
	function isTextPath(path) {
		return /\.(json|json5|txt|toml|cfg|conf|properties|mcmeta|yml|yaml|ini|log|md|js|mjs|csv)$/i.test(path);
	}
	function renderFiles(el) {
		el.appendChild(h("div", { class: "ax-page-head" }, [
			h("div", null, [
				h("h1", { text: "File Manager" }),
				h("p", { text: "Edit mod configs, add mods and manage files kept in this browser (/config). Relaunch the game to apply changes." })
			])
		]));
		var upInput = h("input", { type: "file", style: "display:none", multiple: true });
		var pathInput = h("input", { type: "text", value: "/config/", placeholder: "/config/", "aria-label": "Upload folder", style: "width:190px" });
		upInput.addEventListener("change", function () {
			var files = upInput.files, base = pathInput.value || "/config/";
			if (base.charAt(0) !== "/") { base = "/" + base; }
			if (base.charAt(base.length - 1) !== "/") { base += "/"; }
			var p = Promise.resolve(), n = 0;
			for (var i = 0; i < files.length; i++) {
				(function (file) {
					p = p.then(function () {
						return file.arrayBuffer().then(function (buf) {
							var dest = (/\.(jar|zip)$/i.test(file.name) && /\/config\/?$/.test(base)) ? "/config/mods/" + sanitizeModName(file.name) : base + file.name;
							return putFileBytes(dest, new Uint8Array(buf)).then(function () {
								n++;
								if (dest.indexOf("/config/mods/") === 0) { markJavaMods(); }
							});
						});
					});
				})(files[i]);
			}
			p.then(function () {
				toast("Uploaded " + n + " file" + (n === 1 ? "" : "s") + ". Relaunch the game to apply.");
				filesState.editing = null;
				renderPage("files");
			}).catch(function (e) { toast("Upload failed: " + (e && e.message ? e.message : e)); });
			upInput.value = "";
		});
		var filterInput = h("input", { type: "search", placeholder: "Filter files...", value: filesState.filter, "aria-label": "Filter files" });
		filterInput.addEventListener("input", function () { filesState.filter = filterInput.value; drawFilesTable(el); });
		el.appendChild(h("div", { class: "ax-browse-top", style: "margin-top:6px" }, [
			h("div", { class: "ax-browse-search" }, [iconEl("search"), filterInput]),
			pathInput,
			h("button", { type: "button", class: "ax-btn ax-primary", onclick: function () { upInput.click(); } }, [iconEl("upload"), "Upload"]),
			upInput
		]));
		el.appendChild(h("div", { id: "ax-files-table-wrap" }, [h("div", { class: "ax-empty", text: "Loading files..." })]));
		el.appendChild(h("div", { id: "ax-files-editor" }));
		drawFilesTable(el);
	}
	function drawFilesTable(el) {
		var wrap = el.querySelector("#ax-files-table-wrap");
		if (!wrap) { return; }
		listFiles().then(function (list) {
			if (!doc.body.contains(wrap)) { return; }
			clear(wrap);
			var f = (filesState.filter || "").toLowerCase();
			var shown = [];
			for (var i = 0; i < list.length; i++) {
				var k = list[i].key.replace(/^\u0001/, "");
				if (/\u0001\d+$/.test(k)) { continue; }
				if (!/^\/config\//.test(k) && !/^\/saves\/|^\/resourcepacks\/|^\/shaderpacks\//.test(k)) { continue; }
				if (f && k.toLowerCase().indexOf(f) < 0) { continue; }
				shown.push({ key: k, rawKey: list[i].key, size: list[i].size });
			}
			shown.sort(function (a, b) { return a.key < b.key ? -1 : 1; });
			if (!shown.length) {
				wrap.appendChild(h("div", { class: "ax-empty", text: "No files found under /config. Mods you add are stored in /config/mods." }));
				return;
			}
			var table = h("table", { class: "ax-file-table" }, [
				h("thead", null, [h("tr", null, [h("th", { text: "Path" }), h("th", { text: "Size" }), h("th", { text: "Actions" })])])
			]);
			var tbody = h("tbody");
			shown.forEach(function (item) {
				var actions = h("td", null, [h("div", { class: "ax-row-actions" })]);
				if (isTextPath(item.key) && item.size < 2097152) {
					var edit = h("button", { type: "button", class: "ax-btn", title: "Edit " + item.key, onclick: function () { openFileEditor(el, item); } }, [iconEl("file"), "Edit"]);
					actions.firstChild.appendChild(edit);
				}
				var del = h("button", { type: "button", class: "ax-btn ax-danger", title: "Delete " + item.key, onclick: function () {
					deleteKey(item.rawKey).then(function () {
						if (filesState.editing === item.key) { filesState.editing = null; }
						toast("Deleted " + item.key);
						modsState.loaded = false;
						drawFilesTable(el);
						var ed = el.querySelector("#ax-files-editor");
						if (ed) { clear(ed); }
					}).catch(function (e) { toast("Delete failed: " + (e && e.message ? e.message : e)); });
				} }, [iconEl("trash")]);
				actions.firstChild.appendChild(del);
				tbody.appendChild(h("tr", null, [
					h("td", { class: "ax-path", text: item.key }),
					h("td", { text: formatBytes(item.size) }),
					actions
				]));
			});
			table.appendChild(tbody);
			wrap.appendChild(table);
		}).catch(function (e) {
			clear(wrap);
			wrap.appendChild(h("div", { class: "ax-empty", text: "Could not list files: " + (e && e.message ? e.message : e) }));
		});
	}
	function openFileEditor(el, item) {
		var host = el.querySelector("#ax-files-editor");
		if (!host) { return; }
		clear(host);
		host.appendChild(h("div", { class: "ax-note", text: "Loading " + item.key + "..." }));
		getFileBytes(item.rawKey).then(function (bytes) {
			var text = bytes ? utf8Decode(bytes) : "";
			clear(host);
			var area = h("textarea", { spellcheck: "false", "aria-label": "File content" });
			area.value = text;
			var save = h("button", { type: "button", class: "ax-btn ax-primary", onclick: function () {
				var encoded = utf8Encode(area.value);
				putFileBytes(item.rawKey, encoded).then(function () {
					toast("Saved " + item.key + ". Relaunch the game to apply.");
					modsState.loaded = false;
					drawFilesTable(el);
				}).catch(function (e) { toast("Save failed: " + (e && e.message ? e.message : e)); });
			} }, ["Save"]);
			var close = h("button", { type: "button", class: "ax-btn", onclick: function () { clear(host); } }, ["Close"]);
			var del = h("button", { type: "button", class: "ax-btn ax-danger", onclick: function () {
				deleteKey(item.rawKey).then(function () { clear(host); toast("Deleted " + item.key); modsState.loaded = false; drawFilesTable(el); });
			} }, [iconEl("trash"), "Delete"]);
			host.appendChild(h("div", { class: "ax-editor" }, [
				h("div", { class: "ax-editor-head" }, [
					h("strong", { text: item.key }),
					h("div", { class: "ax-row-actions" }, [save, close, del])
				]),
				area
			]));
			try { area.focus(); } catch (e) {}
		}).catch(function (e) {
			clear(host);
			host.appendChild(h("div", { class: "ax-empty", text: "Could not open file: " + (e && e.message ? e.message : e) }));
		});
	}

	/* ---------- settings ---------- */
	function renderSettings(el) {
		var cur = loadSettings();
		el.appendChild(h("div", { class: "ax-page-head" }, [
			h("div", null, [
				h("h1", { text: "Settings" }),
				h("p", { text: "Launcher and game options for this browser. They apply the next time the game launches." })
			])
		]));
		var scaleSel = h("select", { "aria-label": "Render scale" }, [
			h("option", { value: "", text: "Auto (recommended)" }),
			h("option", { value: "0.5", text: "0.5x" }),
			h("option", { value: "0.75", text: "0.75x" }),
			h("option", { value: "1", text: "1x" }),
			h("option", { value: "1.5", text: "1.5x" }),
			h("option", { value: "2", text: "2x" })
		]);
		scaleSel.value = cur.scale || "";
		var rsSel = h("select", { "aria-label": "3D render scale" }, [
			h("option", { value: "", text: "Auto" }),
			h("option", { value: "1", text: "100%" }),
			h("option", { value: "0.75", text: "75%" }),
			h("option", { value: "0.5", text: "50%" })
		]);
		rsSel.value = cur.renderScale || "";
		var gfxSel = h("select", { "aria-label": "Graphics API" }, [
			h("option", { value: "auto", text: "Auto (WebGPU when available, else WebGL2)" }),
			h("option", { value: "webgl2", text: "WebGL2" })
		]);
		gfxSel.value = cur.forceWebgl ? "webgl2" : "auto";
		function checkField(id, title, desc, checked) {
			var input = h("input", { type: "checkbox", id: id });
			input.checked = !!checked;
			return { input: input, el: h("div", { class: "ax-field ax-check" }, [
				h("div", null, [h("label", { for: id, text: title }), h("small", { text: desc })]),
				h("label", { class: "ax-switch" }, [input, h("span")])
			]) };
		}
		var cNoWarm = checkField("ax-set-nowarm", "Skip shader warm-up", "Start a little faster; shaders compile on first use.", cur.noShaderWarm);
		var cNoMods = checkField("ax-set-nomods", "Start without mods", "Load the vanilla game only. Mods stay installed.", cur.nomods);
		var cTouch = checkField("ax-set-touch", "Touch controls", "Show on-screen controls on touch devices.", cur.touch);
		el.appendChild(h("div", { class: "ax-form" }, [
			h("div", { class: "ax-field" }, [
				h("label", { for: "ax-set-scale", text: "Viewport render scale" }),
				scaleSel,
				h("small", { text: "Lower values render fewer pixels and run faster. Auto picks a scale for this device." })
			]),
			h("div", { class: "ax-field" }, [
				h("label", { for: "ax-set-rs", text: "3D scene scale" }),
				rsSel,
				h("small", { text: "Draws the 3D world at a fraction of the canvas size. The interface stays sharp." })
			]),
			h("div", { class: "ax-field" }, [
				h("label", { for: "ax-set-gfx", text: "Graphics API" }),
				gfxSel,
				h("small", { text: "WebGL2 is the safest choice. Auto tries WebGPU first." })
			]),
			cNoWarm.el,
			cNoMods.el,
			cTouch.el
		]));
		var saveBtn = h("button", { type: "button", class: "ax-btn ax-primary", onclick: function () {
			saveSettings({
				scale: scaleSel.value,
				renderScale: rsSel.value,
				forceWebgl: gfxSel.value === "webgl2",
				noShaderWarm: cNoWarm.input.checked,
				nomods: cNoMods.input.checked,
				touch: cTouch.input.checked
			});
			toast("Settings saved. They apply the next time the game launches.");
		} }, ["Save settings"]);
		var resetBtn = h("button", { type: "button", class: "ax-btn", onclick: function () {
			saveSettings(defaultSettings());
			toast("Settings reset to defaults.");
			renderPage("settings");
		} }, ["Reset to defaults"]);
		var launchBtn = h("button", { type: "button", class: "ax-btn", onclick: function () {
			saveSettings({
				scale: scaleSel.value, renderScale: rsSel.value, forceWebgl: gfxSel.value === "webgl2",
				noShaderWarm: cNoWarm.input.checked, nomods: cNoMods.input.checked, touch: cTouch.input.checked
			});
			launchGame();
		} }, [iconEl("play"), "Save and launch"]);
		el.appendChild(h("div", { class: "ax-actions" }, [saveBtn, launchBtn, resetBtn]));
		el.appendChild(h("p", { class: "ax-note", style: "margin-top:16px", text: "Launcher version: Axolotl Client " + MC_VERSION + " · Fabric " + FABRIC_VERSION + ". Launches counted in this browser: " + getLaunches() + "." }));
	}

	/* ---------- simple pages ---------- */
	function renderSimple(el, title, itemTitle, description, icon) {
		el.appendChild(h("div", { class: "ax-page-head" }, [
			h("div", null, [h("h1", { text: title }), h("p", { text: description })])
		]));
		el.appendChild(h("div", { class: "ax-grid", style: "grid-template-columns: repeat(2, minmax(0, 1fr))" }, [
			h("div", { class: "ax-card" }, [
				h("div", { class: "ax-card-head" }, [iconEl(icon), h("h3", { text: itemTitle })]),
				h("p", { text: description }),
				h("button", { type: "button", class: "ax-link", onclick: function () { launchGame(); }, text: "LAUNCH GAME" })
			]),
			h("div", { class: "ax-card" }, [
				h("div", { class: "ax-card-head" }, [iconEl("folder"), h("h3", { text: "Files" })]),
				h("p", { text: "Browse and edit files under /config with the file manager." }),
				h("button", { type: "button", class: "ax-link", onclick: function () { go("files"); }, text: "OPEN FILE MANAGER" })
			])
		]));
	}

	/* ---------- start ---------- */
	buildShell();
	buildGameStage();
	renderPage("instance");
})();
