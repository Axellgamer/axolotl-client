// Axolotl Client title-screen layout model, storage and store upload.

package net.minecraft.client.web;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import net.minecraft.client.gui.components.AbstractWidget;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.events.GuiEventListener;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import org.teavm.jso.JSBody;
import org.teavm.jso.JSFunctor;
import org.teavm.jso.JSObject;

/**
 * A FancyMenu-style layout for the Axolotl title screen.
 *
 * <p>Coordinates are fractions of the screen (0..1) so the layout works at any window size. The
 * layout is saved in browser localStorage under {@link #STORAGE_KEY}. The launcher Store page
 * reads the same key and can apply a downloaded layout.
 */
public final class AxolotlLayout {
	public static final String STORAGE_KEY = "axolotl.layout";
	public static final int SCHEMA = 1;

	public static final String[] COLORS = {
		"#ffffff", "#000000", "#1de9b6", "#7ad7f0", "#ffd166",
		"#ff6b6b", "#c792ea", "#9ee89e", "#f2f2f2", "#8f8a8a"
	};
	public static final String[] ANIMATIONS = { "none", "float", "pulse", "sway" };
	public static final String[] ACTIONS = {
		"none", "options", "mods", "shaders", "relays", "profile", "customize", "quit", "url"
	};

	private static final String[][] DEFAULT_BUTTONS = {
		{ "singleplayer", "Singleplayer" },
		{ "multiplayer", "Multiplayer" },
		{ "realms", "Minecraft Realms" },
		{ "edit_profile", "Edit Profile" },
		{ "options", "Options" },
		{ "mods", "Mods" },
		{ "shaders", "Shaders" },
		{ "customize", "Customize" },
		{ "relays", "Relays" },
		{ "quit", "Quit" }
	};

	/** Button ids that mean the same thing but carry a different label in each screen. */
	private static final String[][] LABEL_ALIASES = {
		{ "singleplayer", "singleplayer" },
		{ "multiplayer", "multiplayer" },
		{ "realms", "minecraft realms" },
		{ "realms", "realms" },
		{ "edit_profile", "edit profile" },
		{ "edit_profile", "profile" },
		{ "options", "options" },
		{ "quit", "quit" },
		{ "quit", "quit game" }
	};

	private static AxolotlLayout cached;
	private static String cachedRaw = "";
	private static AxolotlLayout template;

	public String name = "My Layout";
	public String author = "";
	public String description = "";
	public Bg background = new Bg();
	public Title title = new Title();
	public final List<Btn> buttons = new ArrayList<>();
	public final List<Elem> elements = new ArrayList<>();

	public static final class Bg {
		public String style = "default";
		public String color1 = "#0a1428";
		public String color2 = "#1b5e7a";
	}

	public static final class Title {
		public String text = "Axolotl Client";
		public float x = 0.5F;
		public float y = 0.30F;
		public String color = "#ffffff";
		public boolean show = false;
		public boolean showLogo = true;
		public float logoX = 0.5F;
		public float logoY = 0.14F;
		public float logoWidth = 0.34F;
	}

	public static final class Btn {
		public String id = "";
		public String label = "Button";
		public float x = 0.5F;
		public float y = 0.5F;
		public float w = 0.208F;
		public float h = 0.04F;
		public boolean visible = true;
		public boolean custom = false;
		public String action = "none";
		public String value = "";

		public String displayLabel() {
			return this.label == null || this.label.isEmpty() ? "Button" : this.label;
		}
	}

	public static final class Elem {
		public String id = "";
		public String type = "text";
		public String text = "Text";
		public String image = "logo";
		public float x = 0.5F;
		public float y = 0.5F;
		public float w = 0.22F;
		public float h = 0.08F;
		public String color = "#ffffff";
		public int size = 12;
		public boolean visible = true;
		public String animation = "none";
		public float rotate = 0.0F;
	}

	private AxolotlLayout() {
	}

