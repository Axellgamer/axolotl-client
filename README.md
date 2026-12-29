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

The page opens on the Axolotl Client launcher (build-38). It embeds the game in the same HTML (`?game=1`), and has:

- **Home:** profiles, launch and launch offline buttons, profile cards for Mods, Resource Packs, Saves, Multiplayer, Shader Pack and Screenshots, and the current version strip.
- **Mods:** list installed Fabric `.jar` mods (name, file size, icon), switch mods on or off, remove them, import `.jar`/`.zip` files (button or drag-and-drop), and download a stored mod file. Mods live in the browser (`minecraft_web263` IndexedDB, `/config/mods/`).
- **Profiles:** create, switch, edit (name, Minecraft version, Fabric version), duplicate, delete, export and import profiles. Profiles are saved in this browser and keep launches.
- **Axolothrinth:** a Modrinth and CurseForge browser in the launcher. Search and install Fabric mods with their required dependencies (Minecraft 26.3, Fabric; Fabric API is added automatically), and browse and install Fabric Modrinth modpacks (`.mrpack`) and CurseForge modpacks (`.zip` with `manifest.json`) with sha1 checks, overrides in `/config`, and a Remove button on the Mods and Resource Packs pages. Each result shows its source (Modrinth or CurseForge). CurseForge is hidden with a clear message until the proxy URL is configured (see below).
- **Resource packs:** add and remove `.zip` packs and enable or disable packs. A pack that cannot load is skipped with a message in the game log.
- **Saves, Multiplayer, Screenshots:** list and remove worlds, launch with a world link, the AXOLOCHI-SMP server entry and saved servers, and real `/screenshots` files with home-screen selection and import.
- **File manager:** browse and edit mod configs under `/config`, upload files, and delete files.
- **Settings:** render scale, 3D scene scale, graphics API, shader warm-up, start without mods, touch controls, and the **Dev password** field that unlocks dev tools (Mod Reports).
- **Refresh:** the top bar **Refresh** button fetches fresh data (mod report statuses, mods, packs, saves) and redraws the current launcher page without reloading. While the game runs, the game bar Refresh button (or F5 / Ctrl+R) closes the game iframe and relaunches the game without reloading the page.
- **Mod reports:** **Axolothrinth** has a **Report** button on each mod, and confirmed mods show a green **Working** or red **Broken** overlay. The **Mod Reports** page (Mods page button, or dev tools in Settings) lists pending reports with their text and startup error log; the dev can **Confirm Working**, **Confirm Broken** or **Reject**. Confirmed mods appear under **Working mods** and **Broken mods**. In the game's Mods screen (Modrinth and CurseForge tabs) select a mod and press **Broken or Work** (also on the mod details screen) to send the same report; the overlay shows in the list and on the details header. Matching uses the mod slug, title and ID, so the same mod on Modrinth and CurseForge gets the same overlay. No new build is needed: the game and launcher fetch the latest confirmed list.
- **Customize (in game):** the title screen **Customize** button opens a FancyMenu-style layout editor. Drag the logo, title, buttons, text, images and shapes to move them. Edit the background (default, solid, gradient and colors), title text and color, hide, resize, duplicate or reorder elements, add animations (float, pulse, sway), and add custom buttons that open a URL or a game screen. The layout is saved in this browser (`axolotl.layout`) and applies to the title screen. **Export to Store** uploads it with a name, author and description.
- **Store:** lists the shared title-screen layouts from the layout store with a live preview. **Apply** sets the layout for this browser (it shows on the next title screen), and **Download** saves the layout JSON. The store shows a clear message when no store Worker is configured.
- **Tasks, Account, Search, Help, News, Share:** real task list for downloads and installs, launcher account name/picture, local search, help, release notes, and profile JSON sharing. Skins and Music show honest "not available yet" messages.

## Relays

