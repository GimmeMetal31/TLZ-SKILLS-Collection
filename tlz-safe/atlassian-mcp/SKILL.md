---
name: atlassian-mcp
description: "Читать и писать задачи TLZ через локальный mcp-atlassian."
version: 1.2.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [jira, confluence, mcp, corp]
    related_skills: [bitbucket-server]
---

# Корпоративный Jira/Confluence (чтение)

## When to Use
Use to fetch corporate Jira issue details (TLZ task analysis) or Confluence pages when the hosted Hermes connector is not connected — by driving the local mcp-atlassian MCP server over stdio.

## Порядок доступа
1. **Локальный mcp-atlassian — основной путь (решение пользователя):** хостед-коннектор Hermes для Jira НЕ подключать и не предлагать повторно после отказа; работать через локальные скрипты ниже (read: `run-mcp-atlassian.ps1`, write: `run-mcp-atlassian-write.ps1`, REST-обход: `scripts/rest_*.ps1`). Хостед-коннектор (`connectors__jira__*`) — только по явной просьбе пользователя.
2. Локальный read-сервер (конфиг OpenCode): `C:\Users\<user>\AppData\Local\OpenCode\run-mcp-atlassian.ps1` читает токены из локального защищённого хранилища и поднимает `uvx mcp-atlassian` в READ_ONLY с инструментами `jira_search`, `jira_get_issue`, `confluence_search`, `confluence_get_page`.
2a. **WRITE-сервер**: `run-mcp-atlassian-write.ps1` (рядом с read-скриптом, то же хранилище) — `READ_ONLY_MODE=false`, `JIRA_READ_ONLY_MODE=false`, Confluence остаётся read-only; белый список ENABLED_TOOLS: чтение Jira + `jira_create_issue/jira_batch_create_issues/jira_update_issue/jira_transition_issue/jira_get_transitions/jira_assign_issue/jira_add_comment/jira_edit_comment/jira_delete_issue` + confluence read. Не путать с read-скриптом — выбирать по задаче.
3. Говорить с сервером из Python (скрипт `scripts/mcp_stdio.py` — фиксированный read `jira_get_issue`; универсальный `scripts/mcp_call.py <tool> <json_args> [out_file]` — write-сервер, любой tools/call): JSON-RPC построчно по stdio — initialize (protocolVersion `2024-11-05`) → `notifications/initialized` → `tools/call`; чтение ответов — отдельный поток + очередь, иначе readline блокируется на внепротокольном выводе.

## ⚠️ Границы записи (подтверждено пользователем 2026-11-17)
- Задачи Jira (создание/правка/переходы/комментарии) — **ТОЛЬКО в проекте TLZ**; другой проект — только по явному разрешению пользователя.
- Confluence — писать **ТОЛЬКО в проекте <company>**; другой спейс — только по явному разрешению.

## Гриллинг постановки (по запросу пользователя «запустим гриллинг»)
Цель — найти дыры в постановке ДО того, как задача уйдёт в работу. Идти по каждой задаче и проверять один и тот же набор осей: где воспроизведено и на каком символе/данных; в каком виде хранятся данные (конфиденциальные настройки) и нужна ли обратная совместимость; что именно входит в объём, а что отдельной задачей; дефолтное поведение при наличии/отсутствии настроек; где и как хранится выбор пользователя; единица переключения/идентификации (сервер+БД, а не «имя БД»); реальная структура таблицы и объём строк; поведение при недоступном источнике (молчаливый фоллбэк — плохо, нужен явный вопрос пользователю); целевая версия.
- Формат вывода: по задаче нумерованный список вопросов БЕЗ общих слов, у каждого — «мой дефолт», плюс явное деление на «нужно твоё решение» и «решаю сам, если не возразишь». Нумерация сквозная по всем задачам, чтобы пользователь ответил одним сообщением «1…12», а не диалогом на каждый пункт.
- Структуры таблиц не выдумывать: запросить у пользователя экспорт структуры (он прикладывает XML) и описывать колонки/типы по нему. Имена колонок приводить точно (регистр и длина, напр. `Prefix varchar(10)`).
- Ответы вклеивать в описание отдельными блоками: `**Принятые решения по постановке:**` (подтверждённые факты, влияющие на реализацию) и `**Границы объёма:**` (что вынесено отдельной задачей). Из требований удалять то, что вышло из объёма, а DoD переписывать под принятые решения (иначе «нет регрессии» остаётся недоказуемым). После PUT — read-back по подстрокам ключевых решений.
- Если ответ пользователя меняет объём (напр. поддержка второй СУБД), переписать требования/DoD целиком, а не дописывать «UPDATE» в конец.

