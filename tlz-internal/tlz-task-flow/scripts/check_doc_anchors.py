#!/usr/bin/env python3
"""Сверка якорей `файл:строка` документации с исходниками.

Использование:
    python check_doc_anchors.py <doc.md> <src1.py> [src2.py ...]

Для каждой ссылки `:NNN` / `:NNN-MMM` печатает найденный файл и текст строки,
затем — список ссылок, не попадающих ни в один исходник (опечатка либо ложное
срабатывание вроде порта :5432 или времени :00).
Код возврата: 0 — все ссылки разрешились, 1 — есть неразрешённые.
"""
import re
import sys


def load(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read().split("\n")


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    doc_path, srcs = sys.argv[1], sys.argv[2:]
    with open(doc_path, encoding="utf-8") as fh:
        doc = fh.read()
    files = [(p, load(p)) for p in srcs]
    refs = sorted({(int(a), int(b) if b else int(a))
                   for a, b in re.findall(r":(\d+)(?:-(\d+))?", doc)})
    missing = []
    for lo, hi in refs:
        owner = next(((p, lines) for p, lines in files
                      if 0 < lo <= hi <= len(lines)), None)
        if owner is None:
            missing.append((lo, hi))
            continue
        path, lines = owner
        span = f":{lo}-{hi}" if hi != lo else f":{lo}"
        print(f"{span:>14}  {path}:{lo}  {lines[lo - 1].strip()[:100]}")
    if missing:
        print("\nНЕ НАЙДЕНО ни в одном исходнике "
              "(проверить глазами: порт/время — ложные срабатывания):")
        for lo, hi in missing:
            print(f"  :{lo}" + (f"-{hi}" if hi != lo else ""))
    print(f"\nвсего ссылок: {len(refs)}, вне диапазона: {len(missing)}")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
