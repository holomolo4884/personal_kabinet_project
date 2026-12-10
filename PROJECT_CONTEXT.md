# Контекст проекта: Личный календарь и новости

## 1. Общее описание

Персональная страница-кабинет с плитками: привычки, календарь, развлечения, новости с адаптацией.

**Ключевые требования:**
- Профиль с датой рождения, возрастом, знаком зодиака
- Календарь привычек с привязкой к выбранному дню
- Развлечения: гороскоп, Таро, кубик (помечены как развлекательные)
- Реальные новости из RSS с объяснением выбора
- Адаптация подборки по сигналам пользователя (интересно/не интересно)
- Публичное демо с изоляцией по cookie-сессии

## 2. Стек и архитектура

### Backend
- **FastAPI** 0.166 + Pydantic v2
- **SQLAlchemy** 2.1.10 + aiosqlite
- **SQLite** (с поддержкой миграции на PostgreSQL)
- **httpx** + **feedparser** для RSS
- **snowballstemmer** для стемминга русских слов

### Frontend
- **Vue 3** + TypeScript + Composition API
- **Pinia** для state management
- **Tailwind CSS** v4
- **Vite** для сборки

### Testing & Quality
- **pytest** 9.2 + pytest-asyncio 1.5
- **respx** для мока HTTP
- **ruff** для линтинга и форматирования
- **mypy** 2.4 для типизации
- **GitHub Actions** для CI

### Deployment
- **Hugging Face Spaces** (Docker SDK)
- Cookie-сессии для изоляции посетителей
- Keep-warm workflow против холодного старта

## 3. Схема БД

### Основные таблицы

```sql
-- Сессии посетителей (изоляция в публичном демо)
sessions (id UUID PK, created_at, last_seen_at)

-- Профили
profiles (session_id FK, display_name, birth_date, timezone, news_lang, 
          selected_date, tile_layout JSON)

-- Интересы (базовый приор, меняется пользователем)
interests (id, session_id FK, tag, priority DEFAULT 1.0)

-- Привычки
habits (id, session_id FK, title, emoji, color, schedule_mask INT, 
        sort_order, archived_at)

-- Отметки привычек (привязаны к дню)
habit_logs (id, habit_id FK, day DATE, done BOOL, 
            UNIQUE(habit_id, day))

-- Источники новостей (общие для всех)
sources (id PK, name, url, lang, tags JSON, enabled, political,
         last_status, last_error, etag, last_modified)

-- Статьи (общий кэш)
articles (id, url_hash UNIQUE, url, title, summary, source_id FK,
          published_at, lang, tags JSON, matched JSON)

-- Обученные дельты (отдельно от приоров!)
weight_deltas (id, session_id FK, key_type, key, delta,
               UNIQUE(session_id, key_type, key))

-- Параметры адаптации
adapt_params (session_id PK, eta, freshness_half_life_h, 
              delta_half_life_days, source_weight, diversity_penalty,
              exploration_epsilon)

-- Журнал событий адаптации
adapt_events (id, session_id FK, signal, article_id, changes JSON,
              top_before JSON, top_after JSON)

-- Развлечения (Таро, кубик)
draws (id, session_id FK, day DATE, kind, payload JSON, seed)
```

### Ключевые решения

**Приор и дельты раздельно (ADR-0002):**
```python
effective_weight = clamp(priority + delta, 0..3)
```
- `priority` меняется только пользователем
- `delta` меняется сигналами, затухает к нулю
- Удаление интереса обнуляет приор, но сохраняет дельту
- Возврат интереса восстанавливает и приор, и дельту

**Привязка отметок к дню:**
- `habit_logs.day` — дата отметки
- При смене `selected_date` видны соответствующие отметки
- Будущее отмечать нельзя, прошлое можно

**Расписание привычек:**
- Битовая маска Пн..Вс (bit 0 = Пн)
- Серия считается только по запланированным дням
- Незапланированные дни не рвут серию

