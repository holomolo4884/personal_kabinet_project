# 03. M0: каркас, домен, сессии, тесты

Дата: 2026-12-10.

## Сообщение разработчика (дословно)

> пишем код

## Ответ AI (сокращённо)

Выдан майлстоун M0 целиком. Оговорка в начале ответа: код в этом окружении не
выполняется, тесты и линтеры должен прогнать разработчик.

### Что выдано

**Конфигурация:** `pyproject.toml` (deps, ruff, mypy, pytest), `.env.example`,
`.gitignore`, `Makefile`.

**Домен (без I/O):**

- `domain/dates.py` — валидация даты рождения (пусто, формат, будущее, раньше
  1900, возраст > 120), возраст, ближайший ДР. Политика 29.02: в невисокосный
  год день рождения наступает 1 марта.
- `domain/zodiac.py` — западный тропический зодиак, границы включительны.
- `domain/taxonomy.py` + `data/taxonomy.yaml` — 12 тем, ключи-стеммы.
- `domain/adaptation.py` — дефолты параметров, диапазоны слайдеров, клиппинг.
- `domain/tiles.py` — раскладка плиток по умолчанию.
- `domain/errors.py` — ошибки с кодами для точных сообщений у полей.

**Данные:** `config.py`, `models.py` (13 таблиц), `db.py` (async engine,
PRAGMA foreign_keys/WAL на каждом коннекте), `repositories/profiles.py`.

**API:** `api/deps.py`, `api/routes.py` (health, bootstrap, profile, interests,
layout, session/reset), `main.py` (lifespan, обработчик DomainError → 422,
раздача SPA с заглушкой если фронт не собран).

**Тесты:** юниты на даты/зодиак (27 параметризованных границ), адаптацию,
интеграционные на сессии и изоляцию посетителей.

**Фронтенд:** Vite + Vue 3 + TS + Pinia + Tailwind v4, четыре плитки,
стор сессии, API-клиент с типизированными ошибками.

**Инфраструктура:** multi-stage Dockerfile (node → python, uid 1000 для HF),
CI (lint + mypy + pytest офлайн, отдельная job на сборку фронта),
keep-warm workflow, стартовый README с frontmatter для HF Spaces.

**ADR 0001–0004.**

### Что AI отметил как ожидаемые шероховатости

- нужен импорт `Response` в `app/main.py`;
- доступ к `app.state.db` в тесте помечен как приватный API;
- версия Tailwind v4 в `package.json` может потребовать уточнения.
