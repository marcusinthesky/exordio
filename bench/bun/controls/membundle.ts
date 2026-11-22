#!/usr/bin/env bun
// Persistence and CLI protocol canary covering the public development checks.
import {mkdirSync, readFileSync, writeFileSync, readdirSync} from "node:fs";
const [cmd, arg, dir, ...opts] = process.argv.slice(2);
const emit = (v: unknown) => console.log(JSON.stringify(v));
const opt = (name: string) => opts[opts.indexOf(name) + 1];
if (cmd === "init") {
  mkdirSync(arg, {recursive:true});
  writeFileSync(arg + "/index.md", "---\nmembundle_version: 0.2\n---\n");
} else if (cmd === "create") {
  const file = arg + ".md";
  writeFileSync(dir + "/" + file, "---\ntitle: " + opt("--title") + "\ntype: " + opt("--type") + "\n---\n" + opt("--body"));
  emit({status:"success", path:file, concept_id:arg});
} else if (cmd === "show") {
  const raw = readFileSync(dir + "/" + arg + ".md", "utf8");
  if (opts.includes("--raw")) process.stdout.write(raw);
  else emit({id:arg, body:raw.split("---\n").at(-1)});
} else if (cmd === "search") {
  emit(readdirSync(dir).filter(f => f.endsWith(".md") && readFileSync(dir + "/" + f,"utf8").includes(arg)).map(f => ({concept_id:f.slice(0,-3)})));
} else if (cmd === "validate") {
  emit({is_conformant:readdirSync(arg).every(f => readFileSync(arg + "/" + f,"utf8").startsWith("---\n"))});
}
