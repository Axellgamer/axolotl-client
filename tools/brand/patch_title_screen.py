#!/usr/bin/env python3
"""Rewrite the Axolotl title screen layout into the generated source files."""
import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RAW = REPO / "build" / "raw" / "net" / "minecraft" / "client" / "gui" / "screens" / "TitleScreen.java"
MANIFEST = REPO / "patches" / "manifest.json"
CLASS = "net/minecraft/client/gui/screens/TitleScreen"

sys.path.insert(0, str(REPO / "scripts"))
from source_edits import apply_edits, make_edits  # noqa: E402

PROFILE = '''      if (profileScreen != null) {
         topPos += spacing;
         this.addRenderableWidget(
            Button.builder(Component.literal("Edit Profile"), var1x -> this.minecraft.gui.setScreen(profileScreen.apply(this)))
               .bounds(this.width / 2 - 100, topPos, 200, 20)
               .build()
         );
      }
'''

BUTTONS = '''      int columnX = this.width / 2 - 100;
      topPos += 24;
      this.addRenderableWidget(
         Button.builder(
               Component.translatable("menu.options"),
               var1x -> this.minecraft.gui.setScreen(new OptionsScreen(this, this.minecraft.options))
            )
            .bounds(columnX, topPos, 98, 20)
            .build()
      );
      int iconX = columnX + 100;
      if (modsScreen != null) {
         net.minecraft.client.gui.components.SpriteIconButton modsIcon = net.minecraft.client.gui.components.SpriteIconButton
            .builder(Component.literal("Mods"), var1x -> this.minecraft.gui.setScreen(modsScreen.apply(this)), true)
            .width(20)
            .sprite(net.minecraft.resources.Identifier.withDefaultNamespace("axolotl/mods"), 16, 16)
            .tooltip(Component.literal("Mods"))
            .build();
         modsIcon.setPosition(iconX, topPos);
         this.addRenderableWidget(modsIcon);
         iconX += 22;
      }
      net.minecraft.client.gui.components.SpriteIconButton shadersIcon = net.minecraft.client.gui.components.SpriteIconButton
         .builder(
            Component.literal("Shaders"),
            var1x -> this.minecraft.gui.setScreen(
               new net.minecraft.client.web.shaderpack.ShaderPackScreen(this, this.minecraft.options)
            ),
            true
         )
         .width(20)
         .sprite(net.minecraft.resources.Identifier.withDefaultNamespace("axolotl/shaders"), 16, 16)
         .tooltip(Component.literal("Shaders"))
         .build();
      shadersIcon.setPosition(iconX, topPos);
      this.addRenderableWidget(shadersIcon);
      iconX += 22;
      net.minecraft.client.gui.components.SpriteIconButton customizeIcon = net.minecraft.client.gui.components.SpriteIconButton
         .builder(Component.literal("Customize"), var1x -> this.minecraft.gui.setScreen(new CustomizeScreen(this)), true)
         .width(20)
         .sprite(net.minecraft.resources.Identifier.withDefaultNamespace("axolotl/customize"), 16, 16)
         .tooltip(Component.literal("Customize"))
         .build();
      customizeIcon.setPosition(iconX, topPos);
      this.addRenderableWidget(customizeIcon);
      topPos += 24;
      if (relaysScreen != null) {
         this.addRenderableWidget(
            Button.builder(Component.literal("Relays"), var1x -> this.minecraft.gui.setScreen(relaysScreen.apply(this)))
               .bounds(columnX, topPos, 200, 20)
               .build()
         );
      } else {
         this.addRenderableWidget(
            Button.builder(Component.translatable("menu.quit"), var1x -> this.minecraft.stop())
               .bounds(columnX, topPos, 200, 20)
               .build()
         );
      }
'''

LOGO = '''      this.drawBrandLogo(graphics, this.logoRenderer.keepLogoThroughFade() ? 1.0F : widgetFade);
'''

