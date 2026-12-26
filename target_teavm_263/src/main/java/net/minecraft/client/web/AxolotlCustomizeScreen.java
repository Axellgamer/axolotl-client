// Axolotl Client in-game Customize editor (FancyMenu-style title screen layout editor).

package net.minecraft.client.web;

import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.network.chat.Component;
import org.jspecify.annotations.Nullable;

/**
 * The in-game Customize screen: edit the title-screen layout with drag and drop, change the
 * background, title, logo, buttons and animated elements, then save it or export it to the store.
 */
public class AxolotlCustomizeScreen extends Screen {
	private static final int PANEL_HEIGHT = 84;
	private static final int WHITE = 0xFFFFFFFF;
	private static final int GREY = 0xFFA0A0A0;
	private static final int GREEN = 0xFF55FF55;
	private static final int RED = 0xFFFF5555;
	private static final int GOLD = 0xFFFFD166;

	private final Screen parent;
	private AxolotlLayout layout;
	/** 0 = none, 1 = element, 2 = button, 3 = title text, 4 = logo. */
	private int selType;
	private int selIndex = -1;
	private int dragType;
	private int dragIndex = -1;
	private boolean exportMode;
	private String status = "Drag items to move them. Edit the selected item below.";
	private int statusColor = GREY;
	private @Nullable EditBox textEdit;
	private @Nullable EditBox valueEdit;
	private @Nullable EditBox nameEdit;
	private @Nullable EditBox authorEdit;
	private @Nullable EditBox descEdit;

	public AxolotlCustomizeScreen(final Screen parent) {
		super(Component.literal("Customize"));
		this.parent = parent;
	}

	private int previewHeight() {
		return Math.max(100, this.height - PANEL_HEIGHT);
	}

	@Override
	protected void init() {
		if (this.layout == null) {
			AxolotlLayout saved = AxolotlLayout.saved();
			this.layout = saved != null
				? saved.copy()
				: AxolotlLayout.templateOrCapture(this.parent, this.width, this.height);
			this.selType = 0;
			this.selIndex = -1;
		}
		this.clampSelection();
		this.textEdit = null;
		this.valueEdit = null;
		this.nameEdit = null;
		this.authorEdit = null;
		this.descEdit = null;

		int avail = Math.max(120, this.width - 12);
		int gap = 4;
		int y1 = this.height - 78;
		int y2 = this.height - 54;
		int y3 = this.height - 30;
		int bh = 20;

		String[] row1 = {
			"+ Text", "+ Image", "+ Rect", "+ Button", "Bg", "Bg Color", "Title", "Logo",
			"Save", this.exportMode ? "Done" : "Done"
		};
		int bw1 = Math.max(28, (avail - gap * (row1.length - 1)) / row1.length);
		for (int i = 0; i < row1.length; i++) {
			final int action = i;
			this.addButton(row1[i], 6 + i * (bw1 + gap), y1, bw1, bh, () -> this.onRow1(action));
		}

		String[] row2 = { "Color", "Anim", "Action", "Visible", "Delete", "Dup", "Up", "Down" };
		int bw2 = Math.max(28, Math.min(72, (avail - 160 - gap * (row2.length - 1)) / row2.length));
		for (int i = 0; i < row2.length; i++) {
			final int action = i;
			this.addButton(row2[i], 6 + i * (bw2 + gap), y2, bw2, bh, () -> this.onRow2(action));
		}
		int editX = 6 + row2.length * (bw2 + gap);
		int editW = Math.max(40, (avail - row2.length * (bw2 + gap) - gap) / 2);
		this.textEdit = new EditBox(this.font, editX, y2, editW, bh, Component.literal("Text"));
		this.textEdit.setMaxLength(64);
		this.textEdit.setHint(Component.literal(this.textHint()).withColor(GREY));
		this.textEdit.setValue(this.selectedText());
		this.textEdit.setResponder(value -> this.onTextChanged(value));
		this.addRenderableWidget(this.textEdit);

		this.valueEdit = new EditBox(this.font, editX + editW + gap, y2, editW, bh, Component.literal("URL"));
		this.valueEdit.setMaxLength(200);
		this.valueEdit.setHint(Component.literal("URL").withColor(GREY));
		this.valueEdit.setValue(this.selectedValue());
		this.valueEdit.setResponder(value -> this.onValueChanged(value));
		this.addRenderableWidget(this.valueEdit);

		int b3w = Math.max(44, Math.min(96, (avail - 220) / 2));
		int ew = Math.max(40, (avail - 2 * (b3w + gap) - 2 * gap) / 3);
		this.nameEdit = new EditBox(this.font, 6, y3, ew, bh, Component.literal("Layout name"));
		this.nameEdit.setMaxLength(48);
		this.nameEdit.setHint(Component.literal("Layout name").withColor(GREY));
		this.nameEdit.setValue(this.layout.name == null ? "" : this.layout.name);
		this.nameEdit.setResponder(value -> this.layout.name = value);
		this.addRenderableWidget(this.nameEdit);

		this.authorEdit = new EditBox(this.font, 6 + ew + gap, y3, ew, bh, Component.literal("Author"));
		this.authorEdit.setMaxLength(32);
		this.authorEdit.setHint(Component.literal("Author").withColor(GREY));
		this.authorEdit.setValue(this.layout.author == null ? "" : this.layout.author);
		this.authorEdit.setResponder(value -> this.layout.author = value);
		this.addRenderableWidget(this.authorEdit);

		this.descEdit = new EditBox(this.font, 6 + 2 * (ew + gap), y3, ew, bh, Component.literal("Description"));
		this.descEdit.setMaxLength(200);
		this.descEdit.setHint(Component.literal("Description").withColor(GREY));
		this.descEdit.setValue(this.layout.description == null ? "" : this.layout.description);
		this.descEdit.setResponder(value -> this.layout.description = value);
		this.addRenderableWidget(this.descEdit);

		int bx = 6 + 3 * (ew + gap);
		this.addButton(this.exportMode ? "Upload to Store" : "Export to Store", bx, y3, b3w, bh, () -> this.onExport());
		this.addButton(this.exportMode ? "Cancel" : "Reset", bx + b3w + gap, y3, b3w, bh, () -> this.onReset());
	}

