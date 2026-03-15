"""
Конфигурационный файл для тестирования API ZennoBrowser
"""
import os


class Config:
    """Основные настройки тестового окружения"""

    # Базовые настройки API
    BASE_URL = os.getenv("ZENNO_API_URL", "http://localhost:8160")
    API_TOKEN = os.getenv("ZENNO_API_TOKEN", "FCPwjcKJM6r3npWUs4FlVC38JClwH7Gt")

    # Настройки таймаутов
    DEFAULT_TIMEOUT = 30  # секунд
    LONG_TIMEOUT = 120  # для операций с браузерами

    # Настройки пагинации по умолчанию
    DEFAULT_START = 0
    DEFAULT_TOTAL = 100

    # Тестовые данные
    TEST_WORKSPACE_ID = -1  # рабочая область по умолчанию

    # Настройки отчетов
    REPORTS_DIR = "reports"

    # Флаги для включения/отключения определенных тестов
    RUN_BROWSER_TESTS = True  # требуют больше ресурсов
    RUN_BULK_TESTS = True  # массовые операции

    @classmethod
    def get_headers(cls):
        """Возвращает базовые заголовки для запросов"""
        return {
            "Api-Token": cls.API_TOKEN,
            "User-Agent": "ZennoBrowser-Test-Framework/1.0"
        }