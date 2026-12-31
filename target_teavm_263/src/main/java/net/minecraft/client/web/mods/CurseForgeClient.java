package net.minecraft.client.web.mods;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.function.BiConsumer;
import java.util.function.Consumer;
import org.jspecify.annotations.Nullable;
import org.teavm.jso.JSBody;
import org.teavm.jso.JSFunctor;
import org.teavm.jso.JSObject;
import org.teavm.jso.typedarrays.Int8Array;
import net.minecraft.client.web.WebPacks;
import net.minecraft.client.web.shaderpack.ShaderPacks;

/**
 * CurseForge support for the in-game Mods screen. All requests go through the
 * public Cloudflare Worker proxy, which adds the private API key server-side.
 */
final class CurseForgeClient {
	private static final String MC_VERSION = "26.3";
	private static final long FABRIC_API_MOD_ID = 306612L;

	private CurseForgeClient() {
	}

	static boolean isCurseForgeId(final String id) {
		return id != null && id.startsWith("cf:");
	}

	static boolean isConfigured() {
		return !jsProxyBase().isEmpty();
	}

	private static String numericId(final String idOrSlug) {
		String s = idOrSlug == null ? "" : idOrSlug.trim();
		if (s.startsWith("cf:")) {
			s = s.substring(3);
		}
		int colon = s.indexOf(':');
		if (colon >= 0) {
			s = s.substring(0, colon);
		}
		if (s.isEmpty()) {
			return "";
		}
		for (int i = 0; i < s.length(); i++) {
			char c = s.charAt(i);
			if (c < '0' || c > '9') {
				return "";
			}
		}
		return s;
	}

	private static String fileIdFromVersion(final ModrinthClient.ProjectVersion version) {
		if (version == null) {
			return "";
		}
		String id = version.id == null ? "" : version.id;
		int first = id.indexOf(':');
		if (first < 0) {
			return "";
		}
		int second = id.indexOf(':', first + 1);
		if (second < 0) {
			return "";
		}
		return id.substring(second + 1);
	}

	/* ---------- search / details / versions ---------- */

	static String normalizeType(final String projectType) {
		String t = projectType == null ? "" : projectType.trim().toLowerCase(Locale.ROOT);
		return "resourcepack".equals(t) || "shader".equals(t) ? t : "mod";
	}

	private static int classIdFor(final String type) {
		return "resourcepack".equals(type) ? 12 : ("shader".equals(type) ? 6552 : 6);
	}

	static void search(
			final int gen,
			final String query,
			final String sort,
			final int offset,
			final int limit,
			final Consumer<ModrinthClient.SearchResult> onSuccess,
			final Consumer<String> onError) {
		search(gen, query, "mod", sort, offset, limit, onSuccess, onError);
	}

	static void search(
			final int gen,
			final String query,
			final String projectType,
			final String sort,
			final int offset,
			final int limit,
			final Consumer<ModrinthClient.SearchResult> onSuccess,
			final Consumer<String> onError) {
		if (!isConfigured()) {
			onError.accept("CurseForge proxy is not configured");
			return;
		}
		final String type = normalizeType(projectType);
		int sortField = 2;
		if ("downloads".equals(sort)) {
			sortField = 6;
		} else if ("newest".equals(sort)) {
			sortField = 11;
		} else if ("updated".equals(sort)) {
			sortField = 3;
		}
		StringBuilder path = new StringBuilder("/v1/mods/search?gameId=432&classId=" + classIdFor(type));
		if ("mod".equals(type)) {
			path.append("&gameVersion=").append(MC_VERSION).append("&modLoaderType=4");
		}
		path.append("&index=").append(Math.max(0, offset));
		path.append("&pageSize=").append(Math.max(1, Math.min(50, limit)));
		path.append("&sortField=").append(sortField).append("&sortOrder=desc");
		if (query != null && !query.trim().isEmpty()) {
			path.append("&searchFilter=").append(jsEncode(query.trim()));
		}
		httpGetJson(path.toString(), root -> {
			try {
				JsonObject obj = root.isJsonObject() ? root.getAsJsonObject() : new JsonObject();
				JsonArray arr = obj.has("data") && obj.get("data").isJsonArray() ? obj.getAsJsonArray("data") : new JsonArray();
				List<ModrinthClient.ProjectHit> hits = new ArrayList<>();
				for (JsonElement el : arr) {
					if (el != null && el.isJsonObject()) {
						hits.add(hitFromMod(el.getAsJsonObject(), type));
					}
				}
				int rawCount = hits.size();
				int total = rawCount;
				if (obj.has("pagination") && obj.get("pagination").isJsonObject()) {
					total = intOf(obj.getAsJsonObject("pagination"), "totalCount", rawCount);
				}
				onSuccess.accept(new ModrinthClient.SearchResult(
					hits, Math.max(0, offset), limit, rawCount, Math.max(0, offset) + rawCount, total,
					"", MC_VERSION, "", "CurseForge", "direct"));
			} catch (Throwable e) {
				onError.accept("Failed to parse CurseForge results: " + e.getMessage());
			}
		}, onError);
	}

