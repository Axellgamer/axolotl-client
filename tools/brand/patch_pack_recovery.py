#!/usr/bin/env python3
"""Make the client's resource reload path fail soft.

Runs inside tools/brand/patch_axolotl_game.py, before the game jar is
compiled. It edits the generated Java for Minecraft.java and Options.java,
rebuilds their patch edit files from the raw decompiled source and updates
patches/manifest.json.

What it changes:
  * a pack whose file is missing is dropped from the selection before a reload;
  * a pack that cannot open no longer fails the whole reload;
  * a failed reload shows a readable line in the client log and keeps the game
    running instead of stopping or disconnecting the player.

The web pack manager fills Options.web263PrunePacks at boot, so Minecraft.java
does not need to reference the web package that the jar does not compile.
"""
import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MANIFEST = REPO / "patches" / "manifest.json"

sys.path.insert(0, str(REPO / "scripts"))
from source_edits import apply_edits, make_edits  # noqa: E402

BOOT_OLD = """         List<String> loadingPacks = List.copyOf(this.resourcePackRepository.getSelectedIds());
         List<PackResources> packs = this.resourcePackRepository.openAllSelected();
"""

BOOT_NEW = """         if (Options.web263PrunePacks != null && Options.web263PrunePacks.test(this.resourcePackRepository)) {
            this.options.save();
         }
         List<String> loadingPacks = List.copyOf(this.resourcePackRepository.getSelectedIds());
         List<PackResources> packs = this.web263OpenPacksSafely();
"""

RELOAD_OLD = """            this.resourcePackRepository.reload();
            List<String> loadingPacks = List.copyOf(this.resourcePackRepository.getSelectedIds());
            List<PackResources> packs = this.resourcePackRepository.openAllSelected();
"""

RELOAD_NEW = """            this.resourcePackRepository.reload();
            if (Options.web263PrunePacks != null && Options.web263PrunePacks.test(this.resourcePackRepository)) {
               this.options.save();
            }
            List<String> loadingPacks = List.copyOf(this.resourcePackRepository.getSelectedIds());
            List<PackResources> packs = this.web263OpenPacksSafely();
"""

ROLLBACK_OLD = """      if (!this.lastGoodPacks.isEmpty() || this.resourcePackRepository.getSelectedIds().size() > 1) {
         this.clearResourcePacksOnError(t, null, loadCookie);
      } else {
         Util.throwAsRuntime(t);
      }
"""

ROLLBACK_NEW = """      if (!this.lastGoodPacks.isEmpty() || this.resourcePackRepository.getSelectedIds().size() > 1) {
         this.clearResourcePacksOnError(t, null, loadCookie);
      } else {
         // AXOLOTL_PACK_RECOVERY: a pack that cannot load must not stop the game or the server step.
         LOGGER.info("[axolotl] Resource reload failed with no extra pack to drop: {}. The game continues.", t.toString());
         this.addResourcePackLoadFailToast(Component.literal("A resource pack could not load. The game continues; see the log."));
      }
"""

CLEAR_OLD = """      this.reloadResourcePacks(true, loadCookie).thenRunAsync(() -> this.addResourcePackLoadFailToast(message), this);
"""

CLEAR_NEW = """      try {
         this.reloadResourcePacks(true, loadCookie)
            .thenRunAsync(() -> this.addResourcePackLoadFailToast(message), this)
            .exceptionally(failure -> {
               LOGGER.info("[axolotl] The fallback reload failed too: {}. Keeping the game running with the default pack.", failure.toString());
               return null;
            });
      } catch (Throwable failure) {
         LOGGER.info("[axolotl] The fallback reload could not start: {}. Keeping the game running.", failure.toString());
      }
"""

TOAST_OLD = """   private void addResourcePackLoadFailToast(final @Nullable Component message) {
      ToastManager toastManager = this.gui.toastManager();
      SystemToast.addOrUpdate(toastManager, SystemToastId.PACK_LOAD_FAILURE, Component.translatable("resourcePack.load_fail"), message);
   }
"""

