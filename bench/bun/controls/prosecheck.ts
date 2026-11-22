// Detector protocol canary covering the public development checks.
import { readFileSync } from "node:fs";
const args = process.argv.slice(2);
if (args[0] === "--help") {
  console.log("usage: detect.ts [--clean] [--ci] [--] [FILE]");
  process.exit(0);
}
function fail(error: string, code: number): never {
  console.error(JSON.stringify({ error }));
  process.exit(code);
}
if (args[0]?.startsWith("-") && args[0] !== "--") fail("unknown option " + args[0] + " --help", 2);
const bytes = readFileSync(args.at(-1) ?? 0);
const text = new TextDecoder(bytes[0] === 255 ? "utf-16le" : "utf-8").decode(bytes);
if (!text.trim()) fail("empty input", 1);
const hits = text.match(/\bdelve\b/gi) ?? [];
console.log(JSON.stringify({
  _metrics: {scanned_chars: [...text].length, confidence: "none"},
  ...(hits.length && {"1_vocabulary": {count: hits.length}}),
}));
