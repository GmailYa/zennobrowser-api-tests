"""
Тесты для массовых операций с профилями (/v1/profiles/create_bulk, /v1/profiles/delete_bulk)
Проверяет:
- Массовое создание профилей
- Массовое удаление профилей
- Различные комбинации параметров при массовом создании
- Граничные значения count
"""
import pytest
from core.api_client import ApiClient
from core.assertions import ApiAssertions
from core.test_data import TestDataGenerator
from config.settings import Config


class TestProfilesBulk:
    """Тестирование массовых операций с профилями"""

    def setup_method(self):
        """Подготовка перед каждым тестом"""
        self.client = ApiClient()
        self.assertions = ApiAssertions()
        self.test_data = TestDataGenerator()
        self.workspace_id = Config.TEST_WORKSPACE_ID
        self.created_profiles = []

    def teardown_method(self):
        """Очистка после каждого теста"""
        if self.created_profiles:
            try:
                self.client.delete("/v1/profiles/delete_bulk",
                                   params={"workspaceId": self.workspace_id},
                                   data=json.dumps(self.created_profiles),
                                   is_json=True)
            except:
                pass

    # ========== ПОЗИТИВНЫЕ ТЕСТЫ МАССОВОГО СОЗДАНИЯ ==========

    def test_create_bulk_2_profiles(self):
        """Позитивный тест: создание 2 профилей массово"""
        count = 2
        base_name = f"TEST_Bulk_{self.test_data.random_string(5)}"

        profile_ids = self.client.post("/v1/profiles/create_bulk", params={
            "count": count,
            "workspaceId": self.workspace_id,
            "name": base_name,
            "language": "en-US"
        })

        assert isinstance(profile_ids, list), "Should return list of IDs"
        assert len(profile_ids) == count, f"Should create {count} profiles"

        for profile_id in profile_ids:
            self.assertions.assert_uuid_format(profile_id)
            self.created_profiles.append(profile_id)

        # Проверяем, что все профили создались
        time.sleep(1)
        for profile_id in profile_ids:
            response = self.client.get("/v1/profiles", params={
                "workspaceId": self.workspace_id,
                "id": profile_id
            })
            assert response['totalCount'] == 1, f"Profile {profile_id} not found"

    def test_create_bulk_5_profiles(self):
        """Позитивный тест: создание 5 профилей массово"""
        count = 5
        profile_ids = self.client.post("/v1/profiles/create_bulk", params={
            "count": count,
            "workspaceId": self.workspace_id,
            "screen": "1920x1080",
            "cpu": "4/8",
            "memory": "8"
        })

        assert len(profile_ids) == count
        self.created_profiles.extend(profile_ids)

    def test_create_bulk_10_profiles(self):
        """Позитивный тест: создание 10 профилей массово (проверка лимитов)"""
        count = 10
        profile_ids = self.client.post("/v1/profiles/create_bulk", params={
            "count": count,
            "workspaceId": self.workspace_id,
            "tags": "bulk test automation"
        })

        assert len(profile_ids) == count
        self.created_profiles.extend(profile_ids)

    @pytest.mark.parametrize("screen", [
        "1024x768", "1366x768", "1920x1080", "2560x1440"
    ])
    def test_create_bulk_with_different_screens(self, screen):
        """Параметризованный тест: массовое создание с разными разрешениями"""
        count = 2
        profile_ids = self.client.post("/v1/profiles/create_bulk", params={
            "count": count,
            "workspaceId": self.workspace_id,
            "screen": screen
        })

        assert len(profile_ids) == count
        self.created_profiles.extend(profile_ids)

    @pytest.mark.parametrize("language", [
        "ru", "en-US", "de", "fr", "es"
    ])
    def test_create_bulk_with_different_languages(self, language):
        """Параметризованный тест: массовое создание с разными языками"""
        count = 2
        profile_ids = self.client.post("/v1/profiles/create_bulk", params={
            "count": count,
            "workspaceId": self.workspace_id,
            "language": language
        })

        assert len(profile_ids) == count
        self.created_profiles.extend(profile_ids)

    def test_create_bulk_with_all_params(self):
        """Позитивный тест: массовое создание со всеми параметрами"""
        count = 3
        profile_ids = self.client.post("/v1/profiles/create_bulk", params={
            "count": count,
            "workspaceId": self.workspace_id,
            "screen": "1920x1080",
            "cpu": "8/16",
            "memory": "16",
            "language": "en-US",
            "geoLocation": "55.7558,37.6173",
            "timeZone": "Europe/Moscow",
            "webGl": "auto",
            "webGpu": "on",
            "webRtc": "Emulate",
            "domRect": "Noise",
            "audio": "on",
            "fonts": "on",
            "battery": "off",
            "plugins": "on",
            "speechVoices": "on",
            "tags": "bulk full params test"
        })

        assert len(profile_ids) == count
        self.created_profiles.extend(profile_ids)

    def test_create_bulk_in_folder(self):
        """Позитивный тест: массовое создание в конкретной папке"""
        # Создаем папку
        folder_name = f"TEST_BulkFolder_{self.test_data.random_string(5)}"
        folder_id = self.client.post("/v1/profile_folders", params={
            "name": folder_name,
            "workspaceId": self.workspace_id
        })

        count = 2
        profile_ids = self.client.post("/v1/profiles/create_bulk", params={
            "count": count,
            "workspaceId": self.workspace_id,
            "folderId": folder_id
        })

        assert len(profile_ids) == count
        self.created_profiles.extend(profile_ids)

        # Проверяем, что все профили в правильной папке
        for profile_id in profile_ids:
            response = self.client.get("/v1/profiles", params={
                "workspaceId": self.workspace_id,
                "id": profile_id
            })
            assert response['items'][0]['folderId'] == folder_id

    def test_create_bulk_with_proxy(self):
        """Позитивный тест: массовое создание с прокси"""
        # Создаем прокси
        proxy_name = f"TEST_BulkProxy_{self.test_data.random_string(5)}"
        proxy_url = self.test_data.proxy_url()

        proxy_id = self.client.post("/v1/proxies/create", params={
            "name": proxy_name,
            "proxyUri": proxy_url,
            "workspaceId": self.workspace_id
        })

        count = 2
        profile_ids = self.client.post("/v1/profiles/create_bulk", params={
            "count": count,
            "workspaceId": self.workspace_id,
            "proxyServerId": proxy_id
        })

        assert len(profile_ids) == count
        self.created_profiles.extend(profile_ids)

    # ========== НЕГАТИВНЫЕ ТЕСТЫ МАССОВОГО СОЗДАНИЯ ==========

    def test_create_bulk_without_count(self):
        """Негативный тест: массовое создание без указания count"""
        with pytest.raises(AssertionError):
            self.client.post("/v1/profiles/create_bulk", params={
                "workspaceId": self.workspace_id
            })

    def test_create_bulk_count_zero(self):
        """Негативный тест: массовое создание с count = 0"""
        with pytest.raises(AssertionError):
            self.client.post("/v1/profiles/create_bulk", params={
                "count": 0,
                "workspaceId": self.workspace_id
            })

    def test_create_bulk_count_negative(self):
        """Негативный тест: массовое создание с отрицательным count"""
        with pytest.raises(AssertionError):
            self.client.post("/v1/profiles/create_bulk", params={
                "count": -5,
                "workspaceId": self.workspace_id
            })

    def test_create_bulk_count_too_large(self):
        """Негативный тест: массовое создание с слишком большим count"""
        with pytest.raises(AssertionError):
            self.client.post("/v1/profiles/create_bulk", params={
                "count": 10000,  # слишком много
                "workspaceId": self.workspace_id
            })

    def test_create_bulk_invalid_folder(self):
        """Негативный тест: массовое создание в несуществующей папке"""
        fake_folder_id = self.test_data.random_uuid()

        with pytest.raises(AssertionError):
            self.client.post("/v1/profiles/create_bulk", params={
                "count": 2,
                "workspaceId": self.workspace_id,
                "folderId": fake_folder_id
            })

    def test_create_bulk_invalid_proxy(self):
        """Негативный тест: массовое создание с несуществующим прокси"""
        fake_proxy_id = self.test_data.random_uuid()

        with pytest.raises(AssertionError):
            self.client.post("/v1/profiles/create_bulk", params={
                "count": 2,
                "workspaceId": self.workspace_id,
                "proxyServerId": fake_proxy_id
            })

    def test_create_bulk_invalid_screen(self):
        """Негативный тест: массовое создание с невалидным разрешением"""
        with pytest.raises(AssertionError):
            self.client.post("/v1/profiles/create_bulk", params={
                "count": 2,
                "workspaceId": self.workspace_id,
                "screen": "invalid_resolution"
            })

    # ========== ТЕСТЫ МАССОВОГО УДАЛЕНИЯ ==========

    def test_delete_bulk_2_profiles(self):
        """Позитивный тест: массовое удаление 2 профилей"""
        # Создаем 2 профиля для удаления
        profile_ids = []
        for i in range(2):
            profile_id = self._create_test_profile()
            profile_ids.append(profile_id)

        # Удаляем массово
        result = self.client.delete("/v1/profiles/delete_bulk",
                                    params={"workspaceId": self.workspace_id},
                                    data=json.dumps(profile_ids),
                                    is_json=True)

        assert result is True

        # Проверяем, что профили удалены
        time.sleep(1)
        for profile_id in profile_ids:
            response = self.client.get("/v1/profiles", params={
                "workspaceId": self.workspace_id,
                "id": profile_id
            })
            assert response['totalCount'] == 0, f"Profile {profile_id} should be deleted"

            # Убираем из списка created_profiles
            if profile_id in self.created_profiles:
                self.created_profiles.remove(profile_id)

    def test_delete_bulk_5_profiles(self):
        """Позитивный тест: массовое удаление 5 профилей"""
        profile_ids = []
        for i in range(5):
            profile_id = self._create_test_profile()
            profile_ids.append(profile_id)

        result = self.client.delete("/v1/profiles/delete_bulk",
                                    params={"workspaceId": self.workspace_id},
                                    data=json.dumps(profile_ids),
                                    is_json=True)

        assert result is True

        for profile_id in profile_ids:
            if profile_id in self.created_profiles:
                self.created_profiles.remove(profile_id)

    def test_delete_bulk_empty_list(self):
        """Негативный тест: массовое удаление с пустым списком"""
        result = self.client.delete("/v1/profiles/delete_bulk",
                                    params={"workspaceId": self.workspace_id},
                                    data=json.dumps([]),
                                    is_json=True)

        # Должно быть успешно (ничего не удалять)
        assert result is True

    def test_delete_bulk_invalid_uuids(self):
        """Негативный тест: массовое удаление с невалидными UUID"""
        invalid_ids = ["not-a-uuid", "123", "invalid"]

        with pytest.raises(AssertionError):
            self.client.delete("/v1/profiles/delete_bulk",
                               params={"workspaceId": self.workspace_id},
                               data=json.dumps(invalid_ids),
                               is_json=True)

    def test_delete_bulk_mixed_valid_invalid(self):
        """Негативный тест: массовое удаление со смешанными ID"""
        valid_id = self._create_test_profile()
        invalid_id = "not-a-uuid"

        with pytest.raises(AssertionError):
            self.client.delete("/v1/profiles/delete_bulk",
                               params={"workspaceId": self.workspace_id},
                               data=json.dumps([valid_id, invalid_id]),
                               is_json=True)

    # ========== ТЕСТЫ КОМБИНАЦИЙ ==========

    def test_create_then_delete_bulk(self):
        """Интеграционный тест: массовое создание, затем массовое удаление"""
        # Создаем
        count = 3
        profile_ids = self.client.post("/v1/profiles/create_bulk", params={
            "count": count,
            "workspaceId": self.workspace_id,
            "tags": "bulk lifecycle test"
        })

        assert len(profile_ids) == count

        # Удаляем
        result = self.client.delete("/v1/profiles/delete_bulk",
                                    params={"workspaceId": self.workspace_id},
                                    data=json.dumps(profile_ids),
                                    is_json=True)

        assert result is True

        # Проверяем
        for profile_id in profile_ids:
            response = self.client.get("/v1/profiles", params={
                "workspaceId": self.workspace_id,
                "id": profile_id
            })
            assert response['totalCount'] == 0

    # ========== ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ ==========

    def _create_test_profile(self):
        """Создание тестового профиля"""
        profile_name = f"TEST_BulkDelete_{self.test_data.random_string(8)}"
        profile_id = self.client.post("/v1/profiles/create", params={
            "name": profile_name,
            "workspaceId": self.workspace_id
        })
        self.created_profiles.append(profile_id)
        return profile_id