	private static ModrinthClient.ProjectHit hitFromMod(final JsonObject p, final String projectType) {
		long modId = longOf(p, "id", 0L);
		String slug = strOf(p, "slug", "");
		if (slug.isEmpty()) {
			slug = String.valueOf(modId);
		}
		String title = strOf(p, "name", slug);
		String summary = strOf(p, "summary", "");
		String author = "";
		if (p.has("authors") && p.get("authors").isJsonArray() && p.getAsJsonArray("authors").size() > 0) {
			JsonElement a = p.getAsJsonArray("authors").get(0);
			if (a != null && a.isJsonObject()) {
				author = strOf(a.getAsJsonObject(), "name", "");
			}
		}
		String icon = "";
		if (p.has("logo") && p.get("logo").isJsonObject()) {
			JsonObject logo = p.getAsJsonObject("logo");
			icon = strOf(logo, "thumbnailUrl", "");
			if (icon.isEmpty()) {
				icon = strOf(logo, "url", "");
			}
		}
		List<String> categories = namedList(p, "categories");
		boolean isMod = "mod".equals(projectType);
		return new ModrinthClient.ProjectHit(
			"cf:" + modId,
			slug,
			title,
			summary,
			author,
			projectType,
			icon,
			longOf(p, "downloadCount", 0L),
			0L,
			"",
			MC_VERSION,
			true,
			isMod ? "required" : "",
			isMod ? "" : "required",
			categories,
			isMod ? Collections.singletonList("fabric") : Collections.emptyList(),
			Collections.singletonList(MC_VERSION));
	}

	static void fetchProject(
			final String idOrSlug,
			final Consumer<ModrinthClient.ProjectDetail> onSuccess,
			final Consumer<String> onError) {
		if (!isConfigured()) {
			onError.accept("CurseForge proxy is not configured");
			return;
		}
		String modId = numericId(idOrSlug);
		if (modId.isEmpty()) {
			onError.accept("Invalid CurseForge mod id");
			return;
		}
		httpGetJson("/v1/mods/" + modId, root -> {
			try {
				JsonObject p = dataObject(root);
				String slug = strOf(p, "slug", modId);
				String title = strOf(p, "name", slug);
				String summary = strOf(p, "summary", "");
				String icon = "";
				if (p.has("logo") && p.get("logo").isJsonObject()) {
					JsonObject logo = p.getAsJsonObject("logo");
					icon = strOf(logo, "thumbnailUrl", "");
					if (icon.isEmpty()) {
						icon = strOf(logo, "url", "");
					}
				}
				String projectType = normalizeType(intOf(p, "classId", 6) == 12 ? "resourcepack"
					: (intOf(p, "classId", 6) == 6552 ? "shader" : "mod"));
				boolean isMod = "mod".equals(projectType);
				onSuccess.accept(new ModrinthClient.ProjectDetail(
					"cf:" + modId, slug, title, summary, "", projectType, icon,
					longOf(p, "downloadCount", 0L), 0L, "",
					isMod ? "required" : "", isMod ? "" : "required",
					namedList(p, "categories"),
					isMod ? Collections.singletonList("fabric") : Collections.emptyList(),
					Collections.singletonList(MC_VERSION)));
			} catch (Throwable e) {
				onError.accept("Failed to parse CurseForge project: " + e.getMessage());
			}
		}, onError);
	}

	static void fetchVersions(
			final String idOrSlug,
			final String loader,
			final Consumer<List<ModrinthClient.ProjectVersion>> onSuccess,
			final Consumer<String> onError) {
		if (!isConfigured()) {
			onError.accept("CurseForge proxy is not configured");
			return;
		}
		String modId = numericId(idOrSlug);
		if (modId.isEmpty()) {
			onError.accept("Invalid CurseForge mod id");
			return;
		}
		httpGetJson("/v1/mods/" + modId + "/files?index=0&pageSize=50", root -> {
			try {
				JsonObject obj = root.isJsonObject() ? root.getAsJsonObject() : new JsonObject();
				JsonArray arr = obj.has("data") && obj.get("data").isJsonArray() ? obj.getAsJsonArray("data") : new JsonArray();
				List<ModrinthClient.ProjectVersion> out = new ArrayList<>();
				for (JsonElement el : arr) {
					if (el != null && el.isJsonObject()) {
						out.add(versionFromFile(modId, el.getAsJsonObject()));
					}
				}
				onSuccess.accept(out);
			} catch (Throwable e) {
				onError.accept("Failed to parse CurseForge files: " + e.getMessage());
			}
		}, onError);
	}

