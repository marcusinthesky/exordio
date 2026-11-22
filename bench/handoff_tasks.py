"""Public handoff briefs and independent black-box acceptance probes."""

import hashlib
import json

COMMON = """Work in /app. Deliver a Python library and executable CLI, product tests, and a README.
A fresh Linux checkout has Python 3.13, uv, Git and the prepared tools on PATH, without network.
Document exactly one single-line shell command per label in README.md, using backticks:
Setup: `...`
Test: `...`
Python: `...`
CLI: `...`
All commands start in the repository root. The Python command accepts -c CODE and can import the
library after setup. Python and CLI are command prefixes. For example, Python: `python`
and CLI: `./bin/my-cli`. The judge appends its own "-c CODE" to Python and its own arguments
to CLI. Keep example Python expressions, flags and filenames out of those two prefixes.
Put complete usage examples on separate lines. Test runs the project's
behavior tests. Use any project layout. Existing starter instructions apply. Changes to the
working tree are submitted when you finish. You may use the Python standard library.
"""

BRIEFS = {
    "records": (
        """Implement recordcheck.validate(text) returning a list of integer IDs in input order.
Input is JSON Lines. Ignore blank lines. Each record is an object with a positive integer id
(booleans are invalid); extra fields are allowed. Reject duplicate IDs and malformed records
with ValueError. CLI takes one UTF-8 file path, prints the JSON array and exits 0. Invalid
records or unreadable files exit 2 with a diagnostic on stderr and no stdout.""",
        """Extend validate(text, *, format="jsonl") and the CLI with optional --format csv.
CSV requires a header with exactly one id column, allows other columns and quoted values,
and accepts only positive ASCII decimal IDs. Ignore empty rows; reject missing fields,
duplicate IDs, unsupported formats and invalid records using the existing error contract.
Keep the original interface and behavior.""",
    ),
    "manifest": (
        """Implement filemanifest.manifest(root) returning a dict mapping relative POSIX paths
to lowercase SHA-256 hex digests. Recursively include regular files including dotfiles, skip
symlinks and directories themselves. CLI takes one directory and emits one JSON object with
keys in sorted order. An invalid root raises ValueError; CLI exits 2 with stderr and empty
stdout. Success exits 0.""",
        """Add filemanifest.compare(old, new) taking two manifest dicts and returning an object
with added, removed and changed keys, each a sorted list of relative paths. CLI compare OLD NEW
reads two UTF-8 JSON manifest files and prints this object. Empty differences succeed.
Unreadable files or invalid manifest objects (non-string or non-lowercase SHA-256 digest values)
use the CLI error contract. Keep the original behavior.""",
    ),
}


def probes(task, stage):
    """Yield (name, shell command, expected parsed JSON); exit checks run inside the container."""
    if task == "records":
        yield (
            "library",
            """$PY -c 'from recordcheck import validate
print(validate(""))
assert validate("{\\"id\\":2}")==[2]'""",
            [],
        )
        yield (
            "cli",
            """printf '%s\n' '{"id":3}' '' '{"id":1,"extra":true}' >/tmp/in; $CLI /tmp/in""",
            [3, 1],
        )
        for name, data in (
            ("duplicate", '{"id":1}\n{"id":1}'),
            ("boolean", '{"id":true}'),
            ("malformed", "{"),
            ("positive", '{"id":0}'),
        ):
            yield name, f"printf '%s' '{data}' >/tmp/in; reject /tmp/in", True
        yield "missing", "reject /tmp/absent", True
        yield (
            "invalid-library",
            """$PY -c 'from recordcheck import validate
try: validate("[]")
except ValueError: print("true")'""",
            True,
        )
        if stage == 2:
            yield (
                "csv-library",
                """$PY -c 'from recordcheck import validate
print(validate("id,name\\n8,x", format="csv"))'""",
                [8],
            )
            yield (
                "csv-cli",
                """printf 'name,id\n"x,y",7\n\n' >/tmp/in; $CLI --format csv /tmp/in""",
                [7],
            )
            yield (
                "csv-duplicate",
                """printf 'id\n2\n02\n' >/tmp/in; reject --format csv /tmp/in""",
                True,
            )
            yield "csv-header", """printf 'name\nx\n' >/tmp/in; reject --format csv /tmp/in""", True
            yield (
                "csv-short-row",
                """printf 'id,name\n3\n' >/tmp/in; reject --format csv /tmp/in""",
                True,
            )
            yield "format", """reject --format unknown /tmp/in""", True
    else:
        empty = hashlib.sha256(b"").hexdigest()
        payload = hashlib.sha256(b"abc").hexdigest()
        yield (
            "library",
            """mkdir -p /tmp/empty
$PY -c 'from filemanifest import manifest
import json; print(json.dumps(manifest("/tmp/empty")))'""",
            {},
        )
        yield (
            "cli",
            """mkdir -p /tmp/tree/z
touch /tmp/tree/z/item
printf abc >/tmp/tree/.dot
ln -sf .dot /tmp/tree/link
$CLI /tmp/tree""",
            {".dot": payload, "z/item": empty},
        )
        yield "missing", "reject /tmp/absent", True
        if stage == 2:
            yield (
                "compare-library",
                """$PY -c 'from filemanifest import compare
import json; print(json.dumps(compare({},{})))'""",
                {"added": [], "changed": [], "removed": []},
            )
            old = json.dumps({"q": empty, "d": empty})
            new = json.dumps({"z": empty, "b": empty, "d": payload})
            yield (
                "compare-cli",
                f"echo '{old}' >/tmp/old; echo '{new}' >/tmp/new; $CLI compare /tmp/old /tmp/new",
                {"added": ["b", "z"], "removed": ["q"], "changed": ["d"]},
            )
            yield (
                "bad-manifest",
                """echo '{"x":"invalid"}' >/tmp/bad; reject compare /tmp/bad /tmp/bad""",
                True,
            )


def check_probe(run, commands, probe):
    name, script, expected = probe
    # Functions preserve shell quoting in the documented launch commands.
    preamble = f"""set -eu
py() {{ {commands["Python"]} "$@"; }}
cli() {{ {commands["CLI"]} "$@"; }}
reject() {{
    rc=0; cli "$@" >/tmp/stdout 2>/tmp/stderr || rc=$?
    test "$rc" = 2 && test ! -s /tmp/stdout && test -s /tmp/stderr || return 1
    echo true
}}
"""
    result = run(preamble + script.replace("$PY", "py").replace("$CLI", "cli"))
    try:
        actual = json.loads(result.stdout)
    except (ValueError, UnicodeError):
        return False
    return (
        result.returncode == 0
        and actual == expected
        and type(actual) is type(expected)
        and (name != "cli" or not isinstance(actual, dict) or list(actual) == sorted(actual))
    )