	private void addButton(final String label, final int x, final int y, final int w, final int h, final Runnable action) {
		this.addRenderableWidget(
			Button.builder(Component.literal(label), button -> action.run()).bounds(x, y, w, h).build()
		);
	}

	private void clampSelection() {
		if (this.layout == null) {
			this.selType = 0;
			this.selIndex = -1;
			return;
		}
		if (this.selType == 1 && (this.selIndex < 0 || this.selIndex >= this.layout.elements.size())) {
			this.selType = 0;
			this.selIndex = -1;
		} else if (this.selType == 2 && (this.selIndex < 0 || this.selIndex >= this.layout.buttons.size())) {
			this.selType = 0;
			this.selIndex = -1;
		}
	}

	private @Nullable AxolotlLayout.Elem selectedElement() {
		if (this.selType != 1 || this.selIndex < 0 || this.selIndex >= this.layout.elements.size()) {
			return null;
		}
		return this.layout.elements.get(this.selIndex);
	}

	private @Nullable AxolotlLayout.Btn selectedButton() {
		if (this.selType != 2 || this.selIndex < 0 || this.selIndex >= this.layout.buttons.size()) {
			return null;
		}
		return this.layout.buttons.get(this.selIndex);
	}

	private String textHint() {
		if (this.selType == 1) {
			return "Element text";
		}
		if (this.selType == 2) {
			AxolotlLayout.Btn b = this.selectedButton();
			return b != null && b.custom ? "Button label" : "Vanilla button";
		}
		if (this.selType == 3) {
			return "Title text";
		}
		return "Label / text";
	}

	private String selectedText() {
		AxolotlLayout.Elem e = this.selectedElement();
		if (e != null) {
			return e.text == null ? "" : e.text;
		}
		AxolotlLayout.Btn b = this.selectedButton();
		if (b != null) {
			return b.custom && b.label != null ? b.label : "";
		}
		if (this.selType == 3) {
			return this.layout.title.text == null ? "" : this.layout.title.text;
		}
		return "";
	}

