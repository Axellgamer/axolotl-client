// Axolotl Client launcher: instance page, mod manager, Axolothrinth (Modrinth), file manager and settings.
// The launcher is the page itself; the game runs in an iframe of this same HTML with ?game=1.
(function () {
	"use strict";
	if (!window.__axolotlLauncherMode) { return; }
	var doc = document;
	var root = doc.getElementById("ax-launcher");
	if (!root) { return; }

	var MC_VERSION = "26.3";
	var FABRIC_VERSION = "0.19.5";
	var INSTANCE_NAME = "Modded";
	var LS_SETTINGS = "axolotl.launcher.settings";
	var LS_LAUNCHES = "axolotl.launcher.launches";
	var LS_LAST = "axolotl.launcher.lastPlayed";
	var DB_NAME = "minecraft_web263";
	var STORE = "files";

	/* ---------- tiny DOM helpers ---------- */
	function h(tag, attrs, children) {
		var e = doc.createElement(tag);
		if (attrs) {
			for (var k in attrs) {
				if (!Object.prototype.hasOwnProperty.call(attrs, k)) { continue; }
				var v = attrs[k];
				if (v === null || v === undefined || v === false) { continue; }
				if (k === "class") { e.className = v; }
				else if (k === "text") { e.textContent = v; }
				else if (k.slice(0, 2) === "on" && typeof v === "function") { e.addEventListener(k.slice(2).toLowerCase(), v); }
				else { e.setAttribute(k, v === true ? "" : v); }
			}
		}
		if (children) {
			for (var i = 0; i < children.length; i++) {
				var c = children[i];
				if (c === null || c === undefined || c === false) { continue; }
				e.appendChild(typeof c === "string" || typeof c === "number" ? doc.createTextNode(String(c)) : c);
			}
		}
		return e;
	}
	function clear(node) {
		while (node.firstChild) { node.removeChild(node.firstChild); }
		return node;
	}
	function iconEl(name) {
		var markup = ICONS[name];
		if (!markup) { return doc.createElement("span"); }
		try {
			var xml = markup.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ');
			var parsed = new window.DOMParser().parseFromString(xml, "image/svg+xml");
			var node = doc.importNode(parsed.documentElement, true);
			if (node.nodeName.toLowerCase() === "svg") { return node; }
			return doc.createElement("span");
		} catch (e) { return doc.createElement("span"); }
	}

	/* ---------- icons (static markup, no user data) ---------- */
	var ICONS = {
		play: '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg>',
		refresh: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M20 12a8 8 0 1 1-2.34-5.66"/><path d="M20 4v5h-5"/></svg>',
		mods: '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M10 3h4a1 1 0 0 1 1 1v2h3a1 1 0 0 1 1 1v3h2a1 1 0 0 1 1 1v3a1 1 0 0 1-1 1h-2v3a1 1 0 0 1-1 1h-3v-2a1 1 0 0 1 1-1 1 1 0 1 0 0-2 1 1 0 0 1-1-1V3zM3 7h3v10H3a1 1 0 0 1-1-1V8a1 1 0 0 1 1-1z"/></svg>',
		globe: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/></svg>',
		folder: '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M3 6a1 1 0 0 1 1-1h5l2 2h9a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V6z"/></svg>',
		image: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="8.5" cy="9.5" r="1.5" fill="currentColor" stroke="none"/><path d="M4 18l5-5 3 3 3-4 5 6"/></svg>',
		map: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2z"/><path d="M9 4v14M15 6v14"/></svg>',
		users: '<svg viewBox="0 0 24 24" fill="currentColor"><circle cx="9" cy="8" r="3"/><circle cx="17" cy="9" r="2"/><path d="M3 20c0-3 2.5-5 6-5s6 2 6 5H3zM15 20c0-2 1.4-3.6 3.3-3.9 1.8.2 2.7 1.2 2.7 2.4V20h-6z"/></svg>',
		layers: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M12 3l9 5-9 5-9-5 9-5z"/><path d="M3 13l9 5 9-5M3 17l9 5 9-5"/></svg>',
		gear: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="3.2"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5.2 5.2l2.1 2.1M16.7 16.7l2.1 2.1M18.8 5.2l-2.1 2.1M7.3 16.7l-2.1 2.1"/></svg>',
		search: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>',
		clock: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
		box: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M12 3l8 4.5v9L12 21l-8-4.5v-9L12 3z"/><path d="M4 7.5l8 4.5 8-4.5M12 12v9"/></svg>',
		cube: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M12 2l9 5v10l-9 5-9-5V7l9-5z"/><path d="M3 7l9 5 9-5M12 12v10"/></svg>',
		launch: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M12 3l8 4.5v9L12 21l-8-4.5v-9L12 3z"/><path d="M9 10h6v4H9z"/></svg>',
		bolt: '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M13 2L4 14h6l-1 8 9-12h-6l1-8z"/></svg>',
		download: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v12M7 11l5 5 5-5M4 20h16"/></svg>',
		trash: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/></svg>',
		file: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4"/></svg>',
		back: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 5l-7 7 7 7"/></svg>',
		upload: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20V8M7 12l5-5 5 5M4 4h16"/></svg>'
	};

	/* ---------- settings + counters ---------- */
	function defaultSettings() { return { scale: "", renderScale: "", forceWebgl: false, noShaderWarm: false, nomods: false, touch: false }; }
	function loadSettings() {
		var out = defaultSettings();
		try {
			var raw = window.localStorage.getItem(LS_SETTINGS);
			if (raw) {
				var obj = JSON.parse(raw);
				for (var k in out) { if (Object.prototype.hasOwnProperty.call(out, k) && Object.prototype.hasOwnProperty.call(obj, k)) { out[k] = obj[k]; } }
			}
		} catch (e) {}
		return out;
	}
	function saveSettings(next) {
		settings = next;
		try { window.localStorage.setItem(LS_SETTINGS, JSON.stringify(settings)); } catch (e) {}
	}
	function getLaunches() {
		try { var n = parseInt(window.localStorage.getItem(LS_LAUNCHES) || "0", 10); return isFinite(n) && n > 0 ? n : 0; } catch (e) { return 0; }
	}
	function getLastPlayed() {
		try { var t = parseInt(window.localStorage.getItem(LS_LAST) || "0", 10); return isFinite(t) && t > 0 ? t : 0; } catch (e) { return 0; }
	}
	function timeAgo(ts) {
		if (!ts) { return "Never"; }
		var s = Math.max(0, Math.floor((Date.now() - ts) / 1000));
		if (s < 60) { return "just now"; }
		if (s < 3600) { var m = Math.floor(s / 60); return m + (m === 1 ? " minute ago" : " minutes ago"); }
		if (s < 86400) { var ho = Math.floor(s / 3600); return ho + (ho === 1 ? " hour ago" : " hours ago"); }
		var d = Math.floor(s / 86400);
		return d + (d === 1 ? " day ago" : " days ago");
	}
	function formatBytes(n) {
		if (!n && n !== 0) { return "0 B"; }
		if (n < 1024) { return n + " B"; }
		if (n < 1048576) { return (n / 1024).toFixed(1) + " KB"; }
		if (n < 1073741824) { return (n / 1048576).toFixed(1) + " MB"; }
		return (n / 1073741824).toFixed(2) + " GB";
	}
	function formatCount(n) {
		n = Number(n) || 0;
		if (n >= 1e9) { return (n / 1e9).toFixed(2) + "B"; }
		if (n >= 1e6) { return (n / 1e6).toFixed(2) + "M"; }
		if (n >= 1e3) { return (n / 1e3).toFixed(1) + "K"; }
		return String(n);
	}
	function utf8Decode(bytes) {
		try { return new TextDecoder("utf-8").decode(bytes); } catch (e) { return ""; }
	}
	function utf8Encode(text) {
		return new TextEncoder().encode(text);
	}
	function toBytes(v) {
		if (v instanceof Uint8Array) { return v; }
		if (v instanceof ArrayBuffer) { return new Uint8Array(v); }
		if (v && v.buffer instanceof ArrayBuffer) { return new Uint8Array(v.buffer, v.byteOffset || 0, v.byteLength); }
		return new Uint8Array(0);
	}

	/* ---------- toast ---------- */
	var toastEl = null, toastTimer = null;
	function toast(msg, ms) {
		if (!toastEl) { toastEl = h("div", { id: "ax-toast" }); doc.body.appendChild(toastEl); }
		toastEl.textContent = msg;
		toastEl.classList.add("ax-show");
		if (toastTimer) { clearTimeout(toastTimer); }
		toastTimer = setTimeout(function () { toastEl.classList.remove("ax-show"); }, ms || 3200);
	}

	/* ---------- IndexedDB files (same store the game reads) ---------- */
	var dbPromise = null;
	function openDb() {
		if (dbPromise) { return dbPromise; }
		dbPromise = new Promise(function (resolve, reject) {
			var rq;
			try { rq = window.indexedDB.open(DB_NAME); } catch (e) { reject(e); return; }
			rq.onupgradeneeded = function () {
				var db = rq.result;
				if (!db.objectStoreNames.contains(STORE)) { db.createObjectStore(STORE); }
			};
			rq.onsuccess = function () { resolve(rq.result); };
			rq.onerror = function () { dbPromise = null; reject(rq.error || new Error("IndexedDB open failed")); };
			rq.onblocked = function () { dbPromise = null; reject(new Error("IndexedDB is blocked by another tab of the game")); };
		});
		return dbPromise;
	}
	function listFiles() {
		return openDb().then(function (db) {
			return new Promise(function (resolve, reject) {
				var out = [], tx, os, cur;
				try {
					tx = db.transaction(STORE, "readonly");
					os = tx.objectStore(STORE);
					cur = os.openCursor();
				} catch (e) { reject(e); return; }
				cur.onsuccess = function () {
					var c = cur.result;
					if (!c) { return; }
					var size = 0, v = c.value;
					if (v) {
						if (typeof v.byteLength === "number") { size = v.byteLength; }
						else if (v.length !== undefined && typeof v !== "string") { size = v.length; }
					}
					out.push({ key: String(c.key), size: size });
					c.continue();
				};
				tx.oncomplete = function () { resolve(out); };
				tx.onerror = tx.onabort = function () { reject(tx.error || new Error("IndexedDB read failed")); };
			});
		});
	}
	function getFileBytes(key) {
		return openDb().then(function (db) {
			return new Promise(function (resolve, reject) {
				var tx = db.transaction(STORE, "readonly"), rq = tx.objectStore(STORE).get(key);
				rq.onsuccess = function () { resolve(rq.result === undefined || rq.result === null ? null : toBytes(rq.result)); };
				rq.onerror = function () { reject(rq.error || new Error("read failed")); };
			});
		});
	}
	function putFileBytes(key, bytes) {
		var ab = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
		return openDb().then(function (db) {
			return new Promise(function (resolve, reject) {
				var tx = db.transaction(STORE, "readwrite");
				tx.objectStore(STORE).put(ab, key);
				tx.oncomplete = function () { resolve(true); };
				tx.onerror = tx.onabort = function () { reject(tx.error || new Error("write failed")); };
			});
		});
	}
	function deleteKey(key) {
		return openDb().then(function (db) {
			return new Promise(function (resolve, reject) {
				var tx = db.transaction(STORE, "readwrite");
				tx.objectStore(STORE).delete(key);
				tx.oncomplete = function () { resolve(true); };
				tx.onerror = tx.onabort = function () { reject(tx.error || new Error("delete failed")); };
			});
		});
	}
	function deleteKeys(keys) {
		if (!keys.length) { return Promise.resolve(true); }
		return openDb().then(function (db) {
			return new Promise(function (resolve, reject) {
				var tx = db.transaction(STORE, "readwrite"), os = tx.objectStore(STORE);
				for (var i = 0; i < keys.length; i++) { os.delete(keys[i]); }
				tx.oncomplete = function () { resolve(true); };
				tx.onerror = tx.onabort = function () { reject(tx.error || new Error("delete failed")); };
			});
		});
	}

	/* ---------- zip + jar metadata ---------- */
	function zipEntry(bytes, wantedName) {
		return new Promise(function (resolve) {
			try {
				if (!(bytes instanceof Uint8Array)) { bytes = toBytes(bytes); }
				var dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
				var eocd = -1, i, min = Math.max(0, bytes.length - 65558);
				for (i = bytes.length - 22; i >= min; i--) {
					if (dv.getUint32(i, true) === 0x06054b50) { eocd = i; break; }
				}
				if (eocd < 0) { resolve(null); return; }
				var count = dv.getUint16(eocd + 10, true);
				var p = dv.getUint32(eocd + 16, true);
				for (var n = 0; n < count && p + 46 <= bytes.length; n++) {
					if (dv.getUint32(p, true) !== 0x02014b50) { break; }
					var method = dv.getUint16(p + 10, true);
					var compSize = dv.getUint32(p + 20, true);
					var nameLen = dv.getUint16(p + 28, true);
					var extraLen = dv.getUint16(p + 30, true);
					var commentLen = dv.getUint16(p + 32, true);
					var localOff = dv.getUint32(p + 42, true);
					var name = utf8Decode(bytes.subarray(p + 46, p + 46 + nameLen));
					if (name === wantedName) {
						if (localOff + 30 > bytes.length) { resolve(null); return; }
						var lnLen = dv.getUint16(localOff + 26, true);
						var leLen = dv.getUint16(localOff + 28, true);
						var start = localOff + 30 + lnLen + leLen;
						var data = bytes.subarray(start, start + compSize);
						if (method === 0) { resolve(data); return; }
						if (method === 8 && typeof window.DecompressionStream === "function") {
							var ds = new window.DecompressionStream("deflate-raw");
							var w = ds.writable.getWriter();
							w.write(data).catch(function () {});
							w.close().catch(function () {});
							new Response(ds.readable).arrayBuffer().then(function (ab) { resolve(new Uint8Array(ab)); }, function () { resolve(null); });
							return;
						}
						resolve(null); return;
					}
					p += 46 + nameLen + extraLen + commentLen;
				}
				resolve(null);
			} catch (e) { resolve(null); }
		});
	}
	var metaCache = {};
	function readJarMeta(name, bytes) {
		if (metaCache[name]) { return Promise.resolve(metaCache[name]); }
		var out = { id: "", name: name.replace(/\.[^.]+$/, ""), version: "", description: "", authors: "", iconUrl: "" };
		return zipEntry(bytes, "fabric.mod.json").then(function (raw) {
			if (!raw) { return out; }
			var meta = null;
			try { meta = JSON.parse(utf8Decode(raw)); } catch (e) { meta = null; }
			if (!meta) { return out; }
			if (meta.id) { out.id = String(meta.id); }
			if (meta.name) { out.name = String(meta.name); }
			if (meta.version) { out.version = String(meta.version); }
			if (meta.description) { out.description = String(meta.description); }
			if (meta.authors && meta.authors.length) {
