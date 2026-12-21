# Endor Labs for Codex

This community plugin connects Codex to the [Endor Labs MCP server](https://docs.endorlabs.com/setup-deployment/mcp/index). The bundled skill guides package checks, advisory lookups and retrieval of existing records by exact name or UUID. The server runs locally and communicates with Endor Labs cloud. The plugin exposes the server's available tools, including scan tools where supported. Review the scope before sending private project data.

## Install

1. Install the official [endorctl CLI](https://docs.endorlabs.com/) and make sure the Codex process can find it with `command -v endorctl`. Verify support with `endorctl ai-tools mcp-server --help`. This plugin uses your installed binary and never downloads one at startup.
2. From this checkout, run the following with a Codex CLI that supports plugins.

```sh
codex plugin marketplace add "$PWD"
codex plugin add endor-labs@codex-endor
codex mcp list
```

3. Set `ENDOR_NAMESPACE` in the environment that starts Codex for organization queries. For enterprise SSO or regional accounts, use the values supplied by your Endor Labs administrator for `ENDOR_MCP_SERVER_AUTH_MODE`, `ENDOR_MCP_SERVER_AUTH_TENANT` and `ENDOR_API` as applicable. Restart Codex and complete the Endor Labs browser sign-in when prompted. Keep credentials out of the repository and chat.
4. In a new session check `/mcp` for `endor-cli-tools`. Try “Use Endor Labs to check npm lodash 4.17.20 for known risks” or “Use Endor Labs to summarize project NAME in namespace NS.” Replace NAME and NS with actual values. If access fails, verify namespace permissions and that the desktop app inherited your PATH and environment.

## Verify the package

Run `sh test-install.sh` with Codex and Python 3. It installs into a temporary Codex home, checks the packaged files and registered server configuration, then removes the temporary profile. It does not start endorctl or contact your tenant.

To uninstall, run `codex plugin remove endor-labs@codex-endor` followed by `codex plugin marketplace remove codex-endor`.