BRAND = '''
   private void drawBrandLogo(final GuiGraphicsExtractor graphics, final float alpha) {
      Component name = Component.literal("AXOLOTL CLIENT");
      float base = this.font.width(name);
      float scale = Math.min(3.0F, (this.width - 24) / base);
      int colour = net.minecraft.util.ARGB.white(alpha);
      float x = (this.width - base * scale) / 2.0F;
      graphics.pose().pushMatrix();
      graphics.pose().translate(x + 2, 24);
      graphics.pose().scale(scale, scale);
      graphics.text(this.font, name, 0, 0, 0xFF3A0A2A);
      graphics.pose().popMatrix();
      graphics.pose().pushMatrix();
      graphics.pose().translate(x, 22);
      graphics.pose().scale(scale, scale);
      graphics.text(this.font, name, 0, 0, colour);
      graphics.pose().popMatrix();
      Component byline = Component.literal("by AXOLOCHI");
      graphics.text(
         this.font, byline, (this.width - this.font.width(byline)) / 2, 26 + (int) (9 * scale),
         colour
      );
   }

'''

NESTED = '''
   /** Placeholder for the layout editor that comes later. */
   public static final class CustomizeScreen extends Screen {
      private static final Component TITLE = Component.literal("Customize");
      private final Screen parent;

      public CustomizeScreen(final Screen parent) {
         super(TITLE);
         this.parent = parent;
      }

      @Override
      protected void init() {
         this.addRenderableWidget(
            Button.builder(CommonComponents.GUI_DONE, var1x -> this.onClose())
               .bounds(this.width / 2 - 100, this.height / 2 + 24, 200, 20)
               .build()
         );
      }

      @Override
      public void onClose() {
         this.minecraft.gui.setScreen(this.parent);
      }

      @Override
      public void extractRenderState(final GuiGraphicsExtractor graphics, final int mouseX, final int mouseY, final float a) {
         super.extractRenderState(graphics, mouseX, mouseY, a);
         Component title = Component.literal("Customize");
         graphics.text(this.font, title, (this.width - this.font.width(title)) / 2, this.height / 2 - 30, 0xFFFFFFFF);
         Component hint = Component.literal("The layout editor comes in a later update.");
         graphics.text(this.font, hint, (this.width - this.font.width(hint)) / 2, this.height / 2 - 12, 0xFFAAAAAA);
      }
   }
'''


def patch(text):
    if "CustomizeScreen" in text:
        return text
    start = text.index("      if (profileScreen != null && modsScreen != null) {")
    end = text.index("      this.addRenderableWidget(\n         new PlainTextButton(")
    text = text[:start] + PROFILE + BUTTONS + text[end:]
    old_logo = ("      this.logoRenderer.extractRenderState(graphics, this.width, "
                "this.logoRenderer.keepLogoThroughFade() ? 1.0F : widgetFade);\n")
    assert old_logo in text, "logo draw line not found"
    text = text.replace(old_logo, LOGO)
    marker = "\n   private int getHorizontalPosition("
    assert marker in text
    return text.replace(marker, BRAND + NESTED + marker, 1)


def main():
    raw = RAW.read_text(encoding="utf-8")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for output in manifest["classes"][CLASS]["outputs"]:
        path = REPO / output["path"]
        source = path.read_text(encoding="utf-8")
        desired = patch(source) if output["path"].startswith("target_teavm_263/") else source
        edits = make_edits(raw, desired)
        assert apply_edits(raw, edits) == desired
        (REPO / "patches" / output["edits"]).write_text(
            json.dumps(edits, indent=2).replace("\n", "\r\n") + "\r\n", encoding="utf-8")
        path.write_text(desired, encoding="utf-8")
        output["sha256"] = hashlib.sha256(desired.encode("utf-8")).hexdigest()
        print("patched %s (%d edits)" % (output["path"], len(edits)))
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("updated patches/manifest.json")


if __name__ == "__main__":
    main()
