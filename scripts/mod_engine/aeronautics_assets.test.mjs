import assert from "node:assert/strict";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const wasmDir = path.join(root, "target_teavm_263/wasm-gc");

function loadEngine() {
	const ctx = vm.createContext({
		console: { log() {}, info() {}, warn() {}, error() {} },
		TextEncoder, TextDecoder, URL, URLSearchParams, performance, setTimeout, clearTimeout, atob, btoa, crypto: globalThis.crypto,
	});
	ctx.window = ctx.self = ctx;
	for (const name of ["bridge", "translator"]) {
		const src = fs.readFileSync(path.join(wasmDir, `minecraft-web-jvm-${name}.js`), "utf8");
		vm.runInContext(src, ctx, { filename: `minecraft-web-jvm-${name}.js` });
	}
	return ctx;
}

const sha512Hex = (u8) => crypto.createHash("sha512").update(u8).digest("hex");

test("aeronautics asset preseed only runs for the Sable stack", () => {
	const ctx = loadEngine();
	const T = ctx.EaglerJvmTranslator;
	assert.equal(typeof T.ensureAeronauticsOfficialAssets, "function");
	assert.equal(T.needsAeronauticsOfficialAssets([{ id: "sable", status: "active" }]), true);
	assert.equal(T.needsAeronauticsOfficialAssets([{ id: "simulated", status: "active" }]), true);
	assert.equal(T.needsAeronauticsOfficialAssets([{ id: "aeronautics", status: "active" }]), true);
	assert.equal(T.needsAeronauticsOfficialAssets([{ id: "create-fly", status: "active" }]), false);
	assert.equal(T.needsAeronauticsOfficialAssets([{ id: "sable", status: "error" }]), false);
	assert.equal(T.needsAeronauticsOfficialAssets([]), false);
});

test("official asset jar is downloaded once, verified and stored in the virtual game dir", async () => {
	const ctx = loadEngine();
	const T = ctx.EaglerJvmTranslator;
	const B = ctx.EaglerJvmBridge;
	assert.ok(B.hash && typeof B.hash.sha512 === "function", "bridge exposes the SHA-512 helper");
	const payload = new TextEncoder().encode("fake aero asset jar bytes");
	const sha512 = sha512Hex(payload);
	let calls = 0;
	ctx.fetch = async (url, opts) => {
		calls++;
		assert.equal(url, "https://example.test/aero.jar");
		assert.equal(opts.mode, "cors");
		return { ok: true, status: 200, arrayBuffer: async () => payload.buffer.slice(0) };
	};
	const opts = { url: "https://example.test/aero.jar", path: "/aeronautics-assets/test/a.jar", dir: "/aeronautics-assets/test", sha512 };
	assert.equal(await T.ensureAeronauticsOfficialAssets(opts), true);
	assert.equal(calls, 1);
	const stored = B.fs.readBytes("/aeronautics-assets/test/a.jar");
	assert.deepEqual(Array.from(stored), Array.from(payload));
	// A second start finds the stored jar and does not fetch again.
	ctx.fetch = async () => { calls++; throw new Error("must not fetch"); };
	assert.equal(await T.ensureAeronauticsOfficialAssets(opts), true);
	assert.equal(calls, 1);
});

test("the stored jar is copied into the game file system once the engine mounts it", async () => {
	const ctx = loadEngine();
	const T = ctx.EaglerJvmTranslator;
	const B = ctx.EaglerJvmBridge;
	const payload = new TextEncoder().encode("fake aero asset jar bytes for the engine file system");
	const sha512 = sha512Hex(payload);
	const dir = "/aeronautics-assets/engine";
	const file = dir + "/a.jar";
	ctx.fetch = async () => ({ ok: true, status: 200, arrayBuffer: async () => payload.buffer.slice(0) });
	// Before the engine is attached: the page store gets the bytes, the engine store does not exist yet.
	assert.equal(await T.ensureAeronauticsOfficialAssets({ url: "https://example.test/a.jar", path: file, dir, sha512 }), true);
	assert.equal(B.fs.hasEngine(), false);
	// After the engine mounts its file system, the bytes are written there before the mods run.
	const files = new Map();
	const dirs = new Set();
	const ops = {
		kind: (p) => files.has(p) ? 1 : dirs.has(p) ? 2 : 0,
		read: (p) => files.get(p) || null,
		write: (p, u8) => { files.set(p, new Uint8Array(u8)); return 1; },
		list: () => [],
		mkdirs: (p) => { dirs.add(p); return 1; },
		remove: (p) => { files.delete(p); return 1; },
		move: () => 0, size: (p) => files.has(p) ? files.get(p).length : -1,
		modified: () => 1, owned: () => true, fail: () => { throw new Error("fail"); },
	};
	B.fs.attachEngine(ops);
	assert.equal(B.fs.hasEngine(), true);
	assert.equal(B.fs.exists(file), false);
	assert.equal(T.flushAeronauticsOfficialAssets(), true);
	assert.equal(B.fs.exists(file), true);
	assert.deepEqual(Array.from(B.fs.readBytes(file)), Array.from(payload));
	// A second call finds the file already in the game file system.
	files.set(file, new Uint8Array(0));
	B.fs.writeBytes(file, new Uint8Array(0), false);
	assert.equal(T.flushAeronauticsOfficialAssets(), true);
	assert.equal(B.fs.readBytes(file).length, 0);
});

