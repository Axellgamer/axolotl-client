# Speed pass: EAP Eaglercraft 26.2

Source reviewed: https://github.com/APPLEPIE6969/EAP-Eaglercraft-Client
(MIT, EaglercraftX 26.2, WebGL2 renderer, browser-only).

webcraft already has its own fast path: WebGPU with a WebGL2 fallback, a WasmGC
build split into parts, an engine cache for link outputs, Brotli/Zstandard
precompression and a shader warm cache. This pass checked the EAP ideas named in
the request against that code. No patch was taken in step 1, because each idea is
either already present or tied to EAP's renderer and would conflict with the
mod engine or with webcraft's WebGPU renderer.

| Idea | Taken? | Reason |
| --- | --- | --- |
| Chunk draw batching | No | webcraft renders through WebGPU render pipelines and a Wasm mesh worker (`minecraft-web-mesh.js`, `WebMeshOffload`). EAP batches WebGL2 draw calls in Java; the patch does not map onto the WebGPU path and would touch the same code the mod engine weaves. |
| Texture atlas mipmaps | No | Staging already runs lossless PNG optimisations and the runtime uses its own atlas and sampler setup. EAP changes its WebGL2 texture objects; copying that would mean reworking webcraft's renderer for no measured gain. |
| Shader cache in IndexedDB | No | webcraft ships a baked shader set (`baked263.bin`) plus a shader warm cache (`shader-warm.json`), and caches pipelines. Adding a second IndexedDB cache duplicates this. |
| GPU buffer pools | No | Webcraft allocates through its own `GlBuffer`/WebGPU buffer paths with size splitting. EAP's pools are WebGL2-only. |
| Stronger compile settings | No | `build.py link` already exposes `--fast`, `wasm-opt`, Brotli quality and Binaryen; the release profile uses them. Changing optimisation levels here without a benchmark on the same host would be a claim without evidence. |

Follow-up for a later step: measure the built site with `scripts/bench/neon_bench.py`
before and after any renderer change, and only then take a patch.
