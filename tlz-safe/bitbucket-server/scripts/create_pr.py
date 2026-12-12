#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Create a Bitbucket Server pull request (REST API 1.0, verified working).

Usage:
  python create_pr.py --from BRANCH --to BRANCH --title "TITLE" [--desc-file FILE | --desc TEXT]
                      [--host bitbucket.<corp-domain>] [--project KEY] [--repo SLUG]

Project/repo default to the origin remote URL. Credentials are read from
local git store (path via TLZ_GIT_STORE env) and are never printed or logged.
"""
import argparse, base64, json, os, re, subprocess, sys, urllib.error, urllib.parse, urllib.request


def repo_info():
    url = subprocess.run(["git", "remote", "get-url", "origin"],
                         capture_output=True, text=True).stdout.strip()
    m = re.search(r"/scm/([^/]+)/([^/.]+?)(?:\.git)?$", url)
    return (m.group(1), m.group(2)) if m else (None, None)


def credentials(host):
    path = os.environ.get("TLZ_GIT_STORE")
    if not path:
        sys.exit("NO_CREDENTIALS: set TLZ_GIT_STORE to the local git store path")
    with open(path, encoding="utf-8") as f:
        lines = [l.strip() for l in f if l.strip()]
    entry = next((l for l in lines if host in l), None)
    if not entry:
        sys.exit("NO_CREDENTIALS: нет записи для %s в локальном git-хранилище" % host)
    m = re.match(r"https://([^:/@]+):([^@]+)@", entry)
    if not m:
        sys.exit("BAD_CREDENTIALS_FORMAT")
    return urllib.parse.unquote(m.group(1)), urllib.parse.unquote(m.group(2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="src", required=True, help="source branch")
    ap.add_argument("--to", dest="dst", required=True, help="target branch")
    ap.add_argument("--title", required=True)
    ap.add_argument("--desc")
    ap.add_argument("--desc-file")
    ap.add_argument("--host", default="bitbucket.<corp-domain>")
    ap.add_argument("--project")
    ap.add_argument("--repo")
    a = ap.parse_args()

    project, repo = repo_info()
    project = a.project or project
    repo = a.repo or repo
    if not (project and repo):
        sys.exit("Cannot infer project/repo from origin; pass --project/--repo")

    desc = a.desc or (open(a.desc_file, encoding="utf-8").read() if a.desc_file else "")
    user, pwd = credentials(a.host)
    url = f"https://{a.host}/rest/api/1.0/projects/{project}/repos/{repo}/pull-requests"
    payload = {
        "title": a.title,
        "description": desc,
        "fromRef": {"id": f"refs/heads/{a.src}",
                    "repository": {"slug": repo, "project": {"key": project}}},
        "toRef": {"id": f"refs/heads/{a.dst}",
                  "repository": {"slug": repo, "project": {"key": project}}},
    }
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    req.add_header("Authorization", "Basic " + base64.b64encode(f"{user}:{pwd}".encode()).decode())
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read())
            print("PR_CREATED, id:", data.get("id"))
            for link in data.get("links", {}).get("self", []):
                print("URL:", link.get("href"))
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, e.read()[:1500].decode("utf-8", "replace"))
        sys.exit(1)


if __name__ == "__main__":
    main()