	private static ModrinthClient.ProjectVersion versionFromFile(final String modId, final JsonObject f) {
		long fileId = longOf(f, "id", 0L);
		String fileName = strOf(f, "fileName", "");
		String display = strOf(f, "displayName", fileName);
		int releaseType = intOf(f, "releaseType", 1);
		String versionType = releaseType == 2 ? "beta" : (releaseType == 3 ? "alpha" : "release");
		List<String> allVers = strList(f, "gameVersions");
		List<String> gameVersions = new ArrayList<>();
		List<String> loaders = new ArrayList<>();
		for (String s : allVers) {
			String low = s.toLowerCase(Locale.ROOT);
			if (low.contains("fabric")) {
				loaders.add("fabric");
			} else if (low.contains("quilt")) {
				loaders.add("quilt");
			} else if (low.contains("neoforge")) {
				loaders.add("neoforge");
			} else if (low.contains("forge")) {
				loaders.add("forge");
			} else if (!low.isEmpty() && Character.isDigit(low.charAt(0))) {
				gameVersions.add(s);
			}
		}
		if (loaders.isEmpty()) {
			loaders.add("fabric");
		}
		String sha1 = "";
		if (f.has("hashes") && f.get("hashes").isJsonArray()) {
			for (JsonElement he : f.getAsJsonArray("hashes")) {
				if (he != null && he.isJsonObject()) {
					JsonObject h = he.getAsJsonObject();
					if (intOf(h, "algo", 0) == 1) {
						sha1 = strOf(h, "value", "");
					}
				}
			}
		}
		int reqCount = 0;
		if (f.has("dependencies") && f.get("dependencies").isJsonArray()) {
			for (JsonElement de : f.getAsJsonArray("dependencies")) {
				if (de != null && de.isJsonObject() && intOf(de.getAsJsonObject(), "relationType", 0) == 3) {
					reqCount++;
				}
			}
		}
		return new ModrinthClient.ProjectVersion(
			"cf:" + modId + ":" + fileId,
			display,
			display,
			versionType,
			strOf(f, "fileDate", ""),
			longOf(f, "downloadCount", 0L),
			gameVersions,
			loaders,
			"",
			fileName,
			longOf(f, "fileLength", 0L),
			sha1,
			"",
			reqCount,
			Collections.emptyList());
	}

	/* ---------- quick install / install with required dependencies ---------- */

	static void quickInstall(
			final ModrinthClient.ProjectHit project,
			final ModrinthClient.InstallProgressListener onProgress,
			final BiConsumer<Boolean, String> onDone) {
		String title = project.title == null || project.title.isEmpty() ? project.slug : project.title;
		BiConsumer<Boolean, String> guarded = ModrinthClient.acquireInstallSlot(onDone, title, "", project.projectType);
		if (guarded == null) {
			return;
		}
		String type = normalizeType(project.projectType);
		try {
			if (!"mod".equals(type)) {
				installPack(project.id, title, project.slug, type, null, onProgress, guarded);
				return;
			}
			fetchVersions(project.id, "compatible", list -> {
				ModrinthClient.ProjectVersion best = pickBest(list);
				if (best == null) {
					guarded.accept(false, "No CurseForge file for Minecraft " + MC_VERSION + " Fabric");
					return;
				}
				installModWithDependencies(project.id, project.slug, title, best, onProgress, guarded);
			}, err -> guarded.accept(false, err));
		} catch (Throwable e) {
			guarded.accept(false, "Install error: " + e.getMessage());
		}
	}

	static void downloadAndInstall(
			final String projectId,
			final String projectSlug,
			final String projectTitle,
			final String projectType,
			final String clientSide,
			final String serverSide,
			final ModrinthClient.ProjectVersion version,
			final ModrinthClient.InstallProgressListener onProgress,
			final BiConsumer<Boolean, String> onDone) {
		String title = projectTitle == null || projectTitle.isEmpty() ? projectSlug : projectTitle;
		BiConsumer<Boolean, String> guarded = ModrinthClient.acquireInstallSlot(onDone, title, version == null ? "" : version.versionNumber, projectType);
		if (guarded == null) {
			return;
		}
		String type = normalizeType(projectType);
		try {
			if (!"mod".equals(type)) {
				if (version == null) {
					guarded.accept(false, "No CurseForge file selected");
					return;
				}
				installPack(projectId, title, projectSlug, type, fileIdFromVersion(version), onProgress, guarded);
				return;
			}
			if (version == null) {
				guarded.accept(false, "No CurseForge file selected");
				return;
			}
			installModWithDependencies(projectId, projectSlug, title, version, onProgress, guarded);
		} catch (Throwable e) {
			guarded.accept(false, "Install error: " + e.getMessage());
		}
	}

	/* ---------- resource packs / shader packs via the same CurseForge proxy ---------- */

