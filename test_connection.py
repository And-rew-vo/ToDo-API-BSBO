import asyncio
from urllib.parse import quote

from sqlalchemy import select, text
from sqlalchemy.engine import make_url

from database import DATABASE_URL, AsyncSessionLocal, engine, init_db
from models import Task


async def test_connection() -> bool:
    print("Проверка подключения к PostgreSQL через Supabase...")
    try:
        async with engine.begin() as conn:
            result = await conn.execute(text("SELECT 1"))
            print("Подключение успешно!")
            print(f"Результат тестового запроса: {result.scalar()}")

        print("\nСоздание таблиц...")
        await init_db()

        async with AsyncSessionLocal() as session:
            tasks = (await session.scalars(select(Task).order_by(Task.id))).all()
            print(f"Найдено задач в PostgreSQL: {len(tasks)}")

        print("\nВСЕ ПРОВЕРКИ ПРОЙДЕНЫ!")
        print("База данных готова к работе.")
        return True
    except Exception as error:
        message = str(error)
        password = make_url(DATABASE_URL).password
        if password:
            message = message.replace(password, "***").replace(quote(password, safe=""), "***")
        print(f"\nОШИБКА ПОДКЛЮЧЕНИЯ: {type(error).__name__}")
        print(message)
        print("Проверьте DATABASE_URL в .env, доступ к интернету и состояние проекта Supabase.")
        return False
    finally:
        await engine.dispose()


if __name__ == "__main__":
    raise SystemExit(0 if asyncio.run(test_connection()) else 1)
