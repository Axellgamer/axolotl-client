package net.minecraft.client.web;

import java.util.Locale;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.events.GuiEventListener;
import net.minecraft.client.gui.screens.OptionsScreen;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.client.web.mods.ModsScreen;
import net.minecraft.client.web.mods.PerformanceMenuScreen;
import net.minecraft.client.web.shaderpack.ShaderPackScreen;
import net.minecraft.network.chat.Component;
import org.teavm.jso.JSBody;

/**
 * Bridge used by the HTML main menu and Profile overlay (launcher/part0_menu.js.part).
 * Only active while the current screen is TitleScreen.
 */
public final class AxolotlMenu {
	private static final char SEP = '\u001f';
	private static final char ROW = '\u001e';

	private AxolotlMenu() {
	}

	/* ---------- actions ---------- */

	public static void action(final String action) {
		Minecraft mc = Minecraft.getInstance();
		if (mc == null || mc.gui == null) {
			return;
		}
		Screen parent = mc.gui.screen();
		if (!(parent instanceof TitleScreen)) {
			return;
		}
		String a = action == null ? "" : action.trim().toLowerCase(Locale.ROOT);
		if ("singleplayer".equals(a)) {
			pressButton(parent, "Singleplayer");
		} else if ("multiplayer".equals(a)) {
			pressButton(parent, "Multiplayer");
		} else if ("mods".equals(a)) {
			mc.gui.setScreen(ModsScreen.create(parent));
		} else if ("shaders".equals(a)) {
			mc.gui.setScreen(new ShaderPackScreen(parent, mc.options));
		} else if ("options".equals(a)) {
			mc.gui.setScreen(new OptionsScreen(parent, mc.options));
		} else if ("resourcepacks".equals(a)) {
			mc.gui.setScreen(new ModrinthResourcePackScreen(parent));
		} else if ("performance".equals(a)) {
			mc.gui.setScreen(new PerformanceMenuScreen(parent));
		} else if ("features".equals(a)) {
			AxolotlFeatures.open();
		} else if ("quit".equals(a)) {
			mc.stop();
		}
	}

	private static boolean pressButton(final Screen screen, final String label) {
		for (GuiEventListener child : screen.children()) {
			if (!(child instanceof Button button)) {
				continue;
			}
			Component message = button.getMessage();
			String text = message == null ? "" : message.getString();
			if (text.equalsIgnoreCase(label) || text.toLowerCase(Locale.ROOT).startsWith(label.toLowerCase(Locale.ROOT))) {
				button.onPress();
				return true;
			}
		}
		return false;
	}

	/* ---------- profile / account ---------- */

	public static String profileInfo() {
		StringBuilder sb = new StringBuilder();
		sb.append(WebProfile.username()).append(SEP);
		sb.append(WebProfile.slim() ? "1" : "0").append(SEP);
		sb.append(WebProfile.hasCustomSkin() ? "1" : "0").append(SEP);
		boolean linked = WebAccountVault.hasSession() || WebRelayAuth.state() == WebRelayAuth.LINKED;
		boolean pending = WebAccountVault.directLinkState() == WebAccountVault.DIRECT_PENDING
			|| WebRelayAuth.state() == WebRelayAuth.PENDING;
		String linkedName = WebAccountVault.linkedName();
		if (linkedName.isEmpty()) {
			linkedName = WebRelayAuth.linkedName();
		}
		sb.append(linked ? "1" : "0").append(SEP);
		sb.append(linkedName).append(SEP);
		sb.append(WebProfile.microsoftMode() ? "1" : "0").append(SEP);
		sb.append(pending ? "1" : "0").append(SEP);
		String code = "";
		String uri = "";
		if (WebAccountVault.directLinkState() == WebAccountVault.DIRECT_PENDING) {
			code = WebAccountVault.directUserCode();
			uri = WebAccountVault.directVerificationUriComplete();
		} else if (WebRelayAuth.state() == WebRelayAuth.PENDING) {
			code = WebRelayAuth.userCode();
			uri = WebRelayAuth.verificationUriComplete();
		}
		sb.append(code).append(SEP);
		sb.append(uri).append(SEP);
		String err = WebAccountVault.scrub(WebRelayAuth.error());
		if (err.isEmpty()) {
			err = WebAccountVault.scrub(WebAccountVault.directError());
		}
		sb.append(err).append(SEP);
		sb.append(WebProfile.skinIndex());
		return sb.toString();
	}

