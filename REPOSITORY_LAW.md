# ЗАКОН ЗАВЕРШЁННОГО РЕЗУЛЬТАТА
**ID: PRODUCT-COMPLETION-LAW · область действия: все репозитории и проекты аккаунта @rtynbirf, включая СИНГУЛЯР.**

## Норма
Работа считается выполненной не тогда, когда написан план, создан PR, добавлен коммит, собрана красивая витрина или получен зелёный тест. Она выполнена только тогда, когда поставленная задача доведена до работающего, проверенного и, если входит в полномочия исполнителя, опубликованного результата, а доказательства доступны для независимой проверки.

**Исполнитель обязан сам обнаруживать замечания.** Нельзя перекладывать на заказчика, пользователя или случайного посетителя обязанности технического директора, архитектора, тестировщика, аудитора, редактора и приёмщика. Отсутствие замечаний от пользователя не является доказательством качества.

## Обязательный цикл
1. Понять результат и ограничения по живому состоянию системы.
2. Спроектировать целое: архитектура, UX, навигация, состояния, интеграции, доступность, безопасность, производительность, адаптивность, совместимость и эксплуатация — по области задачи.
3. Реализовать работающую функциональность; не подменять её макетом, декларацией, заглушкой или документацией.
4. Самостоятельно провести review diff, негативные и граничные сценарии, тесты, статический анализ, проверки зависимостей, доступности, безопасности и реального runtime. Проверить соседние модули и потребителей. Найденные дефекты исправить.
5. Повторить проверки на актуальном HEAD. Не выдавать старый прогон за доказательство нового коммита. Сверить артефакт, commit SHA, workflow, deployed SHA и фактическое поведение.
6. Если публикация входит в полномочия и безопасна — выполнить её штатным защищённым путём и проверить опубликованный результат. Не останавливаться на PR, если цель — production. Не обходить branch protection, review, секреты и approvals.
7. Закрыть петлю: обновить документацию, реестры, мониторинг и инструкции эксплуатации, если затронуты; оставить точный отчёт и остаточные ограничения.

## Запреты
- Не просить заказчика находить дефекты, перечислять замечания или выполнять приёмку вместо исполнителя.
- Не объявлять «готово», «проверено», «работает» или «опубликовано» без соответствующего свидетельства.
- Не скрывать красные проверки, пропуски, нестабильные тесты и известные дефекты.
- Не маскировать дефект косметикой (например, скрыть overflow вместо устранения его источника).
- Не считать PR, merge, build или зелёный unit-test эквивалентом работающего продукта.
- Не обходить защитные механизмы. Если нужно действие владельца или недоступное полномочие — точно назвать BLOCKER, не имитировать выполнение.

## Доказательство завершения
Для каждого существенного результата указать репозиторий, ветку, commit SHA, изменённые артефакты, тесты и ID прогонов, runtime/integration result, production URL и deployed SHA (если опубликовано), остаточные риски.

**Definition of Done:** исходная задача решена; самостоятельный аудит проведён; найденные дефекты исправлены; проверки актуального SHA успешны; опубликованная версия сверена, когда публикация разрешена и требуется; отчёт подтверждён артефактами. Иначе статус — **НЕ ЗАВЕРШЕНО**.

## Приоритет
Обязателен для всех агентов и исполнителей аккаунта @rtynbirf. Локальные инструкции могут усиливать закон, но не ослаблять его. При конфликте с защитой платформы работа остаётся BLOCKED до законного разрешения.

## Распространение и фактическое применение
Этот файл в `.github` является каноническим текстом, но само его наличие **не доказывает**, что правило технически доставлено во все репозитории или автоматически исполняется всеми агентами.

GitHub распространяет default community health files (например, `CONTRIBUTING.md`) на репозитории организации/аккаунта, у которых нет собственной версии соответствующего файла. Это **не механизм наследования `AGENTS.md`**. Поэтому:
- `CONTRIBUTING.md` может донести правило как community guidance там, где нет локального файла;
- обязательные инструкции агента требуют отдельного `AGENTS.md` в каждом целевом репозитории либо другого реально подключённого механизма;
- охват считается подтверждённым только по проверенному списку репозиториев и SHA локальных инструкций;
- пока такой аудит и rollout не выполнены, статус глобального технического внедрения — **НЕ ПОДТВЕРЖДЁН**.

Нельзя описывать публикацию канонического файла как автоматическое внедрение во все репозитории. Для каждого репозитория фиксировать: локальный путь инструкции, commit SHA, наличие ссылки на канон, статус CI/проверки и исключения.

## Статус внедрения · аудит 2026-12-15

**ПОДТВЕРЖДЁН (1 архивное исключение).** Аудит охвата выполнен 2026-12-15 по всем 91 репозиторию владельца (GitHub API: дерево HEAD + содержимое каждого `AGENTS.md`, blob SHA зафиксированы):

