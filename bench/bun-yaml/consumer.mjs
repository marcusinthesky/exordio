// Run from an independent consumer directory with the built package installed.
import assert from "node:assert/strict";
import * as yaml from "ymlcodec";

for (const name of [
  "load", "loadAll", "dump", "Schema", "FAILSAFE_SCHEMA", "JSON_SCHEMA",
  "CORE_SCHEMA", "YAML11_SCHEMA", "defineScalarTag", "defineSequenceTag",
  "defineMappingTag", "mapTag", "realMapTag", "legacyMapTag", "mergeTag",
]) {
  assert.ok(name in yaml, `Missing public export ${name}`);
}

assert.deepEqual(yaml.load("answer: 42\n"), { answer: 42 });
assert.deepEqual(yaml.loadAll("---\none\n---\ntwo\n"), ["one", "two"]);
const value = { enabled: true, items: ["one", "two"] };
assert.deepEqual(yaml.load(yaml.dump(value)), value);
