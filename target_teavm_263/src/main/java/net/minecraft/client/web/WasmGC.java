// minecraft-web by chiikabu (https://github.com/chiikabu)

package net.minecraft.client.web;

import org.teavm.jso.JSBody;
import org.teavm.jso.JSExport;
import org.teavm.jso.JSObject;
import org.teavm.runtime.Fiber;

public final class WasmGC {
	private WasmGC() {
	}

	static void touch() {
	}

	@JSExport
	public static void fiberCall() {
		JSObject pending = takePending();
		if (pending != null) {
			Fiber.start(() -> invokePendingJs(pending), true);
		}
	}

	/* ---------- Axolotl main menu / profile bridge ---------- */

	@JSExport
	public static void menuAction(final String action) {
		AxolotlMenu.action(action);
	}

	@JSExport
	public static String menuProfileInfo() {
		return AxolotlMenu.profileInfo();
	}

	@JSExport
	public static String menuProfileSave(final String name, final int skinIndex, final boolean slimArms) {
		return AxolotlMenu.profileSave(name, skinIndex, slimArms);
	}

	@JSExport
	public static String menuProfileSkin(final int index, final boolean slimArms) {
		return AxolotlMenu.profileSkin(index, slimArms);
	}

	@JSExport
	public static String menuProfileUpload(final String dataUrl, final boolean slimArms) {
		return AxolotlMenu.profileUpload(dataUrl, slimArms);
	}

	@JSExport
	public static String menuProfileMode(final boolean microsoft) {
		return AxolotlMenu.profileMode(microsoft);
	}

	@JSExport
	public static String menuProfileSkinData(final int index, final boolean slimArms) {
		return AxolotlMenu.profileSkinData(index, slimArms);
	}

	@JSExport
	public static String menuProfileCurrentSkin() {
		return AxolotlMenu.profileCurrentSkin();
	}

	@JSExport
	public static String menuMicrosoftStart() {
		return AxolotlMenu.microsoftStart();
	}

	@JSExport
	public static void menuMicrosoftOpen() {
		AxolotlMenu.microsoftOpen();
	}

	@JSExport
	public static String menuMicrosoftCancel() {
		return AxolotlMenu.microsoftCancel();
	}

	@JSExport
	public static String menuMicrosoftSignOut() {
		return AxolotlMenu.microsoftSignOut();
	}

	@JSExport
	public static String menuRelaysInfo() {
		return AxolotlMenu.relaysInfo();
	}

	@JSExport
	public static String menuRelayAdd(final String url) {
		return AxolotlMenu.relayAdd(url);
	}

	@JSExport
	public static String menuRelaySelect(final String url) {
		return AxolotlMenu.relaySelect(url);
	}

	@JSExport
	public static void menuRelaysProbe() {
		AxolotlMenu.relaysProbe();
	}

	@JSBody(script = ""
		+ "var p = globalThis.__minecraftFiberPending;"
		+ "globalThis.__minecraftFiberPending = null;"
		+ "return p || null;")
	private static native JSObject takePending();

	@JSBody(params = "pending", script = ""
		+ "globalThis.__minecraftFiberPendingRet = pending.fn.apply(null, pending.args);")
	private static native void invokePendingJs(JSObject pending);
}
