// Axolotl Client community config bridge: reads the config list injected into the page and
// writes a config into the game files or into the launcher settings.

package net.minecraft.client.web.mods;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.function.Consumer;
import org.teavm.jso.JSBody;
import org.teavm.jso.JSFunctor;
import org.teavm.jso.JSObject;

public final class CommunityConfigs {
	private static final List<Config> LIST = new ArrayList<>();
	private static boolean loaded;
	private static boolean loading;

	private CommunityConfigs() {
	}

	@JSFunctor
	public interface TextCallback extends JSObject {
		void done(boolean ok, String payload);
	}

	/** One community config, already read from JSON. */
	public static final class Config {
		public final String id;
		public final String name;
		public final String author;
		public final String notes;
		public final String tags;
		public final int mods;
		public final int packs;
		public final String summary;

		Config(final JsonObject o) {
			this.id = str(o, "id");
			this.name = str(o, "name");
			this.author = str(o, "author");
			this.notes = str(o, "notes");
			StringBuilder tagLine = new StringBuilder();
			if (o.has("tags") && o.get("tags").isJsonArray()) {
				for (JsonElement el : o.getAsJsonArray("tags")) {
					if (el == null || el.isJsonNull()) {
						continue;
					}
					if (tagLine.length() > 0) {
						tagLine.append(", ");
					}
					tagLine.append(el.getAsString());
				}
			}
			this.tags = tagLine.toString();
			JsonArray modList = o.has("mods") && o.get("mods").isJsonArray() ? o.getAsJsonArray("mods") : new JsonArray();
			JsonArray packList = o.has("packs") && o.get("packs").isJsonArray() ? o.getAsJsonArray("packs") : new JsonArray();
			this.mods = modList.size();
			this.packs = packList.size();
			this.summary = summaryOf(o);
		}

		private static String summaryOf(final JsonObject o) {
			if (!o.has("settings") || !o.get("settings").isJsonObject()) {
				return "No launcher settings in this config.";
			}
			JsonObject s = o.getAsJsonObject("settings");
			StringBuilder out = new StringBuilder();
			String scale = str(s, "scale");
			out.append("Scale ").append(scale.isEmpty() ? "auto" : scale + "x");
			String rs = str(s, "renderScale");
			out.append(", world ").append(rs.isEmpty() ? "auto" : Math.round(Double.parseDouble(safeNumber(rs)) * 100.0) + "%");
			out.append(", ").append(bool(s, "forceWebgl") ? "WebGL2" : "auto GPU");
			if (bool(s, "noShaderWarm")) {
				out.append(", no warm-up");
			}
			if (bool(s, "nomods")) {
				out.append(", no mods");
			}
			return out.toString();
		}

		private static String safeNumber(final String raw) {
			try {
				return String.valueOf(Double.parseDouble(raw));
			} catch (NumberFormatException e) {
				return "1";
			}
		}

		private static boolean bool(final JsonObject o, final String key) {
			JsonElement e = o.get(key);
			return e != null && !e.isJsonNull() && e.getAsBoolean();
		}

		private static String str(final JsonObject o, final String key) {
			JsonElement e = o.get(key);
			return e != null && !e.isJsonNull() ? e.getAsString() : "";
		}
	}

	@JSBody(script = "return !!(window.__axolotlCommunityConfigs && typeof window.__axolotlCommunityConfigs.list === 'function');")
	public static native boolean jsAvailable();

	@JSBody(params = {"cb"}, script = ""
		+ "try {"
		+ "  var h = window.__axolotlCommunityConfigs;"
		+ "  if (!h || typeof h.list !== 'function') { cb(false, 'Community configs are not loaded'); return; }"
		+ "  h.list().then(function(list) {"
		+ "    cb(true, JSON.stringify({ configs: list || [] }));"
		+ "  }, function(err) {"
		+ "    cb(false, String(err && err.message ? err.message : err));"
		+ "  });"
		+ "} catch (e) { cb(false, String(e && e.message ? e.message : e)); }")
	private static native void jsList(TextCallback cb);

	@JSBody(params = {"id"}, script = ""
		+ "try {"
		+ "  var h = window.__axolotlCommunityConfigs;"
		+ "  return h && typeof h.json === 'function' ? String(h.json(String(id)) || '') : '';"
		+ "} catch (e) { return ''; }")
	private static native String jsJson(String id);

	@JSBody(params = {"id"}, script = ""
		+ "try {"
		+ "  var h = window.__axolotlCommunityConfigs;"
		+ "  return !!(h && typeof h.useSettings === 'function' && h.useSettings(String(id)));"
		+ "} catch (e) { return false; }")
	private static native boolean jsUseSettings(String id);

	/** Load the list once: cached copy first, then the live list when the service is set. */
	public static void ensureLoaded(final Runnable onDone) {
		if (loaded) {
			if (onDone != null) {
				onDone.run();
			}
			return;
		}
		if (loading) {
			return;
		}
		loading = true;
		if (!jsAvailable()) {
			loading = false;
			loaded = true;
			if (onDone != null) {
				onDone.run();
			}
			return;
		}
		jsList((ok, payload) -> {
			loading = false;
			loaded = true;
			if (ok) {
				apply(payload);
			}
			if (onDone != null) {
				onDone.run();
			}
		});
	}

	private static void apply(final String json) {
		LIST.clear();
		if (json == null || json.isEmpty()) {
			return;
		}
		try {
			JsonObject root = JsonParser.parseString(json).getAsJsonObject();
			JsonArray arr = root.has("configs") && root.get("configs").isJsonArray() ? root.getAsJsonArray("configs") : new JsonArray();
			for (JsonElement el : arr) {
				if (el == null || !el.isJsonObject()) {
					continue;
				}
				try {
					Config c = new Config(el.getAsJsonObject());
					if (!c.id.isEmpty() && !c.name.isEmpty()) {
						LIST.add(c);
					}
				} catch (Throwable ignored) {
				}
			}
		} catch (Throwable ignored) {
		}
	}

	public static List<Config> list() {
		return Collections.unmodifiableList(LIST);
	}

	/** The full config JSON, for saving to /config/axolotl-configs. */
	public static String jsonOf(final String id) {
		return jsJson(id);
	}

	public static boolean useSettings(final String id) {
		return jsUseSettings(id);
	}

	public static void loadThen(final Consumer<List<Config>> onReady) {
		ensureLoaded(() -> {
			if (onReady != null) {
				onReady.accept(list());
			}
		});
	}
}