	public AxolotlLayout copy() {
		AxolotlLayout out = new AxolotlLayout();
		out.name = this.name;
		out.author = this.author;
		out.description = this.description;
		out.background.style = this.background.style;
		out.background.color1 = this.background.color1;
		out.background.color2 = this.background.color2;
		out.title.text = this.title.text;
		out.title.x = this.title.x;
		out.title.y = this.title.y;
		out.title.color = this.title.color;
		out.title.show = this.title.show;
		out.title.showLogo = this.title.showLogo;
		out.title.logoX = this.title.logoX;
		out.title.logoY = this.title.logoY;
		out.title.logoWidth = this.title.logoWidth;
		for (int i = 0; i < this.buttons.size(); i++) {
			Btn b = this.buttons.get(i);
			Btn n = new Btn();
			n.id = b.id;
			n.label = b.label;
			n.x = b.x;
			n.y = b.y;
			n.w = b.w;
			n.h = b.h;
			n.visible = b.visible;
			n.custom = b.custom;
			n.action = b.action;
			n.value = b.value;
			out.buttons.add(n);
		}
		for (int i = 0; i < this.elements.size(); i++) {
			Elem e = this.elements.get(i);
			Elem n = new Elem();
			n.id = e.id;
			n.type = e.type;
			n.text = e.text;
			n.image = e.image;
			n.x = e.x;
			n.y = e.y;
			n.w = e.w;
			n.h = e.h;
			n.color = e.color;
			n.size = e.size;
			n.visible = e.visible;
			n.animation = e.animation;
			n.rotate = e.rotate;
			out.elements.add(n);
		}
		return out;
	}

	public Btn findButton(final String id) {
		for (int i = 0; i < this.buttons.size(); i++) {
			if (id.equals(this.buttons.get(i).id)) {
				return this.buttons.get(i);
			}
		}
		return null;
	}

	public Elem findElement(final String id) {
		for (int i = 0; i < this.elements.size(); i++) {
			if (id.equals(this.elements.get(i).id)) {
				return this.elements.get(i);
			}
		}
		return null;
	}

	/* ---------- JSON ---------- */

	public JsonObject toJson() {
		JsonObject root = new JsonObject();
		root.addProperty("schema", SCHEMA);
		root.addProperty("name", this.name == null ? "" : this.name);
		root.addProperty("author", this.author == null ? "" : this.author);
		root.addProperty("description", this.description == null ? "" : this.description);

		JsonObject bg = new JsonObject();
		bg.addProperty("style", this.background.style);
		bg.addProperty("color1", this.background.color1);
		bg.addProperty("color2", this.background.color2);
		root.add("background", bg);

		JsonObject t = new JsonObject();
		t.addProperty("text", this.title.text);
		t.addProperty("x", round4(this.title.x));
		t.addProperty("y", round4(this.title.y));
		t.addProperty("color", this.title.color);
		t.addProperty("show", this.title.show);
		t.addProperty("showLogo", this.title.showLogo);
		t.addProperty("logoX", round4(this.title.logoX));
		t.addProperty("logoY", round4(this.title.logoY));
		t.addProperty("logoWidth", round4(this.title.logoWidth));
		root.add("title", t);

		JsonArray arr = new JsonArray();
		for (int i = 0; i < this.buttons.size(); i++) {
			Btn b = this.buttons.get(i);
			JsonObject o = new JsonObject();
			o.addProperty("id", b.id);
			o.addProperty("label", b.label);
			o.addProperty("x", round4(b.x));
			o.addProperty("y", round4(b.y));
			o.addProperty("w", round4(b.w));
			o.addProperty("h", round4(b.h));
			o.addProperty("visible", b.visible);
			o.addProperty("custom", b.custom);
			o.addProperty("action", b.action);
			o.addProperty("value", b.value);
			arr.add(o);
		}
		root.add("buttons", arr);

		JsonArray els = new JsonArray();
		for (int i = 0; i < this.elements.size(); i++) {
			Elem e = this.elements.get(i);
			JsonObject o = new JsonObject();
			o.addProperty("id", e.id);
			o.addProperty("type", e.type);
			o.addProperty("text", e.text);
			o.addProperty("image", e.image);
			o.addProperty("x", round4(e.x));
			o.addProperty("y", round4(e.y));
			o.addProperty("w", round4(e.w));
			o.addProperty("h", round4(e.h));
			o.addProperty("color", e.color);
			o.addProperty("size", e.size);
			o.addProperty("visible", e.visible);
			o.addProperty("animation", e.animation);
			o.addProperty("rotate", round4(e.rotate));
			els.add(o);
		}
		root.add("elements", els);
		return root;
	}

