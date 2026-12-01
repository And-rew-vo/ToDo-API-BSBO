# ToDo лист API

Учебный API для управления задачами по матрице Эйзенхауэра.
Версия 3.0.0: все операции с задачами и статистика используют облачную PostgreSQL (Supabase) через асинхронный SQLAlchemy.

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
SECRET_KEY="СЛУЧАЙНЫЙ_СЕКРЕТ_ДЛЯ_JWT"
```

URI возьмите из Supabase → Connect → Session pooler. CA-сертификат скачайте из Database → Settings → SSL configuration и сохраните по пути `DATABASE_SSL_CA`. Путь отсчитывается от корня проекта. TLS проверяет сертификат и имя сервера. `.env`, окружения, временные файлы и отчёты `.local/` исключены из Git.

Для таблицы из четвёртой практики один раз выполните в SQL Editor:

```sql
ALTER TABLE public.tasks ADD COLUMN IF NOT EXISTS deadline_at DATE;
```

Существующие записи сохраняются с `deadline_at = NULL`. Их дедлайн можно назначить через PUT. Столбцы `is_urgent` и `quadrant` хранят результат пересчёта; актуальные значения API вычисляет по дедлайну. Новая таблица при отсутствии создаётся автоматически через `init_db()` при старте.

```powershell
python test_connection.py
uvicorn main:app --reload
```

Swagger: http://127.0.0.1:8000/docs. ReDoc: http://127.0.0.1:8000/redoc.
Остановка: `Ctrl+C`; lifespan освобождает пул соединений.

## Пользователи и доступ

Сгенерируйте SECRET_KEY командой `python -c "import secrets; print(secrets.token_hex(32))"` и сохраните его в локальном `.env`. Приложение не запускается без ключа. JWT подписывается HS256 и действует 24 часа. Пароли хешируются bcrypt; допускается минимум 6 символов и максимум 72 байта UTF-8. Используются версии passlib 1.7.4, bcrypt 4.0.1, python-jose 3.3.0 и python-multipart 0.0.6 из методички; EmailStr требует email-validator.

Сначала зарегистрируйтесь через POST `/api/v3/auth/register`. В Swagger нажмите Authorize: username — email, password — пароль. Вход принимает form-urlencoded, возвращает Bearer JWT. `/auth/me` показывает текущего пользователя без пароля и его хеша. При регистрации всегда назначается роль user; поле role клиенту недоступно.

Все маршруты задач и статистики требуют токен. USER видит и меняет только свои задачи. ADMIN видит и может менять все задачи, как в примерах методички. При создании задача всегда привязывается к текущему пользователю, в том числе для ADMIN. Чужая задача по ID возвращает 403, отсутствующая — 404; без действительного токена возвращается 401. Роль для доступа читается из БД при каждом запросе. `/` и `/health` остаются общедоступными.

PATCH `/api/v3/auth/change-password` принимает JSON с old_password и new_password, проверяет старый пароль и сохраняет новый хеш. Неверный старый пароль — 400, нарушение схемы — 422. После смены пароля старый пароль больше не подходит для входа; уже выданные JWT действуют до своего exp.

GET `/api/v3/admin/users` доступен только ADMIN и возвращает id, nickname, email, role, task_count. LEFT JOIN включает пользователей без задач с task_count=0. Статистика `/stats/`, `/stats/deadlines`, `/stats/timing` и `/tasks/today` учитывает тот же доступ к задачам.

Для существующей БД перед использованием новых маршрутов выполните перенос по методичке. Создайте users и сначала nullable user_id; зарегистрируйте пользователей через API, назначьте владельцев прежним задачам, затем установите NOT NULL:

```sql
CREATE TABLE IF NOT EXISTS public.users (
    id SERIAL PRIMARY KEY,
    nickname VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    role VARCHAR(10) NOT NULL DEFAULT 'user'
);
CREATE INDEX IF NOT EXISTS idx_users_nickname ON public.users(nickname);
CREATE INDEX IF NOT EXISTS idx_users_email ON public.users(email);
ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.tasks ADD COLUMN IF NOT EXISTS user_id INTEGER;
ALTER TABLE public.tasks ADD CONSTRAINT fk_tasks_user_id
    FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;
