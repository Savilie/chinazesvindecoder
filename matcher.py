"""
Модуль сопоставления данных из VIN с базой TecDoc
"""
from typing import Dict, List, Optional
from decoder import VinDecoder, DecodedVin
from tecdoc_db import TecDocDB


class VinTecDocMatcher:
    """
    Сопоставляет декодированный VIN с записями в базе TecDoc
    """

    def __init__(self, decoder: VinDecoder, db: TecDocDB):
        self.decoder = decoder
        self.db = db

    def find_vehicle(self, vin: str) -> Dict:
        """
        VIN → информация об авто из TecDoc
        """
        result = {
            'success': False,
            'vin_info': None,
            'manufacturers_found': [],
            'models_found': [],
            'specifics_found': [],
            'engines_found': [],
            'parts_found': [],
            'error': None
        }

        # 1. Декодируем VIN
        vin_info = self.decoder.decode(vin)
        result['vin_info'] = vin_info.to_dict()

        if not vin_info.is_valid or vin_info.error:
            result['error'] = vin_info.error or 'Невалидный VIN'
            return result

        manufacturer = vin_info.manufacturer
        if not manufacturer:
            result['error'] = 'Не удалось определить производителя'
            return result

        # 2. Ищем производителя
        manufacturers = self._search_manufacturer(manufacturer)
        result['manufacturers_found'] = manufacturers

        if not manufacturers:
            result['error'] = f"Производитель '{manufacturer}' не найден"
            return result

        # Берём первого (обычно он самый подходящий)
        mfa_id = manufacturers[0]['MFA_ID']

        # 3. Ищем модели
        if vin_info.year:
            models = self.db.find_models_by_manufacturer_and_year(mfa_id, vin_info.year)
            result['models_found'] = models

            if models:
                pc_id = models[0].get('PC_ID')
                if pc_id:
                    # 4. Модификации
                    result['specifics_found'] = self.db.find_vehicle_specifics(pc_id, vin_info.year)
                    # 5. Двигатели
                    result['engines_found'] = self.db.find_engines_for_vehicle(pc_id)
                    # 6. Запчасти
                    result['parts_found'] = self.db.find_parts_by_vehicle(pc_id)

        result['success'] = True
        return result

    def _search_manufacturer(self, name: str) -> List[Dict]:
        """
        Ищет производителя в БД.
        Пробует разные варианты: точное, часть слова, без пробелов.
        """
        # 1. Точное совпадение
        result = self.db.find_manufacturer_by_name(name)
        if result:
            return result

        # 2. Убираем лишнее из названия
        # "Škoda Auto AS" → "Škoda"
        clean_name = name.split(' ')[0]
        if clean_name != name:
            result = self.db.find_manufacturer_by_name(clean_name)
            if result:
                return result

        # 3. Поиск по первому слову
        result = self.db.execute_query(
            "SELECT MFA_ID, MFA_BRAND, MFA_TYPE FROM MANUFACTURERS WHERE MFA_BRAND LIKE %s",
            (f'%{clean_name}%',)
        )
        if result:
            return result

        # 4. Поиск без спецсимволов (Š → S)
        import unicodedata
        ascii_name = unicodedata.normalize('NFKD', clean_name).encode('ASCII', 'ignore').decode()
        if ascii_name != clean_name:
            result = self.db.execute_query(
                "SELECT MFA_ID, MFA_BRAND, MFA_TYPE FROM MANUFACTURERS WHERE MFA_BRAND LIKE %s",
                (f'%{ascii_name}%',)
            )
            if result:
                return result

        return []

    def search_parts_for_vin(self, vin: str) -> Dict:
        """Быстрый поиск запчастей по VIN"""
        vehicle_info = self.find_vehicle(vin)
        return {
            'vehicle': {
                'vin': vehicle_info['vin_info'].get('vin'),
                'manufacturer': vehicle_info['vin_info'].get('manufacturer'),
                'year': vehicle_info['vin_info'].get('year'),
            },
            'engines': vehicle_info.get('engines_found', []),
            'parts': vehicle_info.get('parts_found', []),
            'success': vehicle_info['success']
        }