	public static AxolotlLayout fromJson(final String raw) {
		if (raw == null || raw.isEmpty()) {
			return null;
		}
		try {
			JsonElement parsed = JsonParser.parseString(raw);
			if (!parsed.isJsonObject()) {
				return null;
			}
			JsonObject root = parsed.getAsJsonObject();
			AxolotlLayout out = new AxolotlLayout();
			out.name = clean(str(root, "name", "My Layout"), 48);
			if (out.name.isEmpty()) {
				out.name = "My Layout";
			}
			out.author = clean(str(root, "author", ""), 32);
			out.description = clean(str(root, "description", ""), 200);

			JsonObject bg = obj(root, "background");
			if (bg != null) {
				String style = str(bg, "style", "default");
				out.background.style = "solid".equals(style) || "gradient".equals(style) ? style : "default";
				out.background.color1 = color(str(bg, "color1", "#0a1428"), "#0a1428");
				out.background.color2 = color(str(bg, "color2", "#1b5e7a"), "#1b5e7a");
			}
			JsonObject t = obj(root, "title");
			if (t != null) {
				out.title.text = clean(str(t, "text", "Axolotl Client"), 64);
				out.title.x = frac(num(t, "x", 0.5F));
				out.title.y = frac(num(t, "y", 0.30F));
				out.title.color = color(str(t, "color", "#ffffff"), "#ffffff");
				out.title.show = bool(t, "show", false);
				out.title.showLogo = bool(t, "showLogo", true);
				out.title.logoX = frac(num(t, "logoX", 0.5F));
				out.title.logoY = frac(num(t, "logoY", 0.14F));
				out.title.logoWidth = clamp(num(t, "logoWidth", 0.34F), 0.05F, 1.0F);
			}

			JsonArray arr = array(root, "buttons");
			if (arr != null) {
				for (int i = 0; i < arr.size() && out.buttons.size() < 64; i++) {
					if (!arr.get(i).isJsonObject()) {
						continue;
					}
					JsonObject o = arr.get(i).getAsJsonObject();
					Btn b = new Btn();
					b.id = clean(str(o, "id", ""), 40);
					if (b.id.isEmpty()) {
						b.id = "b" + i;
					}
					b.label = clean(str(o, "label", "Button"), 32);
					b.x = frac(num(o, "x", 0.5F));
					b.y = frac(num(o, "y", 0.5F));
					b.w = clamp(num(o, "w", 0.208F), 0.02F, 1.0F);
					b.h = clamp(num(o, "h", 0.04F), 0.015F, 0.5F);
					b.visible = bool(o, "visible", true);
					b.custom = bool(o, "custom", false);
					String action = str(o, "action", "none");
					b.action = validAction(action);
					b.value = clean(str(o, "value", ""), 200);
					out.buttons.add(b);
				}
			}

			JsonArray els = array(root, "elements");
			if (els != null) {
				for (int i = 0; i < els.size() && out.elements.size() < 64; i++) {
					if (!els.get(i).isJsonObject()) {
						continue;
					}
					JsonObject o = els.get(i).getAsJsonObject();
					Elem e = new Elem();
					e.id = clean(str(o, "id", ""), 40);
					if (e.id.isEmpty()) {
						e.id = "e" + i;
					}
					String type = str(o, "type", "text");
					e.type = "image".equals(type) || "rect".equals(type) ? type : "text";
					e.text = clean(str(o, "text", "Text"), 64);
					String image = str(o, "image", "logo");
					e.image = "icon".equals(image) ? "icon" : "logo";
					e.x = frac(num(o, "x", 0.5F));
					e.y = frac(num(o, "y", 0.5F));
					e.w = clamp(num(o, "w", 0.22F), 0.02F, 1.0F);
					e.h = clamp(num(o, "h", 0.08F), 0.015F, 1.0F);
					e.color = color(str(o, "color", "#ffffff"), "#ffffff");
					e.size = (int) clamp(num(o, "size", 12.0F), 8.0F, 32.0F);
					e.visible = bool(o, "visible", true);
					e.animation = validAnimation(str(o, "animation", "none"));
					e.rotate = clamp(num(o, "rotate", 0.0F), -180.0F, 180.0F);
					out.elements.add(e);
				}
			}
			return out;
		} catch (Throwable ignored) {
			return null;
		}
	}