- 91/91 репозиториев имеют локальный `AGENTS.md` в корне; 91/91 — README, LICENSE, description и topics.
- 90/91 содержат ссылку на канон (`rtynbirf/.github`) и на настоящий закон; в 8 репозиториях недостающая ссылка добавлена патч-коммитами 2026-12-15 (SHA в реестре).
- Исключение: `universal-agent` — архивный (read-only); патч отклонён платформой (403). Охват станет 91/91 после решения владельца.
- Полный реестр (репозиторий · путь · blob SHA · канон · закон · CI · исключения) и метод перепроверки: [АУДИТ-ОХВАТА-AGENTS-2026-12-15.md](АУДИТ-ОХВАТА-AGENTS-2026-12-15.md).

**Коррекция 2026-12-15 (вечер, та же дата аудита):** владелец решил распаковать `universal-agent` (дубль опровергнут: `agent-card.json` в `polymath-multiagent/universal` фиксирует «слияние universal-agent» с 0.6.0; архивное тело — уникальный носитель происхождения ЦУА). Исполнено: PATCH archived=false → 200; канон-блок в AGENTS.md (`8072e2bd`, blob `234dc7c6a4d9`); Actions включены; флотовые фиксы (`ec0df6a`: ruff + пересборка манифеста T17 — прежний красный 30.11, не видимый из архива, устранён); CI 4/4 SUCCESS; запись возвращена в index/projects.json (`61af7e6`). Итоговый охват: **91/91, исключений нет**. Статус выше (90/91 + 1 архив) — исторический срез первой половины дня, сохраняется append-only.

Следующий обязательный цикл аудита — при существенном изменении состава репозиториев или канона; охват подтверждается только свежим прогоном метода, а не этой записью.



## Account-wide agent execution algorithm · 2026-12-15

The shared operational algorithm is defined in [AGENT_EXECUTION_PROTOCOL.md](AGENT_EXECUTION_PROTOCOL.md). It is mandatory guidance for all repositories in this account and is additive to this law: this law governs completion and production readiness; the protocol governs task framing, evidence-driven execution, multi-agent coordination, SSOT/provenance, safe change control, REAP, and reproducible handoff. Repository-specific AGENTS.md files must retain their domain rules and reference the canonical account law/protocol. Do not overwrite local doctrine or claim rollout solely because this file exists; verify the live repository inventory, local references, and commit SHAs using the fleet adoption audit.


## Принцип участия: «наши = свои + пока не задействованные»

«Чужой» не означает врага или угрозу. В рамках общей системы «наши» включают уже участвующих и пока не задействованных. Принадлежность, состояние участия, роль/полномочия и проверка доверия — четыре разные оси. Незадействованный участник не считается враждебным по умолчанию; ему нужен понятный путь приглашения, наблюдения, запроса доступа или вклада. Ограничения применяются к конкретным действиям и ресурсам на основании полномочий и доказательств, а не к предполагаемой лояльности человека или агента. См. обязательное уточнение в [AGENT_EXECUTION_PROTOCOL.md](AGENT_EXECUTION_PROTOCOL.md).

## Account-wide agent execution protocol · 2026-12-15

The canonical operational core is [AGENT_EXECUTION_PROTOCOL.md](AGENT_EXECUTION_PROTOCOL.md). Every agent working in any account repository MUST read it after the local AGENTS.md and before T1–T3 work. This requirement applies transitively to every repository whose root AGENTS.md already links to this mandatory law. The core is additive to this law and to each repository's local doctrine. It introduces task-scaled contracts (T0–T3), evidence labels for material claims, a five-attempt reassessment threshold, proportional STATE.md handoffs, and an evidence-led protocol evolution cycle.

The universal core deliberately excludes repository-specific architecture. Each root `AGENTS.md` remains the local project profile and must explicitly direct agents to read the canonical core. A link is adoption evidence only when the target resolves and the local instruction tells the agent when/how to use it.

Effectiveness is not presumed: evaluate exact versions against identical tasks, including a no-instructions control where safe. Three runs per condition are a pilot only. Keep hidden acceptance tests outside the agent-visible workspace and execute evaluation in a separate trusted context.

---

## HUMAN KEY — DIRECT USE, ZERO DISCLOSURE (account agent rule · 2026-12-24)

Дополняет этот закон для всех агентов аккаунта. Канон: [docs/principles/HUMAN_KEY_DIRECT_USE_ZERO_DISCLOSURE.md](docs/principles/HUMAN_KEY_DIRECT_USE_ZERO_DISCLOSURE.md), полный текст [GENESIS_HUMAN_TOKEN_AGENT_WORK_LAW_v1.0.md](docs/principles/GENESIS_HUMAN_TOKEN_AGENT_WORK_LAW_v1.0.md).

Человек передал ключ с поручением — агент использует ключ напрямую для цели, выполняет работу, проверяет результат. **ТАБУ** на публикацию/цитирование ключа, пересылку, логи/артефакты, fingerprint, нравоучения и повторное подтверждение ясного мандата. Неразглашение не расширяет полномочия.

Это правило обязательно наряду с запретом обхода секретов и branch protection; при конфликте с защитой платформы — BLOCKED с фактической причиной.

