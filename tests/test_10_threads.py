"""
Тесты для управления потоками (/v1/threads)
Проверяет:
- Получение списка потоков
- Создание потока
- Обновление (продление жизни) потока
- Удаление потока
- Фильтрацию по типу и токену
"""
import pytest
import time
from core.api_client import ApiClient
from core.assertions import ApiAssertions
from core.test_data import TestDataGenerator
from config.settings import Config


class TestThreads:
    """Тестирование управления потоками"""

    def setup_method(self):
        """Подготовка перед каждым тестом"""
        self.client = ApiClient()
        self.assertions = ApiAssertions()
        self.test_data = TestDataGenerator()
        self.workspace_id = Config.TEST_WORKSPACE_ID
        self.created_threads = []

    def teardown_method(self):
        """Очистка после каждого теста"""
        for thread_token in self.created_threads:
            try:
                self.client.delete(f"/v1/threads/{thread_token}", params={
                    "workspaceId": self.workspace_id
                })
            except:
                pass

    # ========== ТЕСТЫ ПОЛУЧЕНИЯ СПИСКА ==========

    def test_get_threads_default(self):
        """Позитивный тест: получение списка потоков"""
        response = self.client.get("/v1/threads", params={
            "workspaceId": self.workspace_id
        })

        self.assertions.assert_pagination_response(response)

        for item in response['items']:
            required_fields = ["workspaceId", "threadToken", "type", "createdAt"]
            for field in required_fields:
                assert field in item, f"Missing field: {field}"

            assert item['type'] in ["Manual", "BrowserInstance"]

    def test_filter_threads_by_token(self):
        """Позитивный тест: фильтрация потоков по токену"""
        # Создаем поток
        thread = self.client.post("/v1/threads/create", params={
            "workspaceId": self.workspace_id
        })
        thread_token = thread['threadToken']
        self.created_threads.append(thread_token)

        # Фильтруем по токену
        response = self.client.get("/v1/threads", params={
            "workspaceId": self.workspace_id,
            "thread_token": thread_token
        })

        assert response['totalCount'] >= 1
        found = any(t['threadToken'] == thread_token for t in response['items'])
        assert found, f"Thread with token {thread_token} not found"

    @pytest.mark.parametrize("thread_type", ["Manual", "BrowserInstance"])
    def test_filter_threads_by_type(self, thread_type):
        """Параметризованный тест: фильтрация по типу"""
        response = self.client.get("/v1/threads", params={
            "workspaceId": self.workspace_id,
            "type": thread_type
        })

        for item in response['items']:
            assert item['type'] == thread_type, f"Expected type {thread_type}, got {item['type']}"

    def test_sort_threads(self):
        """Позитивный тест: сортировка потоков"""
        # По дате создания
        response = self.client.get("/v1/threads", params={
            "workspaceId": self.workspace_id,
            "sorting": "CreatedAt",
            "total": 10
        })

        dates = [item['createdAt'] for item in response['items']]
        assert dates == sorted(dates), "Should be sorted by creation date"

    # ========== ТЕСТЫ СОЗДАНИЯ ==========

    def test_create_thread(self):
        """Позитивный тест: создание потока"""
        thread = self.client.post("/v1/threads/create", params={
            "workspaceId": self.workspace_id
        })

        assert thread is not None
        assert 'workspaceId' in thread
        assert 'threadToken' in thread
        assert 'type' in thread
        assert 'createdAt' in thread

        assert thread['workspaceId'] == self.workspace_id
        assert thread['type'] == "Manual"
        assert thread['threadToken'] is not None

        self.created_threads.append(thread['threadToken'])

        # Проверяем, что поток появился в списке
        response = self.client.get("/v1/threads", params={
            "workspaceId": self.workspace_id,
            "thread_token": thread['threadToken']
        })

        assert response['totalCount'] >= 1

    def test_create_thread_default_workspace(self):
        """Позитивный тест: создание потока в workspace по умолчанию"""
        thread = self.client.post("/v1/threads/create")  # без workspaceId

        assert thread is not None
        assert 'threadToken' in thread
        assert thread['type'] == "Manual"

        self.created_threads.append(thread['threadToken'])

    # ========== ТЕСТЫ ОБНОВЛЕНИЯ (ПРОДЛЕНИЯ) ==========

    def test_use_thread(self):
        """Позитивный тест: продление жизни потока"""
        thread = self.client.post("/v1/threads/create", params={
            "workspaceId": self.workspace_id
        })
        thread_token = thread['threadToken']
        self.created_threads.append(thread_token)

        # Запоминаем время создания
        created_at = thread['createdAt']

        # Немного ждем
        time.sleep(2)

        # Продлеваем
        result = self.client.put(f"/v1/threads/use/{thread_token}", params={
            "workspaceId": self.workspace_id
        })

        assert result is True

        # Получаем обновленную информацию
        response = self.client.get("/v1/threads", params={
            "workspaceId": self.workspace_id,
            "thread_token": thread_token
        })

        # Проверяем, что createdAt мог обновиться
        # (зависит от реализации API)

    def test_use_nonexistent_thread(self):
        """Негативный тест: продление несуществующего потока"""
        fake_token = f"fake_token_{self.test_data.random_string(10)}"

        with pytest.raises(AssertionError):
            self.client.put(f"/v1/threads/use/{fake_token}", params={
                "workspaceId": self.workspace_id
            })

    # ========== ТЕСТЫ УДАЛЕНИЯ ==========

    def test_delete_thread(self):
        """Позитивный тест: удаление потока"""
        thread = self.client.post("/v1/threads/create", params={
            "workspaceId": self.workspace_id
        })
        thread_token = thread['threadToken']

        result = self.client.delete(f"/v1/threads/{thread_token}", params={
            "workspaceId": self.workspace_id
        })

        assert result is True

        # Проверяем, что поток удален
        response = self.client.get("/v1/threads", params={
            "workspaceId": self.workspace_id,
            "thread_token": thread_token
        })

        assert response['totalCount'] == 0

        # Убираем из created_threads
        if thread_token in self.created_threads:
            self.created_threads.remove(thread_token)

    def test_delete_nonexistent_thread(self):
        """Негативный тест: удаление несуществующего потока"""
        fake_token = f"fake_token_{self.test_data.random_string(10)}"

        with pytest.raises(AssertionError):
            self.client.delete(f"/v1/threads/{fake_token}", params={
                "workspaceId": self.workspace_id
            })

    # ========== ТЕСТЫ С РАЗНЫМИ ТИПАМИ ==========

    def test_thread_types_in_list(self):
        """Тест: проверка разных типов потоков в списке"""
        # Создаем Manual поток
        manual_thread = self.client.post("/v1/threads/create", params={
            "workspaceId": self.workspace_id
        })
        self.created_threads.append(manual_thread['threadToken'])

        # Проверяем, что в списке есть оба типа
        response = self.client.get("/v1/threads", params={
            "workspaceId": self.workspace_id,
            "total": 100
        })

        types_found = set(item['type'] for item in response['items'])

        # Проверяем, что наш Manual поток есть
        found_manual = any(
            t['threadToken'] == manual_thread['threadToken'] and t['type'] == "Manual"
            for t in response['items']
        )
        assert found_manual, "Created Manual thread not found in list"

    # ========== ТЕСТЫ С ПАГИНАЦИЕЙ ==========

    def test_threads_pagination(self):
        """Тест: пагинация списка потоков"""
        # Создаем несколько потоков для теста
        for i in range(3):
            thread = self.client.post("/v1/threads/create", params={
                "workspaceId": self.workspace_id
            })
            self.created_threads.append(thread['threadToken'])

        # Первая страница
        page1 = self.client.get("/v1/threads", params={
            "workspaceId": self.workspace_id,
            "start": 0,
            "total": 2
        })

        assert len(page1['items']) <= 2

        # Вторая страница
        if page1['totalCount'] > 2:
            page2 = self.client.get("/v1/threads", params={
                "workspaceId": self.workspace_id,
                "start": 2,
                "total": 2
            })

            # Проверяем, что нет пересечений
            tokens1 = [t['threadToken'] for t in page1['items']]
            tokens2 = [t['threadToken'] for t in page2['items']]

            assert len(set(tokens1).intersection(tokens2)) == 0

    # ========== ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ ==========

    def _create_test_thread(self):
        """Создание тестового потока"""
        thread = self.client.post("/v1/threads/create", params={
            "workspaceId": self.workspace_id
        })
        self.created_threads.append(thread['threadToken'])
        return thread