# -*- coding: utf-8 -*-
"""Read-back верификация страницы Confluence после PUT.

Использование:
  python verify_page.py <conf_api_output.json> [--min-version N] [--expect-sub "подстрока" ...]
      [--forbid-sub "подстрока" ...] [--expect-image имя.png ...] [--show-h2]

Вход — JSON, сохранённый conf_api.ps1 (GET content/<id>?expand=body.storage,version).
Выход: exit 0 если все проверки прошли, 1 — нет. Печатает отчёт по каждому пункту.
"""
import argparse
import io
import json
import re
import sys

MOJIBAKE_MARKERS = ("Ð", "Ã", "вЂ", "\u00c2")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("page_json")
    ap.add_argument("--min-version", type=int, default=None)
    ap.add_argument("--expect-sub", action="append", default=[])
    ap.add_argument("--forbid-sub", action="append", default=[])
    ap.add_argument("--expect-image", action="append", default=[])
    ap.add_argument("--show-h2", action="store_true")
    args = ap.parse_args()

    # Токен в JSON может быть врапнут {"STATUS":200,...} или сразу телом страницы — берём max-dict
    raw = io.open(args.page_json, encoding="utf-8-sig").read()
    d = None
    try:
        d = json.loads(raw)
    except json.JSONDecodeError:
        # conf_api.ps1 пишет сырой ответ; ищем JSON-объект страницы внутри
        m = re.search(r"\{.*\}", raw, re.S)
        if m:
            d = json.loads(m.group(0))
    if d is None:
        print("FAIL: не удалось разобрать JSON ответа")
        return 1

    ok = True
    body = d.get("body", {}).get("storage", {}).get("value", "")
    ver = (d.get("version") or {}).get("number")

    if args.min_version is not None:
        good = ver is not None and ver >= args.min_version
        print(("OK  " if good else "FAIL") + f" version={ver} (ожидается >= {args.min_version})")
        ok &= good

    for s in args.expect_sub:
        good = s in body
        print(("OK  " if good else "FAIL") + f" подстрока на месте: {s!r}")
        ok &= good

    for s in args.forbid_sub:
        good = s not in body
        print(("OK  " if good else "FAIL") + f" отсутствует: {s!r}")
        ok &= good

    marks = {m: body.count(m) for m in MOJIBAKE_MARKERS if body.count(m)}
    good = not marks
    print(("OK  " if good else "FAIL") + f" маркеры порчи кодировки: {marks or 'нет'}")
    ok &= good

    refs = re.findall(r'ri:filename="([^"]+)"', body)
    for img in args.expect_image:
        good = img in refs
        print(("OK  " if good else "FAIL") + f" изображение вставлено: {img}")
        ok &= good

    if args.show_h2:
        print("h2:", re.findall(r"<h2>([^<]+)</h2>", body))
        print("h3:", re.findall(r"<h3>([^<]+)</h3>", body))

    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
