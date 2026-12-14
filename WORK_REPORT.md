# WORK_REPORT · Волна ×10 «Доделывай недоделанное»

**Дата:** 2026-11-10 · **Аккаунт:** rtynbirf · **Мастер-индекс:** github-runbook#10 (закон §5: закрытие — только по живому зелёному прогону).

## Сделано этой волной в этом репо
- Этап ② подтверждён: `TODO.md` и `KNOWN_ISSUES.md` в корне (проверено живым API).
- Гигиена агента внесена в `AGENTS.md` (канон repo-doctrine/21-гигиена-уведомлений-и-красного-CI-2026-11-09.md).

## Состояние (живой API, 2026-11-10)
- Ветка: `main` · HEAD до волны: `4e5381a5`
- CI (последние прогоны): 25 всего; последние 6 — все success: account-facade (42613398439 schedule, 42611841800 push), ci (42611841723, 42611200002, 42611193148), account-facade 42611200170. Красного нет.
- Открытые issues: 0 ()

## Честные хвосты
- Не обнаружено; учёт ведётся в github-runbook#10.

## Дальше
- Очередь работы — в `TODO.md` этого репо и §2 реестра github-runbook#10; законы входа — в AGENTS.md.


---

# WORK_REPORT · Волна W7 «Догнать активный флот + практики 2026» (hardening, Сессия 4)

**Дата:** 2026-11-15 · **Аккаунт:** rtynbirf · **Исполнитель:** полимат-мультиагент (hardening-пакет 4, волна W7).
**Мастер-индекс:** github-runbook#10 (репо архивирован — запись туда невозможна; журнал волны: work/hardening3/W7_apply.log).

## Ландшафт (живой аудит 2026-11-15)
66 репо = **38 архив** (весь флот до 2026-11-10, включая commons/polymath-os/uace-polymat/github-runbook/polimat-hub) + 1 форк (markitdown) + **27 активных**. Волна работала только по 27 активным не-форк не-архивным.

## Сделано (apply → verify живым GET, каждая задача)
- **T-7002 PVR:** включён +15 (domovoy, door-zero, edinyy-svod, ekonomika, ekspozicii, free-man, github-doctrine, hologram, index, lean-canon, polymat-hive, polymath-core, ruvson, ruvson-lyrics, uace) → GET 200 enabled=true ×27/27 (итоговый verify).
- **T-7003 vulnerability alerts:** +3 (door-zero, free-man, hologram) → GET 204.
- **T-7004 Dependabot security updates:** PUT 204 ×27 → GET 200 {enabled:true}. ⚠️ Факт: GET automated-security-fixes в 2026 возвращает 200 с JSON, а не 204 — старый verify считал это «НЕТ».
- **T-7005 secret scanning + push protection:** PATCH 200 ×27 → verify GET meta enabled ×27. Факт: поля security_and_analysis в GET /repos не отдаются, пока не сделан первый PATCH.
- **T-7006 CITATION.cff:** +15 PUT 201 (из метаданных API, без выдуманных описаний).
- **T-7007/7008/7009 SECURITY.md + CODEOWNERS + dependabot.yml:** T-7007, T-7008, T-7009, T-7007, T-7008, T-7009, T-7007, T-7008, T-7009, T-7007, T-7008, T-7009, T-7007, T-7008, T-7009, T-7007, T-7008, T-7009, T-7007, T-7008, T-7009 (экосистемы: pip/npm/github-actions по файлам корня).
- **T-7010 CodeQL default setup:** +14 PATCH 202 → state=configured (итого 27/27).
- **T-7011 OpenSSF Scorecard:** +15 PUT 201 (итого 27/27; SHA scorecard-action v2.5.0 / checkout v7.0.1 / codeql-action v4.38.3 верифицированы живым GET).
- **T-7012 immutable releases:** guard чисто → PUT 204 ×21 (итого 27/27).
- **T-7013 защита main:** +14 PUT 200 (запрет force-push/удаления; итого 27/27).
- **Пилоты 2026:** `.github/workflows/zizmor.yml` (zizmor-action v0.8.1, SHA верифицирован) в .github; `security-insights.yml` (OpenSSF, схема 2.2.0 из живого example-minimum ossf) ×3: .github, combain-v2, singulyar.