	private static void installPack(
			final String projectId,
			final String title,
			final String slugOrNull,
			final String projectType,
			final String fileId,
			final ModrinthClient.InstallProgressListener onProgress,
			final BiConsumer<Boolean, String> done) {
		final String modId = numericId(projectId);
		if (modId.isEmpty()) {
			done.accept(false, "Invalid CurseForge id");
			return;
		}
		final String slug = slugOrNull == null ? "" : slugOrNull;
		progress(onProgress, "Fetching " + title + "...", 0, 1, 0, 0);
		fetchVersions(modId, "", list -> {
			ModrinthClient.ProjectVersion chosen = null;
			if (fileId != null && !fileId.isEmpty()) {
				for (ModrinthClient.ProjectVersion v : list) {
					if (v != null && v.id != null && (v.id.equals("cf:" + modId + ":" + fileId) || v.id.endsWith(":" + fileId))) {
						chosen = v;
						break;
					}
				}
			}
			if (chosen == null) {
				chosen = pickPackBest(list);
			}
			if (chosen == null) {
				done.accept(false, "No CurseForge file for Minecraft " + MC_VERSION);
				return;
			}
			final ModrinthClient.ProjectVersion selected = chosen;
			progress(onProgress, "Downloading " + selected.filename + "...", 0, 1, 0, 0);
			downloadVersionBytes(modId, selected, raw -> {
				String file = WebPacks.sanitizeFilename(selected.filename);
				if ("shader".equals(projectType)) {
					ShaderPacks.accept(file, raw, (error, stored) -> {
						if (error != null) {
							done.accept(false, error);
							return;
						}
						ModrinthClient.recordInstalledMeta(new ModrinthClient.InstalledMeta(
							"cf:" + modId, slug, selected.id, stored, selected.fileUrl, selected.sha1, "", "shader", "", ""), true);
						ModrinthClient.bumpInstallRevision();
						done.accept(true, "Installed " + title);
					});
				} else {
					WebPacks.installResourcePack(file, raw, null, (error, features) -> {
						if (error != null) {
							done.accept(false, error);
							return;
						}
						ModrinthClient.recordInstalledMeta(new ModrinthClient.InstalledMeta(
							"cf:" + modId, slug, selected.id, file, selected.fileUrl, selected.sha1, "", "resourcepack", "", ""), true);
						ModrinthClient.bumpInstallRevision();
						done.accept(true, "Installed " + title);
					});
				}
			}, err -> done.accept(false, err));
		}, err -> done.accept(false, err));
	}

	private static ModrinthClient.ProjectVersion pickPackBest(final List<ModrinthClient.ProjectVersion> list) {
		if (list == null || list.isEmpty()) {
			return null;
		}
		ModrinthClient.ProjectVersion any = null;
		ModrinthClient.ProjectVersion match = null;
		for (ModrinthClient.ProjectVersion v : list) {
			if (v == null || v.filename == null || v.filename.isEmpty()) {
				continue;
			}
			if (any == null) {
				any = v;
			}
			boolean good = v.supports263();
			if (!good && v.gameVersions != null) {
				for (String gv : v.gameVersions) {
					if (MC_VERSION.equals(gv) || "26.3".equals(gv)) {
						good = true;
						break;
					}
				}
			}
			if (good) {
				match = v;
				break;
			}
		}
		return match != null ? match : any;
	}

	private static void downloadVersionBytes(
			final String modId,
			final ModrinthClient.ProjectVersion version,
			final Consumer<byte[]> onBytes,
			final Consumer<String> onError) {
		String base = jsProxyBase();
		if (base.isEmpty()) {
			onError.accept("CurseForge proxy is not configured");
			return;
		}
		if (version.fileUrl != null && !version.fileUrl.isEmpty()) {
			fetchBytes(base, version.fileUrl, onBytes, onError);
			return;
		}
		String fileId = fileIdFromVersion(version);
		if (fileId.isEmpty()) {
			onError.accept("Invalid CurseForge file id");
			return;
		}
		httpGetJson("/v1/mods/" + modId + "/files/" + fileId + "/download-url", root -> {
			String cdn = "";
			if (root != null && root.isJsonPrimitive()) {
				cdn = root.getAsString();
			} else if (root != null && root.isJsonObject()) {
				JsonElement data = root.getAsJsonObject().get("data");
				if (data != null && data.isJsonPrimitive()) {
					cdn = data.getAsString();
				} else if (data != null && data.isJsonObject()) {
					cdn = strOf(data.getAsJsonObject(), "downloadUrl", "");
				}
			}
			if (cdn.isEmpty()) {
				onError.accept("CurseForge did not return a download URL");
				return;
			}
			fetchBytes(base, cdn, onBytes, onError);
		}, onError);
	}

