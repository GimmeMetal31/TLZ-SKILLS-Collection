# TLZ SKILLS Collection

Рабочая коллекция из **21** навыков, задействованных в агентском конвейере разработки <company>/TLZ (OpenCode CLI, 6-этапный пайплайн `analyst → spec_reviewer → developer → code_reviewer → qa_engineer → tech_writer`). Штатные/бандлованные навыки, которые сами скачиваются вместе с приложениями, сюда **не входят** — только реально используемые агентами.

Авторские навыки разделены по уровню чувствительности: **публично безопасные** (общая методология, чувствительные значения заменены плейсхолдерами) и **внутренние** (описывают инфраструктуру, стенд и внутренние процессы проекта — публикуются для полноты картины конвейера, но их содержимое не предназначено для использования вне <company>). Крупные авторские навыки ужаты до компактного `SKILL.md`-индекса: детали вынесены в `references/`, которые агент грузит по мере нужды — контекст моделей поменьше не переполняется.

## Структура

```text
planning/
├── grill-with-docs/
├── grilling/
├── domain-modeling/
├── ask-questions-if-underspecified/
code-review/
├── find-bugs/
├── code-review/
├── audit-context-building/
frontend/
├── impeccable/
testing/
├── webapp-testing/
├── browse-local-sentry/
tooling/
├── agents-md/
├── skill-creator/
├── mcp-builder/
tlz-pipeline/
├── product-user-doc-page/
├── product-pipeline/
tlz-safe/
├── atlassian-mcp/
├── bitbucket-server/
├── obsidian-conf-sync/
tlz-internal/
├── tlz-task-flow/
├── product-incident-triage/
├── stand-ui-screens/
```

## Планирование и брифы (`planning`)