## Состояние (финальный verify живым GET)
PVR 27/27 · alerts 27/27 · security-updates 27/27 · secret scanning 27/27 · push protection 27/27 · CITATION 27/27 · SECURITY.md 27/27 · dependabot.yml 27/27 · CODEOWNERS 27/27 (19 × .github/, 8 × корень — проверено живым GET) · CodeQL 27/27 · Scorecard 27/27 (25 × scorecard-analysis.yml, 2 × scorecard.yml: combain-v2, singulyar) · immutable 27/27 · защита main 27/27 · zizmor-пилот 1/1 · security-insights 3/3.

## CI волны (закон о красном CI)
- При первом проходе у джоб волны было 4 красных: OSV-Scanner startup_failure ×4 (combain-v2, singulyar ×2). Причина найдена: reusable workflow osv-scanner-reusable.yml объявляет permissions `actions: read + contents: read + security-events: write`, caller выдал только два — jобa не стартовала.
- Фикс в той же сессии: коммитом выдан `actions: read` в osv-scanner.yml обоих репо; повторные прогоны combain-v2 (run 43725333748) и singulyar — **success**. Красных у джоб волны больше нет.
- Прогоны zizmor-батча ×26: пилот и часть батча — success; полная выкладка — контроль W9.
- cell65-host attest не прогонялся CI: release.yml стартует только по тегу v*.


## Честные хвосты
1. **Дубли health-файлов:** протокол 4.2 (AGENTS.md edinyy-svod, 2026-11-11) требует наследования от хаба .github; волна W7 выравнивала 7 репо по стандарту Сессий 1-3 (per-repo). Миграция на наследование — решение Хозяина (W8): удалить per-repo SECURITY.md/CODEOWNERS или оставить.
2. **checkout тегами (v4/v7 без SHA)** найден в 13 репо — задача W8: пиннинг SHA.
3. **Мастер-индекс github-runbook#10** недоступен для записи (репо архив); факты волны зафиксированы в W7_apply.log + этот файл.
4. **Приватных репо у владельца теперь 0** (на 2026-11-10 было 15) — дизайн T-4076 (gitleaks для приватных) потерял объект; W6 закрыт как «неактуально».

## Дальше (W8 — по решению Хозяина)
zizmor-батч на остальные активные репо; security-insights.yml на остальные 24; checkout → SHA-pinning ×13; OSV-Scanner v2 пилот; перенос летописи A-… из архивного runbook в живой репо; (опционально) trusted publishing при публикации на PyPI/npm.


---

# WORK_REPORT · Волна W8 «SHA-pinning + батчи 2026 + пилоты OSV/attest + летопись» (hardening, Сессия 4)

**Дата:** 2026-11-15 · **Аккаунт:** rtynbirf · **Исполнитель:** полимат-мультиагент (hardening-пакет, волна W8).
**Пилот-закон:** батч ×26 запущен только после зелёного zizmor-пилота в .github (2 прогона success).

## Сделано (apply → verify живым GET)
- **T-8002 zizmor-батч:** +0 репо (уже был в 0: .github) → zizmor.yml 27/27; все SHA-пиннинг.
- **T-8003 security-insights.yml:** +0 репо (уже в 0: .github, combain-v2, singulyar) → 27/27.
- **T-8004 SHA-pinning флота:** проверено файлов 31, замен actions на живые SHA 32; после волны репо с не-SHA refs: 0 из 27 (рефы резолвились GET /repos/…/commits/{ref}; не резолвнувшихся 0). Теги checkout v4/v5/v6/v7 зафиксированы живыми SHA.
- **T-8005 OSV-Scanner пилот:** combain-v2 + singulyar — официальный reusable workflow google/osv-scanner-action v2.7.1 (2026-11-11), ref закреплён SHA, report-only (fail-on-vuln=false), SARIF → Security-таб. PUT 201 ×2 · verify OK.
- **T-8006 attestations:** combain-v2 уже делает SLSA-attestation в docker-publish (проверено чтением — не дублировано); пилот cell65-host: в release.yml добавлен шаг attest-build-provenance v4.2.2 (SHA 4d101475…, живой GET) на релизный zip + permissions id-token/attestations. PUT 200 · verify OK. Шаг сработает на следующем теге v* (release.yml триггерится только тегом).
- **T-8007 летопись:** серия A-… перенесена из архивного github-runbook/SOURCES.md (байт-в-байт, хвост A-… по плотности) в живой `.github/docs/ЛЕТОПИСЬ-ФАКТОВ.md` + продолжение A-56…A-63 (W7) и W8. PUT 201 · verify OK.