	private static ModrinthClient.ProjectVersion pickBest(final List<ModrinthClient.ProjectVersion> list) {
		if (list == null || list.isEmpty()) {
			return null;
		}
		ModrinthClient.ProjectVersion release = null;
		ModrinthClient.ProjectVersion beta = null;
		ModrinthClient.ProjectVersion any = null;
		for (ModrinthClient.ProjectVersion v : list) {
			if (v == null || v.filename.isEmpty() || !v.supports263()) {
				continue;
			}
			boolean fabric = v.loaders.isEmpty();
			for (String l : v.loaders) {
				if ("fabric".equalsIgnoreCase(l)) {
					fabric = true;
				}
			}
			if (!fabric) {
				continue;
			}
			if (any == null) {
				any = v;
			}
			if ("release".equalsIgnoreCase(v.versionType) && release == null) {
				release = v;
			} else if ("beta".equalsIgnoreCase(v.versionType) && beta == null) {
				beta = v;
			}
		}
		return release != null ? release : (beta != null ? beta : any);
	}

	private static void installModWithDependencies(
			final String projectId,
			final String projectSlug,
			final String title,
			final ModrinthClient.ProjectVersion version,
			final ModrinthClient.InstallProgressListener onProgress,
			final BiConsumer<Boolean, String> done) {
		String modId = numericId(projectId);
		String fileId = fileIdFromVersion(version);
		if (modId.isEmpty()) {
			done.accept(false, "Invalid CurseForge mod id");
			return;
		}
		Map<String, Boolean> visited = new HashMap<>();
		List<String> depNames = new ArrayList<>();
		List<String> failures = new ArrayList<>();
		List<String> skipped = new ArrayList<>();
		progress(onProgress, "Installing " + title + "...", 0, 1, 0, 0);
		installModRecursive(modId, fileId, false, title, visited, 0, depNames, failures, skipped, onProgress, () -> {
			if (failures.isEmpty()) {
				String msg = "Installed " + title;
				if (!depNames.isEmpty()) {
					msg += " + " + joinShort(depNames, 2);
				}
				if (!skipped.isEmpty()) {
					msg += " (" + joinShort(skipped, 1) + ")";
				}
				done.accept(true, msg);
			} else {
				String msg = "Could not install " + title + ": " + joinShort(failures, 2);
				if (!depNames.isEmpty()) {
					msg += ". Installed: " + joinShort(depNames, 2);
				}
				done.accept(false, msg);
			}
		});
	}

	private static void installModRecursive(
			final String modId,
			final String fileId,
			final boolean isDep,
			final String knownTitle,
			final Map<String, Boolean> visited,
			final int depth,
			final List<String> depNames,
			final List<String> failures,
			final List<String> skipped,
			final ModrinthClient.InstallProgressListener onProgress,
			final Runnable done) {
		if (modId == null || modId.isEmpty() || visited.containsKey(modId)) {
			done.run();
			return;
		}
		visited.put(modId, Boolean.TRUE);
		if (depth > 6) {
			skipped.add("dependency chain too deep for CurseForge mod " + modId);
			done.run();
			return;
		}
		if (ModrinthClient.findInstalledMeta("", "cf:" + modId) != null) {
			done.run();
			return;
		}
		httpGetJson("/v1/mods/" + modId, root -> {
			JsonObject mod = null;
			try {
				mod = dataObject(root);
			} catch (Throwable ignored) {
			}
			final String title = knownTitle != null && !knownTitle.isEmpty()
				? knownTitle
				: (mod != null ? strOf(mod, "name", strOf(mod, "slug", "CurseForge mod " + modId)) : "CurseForge mod " + modId);
			final String slug = mod != null ? strOf(mod, "slug", "") : "";
			resolveFile(modId, fileId, file -> {
				long fid = longOf(file, "id", 0L);
				String filename = ModJarInspector.sanitizeFilename(strOf(file, "fileName", "cf-" + modId + ".jar"));
				progress(onProgress, "Downloading " + filename + "...", 0, 1, 0, 0);
				downloadFileBytes(modId, file, raw -> {
					if (raw == null || raw.length == 0) {
						failures.add(title + ": empty download");
						done.run();
						return;
					}
					progress(onProgress, "Installing " + filename + "...", 0, 1, 0, 0);
					String error = null;
					WebMods.beginBatch();
					try {
						error = WebMods.accept(filename, raw);
						if (error == null || error.isEmpty()) {
							ModrinthClient.recordInstalledMeta(new ModrinthClient.InstalledMeta(
								"cf:" + modId, slug, "cf:" + modId + ":" + fid, filename,
								strOf(file, "downloadUrl", ""), sha1Of(file), "", "mod", "required", ""), true);
							ModrinthClient.bumpInstallRevision();
						}
					} catch (Throwable e) {
						error = "Install failed: " + e.getMessage();
					} finally {
						try {
							WebMods.endBatch();
						} catch (Throwable e) {
							if (error == null || error.isEmpty()) {
								error = "Could not finish installing mods: " + e.getMessage();
							}
						}
					}
					if (error != null && !error.isEmpty()) {
						failures.add(title + ": " + error);
						done.run();
						return;
					}
					if (isDep) {
						depNames.add(title);
					}
					List<long[]> deps = requiredDependencies(file);
					if (deps.isEmpty()) {
						done.run();
						return;
					}
					installDepList(deps, 0, visited, depth, depNames, failures, skipped, onProgress, done);
				}, err -> {
					failures.add(title + ": " + err);
					done.run();
				});
			}, err -> {
				if (isDep) {
					skipped.add(title + " (" + err + ")");
				} else {
					failures.add(title + ": " + err);
				}
				done.run();
			});
		}, err -> {
			failures.add((knownTitle != null && !knownTitle.isEmpty() ? knownTitle : "CurseForge mod " + modId) + ": " + err);
			done.run();
		});
	}