	private String selectedValue() {
		AxolotlLayout.Btn b = this.selectedButton();
		return b != null && b.custom && b.value != null ? b.value : "";
	}

	private void onTextChanged(final String value) {
		String text = value == null ? "" : value;
		AxolotlLayout.Elem e = this.selectedElement();
		if (e != null) {
			e.text = text;
			return;
		}
		AxolotlLayout.Btn b = this.selectedButton();
		if (b != null && b.custom) {
			b.label = text;
			return;
		}
		if (this.selType == 3) {
			this.layout.title.text = text;
		}
	}

	private void onValueChanged(final String value) {
		AxolotlLayout.Btn b = this.selectedButton();
		if (b != null && b.custom) {
			b.value = value == null ? "" : value;
		}
	}

	private void setStatus(final String text, final int color) {
		this.status = text;
		this.statusColor = color;
	}

	private void onRow1(final int action) {
		if (action == 0) {
			AxolotlLayout.Elem e = new AxolotlLayout.Elem();
			e.id = this.nextId("e");
			e.type = "text";
			e.text = "Text";
			e.x = 0.5F;
			e.y = 0.45F;
			e.w = 0.2F;
			e.h = 0.06F;
			e.color = "#ffffff";
			this.layout.elements.add(e);
			this.select(1, this.layout.elements.size() - 1);
			this.setStatus("Added text element. Drag it to move.", GREEN);
			this.rebuildWidgets();
		} else if (action == 1) {
			AxolotlLayout.Elem e = new AxolotlLayout.Elem();
			e.id = this.nextId("e");
			e.type = "image";
			e.image = "logo";
			e.x = 0.5F;
			e.y = 0.22F;
			e.w = 0.25F;
			e.h = 0.115F;
			this.layout.elements.add(e);
			this.select(1, this.layout.elements.size() - 1);
			this.setStatus("Added image element (logo or icon).", GREEN);
			this.rebuildWidgets();
		} else if (action == 2) {
			AxolotlLayout.Elem e = new AxolotlLayout.Elem();
			e.id = this.nextId("e");
			e.type = "rect";
			e.x = 0.5F;
			e.y = 0.5F;
			e.w = 0.22F;
			e.h = 0.1F;
			e.color = "#551de9b6";
			this.layout.elements.add(e);
			this.select(1, this.layout.elements.size() - 1);
			this.setStatus("Added shape element.", GREEN);
			this.rebuildWidgets();
		} else if (action == 3) {
			AxolotlLayout.Btn b = new AxolotlLayout.Btn();
			b.id = this.nextId("b");
			b.label = "Button";
			b.custom = true;
			b.visible = true;
			b.action = "url";
			b.value = "https://";
			b.x = 0.5F;
			b.y = 0.55F;
			b.w = 0.208F;
			b.h = 0.04F;
			this.layout.buttons.add(b);
			this.select(2, this.layout.buttons.size() - 1);
			this.setStatus("Added custom button. Set its label, URL and action.", GREEN);
			this.rebuildWidgets();
		} else if (action == 4) {
			String style = this.layout.background.style;
			if ("default".equals(style)) {
				this.layout.background.style = "solid";
			} else if ("solid".equals(style)) {
				this.layout.background.style = "gradient";
			} else {
				this.layout.background.style = "default";
			}
			this.setStatus("Background: " + this.layout.background.style + ".", GREEN);
		} else if (action == 5) {
			String next = AxolotlLayout.nextColor(this.layout.background.color1);
			int index = 0;
			for (int i = 0; i < AxolotlLayout.COLORS.length; i++) {
				if (AxolotlLayout.COLORS[i].equalsIgnoreCase(next)) {
					index = i;
					break;
				}
			}
			this.layout.background.color1 = next;
			this.layout.background.color2 = AxolotlLayout.COLORS[(index + 3) % AxolotlLayout.COLORS.length];
			if ("default".equals(this.layout.background.style)) {
				this.layout.background.style = "solid";
			}
			this.setStatus("Background colors changed.", GREEN);
		} else if (action == 6) {
			this.layout.title.show = true;
			this.select(3, -1);
			this.setStatus("Title text selected. Edit it in the text box.", GREEN);
			this.rebuildWidgets();
		} else if (action == 7) {
			this.layout.title.showLogo = !this.layout.title.showLogo;
			this.select(4, -1);
			this.setStatus(this.layout.title.showLogo ? "Logo shown. Drag it to move." : "Logo hidden.", GREEN);
			this.rebuildWidgets();
		} else if (action == 8) {
			AxolotlLayout.save(this.layout);
			this.setStatus("Layout saved. It applies on the title screen.", GREEN);
		} else {
			AxolotlLayout.save(this.layout);
			this.onClose();
		}
	}

