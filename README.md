# Multitasker API

Task Manager на **FastAPI** + **PostgreSQL** + **Docker** с мультиарендными проектами, ролями, категориями, подзадачами, вложениями, аватарками, JWT-авторизацией и идемпотентностью запросов.

---

## Стек

| Компонент | Технология |
|-----------|------------|
| Фреймворк | FastAPI (Python 3.11+) |
| БД | PostgreSQL 16 (asyncpg) |
| ORM | SQLAlchemy 2.0 (async) |
| Миграции | Alembic |
| Авторизация | JWT (access + refresh), bcrypt |
| Кэш | in-memory TTL (cachetools) — чёрный список JWT, права доступа |
| Контейнер | Docker Compose (app + db) |
| Линтер | ruff |
| Тесты | pytest + pytest-asyncio + httpx |

---

## Быстрый старт

```bash
git clone https://github.com/degedonist/Multitasker.git
cd Multitasker
make run
```

**Swagger UI:** http://localhost:8000/docs  
**ReDoc:** http://localhost:8000/redoc

Остановка: `make clean`

---

## Команды

| Команда | Описание |
|---------|----------|
| `make run` | Собрать и запустить в Docker |
| `make lint` | Проверить код (ruff) |
| `make format` | Автоформатирование (ruff) |
| `make test` | Unit + интеграционные тесты |
| `make test-unit` | Только unit-тесты (без Docker) |
| `make test-integration` | Только интеграционные тесты (в Docker) |
| `make clean` | Остановить контейнеры, удалить volumes |

---

## API: примеры

### Регистрация и логин

```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"ivan","email":"ivan@example.com","password":"secret123","full_name":"Иван Иванов"}'

curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"ivan@example.com","password":"secret123"}'
# → {"access_token":"...","refresh_token":"...","token_type":"bearer"}
```

### Создание проекта и задачи

```bash
TOKEN="eyJ..."

# Создать проект
curl -X POST http://localhost:8000/api/v1/projects/ \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"Мой проект","description":"Описание"}'

# Список задач проекта (с фильтрацией и пагинацией)
curl "http://localhost:8000/api/v1/projects/{id}/tasks/?page=1&size=10&status=todo&sort_by=priority&sort_order=desc" \
  -H "Authorization: Bearer $TOKEN"
```

---

## Эндпоинты

### Auth — `/api/v1/auth`

| Метод | Путь | Описание |
|-------|------|----------|
| POST | `/register` | Регистрация |
| POST | `/login` | Вход (access + refresh токены) |
| POST | `/refresh` | Обновить access-токен |
| POST | `/logout` | Выход (отзыв токенов) |

### Users — `/api/v1/users`

| Метод | Путь | Описание |
|-------|------|----------|
| GET | `/me` | Профиль |
| PATCH | `/me` | Изменить имя |
| POST | `/me/avatar` | Загрузить аватар (jpg/png/webp, до 2MB) |
| DELETE | `/me/avatar` | Удалить аватар |

### Projects — `/api/v1/projects`

| Метод | Путь | Права | Описание |
|-------|------|-------|----------|
| GET | `/` | любая | Список проектов пользователя |
| POST | `/` | — | Создать проект |
| GET | `/{id}` | любая | Детали + статистика |
| PUT | `/{id}` | owner/admin | Обновить |
| DELETE | `/{id}` | owner | Удалить |
| GET | `/{id}/members` | любая | Участники |
| POST | `/{id}/members` | owner/admin | Добавить участника |
| PATCH | `/{id}/members/{uid}` | owner/admin | Сменить роль |
| DELETE | `/{id}/members/{uid}` | owner/admin | Удалить участника |

### Categories — `/api/v1/projects/{pid}/categories`

| Метод | Путь | Права |
|-------|------|-------|
| GET | `/` | любая |
| POST | `/` | owner/admin |
| PUT | `/{id}` | owner/admin |
| DELETE | `/{id}` | owner/admin |

### Tasks — `/api/v1/projects/{pid}/tasks`

| Метод | Путь | Права |
|-------|------|-------|
| GET | `/` | любая |
| POST | `/` | member+ |
| GET | `/{id}` | любая |
| PUT | `/{id}` | member+ |
| DELETE | `/{id}` | owner/admin |