	private static void installDepList(
			final List<long[]> deps,
			final int index,
			final Map<String, Boolean> visited,
			final int depth,
			final List<String> depNames,
			final List<String> failures,
			final List<String> skipped,
			final ModrinthClient.InstallProgressListener onProgress,
			final Runnable done) {
		if (index >= deps.size()) {
			done.run();
			return;
		}
		long[] pair = deps.get(index);
		String depModId = String.valueOf(pair[0]);
		String depFileId = pair[1] > 0L ? String.valueOf(pair[1]) : "";
		installModRecursive(depModId, depFileId, true, "", visited, depth + 1, depNames, failures, skipped, onProgress,
			() -> installDepList(deps, index + 1, visited, depth, depNames, failures, skipped, onProgress, done));
	}

	private static void resolveFile(
			final String modId,
			final String fileId,
			final Consumer<JsonObject> onFile,
			final Consumer<String> onError) {
		if (fileId != null && !fileId.isEmpty()) {
			httpGetJson("/v1/mods/" + modId + "/files/" + fileId, root -> {
				try {
					JsonObject f = dataObject(root);
					if (isCompatibleFabricJar(f)) {
						onFile.accept(f);
					} else {
						resolveBestFile(modId, onFile, onError);
					}
				} catch (Throwable e) {
					resolveBestFile(modId, onFile, onError);
				}
			}, err -> resolveBestFile(modId, onFile, onError));
		} else {
			resolveBestFile(modId, onFile, onError);
		}
	}

	private static void resolveBestFile(final String modId, final Consumer<JsonObject> onFile, final Consumer<String> onError) {
		httpGetJson("/v1/mods/" + modId + "/files?index=0&pageSize=50", root -> {
			try {
				JsonObject obj = root.isJsonObject() ? root.getAsJsonObject() : new JsonObject();
				JsonArray arr = obj.has("data") && obj.get("data").isJsonArray() ? obj.getAsJsonArray("data") : new JsonArray();
				JsonObject release = null;
				JsonObject beta = null;
				JsonObject any = null;
				for (JsonElement el : arr) {
					if (el == null || !el.isJsonObject()) {
						continue;
					}
					JsonObject f = el.getAsJsonObject();
					if (!isCompatibleFabricJar(f)) {
						continue;
					}
					if (any == null) {
						any = f;
					}
					int rt = intOf(f, "releaseType", 1);
					if (rt == 1 && release == null) {
						release = f;
					} else if (rt == 2 && beta == null) {
						beta = f;
					}
				}
				JsonObject picked = release != null ? release : (beta != null ? beta : any);
				if (picked == null) {
					onError.accept("no " + MC_VERSION + " Fabric file");
				} else {
					onFile.accept(picked);
				}
			} catch (Throwable e) {
				onError.accept("Failed to parse CurseForge files: " + e.getMessage());
			}
		}, onError);
	}

	private static boolean isCompatibleFabricJar(final JsonObject f) {
		if (f == null || Boolean.FALSE.equals(boolOf(f, "isAvailable"))) {
			return false;
		}
		String fileName = strOf(f, "fileName", "");
		if (!fileName.toLowerCase(Locale.ROOT).endsWith(".jar")) {
			return false;
		}
		boolean hasMc = false;
		boolean hasFabric = false;
		for (String s : strList(f, "gameVersions")) {
			String low = s.toLowerCase(Locale.ROOT);
			if (low.equals(MC_VERSION)) {
				hasMc = true;
			}
			if (low.contains("fabric")) {
				hasFabric = true;
			}
		}
		return hasMc && hasFabric;
	}

	private static List<long[]> requiredDependencies(final JsonObject file) {
		List<long[]> out = new ArrayList<>();
		if (file == null || !file.has("dependencies") || !file.get("dependencies").isJsonArray()) {
			return out;
		}
		for (JsonElement el : file.getAsJsonArray("dependencies")) {
			if (el == null || !el.isJsonObject()) {
				continue;
			}
			JsonObject d = el.getAsJsonObject();
			if (intOf(d, "relationType", 0) != 3) {
				continue;
			}
			long depMod = longOf(d, "modId", 0L);
			if (depMod <= 0L || depMod == FABRIC_API_MOD_ID) {
				continue;
			}
			out.add(new long[] { depMod, longOf(d, "fileId", 0L) });
		}
		return out;
	}

