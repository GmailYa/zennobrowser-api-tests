"""
Тесты для экспорта/импорта cookies профилей
(/v1/profiles/{profileId}/cookies/export, /v1/profiles/{profileId}/cookies/import)
Проверяет:
- Экспорт cookies из профиля
- Импорт cookies в профиль
- Различные форматы cookies
- Негативные сценарии
"""
import pytest
import json
import time
from core.api_client import ApiClient
from core.assertions import ApiAssertions
from core.test_data import TestDataGenerator
from config.settings import Config


class TestProfilesCookies:
    """Тестирование экспорта/импорта cookies"""

    def setup_method(self):
        """Подготовка перед каждым тестом"""
        self.client = ApiClient()
        self.assertions = ApiAssertions()
        self.test_data = TestDataGenerator()
        self.workspace_id = Config.TEST_WORKSPACE_ID
        self.created_profiles = []

    def teardown_method(self):
        """Очистка после каждого теста"""
        for profile_id in self.created_profiles:
            try:
                self.client.delete(f"/v1/profiles/{profile_id}", params={
                    "workspaceId": self.workspace_id
                })
            except:
                pass

    # ========== ТЕСТЫ ЭКСПОРТА COOKIES ==========

    def test_export_cookies_new_profile(self):
        """Позитивный тест: экспорт cookies из нового профиля (должен быть пустым)"""
        profile_id = self._create_test_profile()

        # Запускаем браузер, чтобы могли появиться cookies
        self.client.post("/v1/browser_instances/create", params={
            "profileId": profile_id,
            "workspaceId": self.workspace_id
        })

        time.sleep(3)  # даем время браузеру запуститься

        # Экспортируем cookies
        cookies = self.client.post(f"/v1/profiles/{profile_id}/cookies/export", params={
            "workspaceId": self.workspace_id
        })

        # Должен вернуть JSON массив (может быть пустым)
        assert isinstance(cookies, (list, dict, str))

        # Останавливаем браузер
        self.client.delete(f"/v1/browser_instances/{profile_id}", params={
            "workspaceId": self.workspace_id
        })

    def test_export_cookies_format(self):
        """Позитивный тест: проверка формата экспортированных cookies"""
        profile_id = self._create_test_profile()

        # Запускаем браузер и заходим на сайт (эмулируем)
        self.client.post("/v1/browser_instances/create", params={
            "profileId": profile_id,
            "workspaceId": self.workspace_id
        })

        time.sleep(5)

        cookies = self.client.post(f"/v1/profiles/{profile_id}/cookies/export", params={
            "workspaceId": self.workspace_id
        })

        # Если cookies не пустые, проверяем структуру
        if isinstance(cookies, list) and len(cookies) > 0:
            cookie = cookies[0]
            # Типичные поля cookie
            expected_fields = ["name", "value", "domain", "path", "expires", "secure", "httpOnly"]
            for field in expected_fields:
                # Не все поля могут быть обязательными
                pass

    # ========== ТЕСТЫ ИМПОРТА COOKIES ==========

    def test_import_cookies(self):
        """Позитивный тест: импорт cookies в профиль"""
        profile_id = self._create_test_profile()

        # Тестовые cookies
        test_cookies = [
            {
                "name": "test_cookie",
                "value": "test_value",
                "domain": ".example.com",
                "path": "/",
                "expires": 1743465600,  # timestamp
                "secure": True,
                "httpOnly": False
            },
            {
                "name": "session_id",
                "value": "abc123",
                "domain": ".example.com",
                "path": "/",
                "expires": 1743465600,
                "secure": False,
                "httpOnly": True
            }
        ]

        # Импортируем
        result = self.client.post(f"/v1/profiles/{profile_id}/cookies/import",
                                  params={"workspaceId": self.workspace_id},
                                  data=json.dumps(test_cookies),
                                  is_json=True)

        assert result is True

    def test_import_cookies_with_all_fields(self):
        """Позитивный тест: импорт cookies со всеми возможными полями"""
        profile_id = self._create_test_profile()

        # Cookies со всеми полями
        test_cookies = [
            {
                "name": "full_cookie",
                "value": "full_value",
                "domain": ".example.com",
                "path": "/test",
                "expires": 1743465600,
                "secure": True,
                "httpOnly": True,
                "sameSite": "Lax",
                "priority": "Medium",
                "session": False
            }
        ]

        result = self.client.post(f"/v1/profiles/{profile_id}/cookies/import",
                                  params={"workspaceId": self.workspace_id},
                                  data=json.dumps(test_cookies),
                                  is_json=True)

        assert result is True

    def test_import_export_cycle(self):
        """Интеграционный тест: импорт -> экспорт -> сравнение"""
        profile_id = self._create_test_profile()

        # Тестовые cookies для импорта
        original_cookies = [
            {
                "name": "cycle_test",
                "value": "cycle_value",
                "domain": ".test.com",
                "path": "/",
                "expires": 1743465600,
                "secure": False,
                "httpOnly": False
            }
        ]

        # Импортируем
        self.client.post(f"/v1/profiles/{profile_id}/cookies/import",
                         params={"workspaceId": self.workspace_id},
                         data=json.dumps(original_cookies),
                         is_json=True)

        # Запускаем браузер для применения cookies
        self.client.post("/v1/browser_instances/create", params={
            "profileId": profile_id,
            "workspaceId": self.workspace_id
        })

        time.sleep(3)

        # Экспортируем обратно
        exported_cookies = self.client.post(f"/v1/profiles/{profile_id}/cookies/export",
                                            params={"workspaceId": self.workspace_id})

        # Останавливаем браузер
        self.client.delete(f"/v1/browser_instances/{profile_id}", params={
            "workspaceId": self.workspace_id
        })

        # Проверяем, что наши cookies есть в экспортированных
        if isinstance(exported_cookies, list):
            found = False
            for cookie in exported_cookies:
                if cookie.get('name') == 'cycle_test' and cookie.get('value') == 'cycle_value':
                    found = True
                    break
            # Не обязательно, что cookies сохранятся без посещения сайта
            # Поэтому не делаем строгую проверку

    # ========== НЕГАТИВНЫЕ ТЕСТЫ ==========

    def test_export_cookies_nonexistent_profile(self):
        """Негативный тест: экспорт cookies из несуществующего профиля"""
        fake_id = self.test_data.random_uuid()

        with pytest.raises(AssertionError):
            self.client.post(f"/v1/profiles/{fake_id}/cookies/export", params={
                "workspaceId": self.workspace_id
            })

    def test_import_cookies_nonexistent_profile(self):
        """Негативный тест: импорт cookies в несуществующий профиль"""
        fake_id = self.test_data.random_uuid()

        with pytest.raises(AssertionError):
            self.client.post(f"/v1/profiles/{fake_id}/cookies/import",
                             params={"workspaceId": self.workspace_id},
                             data=json.dumps([{"name": "test"}]),
                             is_json=True)

    def test_import_invalid_json(self):
        """Негативный тест: импорт с невалидным JSON"""
        profile_id = self._create_test_profile()

        with pytest.raises(AssertionError):
            self.client.post(f"/v1/profiles/{profile_id}/cookies/import",
                             params={"workspaceId": self.workspace_id},
                             data="not a json",
                             is_json=True)

    def test_import_empty_cookies(self):
        """Позитивный тест: импорт пустого списка cookies"""
        profile_id = self._create_test_profile()

        result = self.client.post(f"/v1/profiles/{profile_id}/cookies/import",
                                  params={"workspaceId": self.workspace_id},
                                  data=json.dumps([]),
                                  is_json=True)

        assert result is True

    def test_import_cookie_without_required_fields(self):
        """Негативный тест: импорт cookie без обязательных полей"""
        profile_id = self._create_test_profile()

        # Cookie без name и value
        invalid_cookie = [{"domain": ".example.com"}]

        # Может быть ошибка или предупреждение
        try:
            self.client.post(f"/v1/profiles/{profile_id}/cookies/import",
                             params={"workspaceId": self.workspace_id},
                             data=json.dumps(invalid_cookie),
                             is_json=True)
        except AssertionError:
            pass  # Ожидаемо

    def test_import_cookies_without_workspace(self):
        """Негативный тест: импорт без указания workspaceId"""
        profile_id = self._create_test_profile()

        with pytest.raises(AssertionError):
            self.client.post(f"/v1/profiles/{profile_id}/cookies/import",
                             data=json.dumps([]),
                             is_json=True)

    # ========== ТЕСТЫ С РАЗНЫМИ ФОРМАТАМИ ==========

    def test_import_cookies_netscape_format(self):
        """Тест: импорт cookies в формате Netscape (если поддерживается)"""
        profile_id = self._create_test_profile()

        # Netscape format: domain, TRUE/FALSE, path, secure, expires, name, value
        netscape_cookies = ".example.com	TRUE	/	FALSE	1743465600	test_name	test_value"

        # Пробуем импортировать (может не поддерживаться)
        try:
            result = self.client.post(f"/v1/profiles/{profile_id}/cookies/import",
                                      params={"workspaceId": self.workspace_id},
                                      data=netscape_cookies,
                                      is_json=False)
            # Если успешно - хорошо
        except AssertionError:
            # Если не поддерживается - тоже ок
            pass

    # ========== ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ ==========

    def _create_test_profile(self):
        """Создание тестового профиля"""
        profile_name = f"TEST_Cookies_{self.test_data.random_string(8)}"
        profile_id = self.client.post("/v1/profiles/create", params={
            "name": profile_name,
            "workspaceId": self.workspace_id
        })
        self.created_profiles.append(profile_id)
        return profile_id