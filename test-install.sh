#!/bin/sh
set -eu
cd "$(dirname "$0")"
CODEX_HOME=$(mktemp -d)
export CODEX_HOME
trap 'rm -rf "$CODEX_HOME"' EXIT
codex plugin marketplace add "$PWD"
codex plugin add endor-labs@codex-endor --json
installed="$CODEX_HOME/plugins/cache/codex-endor/endor-labs/local"
for file in skills/endor-bazel/examples/free-demo/BUILD.bazel skills/endor-bazel/examples/free-demo/MODULE.bazel skills/endor-bazel/scripts/demo.sh plugin.json .mcp.json skills/endor-query/SKILL.md skills/endor-bazel/SKILL.md skills/endor-bazel/scripts/scan.py skills/endor-bazel/scripts/free.py skills/endor-bazel/scripts/check.py; do
  cmp "plugins/endor-labs/$file" "$installed/$file"
done
codex mcp list --json > "$CODEX_HOME/servers.json"
python3 - "$CODEX_HOME/servers.json" <<'PY'
import json
import sys
with open(sys.argv[1]) as source:
    server, = json.load(source)
assert server["name"] == "endor-cli-tools" and server["enabled"]
transport = server["transport"]
assert transport["type"] == "stdio"
assert transport["command"] == "endorctl"
assert transport["args"] == ["ai-tools", "mcp-server"]
assert "ENDOR_NAMESPACE" in transport["env_vars"]
print("Plugin installation and MCP registration passed.")
PY

# Exercise the installed helper without building code or contacting Endor Labs.
python3 - "$installed/skills/endor-bazel/scripts/scan.py" "$CODEX_HOME" <<'PY'
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys

root = Path(sys.argv[2]) / "sample project"
root.mkdir()
(root / "MODULE.bazel").touch()
(root / ".bazelrc").touch()
for name in ("bazel", "endorctl"):
    stub = root / name
    stub.write_text("#!" + sys.executable + "\nimport sys,json,os\nprint(json.dumps([os.getcwd(), sys.argv[1:]]))\nsys.exit(7)\n")
    stub.chmod(0o700)

def check(*args, status=0):
    result = subprocess.run([sys.executable, sys.argv[1], str(root), *args],
                            env=dict(os.environ, PATH=str(root)), capture_output=True, text=True)
    assert result.returncode == status, result
    return result.stdout

assert "--use-bazel" in shlex.split(check("--defaults"))
check(status=2)
check("--query", " ", status=2)
check("--target", "//...", status=2)
check("--target", "//a:b", "--query", "//...", status=2)
args = ["--target", "//a:b", "--target", "//c:d", "--exclude", "//a:test",
        "--internal", "--aspects", "--bazelrc", ".bazelrc", "--namespace", "example"]
preview = shlex.split(check(*args))
cwd, actual = json.loads(check(*args, "--run", status=7))
assert Path(cwd).samefile(root) and actual == preview[4:]
assert {"--bazel-include-targets=//a:b,//c:d", "--bazel-exclude-targets=//a:test",
        "--bazel-show-internal-targets", "--use-bazel-aspects", "--namespace=example",
        "--bazel-rc-path=" + str(root.resolve() / ".bazelrc"), "--pr", "--dependencies"} <= set(actual)
query = 'kind("java_binary rule", //services/...)'
_, actual = json.loads(check("--query", query, "--run", status=7))
assert "--bazel-targets-query=" + query in actual
print("Bazel preview, scope and simulated CLI checks passed.")
PY

python3 -B - "$installed/skills/endor-bazel/scripts" <<'PY'
import sys
from unittest.mock import patch
sys.path.insert(0, sys.argv[1])
from free import discover, coordinate
from check import lookup

graph = """<query>
<rule name="@maven//:lib"><list name="tags"><string value="maven_coordinates=g:a:1.0"/></list></rule>
<rule name="//:npm" class="npm_package_store"><string name="package" value="lodash"/><string name="version" value="4.17.20"/></rule>
<rule name="@pip//pkg:lib"/>
<rule name="@unresolved//:dep"/>
</query>"""
with patch("free.subprocess.check_output", side_effect=["//:one\n//:two", graph, graph]):
    report = discover(".", None, "//...", {"@pip//pkg:lib": ("python","demo","2.0")}, None)
assert len(report["packages"]) == 3
assert report["incomplete_targets"]["//:one"] == ["@unresolved//:dep"]
assert not coordinate("npm", "lodash", "^4.0")
assert not coordinate("npm", "lodash", "4.x")
row = next(r for r in report["packages"] if r["ecosystem"] == "npm")
assert set(row["targets"]) == {"//:one", "//:two"}
def call(method, params, number):
    assert params["arguments"] == dict(ecosystem="npm", dependency_name="lodash", version="4.17.20")
    return {"structuredContent": dict(version_checked="4.17.20", is_valid_version=True,
        vulnerability_count=1, vulnerability_ids=["GHSA-example"], malware_count=0, malware_ids=None)}
assert lookup(call, row, 2)["vulnerability_ids"] == ["GHSA-example"]
for result in ({"isError": True}, {"structuredContent":{"version_checked":"4.18.1","is_valid_version":True}}):
    try:
        lookup(lambda *args: result, row, 3)
    except ValueError:
        continue
    raise AssertionError("Invalid response accepted")
print("Free package mapping, lookup scope and failure handling passed.")
PY

# Check the complete stdio flow with a synthetic MCP server.
stub="$CODEX_HOME/sample project/endorctl"
cat > "$stub" <<'PY'
#!/usr/bin/env python3
import json, sys
assert sys.argv[1:] == ["ai-tools", "mcp-server"]
for line in sys.stdin:
    req = json.loads(line)
    if "id" not in req:
        continue
    result = {}
    if req["method"] == "tools/call":
        assert req["params"]["name"] == "check_dependency_for_risks"
        args = req["params"]["arguments"]
        assert set(args) == {"ecosystem", "dependency_name", "version"}
        result = {"structuredContent": dict(is_valid_version=True, version_checked=args["version"],
            vulnerability_count=0, malware_count=0, error="")}
    print(json.dumps(dict(jsonrpc="2.0", id=req["id"], result=result)), flush=True)
PY
PATH="$CODEX_HOME/sample project:$PATH" python3 -B "$installed/skills/endor-bazel/scripts/check.py" > "$CODEX_HOME/result.json" <<'JSON'
{"packages":[{"ecosystem":"npm","dependency_name":"lodash","version":"4.17.20","targets":{"//:app":["//:lib"]}}]}
JSON
python3 - "$CODEX_HOME/result.json" <<'PY'
import json, sys
row = json.load(open(sys.argv[1]))["packages"][0]
assert row["targets"] == {"//:app":["//:lib"]} and row["risk"]["malware_ids"] == []
print("Free MCP stdio integration passed with a simulated server.")
PY

if [ "${1:-}" = --bazel ]; then
  sh "$installed/skills/endor-bazel/scripts/demo.sh"
fi
