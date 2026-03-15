"""
Кастомные ассерты для проверки ответов API
"""
import json
from typing import Dict, Any, List, Optional
from jsonschema import validate, ValidationError


class ApiAssertions:
    """Набор ассертов для API тестирования"""

    @staticmethod
    def assert_status_code(response, expected_code: int = 200):
        """Проверка кода ответа"""
        if hasattr(response, 'status_code'):
            assert response.status_code == expected_code, \
                f"Expected status {expected_code}, got {response.status_code}"

    @staticmethod
    def assert_json_schema(data: Dict, schema: Dict):
        """Проверка JSON схемы"""
        try:
            validate(instance=data, schema=schema)
        except ValidationError as e:
            raise AssertionError(f"JSON schema validation failed: {e}")

    @staticmethod
    def assert_required_fields(data: Dict, required_fields: List[str]):
        """Проверка наличия обязательных полей"""
        for field in required_fields:
            assert field in data, f"Required field '{field}' is missing"

    @staticmethod
    def assert_uuid_format(uuid_str: str):
        """Проверка формата UUID"""
        import re
        uuid_pattern = re.compile(
            r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$',
            re.IGNORECASE
        )
        assert uuid_pattern.match(uuid_str), f"Invalid UUID format: {uuid_str}"

    @staticmethod
    def assert_pagination_response(data: Dict, expected_total: Optional[int] = None):
        """Проверка структуры ответа с пагинацией"""
        assert 'totalCount' in data, "Missing totalCount field"
        assert 'items' in data, "Missing items field"
        assert isinstance(data['items'], list), "Items should be a list"

        if expected_total is not None:
            assert data['totalCount'] == expected_total, \
                f"Expected totalCount {expected_total}, got {data['totalCount']}"

    @staticmethod
    def assert_error_response(data: Dict, expected_message: Optional[str] = None):
        """Проверка структуры ответа с ошибкой"""
        assert 'message' in data, "Missing message field in error response"

        if expected_message:
            assert data['message'] == expected_message, \
                f"Expected error message '{expected_message}', got '{data['message']}'"