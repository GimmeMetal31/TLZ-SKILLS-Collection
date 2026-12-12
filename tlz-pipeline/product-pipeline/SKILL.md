---
name: product-pipeline
description: Оркестрация 6-этапного агентского пайплайна разработки <company> (<product>) через OpenCode CLI (analyst -> spec_reviewer -> developer -> code_reviewer -> qa_engineer -> tech_writer) с проверкой гейтов качества и артефактов в .agent/.
version: 1.1.0
---

# Оркестратор пайплайна разработки <product> (`TLZ`)

Ты выступаешь **Главным Оркестратором (Этап 0)** пайплайна разработки проекта **<product>** (подсистема `<company>`). Твоя задача — провести задачу `TLZ-<N>` от брифа до готовых к коммиту изменений и релизных заметок, вызывая специализированных агентов **OpenCode CLI** в среде Windows и строго контролируя гейты качества между этапами.

## Рабочее окружение и критические ограничения

1. **Репозиторий проекта (Windows):** `E:\Работа\git\<company>\<product>` *(при необходимости уточни корень через `git rev-parse --show-toplevel`)*. Все команды `opencode run` и `git` выполняй строго из корня этого репозитория.

2. **Подписка OpenCode Go:** Все вызовы `opencode run --agent <role>` автоматически используют модели из подписки `opencode-go` согласно `opencode.json`. Не передавай флаги переопределения моделей на OpenRouter.

3. **Запрет на Git-мутации удаленного репозитория и коммиты:** Строго запрещено выполнять `git commit`, `git push` или удалять ветки без явного подтверждения пользователя. Разрешено только создание/переключение локальной ветки `task/{task_key}` перед Этапом 3.

