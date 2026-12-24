package net.minecraft.client.web;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ServerData;
import net.minecraft.server.packs.repository.PackRepository;
import org.teavm.jso.JSBody;

/**
 * The AXOLOCHI-SMP server and its bundled resource packs.
 *
 * <p>The pack switch lives in browser localStorage as {@code axolotl.packs.mode}: "2d", "3d" or
 * "off". The launcher writes the same key, so both screens agree. Joining AXOLOCHI-SMP turns the
 * 3D weapons pack on when the switch is off.
 */
public final class AxolotlSmp {
	public static final String NAME = "AXOLOCHI-SMP";
	public static final String ADDRESS = "pl2.plugged.host37808";
	public static final String PACK_2D = "AxolochiSMP-ResourcePack-v13-Fixed.zip";
	public static final String PACK_3D = "AxolochiSMP-ResourcePack-v15-3D-Weapons.zip";
	public static final String MODE_KEY = "axolotl.packs.mode";

	private AxolotlSmp() {
	}

	public static boolean isPinned(final ServerData server) {
		return server != null && ADDRESS.equals(server.ip);
	}

	@JSBody(params = { "k" }, script = "try { return window.localStorage.getItem(k) || ''; } catch (e) { return ''; }")
	static native String lsGet(String k);

	@JSBody(params = { "k", "v" }, script = "try { window.localStorage.setItem(k, v); } catch (e) {}")
	static native void lsSet(String k, String v);

	public static void setMode(final String mode) {
		lsSet(MODE_KEY, mode);
	}

	public static String mode() {
		String mode = lsGet(MODE_KEY);
		return "2d".equals(mode) || "3d".equals(mode) || "off".equals(mode) ? mode : "3d";
	}

	public static net.minecraft.network.chat.Component screenLabel() {
		String mode = mode();
		return net.minecraft.network.chat.Component.literal(
			"AXOLOTCHISMP packs: " + ("2d".equals(mode) ? "2D" : "3d".equals(mode) ? "3D" : "Off"));
	}

	/** Moves the switch to the next mode: 2D to 3D, 3D to Off, Off to 2D. */
	public static void cycleScreenMode() {
		String mode = mode();
		String next = "2d".equals(mode) ? "3d" : "3d".equals(mode) ? "off" : "2d";
		setMode(next);
		apply(Minecraft.getInstance(), next);
	}

	/** Called when the player joins AXOLOCHI-SMP from the multiplayer screen. */
	public static void onJoin(final Minecraft minecraft) {
		String mode = lsGet(MODE_KEY);
		if (mode.isEmpty() || "off".equals(mode)) {
			mode = "3d";
			lsSet(MODE_KEY, mode);
		}
		apply(minecraft, mode);
	}

	/** Applies the switch to the resource pack selection. Other packs stay as the player set them. */
	public static void apply(final Minecraft minecraft, final String mode) {
		if (minecraft == null) {
			return;
		}
		PackRepository repo = minecraft.getResourcePackRepository();
		if (repo == null) {
			return;
		}
		String want2d = "file/" + PACK_2D;
		String want3d = "file/" + PACK_3D;
		List<String> selected = new ArrayList<>(repo.getSelectedIds());
		List<String> available = new ArrayList<>(repo.getAvailableIds());
		String wanted = null;
		if ("2d".equals(mode) && (available.contains(want2d) || selected.contains(want2d))) {
			wanted = want2d;
		} else if ("3d".equals(mode) && (available.contains(want3d) || selected.contains(want3d))) {
			wanted = want3d;
		}
		boolean changed = selected.remove(want2d) | selected.remove(want3d);
		if (wanted != null) {
			selected.add(Math.min(1, selected.size()), wanted);
			changed = true;
		}
		if (!changed || selected.equals(repo.getSelectedIds())) {
			return;
		}
		repo.setSelected(selected);
		minecraft.options.updateResourcePacks(repo);
	}
}
