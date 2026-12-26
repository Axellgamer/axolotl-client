package net.minecraft.client.web;

import net.minecraft.client.multiplayer.ServerData;
import net.minecraft.network.chat.Component;

/**
 * The AXOLOCHI-SMP server. It is always the first entry in the server list and cannot be removed.
 *
 * <p>The server loads its own resource pack when the server asks for it. The client no longer ships
 * bundled packs.
 */
public final class AxolotlSmp {
	public static final String NAME = "AXOLOCHI-SMP";
	public static final String ADDRESS = "pl2.plugged.host37808";
	public static final String MOTD = "use the AXOLOCHI SMP resource pack | discord.gg/CaK8vBbMw";

	private AxolotlSmp() {
	}

	public static boolean isPinned(final ServerData server) {
		return server != null && ADDRESS.equals(server.ip);
	}

	public static Component motd() {
		return Component.literal(MOTD);
	}
}