	/* ---------- download ---------- */

	private static void downloadFileBytes(
			final String modId,
			final JsonObject file,
			final Consumer<byte[]> onBytes,
			final Consumer<String> onError) {
		String base = jsProxyBase();
		if (base.isEmpty()) {
			onError.accept("CurseForge proxy is not configured");
			return;
		}
		String direct = strOf(file, "downloadUrl", "");
		if (!direct.isEmpty()) {
			fetchBytes(base, direct, onBytes, onError);
			return;
		}
		long fileId = longOf(file, "id", 0L);
		httpGetJson("/v1/mods/" + modId + "/files/" + fileId + "/download-url", root -> {
			String cdn = "";
			if (root != null && root.isJsonPrimitive()) {
				cdn = root.getAsString();
			} else if (root != null && root.isJsonObject()) {
				JsonElement data = root.getAsJsonObject().get("data");
				if (data != null && data.isJsonPrimitive()) {
					cdn = data.getAsString();
				} else if (data != null && data.isJsonObject()) {
					cdn = strOf(data.getAsJsonObject(), "downloadUrl", "");
				}
			}
			if (cdn.isEmpty()) {
				onError.accept("CurseForge did not return a download URL");
				return;
			}
			fetchBytes(base, cdn, onBytes, onError);
		}, onError);
	}

	private static void fetchBytes(
			final String base,
			final String cdnUrl,
			final Consumer<byte[]> onBytes,
			final Consumer<String> onError) {
		String url = base + "/cf/download?url=" + jsEncode(cdnUrl);
		jsFetchBytes(url, (status, data, error) -> {
			if (status < 200 || status >= 300) {
				onError.accept(friendly(status, error));
				return;
			}
			if (data == null) {
				onError.accept("CurseForge download returned no data");
				return;
			}
			byte[] raw = data.copyToJavaArray();
			if (raw.length == 0) {
				onError.accept("CurseForge download was empty");
				return;
			}
			onBytes.accept(raw);
		});
	}

	private static void httpGetJson(final String path, final Consumer<JsonElement> onOk, final Consumer<String> onError) {
		String base = jsProxyBase();
		if (base.isEmpty()) {
			onError.accept("CurseForge proxy is not configured");
			return;
		}
		jsFetchText(base + path, (status, payload) -> {
			if (status < 200 || status >= 300) {
				onError.accept(friendly(status, payload));
				return;
			}
			try {
				onOk.accept(JsonParser.parseString(payload == null ? "{}" : payload));
			} catch (Throwable e) {
				onError.accept("Failed to parse CurseForge response: " + e.getMessage());
			}
		});
	}

	private static String friendly(final int status, final String payload) {
		String p = payload == null ? "" : payload.trim();
		if (p.startsWith("{")) {
			try {
				JsonObject o = JsonParser.parseString(p).getAsJsonObject();
				if (o.has("error") && o.get("error").isJsonPrimitive()) {
					return "CurseForge proxy: " + o.get("error").getAsString();
				}
			} catch (Throwable ignored) {
			}
		}
		if (p.length() > 160) {
			p = p.substring(0, 160);
		}
		if (status <= 0) {
			return p.isEmpty() ? "Could not reach the CurseForge proxy" : p;
		}
		return p.isEmpty() ? ("CurseForge proxy returned HTTP " + status) : ("CurseForge proxy HTTP " + status + ": " + p);
	}

	private static void progress(
			final ModrinthClient.@Nullable InstallProgressListener onProgress,
			final String label, final int step, final int totalSteps, final int loaded, final int total) {
		if (onProgress != null) {
			try {
				onProgress.onProgress(label, step, totalSteps, loaded, total);
			} catch (Throwable ignored) {
			}
		}
	}

	/* ---------- JSON helpers ---------- */

	private static JsonObject dataObject(final JsonElement root) {
		if (root != null && root.isJsonObject()) {
			JsonObject obj = root.getAsJsonObject();
			if (obj.has("data") && obj.get("data").isJsonObject()) {
				return obj.getAsJsonObject("data");
			}
			return obj;
		}
		return new JsonObject();
	}

	private static String strOf(final JsonObject o, final String k, final String fallback) {
		if (o == null || !o.has(k)) {
			return fallback;
		}
		JsonElement e = o.get(k);
		return (e != null && e.isJsonPrimitive()) ? e.getAsString() : fallback;
	}

	private static int intOf(final JsonObject o, final String k, final int fallback) {
		if (o == null || !o.has(k)) {
			return fallback;
		}
		JsonElement e = o.get(k);
		try {
			return (e != null && e.isJsonPrimitive()) ? e.getAsInt() : fallback;
		} catch (Throwable t) {
			return fallback;
		}
	}

