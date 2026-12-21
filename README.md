# Endor Labs for Codex

```text
##### #   # ####   ###  ####    #      ###  ####   ####
#     ##  # #   # #   # #   #   #     #   # #   # #
####  # # # #   # #   # ####    #     ##### ####   ###
#     #  ## #   # #   # #  #    #     #   # #   #     #
##### #   # ####   ###  #   #   ##### #   # ####  ####

---------------------[ FOR CODEX ]---------------------
```

Ask Codex to check a package before you install it, explain an advisory, or look up an existing Endor Labs finding. This community plugin uses the local `endorctl` CLI to connect Codex to the [Endor Labs MCP server](https://docs.endorlabs.com/setup-deployment/mcp/index).

**No organization namespace or admin access?** Start with the [free developer workflow](https://www.endorlabs.com/platform/developer). We verified the public package check below without configuring an organization namespace.

## Install the plugin

You need a Codex CLI that supports `codex plugin` and a local copy of this repository. On macOS with Homebrew, install `endorctl` if you don't already have it.

```sh
brew install endorlabs/tap/endorctl
```

From the root of this repository, verify the CLI and install the plugin into your Codex profile.

```sh
command -v endorctl
endorctl ai-tools mcp-server --help
codex plugin marketplace add "$PWD"
codex plugin add endor-labs@codex-endor
codex mcp list
```

Look for `endor-cli-tools` in the list. Restart Codex and open a new chat in the project you want to work on. In the Codex terminal interface, you can also use `/mcp` to check the connection.

## Run your first check

Paste this into Codex. You don't need to install lodash or open a JavaScript project.

> Use Endor Labs to check npm lodash 4.17.20 for known risks. List vulnerability IDs separately from malware detections and show the recommended upgrade.

Complete browser sign-in if prompted. The first request may take a few moments. Keep credentials out of chat and the repository.

In our live test, Endor Labs checked exactly `4.17.20`, returned three vulnerability advisories and zero malware detections, and recommended `4.18.1`. Results can change as Endor Labs updates its data. To verify the connection, check that the response names the requested version and reports a completed lookup. A failed request tells you nothing about package safety.

## More prompts to try

- **Check a locked dependency** — “Use Endor Labs to check every version of lodash resolved in package-lock.json. Group the results by version.”
- **Understand an advisory** — “Use Endor Labs to explain GHSA-35jh-r3h4-6jhm. Which versions are affected, and which release contains the fix?”
- **Compare upgrade options** — “Use Endor Labs to compare npm lodash 4.17.20 with its recommended upgrade. Check both versions and leave my files unchanged.”

The bundled [endor-query skill](plugins/endor-labs/skills/endor-query/SKILL.md) guides these requests. For the most precise results, include the package ecosystem, name and exact version, or point Codex to a lockfile.

## Scan Bazel targets

The [endor-bazel skill](plugins/endor-labs/skills/endor-bazel/SKILL.md) supports two workflows. Specify a mode in your prompt. Without a configured namespace the skill defaults to free package checks. Both workflows require Python 3.8+, Bazel and endorctl. Use trusted workspaces because Bazel can execute code and fetch dependencies.

### Try the bundled Bazel example

The [sample project](plugins/endor-labs/skills/endor-bazel/examples/free-demo/BUILD.bazel) uses a package URL tag to model a dependency. It never installs or executes lodash. You can try it without a namespace or a project of your own.

In Codex, ask “Run the bundled Endor Labs Bazel demo locally and show me the dependency map.” Or run this from the repository root with Python 3.8+ and Bazel on PATH.

```sh
sh plugins/endor-labs/skills/endor-bazel/scripts/demo.sh
```

The script copies the project to a temporary directory, queries Bazel and checks the result. Bazel may download build metadata. This step makes no Endor Labs lookup.

```text
PASS: one package, two consumers, one incomplete target.
//:app     ─┐
            ├── //:lodash  →  npm lodash 4.17.20
//:worker  ─┘
//:other   →  no package metadata (incomplete)
```

For a live report, install `endorctl` and run the following command. Complete browser sign-in if prompted. The script verifies the inventory before sending a single package lookup for npm lodash 4.17.20.

```sh
sh plugins/endor-labs/skills/endor-bazel/scripts/demo.sh --live
```

In our live run, both consumers shared three advisories, zero malware detections and a recommended upgrade to 4.18.1. These results can change. Look for `risk` in the JSON report. A `lookup_error` means the check failed. The deliberately empty target stays under `incomplete_targets` even when the lookup succeeds.

To test the copy installed into a temporary Codex profile, run `sh test-install.sh --bazel`. This runs the package tests and the local demo.

### Free package checks

> Use free Endor Labs checks for //services/api:server and //jobs:worker. Show which targets use each affected package and list any gaps.

Bazel discovers the dependency graph locally. The plugin checks each unique package version through MCP and associates the response with all selected consumers. Only package coordinates are passed as lookup arguments. Review private package names before sharing them. No organization namespace is required.

To run manually from this checkout, replace the workspace and label below. Review the inventory before running the second block.

```sh
scripts=plugins/endor-labs/skills/endor-bazel/scripts
inventory=$(mktemp)
python3 "$scripts/free.py" /path/to/workspace --target //services/api:server > "$inventory"
cat "$inventory"
```

```sh
python3 -B "$scripts/check.py" < "$inventory"
```

Discovery accepts repeated `--target` labels or one `--query`. It reads Maven coordinate tags, npm package store attributes and package URL tags. For other dependencies pass `--map FILE` with exact Bazel labels and verified versions from your lockfile. For example, a mapping file could contain `{"@pip//requests:pkg":["python","requests","2.32.3"]}`.

Review `incomplete_targets`, `unused_mappings` and per-package `lookup_error` fields. An empty list under a target means no package was resolved. Discovery exits with code 3 if nothing resolves. This workflow excludes implicit and tool dependencies, can miss untagged packages and cannot establish runtime reachability or evaluate enterprise policies.

### Enterprise scans

Use the native [Endor Labs CLI](https://docs.endorlabs.com/developers-api/cli/commands/scan) with a namespace and scan permissions. Request enterprise mode explicitly to keep native scan scope and policy settings separate from free lookups.

Open a trusted Bazel project in Codex and try these prompts.

- “Preview an Endor Labs scan of //services/api:server without running it.”
- “Use Endor Labs to scan the Java binaries under //services/... with our .bazelrc and include internal targets.”
- “Which Bazel targets depend on @maven//:org_example_lib? Show a dependency path.” Replace the example with a label from your workspace.
- “Scan only the Bazel binaries affected by my uncommitted changes. Flag files you can’t map to targets.”

The command preview requires Python 3.8+ and a workspace root. To try it from this checkout, replace the example path and label.

```sh
python3 plugins/endor-labs/skills/endor-bazel/scripts/scan.py /path/to/workspace --target //services/api:server
```

Add `--run` to execute. Use repeated `--target` arguments, a single `--query`, or `--defaults` for CLI discovery. In endorctl v1.7.1344 the default query selects Python and Java binaries only. Use `--help` for exclusions, aspects and other options.

Live scans require `bazel` and `endorctl` on PATH and an Endor Labs identity with scan access. Bazel can run workspace code and fetch dependencies. The helper uses PR mode and sends scan data to Endor Labs. The native CLI requires a namespace. If access fails, explicitly request free package checks to switch modes. Graph queries identify possible dependencies and do not establish runtime reachability.

## Look up organization records

For private projects, findings, scan results and policies, use an identity with read access to the relevant namespace. Replace the example value below and launch Codex from the same shell.

```sh
export ENDOR_NAMESPACE="your-namespace"
codex
```

For enterprise SSO or a regional endpoint, use the settings your organization provides for `ENDOR_MCP_SERVER_AUTH_MODE`, `ENDOR_MCP_SERVER_AUTH_TENANT` and `ENDOR_API` as applicable. If you use the desktop app, ensure its launch environment includes these settings and restart it.

Try one of these prompts with an exact project name or finding UUID.

> Use Endor Labs to look up the project named my-api in my configured namespace. Show its repository and latest scan date if available.

> Retrieve the Endor Labs finding with UUID <finding-uuid>. Summarize its severity, status and recommended fix. Omit any secret values.

The MCP server runs locally and communicates with Endor Labs cloud. Before requesting a repository scan, confirm which files and data your organization permits you to share. Available tools depend on your access. We verified the public package lookup only. Private queries and a successful enterprise scan remain unverified.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Codex cannot find `endorctl` | Run `command -v endorctl` in the environment used to launch Codex. Restart Codex after changing PATH. |
| `endor-cli-tools` is missing | Run `codex plugin list` and `codex mcp list` in the same Codex profile where you installed the plugin. |
| Startup logs show `403` for `demo-trial/policies` | Try the public package check above. It succeeded in our test despite that warning. |
| A private lookup returns `403` | Check your signed-in identity, namespace and read permissions for the requested resource. |

## Test the package locally

Run `sh test-install.sh` from the repository root with Codex and Python 3 installed. The script installs into a temporary Codex profile, checks the packaged files and MCP registration, tests Bazel command handling with simulated executables, then removes the profile. It does not install into your usual profile, start `endorctl` or contact Endor Labs. Use the first package check above to test live access.

## Uninstall

```sh
codex plugin remove endor-labs@codex-endor
codex plugin marketplace remove codex-endor
```

These commands leave the separately installed `endorctl` CLI in place.
