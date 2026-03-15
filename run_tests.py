#!/usr/bin/env python3
"""
Главный скрипт для запуска всех тестов ZennoBrowser API
С проверкой доступности API перед запуском
Генерирует отчет в HTML формате
"""
import os
import sys
import pytest
import datetime
import requests
from config.settings import Config


def check_api_availability():
    """
    Проверяет доступность API ZennoBrowser перед запуском тестов
    Возвращает True если API доступен, иначе False
    """
    print("\n" + "=" * 60)
    print("🔍 ПРОВЕРКА ДОСТУПНОСТИ API")
    print("=" * 60)

    # Проверка 1: Доступен ли хост
    try:
        response = requests.get(
            f"{Config.BASE_URL}/v1/workspaces",
            headers={"Api-Token": Config.API_TOKEN},
            timeout=5
        )

        if response.status_code == 200:
            print(f"✅ API доступен по адресу: {Config.BASE_URL}")
            print(f"✅ Токен авторизации работает")

            # Дополнительно выводим информацию о workspace
            data = response.json()
            print(f"📊 Найдено workspaces: {data.get('totalCount', 0)}")
            if data.get('items'):
                print(f"📌 Первый workspace ID: {data['items'][0].get('workspaceId')}")

            return True

        elif response.status_code == 401 or response.status_code == 403:
            print(f"❌ ОШИБКА АВТОРИЗАЦИИ: Код {response.status_code}")
            print(f"   Проверьте правильность API токена в config/settings.py")
            print(f"   Текущий токен: {Config.API_TOKEN[:10]}...")
            return False
        else:
            print(f"❌ НЕОЖИДАННЫЙ ОТВЕТ: Код {response.status_code}")
            print(f"   Тело ответа: {response.text[:200]}")
            return False

    except requests.exceptions.ConnectionError:
        print(f"❌ ОШИБКА ПОДКЛЮЧЕНИЯ: Не удалось подключиться к {Config.BASE_URL}")
        print(f"   Убедитесь, что:")
        print(f"   1. ZennoBrowser запущен")
        print(f"   2. API сервер активен (порт 8160)")
        print(f"   3. Нет блокировки файерволом")
        return False

    except requests.exceptions.Timeout:
        print(f"❌ ТАЙМАУТ: Сервер не ответил за 5 секунд")
        return False

    except Exception as e:
        print(f"❌ НЕИЗВЕСТНАЯ ОШИБКА: {str(e)}")
        return False


def get_test_summary():
    """
    Возвращает сводку по тестовым файлам
    """
    test_files = [
        ("test_01_workspaces.py", "Workspaces", "Получение и фильтрация"),
        ("test_02_profile_folders.py", "Profile Folders", "CRUD папок профилей"),
        ("test_03_profiles.py", "Profiles", "Создание/редактирование профилей"),
        ("test_04_profiles_bulk.py", "Profiles Bulk", "Массовые операции с профилями"),
        ("test_05_profiles_cookies.py", "Cookies", "Экспорт/импорт cookies"),
        ("test_06_proxies.py", "Proxies", "Управление прокси"),
        ("test_07_proxy_folders.py", "Proxy Folders", "Папки прокси"),
        ("test_08_browser_instances.py", "Browser Instances", "Запуск/остановка браузеров"),
        ("test_09_browser_instances_bulk.py", "Browser Instances Bulk", "Массовый запуск"),
        ("test_10_threads.py", "Threads", "Управление потоками"),
        ("test_11_threads_bulk.py", "Threads Bulk", "Массовые операции с потоками"),
    ]

    print("\n📋 ПЛАН ТЕСТИРОВАНИЯ:")
    print("-" * 60)
    for i, (filename, name, desc) in enumerate(test_files, 1):
        print(f"  {i:2d}. {name:20} - {desc}")
    print("-" * 60)


def run_tests():
    """Запускает все тесты и генерирует отчет"""

    # Создаем папку для отчетов, если её нет
    if not os.path.exists(Config.REPORTS_DIR):
        os.makedirs(Config.REPORTS_DIR)

    # Генерируем имя файла с отчетом
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    report_file = os.path.join(Config.REPORTS_DIR, f"zenno_api_test_report_{timestamp}.html")

    print("\n" + "=" * 60)
    print("🚀 ЗАПУСК ТЕСТОВ ZENNOBROWSER API")
    print("=" * 60)
    print(f"📅 Дата и время: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"🔧 Базовый URL: {Config.BASE_URL}")
    print(f"🔑 Workspace ID по умолчанию: {Config.TEST_WORKSPACE_ID}")

    # Проверяем доступность API перед запуском
    if not check_api_availability():
        print("\n❌ КРИТИЧЕСКАЯ ОШИБКА: API недоступен. Тесты прерваны.")
        print("   Исправьте проблему и запустите снова.")
        return 1

    # Показываем план тестирования
    get_test_summary()

    print(f"\n📁 Отчет будет сохранен в: {report_file}")
    print("=" * 60 + "\n")

    # Формируем параметры для pytest
    pytest_args = [
        "tests",  # директория с тестами
        "-v",  # подробный вывод
        f"--html={report_file}",  # отчет в HTML
        "--self-contained-html",  # самодостаточный HTML
        "--maxfail=5",  # останавливаться после 5 ошибок
        "--tb=short",  # короткий traceback
    ]

    # Добавляем параллельный запуск, если установлен pytest-xdist
    try:
        import xdist
        pytest_args.append("-n=auto")  # автоматическое определение числа ядер
        print("⚡ Параллельный запуск: ВКЛ")
    except ImportError:
        print("⚡ Параллельный запуск: ВЫКЛ (опционально)")

    # Запускаем тесты
    print("▶️ Запуск тестов...\n")
    result = pytest.main(pytest_args)

    # Выводим итоги
    print("\n" + "=" * 60)
    if result == 0:
        print("✅ ВСЕ ТЕСТЫ ПРОЙДЕНЫ УСПЕШНО")
    else:
        print(f"❌ ТЕСТЫ ЗАВЕРШИЛИСЬ С ОШИБКАМИ (код: {result})")
    print(f"📊 Подробный отчет: {report_file}")
    print("=" * 60)

    return result


# ⚠️⚠️⚠️ САМОЕ ГЛАВНОЕ - ВЫЗОВ ФУНКЦИИ ⚠️⚠️⚠️
if __name__ == "__main__":
    print("🔵 Запуск тестового фреймворка ZennoBrowser API...")
    exit_code = run_tests()
    print(f"🔵 Тесты завершены с кодом: {exit_code}")
    sys.exit(exit_code)