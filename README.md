# Axolotl Client (base)

Minecraft: Java Edition 26.3 in the browser, built on
[webcraft](https://github.com/chiikabu/webcraft) by chiikabu (Apache-2.0).

- Hosted build: https://axellgamer.github.io/axolotl-client/
- Owned by AXOLOCHI. The port, the JVM translator and the live mod engine are
  chiikabu's work and stay under Apache-2.0 (see LICENSE and NOTICE).

The repository holds no game code and no assets. The GitHub Actions workflow
fetches the Minecraft 26.3 files from Mojang's public servers, decompiles and
patches the classes, links the plain client and the Java mod engine, prepares
the class packs and stages the site with `--mod-engine`.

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
