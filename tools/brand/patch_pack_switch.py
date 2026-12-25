#!/usr/bin/env python3
"""Put the AXOLOTCHISMP packs switch into the resource pack screen.

Runs after tools/brand/patch_axolotl_game.py and before the game is compiled.
The screen lives in the JVM port, where the browser helper class is not on the
class path, so the screen gets two small hooks and the web pack manager fills
them in at boot.
"""
import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MANIFEST = REPO / "patches" / "manifest.json"
CLASS = "net/minecraft/client/gui/screens/packs/PackSelectionScreen"
SCREEN = REPO / "port263" / "java" / "net" / "minecraft" / "client" / "gui" / "screens" / "packs" / "PackSelectionScreen.java"
WEB_PACKS = REPO / "target_teavm_263" / "src" / "main" / "java" / "net" / "minecraft" / "client" / "web" / "WebPacks.java"

OLD_HELPERS = '''   /** AXOLOTL_PACK_SWITCH: one switch for the bundled AXOLOTCHISMP packs. */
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

NEW_HELPERS = '''   /** AXOLOTL_PACK_SWITCH: one switch for the bundled AXOLOTCHISMP packs. */
   private @Nullable Button axolotlPacksButton;
   @Nullable public static Supplier<Component> axolotlPacksLabelOverride;
   @Nullable public static Runnable axolotlPacksCycleOverride;

   private static Component axolotlPacksLabel() {
      Supplier<Component> label = axolotlPacksLabelOverride;
      return label != null ? label.get() : Component.literal("AXOLOTCHISMP packs");
   }

   private void cycleAxolotlPacks() {
      Runnable cycle = axolotlPacksCycleOverride;
      if (cycle == null) {
         return;
      }
      cycle.run();
      if (this.axolotlPacksButton != null) {
         this.axolotlPacksButton.setMessage(axolotlPacksLabel());
      }
      this.reload();
   }
'''

OLD_BUTTON = '''      this.axolotlPacksButton = footer.addChild(
         Button.builder(axolotlPacksLabel(), button -> this.cycleAxolotlPacks())
            .tooltip(Tooltip.create(Component.literal("2D, 3D or Off for the AXOLOTCHISMP packs")))
            .build()
      );
'''

NEW_BUTTON = '''      if (axolotlPacksLabelOverride != null && axolotlPacksCycleOverride != null) {
         this.axolotlPacksButton = footer.addChild(
            Button.builder(axolotlPacksLabel(), button -> this.cycleAxolotlPacks())
               .tooltip(Tooltip.create(Component.literal("2D, 3D or Off for the AXOLOTCHISMP packs")))
               .build()
         );
      }
'''


def patch_screen(path=SCREEN):
    """Move the switch onto hooks so the JVM port does not reference the web package."""
    text = path.read_text(encoding="utf-8")
    if "axolotlPacksLabelOverride" in text:
        return False
    if OLD_HELPERS not in text:
        raise SystemExit("patch_pack_switch: switch helpers missing in %s" % path.name)
    text = text.replace(OLD_HELPERS, NEW_HELPERS, 1)
    if OLD_BUTTON not in text:
        raise SystemExit("patch_pack_switch: switch button missing in %s" % path.name)
    text = text.replace(OLD_BUTTON, NEW_BUTTON, 1)
    path.write_text(text, encoding="utf-8")
    return True


def update_manifest(path=SCREEN, manifest_path=MANIFEST):
    """Keep the patch manifest hash in sync with the rewritten screen source."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entry = manifest["classes"][CLASS]
    rel = path.resolve().relative_to(REPO.resolve()).as_posix()
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    changed = False
    for output in entry["outputs"]:
        if output["path"] == rel and output["sha256"] != digest:
            output["sha256"] = digest
            changed = True
    if changed:
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return changed


def wire_web_packs(path=WEB_PACKS):
    """Fill the hooks from the web pack manager, which sits next to AxolotlSmp."""
    text = path.read_text(encoding="utf-8")
    if "axolotlPacksCycleOverride = AxolotlSmp" in text:
        return False
    old = "\t\tPackSelectionScreen.drainPendingInstalledPacksOverride = WebPacks::drainPendingInstalledPacks;\n"
    if old not in text:
        raise SystemExit("patch_pack_switch: WebPacks.install shape changed")
    text = text.replace(
        old,
        old
        + "\t\tPackSelectionScreen.axolotlPacksLabelOverride = AxolotlSmp::screenLabel;\n"
        + "\t\tPackSelectionScreen.axolotlPacksCycleOverride = AxolotlSmp::cycleScreenMode;\n",
        1,
    )
    path.write_text(text, encoding="utf-8")
    return True


def main():
    screen = patch_screen()
    manifest = update_manifest()
    wire = wire_web_packs()
    print("pack switch screen %s, manifest %s, web hooks %s" % (
        "patched" if screen else "already patched",
        "updated" if manifest else "in sync",
        "wired" if wire else "already wired"))


if __name__ == "__main__":
    main()
