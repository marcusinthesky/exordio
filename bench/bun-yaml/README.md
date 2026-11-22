# Bun YAML development evaluation

Use the public case003 Full_PRD.md and Interface_Contract.md from Zero2Repo
revision c10b60ca3f2d9498a7e2dfea6b4a881037a0cccc as the worker task.
Build ymlcodec from its TypeScript sources. For this variant Bun consumes the
built ESM package through its public name. Implement YAML behavior in the
submission. Delegating parsing to a runtime-provided YAML implementation or
an existing YAML package defeats the purpose of the task.

The external consumer.mjs exercises the public exports, a mapping, a document
stream and a serialization round trip. Run it from a fresh consumer directory
with the built distribution installed as node_modules/ymlcodec. This public
smoke test covers only a fraction of the upstream requirements. Preserve
the full behavioral requirements for grading. Record Node compatibility
separately if measured.

## Pilot status

Blocked before worker scheduling. The existing TypeScript preflight in
bench/run.py checks both CommonJS and ESM import restrictions. Local Bun 1.4.4
also exposes a YAML implementation directly. Reproduce this capability with
`bun -e 'console.log(typeof Bun.YAML?.parse)'`. A result of `function` means
a package-import restriction alone cannot enforce independent implementation.
Verify both restrictions in the actual frozen worker and judge environments
for each starter before collecting scores. A prompt prohibition or a passing
public consumer smoke test is insufficient evidence of enforcement.

Run `bash bench/bun-yaml/preflight.sh /path/to/Zero2Repo` from the maintainer
checkout. The diagnostic uses a disposable package and returns nonzero when
a required runtime control fails. The package fixture validates resolution,
independently of YAML correctness.
