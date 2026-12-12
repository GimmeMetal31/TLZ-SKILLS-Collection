#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Deterministic OpenCode pipeline driver for ONE TLZ task in its own git worktree.

Why: a batch of briefs must run in parallel without a chat-driven gate per stage.
Each task gets its own worktree + branch + stand port; this script walks the six
stages, enforces the gates by parsing the artifact verdicts, and caps rework.

Usage:
  python orchestrate_pipeline.py <KEY> <branch> <worktree> <port> <full|readonly>

  mode=full      analyst -> spec_reviewer -> developer -> code_reviewer -> qa_engineer -> tech_writer
  mode=readonly  analyst -> spec_reviewer only (for a task that must wait until
                 other branches land in release)

Env:
  PIPELINE_LOG_DIR    directory for <KEY>.log (default ./logs next to this script)
  SKIP_SPEC_GATE=1    spec review already APPROVED (e.g. driver stopped on a false
                      verdict or the gate was closed by hand): verify the verdict
                      and resume straight at developer instead of re-running analyst.
  TASK_NOTE           extra QA instructions appended to the qa_engineer prompt
                      (UI page + scenarios, datasets to name exactly, seed re-runs).

Verdict parsing rule: the verdict is read from the report's HEADING (first line
starting with '#'), falling back to the whole text only when the heading carries
neither marker. A full-text search false-negatives on reports that mention the
rejected verdict of an earlier iteration ("iteration 1 was REJECTED") while the
final verdict is APPROVED.

