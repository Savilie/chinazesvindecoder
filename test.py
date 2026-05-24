"""
Проверка названий производителей в TecDoc
"""
from tecdoc_db import TecDocDB

db = TecDocDB(
    host='localhost',
    port=3307,
    database='tecdoc2025q4',
    user='root',
    password='root'
)

db.connect()

# Ищем все вариации Skoda
for search in ['SKODA', 'skoda', 'Škoda', '%skoda%', '%Škoda%']:
    result = db.find_manufacturer_by_name(search)
    if result:
        print(f"\nПоиск '{search}':")
        for r in result[:5]:
            print(f"  MFA_ID={r['MFA_ID']}, MFA_BRAND='{r['MFA_BRAND']}'")
    else:
        print(f"\nПоиск '{search}': не найдено")

# Покажем первых 10 производителей
print("\n\nПервые 10 производителей в БД:")
manufacturers = db.execute_query("SELECT MFA_ID, MFA_BRAND FROM MANUFACTURERS LIMIT 10")
for m in manufacturers:
    print(f"  MFA_ID={m['MFA_ID']}, MFA_BRAND='{m['MFA_BRAND']}'")

db.disconnect()