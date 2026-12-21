#!/bin/sh
set -eu
cd "$(dirname "$0")"
CODEX_HOME=$(mktemp -d)
export CODEX_HOME
trap 'rm -rf "$CODEX_HOME"' EXIT
codex plugin marketplace add "$PWD"
codex plugin add endor-labs@codex-endor --json
installed="$CODEX_HOME/plugins/cache/codex-endor/endor-labs/local"
for file in plugin.json .mcp.json skills/endor-query/SKILL.md; do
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