TOAST_NEW = """   private void addResourcePackLoadFailToast(final @Nullable Component message) {
      ToastManager toastManager = this.gui.toastManager();
      SystemToast.addOrUpdate(
         toastManager,
         SystemToastId.PACK_LOAD_FAILURE,
         Component.literal("Resource packs skipped"),
         message == null ? Component.literal("The game continues. Open the log to see which pack failed.") : message
      );
   }

   /** AXOLOTL_PACK_RECOVERY: one pack that cannot open must not fail the whole reload. */
   private List<PackResources> web263OpenPacksSafely() {
      try {
         return this.resourcePackRepository.openAllSelected();
      } catch (Throwable failure) {
         LOGGER.info("[axolotl] A resource pack could not open: {}. Dropping the extra packs.", failure.toString());
         this.web263ResetPacks();
         try {
            return this.resourcePackRepository.openAllSelected();
         } catch (Throwable again) {
            LOGGER.info("[axolotl] The remaining packs could not open: {}. Continuing with the built-in pack only.", again.toString());
            this.web263ResetPacks();
            return List.of();
         }
      }
   }

   /** AXOLOTL_PACK_RECOVERY: clear extra packs so the next reload reads only the built-in packs. */
   private void web263ResetPacks() {
      try {
         this.resourcePackRepository.setSelected(Collections.emptyList());
         this.options.resourcePacks.clear();
         this.options.incompatibleResourcePacks.clear();
         this.options.save();
      } catch (Throwable failure) {
         LOGGER.info("[axolotl] Could not reset the pack selection: {}", failure.toString());
      }
   }

   /** AXOLOTL_PACK_RECOVERY: finish the pack step instead of disconnecting when a reload cannot start. */
   private void web263SkipFailedReload(final Throwable failure) {
      LOGGER.info("[axolotl] The resource reload could not start: {}. The game continues.", failure.toString());
      this.web263ResetPacks();
      this.addResourcePackLoadFailToast(Component.literal("A resource pack could not load. The game continues with the default pack. See the log."));
   }
"""

START_OLD = """            } catch (Throwable failure) {
               this.modelManager.web263ReloadFailed(failure);
               throw failure;
            }
"""

START_NEW = """            } catch (Throwable failure) {
               this.modelManager.web263ReloadFailed(failure);
               this.web263SkipFailedReload(failure);
               result.complete(null);
               return result;
            }
"""

OPTIONS_OLD = "   public static java.util.function.@Nullable BiPredicate<List<String>, List<String>> web263PacksChanged;\n"

OPTIONS_NEW = (
    OPTIONS_OLD
    + "   /** AXOLOTL_PACK_RECOVERY: the web pack manager drops packs that cannot load. */\n"
    + "   public static java.util.function.@Nullable Predicate<net.minecraft.server.packs.repository.PackRepository> web263PrunePacks;\n"
)

MINECRAFT_EDITS = [
    ("boot reload", BOOT_OLD, BOOT_NEW),
    ("manual reload", RELOAD_OLD, RELOAD_NEW),
    ("rollback", ROLLBACK_OLD, ROLLBACK_NEW),
    ("fallback reload", CLEAR_OLD, CLEAR_NEW),
    ("toasts and helpers", TOAST_OLD, TOAST_NEW),
    ("reload start", START_OLD, START_NEW),
]

FAMILIES = [
    ("net/minecraft/client/Minecraft", MINECRAFT_EDITS),
    ("net/minecraft/client/Options", [("prune hook", OPTIONS_OLD, OPTIONS_NEW)]),
]


def patch_text(text, edits, name):
    for label, old, new in edits:
        if new in text:
            continue
        if old not in text:
            raise SystemExit("patch_pack_recovery: %s shape changed in %s" % (label, name))
        text = text.replace(old, new, 1)
    return text


def main():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    written = 0
    for family, edits in FAMILIES:
        entry = manifest["classes"][family]
        raw_path = REPO / "build" / "raw" / (family + ".java")
        if not raw_path.is_file():
            raise SystemExit("patch_pack_recovery: raw source missing for %s" % family)
        raw = raw_path.read_text(encoding="utf-8")
        for output in entry["outputs"]:
            path = REPO / output["path"]
            if not path.is_file():
                continue
            current = path.read_text(encoding="utf-8")
            desired = patch_text(current, edits, family)
            if desired == current:
                print("pack recovery already applied in %s" % output["path"])
                continue
            edits_json = make_edits(raw, desired)
            assert apply_edits(raw, edits_json) == desired
            (REPO / "patches" / output["edits"]).write_text(
                json.dumps(edits_json, indent=2).replace("\n", "\r\n") + "\r\n", encoding="utf-8"
            )
            path.write_text(desired, encoding="utf-8")
            output["sha256"] = hashlib.sha256(desired.encode("utf-8")).hexdigest()
            written += 1
            print("patched %s (%d edits)" % (output["path"], len(edits_json)))
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("patched %d file(s)" % written)


if __name__ == "__main__":
    main()
