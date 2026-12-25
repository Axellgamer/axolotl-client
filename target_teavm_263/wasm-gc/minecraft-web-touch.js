// Axolotl Client touch controls, Bedrock style.
// Two thumbs: movement on the left, actions on the right. No pointer lock.

(function () {
	"use strict";

	var T = window.MinecraftWeb = window.MinecraftWeb || {};
	var forced = /[?&]touch=1(?:&|$)/.test(location.search);
	if (!forced && !(navigator.maxTouchPoints > 0)) { return; }

	var LAYOUT_KEY = "axolotl.touch.layout";
	var CUSTOM_KEY = "axolotl.touch.custom.v1";
	var HOLD_MS = 220;
	var MOVE_SLOP = 12;

	var KEYS = {
		forward: ["KeyW", "w"], back: ["KeyS", "s"], left: ["KeyA", "a"], right: ["KeyD", "d"],
		jump: ["Space", " "], sneak: ["ShiftLeft", "Shift"], sprint: ["ControlLeft", "Control"],
		inventory: ["KeyE", "e"], chat: ["KeyT", "t"], pause: ["Escape", "Escape"],
		drop: ["KeyQ", "q"], swap: ["KeyF", "f"], pick: ["KeyC", "c"]
	};
	var down = {};

	function stored(key, fallback) {
		try { var v = window.localStorage.getItem(key); return v === null ? fallback : v; } catch (e) { return fallback; }
	}
	function store(key, value) { try { window.localStorage.setItem(key, value); } catch (e) {} }

	function key(name, isDown) {
		var k = KEYS[name];
		if (!k || !!down[name] === isDown) { return; }
		down[name] = isDown;
		document.dispatchEvent(new KeyboardEvent(isDown ? "keydown" : "keyup", { code: k[0], key: k[1], bubbles: true, cancelable: true }));
	}
	function tapKey(name) { key(name, true); setTimeout(function () { key(name, false); }, 70); }

	function sendCode(code, isDown) {
		var text = "";
		if (/^Key[A-Z]$/.test(code)) { text = code.slice(3).toLowerCase(); }
		else if (/^Digit\d$/.test(code)) { text = code.slice(5); }
		else if (code === "Space") { text = " "; }
		else if (code === "Enter") { text = "Enter"; }
		else if (code === "Escape") { text = "Escape"; }
		document.dispatchEvent(new KeyboardEvent(isDown ? "keydown" : "keyup", { code: code, key: text, bubbles: true, cancelable: true }));
	}

	var canvasCache = null;
	function canvas() {
		if (canvasCache && canvasCache.isConnected) { return canvasCache; }
		canvasCache = document.getElementById("game_frame");
		return canvasCache;
	}
	function mouse(button, isDown) {
		var c = canvas();
		if (!c) { return; }
		c.dispatchEvent(new MouseEvent(isDown ? "mousedown" : "mouseup", { button: button, buttons: isDown ? 1 : 0, bubbles: true, cancelable: true }));
	}

	function el(tag, cls, text) {
		var node = document.createElement(tag);
		if (cls) { node.className = cls; }
		if (text) { node.textContent = text; }
		return node;
	}

	// Pixel icons in the gray stone style of the Bedrock touch set.
	var ARROW_UP = '<path d="M13 6h4v4h4v4h4v4h-8v10h-8V18H1v-4h4v-4h4V6z"/>';
	var ARROW_DOWN = '<path d="M9 2h8v10h4v4h-4v4h-4v4H9v-4H5v-4H1v-4h4V2z"/>';
	var ICONS = {
		blank: "",
		up: ARROW_UP,
		upTicks: ARROW_UP + '<rect x="1" y="1" width="4" height="3"/><rect x="21" y="1" width="4" height="3"/>',
		down: ARROW_DOWN,
		downTicks: ARROW_DOWN + '<rect x="1" y="22" width="4" height="3"/><rect x="21" y="22" width="4" height="3"/>',
		jump: '<path d="M13 2h6v2h-2v2h-2v2h-2v14h-6V8H5V6H3V4h2V2h2V0h2v2z" transform="translate(0 3)"/>',
		sneak: '<path d="M13 21h6v-2h-2v-2h-2v-2h-2V1H7v14H5v2H3v2h2v2h2v2h2v-2z" transform="translate(0 -1)"/>',
		sprint: '<path d="M2 5h6l6 7-6 7H2l6-7zM12 5h6l6 7-6 7h-6l6-7z"/>',
		left: '<path d="M8 4h4v4h4v4h4v4h-4v4h-4v4H8v-4H4v-4H0v-4h4V8h4z"/>',
		right: '<path d="M20 4h-4v4h-4v4H8v4h4v4h4v4h4v-4h4v-4h4v-4h-4V8h-4z"/>',
		place: '<path d="M13 1h6v2h2v2h2v2h2v12h-2v2h-2v2h-6v-2h8V9h-2V7h-2V5h-2v20h-4z"/>',
		shield: '<path d="M14 1h8v10h-2v4h-2v3h-2v2h-2v2h-2v-2H8v-2H6v-3H4V11H2V1h8v4h4z"/>',
		mount: '<path d="M2 12h4l3-4h6l2 3h3l2 4h-4v6h-4v-4h-4v4H6v-6H2z"/><path d="M16 1h4v3h2v3h-2v2h-4V6h-2V3h2z"/>',
		dismount: '<path d="M2 12h4l3-4h6l2 3h3l2 4h-4v6h-4v-4h-4v4H6v-6H2z"/><path d="M16 2h3v3h3v3h-3v3h-3V8h-3V5h3z"/>',
		horse: '<path d="M4 10h5l3-4h6l2 4h4v4h-3v7h-4v-5h-4v5H8v-7H4z"/><path d="M1 6h4v3H1z"/>',
		boat: '<path d="M1 8h8l2 4h7l2-4h6v4l-5 7H7L2 12z"/><path d="M12 1h2v7h-2zM12 1l6 5h-6z"/>',
		crosshair: '<path d="M12 2h8v6h2v12h-2v6h-8v2h-4v-2H2v-6H0V8h2V2h8V0h4zM6 6v4H4v8h2v4h4v2h4v-2h4v-4h2v-8h-2V6h-4V4h-4v2z"/>',
		hand: '<path d="M6 10h3V2h3v8h2V0h3v10h2V3h3v12h-2v5h-2v4H8v-4H5v-4H3v-5H1v-3h5z"/>',
		chat: '<path d="M1 3h26v16H11l-5 5v-5H1z"/>',
		sword: '<path d="M18 1h6v6L11 20l-3-3z"/><path d="M7 16l3 3-2 2-3-3zM3 20l3 3-2 2-3-3z"/>',
		triUp: '<path d="M14 2l10 11H4z"/>',
		triDown: '<path d="M14 21L4 10h20z"/>',
		corner: '<path d="M2 2h10v4H6v6H2zM26 22H16v-4h6v-6h4z"/>',
		jumpDrop: '<path d="M12 1h4v9h5L13 20 5 10h5V1z"/><path d="M2 22h24v3H2z"/>',
		diamond: '<path d="M14 1l13 13-13 13L1 14z"/>',
		window: '<path d="M2 4h24v20H2zM5 8v5h8V8zM16 8v5h9V8zM5 16v5h8v-5zM16 16v5h9v-5z"/>',
		zoom: '<path d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm0 5a5 5 0 1 1 0 10 5 5 0 0 1 0-10z"/>',
		flyUp: '<path d="M13 2l10 11h-6v11h-6V13H5z"/>',
		flyDown: '<path d="M13 26L3 15h6V4h6v11h6z"/>',
		leftArrow: '<path d="M22 8L10 14l12 6V8z"/><path d="M6 6h6v16H6z"/>',
		rightArrow: '<path d="M6 8l12 6-12 6V8z"/><path d="M16 6h6v16h-6z"/>'
	};
	var PALETTE = [
		["blank", "Blank"], ["up", "Up"], ["down", "Down"], ["left", "Left"], ["right", "Right"],
		["jump", "Jump"], ["sneak", "Sneak"], ["sprint", "Sprint"], ["place", "Place"],
		["sword", "Attack"], ["hand", "Hand"], ["shield", "Shield"], ["mount", "Mount"],
		["dismount", "Dismount"], ["horse", "Horse"], ["boat", "Boat"], ["crosshair", "Crosshair"],
		["chat", "Chat"], ["triUp", "Up key"], ["triDown", "Down key"], ["corner", "Corners"],
		["jumpDrop", "Jump + drop"], ["diamond", "Diamond"], ["window", "Perspective"],
		["flyUp", "Fly up"], ["flyDown", "Fly down"], ["zoom", "Zoom"], ["upTicks", "Up arrows"],
		["downTicks", "Down arrows"], ["leftArrow", "Page left"], ["rightArrow", "Page right"]
	];
	var NAMED_KEYS = [
		["Space", "Space"], ["ShiftLeft", "Shift"], ["ControlLeft", "Ctrl"], ["KeyE", "E"], ["KeyQ", "Q"],
		["KeyF", "F"], ["KeyC", "C"], ["KeyR", "R"], ["KeyX", "X"], ["KeyZ", "Z"], ["KeyG", "G"],
		["Tab", "Tab"], ["Enter", "Enter"], ["Escape", "Esc"], ["Digit1", "1"], ["Digit2", "2"]
	];

	function svgFor(icon, cls) {
		var svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
		svg.setAttribute("viewBox", "0 0 28 28");
		svg.setAttribute("shape-rendering", "crispEdges");
		svg.setAttribute("aria-hidden", "true");
		if (cls) { svg.setAttribute("class", cls); }
		var content = ICONS[icon] || "";
		if (content) { svg.innerHTML = content; }
		return svg;
	}

	function keyName(code) {
		for (var i = 0; i < NAMED_KEYS.length; i++) { if (NAMED_KEYS[i][0] === code) { return NAMED_KEYS[i][1]; } }
		if (/^Key[A-Z]$/.test(code)) { return code.slice(3); }
		if (/^Digit\d$/.test(code)) { return code.slice(5); }
		return code || "?";
	}

	var root, padZone, hotbar, layout = "dpad", custom = [], playing = false, shown = false;
	var styleInjected = false;

	function injectStyle() {
		if (styleInjected) { return; }
		styleInjected = true;
		var style = document.createElement("style");
		style.id = "bt-style";
		style.textContent = [
			"#ax-touch{--bt:clamp(46px,10.5vmin,62px);--gap:clamp(6px,1.4vmin,12px);position:fixed;inset:0;z-index:1001;pointer-events:none;",
			"-webkit-user-select:none;user-select:none;-webkit-touch-callout:none;touch-action:none;font-family:var(--mc-font,monospace)}",
			"#ax-touch *{box-sizing:border-box;-webkit-tap-highlight-color:transparent}",
			"#ax-touch .bt-layer{position:absolute;pointer-events:auto;touch-action:none}",
			"#ax-touch .bt-layer.bt-custom-layer{pointer-events:none}",
			"#ax-touch .bt-btn{position:relative;display:flex;align-items:center;justify-content:center;padding:0;margin:0;",
			"background:linear-gradient(#909090,#7b7b7b 58%,#6e6e6e);border:2px solid #262626;border-bottom-width:5px;border-radius:7px;",
			"box-shadow:inset 0 1px 0 rgba(255,255,255,.45),inset 0 -1px 0 rgba(0,0,0,.35);opacity:.92;touch-action:none;cursor:pointer}",
			"#ax-touch .bt-btn svg{width:62%;height:62%;fill:#f4f4f4;stroke:#1b1b1b;stroke-width:1.4;pointer-events:none}",
			"#ax-touch .bt-btn.on{background:linear-gradient(#6c6c6c,#5d5d5d);border-bottom-width:2px;transform:translateY(3px);opacity:1}",
			"#ax-touch .bt-btn.on svg{fill:#ffffff}",
			"#ax-touch.playing .bt-play{display:flex}#ax-touch:not(.playing) .bt-play{display:none}",
			"#ax-touch .bt-menu-only{display:flex}#ax-touch.playing .bt-menu-only{display:none}",
			"#ax-touch .bt-pad{left:max(12px,env(safe-area-inset-left));bottom:max(10px,env(safe-area-inset-bottom));",
			"display:grid;grid-template-columns:repeat(3,var(--bt));grid-template-rows:repeat(3,var(--bt));gap:var(--gap);place-content:end start}",
			"#ax-touch .bt-pad .bt-btn{width:var(--bt);height:var(--bt)}",
			"#ax-touch .bt-stick{left:max(12px,env(safe-area-inset-left));bottom:max(10px,env(safe-area-inset-bottom));width:calc(var(--bt)*2.6);height:calc(var(--bt)*2.6);",
			"border-radius:50%;background:radial-gradient(circle at 50% 45%,rgba(120,120,120,.32),rgba(70,70,70,.45));border:2px solid rgba(30,30,30,.6);display:none}",
			"#ax-touch.joy .bt-stick{display:block}#ax-touch.joy .bt-pad{display:none}",
			"#ax-touch .bt-knob{position:absolute;left:50%;top:50%;width:calc(var(--bt)*1.05);height:calc(var(--bt)*1.05);margin:calc(var(--bt)*-.525) 0 0 calc(var(--bt)*-.525);",
			"border-radius:50%;background:linear-gradient(#9a9a9a,#777);border:2px solid #262626;border-bottom-width:4px;box-shadow:inset 0 1px 0 rgba(255,255,255,.4)}",
			"#ax-touch .bt-right{right:max(12px,env(safe-area-inset-right));bottom:max(10px,env(safe-area-inset-bottom));display:grid;",
			"grid-template-columns:repeat(3,var(--bt));grid-template-rows:repeat(3,var(--bt));gap:var(--gap);place-content:end end}",
			"#ax-touch .bt-right .bt-btn{width:var(--bt);height:var(--bt)}",
			"#ax-touch .bt-big{width:calc(var(--bt)*1.28)!important;height:calc(var(--bt)*1.28)!important}",
			"#ax-touch .bt-small{width:calc(var(--bt)*.82)!important;height:calc(var(--bt)*.82)!important}",
			"#ax-touch .bt-top{top:max(8px,env(safe-area-inset-top));left:50%;transform:translateX(-50%);display:flex;gap:10px}",
			"#ax-touch .bt-top .bt-btn{width:calc(var(--bt)*.8);height:calc(var(--bt)*.8)}",
			"#ax-touch .bt-hotbar{left:50%;transform:translateX(-50%);bottom:max(2px,env(safe-area-inset-bottom));display:flex;gap:2px;background:transparent}",
			"#ax-touch .bt-slot{width:calc(var(--bt)*.55);height:calc(var(--bt)*.55);border:2px solid rgba(255,255,255,.35);border-radius:3px;background:rgba(0,0,0,.18)}",
			"#ax-touch .bt-slot.on{border-color:#fff;background:rgba(255,255,255,.3)}",
			"#ax-touch .bt-custom{position:absolute;display:flex;align-items:center;justify-content:center}",
			"#ax-touch .bt-custom .bt-lbl{position:absolute;bottom:-13px;font-size:9px;color:#eee;text-shadow:1px 1px 0 #000;pointer-events:none}",
			"#ax-touch .bt-hint{position:absolute;left:50%;top:12%;transform:translateX(-50%);max-width:80%;padding:10px 14px;border-radius:8px;",
			"background:rgba(14,14,18,.92);color:#fff;font-size:13px;text-align:center;line-height:1.35;border:1px solid rgba(255,255,255,.25)}",
			"#ax-touch .bt-modal{position:absolute;inset:auto 0 0 0;margin:auto;max-height:76%;overflow:auto;padding:14px;border-radius:12px;",
			"background:rgba(16,16,20,.97);color:#fff;border:1px solid rgba(255,255,255,.2);width:min(560px,94vw)}",
			"#ax-touch .bt-modal h3{margin:0 0 10px;font-size:15px;font-weight:650}",
			"#ax-touch .bt-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(52px,1fr));gap:8px}",
			"#ax-touch .bt-pick{width:100%;aspect-ratio:1;display:flex;align-items:center;justify-content:center;",
			"background:linear-gradient(#888,#707070);border:2px solid #262626;border-bottom-width:4px;border-radius:6px;padding:4px}",
			"#ax-touch .bt-pick svg{width:78%;height:78%;fill:#f2f2f2;stroke:#1b1b1b;stroke-width:1.2}",
			"#ax-touch .bt-row{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}",
			"#ax-touch .bt-act{appearance:none;border:1px solid rgba(255,255,255,.25);background:#262a33;color:#fff;border-radius:7px;padding:8px 12px;font:inherit;font-size:13px}",
			"#ax-touch .bt-act.primary{background:#1bd96a;color:#06130b;border-color:transparent;font-weight:700}",
			"#ax-touch .bt-act.danger{background:#5a2330;border-color:#a5454f}",
			"#ax-touch .bt-chips{display:flex;gap:6px;flex-wrap:wrap;margin-top:8px}",
			"#ax-touch .bt-chips .bt-act{padding:6px 9px;font-size:12px}",
			"#ax-touch .bt-canvas-hint{position:absolute;inset:0;pointer-events:auto}",
			"#ax-touch .bt-modal,#ax-touch .bt-hint{pointer-events:auto}",
			"#ax-touch:not(.playing) .bt-pad,#ax-touch:not(.playing) .bt-stick,#ax-touch:not(.playing) .bt-custom{display:none}",
			"#ax-touch .bt-hidden-pad{display:none}"
		].join("");
		document.head.appendChild(style);
	}

	function button(icon, label, cls) {
		var b = el("button", "bt-btn" + (cls ? " " + cls : ""));
		b.type = "button";
		b.setAttribute("aria-label", label);
		if (icon) { b.appendChild(svgFor(icon)); }
		if (label) { b.title = label; }
		return b;
	}

	function holdable(b, onDown, onUp) {
		var active = false;
		function start(e) {
			if (e.pointerType === "mouse") { return; }
			e.preventDefault();
			e.stopPropagation();
			if (active) { return; }
			active = true;
			try { b.setPointerCapture(e.pointerId); } catch (x) {}
			b.classList.add("on");
			onDown(e);
		}
		function end(e) {
			if (!active) { return; }
			active = false;
			b.classList.remove("on");
			onUp(e);
		}
		b.addEventListener("pointerdown", start);
		b.addEventListener("pointerup", end);
		b.addEventListener("pointercancel", end);
		b.addEventListener("lostpointercapture", end);
		b.addEventListener("contextmenu", function (e) { e.preventDefault(); });
	}

	function tappable(b, fn) {
		var pressed = false;
		function start(e) {
			if (e.pointerType === "mouse") { return; }
			e.preventDefault();
			e.stopPropagation();
			pressed = true;
			b.classList.add("on");
		}
		function end(e) {
			if (!pressed) { return; }
			pressed = false;
			b.classList.remove("on");
			fn(e);
		}
		b.addEventListener("pointerdown", start);
		b.addEventListener("pointerup", end);
		b.addEventListener("pointercancel", function () { pressed = false; b.classList.remove("on"); });
		b.addEventListener("contextmenu", function (e) { e.preventDefault(); });
	}

	/* ---------- movement ---------- */

	var dirPointers = {};
	function clearMove() {
		key("forward", false); key("back", false); key("left", false); key("right", false);
		if (padZone) {
			var on = padZone.querySelectorAll(".bt-btn.on");
			for (var i = 0; i < on.length; i++) { on[i].classList.remove("on"); }
		}
	}
	function applyDirs(dirs) {
		key("forward", dirs.forward); key("back", dirs.back); key("left", dirs.left); key("right", dirs.right);
	}

	function buildPad() {
		var pad = el("div", "bt-layer bt-pad");
		var cells = [
			null, ["up", "Forward", "forward"], null,
			["left", "Left", "left"], null, ["right", "Right", "right"],
			null, ["down", "Back", "back"], null
		];
		cells.forEach(function (cell) {
			if (!cell) { pad.appendChild(el("span")); return; }
			var b = button(cell[0] === "up" ? "up" : cell[0] === "down" ? "down" : cell[0] === "left" ? "left" : "right", cell[1]);
			b.style.width = "var(--bt)"; b.style.height = "var(--bt)";
			b.dataset.dir = cell[2];
			function on(e) { e.preventDefault(); e.stopPropagation(); e.stopImmediatePropagation(); }
			b.addEventListener("pointerdown", function (e) {
				if (e.pointerType === "mouse") { return; }
				on(e);
				dirPointers[e.pointerId] = cell[2];
				b.classList.add("on");
				applyHeld();
			});
			function up(e) {
				if (!dirPointers[e.pointerId]) { return; }
				delete dirPointers[e.pointerId];
				b.classList.remove("on");
				applyHeld();
			}
			["pointerup", "pointercancel", "lostpointercapture"].forEach(function (type) { b.addEventListener(type, up); });
			b.addEventListener("contextmenu", function (e) { e.preventDefault(); });
			pad.appendChild(b);
		});
		padZone = pad;
		root.appendChild(pad);
	}

	function applyHeld() {
		var dirs = { forward: false, back: false, left: false, right: false };
		Object.keys(dirPointers).forEach(function (id) { dirs[dirPointers[id]] = true; });
		applyDirs(dirs);
	}

	var stickFinger = null, stickRect = null, knobX = 0, knobY = 0;
	function buildStick() {
		var stick = el("div", "bt-layer bt-stick");
		var knob = el("div", "bt-knob");
		stick.appendChild(knob);
		stickRect = null;
		function reset() {
			stickFinger = null; knobX = 0; knobY = 0;
			knob.style.transform = "";
			applyDirs({ forward: false, back: false, left: false, right: false });
		}
		function move(e) {
			if (e.pointerId !== stickFinger) { return; }
			e.preventDefault();
			var r = stickRect || (stickRect = stick.getBoundingClientRect());
			var dx = e.clientX - (r.left + r.width / 2);
			var dy = e.clientY - (r.top + r.height / 2);
			var max = r.width / 2;
			var len = Math.sqrt(dx * dx + dy * dy) || 1;
			var k = Math.min(1, len / max);
			var ux = dx / len * k, uy = dy / len * k;
			knobX = ux * max * .62; knobY = uy * max * .62;
			knob.style.transform = "translate(" + knobX + "px," + knobY + "px)";
			var dead = 0.22;
			applyDirs({
				forward: uy < -dead,
				back: uy > dead,
				left: ux < -dead,
				right: ux > dead
			});
		}
		stick.addEventListener("pointerdown", function (e) {
			if (e.pointerType === "mouse" || stickFinger !== null) { return; }
			e.preventDefault();
			e.stopPropagation();
			stickFinger = e.pointerId;
			stickRect = stick.getBoundingClientRect();
			try { stick.setPointerCapture(e.pointerId); } catch (x) {}
			move(e);
		});
		stick.addEventListener("pointermove", move);
		["pointerup", "pointercancel", "lostpointercapture"].forEach(function (type) {
			stick.addEventListener(type, function (e) { if (e.pointerId === stickFinger) { reset(); } });
		});
		stick.addEventListener("contextmenu", function (e) { e.preventDefault(); });
		root.appendChild(stick);
		root.__btResetStick = reset;
	}

	/* ---------- action buttons ---------- */

	var attackHeld = false, placeHeld = false;
	function buildRight() {
		var grid = el("div", "bt-layer bt-right bt-play");
		// 3x3: [sneak][ ][sprint] / [place][ ][inv] / [attack][jump][+]
		var cells = [
			["sneak", "Sneak", "bt-small"], null, ["sprint", "Sprint", "bt-small"],
			["hand", "Place block", ""], null, ["inventory", "Inventory", "bt-small"],
			["sword", "Attack", ""], ["jump", "Jump", "bt-big"], ["plus", "Add custom control", "bt-small"]
		];
		cells.forEach(function (cell) {
			if (!cell) { grid.appendChild(el("span")); return; }
			if (cell[0] === "plus") {
				var add = button("blank", "Add custom control", "bt-small bt-add");
				add.textContent = "+";
				add.style.cssText = "font-size:27px;font-weight:700;color:#f4f4f4;text-shadow:1px 1px 0 #1b1b1b,0 0 2px #1b1b1b";
				tappable(add, function () { openEditor(); });
				grid.appendChild(add);
				return;
			}
			var b = button(cell[0], cell[1], cell[2]);
			if (cell[0] === "sneak") {
				holdable(b, function () { key("sneak", true); }, function () { key("sneak", false); });
			} else if (cell[0] === "sprint") {
				tappable(b, function () { key("sprint", !down.sprint); b.classList.toggle("on", !!down.sprint); });
			} else if (cell[0] === "inventory") {
				tappable(b, function () { tapKey("inventory"); });
			} else if (cell[0] === "jump") {
				holdable(b, function () { key("jump", true); }, function () { key("jump", false); });
			} else if (cell[0] === "sword") {
				holdable(b, function () { attackHeld = true; mouse(0, true); }, function () { attackHeld = false; mouse(0, false); });
			} else if (cell[0] === "hand") {
				holdable(b, function () { placeHeld = true; mouse(2, true); }, function () { placeHeld = false; setTimeout(function () { mouse(2, false); }, 40); });
			}
			grid.appendChild(b);
		});
		root.appendChild(grid);
	}

	function buildTop() {
		var top = el("div", "bt-layer bt-top bt-play");
		var pause = button("pause", "Pause or back");
		var chat = button("chat", "Chat");
		var swap = button("window", "Change perspective");
		tappable(pause, function () { tapKey("pause"); });
		tappable(chat, function () { tapKey("chat"); T.openKeyboard && T.openKeyboard(true); });
		tappable(swap, function () { tapKey("pick"); });
		top.appendChild(pause); top.appendChild(chat); top.appendChild(swap);
		root.appendChild(top);
		var kb = button("hand", "Keyboard", "bt-menu-only");
		kb.style.position = "absolute";
		kb.style.left = "max(12px,env(safe-area-inset-left))";
		kb.style.bottom = "max(12px,env(safe-area-inset-bottom))";
		tappable(kb, function () { T.openKeyboard && T.openKeyboard(false); });
		root.appendChild(kb);
	}

	/* ---------- hotbar ---------- */

	function buildHotbar() {
		hotbar = el("div", "bt-layer bt-hotbar bt-play");
		for (var i = 0; i < 9; i++) {
			(function (slot) {
				var cell = el("div", "bt-slot");
				hotbar.appendChild(cell);
			})(i);
		}
		hotbar.addEventListener("pointerdown", function (e) {
			if (e.pointerType === "mouse") { return; }
			e.preventDefault();
			e.stopPropagation();
			var r = hotbar.getBoundingClientRect();
			var slot = Math.max(0, Math.min(8, Math.floor((e.clientX - r.left) / (r.width / 9))));
			var code = "Digit" + (slot + 1);
			sendCode(code, true); sendCode(code, false);
			var cells = hotbar.children;
			for (var i = 0; i < cells.length; i++) { cells[i].classList.toggle("on", i === slot); }
		});
		root.appendChild(hotbar);
	}

	/* ---------- custom controls ---------- */

	function loadCustom() {
		try {
			var raw = JSON.parse(stored(CUSTOM_KEY, "[]"));
			custom = Array.isArray(raw) ? raw.filter(function (b) { return b && b.icon && b.code; }) : [];
		} catch (e) { custom = []; }
	}
	function saveCustom() { store(CUSTOM_KEY, JSON.stringify(custom)); }

	var customLayer = null;
	function renderCustom() {
		if (!customLayer) { customLayer = el("div", "bt-layer bt-custom-layer"); customLayer.style.inset = "0"; root.appendChild(customLayer); }
		customLayer.innerHTML = "";
		custom.forEach(function (item, index) {
			var b = button(item.icon, item.label || keyName(item.code), "bt-custom");
			b.style.left = item.x + "%";
			b.style.top = item.y + "%";
			b.style.width = "calc(var(--bt)*.95)";
			b.style.height = "calc(var(--bt)*.95)";
			var released = null;
			holdable(b, function () {
				sendCode(item.code, true);
				released = setTimeout(function () { released = null; }, 220);
			}, function () { sendCode(item.code, false); });
			var pressTimer = null;
			b.addEventListener("pointerdown", function () {
				pressTimer = setTimeout(function () { openItemMenu(index); }, 620);
			});
			["pointerup", "pointercancel", "lostpointercapture"].forEach(function (type) {
				b.addEventListener(type, function () { clearTimeout(pressTimer); });
			});
			var lbl = el("span", "bt-lbl", keyName(item.code));
			b.appendChild(lbl);
			customLayer.appendChild(b);
		});
	}

	var openEditor = function () {};
	var openItemMenu = function () {};

	function buildEditor() {
		var modal = null, hint = null, placing = null, pickedIcon = null, bindListener = null;

		function stopBind() {
			if (bindListener) { document.removeEventListener("keydown", bindListener, true); bindListener = null; }
		}

		function close() {
			if (modal) { modal.remove(); modal = null; }
			if (hint) { hint.remove(); hint = null; }
			if (root.__btPlaceLayer) { root.__btPlaceLayer.remove(); root.__btPlaceLayer = null; }
			placing = null;
			stopBind();
		}

		function iconGrid(onPick) {
			var grid = el("div", "bt-grid");
			PALETTE.forEach(function (entry) {
				var b = el("button", "bt-pick");
				b.type = "button";
				b.title = entry[1];
				b.setAttribute("aria-label", entry[1]);
				b.appendChild(svgFor(entry[0]));
				tappable(b, function () { onPick(entry[0]); });
				grid.appendChild(b);
			});
			return grid;
		}

		function keyCapture(after) {
			var box = el("div", "bt-modal");
			box.appendChild(el("h3", null, "Press a PC key for this button"));
			box.appendChild(el("div", null, "Use a keyboard, or pick one below."));
			var chips = el("div", "bt-chips");
			NAMED_KEYS.forEach(function (pair) {
				var chip = el("button", "bt-act", pair[1]);
				chip.type = "button";
				tappable(chip, function () { stopBind(); box.remove(); after(pair[0]); });
				chips.appendChild(chip);
			});
			box.appendChild(chips);
			var row = el("div", "bt-row");
			var cancel = el("button", "bt-act", "Cancel");
			cancel.type = "button";
			tappable(cancel, function () { stopBind(); box.remove(); });
			row.appendChild(cancel);
			box.appendChild(row);
			root.appendChild(box);
			modal = box;
			bindListener = function (e) {
				if (!e.code || e.code === "Escape") { stopBind(); box.remove(); return; }
				e.preventDefault();
				e.stopPropagation();
				stopBind();
				box.remove();
				after(e.code);
			};
			document.addEventListener("keydown", bindListener, true);
		}

		openEditor = function () {
			close();
			var box = el("div", "bt-modal");
			box.appendChild(el("h3", null, "New custom control"));
			box.appendChild(el("div", null, "Pick an icon. Then tap where you want the button."));
			box.appendChild(iconGrid(function (icon) {
				pickedIcon = icon;
				box.remove();
				aimPosition(icon);
			}));
			var row = el("div", "bt-row");
			var more = el("button", "bt-act", "Choose your own PC key later");
			more.type = "button";
			tappable(more, function () {});
			var cancel = el("button", "bt-act danger", "Cancel");
			cancel.type = "button";
			tappable(cancel, close);
			row.appendChild(cancel);
			box.appendChild(row);
			root.appendChild(box);
			modal = box;
		};

		function aimPosition(icon) {
			if (hint) { hint.remove(); }
			hint = el("div", "bt-hint", "Tap where the button goes. Tap the X to cancel.");
			root.appendChild(hint);
			var cancel = el("button", "bt-btn bt-small", "×");
			cancel.type = "button";
			cancel.setAttribute("aria-label", "Cancel");
			cancel.style.position = "absolute";
			cancel.style.right = "16px";
			cancel.style.top = "16px";
			tappable(cancel, close);
			root.appendChild(cancel);
			modal = cancel;
			var layer = el("div", "bt-canvas-hint");
			layer.style.pointerEvents = "auto";
			root.appendChild(layer);
			root.__btPlaceLayer = layer;
			layer.addEventListener("pointerdown", function (e) {
				if (e.pointerType === "mouse") { return; }
				e.preventDefault();
				e.stopPropagation();
				layer.remove();
				root.__btPlaceLayer = null;
				var rect = root.getBoundingClientRect();
				var x = Math.max(2, Math.min(96, (e.clientX - rect.left) / rect.width * 100));
				var y = Math.max(4, Math.min(94, (e.clientY - rect.top) / rect.height * 100));
				keyCapture(function (code) {
					custom.push({ icon: icon, code: code, x: Math.round(x * 10) / 10, y: Math.round(y * 10) / 10 });
					saveCustom();
					renderCustom();
					if (hint) { hint.remove(); hint = null; }
					if (cancel.parentNode) { cancel.remove(); }
					modal = null;
				});
			});
		}

		openItemMenu = function (index) {
			close();
			var item = custom[index];
			if (!item) { return; }
			var box = el("div", "bt-modal");
			box.appendChild(el("h3", null, "Custom control: " + (item.label || keyName(item.code))));
			box.appendChild(el("div", null, "Bound to " + keyName(item.code) + ". Long lists of keys are fine; use the same key the mod uses."));
			var row = el("div", "bt-row");
			var moveBtn = el("button", "bt-act", "Move");
			moveBtn.type = "button";
			tappable(moveBtn, function () {
				box.remove(); modal = null;
				var h = el("div", "bt-hint", "Tap the new place for this button.");
				root.appendChild(h); hint = h;
				var layer = el("div", "bt-canvas-hint");
				root.appendChild(layer);
				layer.addEventListener("pointerdown", function (e) {
					if (e.pointerType === "mouse") { return; }
					e.preventDefault(); e.stopPropagation();
					layer.remove(); h.remove(); hint = null;
					var r = root.getBoundingClientRect();
					item.x = Math.round(Math.max(2, Math.min(96, (e.clientX - r.left) / r.width * 100)) * 10) / 10;
					item.y = Math.round(Math.max(4, Math.min(94, (e.clientY - r.top) / r.height * 100)) * 10) / 10;
					saveCustom(); renderCustom();
				});
			});
			var keyBtn = el("button", "bt-act", "Change key");
			keyBtn.type = "button";
			tappable(keyBtn, function () {
				box.remove(); modal = null;
				keyCapture(function (code) { item.code = code; saveCustom(); renderCustom(); });
			});
			var del = el("button", "bt-act danger", "Delete");
			del.type = "button";
			tappable(del, function () {
				custom.splice(index, 1);
				saveCustom(); renderCustom(); box.remove(); modal = null;
			});
			var cancel = el("button", "bt-act", "Done");
			cancel.type = "button";
			tappable(cancel, function () { box.remove(); modal = null; });
			row.appendChild(moveBtn); row.appendChild(keyBtn); row.appendChild(del); row.appendChild(cancel);
			box.appendChild(row);
			root.appendChild(box);
			modal = box;
		};

		root.__btCloseEditor = close;
	}

	/* ---------- layout and lifecycle ---------- */

	function readLayout() {
		var value = stored(LAYOUT_KEY, "dpad");
		return value === "joystick" ? "joystick" : "dpad";
	}

	function applyLayout() {
		layout = readLayout();
		if (!root) { return; }
		root.classList.toggle("joy", layout === "joystick");
	}

	function build() {
		injectStyle();
		root = el("div", "bt-root");
		root.id = "ax-touch";
		root.setAttribute("aria-label", "Bedrock touch controls");
		document.body.appendChild(root);
		root.setAttribute("data-layout", layout);
		buildPad();
		buildStick();
		buildRight();
		buildTop();
		buildHotbar();
		buildEditor();
		loadCustom();
		renderCustom();
		applyLayout();
		sizeHotbar();
		setPlaying(playing);
	}

	var lastW = -1, lastH = -1, lastUnit = -1;
	function sizeHotbar() {
		if (!hotbar) { return; }
		var c = canvas();
		if (!c) { return; }
		var w = c.clientWidth, h = c.clientHeight;
		var unit = T.guiUnit ? T.guiUnit(w, h) : 2;
		if (w === lastW && h === lastH && unit === lastUnit) { return; }
		lastW = w; lastH = h; lastUnit = unit;
		var slot = Math.max(26, Math.min(46, 20 * unit));
		hotbar.style.width = (slot * 9 + 16) + "px";
		for (var i = 0; i < hotbar.children.length; i++) {
			hotbar.children[i].style.width = slot + "px";
			hotbar.children[i].style.height = slot + "px";
		}
	}

	function releaseAll() {
		clearMove();
		if (root && root.__btResetStick) { root.__btResetStick(); }
		dirPointers = {};
		Object.keys(down).forEach(function (name) { if (down[name]) { key(name, false); } });
		if (attackHeld) { attackHeld = false; mouse(0, false); }
		if (placeHeld) { placeHeld = false; mouse(2, false); }
	}

	function setPlaying(value) {
		if (playing !== value) { releaseAll(); }
		playing = value;
		T.touchPlaying = shown && value;
		if (root) { root.classList.toggle("playing", value); }
		guardPointerLock(value);
		T.emit && T.emit("touchmode", value);
	}

	var nativeLock = null;
	function guardPointerLock(on) {
		if (!Element.prototype.requestPointerLock) { return; }
		if (on && !nativeLock) {
			nativeLock = Element.prototype.requestPointerLock;
			Element.prototype.requestPointerLock = function () { return Promise.resolve(); };
		} else if (!on && nativeLock) {
			Element.prototype.requestPointerLock = nativeLock;
			nativeLock = null;
		}
	}

	/* ---------- look on the game view, no mouse lock ---------- */

	var breaking = false, press = null;
	var viewDown = null, viewMove = null, viewEnd = null;

	function attachView() {
		if (viewDown) { return; }
		viewDown = function (e) {
			if (!playing || !shown || e.pointerType !== "touch") { return; }
			if (root && root.contains(e.target)) { return; }
			if (press) { return; }
			press = { id: e.pointerId, x: e.clientX, y: e.clientY, moved: false, timer: null };
			press.timer = setTimeout(function () {
				if (press && !press.moved) { breaking = true; mouse(0, true); }
			}, HOLD_MS);
		};
		viewMove = function (e) {
			if (!press || e.pointerId !== press.id) { return; }
			if (Math.abs(e.clientX - press.x) + Math.abs(e.clientY - press.y) > MOVE_SLOP) { press.moved = true; }
		};
		viewEnd = function (e) {
			if (!press || e.pointerId !== press.id) { return; }
			clearTimeout(press.timer);
			if (breaking) { mouse(0, false); breaking = false; }
			else if (!press.moved && e.type === "pointerup") { mouse(2, true); setTimeout(function () { mouse(2, false); }, 60); }
			press = null;
		};
		document.addEventListener("pointerdown", viewDown, { capture: true });
		document.addEventListener("pointermove", viewMove, { capture: true });
		document.addEventListener("pointerup", viewEnd, { capture: true });
		document.addEventListener("pointercancel", viewEnd, { capture: true });
	}

	function detachView() {
		if (!viewDown) { return; }
		document.removeEventListener("pointerdown", viewDown, true);
		document.removeEventListener("pointermove", viewMove, true);
		document.removeEventListener("pointerup", viewEnd, true);
		document.removeEventListener("pointercancel", viewEnd, true);
		viewDown = viewMove = viewEnd = null;
		releaseAll();
	}

	/* ---------- show and hide ---------- */

	function hide() {
		if (!shown || forced) { return; }
		shown = false;
		detachView();
		releaseAll();
		T.touchPlaying = false;
		document.documentElement.classList.remove("ax-touch-on");
		document.removeEventListener("pointerdown", onFirstTouch, true);
		onFirstTouch = null;
		document.addEventListener("pointerdown", onFirstTouch = function (e) { if (e.pointerType === "touch") { show(); } }, true);
	}

	function show() {
		if (shown) { return; }
		shown = true;
		if (onFirstTouch) {
			document.removeEventListener("pointerdown", onFirstTouch, true);
			onFirstTouch = null;
		}
		document.documentElement.classList.add("ax-touch-on");
		if (!root) { build(); }
		applyLayout();
		renderCustom();
		attachView();
		T.touchPlaying = shown && playing;
		if (!modeFollowStarted) {
			modeFollowStarted = true;
			if (!followEngineMode()) {
				var tries = 0, timer = setInterval(function () {
					if (followEngineMode()) { clearInterval(timer); }
					else if (++tries > 120) { clearInterval(timer); }
				}, 500);
			}
		}
	}

	function followEngineMode() {
		var forward = document.querySelector('[aria-label="Touch controls"] > button[aria-label="Forward"]');
		if (!forward) { return false; }
		var read = function () { setPlaying(forward.style.display !== "none"); };
		new MutationObserver(read).observe(forward, { attributes: true, attributeFilter: ["style"] });
		read();
		return true;
	}

	var onFirstTouch = null, modeFollowStarted = false;

	T.on && T.on("status", function () { if (root) { sizeHotbar(); } });

	T.ready(function () {
		buildEmptyListeners();
		if (forced) { show(); }
		else { document.addEventListener("pointerdown", onFirstTouch = function (e) { if (e.pointerType === "touch") { show(); } }, true); }
		window.addEventListener("resize", function () { if (root) { sizeHotbar(); } });
		window.addEventListener("blur", releaseAll);
		document.addEventListener("visibilitychange", function () { if (document.hidden) { releaseAll(); } });
		window.addEventListener("storage", function (e) {
			if (e.key === LAYOUT_KEY) { applyLayout(); }
			if (e.key === CUSTOM_KEY) { loadCustom(); renderCustom(); }
		});
		document.addEventListener("contextmenu", function (e) {
			if (root && root.contains(e.target)) { e.preventDefault(); }
		});
		var style = document.createElement("style");
		style.textContent = '#game_frame{touch-action:none!important}html.ax-touch-on,html.ax-touch-on body{overscroll-behavior:none;-webkit-user-select:none;user-select:none;touch-action:none}';
		document.head.appendChild(style);
	});

	function buildEmptyListeners() {
		// Touch screens must not translate, pinch or select while the pad is up.
		document.addEventListener("gesturestart", function (e) { e.preventDefault(); }, { passive: false });
		document.addEventListener("dblclick", function (e) { if (shown) { e.preventDefault(); } }, { passive: false });
	}
})();