	/* ---------- saved layout ---------- */

	public static AxolotlLayout saved() {
		String raw = jsGet(STORAGE_KEY);
		if (raw == null || raw.isEmpty()) {
			cached = null;
			cachedRaw = "";
			return null;
		}
		if (cached != null && raw.equals(cachedRaw)) {
			return cached;
		}
		AxolotlLayout parsed = fromJson(raw);
		cached = parsed;
		cachedRaw = parsed == null ? "" : raw;
		return parsed;
	}

	public static void save(final AxolotlLayout layout) {
		if (layout == null) {
			return;
		}
		String raw = layout.toJson().toString();
		jsSet(STORAGE_KEY, raw);
		cached = layout.copy();
		cachedRaw = raw;
	}

	public static void clearSaved() {
		jsRemove(STORAGE_KEY);
		cached = null;
		cachedRaw = "";
	}

	public static AxolotlLayout defaultTemplate() {
		return template == null ? null : template.copy();
	}

	public static AxolotlLayout templateOrCapture(final Screen screen, final int width, final int height) {
		if (template != null) {
			return template.copy();
		}
		AxolotlLayout captured = captureDefaults(screen, width, height);
		if (!captured.buttons.isEmpty()) {
			template = captured.copy();
		}
		return captured;
	}

	/**
	 * Reads the default title-screen buttons and stores their positions as the default template,
	 * then moves, resizes or hides them to match the saved layout.
	 */
	public static void applyToWidgets(final Screen screen, final AxolotlLayout layout, final int width, final int height) {
		if (screen == null || layout == null || width <= 0 || height <= 0) {
			return;
		}
		AxolotlLayout captured = captureDefaults(screen, width, height);
		if (!captured.buttons.isEmpty()) {
			template = captured;
		}
		for (GuiEventListener child : screen.children()) {
			if (!(child instanceof Button button)) {
				continue;
			}
			Component message = button.getMessage();
			String label = message == null ? "" : message.getString();
			String id = idForLabel(label);
			if (id == null) {
				continue;
			}
			Btn spec = layout.findButton(id);
			if (spec == null) {
				continue;
			}
			if (!spec.visible) {
				button.visible = false;
				continue;
			}
			button.visible = true;
			int bw = Math.max(20, Math.round(spec.w * width));
			int bh = Math.max(12, Math.round(spec.h * height));
			int bx = Math.round(spec.x * width) - bw / 2;
			int by = Math.round(spec.y * height) - bh / 2;
			button.setWidth(bw);
			button.setHeight(bh);
			button.setPosition(bx, by);
		}
	}

	public static AxolotlLayout captureDefaults(final Screen screen, final int width, final int height) {
		AxolotlLayout out = new AxolotlLayout();
		out.name = "My Layout";
		if (screen == null || width <= 0 || height <= 0) {
			return out;
		}
		for (GuiEventListener child : screen.children()) {
			if (!(child instanceof Button)) {
				continue;
			}
			AbstractWidget widget = (AbstractWidget) child;
			Component message = widget.getMessage();
			String label = message == null ? "" : message.getString();
			String id = idForLabel(label);
			if (id == null || out.findButton(id) != null) {
				continue;
			}
			Btn b = new Btn();
			b.id = id;
			b.label = labelForId(id);
			b.custom = false;
			b.visible = true;
			b.action = defaultAction(id);
			b.x = (widget.getX() + widget.getWidth() / 2.0F) / width;
			b.y = (widget.getY() + widget.getHeight() / 2.0F) / height;
			b.w = widget.getWidth() / (float) width;
			b.h = widget.getHeight() / (float) height;
			out.buttons.add(b);
		}
		return out;
	}

