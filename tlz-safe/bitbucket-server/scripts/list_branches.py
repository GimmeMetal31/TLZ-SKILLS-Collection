#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""List Bitbucket Server branches matching a filter, with ahead/behind counts.

Usage:
  python list_branches.py [filterText] [project/slug]

Defaults: filterText='' (all branches), project/slug='<project>/<slug>'.
Access comes from the local git store (path via TLZ_GIT_STORE env) and
are never printed or logged.
"""
import base64, json, os, pathlib, sys, urllib.parse, urllib.request

flt = sys.argv[1] if len(sys.argv) > 1 else ""
proj, slug = (sys.argv[2] if len(sys.argv) > 2 else "<project>/<slug>").split("/", 1)

p = None
for line in pathlib.Path(os.environ["TLZ_GIT_STORE"]).read_text().splitlines():
    cand = urllib.parse.urlparse(line.strip())
    if cand.username and "bitbucket" in (cand.hostname or ""):
        p = cand
        break
if p is None:
    raise SystemExit("no bitbucket credentials in the local git store")

user, token = urllib.parse.unquote(p.username), urllib.parse.unquote(p.password)
host = f"{p.scheme}://{p.hostname}" + (f":{p.port}" if p.port else "")
url = (f"{host}/rest/api/1.0/projects/{proj}/repos/{slug}/branches"
       f"?filterText={urllib.parse.quote(flt)}&details=true&limit=100")
req = urllib.request.Request(url)
req.add_header("Authorization", "Basic " + base64.b64encode(f"{user}:{token}".encode()).decode())
with urllib.request.urlopen(req, timeout=60) as r:
    data = json.loads(r.read())
for v in data.get("values", []):
    ab = (v.get("metadata") or {}).get("com.atlassian.bitbucket:server:ahead-behind", {})
    print(f"{v['displayId']} | {v['id']} | ahead: {ab.get('ahead')} behind: {ab.get('behind')}")
print("isLastPage:", data.get("isLastPage"))