The build includes the two public relays (`wss://pengu.cyou` and
`wss://deckparty.online`) from `relays.txt`. The site and the single-file HTML
bake them in with the obfuscated key and table from `scripts/encode_relays.py`.
They need no token. The in-game **Relays** menu lists them for Java servers,
LAN worlds and Microsoft sign-in. For other relays, pass `--relays <file>` to
the site and single-file steps, or use a private ignored `relays.local.txt`.
Never put a relay token in a tracked public file.

## Add a mod

Open the game, click **Mods...**, then **Add Mod** and choose a Fabric `.jar`
for 26.3 (or drag the file onto the page). Fabric API is installed
automatically when a mod needs it. Reload when the game asks. The list is kept
in this browser. When the CurseForge proxy is configured, the Mods screen also
has a **CurseForge** tab for browsing and installing CurseForge mods.

## Layout store

The layout store is a second Cloudflare Worker (`worker/layout-store.js`) with a KV namespace named `axolotl-layout-store`. The build job deploys it and reads the URL into the staged site and the single-file HTML. The CurseForge Worker and the layout store Worker share the same Cloudflare secrets (`CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`; the token also needs Workers KV Storage edit permission for the layout store).

If the deploy is skipped, the Store page stays visible but says the store is not configured. To use a fixed Worker URL instead, add a repository **Variable** named `LAYOUT_STORE_URL` with the public Worker URL (for example `https://axolotl-layout-store.<your-subdomain>.workers.dev`).

The Worker accepts `POST /layouts` with a layout JSON object (64 KB limit) and `GET /layouts` returns the latest layouts. No API key is stored in the browser or the single-file download.

## Touch controls

Phones and tablets use the WebCraft touch controls. The movement pad on the left is a four-arrow D-pad or a joystick; tap the gear button to switch between them in the Touch Controls panel. The panel also sets button size, button opacity, canvas tap (tap to use, hold to break) and the extra keys (Pick, Drop, Swap). The right side has the action buttons: attack, use, jump, sneak and sprint. Desktop input is unchanged, and the controls only appear on touch devices or with `?touch=1`.

## Mod report store

The mod report store is a third Cloudflare Worker (`worker/mod-reports.js`) named `mod-reports`, with a KV namespace named `axolotl-mod-reports` bound as `REPORTS`. The build job creates the namespace, deploys the Worker and writes the URL into the staged site and the single-file HTML as `axolotl-mod-reports`. You can also set a repository **Variable** named `MOD_REPORTS_URL`, or put the Worker URL in `branding/mod-reports.txt`.

If the Worker answers HTTP 404 with `error code: 1042`, the script does not exist in the Cloudflare account. Run the Pages workflow with `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` set, or deploy `worker/mod-reports.js` by hand with the `REPORTS` binding. Without the binding the Worker now answers `REPORTS storage is not set up` instead of failing on a KV call.

- `POST /reports` sends a report: `title`, `slug`, `modId`, `source`, `verdict` (`working` or `broken`), `report` text and optional `log` (the startup error log).
- `GET /status` returns the confirmed working and broken mods (public, used by the launcher and the game overlay).
- `GET /reports`, `POST /admin/check` and `POST /reports/confirm` need the dev password in the `X-Admin-Password` header or the request body. The default dev password is the one in the launcher Settings page (`axolochiandfriends`). Set the Worker secret `ADMIN_PASSWORD` to change it.

The Worker holds pending reports until the dev confirms or rejects them. A confirmed report writes alias keys for the mod slug, title and ID, so both Modrinth and CurseForge listings show the overlay.

## Turn on CurseForge

CurseForge requires a private API key. The key is never put in the site JS or
the single-file HTML download: the build deploys a small Cloudflare Worker
(`worker/curseforge-proxy.js`) that adds the key server-side, and the launcher
only knows the Worker URL.

