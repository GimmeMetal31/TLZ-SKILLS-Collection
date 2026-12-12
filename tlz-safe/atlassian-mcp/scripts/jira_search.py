#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Search Jira through the local mcp-atlassian server (jira_search with JQL).

Usage:
  python jira_search.py "<JQL>" [out_file] [--limit N]

Prints TOTAL and a compact JSON list (key, summary, type, status, priority,
updated, assignee). Raw server JSON is saved to <out_file> when given.

Spawns the same ps1 as mcp_stdio.py (decrypts the tokens internally, runs
uvx mcp-atlassian READ_ONLY). Tokens are never printed.
"""
import json, queue, subprocess, sys, threading

PS1 = r"C:\Users\<user>\AppData\Local\OpenCode\run-mcp-atlassian.ps1"
FIELDS = "summary,status,issuetype,priority,updated,assignee"


def main():
    args = sys.argv[1:]
    limit = 50
    if "--limit" in args:
        i = args.index("--limit")
        limit = int(args[i + 1])
        del args[i:i + 2]
    if not args:
        sys.exit(__doc__)
    jql = args[0]
    out_file = args[1] if len(args) > 1 else None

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
          "params": {"name": "jira_search", "arguments": {
              "jql": jql, "limit": limit, "fields": FIELDS}}})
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

    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        sys.exit("RAW (not JSON):\n" + text[:4000])

    issues = data.get("issues", data if isinstance(data, list) else [])
    rows = []
    for it in issues:
        rows.append({
            "key": it.get("key"),
            "summary": it.get("summary"),
            "type": (it.get("issue_type") or {}).get("name"),
            "status": (it.get("status") or {}).get("name"),
            "priority": (it.get("priority") or {}).get("name"),
            "updated": it.get("updated"),
            "assignee": (it.get("assignee") or {}).get("display_name"),
            "browse_url": it.get("browse_url"),
        })
    print("TOTAL:", data.get("total", len(rows)))
    print(json.dumps(rows, ensure_ascii=False, indent=1))
    proc.stdin.close()


if __name__ == "__main__":
    main()
