"""
Тесты для управления прокси (/v1/proxies)
Проверяет:
- Получение списка прокси
- Создание прокси
- Редактирование прокси
- Удаление прокси (одиночное и массовое)
- Фильтрацию и сортировку
- Проверку статуса прокси
"""
import pytest
import json
from core.api_client import ApiClient
from core.assertions import ApiAssertions
from core.test_data import TestDataGenerator
from config.settings import Config


class TestProxies:
    """Тестирование управления прокси"""

    def setup_method(self):
        """Подготовка перед каждым тестом"""
        self.client = ApiClient()
        self.assertions = ApiAssertions()
        self.test_data = TestDataGenerator()
        self.workspace_id = Config.TEST_WORKSPACE_ID
        self.created_proxies = []
        self.created_folders = []

    def teardown_method(self):
        """Очистка после каждого теста"""
        for proxy_id in self.created_proxies:
            try:
                self.client.delete(f"/v1/proxies/{proxy_id}", params={
                    "workspaceId": self.workspace_id
                })
            except:
                pass

        for folder_id in self.created_folders:
            try:
                self.client.delete(f"/v1/proxy_folders/{folder_id}", params={
                    "workspaceId": self.workspace_id
                })
            except:
                pass

    # ========== ТЕСТЫ ПОЛУЧЕНИЯ СПИСКА ==========

    def test_get_proxies_default(self):
        """Позитивный тест: получение списка прокси с параметрами по умолчанию"""
        response = self.client.get("/v1/proxies", params={
            "workspaceId": self.workspace_id
        })

        self.assertions.assert_pagination_response(response)

        for item in response['items']:
            required_fields = ["id", "folderId", "name", "proxyUri",
                               "checkStatus", "checkStatusLastUpdateTime", "ipChangeUrl"]
            for field in required_fields:
                assert field in item, f"Missing field: {field}"

            self.assertions.assert_uuid_format(item['id'])

    def test_filter_proxy_by_id(self):
        """Позитивный тест: фильтрация прокси по ID"""
        # Создаем прокси
        proxy_id = self._create_test_proxy()

        response = self.client.get("/v1/proxies", params={
            "workspaceId": self.workspace_id,
            "id": proxy_id
        })

        assert response['totalCount'] == 1
        assert response['items'][0]['id'] == proxy_id

    def test_filter_proxy_by_name(self):
        """Позитивный тест: фильтрация прокси по имени"""
        unique_name = f"TEST_Proxy_{self.test_data.random_string(8)}"
        proxy_id = self._create_test_proxy(name=unique_name)

        response = self.client.get("/v1/proxies", params={
            "workspaceId": self.workspace_id,
            "name": unique_name
        })

        assert response['totalCount'] >= 1
        found = any(p['name'] == unique_name for p in response['items'])
        assert found, f"Proxy with name {unique_name} not found"

    def test_filter_proxy_by_folder(self):
        """Позитивный тест: фильтрация прокси по папке"""
        # Создаем папку для прокси
        folder_name = f"TEST_ProxyFolder_{self.test_data.random_string(5)}"
        folder_id = self.client.post("/v1/proxy_folders", params={
            "name": folder_name,
            "workspaceId": self.workspace_id,
            "location": "Local"
        })
        self.created_folders.append(folder_id)

        # Создаем прокси в этой папке
        proxy_id = self._create_test_proxy(folder_id=folder_id)

        response = self.client.get("/v1/proxies", params={
            "workspaceId": self.workspace_id,
            "folderId": folder_id
        })

        for item in response['items']:
            assert item['folderId'] == folder_id

    def test_sort_proxies(self):
        """Позитивный тест: сортировка прокси"""
        # По имени
        response = self.client.get("/v1/proxies", params={
            "workspaceId": self.workspace_id,
            "sorting": "Name",
            "total": 10
        })

        names = [item['name'] for item in response['items'] if item['name']]
        if names:
            assert names == sorted(names), "Should be sorted by name"

    # ========== ТЕСТЫ СОЗДАНИЯ ПРОКСИ ==========

    def test_create_proxy_minimal(self):
        """Позитивный тест: создание прокси с минимальными параметрами"""
        proxy_name = f"TEST_Minimal_{self.test_data.random_string(5)}"
        proxy_url = self.test_data.proxy_url()

        proxy_id = self.client.post("/v1/proxies/create", params={
            "name": proxy_name,
            "proxyUri": proxy_url,
            "workspaceId": self.workspace_id
        })

        assert proxy_id, "Should return proxy ID"
        self.assertions.assert_uuid_format(proxy_id)
        self.created_proxies.append(proxy_id)

        # Проверяем создание
        response = self.client.get("/v1/proxies", params={
            "workspaceId": self.workspace_id,
            "id": proxy_id
        })

        assert response['items'][0]['name'] == proxy_name
        assert response['items'][0]['proxyUri'] == proxy_url

    @pytest.mark.parametrize("protocol", ["http", "https", "socks5"])
    def test_create_proxy_different_protocols(self, protocol):
        """Параметризованный тест: разные протоколы прокси"""
        proxy_name = f"TEST_{protocol}_{self.test_data.random_string(5)}"

        if protocol == "socks5":
            proxy_url = f"socks5://{self.test_data.random_ip()}:{self.test_data.random_port()}"
        else:
            proxy_url = f"{protocol}://user:pass@{self.test_data.random_ip()}:{self.test_data.random_port()}"

        proxy_id = self.client.post("/v1/proxies/create", params={
            "name": proxy_name,
            "proxyUri": proxy_url,
            "workspaceId": self.workspace_id
        })

        assert proxy_id
        self.created_proxies.append(proxy_id)

    def test_create_proxy_with_auth(self):
        """Позитивный тест: создание прокси с авторизацией"""
        proxy_name = f"TEST_Auth_{self.test_data.random_string(5)}"
        login = self.test_data.random_string(6)
        password = self.test_data.random_string(8)
        host = self.test_data.random_ip()
        port = self.test_data.random_port()

        proxy_url = f"http://{login}:{password}@{host}:{port}"

        proxy_id = self.client.post("/v1/proxies/create", params={
            "name": proxy_name,
            "proxyUri": proxy_url,
            "workspaceId": self.workspace_id
        })

        assert proxy_id
        self.created_proxies.append(proxy_id)

    def test_create_proxy_with_ip_change_url(self):
        """Позитивный тест: создание прокси с URL для смены IP"""
        proxy_name = f"TEST_IPChange_{self.test_data.random_string(5)}"
        proxy_url = self.test_data.proxy_url()
        ip_change_url = f"http://api.proxy-service.com/change/{self.test_data.random_string(8)}"

        proxy_id = self.client.post("/v1/proxies/create", params={
            "name": proxy_name,
            "proxyUri": proxy_url,
            "workspaceId": self.workspace_id,
            "ipChangeUrl": ip_change_url
        })

        assert proxy_id
        self.created_proxies.append(proxy_id)

        # Проверяем
        response = self.client.get("/v1/proxies", params={
            "workspaceId": self.workspace_id,
            "id": proxy_id
        })

        assert response['items'][0]['ipChangeUrl'] == ip_change_url

    def test_create_proxy_in_folder(self):
        """Позитивный тест: создание прокси в папке"""
        # Создаем папку
        folder_name = f"TEST_Folder_{self.test_data.random_string(5)}"
        folder_id = self.client.post("/v1/proxy_folders", params={
            "name": folder_name,
            "workspaceId": self.workspace_id
        })
        self.created_folders.append(folder_id)

        proxy_id = self._create_test_proxy(folder_id=folder_id)

        # Проверяем
        response = self.client.get("/v1/proxies", params={
            "workspaceId": self.workspace_id,
            "id": proxy_id
        })

        assert response['items'][0]['folderId'] == folder_id

    # ========== НЕГАТИВНЫЕ ТЕСТЫ СОЗДАНИЯ ==========

    def test_create_proxy_without_name(self):
        """Негативный тест: создание прокси без имени"""
        with pytest.raises(AssertionError):
            self.client.post("/v1/proxies/create", params={
                "proxyUri": self.test_data.proxy_url(),
                "workspaceId": self.workspace_id
            })

    def test_create_proxy_empty_name(self):
        """Негативный тест: создание прокси с пустым именем"""
        with pytest.raises(AssertionError):
            self.client.post("/v1/proxies/create", params={
                "name": "",
                "proxyUri": self.test_data.proxy_url(),
                "workspaceId": self.workspace_id
            })

    def test_create_proxy_without_uri(self):
        """Негативный тест: создание прокси без URI"""
        with pytest.raises(AssertionError):
            self.client.post("/v1/proxies/create", params={
                "name": f"TEST_NoURI_{self.test_data.random_string(5)}",
                "workspaceId": self.workspace_id
            })

    def test_create_proxy_invalid_uri(self):
        """Негативный тест: создание прокси с невалидным URI"""
        invalid_uris = [
            "not-a-url",
            "http://",
            "://host:port",
            "http://:8080",
            "http://user:pass@",
            "invalid:proxy"
        ]

        for uri in invalid_uris:
            with pytest.raises(AssertionError):
                self.client.post("/v1/proxies/create", params={
                    "name": f"TEST_Invalid_{self.test_data.random_string(3)}",
                    "proxyUri": uri,
                    "workspaceId": self.workspace_id
                })

    def test_create_proxy_nonexistent_folder(self):
        """Негативный тест: создание прокси в несуществующей папке"""
        fake_folder_id = self.test_data.random_uuid()

        with pytest.raises(AssertionError):
            self.client.post("/v1/proxies/create", params={
                "name": f"TEST_InvalidFolder_{self.test_data.random_string(5)}",
                "proxyUri": self.test_data.proxy_url(),
                "workspaceId": self.workspace_id,
                "folderId": fake_folder_id
            })

    # ========== ТЕСТЫ РЕДАКТИРОВАНИЯ ==========

    def test_update_proxy_name(self):
        """Позитивный тест: обновление имени прокси"""
        proxy_id = self._create_test_proxy()
        new_name = f"TEST_Updated_{self.test_data.random_string(5)}"

        result = self.client.put(f"/v1/proxies/{proxy_id}", params={
            "workspaceId": self.workspace_id,
            "name": new_name
        })

        assert result is True

        # Проверяем
        response = self.client.get("/v1/proxies", params={
            "workspaceId": self.workspace_id,
            "id": proxy_id
        })

        assert response['items'][0]['name'] == new_name

    def test_update_proxy_uri(self):
        """Позитивный тест: обновление URI прокси"""
        proxy_id = self._create_test_proxy()
        new_uri = self.test_data.proxy_url()

        result = self.client.put(f"/v1/proxies/{proxy_id}", params={
            "workspaceId": self.workspace_id,
            "proxyUri": new_uri
        })

        assert result is True

        response = self.client.get("/v1/proxies", params={
            "workspaceId": self.workspace_id,
            "id": proxy_id
        })

        assert response['items'][0]['proxyUri'] == new_uri

    def test_update_proxy_ip_change_url(self):
        """Позитивный тест: обновление URL смены IP"""
        proxy_id = self._create_test_proxy()
        new_ip_change_url = f"http://api.new-service.com/change/{self.test_data.random_string(8)}"

        result = self.client.put(f"/v1/proxies/{proxy_id}", params={
            "workspaceId": self.workspace_id,
            "ipChangeUrl": new_ip_change_url
        })

        assert result is True

        response = self.client.get("/v1/proxies", params={
            "workspaceId": self.workspace_id,
            "id": proxy_id
        })

        assert response['items'][0]['ipChangeUrl'] == new_ip_change_url

    def test_update_proxy_folder(self):
        """Позитивный тест: перемещение прокси в другую папку"""
        # Создаем две папки
        folder1_name = f"TEST_Folder1_{self.test_data.random_string(5)}"
        folder1_id = self.client.post("/v1/proxy_folders", params={
            "name": folder1_name,
            "workspaceId": self.workspace_id
        })
        self.created_folders.append(folder1_id)

        folder2_name = f"TEST_Folder2_{self.test_data.random_string(5)}"
        folder2_id = self.client.post("/v1/proxy_folders", params={
            "name": folder2_name,
            "workspaceId": self.workspace_id
        })
        self.created_folders.append(folder2_id)

        # Создаем прокси в первой папке
        proxy_id = self._create_test_proxy(folder_id=folder1_id)

        # Перемещаем во вторую
        result = self.client.put(f"/v1/proxies/{proxy_id}", params={
            "workspaceId": self.workspace_id,
            "folderId": folder2_id
        })

        assert result is True

        response = self.client.get("/v1/proxies", params={
            "workspaceId": self.workspace_id,
            "id": proxy_id
        })

        assert response['items'][0]['folderId'] == folder2_id

    def test_update_proxy_all_fields(self):
        """Позитивный тест: обновление всех полей прокси"""
        proxy_id = self._create_test_proxy()

        # Создаем новую папку
        folder_name = f"TEST_NewFolder_{self.test_data.random_string(5)}"
        folder_id = self.client.post("/v1/proxy_folders", params={
            "name": folder_name,
            "workspaceId": self.workspace_id
        })
        self.created_folders.append(folder_id)

        new_name = f"TEST_UpdatedAll_{self.test_data.random_string(5)}"
        new_uri = self.test_data.proxy_url()
        new_ip_change_url = f"http://api.updated.com/change/{self.test_data.random_string(8)}"

        result = self.client.put(f"/v1/proxies/{proxy_id}", params={
            "workspaceId": self.workspace_id,
            "folderId": folder_id,
            "name": new_name,
            "proxyUri": new_uri,
            "ipChangeUrl": new_ip_change_url
        })

        assert result is True

        response = self.client.get("/v1/proxies", params={
            "workspaceId": self.workspace_id,
            "id": proxy_id
        })

        proxy = response['items'][0]
        assert proxy['folderId'] == folder_id
        assert proxy['name'] == new_name
        assert proxy['proxyUri'] == new_uri
        assert proxy['ipChangeUrl'] == new_ip_change_url

    # ========== НЕГАТИВНЫЕ ТЕСТЫ РЕДАКТИРОВАНИЯ ==========

    def test_update_nonexistent_proxy(self):
        """Негативный тест: обновление несуществующего прокси"""
        fake_id = self.test_data.random_uuid()

        with pytest.raises(AssertionError):
            self.client.put(f"/v1/proxies/{fake_id}", params={
                "workspaceId": self.workspace_id,
                "name": "New Name"
            })

    def test_update_proxy_invalid_uri(self):
        """Негативный тест: обновление с невалидным URI"""
        proxy_id = self._create_test_proxy()

        with pytest.raises(AssertionError):
            self.client.put(f"/v1/proxies/{proxy_id}", params={
                "workspaceId": self.workspace_id,
                "proxyUri": "invalid-uri"
            })

    def test_update_proxy_invalid_folder(self):
        """Негативный тест: перемещение в несуществующую папку"""
        proxy_id = self._create_test_proxy()
        fake_folder_id = self.test_data.random_uuid()

        with pytest.raises(AssertionError):
            self.client.put(f"/v1/proxies/{proxy_id}", params={
                "workspaceId": self.workspace_id,
                "folderId": fake_folder_id
            })

    # ========== ТЕСТЫ УДАЛЕНИЯ ==========

    def test_delete_proxy(self):
        """Позитивный тест: удаление прокси"""
        proxy_id = self._create_test_proxy()

        result = self.client.delete(f"/v1/proxies/{proxy_id}", params={
            "workspaceId": self.workspace_id
        })

        assert result is True

        # Проверяем удаление
        response = self.client.get("/v1/proxies", params={
            "workspaceId": self.workspace_id,
            "id": proxy_id
        })

        assert response['totalCount'] == 0
        self.created_proxies.remove(proxy_id)

    def test_delete_nonexistent_proxy(self):
        """Негативный тест: удаление несуществующего прокси"""
        fake_id = self.test_data.random_uuid()

        with pytest.raises(AssertionError):
            self.client.delete(f"/v1/proxies/{fake_id}", params={
                "workspaceId": self.workspace_id
            })

    # ========== ТЕСТЫ МАССОВОГО УДАЛЕНИЯ ==========

    def test_delete_proxies_bulk(self):
        """Позитивный тест: массовое удаление прокси"""
        # Создаем несколько прокси
        proxy_ids = []
        for i in range(3):
            proxy_id = self._create_test_proxy()
            proxy_ids.append(proxy_id)

        # Удаляем массово
        result = self.client.delete("/v1/proxies/delete_bulk",
                                    params={"workspaceId": self.workspace_id},
                                    data=json.dumps(proxy_ids),
                                    is_json=True)

        assert result is True

        # Проверяем удаление
        for proxy_id in proxy_ids:
            response = self.client.get("/v1/proxies", params={
                "workspaceId": self.workspace_id,
                "id": proxy_id
            })
            assert response['totalCount'] == 0
            if proxy_id in self.created_proxies:
                self.created_proxies.remove(proxy_id)

    def test_delete_proxies_bulk_empty(self):
        """Негативный тест: массовое удаление с пустым списком"""
        result = self.client.delete("/v1/proxies/delete_bulk",
                                    params={"workspaceId": self.workspace_id},
                                    data=json.dumps([]),
                                    is_json=True)

        assert result is True

    # ========== ТЕСТЫ СТАТУСА ПРОВЕРКИ ==========

    def test_proxy_check_status(self):
        """Тест: проверка статуса прокси"""
        proxy_id = self._create_test_proxy()

        response = self.client.get("/v1/proxies", params={
            "workspaceId": self.workspace_id,
            "id": proxy_id
        })

        status = response['items'][0]['checkStatus']
        assert status in ["Unknown", "Checking", "Valid", "Invalid", "Error"]

    # ========== ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ ==========

    def _create_test_proxy(self, name=None, folder_id=None):
        """Создание тестового прокси"""
        if name is None:
            name = f"TEST_Proxy_{self.test_data.random_string(8)}"

        params = {
            "name": name,
            "proxyUri": self.test_data.proxy_url(),
            "workspaceId": self.workspace_id
        }

        if folder_id:
            params["folderId"] = folder_id

        proxy_id = self.client.post("/v1/proxies/create", params=params)
        self.created_proxies.append(proxy_id)
        return proxy_id