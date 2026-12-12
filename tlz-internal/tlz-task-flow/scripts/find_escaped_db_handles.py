#!/usr/bin/env python3
"""Find DB handles used AFTER their `with get_db_connection/connect_with_fallback` block.

Why: changing pool semantics (e.g. force-closing open cursors in release()) is only safe
if no consumer keeps using a cursor/connection after the with-block ends. This static
scan proves it per base ref, without running the app. Empty output = operator is safe.

Usage (from any cwd):
    python find_escaped_db_handles.py <repo> [base-ref]
    # base-ref default: origin/release/1.5.0

Method: for each *.py in `git ls-tree` of the ref, ast.parse the file as served by
`git show <ref>:<file>`; inside each function, collect names bound in a with-block whose
context is get_db_connection/connect_with_fallback, then report Load-uses of those names
with lineno > with.end_lineno.
"""
import ast
import subprocess
import sys

CONN_CALLS = {"get_db_connection", "connect_with_fallback"}


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True).stdout


def main():
    repo = sys.argv[1] if len(sys.argv) > 1 else "."
    base = sys.argv[2] if len(sys.argv) > 2 else "origin/release/1.5.0"
    files = git(repo, "ls-tree", "-r", "--name-only", base, "--", "*.py").split()
    hits = set()
    for path in files:
        try:
            tree = ast.parse(git(repo, "show", f"{base}:{path}"))
        except SyntaxError:
            continue
        for fn in ast.walk(tree):
            if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for node in ast.walk(fn):
                if not isinstance(node, ast.With):
                    continue
                if not any(
                    isinstance(item.context_expr, ast.Call)
                    and (getattr(item.context_expr.func, "id", None)
                         or getattr(item.context_expr.func, "attr", None)) in CONN_CALLS
                    for item in node.items
                ):
                    continue
                tracked = set()
                for item in node.items:
                    if isinstance(item.optional_vars, ast.Name):
                        tracked.add(item.optional_vars.id)
                for sub in ast.walk(node):
                    if isinstance(sub, ast.Assign):
                        tracked.update(t.id for t in sub.targets if isinstance(t, ast.Name))
                    elif isinstance(sub, ast.AnnAssign) and isinstance(sub.target, ast.Name):
                        tracked.add(sub.target.id)
                for sub in ast.walk(fn):
                    if (isinstance(sub, ast.Name) and sub.id in tracked
                            and isinstance(sub.ctx, ast.Load)
                            and sub.lineno > node.end_lineno):
                        hits.add(f"{path}: with {node.lineno}-{node.end_lineno}, "
                                 f"use '{sub.id}' at {sub.lineno} in {fn.name}")
    for line in sorted(hits):
        print(line)
    print(f"TOTAL {len(hits)}")


if __name__ == "__main__":
    main()