	/* ---------- small helpers ---------- */

	public static int parseColor(final String hex, final int fallback) {
		if (hex == null) {
			return fallback;
		}
		String s = hex.trim();
		if (s.startsWith("#")) {
			s = s.substring(1);
		}
		if (s.length() == 6 || s.length() == 8) {
			try {
				long value = Long.parseLong(s, 16);
				if (s.length() == 6) {
					return 0xFF000000 | (int) value;
				}
				return (int) value;
			} catch (NumberFormatException ignored) {
			}
		}
		return fallback;
	}

	public static String nextColor(final String current) {
		for (int i = 0; i < COLORS.length; i++) {
			if (COLORS[i].equalsIgnoreCase(current)) {
				return COLORS[(i + 1) % COLORS.length];
			}
		}
		return COLORS[0];
	}

	public static String nextAnimation(final String current) {
		for (int i = 0; i < ANIMATIONS.length; i++) {
			if (ANIMATIONS[i].equals(current)) {
				return ANIMATIONS[(i + 1) % ANIMATIONS.length];
			}
		}
		return ANIMATIONS[0];
	}

	public static String nextAction(final String current) {
		for (int i = 0; i < ACTIONS.length; i++) {
			if (ACTIONS[i].equals(current)) {
				return ACTIONS[(i + 1) % ACTIONS.length];
			}
		}
		return "none";
	}

	private static String idForLabel(final String label) {
		String norm = normalizeLabel(label);
		if (norm.isEmpty()) {
			return null;
		}
		for (int i = 0; i < LABEL_ALIASES.length; i++) {
			if (LABEL_ALIASES[i][1].equals(norm)) {
				return LABEL_ALIASES[i][0];
			}
		}
		for (int i = 0; i < DEFAULT_BUTTONS.length; i++) {
			if (normalizeLabel(DEFAULT_BUTTONS[i][1]).equals(norm)) {
				return DEFAULT_BUTTONS[i][0];
			}
		}
		return null;
	}

	private static String normalizeLabel(final String label) {
		if (label == null) {
			return "";
		}
		String s = label.trim().toLowerCase(Locale.ROOT);
		while (s.endsWith(".")) {
			s = s.substring(0, s.length() - 1).trim();
		}
		return s;
	}

	private static String labelForId(final String id) {
		for (int i = 0; i < DEFAULT_BUTTONS.length; i++) {
			if (DEFAULT_BUTTONS[i][0].equals(id)) {
				return DEFAULT_BUTTONS[i][1];
			}
		}
		return id;
	}

	private static String defaultAction(final String id) {
		if ("edit_profile".equals(id)) {
			return "profile";
		}
		return validAction(id);
	}

	private static String validAction(final String action) {
		if (action != null) {
			for (int i = 0; i < ACTIONS.length; i++) {
				if (ACTIONS[i].equals(action)) {
					return action;
				}
			}
		}
		return "none";
	}

	private static String validAnimation(final String animation) {
		if (animation != null) {
			for (int i = 0; i < ANIMATIONS.length; i++) {
				if (ANIMATIONS[i].equals(animation)) {
					return animation;
				}
			}
		}
		return "none";
	}

	private static String color(final String raw, final String fallback) {
		if (raw != null) {
			String s = raw.trim();
			if (s.matches("#[0-9a-fA-F]{6}") || s.matches("#[0-9a-fA-F]{8}")) {
				return s.toLowerCase(Locale.ROOT);
			}
		}
		return fallback;
	}

	private static String clean(final String raw, final int max) {
		if (raw == null) {
			return "";
		}
		StringBuilder sb = new StringBuilder();
		for (int i = 0; i < raw.length() && sb.length() < max; i++) {
			char c = raw.charAt(i);
			if (c == '\n' || c == '\r' || c == '\t') {
				c = ' ';
			}
			if (c >= ' ') {
				sb.append(c);
			}
		}
		return sb.toString().trim();
	}

