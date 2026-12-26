// Axolotl Client touch controls.
//
// A Bedrock-style d-pad on the left, a Bedrock action cluster on the right,
// and an editor that adds, moves, resizes, rebinds and hides buttons. Every
// change is saved in this browser, so each device keeps its own layout.

(function () {
	"use strict";

	var T = window.MinecraftWeb = window.MinecraftWeb || {};
	var query = location.search || "";
	var forced = /[?&]touch=1(?:&|$)/.test(query);
	var editOnStart = /[?&]touchedit=1(?:&|$)/.test(query);
	if (!forced && !(navigator.maxTouchPoints > 0)) { return; }

	var STORE = "axolotl.touch.controls.v1";
	var SIZE_STORE = "axolotl.touch.size";
	var EDIT_STORE = "axolotl.touch.editor";
	var HOLD_MS = 280;
	var MOVE_SLOP = 10;
	var LONG_PRESS_MS = 650;

	var root = null, shown = false, playing = false;

	var KEYS = {
		forward: ["KeyW", "w"], left: ["KeyA", "a"], back: ["KeyS", "s"], right: ["KeyD", "d"],
		jump: ["Space", " "], sneak: ["ShiftLeft", "Shift"], inventory: ["KeyE", "e"],
		chat: ["KeyT", "t"], pause: ["Escape", "Escape"]
	};

	var KEY_PRESETS = [
		["KeyE", "e", "E (inventory)"], ["KeyQ", "q", "Q (drop)"], ["KeyF", "f", "F (swap hand)"],
		["KeyT", "t", "T (chat)"], ["KeyR", "r", "R"], ["KeyG", "g", "G"], ["KeyC", "c", "C"],
		["KeyZ", "z", "Z"], ["KeyX", "x", "X"], ["KeyV", "v", "V"], ["KeyB", "b", "B"],
		["Space", " ", "Space (jump)"], ["ShiftLeft", "Shift", "Shift (sneak)"],
		["ControlLeft", "Control", "Control (sprint)"], ["Enter", "Enter", "Enter"],
		["Escape", "Escape", "Esc (menu)"], ["Tab", "Tab", "Tab (player list)"],
		["F1", "F1", "F1 (hide HUD)"], ["F3", "F3", "F3 (debug)"], ["F5", "F5", "F5 (camera)"]
	];
	var i;
	for (i = 1; i <= 9; i++) { KEY_PRESETS.push(["Digit" + i, String(i), String(i) + " (hotbar slot)"]); }

	function clone(value) { return JSON.parse(JSON.stringify(value)); }

	function storedFlag(key) {
		try { return localStorage.getItem(key) === "1"; } catch (e) { return false; }
	}

	function defaultButtons() {
		return [
			{ id: "up", label: "Forward", glyph: "up", action: "move-forward", x: 15, y: 58, size: 1 },
			{ id: "left", label: "Left", glyph: "left", action: "move-left", x: 9.5, y: 71, size: 1 },
			{ id: "sneak", label: "Sneak", glyph: "sneak", action: "sneak-toggle", x: 15, y: 71, size: 0.72 },
			{ id: "right", label: "Right", glyph: "right", action: "move-right", x: 20.5, y: 71, size: 1 },
			{ id: "back", label: "Back", glyph: "down", action: "move-back", x: 15, y: 84, size: 1 },
			{ id: "sprint", label: "Sprint", glyph: "sprint", action: "key-hold", code: "ControlLeft", key: "Control", x: 88, y: 50, size: 1 },
			{ id: "diamond", label: "Inventory", glyph: "diamond", action: "inventory", x: 74, y: 61, size: 1 },
			{ id: "circle", label: "Chat", glyph: "circle", action: "chat", x: 74, y: 74, size: 1 },
			{ id: "attack", label: "Attack", glyph: "sword", action: "attack", x: 88, y: 66, size: 1.16 },
			{ id: "use", label: "Use", glyph: "crosshair", action: "use", x: 74, y: 87, size: 1 },
			{ id: "jump", label: "Jump", glyph: "jump", action: "jump", x: 88, y: 84, size: 1.16 }
		];
	}

	/* ---------- saved layout ---------- */

	var buttons = [];
	var editing = false;
	var selectedId = null;

	function cleanButton(raw) {
		if (!raw || typeof raw !== "object") { return null; }
		var action = String(raw.action || "key-tap");
		if (ACTIONS.indexOf(action) < 0) { action = "key-tap"; }
		var x = Number(raw.x), y = Number(raw.y), size = Number(raw.size);
		return {
			id: String(raw.id || ("b" + Math.random().toString(36).slice(2, 8))).slice(0, 24),
			label: String(raw.label || "Button").slice(0, 24),
			glyph: String(raw.glyph || "key").slice(0, 12),
			action: action,
			code: String(raw.code || "KeyE").slice(0, 24),
			key: String(raw.key || "e").slice(0, 12),
			text: String(raw.text || "").slice(0, 120),
			x: isFinite(x) ? Math.max(2, Math.min(98, x)) : 50,
			y: isFinite(y) ? Math.max(2, Math.min(98, y)) : 50,
			size: isFinite(size) ? Math.max(0.5, Math.min(2.2, size)) : 1,
			hidden: !!raw.hidden
		};
	}

	function loadButtons() {
		var list = null;
		try {
			var raw = localStorage.getItem(STORE);
			if (raw) { list = JSON.parse(raw).buttons; }
		} catch (e) { list = null; }
		if (!Array.isArray(list) || !list.length) { return defaultButtons(); }
		var out = [];
		for (var n = 0; n < list.length && n < 48; n++) {
			var item = cleanButton(list[n]);
			if (item) { out.push(item); }
		}
		return out.length ? out : defaultButtons();
	}

	function saveButtons() {
		try { localStorage.setItem(STORE, JSON.stringify({ v: 1, buttons: buttons })); } catch (e) {}
	}

	function sizeScale() {
		var value = "";
		try { value = localStorage.getItem(SIZE_STORE) || ""; } catch (e) {}
		if (value === "small") { return 0.86; }
		if (value === "large") { return 1.16; }
		return 1;
	}

	/* ---------- key and mouse input ---------- */

	var heldKeys = {}, heldMouse = {}, sneakLatched = false;

	function fireKey(code, key, isDown) {
		if (!code) { return; }
		document.dispatchEvent(new KeyboardEvent(isDown ? "keydown" : "keyup", {
			code: code, key: key || code, bubbles: true, cancelable: true
		}));
	}

	function holdKey(code, key, on) {
		if (!code || !!heldKeys[code] === !!on) { return; }
		heldKeys[code] = !!on;
		fireKey(code, key, !!on);
	}

	function tapKey(code, key) {
		holdKey(code, key, true);
		setTimeout(function () { holdKey(code, key, false); }, 70);
	}

	function holdMouse(button, on) {
		if (!!heldMouse[button] === !!on) { return; }
		heldMouse[button] = !!on;
		var c = canvas();
		if (!c) { return; }
		c.dispatchEvent(new MouseEvent(on ? "mousedown" : "mouseup", {
			button: button, buttons: on ? (1 << button) : 0, bubbles: true, cancelable: true
		}));
	}

	function releaseAll() {
		var codes = Object.keys(heldKeys);
		for (var n = 0; n < codes.length; n++) {
			if (heldKeys[codes[n]]) { fireKey(codes[n], null, false); }
		}
		heldKeys = {};
		if (sneakLatched) { fireKey("ShiftLeft", "Shift", false); sneakLatched = false; }
		Object.keys(heldMouse).forEach(function (button) {
			if (heldMouse[button]) { holdMouse(Number(button), false); }
		});
		heldMouse = {};
		padPointer = null;
		padCells.forEach(function (cell) { cell.el.classList.remove("on"); });
		moveState = { forward: false, back: false, left: false, right: false };
	}

	var cachedCanvas = null;
	function canvas() {
		if (cachedCanvas && cachedCanvas.isConnected) { return cachedCanvas; }
		cachedCanvas = document.getElementById("game_frame");
		return cachedCanvas;
	}

	function openChat() {
		tapKey("KeyT", "t");
		if (T.openKeyboard) { T.openKeyboard(true); }
	}

	function runCommand(text) {
		var line = String(text || "").trim();
		if (!line) { return; }
		if (line.charAt(0) !== "/") { line = "/" + line; }
		openChat();
		setTimeout(function () {
			var field = document.querySelector(".tc-field");
			if (!field) { return; }
			try { field.focus(); } catch (e) {}
			var pad = "\u200b";
			field.value = pad + line;
			try { field.setSelectionRange(field.value.length, field.value.length); } catch (e) {}
			field.dispatchEvent(new Event("input", { bubbles: true }));
			setTimeout(function () {
				tapKey("Enter", "Enter");
				try { field.blur(); } catch (e) {}
			}, 90);
		}, 320);
	}

	/* ---------- glyphs (drawn, so no downloads are needed) ---------- */

	function svgNode(tag, attrs) {
		var node = document.createElementNS("http://www.w3.org/2000/svg", tag);
		Object.keys(attrs).forEach(function (name) { node.setAttribute(name, attrs[name]); });
		return node;
	}

	function path(d, fill) {
		return svgNode("path", fill === false ? { d: d, fill: "none", stroke: "currentColor", "stroke-width": "1.6", "stroke-linejoin": "round" } : { d: d });
	}

	function icon(glyph) {
		var svg = svgNode("svg", { viewBox: "0 0 16 16", "aria-hidden": "true", focusable: "false" });
		var shapes = [];
		if (glyph === "up" || glyph === "jump") { shapes.push(path("M8 1.8 14.4 9.6H10.4V14.2H5.6V9.6H1.6z")); }
		else if (glyph === "left") { shapes.push(path("M8 14.4 0.8 8 8 1.6v3.6h6.6v5.6H8z")); }
		else if (glyph === "right") { shapes.push(path("M8 1.6 15.2 8 8 14.4v-3.6H1.4V5.2H8z")); }
		else if (glyph === "down") { shapes.push(path("M8 14.2 1.6 6.4h4V1.8h4.8v4.6h4z")); }
		else if (glyph === "sneak") { shapes.push(svgNode("rect", { x: "4.4", y: "4.4", width: "7.2", height: "7.2", rx: "1.2" })); }
		else if (glyph === "sprint") { shapes.push(path("M1 11.6 6.2 6.4l1.8 1.8L4.6 11.6zM8 11.6 13.2 6.4 15 8.2l-3.4 3.4zM1 6.4 6.2 1.2 8 3l-3.4 3.4zM8 6.4 13.2 1.2 15 3l-3.4 3.4z")); }
		else if (glyph === "sword") {
			shapes.push(path("M13.4 0.8 15.2 2.6 6.9 10.9 5.2 9.2z"));
			shapes.push(path("M4.6 10.2 6.3 11.9 5.1 13.1 3.4 11.4zM2.2 12.4 3.6 13.8 2.2 15.2 0.8 13.8z"));
		} else if (glyph === "crosshair") {
			shapes.push(svgNode("circle", { cx: "8", cy: "8", r: "4.6", fill: "none", stroke: "currentColor", "stroke-width": "1.5" }));
			shapes.push(path("M7.2 1.2h1.6v4H7.2zM7.2 10.8h1.6v4H7.2zM1.2 7.2h4v1.6h-4zM10.8 7.2h4v1.6h-4z"));
		} else if (glyph === "diamond") {
			shapes.push(path("M8 2 14 8 8 14 2 8z", false));
		} else if (glyph === "circle") {
			shapes.push(svgNode("circle", { cx: "8", cy: "8", r: "5.2", fill: "none", stroke: "currentColor", "stroke-width": "1.8" }));
		} else if (glyph === "key") {
			shapes.push(path("M1.4 4.4h13.2v7.2H1.4zm2 1.8v1h1.2v-1zm2.4 0v1h1.2v-1zm2.4 0v1h1.2v-1zm2.4 0v1h1.2v-1zM3.4 9v1h6v-1z"));
		} else if (glyph === "chat") {
			shapes.push(path("M1.6 2.8h12.8v7.6H7.4l-3.2 3v-3H1.6z"));
		} else if (glyph === "menu") {
			shapes.push(path("M3.4 2.6h3.2v10.8H3.4zM9.4 2.6h3.2v10.8H9.4z"));
		} else if (glyph === "inv") {
			shapes.push(path("M2.6 4.6h10.8v6.8H2.6z"));
			shapes.push(svgNode("circle", { cx: "5.2", cy: "8", r: "1" }));
			shapes.push(svgNode("circle", { cx: "8", cy: "8", r: "1" }));
			shapes.push(svgNode("circle", { cx: "10.8", cy: "8", r: "1" }));
		} else if (glyph === "gear") {
			shapes.push(svgNode("circle", { cx: "8", cy: "8", r: "2.6", fill: "none", stroke: "currentColor", "stroke-width": "1.6" }));
			shapes.push(path("M7.2 0.8h1.6v2.4H7.2zM7.2 12.8h1.6v2.4H7.2zM0.8 7.2h2.4v1.6H0.8zM12.8 7.2h2.4v1.6h-2.4zM2.8 2.4l1.2 1.2 1.2-1.2-1.2-1.2zM12 11l1.2 1.2-1.2 1.2-1.2-1.2zM11.6 2.8l1.2 1.2 1.2-1.2-1.2-1.2zM3.2 12l1.2 1.2-1.2 1.2-1.2-1.2z"));
		} else if (glyph === "plus") {
			shapes.push(path("M6.9 2.4h2.2v4.5h4.5v2.2H9.1v4.5H6.9V9.1H2.4V6.9h4.5z"));
		} else if (glyph === "trash") {
			shapes.push(path("M3.4 5.2h9.2l-0.8 9H4.2zM6 1.6h4v1.6H6zM2.6 3.8h10.8v1.4H2.6z"));
		} else {
			shapes.push(path("M8 2.4 13.6 8 8 13.6 2.4 8z", false));
		}
		shapes.forEach(function (shape) { svg.appendChild(shape); });
		return svg;
	}

	/* ---------- movement pad ---------- */

	var moveState = { forward: false, back: false, left: false, right: false };
	var moveButtons = [];
	var padPointer = null;
	var padCells = [];

	function setMove(direction, on) {
		if (moveState[direction] === on) { return; }
		moveState[direction] = on;
		var key = KEYS[direction];
		holdKey(key[0], key[1], on);
	}

	function padFromPoint(x, y) {
		var next = { forward: false, back: false, left: false, right: false };
		for (var n = 0; n < moveButtons.length; n++) {
			var entry = moveButtons[n];
			var rect = entry.el.getBoundingClientRect();
			var dx = Math.abs(x - (rect.left + rect.width / 2));
			var dy = Math.abs(y - (rect.top + rect.height / 2));
			if (dx <= rect.width * 0.62 && dy <= rect.height * 0.62) {
				next[entry.direction] = true;
				entry.el.classList.add("on");
			} else {
				entry.el.classList.remove("on");
			}
		}
		Object.keys(next).forEach(function (direction) { setMove(direction, next[direction]); });
	}

	/* ---------- actions ---------- */

	var ACTIONS = [
		["move-forward", "Move forward"], ["move-back", "Move back"],
		["move-left", "Move left"], ["move-right", "Move right"],
		["jump", "Jump"], ["sneak-hold", "Sneak while held"], ["sneak-toggle", "Sneak on/off"],
		["attack", "Attack (left mouse)"], ["use", "Use / place (right mouse)"],
		["pick", "Pick block (middle mouse)"],
		["key-hold", "Keyboard key while held"], ["key-tap", "Keyboard key once"],
		["command", "Chat command"], ["keyboard", "Open keyboard"],
		["chat", "Open chat"], ["inventory", "Open inventory"], ["menu", "Open menu"]
	];

	function actionDown(button) {
		switch (button.action) {
		case "move-forward": case "move-back": case "move-left": case "move-right":
			setMove(button.action.slice(5), true);
			break;
		case "jump": holdKey(KEYS.jump[0], KEYS.jump[1], true); break;
		case "sneak-hold": holdKey(KEYS.sneak[0], KEYS.sneak[1], true); break;
		case "attack": holdMouse(0, true); break;
		case "use": holdMouse(2, true); break;
		case "pick": holdMouse(1, true); break;
		case "key-hold": holdKey(button.code, button.key, true); break;
		default: break;
		}
	}

	function actionUp(button) {
		switch (button.action) {
		case "move-forward": case "move-back": case "move-left": case "move-right":
			setMove(button.action.slice(5), false);
			break;
		case "jump": holdKey(KEYS.jump[0], KEYS.jump[1], false); break;
		case "sneak-hold": holdKey(KEYS.sneak[0], KEYS.sneak[1], false); break;
		case "attack": holdMouse(0, false); break;
		case "use": holdMouse(2, false); break;
		case "pick": holdMouse(1, false); break;
		case "key-hold": holdKey(button.code, button.key, false); break;
		default: break;
		}
	}

	function actionTap(button) {
		switch (button.action) {
		case "sneak-toggle":
			sneakLatched = !sneakLatched;
			fireKey(KEYS.sneak[0], KEYS.sneak[1], sneakLatched);
			break;
		case "key-tap": tapKey(button.code, button.key); break;
		case "command": runCommand(button.text); break;
		case "keyboard": if (T.openKeyboard) { T.openKeyboard(false); } break;
		case "chat": openChat(); break;
		case "inventory": tapKey(KEYS.inventory[0], KEYS.inventory[1]); break;
		case "menu": tapKey(KEYS.pause[0], KEYS.pause[1]); break;
		default: break;
		}
	}

	/* ---------- button elements ---------- */

	var ui = {};

	function setSize(node, size) {
		if (node.style.setProperty) { node.style.setProperty("--s", String(size)); }
		else { node.style["--s"] = String(size); }
	}

	function placeButton(button) {
		var node = ui[button.id];
		if (!node) { return; }
		node.style.left = button.x + "%";
		node.style.top = button.y + "%";
		setSize(node, button.size);
		node.style.display = button.hidden && !editing ? "none" : "";
	}

	function buttonElement(button) {
		var node = T.el("button", {
			type: "button",
			class: "tc-b tc-bd" + (button.action.indexOf("move-") === 0 ? " tc-move" : ""),
			"aria-label": button.label,
			"data-id": button.id
		}, [icon(button.glyph)]);
		var handle = T.el("span", { class: "tc-handle", "aria-hidden": "true" });
		var gear = T.el("span", { class: "tc-tag", text: "edit" });
		node.appendChild(handle);
		node.appendChild(gear);
		placeButton.call(null, button);
		node.style.left = button.x + "%";
		node.style.top = button.y + "%";
		setSize(node, button.size);
		if (button.hidden) { node.style.display = "none"; }
		bindButton(node, button);
		return node;
	}

	var drag = null;
	var longPressTimer = null;

	function bindButton(node, button) {
		node.addEventListener("pointerdown", function (e) {
			if (!shown) { return; }
			e.preventDefault();
			e.stopPropagation();
			if (editing) {
				selectButton(button.id);
				if (e.target && e.target.classList && e.target.classList.contains("tc-handle")) {
					drag = { mode: "size", id: button.id, startY: e.clientY, startSize: button.size, pointer: e.pointerId };
				} else {
					drag = { mode: "move", id: button.id, startX: e.clientX, startY: e.clientY,
						originX: button.x, originY: button.y, pointer: e.pointerId };
				}
				try { node.setPointerCapture(e.pointerId); } catch (x) {}
				return;
			}
			if (button.action.indexOf("move-") === 0) {
				padPointer = e.pointerId;
				try { node.setPointerCapture(e.pointerId); } catch (x) {}
				padFromPoint(e.clientX, e.clientY);
				var slide = function (ev) {
					if (padPointer !== ev.pointerId) { return; }
					ev.preventDefault();
					padFromPoint(ev.clientX, ev.clientY);
				};
				var padEnd = function (ev) {
					if (padPointer !== ev.pointerId) { return; }
					padPointer = null;
					["forward", "back", "left", "right"].forEach(function (direction) { setMove(direction, false); });
					moveButtons.forEach(function (entry) { entry.el.classList.remove("on"); });
					node.removeEventListener("pointermove", slide);
					node.removeEventListener("pointerup", padEnd);
					node.removeEventListener("pointercancel", padEnd);
				};
				node.addEventListener("pointermove", slide);
				node.addEventListener("pointerup", padEnd);
				node.addEventListener("pointercancel", padEnd);
				return;
			}
			node.classList.add("on");
			actionDown(button);
			longPressTimer = setTimeout(function () {
				longPressTimer = null;
				releaseAll();
				openEditor();
			}, LONG_PRESS_MS);
			var finish = function (ev) {
				if (ev && ev.pointerId !== undefined && ev.pointerId !== e.pointerId) { return; }
				if (longPressTimer) { clearTimeout(longPressTimer); longPressTimer = null; }
				node.classList.remove("on");
				actionUp(button);
				if (button.action.indexOf("move-") !== 0 && !/hold$/.test(button.action) &&
					button.action !== "attack" && button.action !== "use" && button.action !== "pick") {
					actionTap(button);
				}
				node.removeEventListener("pointerup", finish);
				node.removeEventListener("pointercancel", finish);
				node.removeEventListener("pointerleave", finish);
			};
			node.addEventListener("pointerup", finish);
			node.addEventListener("pointercancel", finish);
			node.addEventListener("pointerleave", finish);
		});
		node.addEventListener("pointermove", function (e) {
			if (!drag || drag.id !== button.id || drag.pointer !== e.pointerId) { return; }
			e.preventDefault();
			if (drag.mode === "move") {
				var x = drag.originX + ((e.clientX - drag.startX) / window.innerWidth) * 100;
				var y = drag.originY + ((e.clientY - drag.startY) / window.innerHeight) * 100;
				button.x = Math.max(2, Math.min(98, x));
				button.y = Math.max(2, Math.min(98, y));
			} else {
				button.size = Math.max(0.5, Math.min(2.2, drag.startSize - (e.clientY - drag.startY) / 90));
			}
			placeButton(button);
		});
		var stop = function (e) {
			if (!drag || drag.id !== button.id || drag.pointer !== e.pointerId) { return; }
			drag = null;
			saveButtons();
			syncEditor();
		};
		node.addEventListener("pointerup", stop);
		node.addEventListener("pointercancel", stop);
	}

	/* ---------- hotbar and top bar ---------- */

	function build() {
		root = T.el("div", { id: "tc-touch", "aria-label": "Axolotl touch controls" });
		root.addEventListener("pointerdown", function (e) { e.stopPropagation(); });

		var hotbar = T.el("div", { class: "tc-hotbar", "aria-label": "Hotbar" });
		hotbar.addEventListener("pointerdown", function (e) {
			e.preventDefault();
			if (editing) { return; }
			var r = hotbar.getBoundingClientRect();
			var slot = Math.max(0, Math.min(8, Math.floor((e.clientX - r.left) / (r.width / 9))));
			tapKey("Digit" + (slot + 1), String(slot + 1));
		});
		root.appendChild(hotbar);
		ui.hotbar = hotbar;

		buttons.forEach(function (button) {
			var node = buttonElement(button);
			ui[button.id] = node;
			root.appendChild(node);
			if (button.action.indexOf("move-") === 0) {
				moveButtons.push({ el: node, direction: button.action.slice(5) });
			}
			padCells.push({ el: node });
		});

		var top = T.el("div", { class: "tc-top" });
		var pause = T.el("button", { type: "button", class: "tc-t tc-bd tc-small", "aria-label": "Pause or back",
			onclick: function () { if (!editing) { tapKey(KEYS.pause[0], KEYS.pause[1]); } } },
			[icon("menu")]);
		var chat = T.el("button", { type: "button", class: "tc-t tc-bd tc-small", "aria-label": "Chat",
			onclick: function () { if (!editing) { openChat(); } } }, [icon("chat")]);
		var keyboard = T.el("button", { type: "button", class: "tc-t tc-bd tc-small tc-kb", "aria-label": "Keyboard",
			onclick: function () { if (!editing && T.openKeyboard) { T.openKeyboard(false); } } }, [icon("key")]);
		var gear = T.el("button", { type: "button", class: "tc-t tc-bd tc-small tc-gear", "aria-label": "Edit touch controls",
			onclick: function () { if (editing) { closeEditor(); } else { openEditor(); } } }, [icon("gear")]);
		top.appendChild(pause);
		top.appendChild(chat);
		root.appendChild(top);
		root.appendChild(keyboard);
		root.appendChild(gear);

		var rotate = T.el("div", { class: "tc-rotate", text: "Turn your phone sideways to play" });
		root.appendChild(rotate);

		document.body.appendChild(root);
		buildEditor();
		setPlaying(playing);
		layout();
	}

	function layout() {
		if (!root) { return; }
		var c = canvas();
		var width = c ? c.clientWidth : window.innerWidth;
		var height = c ? c.clientHeight : window.innerHeight;
		var unit = Math.round(Math.max(38, Math.min(72, Math.min(width, height) * 0.135)) * sizeScale());
		if (root) { if (root.style.setProperty) { root.style.setProperty("--u", unit + "px"); } else { root.style["--u"] = unit + "px"; } }
		var hot = ui.hotbar;
		if (!hot) { return; }
		var gu = T.guiUnit ? T.guiUnit(width, height) : 1;
		hot.style.width = Math.max(150, 182 * gu) + "px";
		hot.style.height = Math.max(20, 22 * gu) + "px";
	}
	T.layoutHotbar = layout;

	/* ---------- game view taps (look drag stays in the engine) ---------- */

	var breaking = false;
	var watched = false;
	var press = null;

	function attachWatch() {
		if (watched) { return; }
		watched = true;
		document.addEventListener("pointerdown", onViewDown, { capture: true, passive: true });
		document.addEventListener("pointermove", onViewMove, { capture: true, passive: true });
		document.addEventListener("pointerup", onViewUp, { capture: true, passive: true });
		document.addEventListener("pointercancel", onViewUp, { capture: true, passive: true });
	}

	function detachWatch() {
		if (!watched) { return; }
		watched = false;
		document.removeEventListener("pointerdown", onViewDown, { capture: true });
		document.removeEventListener("pointermove", onViewMove, { capture: true });
		document.removeEventListener("pointerup", onViewUp, { capture: true });
		document.removeEventListener("pointercancel", onViewUp, { capture: true });
		if (press) { clearTimeout(press.timer); press = null; }
		if (breaking) { holdMouse(0, false); breaking = false; }
	}

	function onViewDown(e) {
		if (!playing || !shown || editing || e.pointerType !== "touch" || e.target !== canvas()) { return; }
		if (press) { return; }
		press = { id: e.pointerId, x: e.clientX, y: e.clientY, moved: false };
		press.timer = setTimeout(function () {
			if (press && !press.moved) { breaking = true; holdMouse(0, true); }
		}, HOLD_MS);
	}

	function onViewMove(e) {
		if (!press || e.pointerId !== press.id) { return; }
		if (Math.abs(e.clientX - press.x) + Math.abs(e.clientY - press.y) > MOVE_SLOP) { press.moved = true; }
	}

	function onViewUp(e) {
		if (!press || e.pointerId !== press.id) { return; }
		clearTimeout(press.timer);
		if (breaking) { holdMouse(0, false); breaking = false; }
		else if (!press.moved && e.type === "pointerup") { holdMouse(2, true); setTimeout(function () { holdMouse(2, false); }, 60); }
		press = null;
	}

	/* ---------- editor ---------- */

	var ed = {};
	var syncing = false;

	function buildEditor() {
		var panel = T.el("div", { class: "tc-editor", role: "dialog", "aria-label": "Touch controls editor" });
		ed.panel = panel;

		var head = T.el("div", { class: "tc-ed-head" }, [
			T.el("strong", { text: "Touch controls" }),
			T.el("button", { type: "button", class: "tc-ed-x", "aria-label": "Close the editor", text: "Done",
				onclick: function () { closeEditor(); } })
		]);
		panel.appendChild(head);

		var pick = T.el("select", { "aria-label": "Choose a button" });
		pick.addEventListener("change", function () { if (!syncing && pick.value) { selectButton(pick.value); } });
		ed.pick = pick;

		var add = T.el("button", { type: "button", class: "tc-ed-btn", text: "+ Add button",
			onclick: function () { addButton(); } });
		var reset = T.el("button", { type: "button", class: "tc-ed-btn", text: "Reset layout",
			onclick: function () { resetLayout(); } });

		panel.appendChild(T.el("div", { class: "tc-ed-row" }, [
			T.el("label", { text: "Button" }), pick, add, reset
		]));

		var action = T.el("select", { "aria-label": "What the button does" });
		ACTIONS.forEach(function (entry) {
			action.appendChild(T.el("option", { value: entry[0], text: entry[1] }));
		});
		action.addEventListener("change", function () {
			var button = selected();
			if (syncing || !button || button.action === action.value) { return; }
			updateSelected({ action: action.value });
		});
		ed.action = action;
		panel.appendChild(T.el("div", { class: "tc-ed-row" }, [
			T.el("label", { text: "Does" }), action
		]));

		var preset = T.el("select", { "aria-label": "Keyboard key" });
		KEY_PRESETS.forEach(function (entry) {
			preset.appendChild(T.el("option", { value: entry[0] + "|" + entry[1], text: entry[2] }));
		});
		preset.addEventListener("change", function () {
			var button = selected();
			if (syncing || !button || !preset.value) { return; }
			var parts = preset.value.split("|");
			if (button.code === parts[0] && button.key === parts[1]) { return; }
			updateSelected({ code: parts[0], key: parts[1] });
		});
		var capture = T.el("button", { type: "button", class: "tc-ed-btn", text: "Press a key",
			onclick: function () { captureKey(capture); } });
		ed.preset = preset;
		panel.appendChild(T.el("div", { class: "tc-ed-row" }, [
			T.el("label", { text: "Key" }), preset, capture
		]));

		var text = T.el("input", { type: "text", placeholder: "/gamemode creative", "aria-label": "Chat command" });
		text.addEventListener("change", function () {
			var button = selected();
			if (syncing || !button || button.text === text.value) { return; }
			updateSelected({ text: text.value });
		});
		ed.text = text;
		panel.appendChild(T.el("div", { class: "tc-ed-row tc-ed-cmd" }, [
			T.el("label", { text: "Command" }), text
		]));

		var size = T.el("input", { type: "range", min: "50", max: "220", step: "5", "aria-label": "Button size" });
		size.addEventListener("input", function () {
			if (syncing || !selected()) { return; }
			updateSelected({ size: Number(size.value) / 100 });
			placeSelected();
		});
		ed.size = size;

		var visible = T.el("input", { type: "checkbox", id: "tc-ed-show" });
		visible.addEventListener("change", function () {
			var button = selected();
			if (syncing || !button || button.hidden === !visible.checked) { return; }
			updateSelected({ hidden: !visible.checked });
			placeSelected();
		});
		ed.visible = visible;

		var del = T.el("button", { type: "button", class: "tc-ed-btn tc-ed-del", text: "Delete",
			onclick: function () { deleteSelected(); } });

		panel.appendChild(T.el("div", { class: "tc-ed-row" }, [
			T.el("label", { text: "Size" }), size,
			T.el("label", { class: "tc-ed-check", for: "tc-ed-show" }, [visible, T.el("span", { text: "Show" })]),
			del
		]));
		panel.appendChild(T.el("p", { class: "tc-ed-hint", text: "Drag a button to move it. Drag the corner to resize. Tap Done to play." }));

		root.appendChild(panel);
	}

	function captureKey(button) {
		button.textContent = "Press a key...";
		var done = function (e) {
			e.preventDefault();
			e.stopPropagation();
			document.removeEventListener("keydown", done, true);
			button.textContent = "Press a key";
			var code = e.code || e.key;
			if (code === "Unidentified" || code === "Process") { return; }
			updateSelected({ code: code, key: e.key || code });
		};
		setTimeout(function () { document.addEventListener("keydown", done, true); }, 30);
	}

	function selectButton(id) {
		selectedId = id;
		syncEditor();
	}

	function selected() {
		for (var n = 0; n < buttons.length; n++) { if (buttons[n].id === selectedId) { return buttons[n]; } }
		return null;
	}

	function syncEditor() {
		if (!ed.panel) { return; }
		syncing = true;
		setTimeout(function () { syncing = false; }, 0);
		ed.pick.textContent = "";
		buttons.forEach(function (button) {
			ed.pick.appendChild(T.el("option", { value: button.id, text: button.label }));
		});
		var button = selected() || buttons[0];
		ed.panel.classList.toggle("tc-ed-empty", !button);
		if (!button) { return; }
		ed.pick.value = button.id;
		ed.action.value = button.action;
		var presetValue = button.code + "|" + button.key;
		var known = false;
		for (var n = 0; n < ed.preset.options.length; n++) { if (ed.preset.options[n].value === presetValue) { known = true; } }
		if (!known) {
			ed.preset.appendChild(T.el("option", { value: presetValue, text: button.code }));
		}
		ed.preset.value = presetValue;
		ed.text.value = button.text;
		ed.panel.classList.toggle("tc-ed-command", button.action === "command");
		ed.size.value = String(Math.round(button.size * 100));
		ed.visible.checked = !button.hidden;
		Object.keys(ui).forEach(function (id) {
			if (ui[id] && ui[id].classList.contains("tc-b")) {
				ui[id].classList.toggle("tc-sel", id === button.id);
			}
		});
	}

	function updateSelected(patch) {
		var button = selected();
		if (!button) { return; }
		Object.keys(patch).forEach(function (key) { button[key] = patch[key]; });
		var node = ui[button.id];
		if (node) {
			node.setAttribute("aria-label", button.label);
			if (patch.glyph || patch.action) {
				var old = node.querySelector("svg");
				if (old) { node.replaceChild(icon(button.glyph), old); }
			}
		}
		if (patch.action) { button.glyph = glyphForAction(button.action); }
		saveButtons();
		syncEditor();
	}

	function glyphForAction(action) {
		if (action === "move-forward") { return "up"; }
		if (action === "move-back") { return "down"; }
		if (action === "move-left") { return "left"; }
		if (action === "move-right") { return "right"; }
		if (action === "jump") { return "jump"; }
		if (action === "sneak-hold" || action === "sneak-toggle") { return "sneak"; }
		if (action === "attack") { return "sword"; }
		if (action === "use" || action === "pick") { return "crosshair"; }
		if (action === "command") { return "menu"; }
		if (action === "keyboard") { return "key"; }
		if (action === "chat") { return "chat"; }
		if (action === "inventory") { return "diamond"; }
		if (action === "menu") { return "menu"; }
		return "key";
	}

	function placeSelected() {
		var button = selected();
		if (!button) { return; }
		var node = ui[button.id];
		if (node) {
			node.style.left = button.x + "%";
			node.style.top = button.y + "%";
			setSize(node, button.size);
			node.style.display = button.hidden && !editing ? "none" : "";
		}
		var old = node && node.querySelector("svg");
		if (old) { node.replaceChild(icon(button.glyph), old); }
	}

	function addButton() {
		var count = buttons.length + 1;
		var button = {
			id: "custom" + Date.now().toString(36),
			label: "Key " + count,
			glyph: "key",
			action: "key-tap",
			code: "KeyE",
			key: "e",
			text: "",
			x: 50,
			y: 45,
			size: 1,
			hidden: false
		};
		buttons.push(button);
		var node = buttonElement(button);
		ui[button.id] = node;
		root.insertBefore(node, ed.panel);
		padCells.push({ el: node });
		saveButtons();
		selectButton(button.id);
	}

	function deleteSelected() {
		var button = selected();
		if (!button) { return; }
		var node = ui[button.id];
		if (node && node.parentNode) { node.parentNode.removeChild(node); }
		delete ui[button.id];
		buttons = buttons.filter(function (item) { return item.id !== button.id; });
		moveButtons = moveButtons.filter(function (item) { return item.el !== node; });
		padCells = padCells.filter(function (item) { return item.el !== node; });
		selectedId = buttons.length ? buttons[0].id : null;
		saveButtons();
		syncEditor();
	}

	function resetLayout() {
		buttons.forEach(function (button) { var node = ui[button.id]; if (node && node.parentNode) { node.parentNode.removeChild(node); } });
		buttons = defaultButtons();
		ui = { hotbar: ui.hotbar };
		moveButtons = [];
		padCells = [];
		buttons.forEach(function (button) {
			var node = buttonElement(button);
			ui[button.id] = node;
			root.insertBefore(node, ed.panel);
			if (button.action.indexOf("move-") === 0) { moveButtons.push({ el: node, direction: button.action.slice(5) }); }
			padCells.push({ el: node });
		});
		selectedId = buttons[0].id;
		saveButtons();
		syncEditor();
	}

	function openEditor() {
		if (!shown) { show(); }
		editing = true;
		releaseAll();
		root.classList.add("editing");
		root.classList.remove("playing");
		ed.panel.classList.add("open");
		document.documentElement.classList.add("tc-editing");
		if (!selectedId) { selectedId = buttons.length ? buttons[0].id : null; }
		buttons.forEach(function (button) { placeButton(button); if (ui[button.id]) { ui[button.id].style.display = button.hidden ? "none" : ""; } });
		syncEditor();
		try { localStorage.removeItem(EDIT_STORE); } catch (e) {}
	}

	function closeEditor() {
		editing = false;
		root.classList.remove("editing");
		document.documentElement.classList.remove("tc-editing");
		ed.panel.classList.remove("open");
		saveButtons();
		setPlaying(playing);
		layout();
	}

	/* ---------- playing state and show/hide ---------- */

	function setPlaying(value) {
		if (playing !== value) { releaseAll(); }
		playing = value;
		T.touchPlaying = shown && value;
		if (root) {
			root.classList.toggle("playing", value && !editing);
			root.classList.toggle("inmenu", !value);
		}
		if (T.emit) { T.emit("touchmode", value); }
	}

	var engineVisible = false, engineFound = false, statusHooked = false;

	function refreshPlaying() {
		var inWorld = typeof T.inWorld === "boolean" ? T.inWorld : true;
		var menu = typeof T.screen === "string" && T.screen && T.screen !== "-";
		if (engineFound) { setPlaying(engineVisible && inWorld && !menu); }
		else { setPlaying(inWorld && !menu && T.screen === "-"); }
	}

	function followEngineMode() {
		if (!document.querySelector) { return false; }
		var forward = document.querySelector('[aria-label="Touch controls"] > button[aria-label="Forward"]');
		if (!forward) { return false; }
		engineFound = true;
		var read = function () { engineVisible = forward.style.display !== "none"; refreshPlaying(); };
		new MutationObserver(read).observe(forward, { attributes: true, attributeFilter: ["style"] });
		read();
		return true;
	}

	var onFirstTouch = null, onMouseHide = null, modeFollowStarted = false;

	function show() {
		if (shown) { return; }
		shown = true;
		window.__minecraftTouchActive = true;
		document.documentElement.classList.add("tc-touch-on");
		if (document.pointerLockElement && document.exitPointerLock) {
			try { document.exitPointerLock(); } catch (e) {}
		}
		if (onFirstTouch) {
			document.removeEventListener("pointerdown", onFirstTouch, true);
			onFirstTouch = null;
		}
		if (!forced && !onMouseHide) {
			onMouseHide = function (e) { if (e.pointerType === "mouse") { hide(); } };
			document.addEventListener("pointerdown", onMouseHide, true);
		}
		if (!root) { build(); }
		attachWatch();
		setPlaying(playing);
		if (editOnStart || storedFlag(EDIT_STORE)) { openEditor(); }
		if (T.on && !statusHooked) {
			statusHooked = true;
			T.on("status", refreshPlaying);
		}
		if (!modeFollowStarted) {
			modeFollowStarted = true;
			var tries = 0;
			var timer = setInterval(function () {
				if (followEngineMode() || ++tries > 120) { clearInterval(timer); }
			}, 500);
			followEngineMode();
		}
	}

	function hide() {
		if (!shown || forced) { return; }
		shown = false;
		if (editing) { closeEditor(); }
		detachWatch();
		releaseAll();
		T.touchPlaying = false;
		window.__minecraftTouchActive = false;
		document.documentElement.classList.remove("tc-touch-on");
		if (onMouseHide) {
			document.removeEventListener("pointerdown", onMouseHide, true);
			onMouseHide = null;
		}
		if (!onFirstTouch) {
			onFirstTouch = function (e) { if (e.pointerType === "touch") { show(); } };
			document.addEventListener("pointerdown", onFirstTouch, true);
		}
	}

	buttons = loadButtons();
	selectedId = buttons.length ? buttons[0].id : null;

	T.ready(function () {
		if (forced) { show(); }
		else {
			onFirstTouch = function (e) { if (e.pointerType === "touch") { show(); } };
			document.addEventListener("pointerdown", onFirstTouch, true);
		}
		window.addEventListener("blur", releaseAll);
		document.addEventListener("visibilitychange", function () { if (document.hidden) { releaseAll(); } });
		window.addEventListener("resize", layout);
		window.addEventListener("orientationchange", layout);
		document.addEventListener("fullscreenchange", layout);
	});

	T.touchControls = {
		open: function () { show(); openEditor(); },
		layout: function () { if (root) { layout(); } },
		buttons: function () { return clone(buttons); }
	};
})();
