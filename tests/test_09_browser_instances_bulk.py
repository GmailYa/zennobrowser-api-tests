"""
Тесты для массовых операций с браузерами
(/v1/browser_instances/create_bulk, /v1/browser_instances/delete_bulk)
Проверяет:
- Массовый запуск браузеров
- Параметр keepAlive
- Массовую остановку браузеров
- Лимиты и производительность
"""
import pytest
import json
import time
from core.api_client import ApiClient
from core.assertions import ApiAssertions
from core.test_data import TestDataGenerator
from config.settings import Config


class TestBrowserInstancesBulk:
    """Тестирование массовых операций с браузерами"""

    def setup_method(self):
        """Подготовка перед каждым тестом"""
        self.client = ApiClient()
        self.assertions = ApiAssertions()
        self.test_data = TestDataGenerator()
        self.workspace_id = Config.TEST_WORKSPACE_ID
        self.created_profiles = []

    def teardown_method(self):
        """Очистка после каждого теста"""
        # Останавливаем все запущенные браузеры
        try:
            instances = self.client.get("/v1/browser_instances", params={
                "workspaceId": self.workspace_id
            })

            profile_ids = [inst['profileId'] for inst in instances['items']]
            if profile_ids:
                self.client.delete("/v1/browser_instances/delete_bulk",
                                   params={"workspaceId": self.workspace_id},
                                   data=json.dumps(profile_ids),
                                   is_json=True)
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

    # ========== ТЕСТЫ МАССОВОГО ЗАПУСКА ==========

    def test_create_bulk_2_browsers(self):
        """Позитивный тест: массовый запуск 2 браузеров"""
        # Создаем 2 профиля
        profile_ids = self._create_test_profiles(2)

        # Запускаем браузеры
        results = self.client.post("/v1/browser_instances/create_bulk",
                                   params={
                                       "workspaceId": self.workspace_id,
                                       "keepAlive": True
                                   },
                                   data=json.dumps(profile_ids),
                                   is_json=True)

        assert isinstance(results, list), "Should return list of results"
        assert len(results) == 2, "Should return 2 results"

        for result in results:
            assert 'profileId' in result
            assert 'processId' in result
            assert 'connectionString' in result
            assert result['profileId'] in profile_ids

        time.sleep(3)

        # Проверяем, что все запущены
        instances = self.client.get("/v1/browser_instances", params={
            "workspaceId": self.workspace_id
        })

        running_ids = [inst['profileId'] for inst in instances['items']]
        for profile_id in profile_ids:
            assert profile_id in running_ids, f"Profile {profile_id} should be running"

    def test_create_bulk_5_browsers(self):
        """Позитивный тест: массовый запуск 5 браузеров"""
        profile_ids = self._create_test_profiles(5)

        results = self.client.post("/v1/browser_instances/create_bulk",
                                   params={"workspaceId": self.workspace_id},
                                   data=json.dumps(profile_ids),
                                   is_json=True)

        assert len(results) == 5

    def test_create_bulk_with_keepAlive_false(self):
        """Тест: запуск с keepAlive=false"""
        profile_ids = self._create_test_profiles(2)

        results = self.client.post("/v1/browser_instances/create_bulk",
                                   params={
                                       "workspaceId": self.workspace_id,
                                       "keepAlive": False
                                   },
                                   data=json.dumps(profile_ids),
                                   is_json=True)

        assert len(results) == 2

        # Браузеры могут сразу завершиться или работать по-другому
        # Просто проверяем, что запрос прошел успешно

    def test_create_bulk_with_desktop_name(self):
        """Тест: запуск с указанием desktopName"""
        profile_ids = self._create_test_profiles(2)

        results = self.client.post("/v1/browser_instances/create_bulk",
                                   params={
                                       "workspaceId": self.workspace_id,
                                       "desktopName": "Default",
                                       "keepAlive": True
                                   },
                                   data=json.dumps(profile_ids),
                                   is_json=True)

        assert len(results) == 2

    # ========== НЕГАТИВНЫЕ ТЕСТЫ МАССОВОГО ЗАПУСКА ==========

    def test_create_bulk_empty_list(self):
        """Негативный тест: запуск с пустым списком"""
        with pytest.raises(AssertionError):
            self.client.post("/v1/browser_instances/create_bulk",
                             params={"workspaceId": self.workspace_id},
                             data=json.dumps([]),
                             is_json=True)

    def test_create_bulk_invalid_profile_ids(self):
        """Негативный тест: запуск с невалидными ID профилей"""
        invalid_ids = ["not-a-uuid", "12345", "invalid"]

        with pytest.raises(AssertionError):
            self.client.post("/v1/browser_instances/create_bulk",
                             params={"workspaceId": self.workspace_id},
                             data=json.dumps(invalid_ids),
                             is_json=True)

    def test_create_bulk_nonexistent_profiles(self):
        """Негативный тест: запуск с несуществующими профилями"""
        fake_ids = [self.test_data.random_uuid() for _ in range(2)]

        with pytest.raises(AssertionError):
            self.client.post("/v1/browser_instances/create_bulk",
                             params={"workspaceId": self.workspace_id},
                             data=json.dumps(fake_ids),
                             is_json=True)

    def test_create_bulk_mixed_valid_invalid(self):
        """Негативный тест: смешанные валидные и невалидные ID"""
        valid_ids = self._create_test_profiles(1)
        invalid_ids = ["not-a-uuid"]

        mixed_ids = valid_ids + invalid_ids

        with pytest.raises(AssertionError):
            self.client.post("/v1/browser_instances/create_bulk",
                             params={"workspaceId": self.workspace_id},
                             data=json.dumps(mixed_ids),
                             is_json=True)

    def test_create_bulk_already_running(self):
        """Негативный тест: повторный запуск уже запущенных профилей"""
        profile_ids = self._create_test_profiles(2)

        # Запускаем первый раз
        self.client.post("/v1/browser_instances/create_bulk",
                         params={"workspaceId": self.workspace_id},
                         data=json.dumps(profile_ids),
                         is_json=True)

        time.sleep(2)

        # Пытаемся запустить снова
        with pytest.raises(AssertionError):
            self.client.post("/v1/browser_instances/create_bulk",
                             params={"workspaceId": self.workspace_id},
                             data=json.dumps(profile_ids),
                             is_json=True)

    # ========== ТЕСТЫ МАССОВОЙ ОСТАНОВКИ ==========

    def test_delete_bulk_2_browsers(self):
        """Позитивный тест: массовая остановка 2 браузеров"""
        profile_ids = self._create_test_profiles(2)

        # Запускаем
        self.client.post("/v1/browser_instances/create_bulk",
                         params={"workspaceId": self.workspace_id},
                         data=json.dumps(profile_ids),
                         is_json=True)

        time.sleep(2)

        # Останавливаем
        result = self.client.delete("/v1/browser_instances/delete_bulk",
                                    params={"workspaceId": self.workspace_id},
                                    data=json.dumps(profile_ids),
                                    is_json=True)

        assert result is True

        time.sleep(1)

        # Проверяем, что все остановлены
        instances = self.client.get("/v1/browser_instances", params={
            "workspaceId": self.workspace_id
        })

        running_ids = [inst['profileId'] for inst in instances['items']]
        for profile_id in profile_ids:
            assert profile_id not in running_ids, f"Profile {profile_id} should be stopped"

    def test_delete_bulk_5_browsers(self):
        """Позитивный тест: массовая остановка 5 браузеров"""
        profile_ids = self._create_test_profiles(5)

        # Запускаем
        self.client.post("/v1/browser_instances/create_bulk",
                         params={"workspaceId": self.workspace_id},
                         data=json.dumps(profile_ids),
                         is_json=True)

        time.sleep(3)

        # Останавливаем
        result = self.client.delete("/v1/browser_instances/delete_bulk",
                                    params={"workspaceId": self.workspace_id},
                                    data=json.dumps(profile_ids),
                                    is_json=True)

        assert result is True

    # ========== НЕГАТИВНЫЕ ТЕСТЫ МАССОВОЙ ОСТАНОВКИ ==========

    def test_delete_bulk_empty_list(self):
        """Негативный тест: остановка с пустым списком"""
        result = self.client.delete("/v1/browser_instances/delete_bulk",
                                    params={"workspaceId": self.workspace_id},
                                    data=json.dumps([]),
                                    is_json=True)

        # Должно быть успешно (ничего не делать)
        assert result is True

    def test_delete_bulk_nonexistent_profiles(self):
        """Негативный тест: остановка несуществующих профилей"""
        fake_ids = [self.test_data.random_uuid() for _ in range(2)]

        # Должно быть успешно (несуществующие просто игнорируются)
        result = self.client.delete("/v1/browser_instances/delete_bulk",
                                    params={"workspaceId": self.workspace_id},
                                    data=json.dumps(fake_ids),
                                    is_json=True)

        assert result is True

    def test_delete_bulk_not_running(self):
        """Тест: остановка незапущенных профилей"""
        profile_ids = self._create_test_profiles(2)
        # Не запускаем их

        result = self.client.delete("/v1/browser_instances/delete_bulk",
                                    params={"workspaceId": self.workspace_id},
                                    data=json.dumps(profile_ids),
                                    is_json=True)

        # Должно быть успешно (ничего не делаем)
        assert result is True

    # ========== ТЕСТЫ ПРОИЗВОДИТЕЛЬНОСТИ ==========

    def test_create_bulk_performance(self):
        """Тест производительности: запуск 10 браузеров"""
        if not Config.RUN_BULK_TESTS:
            pytest.skip("Bulk tests are disabled")

        profile_ids = self._create_test_profiles(10)

        start_time = time.time()

        results = self.client.post("/v1/browser_instances/create_bulk",
                                   params={"workspaceId": self.workspace_id},
                                   data=json.dumps(profile_ids),
                                   is_json=True)

        end_time = time.time()

        assert len(results) == 10
        execution_time = end_time - start_time
        print(f"\n⏱️  Время запуска 10 браузеров: {execution_time:.2f} секунд")

        # Не должно быть слишком медленно
        assert execution_time < 30, f"Too slow: {execution_time} seconds"

    # ========== ТЕСТЫ ЖИЗНЕННОГО ЦИКЛА ==========

    def test_bulk_lifecycle(self):
        """Интеграционный тест: полный цикл массовых операций"""
        # Создаем профили
        profile_ids = self._create_test_profiles(3)

        # Запускаем
        start_results = self.client.post("/v1/browser_instances/create_bulk",
                                         params={"workspaceId": self.workspace_id},
                                         data=json.dumps(profile_ids),
                                         is_json=True)

        assert len(start_results) == 3

        time.sleep(3)

        # Проверяем, что запущены
        instances = self.client.get("/v1/browser_instances", params={
            "workspaceId": self.workspace_id
        })

        running_ids = [inst['profileId'] for inst in instances['items']]
        for profile_id in profile_ids:
            assert profile_id in running_ids

        # Останавливаем часть
        stop_ids = profile_ids[:2]
        self.client.delete("/v1/browser_instances/delete_bulk",
                           params={"workspaceId": self.workspace_id},
                           data=json.dumps(stop_ids),
                           is_json=True)

        time.sleep(1)

        # Проверяем
        instances = self.client.get("/v1/browser_instances", params={
            "workspaceId": self.workspace_id
        })

        running_ids = [inst['profileId'] for inst in instances['items']]
        for profile_id in stop_ids:
            assert profile_id not in running_ids

        # Последний должен остаться
        remaining = profile_ids[2]
        assert remaining in running_ids

        # Останавливаем последний
        self.client.delete(f"/v1/browser_instances/{remaining}", params={
            "workspaceId": self.workspace_id
        })

    # ========== ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ ==========

    def _create_test_profiles(self, count):
        """Создание нескольких тестовых профилей"""
        profile_ids = []
        for i in range(count):
            profile_name = f"TEST_BulkBrowser_{self.test_data.random_string(8)}_{i}"
            profile_id = self.client.post("/v1/profiles/create", params={
                "name": profile_name,
                "workspaceId": self.workspace_id
            })
            profile_ids.append(profile_id)
            self.created_profiles.append(profile_id)

        return profile_ids