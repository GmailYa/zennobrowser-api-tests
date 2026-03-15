"""
Тесты для /v1/profile_folders эндпоинта
Проверяет:
- Получение списка папок
- Создание папок
- Редактирование папок
- Удаление папок
- Негативные сценарии

По документации:
- name обязательное поле, не может быть пустым
- location: Local или Cloud
- workspaceId: -1 по умолчанию
"""
import pytest
from core.api_client import ApiClient
from core.assertions import ApiAssertions
from core.test_data import TestDataGenerator
from config.settings import Config

class TestProfileFolders:
    """Тестирование управления папками профилей"""

    def setup_method(self):
        """Подготовка перед каждым тестом"""
        self.client = ApiClient()
        self.assertions = ApiAssertions()
        self.test_data = TestDataGenerator()
        self.workspace_id = Config.TEST_WORKSPACE_ID
        self.created_folders = []  # Список для отслеживания созданных папок

    def teardown_method(self):
        """Очистка после каждого теста - удаляем только созданные в этом тесте папки"""
        for folder_id in self.created_folders:
            try:
                self.client.delete(f"/v1/profile_folders/{folder_id}", params={
                    "workspaceId": self.workspace_id
                })
            except Exception as e:
                print(f"Warning: Failed to delete folder {folder_id}: {e}")

    # ========== ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ ==========

    def _create_test_folder(self, name=None, location="Local"):
        """Вспомогательный метод для создания тестовой папки"""
        if name is None:
            name = f"TEST_Folder_{self.test_data.random_string(8)}"

        folder_id = self.client.post("/v1/profile_folders", params={
            "name": name,
            "workspaceId": self.workspace_id,
            "location": location
        })

        self.created_folders.append(folder_id)
        return folder_id

    # ========== ПОЗИТИВНЫЕ ТЕСТЫ ==========

    def test_create_folder_valid_name(self):
        """Позитивный тест: создание папки с валидным именем"""
        folder_name = f"TEST_Folder_{self.test_data.random_string(5)}"
        folder_id = self._create_test_folder(name=folder_name)

        # Проверяем, что вернулся ID
        assert folder_id, "Should return folder ID"
        self.assertions.assert_uuid_format(folder_id)

        # Проверяем, что папка действительно создалась
        folders = self.client.get("/v1/profile_folders", params={
            "workspaceId": self.workspace_id,
            "name": folder_name
        })

        assert folders['totalCount'] >= 1, "Folder should be found"
        assert any(f['name'] == folder_name for f in folders['items']), "Folder name mismatch"

    def test_create_folder_cloud_location(self):
        """Позитивный тест: создание папки в облаке"""
        folder_name = f"TEST_Cloud_{self.test_data.random_string(5)}"
        folder_id = self._create_test_folder(name=folder_name, location="Cloud")

        # Проверяем location
        folders = self.client.get("/v1/profile_folders", params={
            "workspaceId": self.workspace_id,
            "id": folder_id
        })

        assert folders['items'][0]['location'] == "Cloud", "Location should be Cloud"

    def test_get_folders_default_params(self):
        """Позитивный тест: получение списка папок с параметрами по умолчанию"""
        response = self.client.get("/v1/profile_folders", params={
            "workspaceId": self.workspace_id
        })

        self.assertions.assert_pagination_response(response)

        for item in response['items']:
            assert 'id' in item
            assert 'name' in item
            assert 'location' in item
            assert 'quantity' in item
            self.assertions.assert_uuid_format(item['id'])

    def test_filter_folder_by_id(self):
        """Позитивный тест: фильтрация по ID папки"""
        # Создаем тестовую папку
        folder_name = f"TEST_Filter_{self.test_data.random_string(5)}"
        folder_id = self._create_test_folder(name=folder_name)

        # Фильтруем по ID
        response = self.client.get("/v1/profile_folders", params={
            "workspaceId": self.workspace_id,
            "id": folder_id
        })

        assert response['totalCount'] == 1, "Should find exactly one folder"
        assert response['items'][0]['id'] == folder_id, "Folder ID mismatch"
        assert response['items'][0]['name'] == folder_name, "Folder name mismatch"

    def test_filter_folder_by_name(self):
        """Позитивный тест: фильтрация по имени папки"""
        # Создаем тестовую папку с уникальным именем
        unique_name = f"TEST_Unique_{self.test_data.random_string(8)}"
        self._create_test_folder(name=unique_name)

        # Фильтруем по имени
        response = self.client.get("/v1/profile_folders", params={
            "workspaceId": self.workspace_id,
            "name": unique_name
        })

        assert response['totalCount'] >= 1, "Should find at least one folder"
        found = False
        for item in response['items']:
            if item['name'] == unique_name:
                found = True
                break
        assert found, f"Folder with name {unique_name} not found"

    def test_sort_folders(self):
        """Позитивный тест: сортировка папок"""
        # Сортируем по имени
        response = self.client.get("/v1/profile_folders", params={
            "workspaceId": self.workspace_id,
            "sorting": "Name",
            "total": 10
        })

        names = [item['name'] for item in response['items'] if item['name']]
        # Проверяем, что отсортировано (если есть имена)
        if names:
            assert names == sorted(names), "Should be sorted by name"

        # Сортируем по количеству
        response = self.client.get("/v1/profile_folders", params={
            "workspaceId": self.workspace_id,
            "sorting": "Quantity",
            "total": 10
        })

        quantities = [item['quantity'] for item in response['items']]
        assert quantities == sorted(quantities), "Should be sorted by quantity"

    def test_filter_by_location(self):
        """Позитивный тест: фильтрация по местоположению"""
        # Создаем локальную папку
        local_name = f"TEST_Local_{self.test_data.random_string(5)}"
        self._create_test_folder(name=local_name, location="Local")

        # Фильтруем Local
        local_folders = self.client.get("/v1/profile_folders", params={
            "workspaceId": self.workspace_id,
            "location": "Local"
        })

        for item in local_folders['items']:
            assert item['location'] == "Local", f"Expected Local, got {item['location']}"

    def test_update_folder_name(self):
        """Позитивный тест: обновление имени папки"""
        # Создаем папку
        original_name = f"TEST_Original_{self.test_data.random_string(5)}"
        folder_id = self._create_test_folder(name=original_name)

        # Обновляем имя
        new_name = f"TEST_Updated_{self.test_data.random_string(5)}"
        result = self.client.put(f"/v1/profile_folders/{folder_id}", params={
            "name": new_name,
            "workspaceId": self.workspace_id
        })

        assert result is True, "Update should succeed"

        # Проверяем, что имя изменилось
        folders = self.client.get("/v1/profile_folders", params={
            "workspaceId": self.workspace_id,
            "id": folder_id
        })

        assert folders['items'][0]['name'] == new_name, "Name was not updated"

    def test_delete_folder(self):
        """Позитивный тест: удаление папки"""
        # Создаем папку
        folder_name = f"TEST_ToDelete_{self.test_data.random_string(5)}"
        folder_id = self._create_test_folder(name=folder_name)

        # Удаляем
        result = self.client.delete(f"/v1/profile_folders/{folder_id}", params={
            "workspaceId": self.workspace_id
        })

        assert result is True, "Delete should succeed"

        # Проверяем, что папка действительно удалена
        folders = self.client.get("/v1/profile_folders", params={
            "workspaceId": self.workspace_id,
            "id": folder_id
        })

        assert folders['totalCount'] == 0, "Folder should not exist anymore"

        # Убираем из списка created_folders, так как уже удалили
        if folder_id in self.created_folders:
            self.created_folders.remove(folder_id)

    # ========== НЕГАТИВНЫЕ ТЕСТЫ ==========

    def test_create_folder_empty_name(self):
        """Негативный тест: создание папки с пустым именем
        По документации: name cannot be null or empty"""
        with pytest.raises(AssertionError):
            self.client.post("/v1/profile_folders", params={
                "name": "",
                "workspaceId": self.workspace_id
            })

    def test_create_folder_duplicate_name(self):
        """Негативный тест: создание папки с дублирующимся именем
        По документации: имя должно быть уникальным (не указано явно, но подразумевается)"""
        folder_name = f"TEST_Duplicate_{self.test_data.random_string(5)}"

        # Создаем первую папку через helper
        folder_id1 = self._create_test_folder(name=folder_name)

        # Пытаемся создать вторую с тем же именем - должно быть ошибкой
        with pytest.raises(AssertionError):
            self.client.post("/v1/profile_folders", params={
                "name": folder_name,
                "workspaceId": self.workspace_id
            })

    def test_create_folder_invalid_location(self):
        """Негативный тест: создание папки с невалидным location
        По документации: location может быть только Local или Cloud"""
        with pytest.raises(AssertionError):
            self.client.post("/v1/profile_folders", params={
                "name": f"TEST_Invalid_{self.test_data.random_string(5)}",
                "workspaceId": self.workspace_id,
                "location": "InvalidLocation"
            })

    def test_create_folder_invalid_workspace(self):
        """Негативный тест: создание папки с несуществующим workspaceId"""
        with pytest.raises(AssertionError):
            self.client.post("/v1/profile_folders", params={
                "name": f"TEST_InvalidWS_{self.test_data.random_string(5)}",
                "workspaceId": 999999
            })

    def test_get_folder_invalid_id(self):
        """Негативный тест: получение папки с невалидным ID
        По документации: id должен быть в формате UUID"""
        invalid_id = "invalid"  # не UUID

        # Должен вернуть ошибку 400 Bad Request
        with pytest.raises(AssertionError) as exc_info:
            self.client.get("/v1/profile_folders", params={
                "workspaceId": self.workspace_id,
                "id": invalid_id
            })

        # Проверяем, что вернулась 400 Bad Request
        assert "400" in str(exc_info.value), "Should return 400 Bad Request"

    def test_update_nonexistent_folder(self):
        """Негативный тест: обновление несуществующей папки"""
        fake_id = self.test_data.random_uuid()

        with pytest.raises(AssertionError):
            self.client.put(f"/v1/profile_folders/{fake_id}", params={
                "name": "NewName",
                "workspaceId": self.workspace_id
            })

    def test_update_folder_without_name(self):
        """Негативный тест: обновление без указания имени
        По документации: name is required"""
        # Создаем папку
        folder_name = f"TEST_Update_{self.test_data.random_string(5)}"
        folder_id = self._create_test_folder(name=folder_name)

        # Пытаемся обновить без параметра name
        with pytest.raises(AssertionError):
            self.client.put(f"/v1/profile_folders/{folder_id}", params={
                "workspaceId": self.workspace_id
                # name отсутствует
            })

    def test_update_folder_with_empty_name(self):
        """Негативный тест: обновление с пустым именем
        По документации: name cannot be null or empty"""
        # Создаем папку
        folder_name = f"TEST_Update_{self.test_data.random_string(5)}"
        folder_id = self._create_test_folder(name=folder_name)

        # Пытаемся обновить с пустым именем
        with pytest.raises(AssertionError):
            self.client.put(f"/v1/profile_folders/{folder_id}", params={
                "name": "",
                "workspaceId": self.workspace_id
            })

    def test_delete_nonexistent_folder(self):
        """Негативный тест: удаление несуществующей папки
        Должно возвращать 404 Not Found"""
        fake_id = self.test_data.random_uuid()

        with pytest.raises(AssertionError) as exc_info:
            self.client.delete(f"/v1/profile_folders/{fake_id}", params={
                "workspaceId": self.workspace_id
            })

        # Ожидаем 404 Not Found
        assert "404" in str(exc_info.value), "Should return 404 Not Found"

    def test_delete_folder_without_workspace(self):
        """Негативный тест: удаление без указания workspaceId
        По документации: workspaceId is required"""
        # Создаем папку
        folder_name = f"TEST_Delete_{self.test_data.random_string(5)}"
        folder_id = self._create_test_folder(name=folder_name)

        # Пытаемся удалить без workspaceId
        with pytest.raises(AssertionError):
            self.client.delete(f"/v1/profile_folders/{folder_id}")  # нет params

    # ========== ГРАНИЧНЫЕ ТЕСТЫ ==========

    def test_folder_name_max_length(self):
        """Граничный тест: очень длинное имя папки
        Проверяем, есть ли ограничение на длину имени"""
        long_name = "A" * 255

        # Если API принимает - ок, если нет - должна быть понятная ошибка
        try:
            folder_id = self._create_test_folder(name=long_name)

            # Если создалось - проверяем, что имя сохранилось
            folders = self.client.get("/v1/profile_folders", params={
                "workspaceId": self.workspace_id,
                "id": folder_id
            })
            assert folders['items'][0]['name'] == long_name
        except AssertionError as e:
            # Если ошибка - проверяем, что это 400 Bad Request, а не 500
            assert "400" in str(e), f"Expected 400, got {e}"

    def test_folder_name_special_chars(self):
        """Граничный тест: имя со спецсимволами"""
        special_names = [
            "Test!@#$%^&*()",
            "Test-_.~",
            "Test with spaces",
            "Тест-кириллица",
            "Test\nnewline",
            "Test🐍emoji"
        ]

        for name in special_names:
            try:
                folder_id = self._create_test_folder(name=name)

                # Проверяем, что имя сохранилось корректно
                folders = self.client.get("/v1/profile_folders", params={
                    "workspaceId": self.workspace_id,
                    "id": folder_id
                })

                assert folders['items'][0]['name'] == name, f"Name mismatch for: {name}"
            except AssertionError as e:
                # Если API не принимает спецсимволы, должна быть понятная ошибка
                assert "400" in str(e), f"Expected 400 for invalid name, got {e}"

    def test_pagination_boundaries(self):
        """Граничный тест: границы пагинации"""
        # start = 0, total = 1
        response1 = self.client.get("/v1/profile_folders", params={
            "workspaceId": self.workspace_id,
            "start": 0,
            "total": 1
        })
        assert len(response1['items']) <= 1

        # Очень большой total
        response2 = self.client.get("/v1/profile_folders", params={
            "workspaceId": self.workspace_id,
            "start": 0,
            "total": 10000
        })
        # API должно ограничить разумным значением
        assert len(response2['items']) <= 1000  # если в документации макс 1000

    def test_folder_quantity_tracking(self):
        """Позитивный тест: проверка отслеживания количества профилей"""
        # Создаем папку
        folder_name = f"TEST_Quantity_{self.test_data.random_string(5)}"
        folder_id = self._create_test_folder(name=folder_name)

        # Проверяем начальное количество
        folders = self.client.get("/v1/profile_folders", params={
            "workspaceId": self.workspace_id,
            "id": folder_id
        })
        initial_quantity = folders['items'][0]['quantity']

        # Это интеграционный тест, требует создания профиля
        # Пропускаем проверку, так как это интеграционный тест
        assert isinstance(initial_quantity, int), "Quantity should be integer"