#!/usr/bin/env python3
"""Add the AXOLOCHI-SMP server to the generated game sources.

Runs after build.py sources and tools/brand/patch_title_screen.py. It edits the
generated Java files, rebuilds their patch edit files from the raw decompiled
source and updates the hashes in patches/manifest.json.
"""
import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MANIFEST = REPO / "patches" / "manifest.json"

sys.path.insert(0, str(REPO / "scripts"))
from source_edits import apply_edits, make_edits  # noqa: E402

SERVER_LIST = "net/minecraft/client/multiplayer/ServerList"
JOIN = "net/minecraft/client/gui/screens/multiplayer/JoinMultiplayerScreen"
LIST = "net/minecraft/client/gui/screens/multiplayer/ServerSelectionList"


def patch_server_list(text):
    if "AXOLOCHI_SMP_ADDRESS" in text:
        return text
    old = "   public void load() {\n      this.loadChecked();\n   }\n"
    assert old in text, "ServerList.load shape changed"
    text = text.replace(
        old,
        "   public void load() {\n"
        "      this.loadChecked();\n"
        "      this.pinAxolochi();\n"
        "   }\n\n"
        "   /** AXOLOCHI-SMP is always the first entry and never saved away. */\n"
        "   private void pinAxolochi() {\n"
        "      ServerData pinned = null;\n"
        "      for (int i = this.serverList.size() - 1; i >= 0; i--) {\n"
        "         ServerData server = this.serverList.get(i);\n"
        "         if (AXOLOCHI_SMP_ADDRESS.equals(server.ip)) {\n"
        "            pinned = server;\n"
        "            this.serverList.remove(i);\n"
        "         }\n"
        "      }\n"
        "      for (int i = this.hiddenServerList.size() - 1; i >= 0; i--) {\n"
        "         if (AXOLOCHI_SMP_ADDRESS.equals(this.hiddenServerList.get(i).ip)) {\n"
        "            this.hiddenServerList.remove(i);\n"
        "         }\n"
        "      }\n"
        "      if (pinned == null) {\n"
        "         pinned = new ServerData(AXOLOCHI_SMP_NAME, AXOLOCHI_SMP_ADDRESS, ServerData.Type.OTHER);\n"
        "      }\n"
        "      pinned.name = AXOLOCHI_SMP_NAME;\n"
        "      this.serverList.add(0, pinned);\n"
        "   }\n\n"
        "   public static boolean isPinnedServer(final @Nullable ServerData server) {\n"
        "      return server != null && AXOLOCHI_SMP_ADDRESS.equals(server.ip);\n"
        "   }\n",
        1,
    )
    old = "   private static final int MAX_HIDDEN_SERVERS = 16;\n"
    assert old in text
    text = text.replace(
        old,
        old
        + '   public static final String AXOLOCHI_SMP_NAME = "AXOLOCHI-SMP";\n'
        + '   public static final String AXOLOCHI_SMP_ADDRESS = "pl2.plugged.host37808";\n',
        1,
    )
    old = "   public void remove(final ServerData thing) {\n"
    assert old in text
    text = text.replace(old, old + "      if (isPinnedServer(thing)) {\n         return;\n      }\n", 1)
    old = "   public void add(final ServerData server, final boolean hidden) {\n"
    assert old in text
    text = text.replace(
        old,
        old
        + "      if (isPinnedServer(server)) {\n"
          "         this.pinAxolochi();\n"
          "         return;\n"
          "      }\n",
        1,
    )
    old = "   public void swap(final int a, final int b) {\n"
    assert old in text
    text = text.replace(
        old,
        old
        + "      if (isPinnedServer(this.get(a)) || isPinnedServer(this.get(b))) {\n"
          "         return;\n"
          "      }\n",
        1,
    )
    return text


