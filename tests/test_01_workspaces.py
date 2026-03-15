"""
Тесты для /v1/workspaces эндпоинта
Проверяет:
- Получение списка рабочих областей
- Фильтрацию по параметрам
- Негативные сценарии

По документации: API Token required for all requests
"""
import pytest
from core.api_client import ApiClient
from core.assertions import ApiAssertions
from core.test_data import TestDataGenerator
from config.settings import Config

class TestWorkspaces:
    """Тестирование Workspaces API"""

    def setup_method(self):
        """Подготовка перед каждым тестом"""
        self.client = ApiClient()
        self.assertions = ApiAssertions()

    def test_get_workspaces_default_params(self):
        """Позитивный тест: получение workspaces с параметрами по умолчанию"""
        response = self.client.get("/v1/workspaces")

        # Проверка структуры ответа
        self.assertions.assert_pagination_response(response)

        # Проверка полей элементов
        for item in response['items']:
            assert 'workspaceId' in item, "Missing workspaceId"
            assert 'name' in item, "Missing name"
            assert 'role' in item, "Missing role"

            # Проверка типов
            assert isinstance(item['workspaceId'], int), "workspaceId should be integer"
            assert isinstance(item['role'], str), "role should be string"

    def test_get_workspaces_with_pagination(self):
        """Позитивный тест: проверка пагинации"""
        # Запрашиваем первую страницу с лимитом 5
        response1 = self.client.get("/v1/workspaces", params={
            "start": 0,
            "total": 5
        })

        assert len(response1['items']) <= 5, "Should return max 5 items"

        # Если есть больше 5 элементов, проверяем вторую страницу
        if response1['totalCount'] > 5:
            response2 = self.client.get("/v1/workspaces", params={
                "start": 5,
                "total": 5
            })

            # Проверяем, что элементы на второй странице отличаются от первой
            ids1 = [item['workspaceId'] for item in response1['items']]
            ids2 = [item['workspaceId'] for item in response2['items']]

            assert len(set(ids1).intersection(ids2)) == 0, "Pages should not overlap"

    def test_filter_by_workspace_id(self):
        """Позитивный тест: фильтрация по ID рабочей области"""
        # Сначала получаем список
        all_workspaces = self.client.get("/v1/workspaces", params={"total": 10})

        if all_workspaces['items']:
            test_id = all_workspaces['items'][0]['workspaceId']

            # Фильтруем по этому ID
            filtered = self.client.get("/v1/workspaces", params={
                "id": test_id
            })

            assert filtered['totalCount'] >= 1, "Should find at least one workspace"
            for item in filtered['items']:
                assert item['workspaceId'] == test_id, f"Expected ID {test_id}, got {item['workspaceId']}"

    def test_filter_by_name(self):
        """Позитивный тест: фильтрация по имени"""
        # Фильтруем по имени (может не найти)
        response = self.client.get("/v1/workspaces", params={
            "name": "Default"
        })

        # Даже если нет результатов, структура должна быть корректной
        self.assertions.assert_pagination_response(response)

    def test_filter_by_role(self):
        """Позитивный тест: фильтрация по роли"""
        # Фильтруем по роли Owner
        response = self.client.get("/v1/workspaces", params={
            "roles": "Owner"
        })

        self.assertions.assert_pagination_response(response)

        # Проверяем, что все имеют роль Owner
        for item in response['items']:
            assert item['role'] == "Owner", f"Expected role Owner, got {item['role']}"

    def test_invalid_start_parameter(self):
        """Негативный тест: невалидный start параметр
        По документации: start должен быть целым числом >= 0"""
        # Отрицательный start
        with pytest.raises(AssertionError):
            self.client.get("/v1/workspaces", params={"start": -1})

        # start не число
        with pytest.raises(Exception):
            self.client.get("/v1/workspaces", params={"start": "abc"})

    def test_invalid_total_parameter(self):
        """Негативный тест: невалидный total параметр
        По документации: total должен быть положительным целым"""
        # total = 0
        response = self.client.get("/v1/workspaces", params={"total": 0})
        # По документации, total=0 может вернуть пустой список
        assert response['totalCount'] >= 0
        assert len(response['items']) == 0, "Should return empty items list"

        # Огромный total
        response = self.client.get("/v1/workspaces", params={"total": 1000000})
        # API должен ограничить разумным значением
        assert len(response['items']) <= response['totalCount']

    def test_combination_filters(self):
        """Позитивный тест: комбинация фильтров"""
        response = self.client.get("/v1/workspaces", params={
            "start": 0,
            "total": 5,
            "roles": "Owner"
        })

        self.assertions.assert_pagination_response(response)
        assert len(response['items']) <= 5

    def test_without_token(self):
        """Негативный тест: запрос без токена
        По документации: API Token is required to execute all requests"""
        client_no_token = ApiClient(token="")

        with pytest.raises(AssertionError) as exc_info:
            client_no_token.get("/v1/workspaces")

        # Ожидаем 401 Unauthorized или 403 Forbidden
        error_msg = str(exc_info.value)
        assert "401" in error_msg or "403" in error_msg, f"Expected 401/403, got {error_msg}"

    def test_with_invalid_token(self):
        """Негативный тест: запрос с невалидным токеном
        По документации: API Token is required to execute all requests"""
        client_invalid_token = ApiClient(token="invalid_token_12345")

        with pytest.raises(AssertionError) as exc_info:
            client_invalid_token.get("/v1/workspaces")

        # Ожидаем 401 Unauthorized или 403 Forbidden
        error_msg = str(exc_info.value)
        assert "401" in error_msg or "403" in error_msg, f"Expected 401/403, got {error_msg}"

    def test_response_schema(self):
        """Позитивный тест: проверка JSON схемы ответа"""
        response = self.client.get("/v1/workspaces", params={"total": 1})

        # Определяем ожидаемую схему
        schema = {
            "type": "object",
            "required": ["totalCount", "items"],
            "properties": {
                "totalCount": {"type": "integer"},
                "items": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "required": ["workspaceId", "name", "role"],
                        "properties": {
                            "workspaceId": {"type": "integer"},
                            "name": {"type": ["string", "null"]},
                            "role": {"type": "string"}
                        }
                    }
                }
            }
        }

        self.assertions.assert_json_schema(response, schema)