## 4. API контракты

### Основные эндпоинты

```python
# Bootstrap (получить всё состояние)
GET /api/bootstrap → {profile, interests, news, sources, meta}

# Профиль
PATCH /api/profile {display_name?, birth_date?, timezone?, selected_date?}
  → {profile}

# Интересы
PUT /api/interests {tags: string[]}
  → {interests: [{tag, label, emoji, priority, delta, effective}]}

# День (атомарно отдаёт всё зависящее от даты)
GET /api/day?date=YYYY-MM-DD
  → {date, today, is_future, habits: [...], summary}

# Привычки
POST /api/habits {title, emoji?, color?, weekdays?}
  → {id}
PUT /api/habits/{id}/log {date, done}
  → {день целиком}
DELETE /api/habits/{id}
  → {ok}

# Новости
GET /api/news
  → {articles: [{id, title, summary, url, source_id, score, reasons}], 
     interests_used}
POST /api/news/{id}/signal {signal: "interesting"|"not_interesting"}
  → {ok}

# Источники
GET /api/sources
  → {sources: [{id, name, enabled, last_status, last_error}]}

# Адаптация
GET /api/adaptation
  → {params, weights, events}
POST /api/adaptation/reset {scope: "deltas"|"learning"|"all"}
  → {ok}
```

### Cookie-сессии

```python
# При первом запросе создаётся сессия
Set-Cookie: lc_session=<uuid>; HttpOnly; SameSite=Lax

# Все пер-сессионные данные привязаны к session_id
# Общие: articles, sources (кэш новостей)
```

## 5. Доменная логика

### Адаптация (ADR-0008)

**Линейный скоринг с объяснениями:**
```python
score = (
    sum(weight[tag] * match(tag, article.tags)) +
    source_affinity[source_id] +
    freshness(published_at) +
    diversity_penalty +
    exploration_bonus
)
```

**Сигналы:**
```python
SIGNALS = {
    "interesting": {"delta": +0.15, "description": "Увеличивает вес тегов"},
    "not_interesting": {"delta": -0.25, "description": "Уменьшает вес тегов"},
    "hide": {"delta": -0.5, "description": "Сильно понижает источник"},
}
```

**Параметры (настраиваются через UI):**
```python
{
    "eta": 1.0,                    # шаг обучения
    "freshness_half_life_h": 24.0, # полупериод свежести
    "delta_half_life_days": 14.0,  # затухание дельт
    "source_weight": 0.6,          # вес источника
    "diversity_penalty": 0.35,     # штраф однообразия
    "exploration_epsilon": 0.12,   # доля исследования
}
```

### Новости (RSS)

**Три режима работы:**
- `live` — идём в сеть, кэш в БД
- `cache` — только БД (CI, тесты)
- `snapshot` — фикстуры из `fixtures/*.json` (деплой без сети)

**Парсинг:**
- feedparser для RSS/Atom
- Нормализация URL (убираем UTM-трекеры)
- Детерминированный `url_hash` через blake2b
- Обработка ошибок: один сломанный источник не роняет всю ленту

**Объяснения:**
```python
reasons = [
    "Совпадает с интересами: python, ai",
    "Свежая публикация",
    "Популярный источник"
]
```

### Привычки

**Серии:**
```python
def current_streak(mask: int, done: set[date], anchor: date) -> int:
    """Считает только по запланированным дням."""
    streak = 0
    day = anchor
    while day > limit:
        if is_scheduled(mask, day):
            if day in done:
                streak += 1
            elif not first:  # опорный день не обнуляет
                break
        day -= timedelta(days=1)
    return streak
```

**Ограничения:**
- Окно серии: 366 дней
- Окно выполнения: 30 дней
- Heatmap: 120 дней
- Полоса в строке привычки: 14 дней

## 6. Текущее состояние

### Сделано (M0-M2b)

