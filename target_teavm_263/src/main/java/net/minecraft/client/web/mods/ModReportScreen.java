// Axolotl Client mod report screen: flag a mod as Working or Broken with a report.

package net.minecraft.client.web.mods;

import com.google.gson.JsonObject;
import java.util.Locale;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.web.WebModErrors;
import net.minecraft.network.chat.CommonComponents;
import net.minecraft.network.chat.Component;
import org.jspecify.annotations.Nullable;

public class ModReportScreen extends Screen {
	private static final int COLOR_WHITE = 0xFFFFFFFF;
	private static final int COLOR_GRAY = 0xFFBBBBBB;
	private static final int COLOR_MUTED = 0xFF8F8A8A;
	private static final int COLOR_GREEN = 0xFF55FF55;
	private static final int COLOR_RED = 0xFFFF6666;
	private static final int MAX_FIELD_CHARS = 1600;

	private final Screen lastScreen;
	private final String modTitle;
	private final String modSlug;
	private final String modId;
	private final String source;
	private boolean broken = true;
	private boolean sending;
	private String status = "Pick Working or Broken, then explain what went wrong.";
	private int statusColor = COLOR_MUTED;
	private String startupLog = "";
	private @Nullable EditBox reportBox;
	private @Nullable Button workingButton;
	private @Nullable Button brokenButton;
	private @Nullable Button sendButton;
	private @Nullable Button backButton;

	public ModReportScreen(final Screen lastScreen, final String modTitle, final String modSlug, final String modId, final String source) {
		super(Component.literal("Report Mod"));
		this.lastScreen = lastScreen;
		this.modTitle = modTitle == null ? "" : modTitle;
		this.modSlug = modSlug == null ? "" : modSlug;
		this.modId = modId == null ? "" : modId;
		this.source = source == null ? "" : source;
	}

	@Override
	protected void init() {
		this.reportBox = null;
		this.workingButton = null;
		this.brokenButton = null;
		this.sendButton = null;
		this.backButton = null;
		if (this.startupLog == null || this.startupLog.isEmpty()) {
			this.startupLog = collectStartupLog(this.modTitle, this.modSlug);
		}

		int panelW = Math.min(320, Math.max(200, this.width - 24));
		int left = (this.width - panelW) / 2;
		int y = Math.max(36, this.height / 2 - 78);

		this.reportBox = new EditBox(this.font, left, y + 48, panelW, 20, Component.literal("Report"));
		this.reportBox.setMaxLength(MAX_FIELD_CHARS);
		this.reportBox.setHint(Component.literal("Explain what went wrong...").withStyle(EditBox.SEARCH_HINT_STYLE));
		this.addRenderableWidget(this.reportBox);

		int halfW = (panelW - 4) / 2;
		this.workingButton = this.addRenderableWidget(
			Button.builder(Component.literal("Working"), b -> this.setVerdict(false))
				.bounds(left, y + 76, halfW, 20).build());
		this.brokenButton = this.addRenderableWidget(
			Button.builder(Component.literal("Broken"), b -> this.setVerdict(true))
				.bounds(left + halfW + 4, y + 76, halfW, 20).build());
		this.sendButton = this.addRenderableWidget(
			Button.builder(Component.literal("Send Report"), b -> this.sendReport())
				.bounds(left, y + 102, halfW, 20).build());
		this.backButton = this.addRenderableWidget(
			Button.builder(CommonComponents.GUI_BACK, b -> this.onClose())
				.bounds(left + halfW + 4, y + 102, halfW, 20).build());

		this.updateButtons();
		ModReports.ensureLoaded();
	}

	private void setVerdict(final boolean broken) {
		if (this.sending) {
			return;
		}
		this.broken = broken;
		this.status = broken
			? "Broken selected. Explain what went wrong."
			: "Working selected. Say what you used and why it works.";
		this.statusColor = COLOR_MUTED;
		this.updateButtons();
	}

	private void updateButtons() {
		if (this.workingButton != null) {
			this.workingButton.setMessage(Component.literal(this.broken ? "Working" : "[Working]"));
			this.workingButton.active = !this.sending;
		}
		if (this.brokenButton != null) {
			this.brokenButton.setMessage(Component.literal(this.broken ? "[Broken]" : "Broken"));
			this.brokenButton.active = !this.sending;
		}
		if (this.sendButton != null) {
			this.sendButton.setMessage(Component.literal(this.sending ? "Sending..." : "Send Report"));
			this.sendButton.active = !this.sending;
		}
	}

