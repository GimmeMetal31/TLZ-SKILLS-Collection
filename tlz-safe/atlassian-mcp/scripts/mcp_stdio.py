#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Fetch a Jira issue through the local mcp-atlassian server (stdio JSON-RPC).

Usage:
  python mcp_stdio.py <ISSUE-KEY> [out_file]

Spawns C:\Users\<user>\AppData\Local\OpenCode\run-mcp-atlassian.ps1 (decrypts the
tokens internally, runs uvx mcp-atlassian in READ_ONLY mode) and speaks
newline-delimited JSON-RPC over stdio. Tokens are never printed.
"""
import json, queue, subprocess, sys, threading

PS1 = r"C:\Users\<user>\AppData\Local\OpenCode\run-mcp-atlassian.ps1"


def main():
    issue_key = sys.argv[1]
    out_file = sys.argv[2] if len(sys.argv) > 2 else None
    proc = subprocess.Popen(
        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", PS1],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, encoding="utf-8", errors="replace")

    q = queue.Queue()
    threading.Thread(target=lambda: [q.put(l) for l in proc.stdout], daemon=True).start()

    def send(obj):
        proc.stdin.write(json.dumps(obj) + "\n")
        proc.stdin.flush()

    def recv(idn, timeout=180):
        while True:
            try:
                line = q.get(timeout=timeout)
            except queue.Empty:
                return None
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                continue  # non-protocol noise
            if msg.get("id") == idn:
                return msg

    send({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
        "protocolVersion": "2024-11-05", "capabilities": {},
        "clientInfo": {"name": "hermes", "version": "1.0"}}})
    if recv(1) is None:
        sys.exit("MCP init failed (server did not answer)")
    send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    send({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
          "params": {"name": "jira_get_issue", "arguments": {"issue_key": issue_key}}})
    resp = recv(3)
    if resp is None:
        sys.exit("tools/call timeout")
    if resp.get("error"):
        sys.exit("ERROR: " + json.dumps(resp["error"], ensure_ascii=False)[:800])
    text = "\n".join(c.get("text", "") for c in resp["result"].get("content", [])
                     if c.get("type") == "text")
    if out_file:
        with open(out_file, "w", encoding="utf-8") as f:
            f.write(text)
        print("SAVED:", out_file)
    print(text[:6000])
    proc.stdin.close()


if __name__ == "__main__":
    main()
