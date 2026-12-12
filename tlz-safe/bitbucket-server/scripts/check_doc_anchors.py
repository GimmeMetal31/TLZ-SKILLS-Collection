#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Сверка ссылок вида `:123` в карточке документации с фактическим файлом кода.

Зачем: после мержа релиза в task-ветку (или любой правки, сдвигающей строки)
все `:NNN`-якоря карточки съезжают сразу, а не только те, что правил ты.
Сверять по смыслу дешевле и надёжнее, чем пересчитывать вручную.

Использование:
    python scripts/check_doc_anchors.py --doc docs/Components/auth.md --src auth.py
    python scripts/check_doc_anchors.py --doc ... --src a.py --src b.py

Печатает для каждого якоря номер, превью строки и пометку OUT (за границей файла)
или «ПУСТАЯ» (пустая/пробельная строка — типичный признак съехавшего якоря).
Код возврата: 0 — всё в порядке, 1 — есть якоря за границей файла или на пустых строках.
"""
import argparse
import re
import sys

ANCHOR = re.compile(r"`:(\d+)(?:-(\d+))?`")


def load_lines(path):
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read().split("\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--doc", required=True, help="markdown-карточка с якорями :NNN")
    ap.add_argument("--src", action="append", required=True,
                    help="файл кода, к которому относятся якоря (можно несколько)")
    ap.add_argument("--show-empty", action="store_true", help="печатать и пустые строки")
    args = ap.parse_args()

    with open(args.doc, "r", encoding="utf-8", errors="replace") as fh:
        doc = fh.read()
    sources = [(p, load_lines(p)) for p in args.src]

    anchors = set()
    for m in ANCHOR.finditer(doc):
        lo = int(m.group(1))
        hi = int(m.group(2)) if m.group(2) else lo
        anchors.add((lo, hi))
    if not anchors:
        print("якорей `:NNN` не найдено")
        return 0

    bad = 0
    print(f"{'anchor':>14} | источник | строка")
    print("-" * 100)
    for lo, hi in sorted(anchors):
        label = f":{lo}" if lo == hi else f":{lo}-{hi}"
        placed = False
        for path, lines in sources:
            if hi <= len(lines) and lo >= 1:
                text = lines[lo - 1].strip()
                flag = ""
                if not text:
                    flag = "  <-- ПУСТАЯ (якорь съехал?)"
                    bad += 1
                if args.show_empty or text:
                    print(f"{label:>14} | {path} | {text[:64]}{flag}")
                placed = True
                break
        if not placed:
            print(f"{label:>14} | OUT OF RANGE ({', '.join(p for p, _ in sources)})")
            bad += 1

    print("-" * 100)
    print(f"якорей: {len(anchors)}, проблемных: {bad}")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
