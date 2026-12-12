#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generic JSON-RPC tools/call against the local mcp-atlassian server (stdio).

Usage:
  python mcp_call.py <tool_name> <json_args> [out_file]

Defaults to the WRITE server (run-mcp-atlassian-write.ps1). Run WITHOUT the
Hermes kernel env:  env -u VIRTUAL_ENV -u PYTHONPATH python mcp_call.py ...
Always pass out_file (scratch path) and read it back via read_file - Cyrillic
to console gets codepage-mangled.

Before a write call with unfamiliar argument names, discover the schema first:
  python mcp_call.py <any-tool> '{}'  -> pydantic error lists expected kwargs,
or list tools (see SKILL.md). Do not guess field names (project vs project_key).
"""
import json, queue, subprocess, sys, threading

PS1 = r"C:\Users\<user>\AppData\Local\OpenCode\run-mcp-atlassian-write.ps1"

def main():
    tool = sys.argv[1]
    args = json.loads(sys.argv[2])
    out_file = sys.argv[3] if len(sys.argv) > 3 else None
    proc = subprocess.Popen(
        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", PS1],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, encoding="utf-8", errors="replace")
    q = queue.Queue()
    threading.Thread(target=lambda: [q.put(l) for l in proc.stdout], daemon=True).start()

    def send(obj):
        proc.stdin.write(json.dumps(obj) + "\n")
        proc.stdin.flush()

    def recv(idn, timeout=240):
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
                continue
            if msg.get("id") == idn:
                return msg

    send({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
        "protocolVersion": "2024-11-05", "capabilities": {},
        "clientInfo": {"name": "hermes", "version": "1.0"}}})
    if recv(1) is None:
        sys.exit("MCP init failed")
    send({"jsonrpc": "2.0", "method": "notifications/initialized"})
    send({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
          "params": {"name": tool, "arguments": args}})
    resp = recv(3)
    if resp is None:
        sys.exit("tools/call timeout (a hung create/update MAY still have applied -"
                 " verify by read-back, not by this timeout)")
    text = json.dumps(resp, ensure_ascii=False, indent=1)
    if out_file:
        with open(out_file, "w", encoding="utf-8") as f:
            f.write(text)
        print("SAVED:", out_file)
        print(text[:2000])
    else:
        print(text[:4000])

if __name__ == "__main__":
    main()