JOIN_BANNER = '''
   private static final net.minecraft.resources.Identifier AXOLOCHI_ICON =
      net.minecraft.resources.Identifier.withDefaultNamespace("textures/gui/axolotl/server_icon.png");

   @Override
   public void extractRenderState(
         final net.minecraft.client.gui.GuiGraphicsExtractor graphics, final int mouseX, final int mouseY, final float a
      ) {
      super.extractRenderState(graphics, mouseX, mouseY, a);
      if (this.lanView) {
         return;
      }
      int cardWidth = Math.min(this.width - 20, 380);
      int cardHeight = 52;
      int x = (this.width - cardWidth) / 2;
      int y = (this.layout.getHeaderHeight() + 9) / 2 + 4;
      graphics.fill(x, y, x + cardWidth, y + cardHeight, 0xC0121318);
      graphics.fill(x, y, x + 3, y + cardHeight, 0xFF1BD96A);
      graphics.blit(
         net.minecraft.client.renderer.RenderPipelines.GUI_TEXTURED, AXOLOCHI_ICON,
         x + 8, y + (cardHeight - 40) / 2, 0.0F, 0.0F, 40, 40, 40, 40
      );
      int textX = x + 8 + 40 + 10;
      graphics.text(this.font, Component.literal("AXOLOCHI-SMP"), textX, y + 12, -1);
      graphics.text(this.font, Component.literal("pl2.plugged.host37808"), textX, y + 27, -8355712);
      graphics.text(this.font, Component.literal("AXOLOCHISMP packs: 3D weapons"), textX, y + 38, 0xFF7FE0A0);
   }

'''


def patch_join(text):
    if "AXOLOCHI_ICON" in text:
        return text.replace(
            "final GuiGraphicsExtractor graphics",
            "final net.minecraft.client.gui.GuiGraphicsExtractor graphics",
        )
    old = "      this.layout.addTitleHeader(this.title, this.font);\n      if (this.lanView) {"
    assert old in text, "JoinMultiplayerScreen.init shape changed"
    text = text.replace(
        old,
        "      this.layout.addTitleHeader(this.title, this.font);\n"
        "      if (!this.lanView) {\n"
        "         this.layout.setHeaderHeight(this.layout.getHeaderHeight() + 56);\n"
        "      }\n"
        "      if (this.lanView) {",
        1,
    )
    old = (
        "         if (entry instanceof ServerSelectionList.OnlineServerEntry && this.editButton != null) {\n"
        "            this.editButton.active = true;\n"
        "            this.deleteButton.active = true;\n"
        "         }\n"
    )
    assert old in text, "JoinMultiplayerScreen.onSelectedChange shape changed"
    text = text.replace(
        old,
        "         if (entry instanceof ServerSelectionList.OnlineServerEntry onlineEntry && this.editButton != null) {\n"
        "            boolean pinned = net.minecraft.client.multiplayer.ServerList.isPinnedServer(onlineEntry.getServerData());\n"
        "            this.editButton.active = !pinned;\n"
        "            this.deleteButton.active = !pinned;\n"
        "         }\n",
        1,
    )
    old = "      if (result && entry instanceof ServerSelectionList.OnlineServerEntry onlineServerEntry) {"
    assert text.count(old) == 2, "JoinMultiplayerScreen callback shape changed"
    text = text.replace(
        old,
        "      if (result && entry instanceof ServerSelectionList.OnlineServerEntry onlineServerEntry\n"
        "            && !net.minecraft.client.multiplayer.ServerList.isPinnedServer(onlineServerEntry.getServerData())) {",
    )
    old = "      ConnectScreen.startConnecting(this, this.minecraft, ServerAddress.parseString(data.ip), data, false, null);"
    assert old in text
    text = text.replace(
        old,
        "      if (net.minecraft.client.multiplayer.ServerList.isPinnedServer(data)) {\n"
        "         net.minecraft.client.web.AxolotlSmp.onJoin(this.minecraft);\n"
        "      }\n"
        + old,
        1,
    )
    marker = "   public void join(final ServerData data) {"
    assert marker in text
    return text.replace(marker, JOIN_BANNER + marker, 1)


def patch_list(text):
    if "AXOLOCHI_SERVER_ICON" in text:
        return text
    old = "   private static final Logger LOGGER = LogUtils.getLogger();\n"
    assert old in text
    text = text.replace(
        old,
        old
        + "   private static final Identifier AXOLOCHI_SERVER_ICON =\n"
          "      Identifier.withDefaultNamespace(\"textures/gui/axolotl/server_icon.png\");\n",
        1,
    )
    old = "         this.extractIcon(graphics, this.getContentX(), this.getContentY(), this.icon.textureLocation());"
    assert old in text, "ServerSelectionList icon draw shape changed"
    text = text.replace(
        old,
        "         this.extractIcon(\n"
        "            graphics, this.getContentX(), this.getContentY(),\n"
        "            ServerList.isPinnedServer(this.serverData) ? AXOLOCHI_SERVER_ICON : this.icon.textureLocation()\n"
        "         );",
        1,
    )
    return text