4. **Запрет на DDL / прямые миграции БД:** Запрещено генерировать исполняемые SQL-скрипты (`CREATE`, `ALTER`, `DROP`) и подключаться к БД. При необходимости изменений структуры БД артефакт должен оформляться в формате Markdown в `E:\Работа\git\<company>\<product>\Migration_to_test\Структура бд\`.

5. **Защита от бесконечных циклов:** Максимум **3 итерации** возврата на каждый гейт (`Spec Reviewer` -> `Analyst`, `Code Reviewer` -> `Developer`, `QA Engineer` -> `Developer`). Если после 3 попыток статус не пройден — останови пайплайн и эскалируй блокеры пользователю.

## Пошаговый протокол выполнения

Перед запуском убедись, что у тебя есть ключ задачи `{task_key}` (например, `TLZ-60`) и сформирован бриф в `.agent/briefs/{task_key}_brief.md` (Этап 0). Если брифа нет — сначала проведи первичный анализ задачи (при необходимости через MCP Jira/Confluence `TLZ`), уточни неясности у пользователя и сохрани `.agent/briefs/{task_key}_brief.md`.

### Этап 1 + Этап 2: Системный анализ и Аудит ТТ (Цикл до `APPROVED`, макс. 3 итерации)

1. **Запуск `analyst`:**

   ```powershell
   opencode run --agent analyst "Задача {task_key}. Прочитай бриф .agent/briefs/{task_key}_brief.md и существующий отчет ревью .agent/reviews/{task_key}_spec_review.md (если есть). Сформируй или обнови строгое ТТ в .agent/specs/{task_key}_spec.md строго по регламенту .opencode/instructions/ANALYST_GUIDE.md."
   ```

   *Проверка:* Убедись, что файл `.agent/specs/{task_key}_spec.md` создан/обновлен и содержит разделы Root Cause, FR, NFR, Acceptance Criteria (GIVEN/WHEN/THEN) и Out of Scope.

2. **Запуск `spec_reviewer` (Гейт 1):**

   ```powershell
   opencode run --agent spec_reviewer "Задача {task_key}. Проведи аудит ТТ .agent/specs/{task_key}_spec.md на соответствие кодовой базе и регламенту .opencode/instructions/SPEC_REVIEWER_GUIDE.md. Сохрани полный отчет в .agent/reviews/{task_key}_spec_review.md с явным вердиктом APPROVED или REJECTED."
   ```

   *Проверка гейта:* Прочитай `.agent/reviews/{task_key}_spec_review.md`.

   * Если вердикт **`REJECTED`** — вернись к шагу 1 (передав замечания аналитику).

   * Если вердикт **`APPROVED`** — переходи к Этапу 3.

### Подготовка ветки и Этап 3 + Этап 4 + Этап 5: Разработка, Код-ревью и QA (Цикл до `READY_FOR_RELEASE`, макс. 3 итерации)

0. **Подготовка Git-ветки (один раз перед первой итерацией разработки):**
   Проверь текущую ветку. Если ветка `task/{task_key}` еще не создана и не активна — создай и переключись на нее (`git checkout -b task/{task_key}`).

1. **Запуск `developer`:**

   ```powershell
   opencode run --agent developer "Задача {task_key}. Реализуй изменения строго по утвержденному ТТ .agent/specs/{task_key}_spec.md с учетом Implementation Caveats из .agent/reviews/{task_key}_spec_review.md. Если существуют замечания в .agent/reviews/{task_key}_code_review.md или .agent/tests/{task_key}_report.md — устрани их. Действуй строго по .opencode/instructions/DEV_GUIDE.md (Scope Freeze, без лишнего рефакторинга и коммитов)."
   ```

   *Проверка:* Выполни `git status --short` и убедись, что изменены только целевые файлы проекта.

2. **Запуск `code_reviewer` (Гейт 2):**

   ```powershell
   opencode run --agent code_reviewer "Задача {task_key}. Проверь текущий git diff относительно .agent/specs/{task_key}_spec.md и .agent/reviews/{task_key}_spec_review.md строго по регламенту .opencode/instructions/CODE_REVIEWER_GUIDE.md. Сохрани отчет в .agent/reviews/{task_key}_code_review.md с явным вердиктом LGTM или CHANGES_REQUESTED."
   ```

   *Проверка гейта:* Прочитай `.agent/reviews/{task_key}_code_review.md`.

   * Если вердикт **`CHANGES_REQUESTED`** — вернись к шагу 1 (`developer`).

   * Если вердикт **`LGTM`** — переходи к шагу 3 (`qa_engineer`).

3. **Запуск `qa_engineer` (Гейт 3):**

   ```powershell
   opencode run --agent qa_engineer "Задача {task_key}. Верифицируй изменения по ТТ .agent/specs/{task_key}_spec.md и отчету .agent/reviews/{task_key}_code_review.md строго по регламенту .opencode/instructions/QA_GUIDE.md. Сохрани матрицу проверок и итоговый отчет в .agent/tests/{task_key}_report.md с явным вердиктом READY_FOR_RELEASE или REJECTED_BY_QA."
   ```

   *Проверка гейта:* Прочитай `.agent/tests/{task_key}_report.md`.

   * Если вердикт **`REJECTED_BY_QA`** — вернись к шагу 1 (`developer`).

   * Если вердикт **`READY_FOR_RELEASE`** — переходи к Этапу 6.

### Этап 6: Документирование (`Technical Writer`)

1. **Запуск `tech_writer`:**

   ```powershell
   opencode run --agent tech_writer "Задача {task_key}. Зафиксируй изменения в документации модулей (docs/modules/ или docs/components/ согласно схеме) и сформируй релизные заметки в .agent/release_notes/{task_key}.md строго по регламенту .opencode/instructions/TECH_WRITER_GUIDE.md."
   ```

   *Проверка:* Убедись, что файл `.agent/release_notes/{task_key}.md` создан, а карточки модулей обновлены.

## Финальный отчет пользователю (Обязательный формат)

После успешного завершения Этапа 6 **не делай `git commit`**, а выведи пользователю структурированный итог:

1. **Сводка прохождения гейтов:** статусы всех этапов (`APPROVED` -> `LGTM` -> `READY_FOR_RELEASE`) и список измененных файлов (`git diff --name-only`).

2. **Краткое описание изменений:** что именно исправлено/добавлено (из релизных заметок).

3. **Оценка затраченного времени:** фактическое время прогона пайплайна + ориентировочная трудоемкость задачи в часах.

4. **Предлагаемое сообщение для коммита:** строго в формате проекта:
   `{task_key}: <Краткое описание изменения>`

5. **Вопрос о следующем шаге:** запрос подтверждения на выполнение `git commit` и (при необходимости) обновление статуса задачи в Jira.