	private void onRow2(final int action) {
		AxolotlLayout.Elem e = this.selectedElement();
		AxolotlLayout.Btn b = this.selectedButton();
		if (action == 0) {
			if (e != null) {
				e.color = AxolotlLayout.nextColor(e.color);
				this.setStatus("Element color: " + e.color + ".", GREEN);
			} else if (this.selType == 3) {
				this.layout.title.color = AxolotlLayout.nextColor(this.layout.title.color);
				this.setStatus("Title color: " + this.layout.title.color + ".", GREEN);
			} else {
				this.setStatus("Select an element or the title first.", GREY);
			}
		} else if (action == 1) {
			if (e != null) {
				e.animation = AxolotlLayout.nextAnimation(e.animation);
				this.setStatus("Animation: " + e.animation + ".", GREEN);
			} else {
				this.setStatus("Animations work on text, image and shape elements.", GREY);
			}
		} else if (action == 2) {
			if (b != null && b.custom) {
				b.action = AxolotlLayout.nextAction(b.action);
				if ("url".equals(b.action) && (b.value == null || b.value.isEmpty())) {
					b.value = "https://";
				}
				this.setStatus("Button action: " + b.action + ".", GREEN);
				this.rebuildWidgets();
			} else {
				this.setStatus("Actions work on custom buttons.", GREY);
			}
		} else if (action == 3) {
			if (e != null) {
				e.visible = !e.visible;
				this.setStatus(e.visible ? "Element shown." : "Element hidden.", GREEN);
			} else if (b != null) {
				b.visible = !b.visible;
				this.setStatus(b.visible ? "Button shown." : "Button hidden.", GREEN);
			} else if (this.selType == 3) {
				this.layout.title.show = !this.layout.title.show;
				this.setStatus(this.layout.title.show ? "Title text shown." : "Title text hidden.", GREEN);
			} else if (this.selType == 4) {
				this.layout.title.showLogo = !this.layout.title.showLogo;
				this.setStatus(this.layout.title.showLogo ? "Logo shown." : "Logo hidden.", GREEN);
			} else {
				this.setStatus("Select something first.", GREY);
			}
			this.rebuildWidgets();
		} else if (action == 4) {
			if (e != null) {
				this.layout.elements.remove(this.selIndex);
				this.selType = 0;
				this.selIndex = -1;
				this.setStatus("Element deleted.", GREEN);
				this.rebuildWidgets();
			} else if (b != null && b.custom) {
				this.layout.buttons.remove(this.selIndex);
				this.selType = 0;
				this.selIndex = -1;
				this.setStatus("Custom button deleted.", GREEN);
				this.rebuildWidgets();
			} else if (b != null) {
				this.setStatus("Vanilla buttons can be hidden with Visible, not deleted.", GREY);
			} else {
				this.setStatus("Select an element or custom button first.", GREY);
			}
		} else if (action == 5) {
			if (e != null) {
				AxolotlLayout.Elem copy = e;
				AxolotlLayout.Elem dup = new AxolotlLayout.Elem();
				dup.id = this.nextId("e");
				dup.type = copy.type;
				dup.text = copy.text;
				dup.image = copy.image;
				dup.x = copy.x + 0.03F;
				dup.y = copy.y + 0.03F;
				dup.w = copy.w;
				dup.h = copy.h;
				dup.color = copy.color;
				dup.size = copy.size;
				dup.visible = copy.visible;
				dup.animation = copy.animation;
				this.layout.elements.add(this.selIndex + 1, dup);
				this.select(1, this.selIndex + 1);
				this.setStatus("Element duplicated.", GREEN);
				this.rebuildWidgets();
			} else if (b != null && b.custom) {
				AxolotlLayout.Btn dup = new AxolotlLayout.Btn();
				dup.id = this.nextId("b");
				dup.label = b.label;
				dup.x = b.x + 0.03F;
				dup.y = b.y + 0.03F;
				dup.w = b.w;
				dup.h = b.h;
				dup.visible = b.visible;
				dup.custom = true;
				dup.action = b.action;
				dup.value = b.value;
				this.layout.buttons.add(this.selIndex + 1, dup);
				this.select(2, this.selIndex + 1);
				this.setStatus("Button duplicated.", GREEN);
				this.rebuildWidgets();
			} else {
				this.setStatus("Select an element or custom button first.", GREY);
			}
		} else if (action == 6) {
			this.moveSelected(-1);
		} else if (action == 7) {
			this.moveSelected(1);
		}
	}