CREATE INDEX IF NOT EXISTS idx_tasks_user_id ON public.tasks(user_id);
```

Внешний ключ добавляется один раз. В SQL Editor сопоставьте реальные ID задач и пользователей, например `UPDATE public.tasks SET user_id = 1 WHERE id IN (1, 3, 5, 7);`. После заполнения всех владельцев выполните `ALTER TABLE public.tasks ALTER COLUMN user_id SET NOT NULL;`. Назначение администратора: `UPDATE public.users SET role = 'admin' WHERE nickname = 'НУЖНЫЙ_НИКНЕЙМ';`. Роль хранится в VARCHAR строчными значениями user/admin, согласованными с Enum ORM. При удалении пользователя внешний ключ удаляет его задачи каскадно.

На новой пустой БД таблицы создаёт init_db; для облачной users также включите RLS через SQL Editor. Авторизация учебного приложения выполняется в FastAPI через соединение PostgreSQL; пользователи этого приложения находятся в public.users, а не в Supabase Auth.

Префикс `/api/v3` выбран по основной инструкции шестой части; упоминания `/api/v2` в её самостоятельных заданиях приведены к новой версии.

## Маршруты

| Метод | Путь | Назначение |
| --- | --- | --- |
| GET | `/` | Версия и адреса документации |
| GET | `/health` | Проверка БД запросом SELECT 1 |
| POST | `/api/v3/auth/register` | Регистрация USER, 201 |
| POST | `/api/v3/auth/login` | Вход по email и паролю, JWT |
| GET | `/api/v3/auth/me` | Текущий пользователь |
| PATCH | `/api/v3/auth/change-password` | Смена собственного пароля |
| GET | `/api/v3/admin/users` | Пользователи с количеством задач, только ADMIN |
| GET | `/api/v3/tasks` | Все задачи массивом |
| GET | `/api/v3/tasks/quadrant/{quadrant}` | Фильтр Q1–Q4, неверный квадрант — 400 |
| GET | `/api/v3/tasks/search?q=текст` | Поиск в названии и описании; минимум 2 символа, 422 при нарушении, 404 без совпадений |
| GET | `/api/v3/tasks/status/{status}` | completed или pending; неизвестный статус — 404 |
| GET | `/api/v3/tasks/today` | Все задачи с дедлайном сегодня, включая завершённые |
| GET | `/api/v3/tasks/{task_id}` | Задача по ID, 404 при отсутствии |
| POST | `/api/v3/tasks/` | Создание, 201 |
| PUT | `/api/v3/tasks/{task_id}` | Обновление переданных полей |
| PATCH | `/api/v3/tasks/{task_id}/complete` | Завершение с completed_at |
| DELETE | `/api/v3/tasks/{task_id}` | Удаление, 200 с message, id и title |
| GET | `/api/v3/stats/` | Количество, квадранты и статусы |
| GET | `/api/v3/stats/deadlines` | Невыполненные задачи: title, description, created_at, days_left |
| GET | `/api/v3/stats/timing` | Четыре счётчика соблюдения сроков |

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

Срочность и квадрант вычисляются при чтении; SQL-фильтр квадрантов использует тот же расчёт, поэтому результат меняется с наступлением нового дня. При POST/PUT срочность и квадрант также сохраняются в столбцах таблицы. Ручной `is_urgent` не входит во входные схемы. `status_message` и `days_left` формируются свойствами модели во всех ответах TaskResponse, включая списки.

POST допускает отсутствие дедлайна или `deadline_at: null`. PUT изменяет только переданные поля; `description: null` очищает описание, `deadline_at: null` снимает срок. Остальным полям нельзя задавать null. `completed: false` очищает completed_at. Статистика дедлайнов исключает завершённые задачи, сортирует по дедлайну, записи без срока помещает в конец.

## Пересчёт и статистика сроков

APScheduler 3.10.4 запускается и останавливается в lifespan. Каждый день в 09:00 Europe/Moscow он пересчитывает сохранённые срочность и квадрант незавершённых задач. Записываются только изменившиеся значения; при ошибке транзакция откатывается. Для расписания используйте один процесс приложения.

`GET /api/v3/stats/` и `/api/v3/stats/timing` используют SQL-агрегацию COUNT + CASE. В timing возвращаются `completed_on_time`, `completed_late`, `on_plan_pending`, `overtime_pending`. Задача со сроком сегодня ещё не просрочена; завершение в любой момент даты дедлайна считается выполнением в срок. Задачи без дедлайна не входят в эти четыре счётчика; завершённые без completed_at также не классифицируются по времени. При пустой таблице счётчики равны нулю.

Сохранён собственный вариант предыдущей практики: DATE и календарные дни, поле `days_left`. В примере методички используются datetime и `days_until_deadline`. Вычисляемые свойства заполняют ответы всех маршрутов без отдельного расчёта в каждом обработчике. Планировщик дополнительно синхронизирует физические поля БД. Расчёт календарной даты использует локальную дату сервера; сервер должен работать в часовом поясе Europe/Moscow, соответствующем расписанию.

## Структура

- `main.py` — приложение, lifespan, приветствие и health.
- `database.py` — движок, AsyncSessionLocal, get_async_session, init_db/drop_db.
- `models/` — единый DeclarativeBase, ORM-модели User и Task.
- `schemas.py` — входные и выходные модели задач.
- `schemas_auth.py` — схемы пользователей, JWT и смены пароля.
- `auth_utils.py` — bcrypt и JWT.
- `dependencies.py` — текущий пользователь, проверка ADMIN, область задач.
- `routers/auth.py`, `routers/admin.py` — регистрация, вход, смена пароля и список пользователей.
- `utils.py` — расчёт остатка дней, срочности и квадранта.
- `scheduler.py` — ежедневный пересчёт сохранённых значений.
- `routers/tasks.py`, `routers/stats.py` — операции с PostgreSQL.
- `test_connection.py` — проверка соединения, регистрации таблиц и чтения ORM.

`drop_db()` удаляет таблицы и предназначена только для явно согласованной очистки тестовой БД.

Репозиторий: https://github.com/And-rew-vo/ToDo-API-BSBO
Автор: Андрей Волов.
