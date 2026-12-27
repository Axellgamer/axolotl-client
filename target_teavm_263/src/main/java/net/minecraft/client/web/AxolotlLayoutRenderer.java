// Axolotl Client title-screen layout renderer.

package net.minecraft.client.web;

import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;

/**
 * Draws a saved {@link AxolotlLayout}: background, animated elements, logo, title text and, in the
 * editor preview, the button boxes.
 */
public final class AxolotlLayoutRenderer {
	private static final Identifier LOGO = Identifier.withDefaultNamespace("textures/gui/title/minecraft.png");
	private static final Identifier ICON = Identifier.withDefaultNamespace("textures/gui/axolotl/server_icon.png");

	private AxolotlLayoutRenderer() {
	}

	public static void renderTitle(
			final GuiGraphicsExtractor graphics, final float alpha, final Font font, final int width, final int height) {
		AxolotlLayout layout = AxolotlLayout.saved();
		if (layout == null) {
			drawDefaultLogo(graphics, alpha, font, width, height);
			return;
		}
		renderLayout(graphics, font, width, height, layout, false);
	}

	private static void drawDefaultLogo(
			final GuiGraphicsExtractor graphics, final float alpha, final Font font, final int width, final int height) {
		int colour = net.minecraft.util.ARGB.white(alpha);
		int logoWidth = Math.min(256, width - 24);
		int logoHeight = Math.max(1, logoWidth * 64 / 256);
		int x = (width - logoWidth) / 2;
		int y = 14;
		graphics.blit(
			RenderPipelines.GUI_TEXTURED, LOGO, x, y, 0.0F, 0.0F,
			logoWidth, logoHeight, 256, 64, 256, 64, colour
		);
		Component byline = Component.literal("by AXOLOCHI");
		graphics.text(font, byline, (width - font.width(byline)) / 2, y + logoHeight + 3, colour);
	}

	public static void renderLayout(
			final GuiGraphicsExtractor graphics,
			final Font font,
			final int width,
			final int height,
			final AxolotlLayout layout,
			final boolean drawButtons) {
		if (layout == null || width <= 0 || height <= 0) {
			return;
		}
		double time = System.currentTimeMillis() / 1000.0;

		AxolotlLayout.Bg bg = layout.background;
		if ("solid".equals(bg.style)) {
			graphics.fill(0, 0, width, height, AxolotlLayout.parseColor(bg.color1, 0xFF0A1428));
		} else if ("gradient".equals(bg.style)) {
			graphics.fillGradient(
				0, 0, width, height,
				AxolotlLayout.parseColor(bg.color1, 0xFF0A1428),
				AxolotlLayout.parseColor(bg.color2, 0xFF1B5E7A)
			);
		}

		for (int i = 0; i < layout.elements.size(); i++) {
			AxolotlLayout.Elem e = layout.elements.get(i);
			if (!e.visible) {
				continue;
			}
			float dx = 0.0F;
			float dy = 0.0F;
			float alphaMul = 1.0F;
			if ("float".equals(e.animation)) {
				dy = (float) (Math.sin(time * 1.7 + i * 0.9) * height * 0.012);
			} else if ("pulse".equals(e.animation)) {
				alphaMul = (float) (0.65 + 0.35 * Math.sin(time * 3.0 + i));
			} else if ("sway".equals(e.animation)) {
				dx = (float) (Math.sin(time * 1.3 + i * 0.7) * width * 0.01);
			}
			float cx = e.x * width + dx;
			float cy = e.y * height + dy;
			int color = withAlpha(AxolotlLayout.parseColor(e.color, 0xFFFFFFFF), alphaMul);
			if ("rect".equals(e.type)) {
				int ew = Math.max(1, Math.round(e.w * width));
				int eh = Math.max(1, Math.round(e.h * height));
				int ex = Math.round(cx) - ew / 2;
				int ey = Math.round(cy) - eh / 2;
				graphics.fill(ex, ey, ex + ew, ey + eh, color);
			} else if ("image".equals(e.type)) {
				boolean icon = "icon".equals(e.image);
				Identifier texture = icon ? ICON : LOGO;
				int texW = icon ? 40 : 256;
				int texH = icon ? 40 : 64;
				int ew = Math.max(1, Math.round(e.w * width));
				int eh = Math.max(1, Math.round(e.h * height));
				int ex = Math.round(cx) - ew / 2;
				int ey = Math.round(cy) - eh / 2;
				graphics.blit(
					RenderPipelines.GUI_TEXTURED, texture, ex, ey, 0.0F, 0.0F,
					ew, eh, texW, texH, texW, texH, color
				);
			} else {
				Component text = Component.literal(e.text == null ? "" : e.text);
				int tw = font.width(text);
				int tx = Math.round(cx - tw / 2.0F);
				int ty = Math.round(cy) - 4;
				if (e.rotate == 0.0F) {
					graphics.text(font, text, tx, ty, color);
				} else {
					graphics.pose().pushMatrix();
					graphics.pose().rotateAbout((float) Math.toRadians(e.rotate), cx, cy);
					graphics.text(font, text, tx, ty, color);
					graphics.pose().popMatrix();
				}
			}
		}

		AxolotlLayout.Title title = layout.title;
		if (title.showLogo) {
			int lw = Math.max(40, Math.round(title.logoWidth * width));
			int lh = Math.max(10, lw * 64 / 256);
			int lx = Math.round(title.logoX * width) - lw / 2;
			int ly = Math.round(title.logoY * height) - lh / 2;
			graphics.blit(
				RenderPipelines.GUI_TEXTURED, LOGO, lx, ly, 0.0F, 0.0F,
				lw, lh, 256, 64, 256, 64, 0xFFFFFFFF
			);
		}
		if (title.show) {
			Component text = Component.literal(title.text == null ? "" : title.text);
			graphics.centeredText(
				font, text,
				Math.round(title.x * width),
				Math.round(title.y * height) - 4,
				AxolotlLayout.parseColor(title.color, 0xFFFFFFFF)
			);
		}

		if (drawButtons) {
			for (int i = 0; i < layout.buttons.size(); i++) {
				AxolotlLayout.Btn b = layout.buttons.get(i);
				if (!b.visible) {
					continue;
				}
				int bw = Math.max(20, Math.round(b.w * width));
				int bh = Math.max(12, Math.round(b.h * height));
				int bx = Math.round(b.x * width) - bw / 2;
				int by = Math.round(b.y * height) - bh / 2;
				graphics.fill(bx, by, bx + bw, by + bh, 0xC010141A);
				graphics.outline(bx, by, bw, bh, 0xFF3A4454);
				String label = b.custom ? b.displayLabel() : b.label;
				graphics.centeredText(
					font,
					Component.literal(label == null ? "" : label),
					bx + bw / 2,
					by + (bh - 8) / 2,
					0xFFE6E6E6
				);
			}
		}
	}

	private static int withAlpha(final int color, final float mul) {
		int alpha = Math.round(((color >>> 24) & 0xFF) * mul);
		if (alpha < 0) {
			alpha = 0;
		}
		if (alpha > 255) {
			alpha = 255;
		}
		return (color & 0x00FFFFFF) | (alpha << 24);
	}
}
