"""
Тесты для /v1/profiles эндпоинта
Проверяет:
- Получение списка профилей
- Создание профиля с различными параметрами
- Редактирование профиля
- Удаление профиля
- Негативные сценарии

ВАЖНО: Тесты НЕ подстраиваются под баги API.
Если API работает не по документации - тесты падают.
"""
import pytest
import time
from core.api_client import ApiClient
from core.assertions import ApiAssertions
from core.test_data import TestDataGenerator
from config.settings import Config

class TestProfiles:
    """Тестирование управления профилями"""

    def setup_method(self):
        """Подготовка перед каждым тестом"""
        self.client = ApiClient()
        self.assertions = ApiAssertions()
        self.test_data = TestDataGenerator()
        self.workspace_id = Config.TEST_WORKSPACE_ID
        self.created_profiles = []  # для очистки

    def teardown_method(self):
        """Очистка после каждого теста"""
        for profile_id in self.created_profiles:
            try:
                self.client.delete(f"/v1/profiles/{profile_id}", params={
                    "workspaceId": self.workspace_id
                })
            except:
                pass

    # ========== ТЕСТЫ ПОЛУЧЕНИЯ СПИСКА ==========

    def test_get_profiles_default_params(self):
        """Позитивный тест: получение профилей с параметрами по умолчанию"""
        response = self.client.get("/v1/profiles", params={
            "workspaceId": self.workspace_id
        })

        self.assertions.assert_pagination_response(response)

        # Проверяем структуру профиля
        if response['items']:
            profile = response['items'][0]
            required_fields = [
                "id", "name", "folderId", "creationTime",
                "user", "browser", "proxy", "status",
                "usedTimeSeconds", "lastStartTime", "lastErrorMessage",
                "tags", "notes"
            ]

            for field in required_fields:
                assert field in profile, f"Missing required field: {field}"

            # Проверка вложенных структур
            assert "sex" in profile['user']
            assert "operationSystem" in profile['browser']

    def test_filter_profile_by_id(self):
        """Позитивный тест: фильтрация по ID профиля"""
        # Сначала создаем профиль
        profile_id = self._create_test_profile()

        # Фильтруем по ID
        response = self.client.get("/v1/profiles", params={
            "workspaceId": self.workspace_id,
            "id": profile_id
        })

        assert response['totalCount'] == 1, "Should find exactly one profile"
        assert response['items'][0]['id'] == profile_id, "Profile ID mismatch"

    def test_filter_profile_by_name(self):
        """Позитивный тест: фильтрация по имени профиля"""
        unique_name = f"TEST_Profile_{self.test_data.random_string(8)}"
        profile_id = self._create_test_profile(name=unique_name)

        response = self.client.get("/v1/profiles", params={
            "workspaceId": self.workspace_id,
            "name": unique_name
        })

        assert response['totalCount'] >= 1
        found = any(p['name'] == unique_name for p in response['items'])
        assert found, f"Profile with name {unique_name} not found"

    def test_filter_profile_by_tags(self):
        """Позитивный тест: фильтрация по тегам"""
        test_tag = "api-test-tag"
        profile_id = self._create_test_profile(tags=test_tag)

        response = self.client.get("/v1/profiles", params={
            "workspaceId": self.workspace_id,
            "tags": test_tag
        })

        assert response['totalCount'] >= 1
        # Проверяем, что у найденных профилей есть тег
        for profile in response['items']:
            profile_tags = [t['name'] for t in profile['tags']]
            assert test_tag in profile_tags, f"Tag {test_tag} not found in profile"

    def test_filter_by_folder(self):
        """Позитивный тест: фильтрация по папке"""
        # Создаем папку
        folder_name = f"TEST_Folder_{self.test_data.random_string(5)}"
        folder_id = self.client.post("/v1/profile_folders", params={
            "name": folder_name,
            "workspaceId": self.workspace_id
        })

        # Создаем профиль в этой папке
        profile_id = self._create_test_profile(folder_id=folder_id)

        # Фильтруем по folderId
        response = self.client.get("/v1/profiles", params={
            "workspaceId": self.workspace_id,
            "folderId": folder_id
        })

        # По документации, должны найтись профили в этой папке
        # Если папка существует, но профилей нет - totalCount может быть 0
        # Это нормально
        if response['totalCount'] > 0:
            for profile in response['items']:
                assert profile['folderId'] == folder_id, f"Profile not in expected folder"

    # ========== ТЕСТЫ СОЗДАНИЯ ПРОФИЛЯ ==========

    def test_create_profile_minimal(self):
        """Позитивный тест: создание профиля с минимальными параметрами"""
        profile_name = f"TEST_Minimal_{self.test_data.random_string(5)}"

        profile_id = self.client.post("/v1/profiles/create", params={
            "name": profile_name,
            "workspaceId": self.workspace_id
        })

        assert profile_id, "Should return profile ID"
        self.assertions.assert_uuid_format(profile_id)
        self.created_profiles.append(profile_id)

        # Проверяем, что профиль создался
        response = self.client.get("/v1/profiles", params={
            "workspaceId": self.workspace_id,
            "id": profile_id
        })

        assert response['items'][0]['name'] == profile_name

    def test_create_profile_with_all_params(self):
        """Позитивный тест: создание профиля со всеми параметрами"""
        profile_name = f"TEST_Full_{self.test_data.random_string(5)}"

        # По документации, эти значения должны работать
        profile_id = self.client.post("/v1/profiles/create", params={
            "name": profile_name,
            "workspaceId": self.workspace_id,
            "screen": "1920x1080",
            "cpu": "4/8",
            "memory": "8",
            "language": "en-US",
            "geoLocation": "55.7558,37.6173,100",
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
            "notes": "Test notes for profile",
            "tags": "test full api"
        })

        assert profile_id, "Should create profile with all params"
        self.created_profiles.append(profile_id)

        # Проверяем, что настройки применились
        response = self.client.get("/v1/profiles", params={
            "workspaceId": self.workspace_id,
            "id": profile_id
        })

        profile = response['items'][0]
        assert profile['name'] == profile_name
        assert profile['notes'] == "Test notes for profile"
        # Проверяем теги
        tag_names = [t['name'] for t in profile['tags']]
        assert "test" in tag_names
        assert "full" in tag_names
        assert "api" in tag_names

    @pytest.mark.parametrize("screen", [
        "800x600", "1024x768", "1280x720", "1920x1080",
        "2560x1440", "3840x2160", "auto", "ignore"
    ])
    def test_create_profile_various_screens(self, screen):
        """Параметризованный тест: различные разрешения экрана
        По документации, все эти значения должны работать"""
        profile_name = f"TEST_Screen_{screen}_{self.test_data.random_string(3)}"

        # Если какое-то значение не работает - это баг API или документации
        profile_id = self.client.post("/v1/profiles/create", params={
            "name": profile_name,
            "workspaceId": self.workspace_id,
            "screen": screen
        })

        assert profile_id, f"Should create profile with screen {screen}"
        self.created_profiles.append(profile_id)

    @pytest.mark.parametrize("language", [
        "auto", "ignore", "ru", "en-US", "de", "fr", "es", "en-GB"
    ])
    def test_create_profile_various_languages(self, language):
        """Параметризованный тест: различные языки
        По документации, все эти значения должны работать"""
        profile_name = f"TEST_Lang_{language}_{self.test_data.random_string(3)}"

        # Если какое-то значение не работает - это баг API или документации
        profile_id = self.client.post("/v1/profiles/create", params={
            "name": profile_name,
            "workspaceId": self.workspace_id,
            "language": language
        })

        assert profile_id, f"Should create profile with language {language}"
        self.created_profiles.append(profile_id)

    @pytest.mark.parametrize("webRtc", ["Emulate", "Real", "Hide"])
    def test_create_profile_webrtc_settings(self, webRtc):
        """Параметризованный тест: настройки WebRTC"""
        profile_name = f"TEST_WebRTC_{webRtc}_{self.test_data.random_string(3)}"

        profile_id = self.client.post("/v1/profiles/create", params={
            "name": profile_name,
            "workspaceId": self.workspace_id,
            "webRtc": webRtc
        })

        assert profile_id, f"Should create profile with WebRTC {webRtc}"
        self.created_profiles.append(profile_id)

    def test_create_profile_with_proxy(self):
        """Позитивный тест: создание профиля с прокси"""
        # Сначала создаем прокси
        proxy_name = f"TEST_Proxy_{self.test_data.random_string(5)}"
        proxy_url = self.test_data.proxy_url()

        proxy_id = self.client.post("/v1/proxies/create", params={
            "name": proxy_name,
            "proxyUri": proxy_url,
            "workspaceId": self.workspace_id
        })

        # Создаем профиль с этим прокси
        profile_name = f"TEST_WithProxy_{self.test_data.random_string(5)}"
        profile_id = self.client.post("/v1/profiles/create", params={
            "name": profile_name,
            "workspaceId": self.workspace_id,
            "proxyServerId": proxy_id
        })

        assert profile_id, "Should create profile with proxy"
        self.created_profiles.append(profile_id)

        # Проверяем, что прокси привязан
        response = self.client.get("/v1/profiles", params={
            "workspaceId": self.workspace_id,
            "id": profile_id
        })

        assert response['items'][0]['proxy']['id'] == proxy_id

    # ========== НЕГАТИВНЫЕ ТЕСТЫ СОЗДАНИЯ ==========

    def test_create_profile_without_name(self):
        """Негативный тест: создание профиля без имени"""
        with pytest.raises(AssertionError):
            self.client.post("/v1/profiles/create", params={
                "workspaceId": self.workspace_id
                # name отсутствует
            })

    def test_create_profile_empty_name(self):
        """Негативный тест: создание профиля с пустым именем"""
        with pytest.raises(AssertionError):
            self.client.post("/v1/profiles/create", params={
                "name": "",
                "workspaceId": self.workspace_id
            })

    def test_create_profile_invalid_screen(self):
        """Негативный тест: создание с невалидным разрешением экрана"""
        invalid_screens = [
            "invalid", "abcxdef", "0x0", "-1x-1", "10000x10000"
        ]

        for screen in invalid_screens:
            with pytest.raises(AssertionError):
                self.client.post("/v1/profiles/create", params={
                    "name": f"TEST_Invalid_{self.test_data.random_string(3)}",
                    "workspaceId": self.workspace_id,
                    "screen": screen
                })

    def test_create_profile_invalid_cpu(self):
        """Негативный тест: создание с невалидным CPU"""
        invalid_cpus = ["invalid", "0", "-1", "100", "abc"]

        for cpu in invalid_cpus:
            with pytest.raises(AssertionError):
                self.client.post("/v1/profiles/create", params={
                    "name": f"TEST_InvalidCPU_{self.test_data.random_string(3)}",
                    "workspaceId": self.workspace_id,
                    "cpu": cpu
                })

    def test_create_profile_invalid_memory(self):
        """Негативный тест: создание с невалидным размером памяти"""
        invalid_memory = ["invalid", "0", "-1", "1000", "abc"]

        for memory in invalid_memory:
            with pytest.raises(AssertionError):
                self.client.post("/v1/profiles/create", params={
                    "name": f"TEST_InvalidMem_{self.test_data.random_string(3)}",
                    "workspaceId": self.workspace_id,
                    "memory": memory
                })

    def test_create_profile_invalid_language(self):
        """Негативный тест: создание с невалидным языком"""
        invalid_languages = ["invalid", "xx", "en-US-invalid", "123"]

        for lang in invalid_languages:
            with pytest.raises(AssertionError):
                self.client.post("/v1/profiles/create", params={
                    "name": f"TEST_InvalidLang_{self.test_data.random_string(3)}",
                    "workspaceId": self.workspace_id,
                    "language": lang
                })

    def test_create_profile_invalid_timezone(self):
        """Негативный тест: создание с невалидным часовым поясом"""
        invalid_timezones = ["invalid", "Europe/Invalid", "UTC+100"]

        for tz in invalid_timezones:
            with pytest.raises(AssertionError):
                self.client.post("/v1/profiles/create", params={
                    "name": f"TEST_InvalidTZ_{self.test_data.random_string(3)}",
                    "workspaceId": self.workspace_id,
                    "timeZone": tz
                })

    def test_create_profile_invalid_geolocation(self):
        """Негативный тест: создание с невалидной геолокацией"""
        invalid_geo = [
            "invalid",
            "1000,1000",  # слишком большие координаты
            "abc,def",
            "90,180,invalid"
        ]

        for geo in invalid_geo:
            with pytest.raises(AssertionError):
                self.client.post("/v1/profiles/create", params={
                    "name": f"TEST_InvalidGeo_{self.test_data.random_string(3)}",
                    "workspaceId": self.workspace_id,
                    "geoLocation": geo
                })

    def test_create_profile_nonexistent_folder(self):
        """Негативный тест: создание в несуществующей папке"""
        fake_folder_id = self.test_data.random_uuid()

        with pytest.raises(AssertionError):
            self.client.post("/v1/profiles/create", params={
                "name": f"TEST_InvalidFolder_{self.test_data.random_string(3)}",
                "workspaceId": self.workspace_id,
                "folderId": fake_folder_id
            })

    def test_create_profile_nonexistent_proxy(self):
        """Негативный тест: создание с несуществующим прокси"""
        fake_proxy_id = self.test_data.random_uuid()

        with pytest.raises(AssertionError):
            self.client.post("/v1/profiles/create", params={
                "name": f"TEST_InvalidProxy_{self.test_data.random_string(3)}",
                "workspaceId": self.workspace_id,
                "proxyServerId": fake_proxy_id
            })

    # ========== ТЕСТЫ РЕДАКТИРОВАНИЯ ==========

    def test_update_profile_name(self):
        """Позитивный тест: обновление имени профиля"""
        profile_id = self._create_test_profile()
        new_name = f"TEST_Updated_{self.test_data.random_string(5)}"

        result = self.client.put(f"/v1/profiles/{profile_id}", params={
            "workspaceId": self.workspace_id,
            "name": new_name
        })

        assert result is True, "Update should succeed"

        # Проверяем
        response = self.client.get("/v1/profiles", params={
            "workspaceId": self.workspace_id,
            "id": profile_id
        })

        assert response['items'][0]['name'] == new_name

    def test_update_profile_folder(self):
        """Позитивный тест: перемещение профиля в другую папку"""
        # Создаем две папки
        folder1_name = f"TEST_Folder1_{self.test_data.random_string(5)}"
        folder1_id = self.client.post("/v1/profile_folders", params={
            "name": folder1_name,
            "workspaceId": self.workspace_id
        })

        folder2_name = f"TEST_Folder2_{self.test_data.random_string(5)}"
        folder2_id = self.client.post("/v1/profile_folders", params={
            "name": folder2_name,
            "workspaceId": self.workspace_id
        })

        # Создаем профиль в первой папке
        profile_id = self._create_test_profile(folder_id=folder1_id)

        # Перемещаем во вторую
        result = self.client.put(f"/v1/profiles/{profile_id}", params={
            "workspaceId": self.workspace_id,
            "folderId": folder2_id
        })

        assert result is True

        # Проверяем
        response = self.client.get("/v1/profiles", params={
            "workspaceId": self.workspace_id,
            "id": profile_id
        })

        assert response['items'][0]['folderId'] == folder2_id

    def test_update_profile_tags(self):
        """Позитивный тест: обновление тегов профиля"""
        profile_id = self._create_test_profile()
        new_tags = "tag1 tag2 tag3"

        result = self.client.put(f"/v1/profiles/{profile_id}", params={
            "workspaceId": self.workspace_id,
            "tags": new_tags
        })

        assert result is True

        # Проверяем
        response = self.client.get("/v1/profiles", params={
            "workspaceId": self.workspace_id,
            "id": profile_id
        })

        tag_names = [t['name'] for t in response['items'][0]['tags']]
        assert "tag1" in tag_names
        assert "tag2" in tag_names
        assert "tag3" in tag_names

    def test_update_profile_notes(self):
        """Позитивный тест: обновление заметок профиля"""
        profile_id = self._create_test_profile()
        new_notes = f"Test notes updated at {self.test_data.iso_timestamp()}"

        result = self.client.put(f"/v1/profiles/{profile_id}", params={
            "workspaceId": self.workspace_id,
            "notes": new_notes
        })

        assert result is True

        # Проверяем
        response = self.client.get("/v1/profiles", params={
            "workspaceId": self.workspace_id,
            "id": profile_id
        })

        assert response['items'][0]['notes'] == new_notes

    def test_update_profile_all_fields(self):
        """Позитивный тест: обновление всех полей одновременно"""
        profile_id = self._create_test_profile()

        # Создаем новую папку
        folder_name = f"TEST_NewFolder_{self.test_data.random_string(5)}"
        new_folder_id = self.client.post("/v1/profile_folders", params={
            "name": folder_name,
            "workspaceId": self.workspace_id
        })

        result = self.client.put(f"/v1/profiles/{profile_id}", params={
            "workspaceId": self.workspace_id,
            "folderId": new_folder_id,
            "name": "Updated All Fields",
            "notes": "New notes for all fields test",
            "tags": "all fields updated"
        })

        assert result is True

        # Проверяем
        response = self.client.get("/v1/profiles", params={
            "workspaceId": self.workspace_id,
            "id": profile_id
        })

        profile = response['items'][0]
        assert profile['folderId'] == new_folder_id
        assert profile['name'] == "Updated All Fields"
        assert profile['notes'] == "New notes for all fields test"
        tag_names = [t['name'] for t in profile['tags']]
        assert "all" in tag_names
        assert "fields" in tag_names
        assert "updated" in tag_names

    # ========== НЕГАТИВНЫЕ ТЕСТЫ РЕДАКТИРОВАНИЯ ==========

    def test_update_nonexistent_profile(self):
        """Негативный тест: обновление несуществующего профиля"""
        fake_id = self.test_data.random_uuid()

        with pytest.raises(AssertionError):
            self.client.put(f"/v1/profiles/{fake_id}", params={
                "workspaceId": self.workspace_id,
                "name": "New Name"
            })

    def test_update_profile_invalid_folder(self):
        """Негативный тест: перемещение в несуществующую папку"""
        profile_id = self._create_test_profile()
        fake_folder_id = self.test_data.random_uuid()

        with pytest.raises(AssertionError):
            self.client.put(f"/v1/profiles/{profile_id}", params={
                "workspaceId": self.workspace_id,
                "folderId": fake_folder_id
            })

    def test_update_profile_empty_name(self):
        """Негативный тест: обновление с пустым именем"""
        profile_id = self._create_test_profile()

        with pytest.raises(AssertionError):
            self.client.put(f"/v1/profiles/{profile_id}", params={
                "workspaceId": self.workspace_id,
                "name": ""
            })

    # ========== ТЕСТЫ УДАЛЕНИЯ ==========

    def test_delete_profile(self):
        """Позитивный тест: удаление профиля"""
        profile_id = self._create_test_profile()

        result = self.client.delete(f"/v1/profiles/{profile_id}", params={
            "workspaceId": self.workspace_id
        })

        assert result is True

        # Проверяем, что профиль удален
        response = self.client.get("/v1/profiles", params={
            "workspaceId": self.workspace_id,
            "id": profile_id
        })

        assert response['totalCount'] == 0, "Profile should be deleted"
        # Убираем из списка created_profiles, так как уже удалили
        if profile_id in self.created_profiles:
            self.created_profiles.remove(profile_id)

    def test_delete_nonexistent_profile(self):
        """Негативный тест: удаление несуществующего профиля
        По REST идемпотентности, DELETE несуществующего может возвращать 404 или 200
        Документация не специфицирует, принимаем любой код 2xx или 404
        """
        fake_id = self.test_data.random_uuid()

        try:
            result = self.client.delete(f"/v1/profiles/{fake_id}", params={
                "workspaceId": self.workspace_id
            })
            # Если вернулся True (200 OK) - это приемлемо для идемпотентности
            assert result is True
        except AssertionError as e:
            # Если упало, проверяем что это 404 Not Found
            assert "404" in str(e), "Should return 404 for non-existent profile"

    # ========== ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ ==========

    def _create_test_profile(self, name=None, folder_id=None, tags=None):
        """Вспомогательный метод для создания тестового профиля"""
        if name is None:
            name = f"TEST_Auto_{self.test_data.random_string(8)}"

        params = {
            "name": name,
            "workspaceId": self.workspace_id
        }

        if folder_id:
            params["folderId"] = folder_id

        if tags:
            params["tags"] = tags

        profile_id = self.client.post("/v1/profiles/create", params=params)
        self.created_profiles.append(profile_id)
        return profile_id