	public static String profileSave(final String name, final int skinIndex, final boolean slimArms) {
		WebProfile.setMicrosoftMode(false);
		WebProfile.save(name, skinIndex, slimArms);
		return profileInfo();
	}

	public static String profileSkin(final int index, final boolean slimArms) {
		WebProfile.setMicrosoftMode(false);
		WebProfile.clearCustomSkin();
		WebProfile.save(WebProfile.username(), index, slimArms);
		return profileInfo();
	}

	public static String profileUpload(final String dataUrl, final boolean slimArms) {
		WebProfile.setMicrosoftMode(false);
		WebProfile.uploadSkin(dataUrl, slimArms);
		WebProfile.save(WebProfile.username(), WebProfile.skinIndex(), slimArms);
		return profileInfo();
	}

	public static String profileMode(final boolean microsoft) {
		WebProfile.setMicrosoftMode(microsoft);
		return profileInfo();
	}

	public static String profileSkinData(final int index, final boolean slimArms) {
		return WebProfile.skinPngDataUrl(index, slimArms);
	}

	public static String profileCurrentSkin() {
		return WebProfile.skinPngDataUrl(-1, WebProfile.slim());
	}

	public static String microsoftStart() {
		boolean hasRelay = !WebRelayAuth.relayUrl().isEmpty();
		if (hasRelay && !WebAccountVault.isDirectSocketsAvailable()) {
			WebAccountVault.cancelDirectLink();
			WebRelayAuth.startLink();
		} else {
			WebAccountVault.startDirectLink(hasRelay ? () -> {
				WebAccountVault.cancelDirectLink();
				WebRelayAuth.startLink();
			} : null);
		}
		return profileInfo();
	}

	public static void microsoftOpen() {
		String uri = "";
		if (WebAccountVault.directLinkState() == WebAccountVault.DIRECT_PENDING) {
			uri = WebAccountVault.directVerificationUriComplete();
		} else if (WebRelayAuth.state() == WebRelayAuth.PENDING) {
			uri = WebRelayAuth.verificationUriComplete();
		}
		if (!uri.isEmpty()) {
			openWindow(uri);
		}
	}

	public static String microsoftCancel() {
		WebAccountVault.cancelDirectLink();
		WebRelayAuth.cancel();
		return profileInfo();
	}

	public static String microsoftSignOut() {
		WebAccountVault.signOut();
		WebRelayAuth.unlink();
		WebProfile.applySession(WebProfile.username());
		return profileInfo();
	}

	/* ---------- relays ---------- */

	public static String relaysInfo() {
		StringBuilder sb = new StringBuilder();
		String selected = WebRelays.selected();
		if (selected.isEmpty()) {
			selected = WebRelays.current();
		}
		boolean first = true;
		for (String url : WebRelays.all()) {
			if (!first) {
				sb.append(ROW);
			}
			first = false;
			String label = WebRelays.label(url);
			if (label.isEmpty()) {
				label = url;
			}
			sb.append(url).append(SEP);
			sb.append(label).append(SEP);
			sb.append(WebRelays.status(url)).append(SEP);
			sb.append(WebRelays.ping(url)).append(SEP);
			sb.append(url.equals(selected) ? "1" : "0");
		}
		return sb.toString();
	}

	public static String relayAdd(final String url) {
		if (url != null && !url.trim().isEmpty()) {
			WebRelays.addCustom(url);
			WebRelays.probeAll();
		}
		return relaysInfo();
	}

	public static String relaySelect(final String url) {
		WebRelays.select(url);
		return relaysInfo();
	}

	public static void relaysProbe() {
		WebRelays.probeAll();
	}

	@JSBody(params = { "uri" }, script = "try { window.open(uri, '_blank'); } catch (e) {}")
	private static native void openWindow(String uri);
}
