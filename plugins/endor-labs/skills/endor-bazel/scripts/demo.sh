#!/bin/sh
set -eu
case "$#:$*" in
  0:|1:--live) ;;
  *) echo "Usage: sh demo.sh [--live]" >&2; exit 2 ;;
esac
scripts=$(CDPATH= cd "$(dirname "$0")" && pwd)
demo=$(mktemp -d)
trap 'rm -rf "$demo"' EXIT
cp "$scripts/../examples/free-demo/BUILD.bazel" "$scripts/../examples/free-demo/MODULE.bazel" "$demo/"
python3 "$scripts/free.py" "$demo" --query 'set(//:app //:worker //:other)' > "$demo/inventory.json"
python3 - "$demo/inventory.json" <<'PY'
import json, sys
with open(sys.argv[1]) as stream:
    report = json.load(stream)
expected = dict(ecosystem="npm", dependency_name="lodash", version="4.17.20",
                targets={"//:app": ["//:lodash"], "//:worker": ["//:lodash"]})
if report["packages"] != [expected] or report["incomplete_targets"] != {"//:other": []}:
    sys.exit("Unexpected Bazel inventory. No lookup performed.\n" + json.dumps(report, indent=2))
print("PASS: one package, two consumers, one incomplete target.", file=sys.stderr)
PY
if [ "${1:-}" = --live ]; then
    python3 -B "$scripts/check.py" < "$demo/inventory.json"
else
    cat "$demo/inventory.json"
fi
