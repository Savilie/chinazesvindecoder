"""
Модуль для работы с базой данных TecDoc (MariaDB)
"""
import pymysql
from typing import Dict, List, Optional, Any
from contextlib import contextmanager


class TecDocDB:
    """
    Класс для работы с базой данных TecDoc (MariaDB)
    """

    def __init__(
        self,
        host: str = 'localhost',
        port: int = 3307,
        database: str = 'tecdoc2025q4',
        user: str = 'root',
        password: str = 'root',
        charset: str = 'utf8mb4'
    ):
        """
        Args:
            host: хост БД
            port: порт
            database: название БД
            user: пользователь
            password: пароль
            charset: кодировка
        """
        self.connection_params = {
            'host': host,
            'port': port,
            'database': database,
            'user': user,
            'password': password,
            'charset': charset,
            'cursorclass': pymysql.cursors.DictCursor
        }
        self.connection = None

    def connect(self):
        """Создаёт подключение к БД"""
        try:
            self.connection = pymysql.connect(**self.connection_params)
            print(f"✅ Подключено к MariaDB: {self.connection_params['database']} на {self.connection_params['host']}")
        except Exception as e:
            print(f"❌ Ошибка подключения: {e}")
            raise

    def disconnect(self):
        """Закрывает подключение"""
        if self.connection:
            self.connection.close()
            self.connection = None
            print("🔌 Подключение закрыто")

    @contextmanager
    def get_cursor(self):
        """Контекстный менеджер для курсора"""
        if not self.connection:
            self.connect()

        cursor = self.connection.cursor()
        try:
            yield cursor
            self.connection.commit()
        except Exception as e:
            self.connection.rollback()
            print(f"⚠️ Ошибка, откат изменений: {e}")
            raise
        finally:
            cursor.close()

    def execute_query(self, query: str, params: tuple = None, fetch_one: bool = False) -> List[Dict]:
        """
        Выполняет SELECT запрос и возвращает список словарей

        Args:
            query: SQL запрос
            params: параметры для запроса
            fetch_one: вернуть только первую запись

        Returns:
            Список словарей или один словарь
        """
        with self.get_cursor() as cursor:
            cursor.execute(query, params or ())

            if fetch_one:
                return cursor.fetchone()

            return cursor.fetchall()

    def execute_update(self, query: str, params: tuple = None) -> int:
        """
        Выполняет INSERT/UPDATE/DELETE запрос

        Returns:
            Количество затронутых строк
        """
        with self.get_cursor() as cursor:
            affected_rows = cursor.execute(query, params or ())
            return affected_rows

    # ============= Методы для работы с таблицами TecDoc =============

    def find_manufacturer_by_name(self, name: str) -> List[Dict]:
        """
        Поиск производителя по названию

        Args:
            name: название или часть названия производителя

        Returns:
            Список найденных производителей с полями MFA_ID, MFA_BRAND, MFA_TYPE
        """
        # Пробуем разные варианты поиска
        queries = [
            # Точное совпадение
            ("SELECT MFA_ID, MFA_BRAND, MFA_TYPE FROM MANUFACTURERS WHERE MFA_BRAND = %s", (name,)),
            # Частичное совпадение в начале
            ("SELECT MFA_ID, MFA_BRAND, MFA_TYPE FROM MANUFACTURERS WHERE MFA_BRAND LIKE %s", (f'{name}%',)),
            # Частичное совпадение в любом месте
            ("SELECT MFA_ID, MFA_BRAND, MFA_TYPE FROM MANUFACTURERS WHERE MFA_BRAND LIKE %s", (f'%{name}%',)),
            # Без учета регистра
            ("SELECT MFA_ID, MFA_BRAND, MFA_TYPE FROM MANUFACTURERS WHERE LOWER(MFA_BRAND) LIKE LOWER(%s)", (f'%{name}%',)),
        ]

        for query, params in queries:
            result = self.execute_query(query, params)
            if result:
                return result

        return []

    def find_manufacturer_by_id(self, mfa_id: int) -> Optional[Dict]:
        """
        Поиск производителя по ID

        Args:
            mfa_id: ID производителя (MFA_ID)
        """
        return self.execute_query(
            "SELECT MFA_ID, MFA_BRAND, MFA_TYPE FROM MANUFACTURERS WHERE MFA_ID = %s",
            (mfa_id,),
            fetch_one=True
        )

    def get_all_manufacturers(self, mfa_type: str = None) -> List[Dict]:
        """
        Получить список всех производителей

        Args:
            mfa_type: фильтр по типу ('PC', 'CV', 'Engine', 'Tractor', 'Moto')
        """
        if mfa_type:
            return self.execute_query(
                "SELECT MFA_ID, MFA_BRAND, MFA_TYPE FROM MANUFACTURERS WHERE MFA_TYPE LIKE %s ORDER BY MFA_BRAND",
                (f'%{mfa_type}%',)
            )
        else:
            return self.execute_query(
                "SELECT MFA_ID, MFA_BRAND, MFA_TYPE FROM MANUFACTURERS ORDER BY MFA_BRAND"
            )

    def find_models_by_manufacturer_and_year(
        self,
        mfa_id: int,
        year: int,
        vehicle_type: str = 'PC'
    ) -> List[Dict]:
        """
        Поиск моделей по производителю и году

        Args:
            mfa_id: ID производителя
            year: год выпуска
            vehicle_type: тип ТС (PC, CV, Moto)

        Returns:
            Список моделей с полями MS_ID, MS_NAME_DES, PC_ID, PC_MODEL_DES и др.
        """
        target_date = f"{year}-01-01"

        query = """
        SELECT 
            MS.MS_ID,
            MS.MS_NAME_DES,
            MS.MS_CI_FROM,
            MS.MS_CI_TO,
            MS.MS_TYPE,
            MS.MS_SHORT_NAME1_DES,
            MS.MS_SHORT_NAME2_DES,
            PC.PC_ID,
            PC.PC_MODEL_DES,
            PC.PC_CTM
        FROM MODELS_SERIES MS
        LEFT JOIN PASSENGER_CARS PC ON PC.PC_MS_ID = MS.MS_ID 
            AND PC.PC_MFA_ID = MS.MS_MFA_ID
        WHERE MS.MS_MFA_ID = %s
          AND MS.MS_CI_FROM <= %s
          AND MS.MS_CI_TO >= %s
          AND MS.MS_TYPE = %s
        ORDER BY MS.MS_CI_FROM DESC
        """

        return self.execute_query(query, (mfa_id, target_date, target_date, vehicle_type))

    def find_models_by_manufacturer(self, mfa_id: int, vehicle_type: str = 'PC') -> List[Dict]:
        """
        Поиск всех моделей производителя (без фильтра по году)

        Args:
            mfa_id: ID производителя
            vehicle_type: тип ТС
        """
        query = """
        SELECT 
            MS.MS_ID,
            MS.MS_NAME_DES,
            MS.MS_CI_FROM,
            MS.MS_CI_TO,
            MS.MS_TYPE,
            PC.PC_ID,
            PC.PC_MODEL_DES
        FROM MODELS_SERIES MS
        LEFT JOIN PASSENGER_CARS PC ON PC.PC_MS_ID = MS.MS_ID 
            AND PC.PC_MFA_ID = MS.MS_MFA_ID
        WHERE MS.MS_MFA_ID = %s
          AND MS.MS_TYPE = %s
        ORDER BY MS.MS_CI_FROM DESC
        """

        return self.execute_query(query, (mfa_id, vehicle_type))

    def find_vehicle_specifics(
        self,
        pc_id: int,
        year: int = None,
        country_id: int = None
    ) -> List[Dict]:
        """
        Поиск модификаций автомобиля

        Args:
            pc_id: ID автомобиля из PASSENGER_CARS
            year: год выпуска (опционально)
            country_id: ID страны (опционально)

        Returns:
            Список модификаций с полной информацией
        """
        query = """
        SELECT 
            PCS.*,
            C.COU_CODE,
            C.COU_DES as COUNTRY_NAME
        FROM PC_COUNTRY_SPECIFICS PCS
        LEFT JOIN COUNTRIES C ON C.COU_ID = PCS.PCS_COU_ID
        WHERE PCS.PCS_PC_ID = %s
        """
        params = [pc_id]

        if year:
            target_date = f"{year}-01-01"
            query += " AND PCS.PCS_CI_FROM <= %s AND PCS.PCS_CI_TO >= %s"
            params.extend([target_date, target_date])

        if country_id is not None:
            query += " AND PCS.PCS_COU_ID = %s"
            params.append(country_id)

        query += " ORDER BY PCS.PCS_CI_FROM DESC"

        return self.execute_query(query, tuple(params))

    def find_vehicle_by_id(self, pc_id: int) -> Optional[Dict]:
        """
        Поиск автомобиля по ID

        Args:
            pc_id: ID автомобиля (PC_ID)
        """
        query = """
        SELECT 
            PC.*,
            MS.MS_NAME_DES,
            MS.MS_CI_FROM,
            MS.MS_CI_TO,
            M.MFA_BRAND
        FROM PASSENGER_CARS PC
        JOIN MODELS_SERIES MS ON MS.MS_ID = PC.PC_MS_ID
        JOIN MANUFACTURERS M ON M.MFA_ID = PC.PC_MFA_ID
        WHERE PC.PC_ID = %s
        """

        return self.execute_query(query, (pc_id,), fetch_one=True)

    def find_engines_for_vehicle(self, pc_id: int) -> List[Dict]:
        """
        Поиск двигателей для автомобиля

        Args:
            pc_id: ID автомобиля

        Returns:
            Список двигателей с характеристиками
        """
        query = """
        SELECT 
            E.ENG_ID,
            E.ENG_CODE,
            E.ENG_SALES_NAME,
            E.ENG_POWER_KW_START,
            E.ENG_POWER_KW_UPTO,
            E.ENG_POWER_PS_START,
            E.ENG_POWER_PS_UPTO,
            E.ENG_CAPACITY_CCM_START,
            E.ENG_CAPACITY_CCM_UPTO,
            E.ENG_FUEL_TYPE,
            E.ENG_ENGINE_TYPE,
            E.ENG_NUMBER_OF_CYLINDERS,
            E.ENG_NUMBER_OF_VALVES,
            E.ENG_CHARGE_TYPE,
            E.ENG_COOLING_TYPE,
            E.ENG_CI_FROM,
            E.ENG_CI_TO
        FROM ENGINES E
        JOIN LINK_ENGINE_TYPE LET ON LET.LET_ENG_ID = E.ENG_ID
        WHERE LET.LET_TYPE_ID = %s
          AND LET.LET_TYPE = 'PC'
        ORDER BY E.ENG_POWER_PS_START DESC
        """

        return self.execute_query(query, (pc_id,))

    def find_engine_by_code(self, engine_code: str) -> List[Dict]:
        """
        Поиск двигателя по коду

        Args:
            engine_code: код двигателя (например, 'B18E')
        """
        return self.execute_query(
            "SELECT * FROM ENGINES WHERE ENG_CODE LIKE %s",
            (f'%{engine_code}%',)
        )

    def get_country_list(self) -> List[Dict]:
        """Получить список всех стран"""
        return self.execute_query(
            "SELECT COU_ID, COU_CODE, COU_DES, COU_ISOCODE2, COU_ISOCODE3 FROM COUNTRIES ORDER BY COU_DES"
        )

    def find_country_by_name(self, country_name: str) -> List[Dict]:
        """
        Поиск страны по названию

        Args:
            country_name: название страны
        """
        return self.execute_query(
            "SELECT COU_ID, COU_CODE, COU_DES FROM COUNTRIES WHERE COU_DES LIKE %s",
            (f'%{country_name}%',)
        )

    def find_country_by_code(self, country_code: str) -> Optional[Dict]:
        """
        Поиск страны по коду (ISO или TecDoc)

        Args:
            country_code: код страны (например, 'CZ', 'DE')
        """
        return self.execute_query(
            """
            SELECT COU_ID, COU_CODE, COU_DES, COU_ISOCODE2, COU_ISOCODE3 
            FROM COUNTRIES 
            WHERE COU_CODE = %s OR COU_ISOCODE2 = %s OR COU_ISOCODE3 = %s
            """,
            (country_code, country_code, country_code),
            fetch_one=True
        )

    def search_parts_by_vehicle(self, pc_id: int, limit: int = 20) -> List[Dict]:
        """
        Поиск запчастей для автомобиля
        (Нужно адаптировать под реальную структуру вашей БД)

        Args:
            pc_id: ID автомобиля
            limit: количество результатов
        """
        # TODO: Проверьте названия таблиц в вашей БД
        # ARTICLES - таблица запчастей
        # SUPPLIERS - таблица поставщиков
        # LINK_ART - таблица связей запчастей с автомобилями

        query = """
        SELECT 
            A.ART_ID,
            A.ART_NR,
            A.ART_SUP_ID,
            S.SUP_BRAND as SUPPLIER_NAME
        FROM ARTICLES A
        JOIN SUPPLIERS S ON S.SUP_ID = A.ART_SUP_ID
        JOIN LINK_ART LA ON LA.LA_ART_ID = A.ART_ID
        WHERE LA.LA_PC_ID = %s
        LIMIT %s
        """

        try:
            return self.execute_query(query, (pc_id, limit))
        except Exception as e:
            print(f"⚠️ Не удалось найти запчасти (возможно, отличаются названия таблиц): {e}")
            return []

    def search_articles_by_criteria(
        self,
        pc_id: int = None,
        engine_id: int = None,
        criteria_filters: Dict[str, str] = None,
        limit: int = 50
    ) -> List[Dict]:
        """
        Расширенный поиск запчастей с критериями

        Args:
            pc_id: ID автомобиля
            engine_id: ID двигателя
            criteria_filters: словарь критериев {CRI_ID: value}
            limit: лимит результатов
        """
        # Базовый запрос
        query = """
        SELECT DISTINCT
            A.ART_ID,
            A.ART_NR,
            S.SUP_BRAND as SUPPLIER
        FROM ARTICLES A
        JOIN SUPPLIERS S ON S.SUP_ID = A.ART_SUP_ID
        """

        joins = []
        conditions = []
        params = []

        # Связь с автомобилем
        if pc_id:
            joins.append("JOIN LINK_ART LA ON LA.LA_ART_ID = A.ART_ID")
            conditions.append("LA.LA_PC_ID = %s")
            params.append(pc_id)

        # Связь с двигателем
        if engine_id:
            joins.append("JOIN LINK_ENGINE LE ON LE.LE_ART_ID = A.ART_ID")
            conditions.append("LE.LE_ENG_ID = %s")
            params.append(engine_id)

        # Критерии
        if criteria_filters:
            joins.append("JOIN LA_CRITERIA LAC ON LAC.LAC_LA_ID = A.ART_ID")
            for cri_id, value in criteria_filters.items():
                conditions.append("(LAC.LAC_CRI_ID = %s AND LAC.LAC_VALUE = %s)")
                params.extend([cri_id, value])

        if joins:
            query += " ".join(joins) + " "

        if conditions:
            query += "WHERE " + " AND ".join(conditions) + " "

        query += f"LIMIT {limit}"

        return self.execute_query(query, tuple(params))

    def get_criteria_for_vehicle(self, pc_id: int) -> List[Dict]:
        """
        Получить список критериев для автомобиля

        Args:
            pc_id: ID автомобиля
        """
        query = """
        SELECT 
            C.CRI_ID,
            C.CRI_TYPE,
            C.CRI_DES_ID,
            C.CRI_SHORT_DES_ID,
            LPC.LPC_TYPE
        FROM CRITERIA C
        JOIN LINK_PT_CRI LPC ON LPC.LPC_CRI_ID = C.CRI_ID
        WHERE LPC.LPC_PT_ID = %s
        ORDER BY LPC.LPC_SORT
        """

        return self.execute_query(query, (pc_id,))

    def get_tables_info(self) -> List[Dict]:
        """Получить список всех таблиц в БД"""
        return self.execute_query("SHOW TABLES")

    def get_table_structure(self, table_name: str) -> List[Dict]:
        """
        Получить структуру таблицы

        Args:
            table_name: название таблицы
        """
        return self.execute_query(f"DESCRIBE {table_name}")

    def get_table_count(self, table_name: str) -> int:
        """
        Получить количество записей в таблице

        Args:
            table_name: название таблицы
        """
        result = self.execute_query(
            f"SELECT COUNT(*) as cnt FROM {table_name}",
            fetch_one=True
        )
        return result['cnt'] if result else 0


    def find_manufacturer_like(self, name: str) -> List[Dict]:
        """Поиск производителя по части названия"""
        return self.execute_query(
            "SELECT MFA_ID, MFA_BRAND, MFA_TYPE FROM MANUFACTURERS WHERE MFA_BRAND LIKE %s LIMIT 10",
            (f'%{name}%',)
        )


