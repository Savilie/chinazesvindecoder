"""
Модуль для декодирования VIN-кодов
"""
import sys
from pathlib import Path
from typing import Dict, Optional
from dataclasses import dataclass, asdict


@dataclass
class DecodedVin:
    """Результат декодирования VIN"""
    vin: str
    is_valid: bool = False
    country: Optional[str] = None
    manufacturer: Optional[str] = None
    year: Optional[int] = None
    plant_code: Optional[str] = None
    vehicle_type: Optional[str] = None
    error: Optional[str] = None

    def to_dict(self) -> Dict:
        """Преобразование в словарь"""
        return asdict(self)


class VinDecoder:
    """
    Декодер VIN-кодов с поддержкой разных библиотек
    """

    def __init__(self, decoder_path: str = None):
        """
        Args:
            decoder_path: путь к папке с vin_decoder
        """
        self.decoder = None
        self.decoder_type = None

        if decoder_path:
            self._load_decoder(decoder_path)

    def _load_decoder(self, decoder_path: str):
        """Загружает модуль декодера"""
        decoder_dir = Path(decoder_path)

        if not decoder_dir.exists():
            raise FileNotFoundError(f"Папка декодера не найдена: {decoder_dir}")

        # Добавляем путь для импорта
        sys.path.insert(0, str(decoder_dir.parent))

        try:
            # Импортируем модуль (название может отличаться)
            import vin_decoder

            # Ищем функцию decode в модуле
            if hasattr(vin_decoder, 'decode_vin'):
                self.decoder = vin_decoder.decode_vin
                self.decoder_type = 'function'
            elif hasattr(vin_decoder, 'decode'):
                self.decoder = vin_decoder.decode
                self.decoder_type = 'function'
            else:
                # Пробуем найти любую функцию с decode или parse в названии
                for attr_name in dir(vin_decoder):
                    if ('decode' in attr_name.lower() or 'parse' in attr_name.lower()) and callable(
                            getattr(vin_decoder, attr_name)):
                        self.decoder = getattr(vin_decoder, attr_name)
                        self.decoder_type = f'function:{attr_name}'
                        break

            if self.decoder:
                print(f"✅ Декодер загружен: {self.decoder_type}")
            else:
                raise ImportError("Не найдена функция декодирования в модуле")

        except ImportError as e:
            print(f"❌ Ошибка загрузки декодера: {e}")
            # Пробуем загрузить как отдельный файл
            decoder_file = decoder_dir / 'vin_decoder.py'
            if decoder_file.exists():
                import importlib.util
                spec = importlib.util.spec_from_file_location("vin_decoder", decoder_file)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                self.decoder = getattr(module, 'decode_vin', None) or getattr(module, 'decode', None)
                self.decoder_type = 'file'
                print(f"✅ Декодер загружен из файла")

    def decode(self, vin: str) -> DecodedVin:
        """
        Декодирует VIN и возвращает структурированные данные

        Args:
            vin: 17-значный VIN код

        Returns:
            DecodedVin объект с данными
        """
        # Очистка и валидация
        vin = self._clean_vin(vin)

        if not self._is_valid_vin(vin):
            return DecodedVin(
                vin=vin,
                is_valid=False,
                error="VIN должен содержать 17 символов и не содержать I, O, Q"
            )

        if not self.decoder:
            return DecodedVin(
                vin=vin,
                is_valid=True,
                error="Декодер не загружен"
            )

        try:
            # Декодируем
            result = self.decoder(vin)

            # Извлекаем данные (формат может отличаться)
            if isinstance(result, dict):
                return DecodedVin(
                    vin=vin,
                    is_valid=True,
                    country=result.get('Country of Manufacture') or result.get('country'),
                    manufacturer=result.get('Manufacturer') or result.get('manufacturer'),
                    year=self._parse_year(result.get('Year of Manufacture') or result.get('year')),
                    plant_code=result.get('Plant Code') or result.get('plant_code'),
                    vehicle_type=result.get('Vehicle Type') or result.get('vehicle_type')
                )
            elif isinstance(result, str):
                # Если декодер возвращает строку - парсим
                return self._parse_string_result(vin, result)
            else:
                return DecodedVin(
                    vin=vin,
                    is_valid=True,
                    error=f"Неизвестный формат ответа декодера: {type(result)}"
                )

        except Exception as e:
            return DecodedVin(
                vin=vin,
                is_valid=True,
                error=f"Ошибка декодирования: {str(e)}"
            )

    def _clean_vin(self, vin: str) -> str:
        """Очистка VIN: удаление пробелов, uppercase"""
        return vin.strip().upper()

    def _is_valid_vin(self, vin: str) -> bool:
        """Базовая проверка VIN"""
        if len(vin) != 17:
            return False

        # Проверка на запрещённые символы
        forbidden = set('IOQ')
        if any(c in forbidden for c in vin):
            return False

        return True

    def _parse_year(self, year_value) -> Optional[int]:
        """Преобразование года в int"""
        if year_value is None:
            return None

        try:
            return int(year_value)
        except (ValueError, TypeError):
            return None

    def _parse_string_result(self, vin: str, text: str) -> DecodedVin:
        """Парсинг текстового результата декодирования"""
        result = DecodedVin(vin=vin, is_valid=True)

        for line in text.split('\n'):
            line = line.strip()
            if ':' in line:
                key, value = line.split(':', 1)
                key = key.strip().lower()
                value = value.strip()

                if 'country' in key:
                    result.country = value
                elif 'manufacturer' in key:
                    result.manufacturer = value
                elif 'year' in key:
                    result.year = self._parse_year(value)
                elif 'plant' in key:
                    result.plant_code = value

        return result


# Тестирование при запуске файла напрямую
if __name__ == "__main__":
    # Укажите путь к вашему декодеру
    decoder = VinDecoder(decoder_path='./vin_decoder')

    # Тестовые VIN
    test_vins = [
        "TMBGH25J793146220",  # Skoda
        "1HGCM82633A123456",  # Honda
        "INVALID_VIN",  # Невалидный
    ]

    for vin in test_vins:
        print(f"\n{'=' * 50}")
        result = decoder.decode(vin)
        print(f"VIN: {result.vin}")
        print(f"Валидный: {result.is_valid}")
        if result.is_valid and not result.error:
            print(f"Страна: {result.country}")
            print(f"Производитель: {result.manufacturer}")
            print(f"Год: {result.year}")
            print(f"Завод: {result.plant_code}")
        elif result.error:
            print(f"Ошибка: {result.error}")