1. In GitHub, open the repository **Settings → Secrets and variables → Actions**.
2. Under **Secrets**, make sure `CURSEFORGE_API_KEY` exists (the owner's CurseForge API key). Then add two repository secrets:
   - `CLOUDFLARE_API_TOKEN`: a Cloudflare API token with **Workers Scripts: Edit** permission.
   - `CLOUDFLARE_ACCOUNT_ID`: your Cloudflare account ID.
3. Under **Variables**, add `CURSEFORGE_PROXY_URL` with the public Worker URL, for example `https://axolotl-curseforge-proxy.<your-subdomain>.workers.dev`. You can read the exact URL from the Cloudflare dashboard after the first deploy, or from the `Deploy CurseForge proxy Worker` job log (wrangler prints the deployed URL).
4. Push to `main` or run the **Build and deploy Axolotl Client** workflow. The `curseforge-proxy` job deploys `worker/curseforge-proxy.js` as the Worker `axolotl-curseforge-proxy`; the `build` job reads `CURSEFORGE_PROXY_URL` and embeds only that URL into the staged site and the single-file HTML.
5. Open the site. **Axolothrinth** now shows a **Source: CurseForge** button, and the in-game Mods screen shows a **CurseForge** tab.

If the two Cloudflare secrets are missing, the `curseforge-proxy` job is skipped
with a notice and the build stays green. If `CURSEFORGE_PROXY_URL` is empty, the
CurseForge tab stays hidden and the launcher says why.

The Worker only allows the CurseForge endpoints the launcher needs (`/v1/mods/search`, `/v1/mods/{id}`, `/v1/mods/{id}/files`, `/v1/mods/{id}/files/{fileId}`, `/v1/mods/{id}/files/{fileId}/download-url`) and downloads only from CurseForge's `forgecdn.net` CDN. The key is added with the `x-api-key` header inside the Worker and is never returned to the browser.

## Notes for step 1

- The live mod engine is staged and running: a real Fabric jar
  (AppleSkin 3.0.10+mc26.3) installs, is listed in the Mods screen, and after a
  reload its 98 classes and 2 entry points load with no error.
- Mixins are not applied for a mod that the engine was not built with:
  `mixinsAttached` stays 0 for AppleSkin, so its HUD mixins do not run yet.
  See docs/SPEED_PASS.md for the speed review of EAP Eaglercraft 26.2.
- `GET /reports`, `POST /admin/check` and `POST /reports/confirm` need the dev password in the `X-Admin-Password` header or the request body. The default dev password is the one in the launcher Settings page (`axolochiandfriends`). Set the Worker secret `ADMIN_PASSWORD` to change it.

The Worker holds pending reports until the dev confirms or rejects them. A confirmed report writes alias keys for the mod slug, title and ID, so both Modrinth and CurseForge listings show the overlay.

## Community config store

The Performance page in the launcher and the in-game Performance screen read their config list from `configs/community.json`. The list is embedded into the staged page at build time and also fetched live from a Cloudflare Worker (`worker/community-configs.js`) named `axolotl-community-configs`, with a KV namespace named `axolotl-community-configs` bound as `CONFIGS`.

- Run the **Deploy community config service** workflow, or deploy `worker/community-configs.js` by hand with the `CONFIGS` binding.
- Put the Worker URL in the repository **Variable** `COMMUNITY_CONFIGS_URL`, or in `branding/community-configs.txt` for local builds. The build writes it into the page as the `axolotl-community-configs` meta tag.
- Players press **Send your config** on the Performance page. The config waits for approval.
- The dev opens **Pending configs** on the same page with the dev password and presses Approve or Reject (`/pending`, `/approve`, `/reject`). Approved configs appear in `GET /list` at once, with no new build.
- The **Sync community configs** workflow runs every day and writes the approved list into `configs/community.json`. That commit starts the normal Pages build, so the site and the offline HTML ship the new list too.

The default dev password is `axolochiandfriends`. Set the Worker secret `ADMIN_PASSWORD` to change it.

## Turn on CurseForge
