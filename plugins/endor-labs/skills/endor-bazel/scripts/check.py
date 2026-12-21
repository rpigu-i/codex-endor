"""Read a reviewed free.py inventory from stdin and check package triples via Endor MCP."""
import json
import queue
import subprocess
import sys
import threading
import time

from free import coordinate


def rpc_client(proc):
    messages = queue.Queue()

    def read():
        for line in proc.stdout:
            messages.put(line)
        messages.put(None)

    threading.Thread(target=read, daemon=True).start()

    def call(method, params, number=None):
        payload = dict(jsonrpc="2.0", method=method, params=params)
        if number is not None:
            payload["id"] = number
        print(json.dumps(payload), file=proc.stdin, flush=True)
        deadline = time.monotonic() + 120
        while number is not None:
            line = messages.get(timeout=max(0, deadline - time.monotonic()))
            if line is None:
                raise RuntimeError("Endor MCP exited before responding")
            reply = json.loads(line)
            if reply.get("id") == number:
                if "error" in reply:
                    raise RuntimeError(reply["error"].get("message", "MCP request failed"))
                return reply["result"]

    return call


def lookup(call, row, number):
    args = {k: row[k] for k in ("ecosystem", "dependency_name", "version")}
    if not coordinate(*args.values()):
        raise ValueError("Expected an exact package version")
    response = call("tools/call", {"name": "check_dependency_for_risks", "arguments": args}, number)
    if response.get("isError"):
        raise ValueError("Endor Labs rejected the lookup")
    result = response.get("structuredContent")
    if result is None:
        result = json.loads(response["content"][0]["text"])
    if (result.get("error") or result.get("is_valid_version") is not True
            or result.get("version_checked") != args["version"]):
        raise ValueError("Lookup failed or version mismatch")
    out = {}
    for kind in ("vulnerability", "malware"):
        ids = result.get(kind + "_ids") or []
        if not isinstance(ids, list) or result.get(kind + "_count") != len(ids):
            raise ValueError("Incomplete " + kind + " data")
        out[kind + "_ids"] = ids
    out["version_recommendations"] = result.get("version_recommendations")
    return out


def main():
    report = json.load(sys.stdin)
    if not report["packages"]:
        sys.exit("No resolved packages to check")
    proc = subprocess.Popen(["endorctl", "ai-tools", "mcp-server"], text=True,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    failed = False
    try:
        call = rpc_client(proc)
        call("initialize", dict(protocolVersion="2025-03-26", capabilities={},
                                clientInfo=dict(name="endor-bazel", version="0.3.0")), 1)
        call("notifications/initialized", {})
        stopped = None
        for i, row in enumerate(report["packages"], 2):
            row.pop("risk", None)
            row.pop("lookup_error", None)
            if stopped:
                row["lookup_error"] = "Skipped after MCP connection failure"
                continue
            try:
                row["risk"] = lookup(call, row, i)
            except (queue.Empty, BrokenPipeError) as exc:
                stopped = "MCP timeout" if isinstance(exc, queue.Empty) else "MCP disconnected"
                row["lookup_error"] = stopped
                failed = True
            except (ValueError, KeyError, TypeError, IndexError, RuntimeError) as exc:
                row["lookup_error"] = str(exc)
                failed = True
    finally:
        proc.stdin.close()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
    print(json.dumps(report, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except queue.Empty:
        sys.exit("Endor MCP timed out. Coverage is incomplete.")