**Параметры GET `/`:** `page`, `size`, `status` (todo/in_progress/done), `priority` (0-5), `category_id`, `assignee_id`, `search` (по заголовку), `sort_by` (created_at/priority/title), `sort_order` (asc/desc).

### Subtasks — `/api/v1/tasks/{tid}/subtasks`

| Метод | Путь | Права |
|-------|------|-------|
| GET | `/` | любая |
| POST | `/` | member+ |
| PATCH | `/{id}` | member+ |
| DELETE | `/{id}` | owner/admin |

### Attachments

| Метод | Путь | Права |
|-------|------|-------|
| POST | `/api/v1/tasks/{tid}/attachments` | member+ |
| DELETE | `/api/v1/attachments/{id}` | owner/admin |
| GET | `/api/v1/attachments/{id}/download` | любая |

---

## Права доступа

| Роль | Возможности |
|------|-------------|
| **owner** | Полный контроль, удаление проекта, управление участниками |
| **admin** | CRUD задач/категорий, добавление/удаление участников (кроме owner) |
| **member** | Создание и редактирование задач, загрузка вложений |
| **viewer** | Только чтение |

Права кэшируются локально (TTL 5 мин), сбрасываются при изменении роли.

---

## Авторизация

1. `POST /auth/register` — создать аккаунт
2. `POST /auth/login` — получить `access_token` (15 мин) + `refresh_token` (7 дней)
3. Заголовок `Authorization: Bearer <token>` на всех защищённых эндпоинтах
4. `POST /auth/refresh` — ротация токенов до истечения
5. `POST /auth/logout` — отзыв всех refresh-токенов + blacklist access-токена

Access-токены блокируются in-memory, refresh-токены отзываются в БД.

---

## Идемпотентность

Отправляйте заголовок `Idempotency-Key` на POST/PUT/PATCH/DELETE. Сервер кэширует ответ на 24 часа. Повторные запросы с тем же ключом возвращают закэшированный результат — безопасно для сетевых ретраев.

```bash
curl -X POST http://localhost:8000/api/v1/projects/.../tasks/ \
  -H "Authorization: Bearer $TOKEN" \
  -H "Idempotency-Key: my-unique-key-123" \
  -H "Content-Type: application/json" \
  -d '{"title":"Безопасное создание","status":"todo"}'
```

---

## Переменные окружения

| Переменная | По умолчанию | Описание |
|-----------|-------------|----------|
| `DATABASE_URL` | `postgresql+asyncpg://taskuser:taskpass@db:5432/taskdb` | Строка подключения к PostgreSQL |
| `SECRET_KEY` | `super-secret-key-change-in-production` | Ключ подписи JWT |
| `ALGORITHM` | `HS256` | Алгоритм JWT |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `15` | Время жизни access-токена |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Время жизни refresh-токена |
| `MAX_UPLOAD_SIZE_MB` | `2` | Максимальный размер файла |

---

## Структура проекта

```
multitasker/
├── app/
│   ├── main.py                  # FastAPI, middleware, статика
│   ├── config.py                # Настройки (pydantic-settings)
│   ├── database.py              # Async engine + session factory
│   ├── cache.py                 # TTL-кэши (JWT blacklist, permissions)
│   ├── middleware/
│   │   └── idempotency.py       # Idempotency-Key
│   ├── models/                  # SQLAlchemy ORM (8 таблиц)
│   ├── schemas/                 # Pydantic схемы
│   ├── routers/                 # Хендлеры (7 модулей)
│   ├── services/                # Бизнес-логика (7 модулей)
│   ├── dependencies/            # Auth + проверка прав
│   └── tests/
│       ├── test_unit/           # 19 unit-тестов (моки)
│       └── test_integration/    # 31 интеграционный тест (реальная БД)
├── alembic/                     # Миграции
├── docker-compose.yml           # app + db
├── docker-compose.test.yml      # test runner
├── Dockerfile                   # Многостадийная сборка
├── Makefile                     # Все команды
└── requirements.txt
```

---

## Тестирование

```bash
make test-unit           # 19 unit-тестов (быстро, без зависимостей)
make test-integration    # 31 интеграционный тест (поднимает Docker PostgreSQL)
make test                # Всё вместе
```

Unit-тесты используют моки (unittest.mock).  
Интеграционные тесты поднимают реальный PostgreSQL через Docker Compose, накатывают миграции Alembic, заполняют тестовыми данными и тестируют каждый эндпоинт через httpx. После прогона таблицы удаляются.