Launch it with terminal(background=true, notify=true) - one process per task.
Progress lands in <worktree>/.agent/pipeline_status.json and <logdir>/<KEY>.log.
"""
import json
import os
import re
import subprocess
import sys
import traceback
from datetime import datetime

OC = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "ai.opencode.desktop", "resources", "opencode-cli.exe")

KEY, BRANCH, WT, PORT, MODE = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5]
WT = WT.replace("/", "\\")
LOGDIR = os.environ.get("PIPELINE_LOG_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs"))
os.makedirs(LOGDIR, exist_ok=True)
LOGPATH = os.path.join(LOGDIR, f"{KEY}.log")
STATUS = os.path.join(WT, ".agent", "pipeline_status.json")

GUIDES = {
    "analyst": "ANALYST_GUIDE.md",
    "spec_reviewer": "SPEC_REVIEWER_GUIDE.md",
    "developer": "DEV_GUIDE.md",
    "code_reviewer": "CODE_REVIEWER_GUIDE.md",
    "qa_engineer": "QA_GUIDE.md",
    "tech_writer": "TECH_WRITER_GUIDE.md",
}
SPEC = f".agent/specs/{KEY}_spec.md"
SREV = f".agent/reviews/{KEY}_spec_review.md"
CREV = f".agent/reviews/{KEY}_code_review.md"
QREP = f".agent/tests/{KEY}_report.md"

# Per-task QA extra instructions, e.g. "UI: <page-route>...; seed re-run x2".
TASK_NOTES = {}


def log(msg):
    line = f"[{datetime.now().strftime('%H:%M:%S')}] {msg}"
    with open(LOGPATH, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    print(line, flush=True)


def status(stage, verdict="", extra=None):
    data = {}
    if os.path.exists(STATUS):
        try:
            data = json.load(open(STATUS, encoding="utf-8"))
        except Exception:
            data = {}
    data.setdefault("history", []).append({"ts": datetime.now().isoformat(timespec="seconds"), "stage": stage, "verdict": verdict})
    data.update({"key": KEY, "stage": stage, "verdict": verdict})
    if extra:
        data.update(extra)
    json.dump(data, open(STATUS, "w", encoding="utf-8"), ensure_ascii=False, indent=2)


def git(*args):
    return subprocess.run(["git"] + list(args), cwd=WT, capture_output=True, text=True, encoding="utf-8", errors="replace")


def run_stage(agent, prompt, timeout):
    guide = GUIDES[agent]
    header = (
        f"Работай в git worktree {WT}. Текущая ветка `{BRANCH}` УЖЕ создана и активна — НЕ создавай новых ветвей, НЕ переключайся, "
        f"НЕ коммить и НЕ пушь. Задача: {KEY}. Бриф: .agent/briefs/{KEY}_brief.md. "
        f"Сначала прочитай регламент .opencode/instructions/{guide} и действуй строго по нему. "
        f"Параллельно в других каталогах идут другие задачи — правь только файлы этого worktree; "
        f"файлы .opencode/opencode.json и .agent/opencode.json не трогай.\n\n"
    )
    log(f"START {agent} (timeout {timeout}s)")
    status(agent, "running")
    with open(LOGPATH, "a", encoding="utf-8") as lf:
        env = os.environ.copy()
        env["PWD"] = WT
        p = subprocess.Popen([OC, "run", "--agent", agent, header + prompt], cwd=WT, env=env,
                             stdout=lf, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        try:
            rc = p.wait(timeout)
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
            rc = -9
    log(f"END {agent} rc={rc}")
    return rc


def artifact(path, min_size=400):
    p = os.path.join(WT, path.replace("/", os.sep))
    return os.path.exists(p) and os.path.getsize(p) >= min_size


def read(path):
    p = os.path.join(WT, path.replace("/", os.sep))
    return open(p, encoding="utf-8", errors="replace").read() if os.path.exists(p) else ""


def verdict_rejected(path, ok, bad):
    """Verdict from the report HEADING; whole text only as a fallback.

    A full-text search misfires on reports that narrate the previous iteration
    ("iteration 1 was REJECTED") while the final verdict is APPROVED.
    """
    txt = read(path)
    head = ""
    for line in txt.splitlines():
        if line.startswith("#"):
            head = line.upper()
            break
    scope = head if (ok in head or bad in head) else txt.upper()
    return bool(re.search(bad, scope)) or (ok not in scope)


def spec_rejected():
    return verdict_rejected(SREV, "APPROVED", "REJECTED")


def code_rejected():
    return verdict_rejected(CREV, "LGTM", "CHANGES_REQUESTED")


def qa_rejected():
    return verdict_rejected(QREP, "READY_FOR_RELEASE", "REJECTED_BY_QA")


def main():
    log(f"=== PIPELINE {KEY} start, mode={MODE}, branch={BRANCH}, port={PORT} ===")
    br = git("branch", "--show-current").stdout.strip()
    if br != BRANCH:
        log(f"ABORT: branch mismatch: {br!r} != {BRANCH!r}")
        status("abort", "branch_mismatch")
        return 2

    skip_spec_gate = os.environ.get("SKIP_SPEC_GATE") == "1"
    if skip_spec_gate:
        if spec_rejected():
            log("ABORT: SKIP_SPEC_GATE=1 but spec review is not APPROVED")
            status("spec_reviewer", "REJECTED_FINAL")
            return 4
        log("SKIP_SPEC_GATE=1: spec review APPROVED, resuming from developer")
        status("spec_reviewer", "APPROVED")

    for attempt in range(1, 3) if not skip_spec_gate else range(0):
        prompt = (
            f"Сформируй техническое задание в {SPEC} строго по брифу .agent/briefs/{KEY}_brief.md. "
            f"Все факты, пути импортов, имена функций и номера строк сверяй по фактическому коду ЭТОГО worktree. "
            f"Все машинно-проверяемые числа (grep-счётчики, число строк, номера строк) пересчитай по коду. Не коммить. "
            f"Жёсткий лимит объёма ТТ — НЕ БОЛЕЕ 30 000 символов (правило заказчика): если материал брифа не влезает — "
            f"не раздувай ТЗ, а запиши в конце ТТ раздел «Требуется разбиение» с перечнем тем для отдельных подзадач; "
            f"ссылайся на разделы сводного ТЗ по заголовкам, а не копируй их."
        )
        if attempt > 1:
            prompt += (f"\n\nПовторная итерация: ревьюер отклонил предыдущее ТТ (.agent/reviews/{KEY}_spec_review.md). "
                       f"Устрани все блокеры из раздела критических замечаний, перепроверив факты по коду; скоуп брифа не расширяй.")
        run_stage("analyst", prompt, 2700)
        if not artifact(SPEC, 1000):
            status("analyst", "spec_missing")
            return 3
        run_stage("spec_reviewer", f"Проведи аудит ТТ {SPEC} и сохрани отчёт в {SREV} с вердиктом APPROVED или REJECTED.", 1800)
        if not artifact(SREV):
            status("spec_reviewer", "review_missing")
            return 3
        if not spec_rejected():
            status("spec_reviewer", "APPROVED")
            break
        status("spec_reviewer", "REJECTED")
    if not skip_spec_gate:
        log("ABORT: spec still rejected after 2 iterations")
        status("spec_reviewer", "REJECTED_FINAL")
        return 4

    if MODE == "readonly":
        status("done", "READONLY_DONE")
        return 0

    for attempt in range(1, 3):
        dev_prompt = (
            f"Реализуй ТТ {SPEC} с учётом предостережений из {SREV}. Ветка `{BRANCH}` уже создана и активна — не создавай ветвей, не коммить, не пушь. "
            f"Правки — строго в файлы из раздела «Связанные файлы» ТТ. После правок прогони целевые тесты задачи "
            f"(pytest: ./.venv/Scripts/python.exe -m pytest <нужные файлы> -q; node: node <файл> < /dev/null) и исправь падения. "
            f"Не оставляй в дереве посторонних файлов. Выведи отчёт: изменённые файлы и статус FR-1..FR-N."
        )
        if attempt > 1:
            dev_prompt += (f"\n\nПовторная итерация: код-ревьюер вернул CHANGES_REQUESTED (.agent/reviews/{KEY}_code_review.md). "
                           f"Устрани все blockers, не расширяя скоуп. Правки .opencode/opencode.json и .agent/opencode.json — служебные, вне скоупа.")
        run_stage("developer", dev_prompt, 3600)
        st = git("status", "--short").stdout.strip()
        status("developer", "done", {"changed_files": st.splitlines() if st else []})
        if not st:
            log("ABORT: developer made no changes")
            status("developer", "no_changes")
            return 5
        run_stage("code_reviewer", (
            f"Проведи код-ревью незакоммиченного diff (git status + git diff) против ТТ {SPEC} и предостережений {SREV}. "
            f"Сохрани отчёт в {CREV} с вердиктом LGTM или CHANGES_REQUESTED. Правки .opencode/opencode.json и .agent/opencode.json — "
            f"служебные, вне скоупа задачи, не считать нарушением Scope Freeze."), 1800)
        if not artifact(CREV):
            status("code_reviewer", "review_missing")
            return 5
        if not code_rejected():
            status("code_reviewer", "LGTM")
            break
        status("code_reviewer", "CHANGES_REQUESTED")
    else:
        log("ABORT: code review not passed after 2 iterations")
        status("code_reviewer", "CHANGES_REQUESTED_FINAL")
        return 6

    for attempt in range(1, 3):
        qa_prompt = (
            f"Верифицируй реализацию по ТТ {SPEC} и отчёту код-ревью {CREV}. Сохрани отчёт в {QREP} с вердиктом READY_FOR_RELEASE или REJECTED_BY_QA. "
            f"Локальный стенд: СУБД уже поднята и схема/сиды накатаны — НЕ запускай `bash scripts/stand.sh up`. "
            f"Подними приложение из ЭТОГО worktree в фоне: `STAND_PORT={PORT} bash scripts/stand.sh serve`, дождись "
            f"`STAND_PORT={PORT} bash scripts/stand.sh status` = 200 (healthz; ready может отдавать 503 первые секунды). Вход: учётные данные из seed-скриптов стенда. "
            f"Обязательны раздел «UI-верификация» и по каждому новому/изменённому визуальному элементу строка «Тёмная тема: <элемент>» с computed rgb. "
            f"Пробы пиши только в scratch, не оставляй правок в рабочем дереве. БД общая и рядом работают другие QA на других портах — "
            f"не трогай чужие процессы (свой uvicorn останови по PID), не дропай чужие датасеты (свои перечисляй точными именами). "
            f"После прогона убедись, что `git status --short` содержит только правки задачи и артефакты .agent/. "
            f"{TASK_NOTES.get(KEY, os.environ.get('TASK_NOTE', ''))}"
        )
        run_stage("qa_engineer", qa_prompt, 3600)
        if not artifact(QREP):
            status("qa_engineer", "report_missing")
            return 7
        if not qa_rejected():
            status("qa_engineer", "READY_FOR_RELEASE")
            break
        status("qa_engineer", "REJECTED_BY_QA")
        if attempt == 1:
            run_stage("developer", (
                f"QA отклонил реализацию ({QREP}). Исправь дефекты, на которые указал QA, строго в рамках ТТ {SPEC}; "
                f"перепрогони целевые тесты. Не коммить."), 2400)
            run_stage("code_reviewer", f"Повторное код-ревью diff после фикса по QA-отчёту {QREP}. Обнови {CREV}.", 1200)
    else:
        log("ABORT: QA still rejected")
        status("qa_engineer", "REJECTED_FINAL")
        return 8

    run_stage("tech_writer", (
        f"Зафиксируй изменения задачи {KEY} в базе знаний: карточки docs/Components/* по изменённым файлам и релиз-ноты "
        f".agent/release_notes/{KEY}.md по регламенту и схеме. Используй ТТ {SPEC}, код-ревью {CREV} и QA-отчёт {QREP}. "
        f"Не коммить. Артефакты других задач не трогай."), 1800)
    arts = {p: artifact(p) for p in [SPEC, SREV, CREV, QREP, f".agent/release_notes/{KEY}.md"]}
    st = git("status", "--short").stdout.strip()
    status("done", "COMPLETE", {"artifacts": arts, "changed_files": st.splitlines() if st else []})
    log(f"=== PIPELINE {KEY} COMPLETE ===")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        log("FATAL: " + traceback.format_exc())
        status("fatal", str(e))
        sys.exit(99)
