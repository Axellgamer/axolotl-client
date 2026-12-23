# Axolotl Client (base)

Minecraft: Java Edition 26.3 in the browser, built on the open-source
browser port and JVM translator by chiikabu (Apache-2.0).

- Hosted build: https://axellgamer.github.io/axolotl-client/
- Owned by AXOLOCHI. The port, the JVM translator and the live mod engine are
  chiikabu's work and stay under Apache-2.0 (see LICENSE and NOTICE).

The repository holds no game code and no assets. The GitHub Actions workflow
fetches the Minecraft 26.3 files from Mojang's public servers, decompiles and
patches the classes, links the plain client and the Java mod engine, prepares
the class packs and stages the site with `--mod-engine`.

## Launcher

The page opens on the Axolotl Client launcher. It embeds the game in the same HTML (`?game=1`), and has:

- **Instance page:** Minecraft 26.3 + Fabric 0.19.5, launch counters, and shortcuts to every section.
- **Mods:** add Fabric `.jar` files, switch mods on or off, and remove them. Mods are stored in the browser (`minecraft_web263` IndexedDB, `/config/mods/`).
- **Axolothrinth:** a Modrinth browser in the launcher. Search Fabric mods and install them in one click.
- **File manager:** browse and edit mod configs under `/config`, upload files, and delete files.
- **Settings:** render scale, 3D scene scale, graphics API, shader warm-up, start without mods, and touch controls.
- **Refresh:** the Refresh button (or F5 / Ctrl+R while the game runs) closes the game iframe, shows the launcher, and relaunches the game without reloading the page.

## Add a mod

Open the game, click **Mods...**, then **Add Mod** and choose a Fabric `.jar`
for 26.3 (or drag the file onto the page). Fabric API is installed
automatically when a mod needs it. Reload when the game asks. The list is kept
in this browser.

## Notes for step 1

- The live mod engine is staged and running: a real Fabric jar
  (AppleSkin 3.0.10+mc26.3) installs, is listed in the Mods screen, and after a
  reload its 98 classes and 2 entry points load with no error.
- Mixins are not applied for a mod that the engine was not built with:
  `mixinsAttached` stays 0 for AppleSkin, so its HUD mixins do not run yet.
  See docs/SPEED_PASS.md for the speed review of EAP Eaglercraft 26.2.
