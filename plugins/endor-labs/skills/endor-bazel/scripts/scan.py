"""Preview or run a scoped Endor Labs Bazel dependency scan."""
import argparse
from pathlib import Path
import shlex
import shutil
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("workspace", type=Path)
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--defaults", action="store_true", help="Use endorctl target discovery")
    scope.add_argument("--target", action="append", help="Exact Bazel label, repeatable")
    scope.add_argument("--query", help="Bazel target selection expression")
    parser.add_argument("--exclude", action="append", default=[])
    parser.add_argument("--aspects", action="store_true")
    parser.add_argument("--internal", action="store_true")
    parser.add_argument("--bazelrc", type=Path)
    parser.add_argument("--namespace")
    parser.add_argument("--run", action="store_true", help="Execute instead of printing the command")
    args = parser.parse_args()
    root = args.workspace.resolve()
    if not any((root / f).is_file() for f in ("MODULE.bazel", "WORKSPACE", "WORKSPACE.bazel", "REPO.bazel")):
        parser.error("Select the Bazel workspace root")
    cmd = ["endorctl", "scan", "--use-bazel", "--dependencies", "--pr",
           "--output-type=json", "--path=" + str(root)]
    for flag, labels in (("include", args.target), ("exclude", args.exclude)):
        if labels:
            for label in labels:
                if (not label.startswith(("//", "@")) or "//" not in label
                        or any(c.isspace() or c in ',*"' for c in label)
                        or "..." in label or label.endswith((":all", ":", "//"))):
                    parser.error("Expected an exact Bazel label, got " + label)
            cmd.append("--bazel-" + flag + "-targets=" + ",".join(labels))
    if args.query is not None:
        if not args.query.strip():
            parser.error("Empty Bazel query")
        cmd.append("--bazel-targets-query=" + args.query)
    if args.aspects:
        cmd.append("--use-bazel-aspects")
    if args.internal:
        cmd.append("--bazel-show-internal-targets")
    if args.bazelrc:
        rc = (root / args.bazelrc).resolve()
        if not rc.is_file():
            parser.error("Missing bazelrc file")
        cmd.append("--bazel-rc-path=" + str(rc))
    if args.namespace:
        cmd.append("--namespace=" + args.namespace)
    if not args.run:
        print("cd " + shlex.quote(str(root)) + " && " + shlex.join(cmd))
        return 0
    for binary in ("endorctl", "bazel"):
        if not shutil.which(binary):
            parser.error(binary + " is required on PATH")
    return subprocess.run(cmd, cwd=root).returncode


if __name__ == "__main__":
    sys.exit(main())
