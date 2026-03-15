"""
Генерация тестовых данных
"""
import uuid
import random
from datetime import datetime, timedelta
from faker import Faker

fake = Faker()


class TestDataGenerator:
    """Генератор тестовых данных для всех типов объектов"""

    # Константы для валидных значений
    SCREEN_RESOLUTIONS = [
        "800x600", "1024x768", "1280x720", "1366x768",
        "1440x900", "1600x900", "1920x1080", "2560x1440",
        "3840x2160", "auto", "ignore"
    ]

    CPU_CONFIGS = ["auto", "ignore", "2/4", "4/8", "6/12", "8/16", "16/32"]

    MEMORY_SIZES = ["auto", "ignore", "2", "4", "8", "16", "32", "64", "128"]

    LANGUAGES = [
        "auto", "ignore", "ru", "en-US", "de", "fr", "es", "en-GB",
        "it", "pl", "pt", "zh", "ja", "ko"
    ]

    TIMEZONES = [
        "auto", "ignore", "Europe/Moscow", "Europe/London", "America/New_York",
        "Asia/Tokyo", "Australia/Sydney", "Africa/Cairo"
    ]

    LOCATIONS = ["Local", "Cloud"]

    @staticmethod
    def random_string(length: int = 10) -> str:
        """Генерация случайной строки"""
        return fake.word() + str(random.randint(1000, 9999))

    @staticmethod
    def random_uuid() -> str:
        """Генерация случайного UUID"""
        return str(uuid.uuid4())

    @staticmethod
    def random_email() -> str:
        """Генерация случайного email"""
        return fake.email()

    @staticmethod
    def random_ip() -> str:
        """Генерация случайного IP"""
        return fake.ipv4()

    @staticmethod
    def random_port() -> int:
        """Генерация случайного порта"""
        return random.randint(1024, 65535)

    @staticmethod
    def proxy_url(include_auth: bool = True) -> str:
        """Генерация URL прокси"""
        protocol = random.choice(["http", "https", "socks5"])
        host = TestDataGenerator.random_ip()
        port = TestDataGenerator.random_port()

        if include_auth and random.choice([True, False]):
            login = TestDataGenerator.random_string(6)
            password = TestDataGenerator.random_string(8)
            return f"{protocol}://{login}:{password}@{host}:{port}"

        return f"{protocol}://{host}:{port}"

    @staticmethod
    def geolocation() -> str:
        """Генерация геолокации"""
        # Формат: latitude,longitude,accuracy
        lat = round(random.uniform(-90, 90), 6)
        lon = round(random.uniform(-180, 180), 6)
        acc = round(random.uniform(10, 1000), 2)

        # Иногда генерируем с пропущенными полями
        pattern = random.randint(1, 3)
        if pattern == 1:
            return f"{lat},{lon}"
        elif pattern == 2:
            return f"{lat},{lon},{acc}"
        else:
            return f"{lat},,{acc}"  # пропущена долгота

    @staticmethod
    def tags(count: int = 3) -> str:
        """Генерация тегов"""
        tags = [f"tag{random.randint(1, 100)}" for _ in range(count)]
        return " ".join(tags)

    @staticmethod
    def iso_timestamp() -> str:
        """Генерация ISO timestamp"""
        return datetime.now().isoformat() + "Z"

    # Специфичные для тестов генераторы
    @staticmethod
    def invalid_uuid() -> str:
        """Генерация невалидного UUID"""
        patterns = [
            "invalid",
            "123",
            "not-a-uuid",
            "123e4567-e89b-12d3-a456",  # слишком короткий
            "zzzzzzzz-zzzz-zzzz-zzzz-zzzzzzzzzzzz",  # не hex
            "123e4567-e89b-12d3-a456-42661417400!",  # спецсимвол
        ]
        return random.choice(patterns)

    @staticmethod
    def invalid_screen() -> str:
        """Генерация невалидного разрешения экрана"""
        patterns = [
            "invalid",
            "abcxdef",
            "-1x-1",
            "1000000x1000000",
            "0x0",
            "10x10x10",
            "x",
            ""
        ]
        return random.choice(patterns)

    @staticmethod
    def invalid_memory() -> str:
        """Генерация невалидного размера памяти"""
        patterns = [
            "invalid",
            "-1",
            "0",
            "1000000",
            "abc",
            "1.5",
            "2,5",
            ""
        ]
        return random.choice(patterns)