PACK_SCREEN = (
    REPO / "port263" / "java" / "net" / "minecraft" / "client" / "gui" / "screens" / "packs" / "PackSelectionScreen.java"
)

SWITCH_HELPERS = '''   /** AXOLOTL_PACK_SWITCH: one switch for the bundled AXOLOTCHISMP packs. */
   private @Nullable Button axolotlPacksButton;

   private static Component axolotlPacksLabel() {
      String mode = net.minecraft.client.web.AxolotlSmp.mode();
      return Component.literal("AXOLOTCHISMP packs: " + ("2d".equals(mode) ? "2D" : "3d".equals(mode) ? "3D" : "Off"));
   }

   private void cycleAxolotlPacks() {
      String mode = net.minecraft.client.web.AxolotlSmp.mode();
      String next = "2d".equals(mode) ? "3d" : "3d".equals(mode) ? "off" : "2d";
      net.minecraft.client.web.AxolotlSmp.setMode(next);
      net.minecraft.client.web.AxolotlSmp.apply(this.minecraft, next);
      if (this.axolotlPacksButton != null) {
         this.axolotlPacksButton.setMessage(axolotlPacksLabel());
      }
      this.reload();
   }

'''


def patch_pack_screen():
    """Add the AXOLOTCHISMP packs switch to the resource pack screen footer."""
    if not PACK_SCREEN.is_file():
        return
    text = PACK_SCREEN.read_text(encoding="utf-8")
    if "AXOLOTL_PACK_SWITCH" in text:
        return
    old = "   @Override\n   protected void init() {"
    assert old in text, "PackSelectionScreen.init shape changed"
    text = text.replace(old, SWITCH_HELPERS + old, 1)
    old = "      this.doneButton = footer.addChild(Button.builder(CommonComponents.GUI_DONE, button -> this.onClose()).build());"
    assert old in text, "PackSelectionScreen footer shape changed"
    text = text.replace(
        old,
        "      this.axolotlPacksButton = footer.addChild(\n"
        "         Button.builder(axolotlPacksLabel(), button -> this.cycleAxolotlPacks())\n"
        "            .tooltip(Tooltip.create(Component.literal(\"2D, 3D or Off for the AXOLOTCHISMP packs\")))\n"
        "            .build()\n"
        "      );\n"
        + old,
        1,
    )
    PACK_SCREEN.write_text(text, encoding="utf-8")
    print("patched PackSelectionScreen with the AXOLOTCHISMP packs switch")


PATCHERS = {
    SERVER_LIST: patch_server_list,
    JOIN: patch_join,
    LIST: patch_list,
}

# JoinMultiplayerScreen and ServerSelectionList only run from their TeaVM twins.
TWIN_ONLY = {JOIN, LIST}


def main():
    patch_pack_screen()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    written = 0
    for family, patch in PATCHERS.items():
        entry = manifest["classes"][family]
        raw = (REPO / "build" / "raw" / (family + ".java")).read_text(encoding="utf-8")
        for output in entry["outputs"]:
            path = REPO / output["path"]
            if family in TWIN_ONLY and not output["path"].startswith("target_teavm_263/"):
                continue
            if not path.is_file():
                continue
            desired = patch(path.read_text(encoding="utf-8"))
            edits = make_edits(raw, desired)
            assert apply_edits(raw, edits) == desired
            (REPO / "patches" / output["edits"]).write_text(
                json.dumps(edits, indent=2).replace("\n", "\r\n") + "\r\n", encoding="utf-8"
            )
            path.write_text(desired, encoding="utf-8")
            output["sha256"] = hashlib.sha256(desired.encode("utf-8")).hexdigest()
            written += 1
            print("patched %s (%d edits)" % (output["path"], len(edits)))
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("patched %d file(s)" % written)


if __name__ == "__main__":
    main()
