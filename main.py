"""
Главный файл для тестирования VIN-декодера с TecDoc
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from decoder import VinDecoder
from tecdoc_db import TecDocDB
from matcher import VinTecDocMatcher


# ========== НАСТРОЙКИ ==========
DB_CONFIG = {
    'host': 'localhost',
    'port': 3307,
    'database': 'tecdoc2025q4',
    'user': 'root',
    'password': 'root',
}
# ===============================


def main():
    print("=" * 60)
    print("ПОИСК АВТО ПО VIN В TECDOC")
    print("=" * 60)

    db = TecDocDB(**DB_CONFIG)
    db.connect()

    decoder = VinDecoder(decoder_path='./vin_decoder')
    matcher = VinTecDocMatcher(decoder, db)

    while True:
        vin = input("\nВведите VIN (или 0 для выхода): ").strip()
        if vin == '0':
            break

        result = matcher.find_vehicle(vin)

        if result['error']:
            print(f"❌ {result['error']}")
            continue

        info = result['vin_info']
        print(f"\nПроизводитель: {info.get('manufacturer')}")
        print(f"Страна: {info.get('country')}")
        print(f"Год: {info.get('year')}")
        print(f"Моделей: {len(result['models_found'])}")
        print(f"Модификаций: {len(result['specifics_found'])}")
        print(f"Двигателей: {len(result['engines_found'])}")
        print(f"Запчастей: {len(result['parts_found'])}")

    db.disconnect()
    print("Выход")


if __name__ == "__main__":
    main()