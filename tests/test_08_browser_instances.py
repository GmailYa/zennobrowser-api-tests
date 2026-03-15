"""
Тесты для /v1/browser_instances эндпоинта
Проверяет:
- Получение списка запущенных браузеров
- Запуск браузера для профиля
- Остановку браузера
- Негативные сценарии
"""
import pytest
import time
from core.api_client import ApiClient
from core.assertions import ApiAssertions
from core.test_data import TestDataGenerator
from config.settings import Config


class TestBrowserInstances:
    """Тестирование управления браузерами"""

    def setup_method(self):
        """Подготовка перед каждым тестом"""
        self.client = ApiClient()
        self.assertions = ApiAssertions()
        self.test_data = TestDataGenerator()
        self.workspace_id = Config.TEST_WORKSPACE_ID
        self.created_profiles = []
        self.test_profile_id = None

    def teardown_method(self):
        """Очистка после каждого теста"""
        # Останавливаем все запущенные браузеры
        try:
            instances = self.client.get("/v1/browser_instances", params={
                "workspaceId": self.workspace_id
            })

            for instance in instances['items']:
                try:
                    self.client.delete(f"/v1/browser_instances/{instance['profileId']}", params={
                        "workspaceId": self.workspace_id
                    })
                except:
                    pass
        except:
            pass

        # Удаляем созданные профили
        for profile_id in self.created_profiles:
            try:
                self.client.delete(f"/v1/profiles/{profile_id}", params={
                    "workspaceId": self.workspace_id
                })
            except:
                pass

    # ========== ТЕСТЫ ПОЛУЧЕНИЯ СПИСКА ==========

    def test_get_browser_instances_default(self):
        """Позитивный тест: получение списка запущенных браузеров"""
        response = self.client.get("/v1/browser_instances", params={
            "workspaceId": self.workspace_id
        })

        self.assertions.assert_pagination_response(response)

        for item in response['items']:
            assert 'profileId' in item
            assert 'processId' in item
            assert 'connectionString' in item
            self.assertions.assert_uuid_format(item['profileId'])

    def test_get_instances_filter_by_profile(self):
        """Позитивный тест: фильтрация по профилю"""
        # Создаем и запускаем профиль
        profile_id = self._create_and_start_profile()

        # Фильтруем по profileId
        response = self.client.get("/v1/browser_instances", params={
            "workspaceId": self.workspace_id,
            "profileId": profile_id
        })

        assert response['totalCount'] >= 1
        for item in response['items']:
            assert item['profileId'] == profile_id

    def test_get_instances_filter_by_process(self):
        """Позитивный тест: фильтрация по processId"""
        # Сначала получаем список запущенных
        instances = self.client.get("/v1/browser_instances", params={
            "workspaceId": self.workspace_id
        })

        if instances['items']:
            process_id = instances['items'][0]['processId']

            # Фильтруем по processId
            response = self.client.get("/v1/browser_instances", params={
                "workspaceId": self.workspace_id,
                "processId": process_id
            })

            for item in response['items']:
                assert item['processId'] == process_id

    def test_sort_instances(self):
        """Позитивный тест: сортировка экземпляров"""
        # Сортируем по processId
        response = self.client.get("/v1/browser_instances", params={
            "workspaceId": self.workspace_id,
            "sorting": "ProcessId",
            "total": 10
        })

        process_ids = [item['processId'] for item in response['items']]
        assert process_ids == sorted(process_ids), "Should be sorted by processId"

    # ========== ТЕСТЫ ЗАПУСКА ==========

    def test_start_browser(self):
        """Позитивный тест: запуск браузера для профиля"""
        # Создаем профиль
        profile_id = self._create_test_profile()

        # Запускаем браузер
        result = self.client.post("/v1/browser_instances/create", params={
            "profileId": profile_id,
            "workspaceId": self.workspace_id
        })

        assert result is not None
        assert 'profileId' in result
        assert 'processId' in result
        assert 'connectionString' in result
        assert result['profileId'] == profile_id

        # Даем время браузеру запуститься
        time.sleep(3)

        # Проверяем, что он действительно запущен
        instances = self.client.get("/v1/browser_instances", params={
            "workspaceId": self.workspace_id,
            "profileId": profile_id
        })

        assert instances['totalCount'] >= 1

    def test_start_browser_with_desktop_name(self):
        """Позитивный тест: запуск с указанием desktopName"""
        profile_id = self._create_test_profile()

        result = self.client.post("/v1/browser_instances/create", params={
            "profileId": profile_id,
            "workspaceId": self.workspace_id,
            "desktopName": "Default"
        })

        assert result is not None
        assert result['profileId'] == profile_id

    def test_start_browser_with_thread_token(self):
        """Позитивный тест: запуск с threadToken"""
        # Сначала создаем поток
        thread = self.client.post("/v1/threads/create", params={
            "workspaceId": self.workspace_id
        })

        thread_token = thread['threadToken']

        profile_id = self._create_test_profile()
        result = self.client.post("/v1/browser_instances/create", params={
            "profileId": profile_id,
            "workspaceId": self.workspace_id,
            "threadToken": thread_token
        })

        assert result is not None
        assert result['profileId'] == profile_id

    # ========== НЕГАТИВНЫЕ ТЕСТЫ ЗАПУСКА ==========

    def test_start_browser_without_profile_id(self):
        """Негативный тест: запуск без profileId"""
        with pytest.raises(AssertionError):
            self.client.post("/v1/browser_instances/create", params={
                "workspaceId": self.workspace_id
                # profileId отсутствует
            })

    def test_start_browser_invalid_profile(self):
        """Негативный тест: запуск с несуществующим профилем"""
        fake_profile_id = self.test_data.random_uuid()

        with pytest.raises(AssertionError):
            self.client.post("/v1/browser_instances/create", params={
                "profileId": fake_profile_id,
                "workspaceId": self.workspace_id
            })

    def test_start_browser_already_running(self):
        """Негативный тест: повторный запуск уже запущенного профиля"""
        profile_id = self._create_and_start_profile()

        # Пытаемся запустить снова
        with pytest.raises(AssertionError):
            self.client.post("/v1/browser_instances/create", params={
                "profileId": profile_id,
                "workspaceId": self.workspace_id
            })

    def test_start_browser_invalid_thread_token(self):
        """Негативный тест: запуск с невалидным threadToken"""
        profile_id = self._create_test_profile()
        fake_token = "invalid_token_123"

        with pytest.raises(AssertionError):
            self.client.post("/v1/browser_instances/create", params={
                "profileId": profile_id,
                "workspaceId": self.workspace_id,
                "threadToken": fake_token
            })

    # ========== ТЕСТЫ ОСТАНОВКИ ==========

    def test_stop_browser(self):
        """Позитивный тест: остановка браузера"""
        profile_id = self._create_and_start_profile()

        # Даем браузеру поработать
        time.sleep(2)

        # Останавливаем
        result = self.client.delete(f"/v1/browser_instances/{profile_id}", params={
            "workspaceId": self.workspace_id
        })

        assert result is True

        # Проверяем, что браузер остановлен
        time.sleep(1)
        instances = self.client.get("/v1/browser_instances", params={
            "workspaceId": self.workspace_id,
            "profileId": profile_id
        })

        assert instances['totalCount'] == 0

    def test_stop_already_stopped_browser(self):
        """Негативный тест: остановка уже остановленного браузера"""
        profile_id = self._create_and_start_profile()

        # Останавливаем
        self.client.delete(f"/v1/browser_instances/{profile_id}", params={
            "workspaceId": self.workspace_id
        })

        # Пытаемся остановить снова
        with pytest.raises(AssertionError):
            self.client.delete(f"/v1/browser_instances/{profile_id}", params={
                "workspaceId": self.workspace_id
            })

    def test_stop_nonexistent_profile(self):
        """Негативный тест: остановка браузера для несуществующего профиля"""
        fake_profile_id = self.test_data.random_uuid()

        with pytest.raises(AssertionError):
            self.client.delete(f"/v1/browser_instances/{fake_profile_id}", params={
                "workspaceId": self.workspace_id
            })

    def test_stop_without_workspace(self):
        """Негативный тест: остановка без workspaceId"""
        profile_id = self._create_and_start_profile()

        with pytest.raises(AssertionError):
            self.client.delete(f"/v1/browser_instances/{profile_id}")
            # нет params

    # ========== ТЕСТЫ ПОВЕДЕНИЯ ==========

    def test_browser_lifecycle(self):
        """Интеграционный тест: полный жизненный цикл браузера"""
        # Создаем профиль
        profile_id = self._create_test_profile()

        # Запускаем
        start_result = self.client.post("/v1/browser_instances/create", params={
            "profileId": profile_id,
            "workspaceId": self.workspace_id
        })
        assert start_result is not None
        process_id = start_result['processId']

        time.sleep(3)

        # Проверяем в списке
        instances = self.client.get("/v1/browser_instances", params={
            "workspaceId": self.workspace_id
        })

        found = False
        for inst in instances['items']:
            if inst['profileId'] == profile_id:
                found = True
                assert inst['processId'] == process_id
                break
        assert found, "Browser not found in instances list"

        # Останавливаем
        self.client.delete(f"/v1/browser_instances/{profile_id}", params={
            "workspaceId": self.workspace_id
        })

        time.sleep(1)

        # Проверяем, что нет в списке
        instances_after = self.client.get("/v1/browser_instances", params={
            "workspaceId": self.workspace_id
        })

        for inst in instances_after['items']:
            assert inst['profileId'] != profile_id, "Browser should be stopped"

    # ========== ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ ==========

    def _create_test_profile(self):
        """Создание тестового профиля"""
        profile_name = f"TEST_Browser_{self.test_data.random_string(8)}"
        profile_id = self.client.post("/v1/profiles/create", params={
            "name": profile_name,
            "workspaceId": self.workspace_id,
            "screen": "1920x1080",
            "language": "en-US"
        })
        self.created_profiles.append(profile_id)
        return profile_id

    def _create_and_start_profile(self):
        """Создание и запуск профиля"""
        profile_id = self._create_test_profile()

        self.client.post("/v1/browser_instances/create", params={
            "profileId": profile_id,
            "workspaceId": self.workspace_id
        })

        # Ждем запуска
        time.sleep(3)
        return profile_id