	private static long longOf(final JsonObject o, final String k, final long fallback) {
		if (o == null || !o.has(k)) {
			return fallback;
		}
		JsonElement e = o.get(k);
		try {
			return (e != null && e.isJsonPrimitive()) ? e.getAsLong() : fallback;
		} catch (Throwable t) {
			return fallback;
		}
	}

	private static Boolean boolOf(final JsonObject o, final String k) {
		if (o == null || !o.has(k) || !o.get(k).isJsonPrimitive()) {
			return null;
		}
		try {
			return o.get(k).getAsBoolean();
		} catch (Throwable t) {
			return null;
		}
	}

	private static List<String> strList(final JsonObject o, final String k) {
		if (o == null || !o.has(k) || !o.get(k).isJsonArray()) {
			return Collections.emptyList();
		}
		JsonArray a = o.getAsJsonArray(k);
		List<String> out = new ArrayList<>();
		for (JsonElement el : a) {
			if (el != null && el.isJsonPrimitive()) {
				out.add(el.getAsString());
			}
		}
		return out;
	}

	private static List<String> namedList(final JsonObject o, final String k) {
		if (o == null || !o.has(k) || !o.get(k).isJsonArray()) {
			return Collections.emptyList();
		}
		JsonArray a = o.getAsJsonArray(k);
		List<String> out = new ArrayList<>();
		for (JsonElement el : a) {
			if (el != null && el.isJsonObject()) {
				String name = strOf(el.getAsJsonObject(), "name", "");
				if (!name.isEmpty()) {
					out.add(name);
				}
			}
		}
		return out;
	}

	private static String sha1Of(final JsonObject f) {
		if (f != null && f.has("hashes") && f.get("hashes").isJsonArray()) {
			for (JsonElement he : f.getAsJsonArray("hashes")) {
				if (he != null && he.isJsonObject()) {
					JsonObject h = he.getAsJsonObject();
					if (intOf(h, "algo", 0) == 1) {
						return strOf(h, "value", "");
					}
				}
			}
		}
		return "";
	}

	private static String joinShort(final List<String> list, final int max) {
		StringBuilder sb = new StringBuilder();
		int limit = Math.min(list.size(), max);
		for (int i = 0; i < limit; i++) {
			if (i > 0) {
				sb.append(", ");
			}
			sb.append(list.get(i));
		}
		if (list.size() > max) {
			sb.append(" +").append(list.size() - max);
		}
		return sb.toString();
	}

	/* ---------- strict ES5 @JSBody bindings ---------- */

	@JSFunctor
	private interface TextCallback extends JSObject {
		void done(int status, String payload);
	}

	@JSFunctor
	private interface BytesCallback extends JSObject {
		void done(int status, Int8Array data, String error);
	}

	@JSBody(script = ""
		+ "var m = document.querySelector ? document.querySelector('meta[name=\"axolotl-curseforge-proxy\"]') : null;"
		+ "var u = m ? String(m.getAttribute('content') || '') : '';"
		+ "if (!u && window.__AXOLOTL_CURSEFORGE_PROXY_URL) { u = String(window.__AXOLOTL_CURSEFORGE_PROXY_URL); }"
		+ "u = String(u || '').replace(/^\\s+|\\s+$/g, '').replace(/\\/+$/, '');"
		+ "if (/\\/v1$/i.test(u)) { u = u.slice(0, -3); }"
		+ "return u;")
	private static native String jsProxyBase();

	@JSBody(params = { "s" }, script = "return encodeURIComponent(String(s || ''));")
	private static native String jsEncode(String s);

	@JSBody(params = { "url", "cb" }, script = ""
		+ "var run = function () {"
		+ "  fetch(url, { headers: { Accept: 'application/json' } }).then(function (r) {"
		+ "    return r.text().then(function (t) { cb(r.status | 0, t); });"
		+ "  }, function (e) { cb(0, String(e && e.message ? e.message : e)); });"
		+ "};"
		+ "try { run(); } catch (e) { cb(0, String(e && e.message ? e.message : e)); }")
	private static native void jsFetchText(String url, TextCallback cb);

	@JSBody(params = { "url", "cb" }, script = ""
		+ "var run = function () {"
		+ "  fetch(url, { headers: { Accept: 'application/octet-stream' } }).then(function (r) {"
		+ "    if (!r.ok) {"
		+ "      return r.text().then(function (t) { cb(r.status | 0, null, t); });"
		+ "    }"
		+ "    return r.arrayBuffer().then(function (buf) { cb(r.status | 0, new Int8Array(buf), ''); });"
		+ "  }, function (e) { cb(0, null, String(e && e.message ? e.message : e)); });"
		+ "};"
		+ "try { run(); } catch (e) { cb(0, null, String(e && e.message ? e.message : e)); }")
	private static native void jsFetchBytes(String url, BytesCallback cb);
}