| Навык | Описание | Версия | Первоисточник |
|---|---|---|---|
| [`grill-with-docs`](planning/grill-with-docs/SKILL.md) | Беспощадное интервью для оттачивания плана/дизайна: по ходу фиксирует решения в ADR и глоссарий репозитория | — | [mattpocock/skills](https://github.com/mattpocock/skills) |
| [`grilling`](planning/grilling/SKILL.md) | Стресс-тест плана, решения или идеи сериями уточняющих вопросов («режим гриля») | — | [mattpocock/skills](https://github.com/mattpocock/skills) |
| [`domain-modeling`](planning/domain-modeling/SKILL.md) | Построение и уточнение доменной модели проекта: терминология, GLOSSARY.md, ADR | — | [mattpocock/skills](https://github.com/mattpocock/skills) |
| [`ask-questions-if-underspecified`](planning/ask-questions-if-underspecified/SKILL.md) | Минимальный набор уточняющих вопросов, когда запрос неоднозначен — до начала реализации | — | [trailofbits/skills](https://github.com/trailofbits/skills) |

## Код-ревью и поиск багов (`code-review`)

| Навык | Описание | Версия | Первоисточник |
|---|---|---|---|
| [`find-bugs`](code-review/find-bugs/SKILL.md) | Поиск багов, уязвимостей и проблем качества в изменениях текущей ветки | — | [getsentry/skills](https://github.com/getsentry/skills) |
| [`code-review`](code-review/code-review/SKILL.md) | Код-ревью по инженерным практикам Sentry: безопасность, производительность, тесты, дизайн | — | [getsentry/skills](https://github.com/getsentry/skills) |
| [`audit-context-building`](code-review/audit-context-building/SKILL.md) | Понимание кодовой базы перед аудитом безопасности: что функции предполагают, гарантируют и от чего зависят | — | [trailofbits/skills](https://github.com/trailofbits/skills) |

## Фронтенд и дизайн (`frontend`)

| Навык | Описание | Версия | Первоисточник |
|---|---|---|---|
| [`impeccable`](frontend/impeccable/SKILL.md) | Дизайн, ревизия и полировка фронтенд-интерфейсов: иерархия, типографика, цвет, движение, a11y, краевые случаи | 4.13.0 | [pbakaus/impeccable](https://github.com/pbakaus/impeccable) |

## Тестирование веб-приложений (`testing`)

| Навык | Описание | Версия | Первоисточник |
|---|---|---|---|
| [`webapp-testing`](testing/webapp-testing/SKILL.md) | Тестирование локальных веб-приложений через Playwright: проверка фронтенда, отладка UI, скриншоты, логи браузера | — | [anthropics/skills](https://github.com/anthropics/skills) |
| [`browse-local-sentry`](testing/browse-local-sentry/SKILL.md) | Подключение браузера агента к локальному dev-серверу Sentry для проверки UI | — | [getsentry/skills](https://github.com/getsentry/skills) |

## Инструменты агента (`tooling`)

| Навык | Описание | Версия | Первоисточник |
|---|---|---|---|
| [`agents-md`](tooling/agents-md/SKILL.md) | Создание и поддержка лаконичных AGENTS.md/CLAUDE.md — инструкций для кодинг-агентов репозитория | — | [getsentry/skills](https://github.com/getsentry/skills) |
| [`skill-creator`](tooling/skill-creator/SKILL.md) | Создание, правка и бенчмаркинг навыков: новые скиллы, оптимизация триггеров, eval-прогоны | — | [anthropics/skills](https://github.com/anthropics/skills) |
| [`mcp-builder`](tooling/mcp-builder/SKILL.md) | Гайд по созданию качественных MCP-серверов: FastMCP (Python) или MCP SDK (Node/TypeScript) | — | [anthropics/skills](https://github.com/anthropics/skills) |

## TLZ — навыки агентов пайплайна (авторские, публично безопасные) (`tlz-pipeline`)

| Навык | Описание | Версия | Первоисточник |
|---|---|---|---|
| [`product-user-doc-page`](tlz-pipeline/product-user-doc-page/SKILL.md) | Ведение страниц пользовательской документации модулей <company> в Confluence (спейс TLZ/<company>) — создание новой страницы модуля «<company>.<app> - …», обновление существующей, вставка скринов UI с подписями, пользовательский язык без технической части. Использовать при любой задаче «документация модуля на конфе», «создай/дополни страницу <модуля>», «добавь скрины в доку», «опиши кнопки/логику работы», даже если слово Confluence не произнесено. | 1.1.0 | авторский навык ([GimmeMetal](https://github.com/GimmeMetal31)) — публикуется впервые |
| [`product-pipeline`](tlz-pipeline/product-pipeline/SKILL.md) | Оркестрация 6-этапного агентского пайплайна разработки <company> (<product>) через OpenCode CLI (analyst -> spec_reviewer -> developer -> code_reviewer -> qa_engineer -> tech_writer) с проверкой гейтов качества и артефактов в .agent/. | 1.1.0 | авторский навык ([GimmeMetal](https://github.com/GimmeMetal31)) — публикуется впервые |

## TLZ — навыки оркестратора: методология (авторские, публично безопасные) (`tlz-safe`)

| Навык | Описание | Версия | Первоисточник |
|---|---|---|---|
| [`atlassian-mcp`](tlz-safe/atlassian-mcp/SKILL.md) | Работа с Jira/Confluence через локальный mcp-atlassian: задачи TLZ, комментарии, линки, релизные страницы | 1.2.0 | авторский навык ([GimmeMetal](https://github.com/GimmeMetal31)) — публикуется впервые |
| [`bitbucket-server`](tlz-safe/bitbucket-server/SKILL.md) | Создание PR на Bitbucket Server через REST API: ветки, mergeability, параметры PR | 1.1.0 | авторский навык ([GimmeMetal](https://github.com/GimmeMetal31)) — публикуется впервые |
| [`obsidian-conf-sync`](tlz-safe/obsidian-conf-sync/SKILL.md) | Синхронизация базы знаний Obsidian → Confluence: публикация заметок, картинки, мост репозитория | 1.1.0 | авторский навык ([GimmeMetal](https://github.com/GimmeMetal31)) — публикуется впервые |

## TLZ — внутренние процессы (авторские, ⚠ для использования вне <company> не предназначены) (`tlz-internal`)

| Навык | Описание | Версия | Первоисточник |
|---|---|---|---|
| [`tlz-task-flow`](tlz-internal/tlz-task-flow/SKILL.md) | Проведение TLZ-задачи от брифа до PR: ветка, пайплайн OpenCode, релизный аудит, гейты и подводные камни конвейера | 1.2.0 | авторский навык ([GimmeMetal](https://github.com/GimmeMetal31)) — публикуется впервые |
| [`product-incident-triage`](tlz-internal/product-incident-triage/SKILL.md) | Анализ инцидента <product>: диагноз + постановка проблемы. | 1.1.0 | авторский навык ([GimmeMetal](https://github.com/GimmeMetal31)) — публикуется впервые |
| [`stand-ui-screens`](tlz-internal/stand-ui-screens/SKILL.md) | Скрины UI субприложений <product> на локальном стенде. | 1.1.0 | авторский навык ([GimmeMetal](https://github.com/GimmeMetal31)) — публикуется впервые |

> ⚠️ **Внутренние.** Описывают стенд, инфраструктуру и процессы релизов <company>. Секреты вычищены до плейсхолдеров, но сами знания (схемы окружения, механика стенда, детали инцидентов) предназначены только для контекста <company>/TLZ — не переносить в другие проекты.

## Как использовать

Скопируйте нужную папку навыка в каталог навыков вашего агента (Hermes Agent — `~/.hermes/skills/<навык>/`, OpenCode/Claude-compatible — `.hermes/skills/` проекта или эквивалент). Навыки групп `tlz-pipeline`/`tlz-safe`/`tlz-internal` обслуживают оркестрацию конвейера (Jira/Confluence, Bitbucket PR, релизные процессы).

> Санитизация: в авторских навыках чувствительные значения заменены плейсхолдерами; механизмы доступа и хранения учётных данных обобщены до невоспроизводимого уровня, детальные модели аутентификации и хранилища токенов не публикуются (скрипты читают хранилище из переменных окружения `TLZ_TOKEN_STORE` / `TLZ_GIT_STORE`); логи прогонов пайплайна, eval-workspace'ы и навык расшифровки секретов в коллекцию не включены.