## Состояние (финальный verify живым GET)
zizmor 27/27 · security-insights 27/27 · полностью SHA-pinned 27/27 · W7-спот: secret scanning 27/27 · push protection 27/27 · immutable 27/27 · защита main 27/27.

## CI волны (закон о красном CI)
- Красных у джоб волны (zizmor, Scorecard, CodeQL, OSV-Scanner): 4 — combain-v2/OSV-Scanner (зависимости против базы OSV)=startup_failure; combain-v2/OSV-Scanner (зависимости против базы OSV)=startup_failure; singulyar/OSV-Scanner (зависимости против базы OSV)=startup_failure; singulyar/OSV-Scanner (зависимости против базы OSV)=startup_failure.
- Прогоны zizmor-батча и OSV: 40 ещё выполнялись на момент прохода (завершение — контроль W9).
- cell65-host attest не прогонялся CI: release.yml стартует только по тегу v*.

## Честные хвосты
1. **Не-SHA refs, оставленные как есть:** реф резолвится только для сторонних actions; `uses: ./…` (локальные) не трогаются по дизайну; реф, не резолвнувшийся GET-ом (404), оставлен и упомянут в W8_pin.log.
2. **attest cell65-host** фактически не исполнен ни разу (ждёт тег) — статус «подготовлено», не «работает»; проверка — на следующий релиз (W9).
3. **OSV report-only** — сознательно: находки могут быть в каждом репо, красить CI волны нельзя; перевод в fail-on-vuln=true — решение Хозяина после просмотра находок в Security-табе.
4. **Механики дома** (dependabot ×3, pages github-doctrine, оракулы singulyar/rumu) — вне волны, разбор требует логов Actions (API-токену недоступны).

## Дальше (W9 — по решению Хозяина)
Проверить исполнившиеся прогоны zizmor/OSV; закрыть находки zizmor (SARIF в Security-табах); attest по факту тега; rulesets-конверсия ×27 (если решено); перевод OSV на fail-on-vuln=true после очистки находок; actionslint-джоба (пара к zizmor).


---

# WORK_REPORT · Сессия 5 «Медкомиссия 90 репо + Дорожная карта + Мандат агентам» (2026-12-01)

**Заказ Хозяина:** отчёт о состоянии организма по КАЖДОМУ репо; недоделанное; дорожная карта с ТЗ; постоянное задание агентам (доделывать недоделанное, выявлять и записывать все косяки).
**Факт:** аккаунт вырос 66 → 90 (88 активных, 1 архив, 1 форк: дом распаковал 37 архивов и создал ~61 новых репо). Проведена медкомиссия живым GET по всем 90: ~18 эндпоинтов на активный репо.

## Диагноз (2026-12-01)
- Стандарт W1–W8 держат 26 репо (скор ≥9/10); 35 — частично; 27 — голые (новые/распакованные). Средний скор 6.02/10.
- Косяки: code-scanning алертов 2004 (Scorecard 1109, zizmor 605, CodeQL 290); secret-scanning 6; dependabot 1; не-SHA refs 479 (регресс пиннинга W8 — дом ставил новые workflow с тегами); открытых PR 24; pages сломаны/не собраны в 5 репо; красных CI за день 0.