	private void moveSelected(final int delta) {
		int target = this.selIndex + delta;
		if (this.selType == 1 && this.selIndex >= 0 && target >= 0 && target < this.layout.elements.size()) {
			AxolotlLayout.Elem item = this.layout.elements.remove(this.selIndex);
			this.layout.elements.add(target, item);
			this.selIndex = target;
			this.setStatus("Element moved.", GREEN);
			this.rebuildWidgets();
		} else if (this.selType == 2 && this.selIndex >= 0 && target >= 0 && target < this.layout.buttons.size()) {
			AxolotlLayout.Btn item = this.layout.buttons.remove(this.selIndex);
			this.layout.buttons.add(target, item);
			this.selIndex = target;
			this.setStatus("Button moved.", GREEN);
			this.rebuildWidgets();
		} else {
			this.setStatus("Select an element or custom button first.", GREY);
		}
	}

	private void onExport() {
		if (!this.exportMode) {
			this.exportMode = true;
			this.setStatus("Set a name, author and description, then press Upload to Store.", GREY);
			this.rebuildWidgets();
			return;
		}
		AxolotlLayout send = this.layout.copy();
		if (send.name == null || send.name.trim().isEmpty()) {
			send.name = "My Layout";
		}
		this.setStatus("Uploading layout to the store...", GREY);
		AxolotlLayout.uploadToStore(send.toJson().toString(), (code, body) -> {
			if (code >= 200 && code < 300) {
				this.status = "Exported to the store.";
				this.statusColor = GREEN;
				this.exportMode = false;
			} else {
				this.status = "Upload failed (" + code + "): " + shortText(body);
				this.statusColor = RED;
			}
			if (this.minecraft != null && this.minecraft.gui.screen() == this) {
				this.rebuildWidgets();
			}
		});
	}

	private void onReset() {
		if (this.exportMode) {
			this.exportMode = false;
			this.setStatus("Export cancelled.", GREY);
			this.rebuildWidgets();
			return;
		}
		AxolotlLayout.clearSaved();
		AxolotlLayout defs = AxolotlLayout.defaultTemplate();
		this.layout = defs != null
			? defs
			: AxolotlLayout.templateOrCapture(this.parent, this.width, this.height);
		this.selType = 0;
		this.selIndex = -1;
		this.setStatus("Reset to the default title screen.", GREEN);
		this.rebuildWidgets();
	}

	private void select(final int type, final int index) {
		this.selType = type;
		this.selIndex = index;
	}

	private String nextId(final String prefix) {
		int n = 1;
		while (this.layout.findElement(prefix + n) != null || this.layout.findButton(prefix + n) != null) {
			n++;
		}
		return prefix + n;
	}