	private void sendReport() {
		if (this.sending) {
			return;
		}
		String text = this.reportBox != null ? this.reportBox.getValue().trim() : "";
		if (text.length() < 4) {
			this.status = "Write a short report first.";
			this.statusColor = COLOR_RED;
			return;
		}
		if (!ModReports.jsAvailable()) {
			this.status = "Mod reports are not available in this build.";
			this.statusColor = COLOR_RED;
			return;
		}
		if (ModReports.storeUrl().isEmpty()) {
			this.status = "Mod reports are not configured. Set MOD_REPORTS_URL or deploy the Worker.";
			this.statusColor = COLOR_RED;
			return;
		}
		JsonObject payload = new JsonObject();
		payload.addProperty("title", this.modTitle);
		payload.addProperty("slug", this.modSlug);
		payload.addProperty("modId", this.modId);
		payload.addProperty("source", this.source);
		payload.addProperty("verdict", this.broken ? "broken" : "working");
		String full = text;
		if (this.startupLog != null && !this.startupLog.isEmpty()) {
			full = full + "\n\n--- Startup error log ---\n" + this.startupLog;
			payload.addProperty("log", this.startupLog);
		}
		payload.addProperty("report", full);

		this.sending = true;
		this.status = "Sending report...";
		this.statusColor = COLOR_MUTED;
		this.updateButtons();
		ModReports.submitReport(payload.toString(),
			ok -> {
				this.sending = false;
				this.status = "Report sent. The dev will confirm it.";
				this.statusColor = COLOR_GREEN;
				this.updateButtons();
			},
			err -> {
				this.sending = false;
				this.status = "Could not send the report: " + (err == null ? "" : err);
				this.statusColor = COLOR_RED;
				this.updateButtons();
			});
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

	private static String norm(final String raw) {
		if (raw == null) {
			return "";
		}
		String s = raw.toLowerCase(Locale.ROOT);
		StringBuilder out = new StringBuilder(s.length());
		for (int i = 0; i < s.length(); i++) {
			char c = s.charAt(i);
			if ((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9')) {
				out.append(c);
			}
		}
		return out.toString();
	}

	private static String collectStartupLog(final String title, final String slug) {
		String raw = WebModErrors.encodedItems();
		if (raw == null || raw.isEmpty()) {
			return "";
		}
		String wantTitle = norm(title);
		String wantSlug = norm(slug);
		StringBuilder out = new StringBuilder();
		String[] records = raw.split("\u001e");
		for (String rec : records) {
			if (rec == null || rec.isEmpty()) {
				continue;
			}
			String[] parts = rec.split("\u001f", -1);
			String mod = parts.length > 0 ? parts[0] : "";
			String key = norm(mod);
			if (key.isEmpty()) {
				continue;
			}
			boolean match = (!wantTitle.isEmpty() && (key.contains(wantTitle) || wantTitle.contains(key)))
				|| (!wantSlug.isEmpty() && (key.contains(wantSlug) || wantSlug.contains(key)));
			if (!match) {
				continue;
			}
			if (out.length() > 0) {
				out.append("\n");
			}
			out.append(mod.isEmpty() ? "Mod" : mod);
			if (parts.length > 1 && !parts[1].isEmpty()) {
				out.append(" (").append(parts[1]).append(")");
			}
			if (parts.length > 2 && !parts[2].isEmpty()) {
				out.append(" - ").append(parts[2]);
			}
			if (parts.length > 3 && !parts[3].isEmpty()) {
				out.append(": ").append(parts[3]);
			}
			if (out.length() > 6000) {
				break;
			}
		}
		return out.length() > 6000 ? out.substring(0, 6000) : out.toString();
	}

	@Override
	public void extractRenderState(final GuiGraphicsExtractor graphics, final int mouseX, final int mouseY, final float a) {
		super.extractRenderState(graphics, mouseX, mouseY, a);
		int cx = this.width / 2;
		int panelW = Math.min(320, Math.max(200, this.width - 24));
		int left = cx - panelW / 2;
		int y = Math.max(36, this.height / 2 - 78);

		String title = this.modTitle.isEmpty() ? this.modSlug : this.modTitle;
		graphics.centeredText(this.font, "Report Mod", cx, y, COLOR_WHITE);
		graphics.centeredText(this.font, this.fit("Mod: " + title, panelW), cx, y + 14, COLOR_GRAY);
		graphics.centeredText(this.font, "Confirmed reports show Working or Broken in the mod lists.", cx, y + 26, COLOR_MUTED);
		graphics.text(this.font, "Is this mod working or broken?", left, y + 38, COLOR_GRAY);
		if (this.startupLog != null && !this.startupLog.isEmpty()) {
			graphics.text(this.font, "Startup error log attached to this report.", left, y + 128, 0xFFF0A878);
		}
		graphics.centeredText(this.font, this.fit(this.status, panelW), cx, y + 140, this.statusColor);
	}
}
