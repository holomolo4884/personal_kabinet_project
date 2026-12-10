# 04. Отладка M0

Дата: 2026-12-10. Все прогоны выполнял разработчик, AI работал по фактическим
выводам терминала. Логи очищены от имени пользователя и абсолютных путей.

## Окружение оказалось новее ожидаемого

Разработчик поднял venv на **Python 3.14**, и резолвер поставил версии заметно
свежее заявленных минимумов: FastAPI 0.166 / Starlette 1.10, SQLAlchemy 2.1.10,
pytest 9.2 / pytest-asyncio 1.5, httpx 0.29, mypy 2.4.1, ruff 0.17.6.
Часть проблем ниже — прямое следствие этого дрейфа.

## Проблема 1. `npm ci` без lockfile

Вывод: `The npm ci command can only install with an existing package-lock.json`.

Причина: выдан `package.json` без лока, а `npm ci` требует лок.

Фикс: в `Makefile` и `Dockerfile` —
`if [ -f package-lock.json ]; then npm ci; else npm install; fi`.
После первой сборки лок коммитится.

## Проблема 2. Windows npm внутри WSL

Вывод `which -a node npm` показал только два пути вида `/mnt/c/.../npm`,
а `node -v` не выполнился вообще: `which` вернул 1, и `&&` оборвал цепочку.
То есть `node` в PATH отсутствовал, а npm подтягивался из Windows через interop.

Дополнительно: `curl https://fnm.vercel.app/install` — таймаут 135 с,
домен недоступен из сети разработчика.

Диагностика доступности показала: nodejs.org 307, deb.nodesource.com 200,
registry.npmjs.org 200, github.com 200, pypi.org 200. Блокирован только
`vercel.app`.

Фикс: официальный tarball Node **v22.14.0** в `~/.local/opt`, префикс в PATH
через `.bashrc`, без sudo. Проверено: `v22.14.0`, npm `10.9.2`, Linux-пути первыми.

Отмечено, что отключать `appendWindowsPath` не обязательно и это ломает
удобные вещи вроде `clip.exe`; префикса в PATH достаточно.

## Проблема 3. Дубликаты функций после применения патча

Вывод: `F811 Redefinition of unused bootstrap from line 76` и то же для `reset`.

Причина: формулировка «заменить блок» была неоднозначной — разработчик дописал
новые версии, старые остались. Ответственность за формулировку признана за AI.

Фикс: выдан `app/api/routes.py` целиком. Заодно убраны мутация `request.cookies`
и прямой вызов одного роута из другого — выделен `_bootstrap_payload`.

## Проблема 4. `make fmt` не доходил до форматтера

Цель была `ruff check --fix && ruff format`. `ruff check --fix` возвращает 1
на неавтофиксимом E501, поэтому `ruff format` не запускался — а именно он и
перенёс бы длинные строки.

Фикс: порядок перевёрнут — `ruff format && ruff check --fix`.

## Проблема 5. E501 и I001

Две строки по 101 символу (`list_interests`, сигнатура `resolve_session`)
переписаны вручную, сортировка импортов сделана `ruff --fix`.
HTML-заглушка в `main.py` разбита на короткие строки — форматтер не трогает
содержимое литералов.

## Проблема 6. mypy: файл виден под двумя именами модулей

Вывод: `Source file found twice under different module names: "profile" and
"app.services.profile"`.

Причина: не выданы `__init__.py`. Python 3.14 работает через namespace-пакеты
(PEP 420), поэтому рантайм не страдал, а mypy без явных пакетов считал
`app/services/` корнем.

Фикс: `touch __init__.py` в `app` и всех подпакетах, а также в `tests` —
заодно страховка от `import file mismatch` при одноимённых тестах в разных
каталогах.

## Проблема 7. mypy: TypedDict из `Any`

Вывод: `Missing keys ("key", "label", "emoji", "keywords") for TypedDict "Topic"`.

Причина: `Topic(**item)`, где `item` из `yaml.safe_load` — `Any`, гарантий нет.

Фикс: не `cast`, а **валидация YAML при загрузке** — явные ключи конструктора,
проверка типов и непустоты, нормализация стемм, проверка дубликатов тем.
Ошибка конфигурации поднимается как `TaxonomyError(RuntimeError)`, а не
`DomainError`, чтобы не уехать в 422 как ошибка пользователя.
Добавлен `tests/unit/test_taxonomy.py` (6 тестов).

## Проблема 8. Реальный баг: slots-датакласс без `__dict__`

Найден AI при пересмотре кода до прогонов: `ZodiacSign` объявлен
`@dataclass(frozen=True, slots=True)`, а в `profile_view` использовался
`sign.__dict__` — у slots-датакласса его нет, был бы `AttributeError` при первом
же сохранении даты рождения.

Фикс: `dataclasses.asdict()`. Плюс явные аннотации `age/zodiac/until`,
иначе mypy выводит `None` и ругается на присваивание `int`.

## Проблема 9. FOREIGN KEY constraint failed — баг продакшн-уровня

Вывод: 9 интеграционных тестов падают на
`INSERT INTO adapt_params ... FOREIGN KEY constraint failed`.

Причина: в `create_session` родитель и дети добавлялись одним пакетом с расчётом
на то, что unit of work сам разложит вставку по зависимостям таблиц. Между
мапперами нет `relationship()`, и на связке SQLAlchemy 2.1 / Python 3.14 порядок
оказался другим — `adapt_params` уходил раньше `sessions`.

Отмечено особо: это не тестовый артефакт, ровно так же упал бы первый заход
живого пользователя на `/api/bootstrap`.

Фикс:

- вставка — явный `await db.flush()` после добавления родителя, затем дети;
- удаление — наоборот, один `DELETE` по родителю, остальное убирает
  `ON DELETE CASCADE` (работает потому, что `PRAGMA foreign_keys=ON`
  выставляется на каждом коннекте). Вместо шести удалений в нужном порядке.

Зафиксировано в ADR-0005. Ошибки `CancelledError` в teardown — следствие битой
транзакции, отдельной проблемы не было.

## Проблема 10. `LifespanManager.app` — не FastAPI-инстанс

Вывод: `AttributeError: 'function' object has no attribute 'state'`,
в трейсбеке `app = <function state_middleware.<locals>.app_with_state>`.

Причина: `asgi-lifespan` оборачивает приложение функцией для проброса
lifespan-state; в фикстуре отдавался `manager.app`.

Фикс: отдавать сам инстанс — `async with LifespanManager(application): yield
application`. Менеджер нужен только для startup/shutdown.

## Упреждающие правки (до падений)

Сделаны при сверке с фактическими версиями окружения:

- `pytest-asyncio` 1.x — добавлен `asyncio_default_fixture_loop_scope`;
- отказ от приватных `app.router.lifespan_context` и `client._transport.app`
  в пользу `asgi-lifespan` и общей фикстуры приложения;
- cookie начала ставиться и в `get_sid` — иначе `PATCH /api/profile` без
  предварительного bootstrap создавал сессию-сироту;
- `vue-tsc -b` → `vue-tsc --noEmit` (плоский tsconfig не composite);
- `TileShell`: инлайн `grid-column` ломал мобильную сетку, динамические
  `col-span-${n}` Tailwind не видит — заменено статическим словарём классов;
- `ProfileTile`: `undefined !== null` истинно, блок рисовался пустым.

## Итог этапа

`ruff` и `mypy` зелёные. `pytest`: **64 passed, 1 failed** → фикс выдан,
финальный прогон на стороне разработчика, результат ещё не подтверждён.
`make ui` и браузерные сценарии на момент сохранения не выполнялись.