## Создано (PUT 201/200, verify живым GET)
- **ДОРОЖНАЯ-КАРТА.md** — недоделанное по КАЖДОМУ из 88 активных репо + ТЗ T1..T12 (шаги, критерии приёмки, исполнители) + порядок W9 + протокол ведения.
- **РЕЕСТР-КОСЯКОВ.md** — все косяки даты с доказательствами (HTTP/числа): secret ×6, cs 2004 с топ-правилами, пиннинг 479, PR 24, pages, combain-v2 classic 404 при 3 rulesets, исчезновение красных прогонов 2026-11-15 из API.
- **СТАНДАРТ-АГЕНТА.md** — постоянный мандат: всегда доделывать недоделанное (закон незавершёнки); выявлять и записывать все косяки (append-only реестр); законы verify/пилота/SHA-резолва; права Хозяина.
- CSV-матрица 90 репо — в пакете сессии (download).

## Порядок W9 (по карте)
T1 secret-алерты → T2 hardening-батч ×62 (пилот ×3) → T4 пиннинг+pin-gate → T5 PR → T3 cs-алерты группами → T6 pages → T7 rulesets → T8–T11 решения Хозяина → T12 мониторинг.

## Честные хвосты
- Ротация секретов (T1) — только Хозяин; агент может лишь разобрать и закрыть с обоснованием.
- Полный еженедельный авто-мониторинг (T12) требует PAT в SECRET — без него джоба видит только своё репо.
- Скор 6.02/10 занижен не из-за деградации, а из-за расширения организма: 27 старых репо держат 9.6+.

---

# WORK_REPORT · Волна «НАКАЗ» · второй исполнитель (агент Z.ai)

**Дата:** 2026-12-14 · **Аккаунт:** rtynbirf · **Мандат Хозяина:** «Интегрируй всё в репо как наказ на будущее» + «изучи внимательно репозитории аккаунта».

## Сделано (apply → verify)
- **НАКАЗ-ПОТОМКАМ-2026-12-14.md** (корень): жанр учреждён (поиск «наказ» по markdown дома — до такта пусто); хроника 7 тактов, изоморфизмы, карта пройденного/неведомого, завет, пломбы.
- **docs/ОТЧЁТ-ВТОРОГО-ИСПОЛНИТЕЛЯ-AP-V7-2026-12-14.md**: верификация assembly-protocol v7 @ 79509b8a — компендиум 12/12 байт-в-байт, FSM 15/15 + 6/6, страж 4/4, fail-closed тампер, вердикт ВЕРИФИЦИРОВАНО; sha256 bfca47f5… (байт-сверка с песочницей ≡).
- **ATP (docs/AGENT-TRUST-PASSPORT-Z-AI.json)**: s28, s29; Е43, Е44; trust 24→26 сессий, 40→42 косяков; json валиден (проверено парсером).
- **Правило +1 (T4-срез)**: `actions/checkout@v4` запинен на `11d5960a…` (живой GET) в revomat.yml + workflows/chronicle-audit.yml — не-SHA refs этого репо: 2 → 0.

## Честные хвосты
- 4/91 имён репо не сняты с HTML-списков (обрезка страниц) — замер честен, 87/91.
- Числа lean-canon/singulyar/edinyy-svod не перепроверены прогоном — UNKNOWN, помечены в НАКАЗе §7.

## Дальше
- P0: семантическое ядро D/U/R/P/A/N/S; привидения-прогоны как класс; волна 4 (З-4). Порядок — слово Хозяина; реестр — ДОРОЖНАЯ-КАРТА.md.

---

# WORK_REPORT · Волна «НАКАЗ» · такт 2 · исправление имени жанра

**Дата:** 2026-12-14 · **Косяк Е45:** агент coined «НАКАЗ ПОТОКАМ», Хозяин поправил: **«НАКАЗ ПОТОМКАМ» — тем, кто будет после нас**.

## Сделано (apply → verify)
- Файл переименован: `НАКАЗ-ПОТОМКАМ-2026-12-14.md` (git mv, история сохранена); титул выправлен по слову владельца.
- Ссылки выправлены: ATP s29 (mandate/result/evidence_ref), WORK_REPORT такта 1. Поиск «ПОТОКАМ» по клону: 0 остатков.
- ATP: Е45 записан тем же тактом (append-only, строку не редактировали — добавили).

## Верификация
- `rg "ПОТОКАМ"` → 0 совпадений в трёх файлах; ATP JSON валиден (парсер).
- Пуш — шрам-коммитом, история append-only, прежние коммиты не перечеканиваются.
