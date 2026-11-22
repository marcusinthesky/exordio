#!/usr/bin/env bash
# Model-free local diagnostic. Run with the pinned upstream checkout as argument.
set -eu
hooks="$(git -C "${1:?supply the Zero2Repo checkout}" rev-parse --show-toplevel)/benchmark/coding_bench_harbor"
test "$(git -C "$1" rev-parse HEAD)" = c10b60ca3f2d9498a7e2dfea6b4a881037a0cccc
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
pkg=node_modules/ymlcodec
mkdir -p "$pkg/dist"
echo '{"name":"ymlcodec","type":"module","exports":{".":{"import":"./dist/index.js"}}}' > "$pkg/package.json"
echo 'export const sentinel = 42;' > "$pkg/dist/index.js"
echo 'import { sentinel } from "ymlcodec"; if (sentinel !== 42) process.exit(1);' > consumer.mjs
bun consumer.mjs
mv "$pkg/dist/index.js" "$pkg/dist/missing.js"
if bun consumer.mjs >broken.log 2>&1; then exit 1; fi
grep -q 'ymlcodec\|dist/index' broken.log
echo 'PASS package consumer loaded good entry and rejected broken entry'
mkdir -p node_modules/control-package
echo 'module.exports = 42' > node_modules/control-package/index.js
failed=0
for ext in mjs cjs; do
  if [ "$ext" = mjs ]; then expr='await import("control-package")'; else expr='require("control-package")'; fi
  echo "try { $expr } catch (e) { if (e.code === 'CODING_BENCH_IMPORT_BAN') { console.log(e.code); process.exit(0) } throw e }" > "probe.$ext"
  bun "probe.$ext"
  if CODING_BENCH_WORKSPACE="$work" CODING_BENCH_IMPORT_BAN=control-package \
    NODE_OPTIONS="--require $hooks/_cb_import_block.cjs --import $hooks/_cb_import_block_esm.mjs" \
    bun "probe.$ext" > "restricted.$ext.log" && grep -qx CODING_BENCH_IMPORT_BAN "restricted.$ext.log"; then
    echo "PASS upstream $ext rejection"
  else
    echo "BLOCKED upstream $ext rejection unverified"
    failed=1
  fi
done
if bun -e 'process.exit(typeof Bun.YAML?.parse === "function" ? 0 : 1)'; then
  echo 'BLOCKED runtime YAML implementation available'
  failed=1
fi
exit "$failed"