test("a wrong or failed download is refused and leaves no file", async () => {
	const ctx = loadEngine();
	const T = ctx.EaglerJvmTranslator;
	const B = ctx.EaglerJvmBridge;
	const payload = new TextEncoder().encode("tampered bytes");
	const dir = "/aeronautics-assets/bad";
	const file = dir + "/a.jar";
	ctx.fetch = async () => ({ ok: true, status: 200, arrayBuffer: async () => payload.buffer.slice(0) });
	assert.equal(await T.ensureAeronauticsOfficialAssets({ url: "https://example.test/a.jar", path: file, dir, sha512: "00" }), false);
	assert.equal(B.fs.exists(file), false);
	ctx.fetch = async () => ({ ok: false, status: 404 });
	assert.equal(await T.ensureAeronauticsOfficialAssets({ url: "https://example.test/a.jar", path: file, dir, sha512: sha512Hex(payload) }), false);
	assert.equal(B.fs.exists(file), false);
});

test("Sable's physics pipeline factory returns the pure-Java static pipeline", () => {
	const ctx = loadEngine();
	const T = ctx.EaglerJvmTranslator;
	const rt = T.createRuntime({});
	const staticName = "dev/ryanhcode/sable/physics/impl/none/StaticPhysicsPipeline";
	rt.registerNativeClass(staticName, { methods: { "<init>()V"() {} } });
	const desc = "(Lnet/minecraft/server/level/ServerLevel;)Ldev/ryanhcode/sable/api/physics/PhysicsPipeline;";
	rt.defineClass({
		name: "dev/ryanhcode/sable/Sable",
		superName: "java/lang/Object",
		interfaces: [],
		accessFlags: 1,
		fields: [],
		methods: [{ name: "createPhysicsPipeline", descriptor: desc, accessFlags: 0x9 }],
		cp: [],
	}, true);
	const pipeline = rt.invokeStatic("dev/ryanhcode/sable/Sable", "createPhysicsPipeline", desc, [null]);
	assert.equal(pipeline.__cls, staticName);
});

test("Sable's static physics pipeline accepts config updates", () => {
	const ctx = loadEngine();
	const T = ctx.EaglerJvmTranslator;
	const rt = T.createRuntime({});
	const cls = rt.defineClass({
		name: "dev/ryanhcode/sable/physics/impl/none/StaticPhysicsPipeline",
		superName: "java/lang/Object",
		interfaces: ["dev/ryanhcode/sable/api/physics/PhysicsPipeline"],
		accessFlags: 1,
		fields: [],
		methods: [],
		cp: [],
	}, true);
	const key = "updateConfigFrom(Ldev/ryanhcode/sable/physics/config/PhysicsConfigData;)V";
	assert.equal(typeof cls.methods[key], "function");
	assert.equal(cls.methods[key].length, 0);
});

test("Sable's static physics pipeline exposes safe movement methods", () => {
	const ctx = loadEngine();
	const T = ctx.EaglerJvmTranslator;
	const rt = T.createRuntime({});
	const cls = rt.defineClass({
		name: "dev/ryanhcode/sable/physics/impl/none/StaticPhysicsPipeline",
		superName: "java/lang/Object",
		interfaces: [],
		accessFlags: 1,
		fields: [],
		methods: [{ name: "<init>", descriptor: "()V", accessFlags: 1 }],
		cp: [],
	}, true);
	const keys = [
		"add(Ldev/ryanhcode/sable/sublevel/ServerSubLevel;Ldev/ryanhcode/sable/companion/math/Pose3dc;)V",
		"remove(Ldev/ryanhcode/sable/sublevel/ServerSubLevel;)V",
		"readPose(Ldev/ryanhcode/sable/sublevel/ServerSubLevel;Ldev/ryanhcode/sable/companion/math/Pose3d;)Ldev/ryanhcode/sable/companion/math/Pose3d;",
		"physicsTick(D)V",
		"addConstraint(Ldev/ryanhcode/sable/api/physics/PhysicsPipelineBody;Ldev/ryanhcode/sable/api/physics/PhysicsPipelineBody;Ldev/ryanhcode/sable/api/physics/constraint/PhysicsConstraintConfiguration;)Ldev/ryanhcode/sable/api/physics/constraint/PhysicsConstraintHandle;",
	];
	for (const k of keys) assert.equal(typeof cls.methods[k], "function", k);
	const inst = rt.newInstance("dev/ryanhcode/sable/physics/impl/none/StaticPhysicsPipeline", "()V", []);
	assert.doesNotThrow(() => rt.invokeVirtual(inst, "physicsTick", "(D)V", [0.05]));
});