✅ **M0: Каркас**
- FastAPI + SQLite + cookie-сессии
- Профиль с валидацией даты рождения
- Знак зодиака, возраст
- Базовые интересы

✅ **M1: Календарь и привычки**
- Привычки с расписанием (битовая маска)
- Отметки привязаны к выбранному дню
- Серии с учётом расписания
- Heatmap истории
- Streak и рекорды

✅ **M2a: Новости (инфраструктура)**
- RSS-клиент с ретраями и conditional GET
- Кэш статей в БД
- Фикстуры для snapshot-режима
- Сидирование источников

✅ **M2b: Новости (логика)**
- Линейный скоринг с объяснениями
- Сигналы пользователя (интересно/не интересно)
- Обновление весов интересов
- Интеграционные тесты с respx

### Осталось сделать

❌ **M3: Развлечения**
- Гороскоп для выбранного дня
- Установка дня
- Карта Таро (одна на день + свободный расклад)
- Бросок кубика
- Правила повторов

❌ **M4: Панель адаптации**
- Текущие веса интересов
- Журнал изменений
- Слайдеры параметров
- Кнопки сброса (3 уровня)
- Preview: "что если изменить параметр"

❌ **M5: Фронтенд (финализация)**
- NewsTile с объяснениями
- Адаптация UI
- Состояния loading/empty/error
- Drag-n-drop плиток
- Анимации

❌ **M6: Деплой и документация**
- HF Spaces
- README с инструкциями
- Скриншоты
- История AI
- ADR (Architecture Decision Records)

## 7. Структура проекта

```
personal-cabinet/
├── app/
│   ├── api/
│   │   ├── deps.py          # зависимости FastAPI
│   │   └── routes.py        # эндпоинты
│   ├── clients/
│   │   └── rss.py           # RSS-клиент
│   ├── domain/
│   │   ├── adaptation.py    # параметры адаптации
│   │   ├── dates.py         # валидация дат, возраст
│   │   ├── errors.py        # доменные ошибки
│   │   ├── habits.py        # расписание, серии
│   │   ├── news.py          # парсинг RSS, скоринг
│   │   ├── taxonomy.py      # справочник интересов
│   │   └── zodiac.py        # знак зодиака
│   ├── repositories/
│   │   ├── habits.py        # доступ к привычкам
│   │   ├── interests.py     # доступ к интересам
│   │   └── news.py          # доступ к новостям
│   ├── services/
│   │   ├── habits.py        # оркестрация привычек
│   │   ├── news.py          # оркестрация новостей
│   │   └── profile.py       # оркестрация профиля
│   ├── config.py            # настройки
│   ├── db.py                # SQLAlchemy engine
│   ├── main.py              # FastAPI app
│   ├── models.py            # SQLAlchemy модели
│   └── seed.py              # сидирование данных
├── web/
│   ├── src/
│   │   ├── api/
│   │   │   └── client.ts    # HTTP-клиент
│   │   ├── components/
│   │   │   ├── CalendarTile.vue
│   │   │   ├── HabitsTile.vue
│   │   │   ├── InterestsTile.vue
│   │   │   ├── ProfileTile.vue
│   │   │   └── NewsTile.vue  # TODO
│   │   ├── stores/
│   │   │   ├── session.ts   # профиль, интересы
│   │   │   ├── habits.ts    # привычки, день
│   │   │   └── news.ts      # новости
│   │   ├── types.ts         # TypeScript типы
│   │   ├── App.vue
│   │   └── main.ts
│   ├── package.json
│   └── vite.config.ts
├── data/
│   ├── feeds.yaml           # реестр RSS-источников
│   └── taxonomy.yaml        # справочник интересов
├── fixtures/
│   └── *.json               # снапшоты RSS для snapshot-режима
├── tests/
│   ├── unit/
│   │   ├── test_dates.py
│   │   ├── test_habits.py
│   │   ├── test_news_scoring.py
│   │   └── test_zodiac.py
│   └── integration/
│       ├── test_habits.py
│       ├── test_news_degradation.py
│       ├── test_news_fetch.py
│       └── test_sessions.py
├── docs/
│   ├── adr/                 # Architecture Decision Records
│   │   ├── 0001-rss-vs-news-api.md
│   │   ├── 0002-priority-and-deltas.md
│   │   ├── 0003-cookie-sessions.md
│   │   ├── 0004-hf-spaces.md
│   │   ├── 0005-explicit-write-order.md
│   │   ├── 0006-habit-rules.md
│   │   ├── 0007-rss-client.md
│   │   ├── 0008-linear-scoring.md
│   │   └── 0009-naive-datetime.md
│   └── ai/                  # история работы с AI
│       ├── INDEX.md
│       └── 01-*.md ... 06-*.md
├── Dockerfile
├── Makefile
├── pyproject.toml
└── README.md
```

