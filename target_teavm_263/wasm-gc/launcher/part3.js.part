			h("p", { text: "0 resource packs added in game" }),
			h("button", { type: "button", class: "ax-link", onclick: function (e) { e.stopPropagation(); go("resources"); }, text: "MANAGE RESOURCE PACKS" })
		]);
		var savesCard = h("div", { class: "ax-card ax-clickable", onclick: function () { go("saves"); } }, [
			h("div", { class: "ax-card-head" }, [iconEl("map"), h("h3", { text: "Saves" })]),
			h("p", { text: "Worlds are kept in this browser." }),
			h("button", { type: "button", class: "ax-link", onclick: function (e) { e.stopPropagation(); go("saves"); }, text: "MANAGE SAVES" })
		]);
		var multiCard = h("div", { class: "ax-card ax-clickable", onclick: function () { go("multiplayer"); } }, [
			h("div", { class: "ax-card-head" }, [iconEl("users"), h("h3", { text: "Multiplayer" })]),
			h("p", { text: "Join Java servers with your Minecraft account through Wisp. 0 saved servers." }),
			h("button", { type: "button", class: "ax-link", onclick: function (e) { e.stopPropagation(); go("multiplayer"); }, text: "PLAY MULTIPLAYER" })
		]);
		var shaderCard = h("div", { class: "ax-card ax-clickable", onclick: function () { go("shaders"); } }, [
			h("div", { class: "ax-card-head" }, [iconEl("layers"), h("h3", { text: "Shader Pack" })]),
			h("p", { text: "Shaders aren't available in the browser build yet." })
		]);
		var shotCard = h("div", { class: "ax-card ax-clickable", onclick: function () { go("axolothrinth"); } }, [
			h("div", { class: "ax-card-head" }, [iconEl("globe"), h("h3", { text: "Axolothrinth" })]),
			h("div", { class: "ax-shot" }, [
				h("img", { src: "boot-bg.png", alt: "" }),
				h("div", { class: "ax-shot-cap" }, [h("b", { text: "Download mods" }), h("span", { text: "Browse Modrinth and install in one click" })])
			]),
			h("button", { type: "button", class: "ax-link", onclick: function (e) { e.stopPropagation(); go("axolothrinth"); }, text: "OPEN AXOLOTHRINTH" })
		]);
		el.appendChild(h("div", { class: "ax-grid" }, [modsCard, resourcesCard, savesCard, multiCard, shaderCard, shotCard]));

		el.appendChild(h("div", { class: "ax-section" }, [
			h("div", { class: "ax-section-label", text: "Current Version" }),
			h("div", { class: "ax-release" }, [
				h("div", { class: "ax-release-art" }, [h("img", { src: "boot-bg.png", alt: "" })]),
				h("div", { class: "ax-release-body" }, [
					h("h3", { text: "Minecraft: Java Edition " + MC_VERSION + " — Wilderness Bound" }),
					h("div", { class: "ax-rel-tag", text: "Release · 2026-09-15" }),
					h("p", { text: "The third game drop of 2026: the Dappled Forest biome with poplar trees and their red, orange and yellow leaves, the poplar wood set, shelf mushrooms, red shrubs, wool stairs and slabs, straw beds, cushions, and abandoned camps to find in the wild." })
				])
			])
		]));

		refreshInstanceSoon();
	}
	function refreshInstanceSoon() {
		loadMods(false).then(function (st) {
			if (page === "instance" && instanceRefs) {
				var count = document.getElementById("ax-mods-count");
				var dots = document.getElementById("ax-mod-dots");
				var enabled = 0, i;
				for (i = 0; i < st.mods.length; i++) { if (st.mods[i].enabled) { enabled++; } }
				if (count) { count.textContent = enabled + (enabled === 1 ? " mod enabled" : " mods enabled") + (st.mods.length !== enabled ? " (" + st.mods.length + " installed)" : ""); }
				if (dots) {
					clear(dots);
					for (i = 0; i < st.mods.length && i < 7; i++) {
						var m = st.mods[i];
						var dot = h("span", { class: "ax-dot", title: m.name + (m.version ? " " + m.version : "") });
						if (m.iconUrl) { dot.appendChild(h("img", { src: m.iconUrl, alt: "" })); }
						else { dot.textContent = (m.name || m.file).slice(0, 2).toUpperCase(); }
						dots.appendChild(dot);
					}
				}
			}
		}).catch(function () {});
	}

	/* ---------- mods page ---------- */
	function renderMods(el) {
		var fileInput = h("input", { type: "file", accept: ".jar,.zip,application/java-archive", multiple: true, style: "display:none" });
		fileInput.addEventListener("change", function () {
			addModsFromFiles(fileInput.files).then(function () { fileInput.value = ""; renderPage("mods"); });
		});
		el.appendChild(h("div", { class: "ax-page-head" }, [
			h("div", null, [h("h1", { text: "Mods" }), h("p", { text: "Fabric " + MC_VERSION + " mods installed in this browser. Switch a mod off or on, then relaunch the game." })]),
			h("div", { class: "ax-row-actions" }, [
				h("button", { type: "button", class: "ax-btn", onclick: function () { go("axolothrinth"); } }, [iconEl("globe"), "Axolothrinth"]),
				h("button", { type: "button", class: "ax-btn ax-primary", onclick: function () { fileInput.click(); } }, [iconEl("upload"), "Add Mod"]),
				fileInput
			])
		]));
		var list = h("div", { class: "ax-list" }, [h("div", { class: "ax-empty", text: "Loading mods..." })]);
		el.appendChild(list);
		el.appendChild(h("p", { class: "ax-note", style: "margin-top:12px", text: "You can also drag a Fabric .jar onto this page." }));

		function dropHandler(e) {
			if (e && e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length) {
				e.preventDefault();
				addModsFromFiles(e.dataTransfer.files).then(function () { renderPage("mods"); });
			}
		}
		el.addEventListener("dragover", function (e) { if (e.dataTransfer) { e.preventDefault(); } });
		el.addEventListener("drop", dropHandler);

		loadMods(true).then(function (st) {
			if (page !== "mods") { return; }
			clear(list);
			if (!st.mods.length) {
				list.appendChild(h("div", { class: "ax-empty" }, ["No mods installed yet. Add a .jar with Add Mod, or install one from Axolothrinth."]));
				return;
			}
			st.mods.forEach(function (m) {
				var ico = h("div", { class: "ax-icon-box" });
				if (m.iconUrl) { ico.appendChild(h("img", { src: m.iconUrl, alt: "" })); } else { ico.appendChild(iconEl("mods")); }
				var subParts = [];
				if (m.version) { subParts.push("v" + m.version); }
				if (m.authors) { subParts.push(m.authors); }
				subParts.push(m.file);
				subParts.push(formatBytes(m.size));
				var toggle = h("input", { type: "checkbox" });
				toggle.checked = !!m.enabled;
				toggle.addEventListener("change", function () {
					setModEnabled(m.file, toggle.checked).then(function () {
						toast(m.name + (toggle.checked ? " enabled" : " disabled") + ". Relaunch the game to apply.");
					}).catch(function (e) { toast("Could not change mod state: " + (e && e.message ? e.message : e)); });
				});
				var remove = h("button", { type: "button", class: "ax-btn ax-danger", title: "Remove " + m.file, onclick: function () {
					removeMod(m.file).then(function () { toast("Removed " + m.file); renderPage("mods"); refreshInstanceSoon(); });
				} }, [iconEl("trash")]);
				list.appendChild(h("div", { class: "ax-row" }, [
					ico,
					h("div", { class: "ax-row-main" }, [
						h("div", { class: "ax-row-title", text: m.name + (m.enabled ? "" : "  (disabled)") }),
						h("div", { class: "ax-row-sub", text: subParts.join(" · ") }),
						m.description ? h("div", { class: "ax-row-sub", title: m.description, text: m.description.length > 120 ? m.description.slice(0, 117) + "..." : m.description }) : null
					]),
					h("div", { class: "ax-row-actions" }, [
						h("label", { class: "ax-switch", title: "Enable or disable this mod" }, [toggle, h("span")]),
						remove
					])
				]));
			});
		}).catch(function (e) {
			clear(list);
			list.appendChild(h("div", { class: "ax-empty", text: "Could not read the mod store: " + (e && e.message ? e.message : e) }));
		});
	}

	/* ---------- Axolothrinth (Modrinth browser) ---------- */
	var IMPOSSIBLE = { sodium: 1, iris: 1, optifabric: 1, optifine: 1, nvidium: 1, voxy: 1, canvas: 1, embeddium: 1, rubidium: 1, vulkanmod: 1, physicmod: 1, physicsmod: 1, axiom: 1, mcef: 1, webdisplays: 1 };
	var axoState = { query: "", sort: "relevance", pageIndex: 0, loading: false, results: null, error: "", total: 0, installing: {} };
	function renderAxolothrinth(el) {
		el.appendChild(h("div", { class: "ax-page-head" }, [
			h("div", null, [
				h("div", { class: "ax-title-wrap" }, [
					h("h1", { text: "Axolothrinth" }),
					h("span", { class: "ax-vers" }, [h("span", { class: "ax-pill", style: "color:#1bd96a;border-color:#1f5a3a", text: "Modrinth" }), "Mods for Minecraft " + MC_VERSION + " · Fabric"])
				]),
				h("p", { text: "Search Modrinth and install mods straight into this instance." })
			])
		]));
		var searchInput = h("input", { type: "search", placeholder: "Search mods...", value: axoState.query, "aria-label": "Search mods" });
		var timer = null;
		searchInput.addEventListener("input", function () {
			if (timer) { clearTimeout(timer); }
			timer = setTimeout(function () { axoState.query = searchInput.value; axoState.pageIndex = 0; axoRun(el); }, 420);
		});
		searchInput.addEventListener("keydown", function (e) { if (e && e.key === "Enter") { if (timer) { clearTimeout(timer); } axoState.query = searchInput.value; axoState.pageIndex = 0; axoRun(el); } });
		var sortSel = h("select", { "aria-label": "Sort by" }, [
			h("option", { value: "relevance", text: "Sort by: Relevance" }),
			h("option", { value: "downloads", text: "Sort by: Downloads" }),
			h("option", { value: "follows", text: "Sort by: Follows" }),
			h("option", { value: "newest", text: "Sort by: Newest" }),
			h("option", { value: "updated", text: "Sort by: Updated" })
		]);
		sortSel.value = axoState.sort;
		sortSel.addEventListener("change", function () { axoState.sort = sortSel.value; axoState.pageIndex = 0; axoRun(el); });
		el.appendChild(h("div", { class: "ax-browse-top" }, [
			h("div", { class: "ax-browse-search" }, [iconEl("search"), searchInput]),
			sortSel
		]));
		var status = h("div", { class: "ax-note", id: "ax-axo-status" });
		el.appendChild(status);
		var resultsHost = h("div", { id: "ax-axo-results", style: "margin-top:12px" });
		el.appendChild(resultsHost);
		var pager = h("div", { class: "ax-pager", id: "ax-axo-pager" });
		el.appendChild(pager);
		axoRun(el);
	}
	function axoFacets() {
		return [["project_type:mod"], ["categories:fabric"]];
	}
	function axoFetchSearch() {
		var offset = axoState.pageIndex * 20;
		var url = "https://api.modrinth.com/v2/search?query=" + encodeURIComponent(axoState.query || "") +
			"&limit=20&offset=" + offset + "&index=" + encodeURIComponent(axoState.sort) +
			"&facets=" + encodeURIComponent(JSON.stringify(axoFacets()));
		return fetch(url, { headers: { Accept: "application/json" } }).then(function (r) {
			if (!r.ok) { throw new Error("Modrinth returned HTTP " + r.status); }
			return r.json();
		});
	}
	function axoRun(el) {
		var status = el.querySelector("#ax-axo-status");
		var host = el.querySelector("#ax-axo-results");
		var pager = el.querySelector("#ax-axo-pager");
		if (!status || !host || !pager) { return; }
		status.textContent = "Searching Modrinth...";
		clear(host);
		pager.hidden = true;
		axoState.loading = true;
		axoFetchSearch().then(function (data) {
			axoState.loading = false;
			axoState.results = (data && data.hits) || [];
			axoState.total = (data && typeof data.total_hits === "number") ? data.total_hits : axoState.results.length;
			if (page !== "axolothrinth" || !doc.body.contains(host)) { return; }
			status.textContent = axoState.total + " mods found" + (axoState.query ? " for \"" + axoState.query + "\"" : "") + ". Fabric mods may still need a version for " + MC_VERSION + "; the newest available file is installed.";
			drawAxoResults(host);
			drawAxoPager(pager);
		}).catch(function (err) {
			axoState.loading = false;
			if (!doc.body.contains(host)) { return; }
			status.textContent = "";
			host.appendChild(h("div", { class: "ax-empty" }, [
				"Could not reach the Modrinth API. Check your connection, then try again.",
				h("div", { style: "margin-top:8px;color:#ff9c9c", text: String(err && err.message ? err.message : err) })
			]));
		});
	}
	function drawAxoResults(host) {
		clear(host);
		if (!axoState.results.length) {
			host.appendChild(h("div", { class: "ax-empty", text: "No Fabric mods match this search." }));
			return;
		}
		axoState.results.forEach(function (p) {
			var slug = String(p.slug || p.project_id || "");
			var iconBox = h("div", { class: "ax-result-icon" });
			if (p.icon_url) { iconBox.appendChild(h("img", { src: p.icon_url, alt: "", loading: "lazy" })); } else { iconBox.appendChild(iconEl("mods")); }
			var tags = h("div", { class: "ax-result-tags" });
			var cats = (p.categories || []).slice(0, 6);
			if (p.display_categories && p.display_categories.length) { cats = p.display_categories.slice(0, 6); }
			var seenTags = { fabric: true };
			cats.forEach(function (c) {
				var lc = String(c).toLowerCase();
				if (seenTags[lc]) { return; }
				seenTags[lc] = true;
				tags.appendChild(h("span", { class: "ax-tag" + (lc === "fabric" ? " ax-tag-fabric" : ""), text: c }));
			});
			tags.appendChild(h("span", { class: "ax-tag ax-tag-fabric", text: "Fabric" }));
			var blocked = !!IMPOSSIBLE[slug.toLowerCase()];
			var installBtn = h("button", { type: "button", class: "ax-btn ax-primary", title: blocked ? "Not supported in the browser" : "Install " + (p.title || slug) }, [iconEl("download"), blocked ? "Not supported" : (axoState.installing[slug] ? "Installing..." : "Install")]);
			installBtn.disabled = blocked || !!axoState.installing[slug];
			installBtn.addEventListener("click", function () {
				if (blocked) { toast("This mod replaces the desktop renderer and cannot run in the browser."); return; }
				if (axoState.installing[slug]) { return; }
				axoState.installing[slug] = true;
				installBtn.disabled = true;
				clear(installBtn);
				installBtn.appendChild(iconEl("download"));
				installBtn.appendChild(doc.createTextNode("Installing..."));
				installFromModrinth(p).then(function (fileName) {
					delete axoState.installing[slug];
					toast("Installed " + fileName + ". Relaunch the game to load it.");
					renderPage("axolothrinth");
				}).catch(function (e) {
					delete axoState.installing[slug];
					installBtn.disabled = false;
					clear(installBtn);
					installBtn.appendChild(iconEl("download"));
					installBtn.appendChild(doc.createTextNode("Install"));
					toast("Install failed: " + (e && e.message ? e.message : e));
				});
			});
			var author = (p.author || "").toString();
			host.appendChild(h("div", { class: "ax-result" }, [
				iconBox,
				h("div", { class: "ax-result-body" }, [
					h("div", { class: "ax-result-top" }, [
						h("div", null, [
							h("span", { class: "ax-result-title", text: String(p.title || slug) }),
							author ? h("span", { class: "ax-result-author", text: "by " + author }) : null
						]),
						h("div", { class: "ax-result-meta" }, [
							h("span", { title: "Downloads", text: "↓ " + formatCount(p.downloads) }),
							h("span", { title: "Followers", text: "♥ " + formatCount(p.follows) }),
							h("span", { title: "Last updated", text: timeAgo(Date.parse(p.date_modified || p.date_created || "") || 0) })
