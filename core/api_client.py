"""
Базовый API клиент с обработкой ошибок и логированием
"""
import requests
import logging
import json
from typing import Dict, Any, Optional, Union, List
from urllib.parse import urljoin
from config.settings import Config

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ApiClient:
    """Клиент для взаимодействия с ZennoBrowser API"""

    def __init__(self, base_url: str = Config.BASE_URL, token: str = Config.API_TOKEN):
        self.base_url = base_url.rstrip('/')
        self.token = token
        self.session = requests.Session()
        self.session.headers.update(Config.get_headers())

    def _make_url(self, endpoint: str) -> str:
        """Формирует полный URL"""
        endpoint = endpoint.lstrip('/')
        return urljoin(f"{self.base_url}/", endpoint)

    def _handle_response(self, response: requests.Response, expected_status: int = 200):
        """Обрабатывает ответ API"""
        logger.debug(f"Response status: {response.status_code}")
        logger.debug(f"Response body: {response.text}")

        # Для DELETE и некоторых POST может не быть тела
        if response.status_code == expected_status:
            if response.text and response.text.strip():
                try:
                    return response.json()
                except json.JSONDecodeError:
                    # Если это не JSON, возвращаем текст (например, ID профиля)
                    return response.text
            return True

        # Если статус не соответствует ожидаемому
        error_msg = f"Unexpected status code: {response.status_code}. Expected: {expected_status}"
        try:
            error_data = response.json()
            error_msg += f". Response: {error_data}"
        except:
            error_msg += f". Response: {response.text}"

        raise AssertionError(error_msg)

    def get(self, endpoint: str, params: Optional[Dict] = None, expected_status: int = 200) -> Any:
        """GET запрос"""
        url = self._make_url(endpoint)
        logger.info(f"GET {url} with params: {params}")
        response = self.session.get(url, params=params, timeout=Config.DEFAULT_TIMEOUT)
        return self._handle_response(response, expected_status)

    def post(self, endpoint: str, params: Optional[Dict] = None, data: Any = None,
             expected_status: int = 200, is_json: bool = False) -> Any:
        """POST запрос"""
        url = self._make_url(endpoint)
        logger.info(f"POST {url} with params: {params}")

        if is_json:
            response = self.session.post(url, params=params, json=data, timeout=Config.DEFAULT_TIMEOUT)
        else:
            response = self.session.post(url, params=params, data=data, timeout=Config.DEFAULT_TIMEOUT)

        return self._handle_response(response, expected_status)

    def put(self, endpoint: str, params: Optional[Dict] = None, data: Any = None,
            expected_status: int = 200, is_json: bool = False) -> Any:
        """PUT запрос"""
        url = self._make_url(endpoint)
        logger.info(f"PUT {url} with params: {params}")

        if is_json:
            response = self.session.put(url, params=params, json=data, timeout=Config.DEFAULT_TIMEOUT)
        else:
            response = self.session.put(url, params=params, data=data, timeout=Config.DEFAULT_TIMEOUT)

        return self._handle_response(response, expected_status)

    def delete(self, endpoint: str, params: Optional[Dict] = None, data: Any = None,
               expected_status: int = 200, is_json: bool = False) -> Any:
        """DELETE запрос"""
        url = self._make_url(endpoint)
        logger.info(f"DELETE {url} with params: {params}")

        if is_json:
            response = self.session.delete(url, params=params, json=data, timeout=Config.DEFAULT_TIMEOUT)
        else:
            response = self.session.delete(url, params=params, data=data, timeout=Config.DEFAULT_TIMEOUT)

        return self._handle_response(response, expected_status)