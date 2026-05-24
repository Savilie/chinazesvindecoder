from tecdoc_db import TecDocDB

db = TecDocDB()
db.connect()

print("=== MANUFACTURERS ===")
for r in db.execute_query("SELECT * FROM MANUFACTURERS"):
    print(f"{r['MFA_ID']}: {r['MFA_BRAND']} ({r['MFA_TYPE']})")

print("\n=== MODELS_SERIES ===")
for r in db.execute_query("SELECT * FROM MODELS_SERIES"):
    print(r)

print("\n=== PASSENGER_CARS ===")
for r in db.execute_query("SELECT * FROM PASSENGER_CARS"):
    print(r)

db.disconnect()