	private static String shortText(final String raw) {
		if (raw == null) {
			return "";
		}
		String s = raw.replace('\n', ' ').replace('\r', ' ').trim();
		return s.length() > 140 ? s.substring(0, 140) + "..." : s;
	}

	/* ---------- canvas interaction ---------- */

	@Override
	public boolean mouseClicked(final MouseButtonEvent event, final boolean doubleClick) {
		boolean handled = super.mouseClicked(event, doubleClick);
		if (handled) {
			return true;
		}
		if (event.button() != 0) {
			return false;
		}
		int ph = this.previewHeight();
		if (event.y() < 0 || event.y() >= ph) {
			return false;
		}
		float fx = (float) event.x() / (float) this.width;
		float fy = (float) event.y() / (float) ph;
		if (this.selectAt(fx, fy)) {
			this.dragType = this.selType;
			this.dragIndex = this.selIndex;
			return true;
		}
		this.selType = 0;
		this.selIndex = -1;
		this.rebuildWidgets();
		return true;
	}

	private boolean selectAt(final float fx, final float fy) {
		for (int i = this.layout.buttons.size() - 1; i >= 0; i--) {
			AxolotlLayout.Btn b = this.layout.buttons.get(i);
			if (b.visible && hit(fx, fy, b.x, b.y, b.w, b.h)) {
				this.select(2, i);
				this.setStatus((b.custom ? "Custom button" : "Button") + " selected: " + b.displayLabel() + ".", GREY);
				this.rebuildWidgets();
				return true;
			}
		}
		if (this.layout.title.showLogo) {
			float logoW = this.layout.title.logoWidth;
			float logoH = logoHeightFraction(logoW, this.width, this.previewHeight());
			if (hit(fx, fy, this.layout.title.logoX, this.layout.title.logoY, logoW, logoH)) {
				this.select(4, -1);
				this.setStatus("Logo selected. Drag it to move.", GREY);
				this.rebuildWidgets();
				return true;
			}
		}
		if (this.layout.title.show) {
			Component text = Component.literal(this.layout.title.text == null ? "" : this.layout.title.text);
			float tw = this.font.width(text) / (float) this.width;
			if (hit(fx, fy, this.layout.title.x, this.layout.title.y, Math.max(tw, 0.05F), 0.05F)) {
				this.select(3, -1);
				this.setStatus("Title text selected. Drag it to move.", GREY);
				this.rebuildWidgets();
				return true;
			}
		}
		for (int i = this.layout.elements.size() - 1; i >= 0; i--) {
			AxolotlLayout.Elem e = this.layout.elements.get(i);
			if (e.visible && hit(fx, fy, e.x, e.y, Math.max(e.w, 0.06F), Math.max(e.h, 0.04F))) {
				this.select(1, i);
				this.setStatus("Element selected (" + e.type + "). Drag it to move.", GREY);
				this.rebuildWidgets();
				return true;
			}
		}
		return false;
	}

	private float logoHeightFraction(final float logoWidth, final int pw, final int ph) {
		float widthPx = logoWidth * pw;
		return (widthPx * 64.0F / 256.0F) / ph;
	}

	private static boolean hit(final float fx, final float fy, final float cx, final float cy, final float w, final float h) {
		float hw = Math.max(w, 0.02F) / 2.0F + 0.006F;
		float hh = Math.max(h, 0.02F) / 2.0F + 0.006F;
		return Math.abs(fx - cx) <= hw && Math.abs(fy - cy) <= hh;
	}

	@Override
	public boolean mouseDragged(final MouseButtonEvent event, final double dragX, final double dragY) {
		if (this.dragType == 0) {
			return super.mouseDragged(event, dragX, dragY);
		}
		int ph = this.previewHeight();
		float fx = clamp01((float) event.x() / (float) this.width);
		float fy = clamp01((float) event.y() / (float) ph);
		fx = snap(fx);
		fy = snap(fy);
		if (this.dragType == 1) {
			AxolotlLayout.Elem e = this.selectedElement();
			if (e != null) {
				e.x = fx;
				e.y = fy;
			}
		} else if (this.dragType == 2) {
			AxolotlLayout.Btn b = this.selectedButton();
			if (b != null) {
				b.x = fx;
				b.y = fy;
			}
		} else if (this.dragType == 3) {
			this.layout.title.x = fx;
			this.layout.title.y = fy;
		} else if (this.dragType == 4) {
			this.layout.title.logoX = fx;
			this.layout.title.logoY = fy;
		}
		this.dragIndex = this.selIndex;
		return true;
	}

