"""Collect local Bazel package evidence for review before Endor MCP checks."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from urllib.parse import unquote


def coordinate(eco, name, version):
    if (eco in {"maven", "npm", "python", "go", "java"} and name
            and not any(c.isspace() for c in name)
            and re.fullmatch(r"v?\d[\w.+!-]*", version)
            and not re.search(r"(^|\.)[xX]($|\.)", version)):
        return eco, name, version


def packages(rule):
    attrs = {item.get("name"): item.get("value", "") for item in rule.findall("string")}
    if rule.get("class", "").lstrip("_") == "npm_package_store":
        yield coordinate("npm", attrs.get("package", ""), attrs.get("version", ""))
    for item in rule.findall("./list[@name='tags']/string"):
        tag = item.get("value", "")
        if tag.startswith("maven_coordinates="):
            fields = tag.split("=", 1)[1].split(":")
            if len(fields) in (3, 4, 5):
                yield coordinate("maven", ":".join(fields[:2]), fields[-1])
        tag = tag[5:] if tag.startswith("purl=") else tag
        if tag.startswith("pkg:"):
            body = tag.split("?", 1)[0].split("#", 1)[0]
            eco, _, rest = body[4:].partition("/")
            name, _, version = rest.rpartition("@")
            name = unquote(name)
            if eco == "maven":
                name = name.replace("/", ":")
            yield coordinate({"pypi": "python", "golang": "go"}.get(eco, eco),
                             name, unquote(version))


def discover(root, targets, query, mapping, rc):
    def bazel(expr, fmt):
        cmd = ["bazel"]
        if rc:
            cmd.append("--bazelrc=" + str(rc))
        return subprocess.check_output(cmd + ["query", "--noimplicit_deps", "--notool_deps",
                                              "--output=" + fmt, "--", expr], cwd=root, text=True)

    if query:
        targets = bazel(query, "label").splitlines()
    if not targets:
        raise ValueError("No targets selected")
    grouped, gaps, used = {}, {}, set()
    for target in sorted(set(targets)):
        if not re.fullmatch(r"(?:@@?[\w.+~-]+)?//[\w./+~-]*:[\w./+~=-]+", target) or target.endswith(":all") or "..." in target:
            raise ValueError("Expected an exact target label with a colon: " + target)
        graph = ET.fromstring(bazel('deps("' + target + '")', "xml"))
        found, unknown = set(), set()
        for node in graph:
            label = node.get("name", "")
            evidence = list(packages(node))
            coords = set(filter(None, evidence))
            if label in mapping:
                used.add(label)
                coords.add(mapping[label])
            if len(coords) > 1:
                raise ValueError("Conflicting package evidence for " + label)
            if coords:
                key = coords.pop()
                found.add(key)
                grouped.setdefault(key, {}).setdefault(target, set()).add(label)
            elif label.startswith("@") or evidence:
                unknown.add(label)
        if unknown or not found:
            gaps[target] = sorted(unknown)
    rows = [dict(ecosystem=e, dependency_name=n, version=v,
                 targets={t: sorted(labels) for t, labels in evidence.items()})
            for (e, n, v), evidence in sorted(grouped.items())]
    return dict(packages=rows, incomplete_targets=gaps, unused_mappings=sorted(set(mapping) - used))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--target", action="append")
    scope.add_argument("--query")
    parser.add_argument("--map", type=Path, help="JSON mapping exact graph labels to package triples")
    parser.add_argument("--bazelrc", type=Path)
    args = parser.parse_args()
    root = args.workspace.resolve()
    if not any((root / f).is_file() for f in ("MODULE.bazel", "WORKSPACE", "WORKSPACE.bazel", "REPO.bazel")):
        parser.error("Select the Bazel workspace root")
    mapping = {}
    if args.map:
        raw = json.loads(args.map.read_text())
        if not isinstance(raw, dict):
            parser.error("Expected a JSON object")
        for label, triple in raw.items():
            if (not isinstance(triple, list) or len(triple) != 3
                    or not all(isinstance(x, str) for x in triple) or not coordinate(*triple)):
                parser.error("Invalid package triple for " + label)
            mapping[label] = tuple(triple)
    try:
        report = discover(root, args.target, args.query, mapping, args.bazelrc)
    except (ValueError, OSError, ET.ParseError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))
    return 0 if report["packages"] else 3


if __name__ == "__main__":
    sys.exit(main())
