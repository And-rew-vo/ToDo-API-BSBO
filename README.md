# ToDo лист API

Учебный API для управления задачами по матрице Эйзенхауэра.
Версия 2.0.0: все операции с задачами и статистика используют облачную PostgreSQL (Supabase) через асинхронный SQLAlchemy.

## Запуск

Python 3.10+; FastAPI, Pydantic, Uvicorn, SQLAlchemy, asyncpg.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

В корне проекта создайте `.env`:

```dotenv
DATABASE_URL="postgresql+asyncpg://postgres.PROJECT_REF:PASSWORD@POOLER_HOST:5432/postgres"
API_HOST=0.0.0.0
API_PORT=8000
ENVIRONMENT=development
DATABASE_SSL_CA=.local/part4/prod-ca-2021.crt
```

URI возьмите из Supabase → Connect → Session pooler. CA-сертификат скачайте из Database → Settings → SSL configuration и сохраните по пути `DATABASE_SSL_CA`. Путь отсчитывается от корня проекта. TLS проверяет сертификат и имя сервера. `.env`, окружения, временные файлы и отчёты `.local/` исключены из Git.

Для таблицы из четвёртой практики один раз выполните в SQL Editor:

```sql
ALTER TABLE public.tasks ADD COLUMN IF NOT EXISTS deadline_at DATE;
```

Существующие записи сохраняются с `deadline_at = NULL`. Их дедлайн можно назначить через PUT. Старый столбец `is_urgent` не используется ORM; срочность рассчитывается по дедлайну. Новая таблица при отсутствии создаётся автоматически через `init_db()` при старте.

```powershell
python test_connection.py
uvicorn main:app --reload
```

Swagger: http://127.0.0.1:8000/docs. ReDoc: http://127.0.0.1:8000/redoc.
Остановка: `Ctrl+C`; lifespan освобождает пул соединений.

## Маршруты

| Метод | Путь | Назначение |
| --- | --- | --- |
| GET | `/` | Версия и адреса документации |
| GET | `/health` | Проверка БД запросом SELECT 1 |
| GET | `/api/v2/tasks` | Все задачи массивом |
| GET | `/api/v2/tasks/quadrant/{quadrant}` | Фильтр Q1–Q4, неверный квадрант — 400 |
| GET | `/api/v2/tasks/search?q=текст` | Поиск в названии и описании; минимум 2 символа, 422 при нарушении, 404 без совпадений |
| GET | `/api/v2/tasks/status/{status}` | completed или pending; неизвестный статус — 404 |
| GET | `/api/v2/tasks/{task_id}` | Задача по ID, 404 при отсутствии |
| POST | `/api/v2/tasks/` | Создание, 201 |
| PUT | `/api/v2/tasks/{task_id}` | Обновление переданных полей |
| PATCH | `/api/v2/tasks/{task_id}/complete` | Завершение с completed_at |
| DELETE | `/api/v2/tasks/{task_id}` | Удаление, 200 с message, id и title |
| GET | `/api/v2/stats/` | Количество, квадранты и статусы |
| GET | `/api/v2/stats/deadlines` | Невыполненные задачи: title, description, created_at, days_left |

## Дедлайн и квадрант

POST принимает дату дедлайна вместо ручного признака срочности:

```json
{
  "title": "Подготовить практическую работу",
  "description": "Показать результат преподавателю",
  "is_important": true,
  "deadline_at": "2026-12-10"
}
```

`title` — 3–100 символов, `description` — до 500. Дедлайн — календарная дата `YYYY-MM-DD`. Ошибки схемы возвращают 422.

`days_left` — разница между дедлайном и сегодняшней датой в календарных днях. Срочная задача имеет остаток не более 3 дней: сегодня — 0, просроченная — отрицательное число. Без дедлайна `days_left = null`, `is_urgent = false`. Q1 — важная срочная, Q2 — важная несрочная, Q3 — неважная срочная, Q4 — неважная несрочная.

Срочность и квадрант вычисляются при чтении; SQL-фильтр квадрантов использует тот же расчёт, поэтому результат меняется с наступлением нового дня. При POST/PUT значение квадранта также сохраняется в столбце таблицы; для актуальной классификации используйте API. Ручной `is_urgent` не входит во входные схемы.

PUT изменяет только переданные поля; `description: null` очищает описание. Остальным полям нельзя задавать null. `completed: false` очищает completed_at. Статистика дедлайнов исключает завершённые задачи, сортирует по дедлайну, записи без срока помещает в конец.

## Структура

- `main.py` — приложение, lifespan, приветствие и health.
- `database.py` — движок, AsyncSessionLocal, get_async_session, init_db/drop_db.
- `models/` — единый DeclarativeBase и ORM-модель Task.
- `schemas.py` — входные и выходные модели Pydantic.
- `routers/tasks.py`, `routers/stats.py` — операции с PostgreSQL.
- `test_connection.py` — проверка соединения, регистрации таблиц и чтения ORM.

`drop_db()` удаляет таблицы и предназначена только для явно согласованной очистки тестовой БД.

Репозиторий: https://github.com/And-rew-vo/ToDo-API-BSBO
Автор: Андрей Волов.
