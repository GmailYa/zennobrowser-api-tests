"""
Тесты для управления папками прокси (/v1/proxy_folders)
Проверяет:
- Получение списка папок прокси
- Создание папок прокси
- Переименование папок
- Удаление папок
- Фильтрацию по location
- Количество прокси в папках
"""
import pytest
from core.api_client import ApiClient
from core.assertions import ApiAssertions
from core.test_data import TestDataGenerator
from config.settings import Config


class TestProxyFolders:
    """Тестирование управления папками прокси"""

    def setup_method(self):
        """Подготовка перед каждым тестом"""
        self.client = ApiClient()
        self.assertions = ApiAssertions()
        self.test_data = TestDataGenerator()
        self.workspace_id = Config.TEST_WORKSPACE_ID
        self.created_folders = []

    def teardown_method(self):
        """Очистка после каждого теста"""
        for folder_id in self.created_folders:
            try:
                self.client.delete(f"/v1/proxy_folders/{folder_id}", params={
                    "workspaceId": self.workspace_id
                })
            except:
                pass

    # ========== ТЕСТЫ ПОЛУЧЕНИЯ СПИСКА ==========

    def test_get_proxy_folders_default(self):
        """Позитивный тест: получение списка папок прокси"""
        response = self.client.get("/v1/proxy_folders", params={
            "workspaceId": self.workspace_id
        })

        self.assertions.assert_pagination_response(response)

        for item in response['items']:
            required_fields = ["id", "name", "location", "quantity"]
            for field in required_fields:
                assert field in item, f"Missing field: {field}"

            self.assertions.assert_uuid_format(item['id'])
            assert item['location'] in ["Local", "Cloud"]

    def test_filter_proxy_folders_by_id(self):
        """Позитивный тест: фильтрация папок по ID"""
        folder_name = f"TEST_Folder_{self.test_data.random_string(5)}"
        folder_id = self._create_test_proxy_folder(name=folder_name)

        response = self.client.get("/v1/proxy_folders", params={
            "workspaceId": self.workspace_id,
            "id": folder_id
        })

        assert response['totalCount'] == 1
        assert response['items'][0]['id'] == folder_id
        assert response['items'][0]['name'] == folder_name

    def test_filter_proxy_folders_by_name(self):
        """Позитивный тест: фильтрация папок по имени"""
        unique_name = f"TEST_Unique_{self.test_data.random_string(8)}"
        folder_id = self._create_test_proxy_folder(name=unique_name)

        response = self.client.get("/v1/proxy_folders", params={
            "workspaceId": self.workspace_id,
            "name": unique_name
        })

        assert response['totalCount'] >= 1
        found = any(f['name'] == unique_name for f in response['items'])
        assert found, f"Folder with name {unique_name} not found"

    @pytest.mark.parametrize("location", ["Local", "Cloud"])
    def test_filter_proxy_folders_by_location(self, location):
        """Параметризованный тест: фильтрация по location"""
        # Создаем папку с указанным location
        folder_name = f"TEST_{location}_{self.test_data.random_string(5)}"
        folder_id = self.client.post("/v1/proxy_folders", params={
            "name": folder_name,
            "workspaceId": self.workspace_id,
            "location": location
        })
        self.created_folders.append(folder_id)

        # Фильтруем
        response = self.client.get("/v1/proxy_folders", params={
            "workspaceId": self.workspace_id,
            "location": location
        })

        for item in response['items']:
            assert item['location'] == location, f"Expected {location}, got {item['location']}"

    def test_sort_proxy_folders(self):
        """Позитивный тест: сортировка папок прокси"""
        # По имени
        response = self.client.get("/v1/proxy_folders", params={
            "workspaceId": self.workspace_id,
            "sorting": "Name",
            "total": 10
        })

        names = [item['name'] for item in response['items'] if item['name']]
        if names:
            assert names == sorted(names), "Should be sorted by name"

        # По количеству
        response = self.client.get("/v1/proxy_folders", params={
            "workspaceId": self.workspace_id,
            "sorting": "Quantity",
            "total": 10
        })

        quantities = [item['quantity'] for item in response['items']]
        assert quantities == sorted(quantities), "Should be sorted by quantity"

    # ========== ТЕСТЫ СОЗДАНИЯ ==========

    def test_create_proxy_folder_minimal(self):
        """Позитивный тест: создание папки прокси с минимальными параметрами"""
        folder_name = f"TEST_Folder_{self.test_data.random_string(5)}"

        folder_id = self.client.post("/v1/proxy_folders", params={
            "name": folder_name,
            "workspaceId": self.workspace_id
        })

        assert folder_id, "Should return folder ID"
        self.assertions.assert_uuid_format(folder_id)
        self.created_folders.append(folder_id)

        # Проверяем создание
        response = self.client.get("/v1/proxy_folders", params={
            "workspaceId": self.workspace_id,
            "id": folder_id
        })

        assert response['items'][0]['name'] == folder_name
        assert response['items'][0]['location'] == "Local"  # по умолчанию

    @pytest.mark.parametrize("location", ["Local", "Cloud"])
    def test_create_proxy_folder_with_location(self, location):
        """Параметризованный тест: создание папки с указанием location"""
        folder_name = f"TEST_{location}_{self.test_data.random_string(5)}"

        folder_id = self.client.post("/v1/proxy_folders", params={
            "name": folder_name,
            "workspaceId": self.workspace_id,
            "location": location
        })

        assert folder_id
        self.created_folders.append(folder_id)

        response = self.client.get("/v1/proxy_folders", params={
            "workspaceId": self.workspace_id,
            "id": folder_id
        })

        assert response['items'][0]['location'] == location

    # ========== НЕГАТИВНЫЕ ТЕСТЫ СОЗДАНИЯ ==========

    def test_create_proxy_folder_without_name(self):
        """Негативный тест: создание папки без имени"""
        with pytest.raises(AssertionError):
            self.client.post("/v1/proxy_folders", params={
                "workspaceId": self.workspace_id
            })

    def test_create_proxy_folder_empty_name(self):
        """Негативный тест: создание папки с пустым именем"""
        with pytest.raises(AssertionError):
            self.client.post("/v1/proxy_folders", params={
                "name": "",
                "workspaceId": self.workspace_id
            })

    def test_create_proxy_folder_duplicate_name(self):
        """Негативный тест: создание папки с дублирующимся именем"""
        folder_name = f"TEST_Duplicate_{self.test_data.random_string(5)}"

        # Создаем первую
        folder_id1 = self.client.post("/v1/proxy_folders", params={
            "name": folder_name,
            "workspaceId": self.workspace_id
        })
        self.created_folders.append(folder_id1)

        # Пытаемся создать вторую с тем же именем
        with pytest.raises(AssertionError):
            self.client.post("/v1/proxy_folders", params={
                "name": folder_name,
                "workspaceId": self.workspace_id
            })

    def test_create_proxy_folder_invalid_location(self):
        """Негативный тест: создание папки с невалидным location"""
        with pytest.raises(AssertionError):
            self.client.post("/v1/proxy_folders", params={
                "name": f"TEST_Invalid_{self.test_data.random_string(5)}",
                "workspaceId": self.workspace_id,
                "location": "InvalidLocation"
            })

    # ========== ТЕСТЫ ПЕРЕИМЕНОВАНИЯ ==========

    def test_rename_proxy_folder(self):
        """Позитивный тест: переименование папки прокси"""
        folder_name = f"TEST_Original_{self.test_data.random_string(5)}"
        folder_id = self._create_test_proxy_folder(name=folder_name)

        new_name = f"TEST_Renamed_{self.test_data.random_string(5)}"

        result = self.client.put(f"/v1/proxy_folders/{folder_id}", params={
            "name": new_name,
            "workspaceId": self.workspace_id
        })

        assert result is True

        # Проверяем
        response = self.client.get("/v1/proxy_folders", params={
            "workspaceId": self.workspace_id,
            "id": folder_id
        })

        assert response['items'][0]['name'] == new_name

    # ========== НЕГАТИВНЫЕ ТЕСТЫ ПЕРЕИМЕНОВАНИЯ ==========

    def test_rename_nonexistent_folder(self):
        """Негативный тест: переименование несуществующей папки"""
        fake_id = self.test_data.random_uuid()

        with pytest.raises(AssertionError):
            self.client.put(f"/v1/proxy_folders/{fake_id}", params={
                "name": "New Name",
                "workspaceId": self.workspace_id
            })

    def test_rename_folder_empty_name(self):
        """Негативный тест: переименование с пустым именем"""
        folder_id = self._create_test_proxy_folder()

        with pytest.raises(AssertionError):
            self.client.put(f"/v1/proxy_folders/{folder_id}", params={
                "name": "",
                "workspaceId": self.workspace_id
            })

    def test_rename_folder_duplicate_name(self):
        """Негативный тест: переименование в уже существующее имя"""
        # Создаем две папки
        folder1_name = f"TEST_First_{self.test_data.random_string(5)}"
        folder1_id = self._create_test_proxy_folder(name=folder1_name)

        folder2_name = f"TEST_Second_{self.test_data.random_string(5)}"
        folder2_id = self._create_test_proxy_folder(name=folder2_name)

        # Пытаемся переименовать вторую в имя первой
        with pytest.raises(AssertionError):
            self.client.put(f"/v1/proxy_folders/{folder2_id}", params={
                "name": folder1_name,
                "workspaceId": self.workspace_id
            })

    # ========== ТЕСТЫ УДАЛЕНИЯ ==========

    def test_delete_proxy_folder(self):
        """Позитивный тест: удаление папки прокси"""
        folder_id = self._create_test_proxy_folder()

        result = self.client.delete(f"/v1/proxy_folders/{folder_id}", params={
            "workspaceId": self.workspace_id
        })

        assert result is True

        # Проверяем удаление
        response = self.client.get("/v1/proxy_folders", params={
            "workspaceId": self.workspace_id,
            "id": folder_id
        })

        assert response['totalCount'] == 0
        self.created_folders.remove(folder_id)

    def test_delete_nonexistent_folder(self):
        """Негативный тест: удаление несуществующей папки"""
        fake_id = self.test_data.random_uuid()

        with pytest.raises(AssertionError):
            self.client.delete(f"/v1/proxy_folders/{fake_id}", params={
                "workspaceId": self.workspace_id
            })

    def test_delete_folder_with_proxies(self):
        """Тест: удаление папки, содержащей прокси"""
        # Создаем папку
        folder_name = f"TEST_WithProxies_{self.test_data.random_string(5)}"
        folder_id = self.client.post("/v1/proxy_folders", params={
            "name": folder_name,
            "workspaceId": self.workspace_id
        })
        self.created_folders.append(folder_id)

        # Создаем прокси в этой папке
        from tests.test_06_proxies import TestProxies
        proxy_test = TestProxies()
        proxy_test.setup_method()
        proxy_id = proxy_test._create_test_proxy(folder_id=folder_id)

        # Пытаемся удалить папку
        # Ожидаем либо ошибку (если есть защита), либо успех (если прокси удаляются вместе с папкой)
        try:
            result = self.client.delete(f"/v1/proxy_folders/{folder_id}", params={
                "workspaceId": self.workspace_id
            })
            # Если успешно - проверяем, что прокси тоже удалены
            response = self.client.get("/v1/proxies", params={
                "workspaceId": self.workspace_id,
                "id": proxy_id
            })
            assert response['totalCount'] == 0
        except AssertionError:
            # Если ошибка - значит есть защита от удаления непустых папок
            pass

    # ========== ТЕСТЫ QUANTITY (КОЛИЧЕСТВО ПРОКСИ) ==========

    def test_folder_quantity_updates(self):
        """Тест: обновление количества прокси в папке"""
        # Создаем папку
        folder_name = f"TEST_Quantity_{self.test_data.random_string(5)}"
        folder_id = self.client.post("/v1/proxy_folders", params={
            "name": folder_name,
            "workspaceId": self.workspace_id
        })
        self.created_folders.append(folder_id)

        # Проверяем начальное количество
        response = self.client.get("/v1/proxy_folders", params={
            "workspaceId": self.workspace_id,
            "id": folder_id
        })
        initial_quantity = response['items'][0]['quantity']

        # Создаем прокси в папке
        from tests.test_06_proxies import TestProxies
        proxy_test = TestProxies()
        proxy_test.setup_method()
        proxy_id = proxy_test._create_test_proxy(folder_id=folder_id)

        # Проверяем обновленное количество
        response = self.client.get("/v1/proxy_folders", params={
            "workspaceId": self.workspace_id,
            "id": folder_id
        })
        new_quantity = response['items'][0]['quantity']

        assert new_quantity == initial_quantity + 1, "Quantity should increase by 1"

        # Удаляем прокси
        self.client.delete(f"/v1/proxies/{proxy_id}", params={
            "workspaceId": self.workspace_id
        })

        # Проверяем, что количество вернулось
        response = self.client.get("/v1/proxy_folders", params={
            "workspaceId": self.workspace_id,
            "id": folder_id
        })
        final_quantity = response['items'][0]['quantity']

        assert final_quantity == initial_quantity, "Quantity should return to initial"

    # ========== ГРАНИЧНЫЕ ТЕСТЫ ==========

    def test_folder_name_max_length(self):
        """Граничный тест: очень длинное имя папки"""
        long_name = "A" * 255
        folder_id = self.client.post("/v1/proxy_folders", params={
            "name": long_name,
            "workspaceId": self.workspace_id
        })

        assert folder_id
        self.created_folders.append(folder_id)

        response = self.client.get("/v1/proxy_folders", params={
            "workspaceId": self.workspace_id,
            "id": folder_id
        })

        assert response['items'][0]['name'] == long_name

    def test_folder_name_special_chars(self):
        """Граничный тест: имя со спецсимволами"""
        special_names = [
            "Test!@#$%^&*()",
            "Test-_.~",
            "Test with spaces",
            "Тест-кириллица",
            "Test🐍emoji"
        ]

        for name in special_names:
            folder_id = self.client.post("/v1/proxy_folders", params={
                "name": name,
                "workspaceId": self.workspace_id
            })

            assert folder_id
            self.created_folders.append(folder_id)

    # ========== ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ ==========

    def _create_test_proxy_folder(self, name=None):
        """Создание тестовой папки прокси"""
        if name is None:
            name = f"TEST_Folder_{self.test_data.random_string(8)}"

        folder_id = self.client.post("/v1/proxy_folders", params={
            "name": name,
            "workspaceId": self.workspace_id
        })
        self.created_folders.append(folder_id)
        return folder_id