	private static float frac(final float value) {
		return clamp(value, 0.0F, 1.0F);
	}

	private static float clamp(final float value, final float low, final float high) {
		return value < low ? low : value > high ? high : value;
	}

	private static float round4(final float value) {
		return Math.round(value * 10000.0F) / 10000.0F;
	}

	private static JsonObject obj(final JsonObject root, final String key) {
		if (root.has(key) && root.get(key).isJsonObject()) {
			return root.getAsJsonObject(key);
		}
		return null;
	}

	private static JsonArray array(final JsonObject root, final String key) {
		if (root.has(key) && root.get(key).isJsonArray()) {
			return root.getAsJsonArray(key);
		}
		return null;
	}

	private static String str(final JsonObject obj, final String key, final String fallback) {
		try {
			if (obj.has(key) && obj.get(key).isJsonPrimitive()) {
				return obj.get(key).getAsString();
			}
		} catch (Throwable ignored) {
		}
		return fallback;
	}

	private static float num(final JsonObject obj, final String key, final float fallback) {
		try {
			if (obj.has(key) && obj.get(key).isJsonPrimitive()) {
				return obj.get(key).getAsFloat();
			}
		} catch (Throwable ignored) {
		}
		return fallback;
	}

	private static boolean bool(final JsonObject obj, final String key, final boolean fallback) {
		try {
			if (obj.has(key) && obj.get(key).isJsonPrimitive()) {
				return obj.get(key).getAsBoolean();
			}
		} catch (Throwable ignored) {
		}
		return fallback;
	}

	/* ---------- browser store bindings (strict ES5) ---------- */

	@JSFunctor
	public interface UploadCallback extends JSObject {
		void done(int status, String body);
	}

	@JSBody(params = { "k" }, script = "try { return window.localStorage.getItem(k) || ''; } catch (e) { return ''; }")
	private static native String jsGet(String k);

	@JSBody(params = { "k", "v" }, script = "try { window.localStorage.setItem(k, v); } catch (e) {}")
	private static native void jsSet(String k, String v);

	@JSBody(params = { "k" }, script = "try { window.localStorage.removeItem(k); } catch (e) {}")
	private static native void jsRemove(String k);

	@JSBody(script = ""
		+ "try {"
		+ "  var p = null;"
		+ "  try { if (window.parent && window.parent !== window) { p = window.parent.document.querySelector('meta[name=\"axolotl-layout-store\"]'); } } catch (e) {}"
		+ "  var m = document.querySelector ? document.querySelector('meta[name=\"axolotl-layout-store\"]') : null;"
		+ "  var u = m ? String(m.getAttribute('content') || '') : '';"
		+ "  if (!u && p) { u = String(p.getAttribute('content') || ''); }"
		+ "  if (!u && window.__AXOLOTL_LAYOUT_STORE_URL) { u = String(window.__AXOLOTL_LAYOUT_STORE_URL); }"
		+ "  u = String(u || '').replace(/^\\s+|\\s+$/g, '').replace(/\\/+$/, '');"
		+ "  return u;"
		+ "} catch (e) { return ''; }")
	public static native String storeBase();

	@JSBody(params = { "url", "body", "cb" }, script = ""
		+ "var run = function () {"
		+ "  fetch(url, {"
		+ "    method: 'POST',"
		+ "    headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },"
		+ "    body: body"
		+ "  }).then(function (r) {"
		+ "    return r.text().then(function (t) { cb(r.status | 0, t); });"
		+ "  }, function (e) { cb(0, String(e && e.message ? e.message : e)); });"
		+ "};"
		+ "try { run(); } catch (e) { cb(0, String(e && e.message ? e.message : e)); }")
	private static native void jsPostJson(String url, String body, UploadCallback cb);

	public static void uploadToStore(final String json, final UploadCallback callback) {
		String base = storeBase();
		if (base == null || base.isEmpty()) {
			callback.done(0, "The layout store is not configured yet.");
			return;
		}
		jsPostJson(base + "/layouts", json, callback);
	}
}