# ============= Тестирование =============
if __name__ == "__main__":
    print("="*60)
    print("ТЕСТИРОВАНИЕ ПОДКЛЮЧЕНИЯ К TECDOC (MariaDB)")
    print("="*60)

    # Создаём подключение
    db = TecDocDB(
        host='localhost',
        port=3306,
        database='tecdoc2025q4',
        user='root',
        password='root'
    )

    try:
        # Подключаемся
        db.connect()

        # Тест 1: Количество таблиц
        tables = db.get_tables_info()
        print(f"\n📊 Всего таблиц в БД: {len(tables)}")

        # Тест 2: Количество производителей
        mfa_count = db.get_table_count('MANUFACTURERS')
        print(f"🏭 Производителей: {mfa_count}")

        # Тест 3: Поиск производителя
        print("\n🔍 Поиск производителя 'SKODA':")
        manufacturers = db.find_manufacturer_by_name('SKODA')
        for m in manufacturers[:5]:
            print(f"  - ID: {m['MFA_ID']}, Бренд: {m['MFA_BRAND']}, Тип: {m['MFA_TYPE']}")

        # Тест 4: Поиск моделей
        if manufacturers:
            mfa_id = manufacturers[0]['MFA_ID']
            print(f"\n🚗 Модели производителя с ID={mfa_id} за 2009 год:")
            models = db.find_models_by_manufacturer_and_year(mfa_id, 2009)
            for model in models[:5]:
                print(f"  - MS_ID: {model.get('MS_ID')}, PC_ID: {model.get('PC_ID')}")

        # Тест 5: Модификации
        if models and models[0].get('PC_ID'):
            pc_id = models[0]['PC_ID']
            print(f"\n⚙️ Модификации для PC_ID={pc_id}:")
            specifics = db.find_vehicle_specifics(pc_id)
            for spec in specifics[:3]:
                print(f"  - Мощность: {spec.get('PCS_POWER_PS')} л.с., "
                      f"Объём: {spec.get('PCS_CAPACITY_TECH')} куб.см")

        # Тест 6: Двигатели
        if models and models[0].get('PC_ID'):
            pc_id = models[0]['PC_ID']
            print(f"\n🔧 Двигатели для PC_ID={pc_id}:")
            engines = db.find_engines_for_vehicle(pc_id)
            for eng in engines[:5]:
                print(f"  - Код: {eng.get('ENG_CODE')}, "
                      f"Мощность: {eng.get('ENG_POWER_PS_START')} л.с., "
                      f"Объём: {eng.get('ENG_CAPACITY_CCM_START')} куб.см")

        print("\n✅ Тестирование завершено успешно!")

    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()

    finally:
        # Закрываем подключение
        db.disconnect()