	@Override
	public boolean mouseReleased(final MouseButtonEvent event) {
		if (this.dragType != 0) {
			this.dragType = 0;
			this.dragIndex = -1;
			return true;
		}
		return super.mouseReleased(event);
	}

	private static float clamp01(final float value) {
		return value < 0.0F ? 0.0F : value > 1.0F ? 1.0F : value;
	}

	private static float snap(final float value) {
		if (Math.abs(value - 0.5F) < 0.015F) {
			return 0.5F;
		}
		if (Math.abs(value - 0.25F) < 0.012F) {
			return 0.25F;
		}
		if (Math.abs(value - 0.75F) < 0.012F) {
			return 0.75F;
		}
		return Math.round(value * 200.0F) / 200.0F;
	}

	/* ---------- drawing ---------- */

	@Override
	public void extractRenderState(final GuiGraphicsExtractor graphics, final int mouseX, final int mouseY, final float a) {
		super.extractRenderState(graphics, mouseX, mouseY, a);
		int pw = this.width;
		int ph = this.previewHeight();
		if (this.layout != null) {
			graphics.enableScissor(0, 0, pw, ph);
			AxolotlLayoutRenderer.renderLayout(graphics, this.font, pw, ph, this.layout, true);
			this.drawSelection(graphics, pw, ph);
			graphics.disableScissor();
		}
		graphics.fill(0, ph - 1, pw, ph, 0xFF3A4454);
		Component header = Component.literal(this.exportMode ? "Customize - export to store" : "Customize");
		graphics.centeredText(this.font, header, pw / 2, 6, WHITE);
		if (this.status != null && !this.status.isEmpty()) {
			graphics.text(this.font, Component.literal(this.status), 8, 18, this.statusColor);
		}
	}

	private void drawSelection(final GuiGraphicsExtractor graphics, final int pw, final int ph) {
		float x = 0.0F;
		float y = 0.0F;
		float w = 0.0F;
		float h = 0.0F;
		boolean has = false;
		if (this.selType == 1) {
			AxolotlLayout.Elem e = this.selectedElement();
			if (e != null && e.visible) {
				x = e.x;
				y = e.y;
				w = Math.max(e.w, 0.06F);
				h = Math.max(e.h, 0.04F);
				has = true;
			}
		} else if (this.selType == 2) {
			AxolotlLayout.Btn b = this.selectedButton();
			if (b != null && b.visible) {
				x = b.x;
				y = b.y;
				w = b.w;
				h = b.h;
				has = true;
			}
		} else if (this.selType == 3 && this.layout.title.show) {
			Component text = Component.literal(this.layout.title.text == null ? "" : this.layout.title.text);
			x = this.layout.title.x;
			y = this.layout.title.y;
			w = Math.max(this.font.width(text) / (float) pw, 0.05F);
			h = 0.05F;
			has = true;
		} else if (this.selType == 4 && this.layout.title.showLogo) {
			x = this.layout.title.logoX;
			y = this.layout.title.logoY;
			w = this.layout.title.logoWidth;
			h = logoHeightFraction(w, pw, ph);
			has = true;
		}
		if (!has) {
			return;
		}
		int ix = Math.round((x - w / 2.0F) * pw) - 2;
		int iy = Math.round((y - h / 2.0F) * ph) - 2;
		int iw = Math.round(w * pw) + 4;
		int ih = Math.round(h * ph) + 4;
		graphics.outline(ix, iy, iw, ih, GOLD);
	}

	@Override
	public void onClose() {
		if (this.layout != null) {
			AxolotlLayout.save(this.layout);
		}
		this.minecraft.gui.setScreen(this.parent);
	}
}
