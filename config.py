"""
Настройки подключения к базе данных TecDoc
"""
import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class TecDocConfig:
    """Конфигурация подключения к TecDoc"""
    host: str = os.getenv('TECDOC_HOST', 'localhost')
    port: int = int(os.getenv('TECDOC_PORT', 3307))
    database: str = os.getenv('TECDOC_DB', 'tecdoc2025q4')
    user: str = os.getenv('TECDOC_USER', 'root')
    password: str = os.getenv('TECDOC_PASSWORD', '')

    # Путь к VIN-декодеру
    vin_decoder_path: str = os.getenv('VIN_DECODER_PATH', './vin_decoder')

    # Тип базы данных
    db_type: str = os.getenv('TECDOC_DB_TYPE', 'mysql')  # mysql, postgresql, sqlite


# Глобальный конфиг
config = TecDocConfig()