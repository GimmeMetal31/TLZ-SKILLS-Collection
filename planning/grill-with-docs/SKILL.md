---
name: grill-with-docs
description: A relentless interview to sharpen a plan or design, which also creates docs (ADR's and glossary) as we go.
disable-model-invocation: true
---

Call the Skill tool twice, for "grilling" and "domain-modeling".

## Project integration (<product>)

During the session, apply the <product> pipeline conventions:

- GLOSSARY.md и редкие ADR по правилам из `domain-modeling` ведутся в корне репозитория `E:\Работа\git\<company>\<product>` (или в `GLOSSARY-MAP.md`-разметке, если появится).

### Финальный артефакт (Бриф)

В финале сессии, после подтверждения пользователем достигнутого понимания, ОБЯЗАН сформировать и сохранить бриф в `.agent/briefs/{task_key}_brief.md` по регламенту `.opencode/instructions/ANALYST_GUIDE.md`:

- Суть задачи и контекст
- Скоуп и целевое субприложение (apps/<target_app>/, static/js/, затронутые фасады)
- Функциональные требования (Acceptance Criteria)
- Контракты и интерфейсы (Pydantic-модели, форматы JSON, селекторы Vanilla JS)
- Граничные случаи и non-goals

После подтверждения брифа пользователем дальнейшая работа ведётся по навыку `product-pipeline` (Этапы 1–6 оркестратора).
