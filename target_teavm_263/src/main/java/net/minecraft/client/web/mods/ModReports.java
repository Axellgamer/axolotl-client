// Axolotl Client mod report bridge (launcher shared helper and mod report store).

package net.minecraft.client.web.mods;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.function.Consumer;
import org.teavm.jso.JSBody;
import org.teavm.jso.JSFunctor;
import org.teavm.jso.JSObject;

/**
 * Reads the confirmed Working/Broken mod list from {@code window.__axolotlModReports}
 * (shared with the launcher) and sends new reports to the mod report Worker.
 * Statuses are cached in the browser, so the overlay updates without a new build.
 */
public final class ModReports {
	private static final Map<String, String> STATUS = new HashMap<>();
	private static boolean loaded;
	private static boolean refreshing;

	private ModReports() {
	}

	@JSFunctor
	public interface TextCallback extends JSObject {
		void done(boolean ok, String payload);
	}

	@JSBody(script = "return !!(window.__axolotlModReports && typeof window.__axolotlModReports.lookup === 'function');")
	public static native boolean jsAvailable();

	@JSBody(script = "try { return window.__axolotlModReports ? String(window.__axolotlModReports.cachedJson() || '') : ''; } catch (e) { return ''; }")
	private static native String jsCachedJson();

	@JSBody(params = {"cb"}, script = ""
		+ "try {"
		+ "  var mp = window.__axolotlModReports;"
		+ "  if (!mp || typeof mp.refresh !== 'function') { cb(false, 'Mod report helper is not loaded'); return; }"
		+ "  mp.refresh().then(function(res) {"
		+ "    cb(true, JSON.stringify(res || { mods: [] }));"
		+ "  }, function(err) {"
		+ "    cb(false, String(err && err.message ? err.message : err));"
		+ "  });"
		+ "} catch (e) { cb(false, String(e && e.message ? e.message : e)); }")
	private static native void jsRefresh(TextCallback cb);

	@JSBody(params = {"payload", "cb"}, script = ""
		+ "try {"
		+ "  var mp = window.__axolotlModReports;"
		+ "  if (!mp || typeof mp.report !== 'function') { cb(false, 'Mod report helper is not loaded'); return; }"
		+ "  mp.report(payload).then(function(res) {"
		+ "    cb(true, JSON.stringify(res || {}));"
		+ "  }, function(err) {"
		+ "    cb(false, String(err && err.message ? err.message : err));"
		+ "  });"
		+ "} catch (e) { cb(false, String(e && e.message ? e.message : e)); }")
	private static native void jsReport(String payloadJson, TextCallback cb);

	@JSBody(script = "try { return window.__axolotlModReports ? String(window.__axolotlModReports.url() || '') : ''; } catch (e) { return ''; }")
	public static native String storeUrl();

	/** Load the cached statuses, then fetch fresh ones. Safe to call from any screen. */
	public static void ensureLoaded() {
		if (!loaded) {
			loaded = true;
			loadFromJson(jsCachedJson());
		}
		refresh(null);
	}

	public static void refresh(final Runnable onChanged) {
		if (!jsAvailable() || refreshing) {
			if (onChanged != null) {
				onChanged.run();
			}
			return;
		}
		refreshing = true;
		jsRefresh((ok, payload) -> {
			refreshing = false;
			if (ok) {
				loadFromJson(payload);
			}
			if (onChanged != null) {
				onChanged.run();
			}
		});
	}

	public static void submitReport(final String payloadJson, final Consumer<Boolean> onDone, final Consumer<String> onError) {
		jsReport(payloadJson, (ok, payload) -> {
			if (ok) {
				if (onDone != null) {
					onDone.accept(Boolean.TRUE);
				}
				return;
			}
			if (onError != null) {
				onError.accept(payload == null || payload.isEmpty() ? "Could not send the report" : payload);
			}
		});
	}

	private static void loadFromJson(final String json) {
		STATUS.clear();
		if (json == null || json.isEmpty()) {
			return;
		}
		try {
			JsonObject root = JsonParser.parseString(json).getAsJsonObject();
			JsonArray arr = root.has("mods") && root.get("mods").isJsonArray() ? root.getAsJsonArray("mods") : new JsonArray();
			for (JsonElement el : arr) {
				if (el == null || !el.isJsonObject()) {
					continue;
				}
				JsonObject o = el.getAsJsonObject();
				String status = strOf(o, "status");
				if (!"working".equals(status) && !"broken".equals(status)) {
					continue;
				}
				if (o.has("aliases") && o.get("aliases").isJsonArray()) {
					for (JsonElement a : o.getAsJsonArray("aliases")) {
						if (a != null && !a.isJsonNull()) {
							putKey(a.getAsString(), status);
						}
					}
				}
				putKey(strOf(o, "slug"), status);
				putKey(strOf(o, "name"), status);
			}
		} catch (Throwable ignored) {
		}
	}

	private static void putKey(final String raw, final String status) {
		String key = normalize(raw);
		if (key.length() >= 3) {
			STATUS.put(key, status);
		}
	}

	private static String strOf(final JsonObject o, final String key) {
		JsonElement e = o.get(key);
		return (e != null && !e.isJsonNull()) ? e.getAsString() : "";
	}

	/** "working", "broken", or "" when the dev has not confirmed this mod. */
	public static String lookup(final String... parts) {
		if (parts == null) {
			return "";
		}
		for (String part : parts) {
			if (part == null || part.isEmpty()) {
				continue;
			}
			String key = normalize(part);
			if (key.length() < 3) {
				continue;
			}
			String status = STATUS.get(key);
			if (status != null) {
				return status;
			}
		}
		return "";
	}

	public static String statusFor(final ModrinthClient.ProjectHit hit) {
		if (hit == null) {
			return "";
		}
		return lookup(hit.slug, hit.title, hit.id);
	}

	public static boolean isCurseForgeHit(final ModrinthClient.ProjectHit hit) {
		return hit != null && hit.id != null && hit.id.startsWith("cf:");
	}

	private static String normalize(final String raw) {
		if (raw == null) {
			return "";
		}
		String s = raw.toLowerCase(Locale.ROOT);
		if (s.startsWith("cf:")) {
			s = s.substring(3);
		}
		StringBuilder out = new StringBuilder(s.length());
		for (int i = 0; i < s.length() && out.length() < 64; i++) {
			char c = s.charAt(i);
			if ((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9')) {
				out.append(c);
			}
		}
		return out.toString();
	}
}
