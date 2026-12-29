// Axolotl Client Performance screen: community configs for speed, in the game main menu.

package net.minecraft.client.web.mods;

import java.nio.charset.StandardCharsets;
import java.util.List;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.web.WebSaves;
import net.minecraft.network.chat.CommonComponents;
import net.minecraft.network.chat.Component;
import org.jspecify.annotations.Nullable;

public class PerformanceMenuScreen extends Screen {
	private static final int COLOR_WHITE = 0xFFFFFFFF;
	private static final int COLOR_GRAY = 0xFFBBBBBB;
	private static final int COLOR_MUTED = 0xFF8F8A8A;
	private static final int COLOR_GREEN = 0xFF55FF55;
	private static final int COLOR_RED = 0xFFFF6666;
	private static final String CONFIG_DIR = "/config/axolotl-configs";

	private final Screen lastScreen;
	private int index;
	private String status = "Pick a config, then save it or use its settings.";
	private int statusColor = COLOR_MUTED;
	private @Nullable List<CommunityConfigs.Config> list;
	private @Nullable Button prevButton;
	private @Nullable Button nextButton;
	private @Nullable Button saveButton;
	private @Nullable Button useButton;

	public PerformanceMenuScreen(final Screen lastScreen) {
		this(lastScreen, 0);
	}

	public PerformanceMenuScreen(final Screen lastScreen, final int index) {
		super(Component.literal("Performance"));
		this.lastScreen = lastScreen;
		this.index = Math.max(0, index);
	}

	@Override
	protected void init() {
		this.prevButton = null;
		this.nextButton = null;
		this.saveButton = null;
		this.useButton = null;

		int panelW = Math.min(320, Math.max(200, this.width - 24));
		int left = (this.width - panelW) / 2;
		int y = Math.max(36, this.height / 2 - 92);
		int half = (panelW - 4) / 2;

		this.addRenderableWidget(Button.builder(CommonComponents.GUI_BACK, b -> this.onClose())
			.bounds(left, y + 128, panelW, 20).build());
		this.prevButton = this.addRenderableWidget(Button.builder(Component.literal("< Prev"), b -> this.step(-1))
			.bounds(left, y + 30, half, 20).build());
		this.nextButton = this.addRenderableWidget(Button.builder(Component.literal("Next >"), b -> this.step(1))
			.bounds(left + half + 4, y + 30, half, 20).build());
		this.saveButton = this.addRenderableWidget(Button.builder(Component.literal("Save Config"), b -> this.saveCurrent())
			.bounds(left, y + 82, half, 20).build());
		this.useButton = this.addRenderableWidget(Button.builder(Component.literal("Use Settings"), b -> this.useCurrent())
			.bounds(left + half + 4, y + 82, half, 20).build());
		this.updateButtons();

		if (this.list == null) {
			CommunityConfigs.loadThen(loaded -> {
				this.list = loaded;
				this.status = loaded.isEmpty() ? "No community configs yet." : this.status;
				this.refreshScreen();
			});
		} else {
			this.status = this.list.isEmpty() ? "No community configs yet." : this.status;
		}
	}

	private void refreshScreen() {
		this.clearWidgets();
		this.init();
	}

	private void step(final int delta) {
		List<CommunityConfigs.Config> items = this.items();
		if (items.isEmpty()) {
			return;
		}
		this.index = Math.floorMod(this.index + delta, items.size());
		this.status = "Config " + (this.index + 1) + " of " + items.size() + ".";
		this.statusColor = COLOR_MUTED;
		this.refreshScreen();
	}

	private List<CommunityConfigs.Config> items() {
		return this.list == null ? CommunityConfigs.list() : this.list;
	}

	private @Nullable CommunityConfigs.Config current() {
		List<CommunityConfigs.Config> items = this.items();
		if (items.isEmpty()) {
			return null;
		}
		if (this.index >= items.size()) {
			this.index = 0;
		}
		return items.get(this.index);
	}

	private void updateButtons() {
		boolean has = !this.items().isEmpty();
		if (this.prevButton != null) {
			this.prevButton.active = has;
		}
		if (this.nextButton != null) {
			this.nextButton.active = has;
		}
		if (this.saveButton != null) {
			this.saveButton.active = has;
		}
		if (this.useButton != null) {
			this.useButton.active = has;
		}
	}

	private void saveCurrent() {
		CommunityConfigs.Config c = this.current();
		if (c == null) {
			return;
		}
		String json = CommunityConfigs.jsonOf(c.id);
		if (json == null || json.isEmpty()) {
			this.status = "Could not read this config.";
			this.statusColor = COLOR_RED;
			return;
		}
		String safe = c.id.replaceAll("[^a-zA-Z0-9._-]+", "-");
		try {
			WebSaves.writeFile(CONFIG_DIR + "/" + safe + ".json", json.getBytes(StandardCharsets.UTF_8));
			this.status = "Saved " + safe + ".json in the game files.";
			this.statusColor = COLOR_GREEN;
		} catch (Throwable e) {
			this.status = "Could not save the config: " + e.getMessage();
			this.statusColor = COLOR_RED;
		}
	}

	private void useCurrent() {
		CommunityConfigs.Config c = this.current();
		if (c == null) {
			return;
		}
		if (CommunityConfigs.useSettings(c.id)) {
			this.status = "Settings saved. Close the game and use Launch again.";
			this.statusColor = COLOR_GREEN;
		} else {
			this.status = "Could not save the settings.";
			this.statusColor = COLOR_RED;
		}
	}

	@Override
	public void onClose() {
		if (this.minecraft != null) {
			this.minecraft.gui.setScreen(this.lastScreen);
		}
	}

	private String fit(final String text, final int maxWidth) {
		return this.font.plainSubstrByWidth(text, Math.max(10, maxWidth));
	}

	@Override
	public void extractRenderState(final GuiGraphicsExtractor graphics, final int mouseX, final int mouseY, final float a) {
		super.extractRenderState(graphics, mouseX, mouseY, a);
		int cx = this.width / 2;
		int panelW = Math.min(320, Math.max(200, this.width - 24));
		int left = cx - panelW / 2;
		int y = Math.max(36, this.height / 2 - 92);
		List<CommunityConfigs.Config> items = this.items();

		graphics.centeredText(this.font, "Performance", cx, y - 20, COLOR_WHITE);
		graphics.centeredText(this.font, "Community configs for speed and visuals", cx, y - 8, COLOR_MUTED);
		if (items.isEmpty()) {
			graphics.centeredText(this.font, "No configs loaded yet.", cx, y + 54, COLOR_GRAY);
			graphics.centeredText(this.font, this.fit(this.status, panelW), cx, y + 152, this.statusColor);
			return;
		}
		CommunityConfigs.Config c = this.current();
		if (c == null) {
			return;
		}
		graphics.centeredText(this.font, this.fit((this.index + 1) + "/" + items.size() + "  " + c.name, panelW), cx, y + 12, COLOR_WHITE);
		graphics.centeredText(this.font, this.fit(c.author.isEmpty() ? "Unknown author" : "by " + c.author, panelW), cx, y + 54, COLOR_GRAY);
		graphics.text(this.font, this.fit(c.tags, panelW), left, y + 66, COLOR_MUTED);
		graphics.text(this.font, this.fit(c.summary, panelW), left, y + 104, COLOR_GRAY);
		graphics.text(this.font, c.mods + " mods, " + c.packs + " packs", left, y + 114, COLOR_MUTED);
		graphics.centeredText(this.font, this.fit(this.status, panelW), cx, y + 152, this.statusColor);
	}
}
