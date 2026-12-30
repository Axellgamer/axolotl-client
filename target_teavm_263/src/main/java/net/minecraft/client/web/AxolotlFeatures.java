package net.minecraft.client.web;

import org.teavm.jso.JSBody;

/**
 * Bridge from the native in-game Features buttons (TitleScreen and PauseScreen) to the
 * Axolotl Client config menu in the single-file build.
 */
public final class AxolotlFeatures {
	private AxolotlFeatures() {
	}

	public static void open() {
		jsOpenFeatures();
	}

	/** True only in the single-file offline build, where the Features menu lives in this page. */
	@JSBody(script = "return !!window.__axolotlFeaturesMode;")
	public static native boolean isAvailable();

	@JSBody(script = ""
			+ "try {"
			+ "  if (window.AxolotlLauncher && typeof window.AxolotlLauncher.openConfig === 'function') {"
			+ "    window.AxolotlLauncher.openConfig();"
			+ "  }"
			+ "} catch (e) {}")
	private static native void jsOpenFeatures();
}