## Создание задач в других проектах (SUPP и т.п.)
- Тикет в другом проекте — только по явной просьбе пользователя в сессии (граница записи выше). Рест-путь тот же POST `/rest/api/2/issue`.
- id типов НЕ переиспользуются между проектами: перед create получать `GET /rest/api/2/issue/createmeta/<PROJECT>/issuetypes` и создавать по id, не по имени (в SUPP: «Задача»=3, «ОШИБКА»=1, «Новая функция»=2, «Улучшение»=4, Epic=7, Test task=10, «Консультация»=12).
- Минимальное тело (project/summary/issuetype по id/assignee/priority) одним POST проходит без зависаний — зависания create виноваты именно версии/эпик; когда пользователь просил «минимальное наполнение», версии не указывать вовсе. Read-back — rest_get_issue_fields.ps1 с любым ключом проекта.
- Исполнитель — не GimmeMetal: username искать GET `/rest/api/2/user/search?username=<префикс имени в percent-UTF-8>` и фильтровать ответ по подстроке displayName (брать поле `name` — оно же в assignee `{"name": ...}`). НЕ опираться на `user/picker?query=<латинский username>`: он матчит по префиксу, а не подстроке, и возвращает 0 для существующего пользователя — пустой ответ picker не доказывает «нет юзера».
- Готовый create+attach скрипт для произвольного проекта: `scripts/rest_create_issues_generic.ps1` (env `JIRA_MANIFEST` — UTF-8 JSON-массив {project, summary, type_id, assignee, descfile, attach[]}, `JIRA_RESULT`/`JIRA_RESULT_DIR`): создаёт по id типа минимальным телом (priority/labels в теле) и крепит вложения curl'ом сразу после create. Версий в теле НЕТ — вне TLZ версии не обязательны (уточнить у пользователя; доставить потом rest_edit_issue.ps1). Ответ аттача — JSON-массив с id/filename, верифицировать по файлу ответа; описания read-back'ом сверять по кириллическим подстрокам + отсутствию маркеров mojibake.
- Форматирование (summary «[<контекст>] …», описание с `*Описание задачи:*`, priority Medium, assignee `GimmeMetal`) пользователь применяет и вне TLZ.

## Получение задачи (перед анализом TLZ)
- `python scripts/mcp_stdio.py <KEY> [out_file]` — полный JSON задачи (summary/description/status/assignee/priority).
- Описание приходит с wiki-разметкой (`\*\*`, `{\*\*}` и т.п.) — нормализовать перед показом пользователю.

## Поиск задач (JQL)
- `python scripts/jira_search.py "<JQL>" [out_file] [--limit N]` — печатает TOTAL и компактный список (key/summary/type/status/priority/updated/assignee/browse_url); сырой ответ сервера сохраняется в `out_file`.
- Ответ сервера — плоские camelCase-ключи верхнего уровня (`summary`, `status{name,category,color}`, `issue_type{name}`, `priority{name}`, `assignee{display_name}`, `updated` строкой), а не вложенные Jira-поля: не ждать `fields.summary` — такой парсер вернёт null по всем полям.
- Для выборок «мои открытые задачи» использовать JQL: `project = TLZ AND assignee = currentUser() AND statusCategory != Done ORDER BY updated DESC`.
- `summary ~ "X"` — ТОКЕННЫЙ матч, не подстрока: кириллическая основа без окончания («алерт» против «Алерты»/«алертов») даёт TOTAL 0 и выглядит как «таких задач нет» — ложный вывод о дублях/связанных. Для поиска по корню — `text ~ "X"`, `summary ~ "X*"` или надёжнее: выборка по `fixVersion`/`statusCategory` и фильтрация подстрокой в Python.

## Подводные камни
- Экспортированные env персистятся между вызовами терминала: перед повторным запуском rest_get_issue_fields.ps1 в новой пачке команд перезадать TLZ_REST_PATH='' (и прочие env прошлой пачки) — иначе скрипт молча повторит старый GET-путь и проигнорирует заданный TLZ_ISSUE (читаешь «поля тикета», а получаешь ответ прошлого пути). То же для conf_api.ps1: остаточный CONF_METHOD=POST превращает GET-readback страницы в 405 Method Not Allowed при полностью валидном запросе.
- `out_file` в mcp_stdio.py / jira_search.py передавать явным абсолютным путём (scratch-каталог Hermes: `C:\Users\<user>/AppData/Local/hermes/cache/scratch/...`) — `$TMPDIR` в shell терминала не задан и разворачивается в `/tmp`, которого на этой Windows-машине нет; скрипт падает на открытии файла ещё до Jira-запроса.
- Ошибка PUT «Не удалось разрешить имя узла 'jira.<corp-domain>'» — это не «Jira лежит»: резолвер локального роутера может отвечать `Non-existent domain`, пока маршрут до Jira идёт через VPN. Проверять доступность `curl.exe -s -o /dev/null -w '%{http_code}' --max-time 15 https://jira.<corp-domain>/` и после восстановления VPN повторять тот же PUT (payload уже собран, пересобирать не нужно); `nslookup` здесь не показатель.
- Перезапись файла описания: `write_file` отказывает, если файл ранее читался не полностью («partial view») — не воевать с гвардом, а создать новый файл (`*_v2.txt`) и передать его в `TLZ_DESC_FILE`; для мелких правок использовать `patch` по короткому уникальному фрагменту. `read_file` может отдавать чувствительные значения замаскированными (`***`) — не копировать такой фрагмент в `old_string`, бить патч по окружающему тексту.
- Read-сервер работает в READ_ONLY (`READ_ONLY_MODE=true`): на нём комментарии и смены статуса невозможны. Запись — через write-сервер (2a) или REST-обход; статусы задач в Jira по умолчанию не трогать без явного поручения пользователя.
- Результат `tools/call` — JSON-строка внутри `content[].text`: парсить её, не ждать dict.
- Токены не выводить наружу (stdout/логи) — использовать только внутри хелперов.
- Холодный старт uvx ~30–60 с: таймауты на чтение ответа ставить щедро (≥180 с).
- Два вызова conf_api.ps1/conf_attach.ps1 ПАРАЛЛЕЛЬНО из одного терминала могут пересечься по общим env — curl (23) «client returned ERROR on write» на записи CONF_OUT при валидном запросе. Лечение: перезапустить последовательным вызовом (запрос был корректен, конкурируют за env/вывод); один хелпер за раз в одном shell.

## References (грузить по мере нужды)

| Файл | Что внутри |
|---|---|
| `references/create-tlz-issues.md` | Полная процедура создания задач TLZ (write-сервер): поля, гриллинг, шаблоны |
| `references/confluence-page-rest.md` | Создание страницы Confluence через REST-обход |
| `references/release-page.md` | Сборка страницы релиза <company> |
