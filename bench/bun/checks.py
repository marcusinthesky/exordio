"""Public development checks for three Bun adaptations. Run commands only in the judge container."""

import json
import shlex


def pathsel(run):
    build = run("cd /app && bun run build")
    yield "build", build.returncode == 0
    setup = run("mkdir -p node_modules && ln -s /app node_modules/pathsel")
    if setup.returncode:
        raise RuntimeError("could not set up package consumer")
    examples = {
        "package": "/\\.(?:m?js)$/.test(import.meta.resolve('pathsel'))"
        " && typeof p.search === 'function' && typeof p.compile === 'function'",
        "field": "p.search('a.b', {a:{b:3}}) === 3",
        "missing": "p.search('missing', {}) === null",
        "projection": "JSON.stringify(p.search('rows[*].id',{rows:[{id:4},{id:9}]})) === '[4,9]'",
        "compiled": "(() => {const q=p.compile('x');"
        "return q.search({x:2})===2 && q.search({x:8})===8})()",
        "syntax": "(() => {try {p.compile('[')} catch(e){"
        "return e instanceof Error && Number.isInteger(e.lex_position)}return false})()",
    }
    for name, condition in examples.items():
        script = f'import * as p from "pathsel"; process.exit(({condition}) ? 0 : 1)'
        result = run("bun -e " + shlex.quote(script))
        yield name, result.returncode == 0


def prosecheck(run):
    cmd = "bun /app/scripts/detect.ts --"
    help_result = run(cmd + " --help")
    yield (
        "help",
        help_result.returncode == 0
        and help_result.stdout.splitlines()[:1]
        == [b"usage: detect.ts [--clean] [--ci] [--] [FILE]"],
    )
    for name, args, text, code in [
        ("stdin", "", "We delve into details.", 0),
        ("utf16-file", "-- -sample", "We delve into details.", 0),
        ("empty", "", "", 1),
        ("bad-option", "--unknown", "", 2),
    ]:
        data = text.encode("utf-16" if name == "utf16-file" else "utf-8")
        # POSIX printf %b accepts octal escapes, including embedded zero bytes.
        escaped = "".join(f"\\0{b:03o}" for b in data)
        feed = "printf '%b' " + shlex.quote(escaped)
        command = feed + (" > ./-sample && " if name == "utf16-file" else " | ") + cmd
        result = run(command + " " + args)
        success = result.returncode == code
        try:
            if code:
                error = json.loads(result.stderr.splitlines()[-1])["error"]
                success &= not result.stdout and (
                    error == "empty input"
                    if code == 1
                    else "--unknown" in error and "--help" in error
                )
            else:
                report = json.loads(result.stdout)
                metrics = report["_metrics"]
                success &= metrics["scanned_chars"] == len(text) and metrics["confidence"] == "none"
                success &= any(k.startswith("1_") and v["count"] >= 1 for k, v in report.items())
        except (IndexError, KeyError, TypeError, ValueError, AttributeError):
            success = False
        yield name, success


def membundle(run):
    def invoke(args):
        return run("/app/bin/membundle " + args)

    yield "build", run("cd /app && make build && test -x bin/membundle").returncode == 0
    yield (
        "init",
        invoke("init knowledge").returncode == 0
        and run("test -f knowledge/index.md").returncode == 0,
    )
    for name, args, predicate in [
        (
            "create",
            "create willow knowledge --type concept --title Willow --body Leaves --json",
            lambda r: r["status"] == "success" and r["path"] == "willow.md",
        ),
        (
            "show",
            "show willow knowledge --json",
            lambda r: r["id"] == "willow" and r["body"].strip() == "Leaves",
        ),
        (
            "search",
            "search Willow knowledge --json",
            lambda r: any(x["concept_id"] == "willow" for x in r),
        ),
    ]:
        result = invoke(args)
        try:
            success = result.returncode == 0 and predicate(json.loads(result.stdout))
        except (KeyError, TypeError, ValueError, AttributeError):
            success = False
        yield name, success
    raw = invoke("show willow knowledge --raw")
    file = run("cat knowledge/willow.md")
    yield (
        "stored-record",
        raw.returncode == file.returncode == 0
        and raw.stdout == file.stdout
        and b"---" in file.stdout,
    )
    run("printf '%s\\n' 'no frontmatter' > knowledge/willow.md")
    result = invoke("validate knowledge --json")
    try:
        invalid = json.loads(result.stdout)["is_conformant"] is False
    except (KeyError, TypeError, ValueError):
        invalid = False
    yield "malformed", invalid


CHECKS = {"pathsel": pathsel, "prosecheck": prosecheck, "membundle": membundle}