## 8. Команды для запуска

```bash
# Установка зависимостей
make install

# Сборка фронтенда
make ui

# Запуск dev-сервера
make run

# Проверки (lint + mypy + pytest)
make check

# Снятие снапшотов RSS
make check-feeds

# Сброс БД
make reset

# Docker
docker build -t personal-cabinet .
docker run -p 8000:8000 personal-cabinet
```

## 9. Известные проблемы и решения

### Проблема 1: SQLite не хранит таймзону
**Решение:** Хелпер `_ensure_aware(dt)` добавляет UTC к naive datetime (ADR-0009)

### Проблема 2: FOREIGN KEY constraint при создании сессии
**Решение:** Явный `flush()` после добавления родителя (ADR-0005)

### Проблема 3: RSS-ленты нестабильны
**Решение:** FeedResult с явными статусами, деградация в snapshot (ADR-0007)

### Проблема 4: Windows npm в WSL
**Решение:** Установка Node в `~/.local/opt`, префикс в PATH

### Проблема 5: TypeScript ошибки типизации
**Решение:** Синхронизация типов Bootstrap/BootstrapResponse, явные аннотации

## 10. Ключевые файлы для продолжения

### Бэкенд (приоритет)
1. `app/services/news.py` — добавить `apply_signal()` для обработки сигналов
2. `app/api/routes.py` — эндпоинт `POST /api/news/{id}/signal`
3. `app/domain/entertainment.py` — гороскоп, Таро, кубик (TODO)
4. `app/services/entertainment.py` — оркестрация развлечений (TODO)

### Фронтенд (приоритет)
1. `web/src/components/NewsTile.vue` — плитки новостей с объяснениями
2. `web/src/components/AdaptationPanel.vue` — панель адаптации (TODO)
3. `web/src/components/EntertainmentTile.vue` — развлечения (TODO)
4. `web/src/stores/news.ts` — стор новостей с сигналами

### Тесты
1. `tests/integration/test_signals.py` — тесты сигналов (TODO)
2. `tests/unit/test_entertainment.py` — тесты развлечений (TODO)

## 11. Следующие шаги

1. **M3: Развлечения** — гороскоп, Таро, кубик с правилами повторов
2. **M4: Панель адаптации** — веса, журнал, слайдеры, сброс
3. **M5: Фронтенд** — NewsTile, AdaptationPanel, EntertainmentTile
4. **M6: Деплой** — HF Spaces, README, скриншоты, история AI

## 12. Контакты и ресурсы

- **Репозиторий:** (указать при создании)
- **Демо:** (указать после деплоя на HF Spaces)
- **Документация:** `docs/adr/` — архитектурные решения
- **История AI:** `docs/ai/INDEX.md` — порядок чтения

---

**Примечание:** Этот файл содержит полный контекст для продолжения разработки в другой нейросети. Все ключевые решения задокументированы в ADR, текущее состояние отражено в разделе 6, следующие шаги — в разделе 11.
