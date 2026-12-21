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

The MCP server runs locally and communicates with Endor Labs cloud. Before requesting a repository scan, confirm which files and data your organization permits you to share. Available tools depend on your access. We verified the public package lookup only. Private queries and repository scans remain untested.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Codex cannot find `endorctl` | Run `command -v endorctl` in the environment used to launch Codex. Restart Codex after changing PATH. |
| `endor-cli-tools` is missing | Run `codex plugin list` and `codex mcp list` in the same Codex profile where you installed the plugin. |
| Startup logs show `403` for `demo-trial/policies` | Try the public package check above. It succeeded in our test despite that warning. |
| A private lookup returns `403` | Check your signed-in identity, namespace and read permissions for the requested resource. |

## Test the package locally

Run `sh test-install.sh` from the repository root with Codex and Python 3 installed. The script installs into a temporary Codex profile, checks the packaged files and MCP registration, then removes the profile. It does not install into your usual profile, start `endorctl` or contact Endor Labs. Use the first package check above to test live access.

## Uninstall

```sh
codex plugin remove endor-labs@codex-endor
codex plugin marketplace remove codex-endor
```

These commands leave the separately installed `endorctl` CLI in place.
