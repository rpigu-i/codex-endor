---
name: endor-bazel
description: Run the bundled Bazel demo or use free Endor Labs MCP package checks or enterprise CLI scans with Bazel workspaces to scan selected targets, plan Bazel dependency scans, trace package consumers or identify targets affected by changes.
---

Honor explicit free or enterprise requests. Otherwise choose free when no organization namespace is configured, and enterprise for authorized native scans in a configured namespace. Never switch data-sharing modes silently on failure. The MCP scan tool lacks Bazel controls. For an individual package version without a build graph, use endor-query.

## Bundled demo

For a request to try the bundled example, run `sh scripts/demo.sh` relative to this skill directory. It copies examples/free-demo to a temporary workspace and validates the local graph. Append --live only for a requested live Endor Labs lookup. Report the two consumers and deliberately incomplete target. The sample models lodash with a tag and contains no installed npm dependency.

## Select scope

Locate the workspace root (MODULE.bazel, WORKSPACE, WORKSPACE.bazel or REPO.bazel). In a monorepo resolve the relevant root from the requested labels and files. Check the installed endorctl scan help and repository build instructions. Bazel may execute workspace code or fetch dependencies. Run builds and queries only in a trusted workspace.

Use Python 3.8+ and absolute script paths resolved from this skill's directory. Run queries only for a requested analysis. For a preview, show the commands without executing them.

## Free package checks

Select exact targets or a query as below. For a workspace request identify the relevant application targets first. Apply requested exclusions to the entry point query. Preserve any supplied --bazelrc. Use a temporary inventory outside the workspace.

```sh
inventory=$(mktemp)
python3 scripts/free.py ROOT --target //services/api:server > "$inventory"
python3 -B scripts/check.py < "$inventory"
```

Run the two Python steps separately. Inspect the inventory between them. Only check public packages or coordinates authorized for disclosure. For private or ambiguous packages omit their rows and report exclusions. The checker sends ecosystem, package name and exact version via endorctl MCP. It needs no organization namespace. For local inventory only, stop after discovery.

Discovery reads Maven coordinates, npm_package_store attributes and package URL tags from Bazel query XML. Where evidence is missing, inspect resolved lockfiles and generated repository metadata. Supply verified mappings via --map FILE using JSON such as `{"@pip//requests:pkg":["python","requests","2.32.3"]}`. Match the actual query label and selected version. Never infer a version from a range, label spelling or unrelated lockfile entry. Rerun discovery with the mapping. Exit 3 means no resolved packages.

Report vulnerability IDs, malware IDs and recommended versions separately per package with consuming targets. Include incomplete_targets (empty list means no recognized packages), unused_mappings and lookup_error. Missing metadata, implicit dependencies, tools and configuration differences limit coverage. These are candidate build dependencies. Do not claim complete coverage, runtime reachability or policy enforcement.

## Enterprise CLI scans

Use scripts/scan.py for native scans. Replace ROOT with the workspace path. Without --run it only prints a shell-quoted preview.

```sh
python3 scripts/scan.py ROOT --defaults
python3 scripts/scan.py ROOT --target //services/api:server --target //jobs:worker
python3 scripts/scan.py ROOT --query 'kind("java_binary rule", //services/...)' --exclude //services:demo
```

The installed CLI may default to Python and Java binaries only. For a workspace scan inspect rule kinds with bazel query --output=label_kind '//...' and choose a query matching supported entry points. State omissions. Use --defaults only when that discovery scope fits. Optional flags include --aspects, --internal, --bazelrc FILE and --namespace NAME. Use only requested or project-configured settings.

## Trace dependencies and changes

- For a package, resolve its exact version and external Bazel label from the lockfile, generated repository metadata or build declarations. Use the Endor MCP package check for advisory IDs. Never guess external labels from package names.
- To find consumers, run a query like `bazel query 'kind(".* rule", rdeps(//..., @maven//:org_example_lib))'` with the actual label. For evidence use `bazel query 'somepath(//services/api:server, @maven//:org_example_lib)'`. Report potential build dependencies separately from confirmed runtime reachability.
- For local changes combine Git tracked changes against HEAD and untracked nonignored paths. For branch comparisons use the requested merge base. Map files to their nearest Bazel package and verify source labels with bazel query. For example, `bazel query 'kind("(py_binary|java_binary) rule", rdeps(//..., set(//lib:a.py //lib:b.py)))'`. Adapt the kinds to the project. Pass the resulting entry points as repeated --target arguments. Never fall back to a broader scan on empty or failed discovery.
- For deleted files inspect the base graph if available. BUILD edits can affect the entire package. Shared .bzl, module, toolchain and configuration changes can affect multiple packages. Explain incomplete coverage and propose a broader scope when exact mapping fails. Keep query configuration consistent with the scan.

## Execute and report enterprise scans

For a requested enterprise scan append --run. For a plan or graph-only question stop before scanning. The helper uses PR mode to avoid ongoing monitoring. It communicates with Endor Labs and requires CLI authentication and scan permissions. Do not assume free MCP access grants these. Respect repository data-sharing limits.

Report selected targets or query, exclusions, completed coverage, findings and available fixes. Distinguish build errors, access failures and partial results from a clean scan. If account access fails, offer individual package checks for resolved versions and identify the missing graph coverage.
