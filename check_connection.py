"""
check_connection.py - Проверка подключения к TecDoc
"""
from tecdoc_db import TecDocDB


def check_connection():
    """Быстрая проверка подключения"""
    db = TecDocDB(
        host='localhost',
        port=3307,
        database='tecdoc2025q4',
        user='root',
        password='root'
    )

    try:
        db.connect()
        print("✅ Подключение успешно!")

        # Проверим основные таблицы
        tables = ['MANUFACTURERS', 'MODELS_SERIES', 'PASSENGER_CARS',
                  'PC_COUNTRY_SPECIFICS', 'ENGINES', 'COUNTRIES']

        for table in tables:
            count = db.get_table_count(table)
            print(f"  📊 {table}: {count} записей")

    except Exception as e:
        print(f"❌ Ошибка: {e}")
    finally:
        db.disconnect()


if __name__ == "__main__":
    check_connection()