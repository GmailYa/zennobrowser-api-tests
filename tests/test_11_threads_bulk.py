"""
Тесты для массовых операций с потоками
(/v1/threads/create_bulk, /v1/threads/use_bulk, /v1/threads/delete_bulk)
Проверяет:
- Массовое создание потоков
- Массовое обновление (продление) потоков
- Массовое удаление потоков
- Граничные значения count
"""
import pytest
import json
import time
from core.api_client import ApiClient
from core.assertions import ApiAssertions
from core.test_data import TestDataGenerator
from config.settings import Config


class TestThreadsBulk:
    """Тестирование массовых операций с потоками"""

    def setup_method(self):
        """Подготовка перед каждым тестом"""
        self.client = ApiClient()
        self.assertions = ApiAssertions()
        self.test_data = TestDataGenerator()
        self.workspace_id = Config.TEST_WORKSPACE_ID
        self.created_threads = []

    def teardown_method(self):
        """Очистка после каждого теста"""
        if self.created_threads:
            try:
                self.client.delete("/v1/threads/delete_bulk",
                                   params={"workspaceId": self.workspace_id},
                                   data=json.dumps(self.created_threads),
                                   is_json=True)
            except:
                pass

    # ========== ТЕСТЫ МАССОВОГО СОЗДАНИЯ ==========

    def test_create_bulk_2_threads(self):
        """Позитивный тест: массовое создание 2 потоков"""
        count = 2

        threads = self.client.post("/v1/threads/create_bulk", params={
            "count": count,
            "workspaceId": self.workspace_id
        })

        assert isinstance(threads, list), "Should return list of threads"
        assert len(threads) == count, f"Should create {count} threads"

        for thread in threads:
            assert 'workspaceId' in thread
            assert 'threadToken' in thread
            assert 'type' in thread
            assert 'createdAt' in thread

            assert thread['workspaceId'] == self.workspace_id
            assert thread['type'] == "Manual"
            assert thread['threadToken'] is not None

            self.created_threads.append(thread['threadToken'])

        # Проверяем, что все потоки создались
        time.sleep(1)
        for thread in threads:
            response = self.client.get("/v1/threads", params={
                "workspaceId": self.workspace_id,
                "thread_token": thread['threadToken']
            })
            assert response['totalCount'] >= 1, f"Thread {thread['threadToken']} not found"

    def test_create_bulk_5_threads(self):
        """Позитивный тест: массовое создание 5 потоков"""
        count = 5

        threads = self.client.post("/v1/threads/create_bulk", params={
            "count": count,
            "workspaceId": self.workspace_id
        })

        assert len(threads) == count
        for thread in threads:
            self.created_threads.append(thread['threadToken'])

    def test_create_bulk_10_threads(self):
        """Позитивный тест: массовое создание 10 потоков (проверка лимитов)"""
        count = 10

        threads = self.client.post("/v1/threads/create_bulk", params={
            "count": count,
            "workspaceId": self.workspace_id
        })

        assert len(threads) == count
        for thread in threads:
            self.created_threads.append(thread['threadToken'])

    # ========== НЕГАТИВНЫЕ ТЕСТЫ МАССОВОГО СОЗДАНИЯ ==========

    def test_create_bulk_without_count(self):
        """Негативный тест: массовое создание без указания count"""
        with pytest.raises(AssertionError):
            self.client.post("/v1/threads/create_bulk", params={
                "workspaceId": self.workspace_id
            })

    def test_create_bulk_count_zero(self):
        """Негативный тест: массовое создание с count = 0"""
        with pytest.raises(AssertionError):
            self.client.post("/v1/threads/create_bulk", params={
                "count": 0,
                "workspaceId": self.workspace_id
            })

    def test_create_bulk_count_negative(self):
        """Негативный тест: массовое создание с отрицательным count"""
        with pytest.raises(AssertionError):
            self.client.post("/v1/threads/create_bulk", params={
                "count": -5,
                "workspaceId": self.workspace_id
            })

    def test_create_bulk_count_too_large(self):
        """Негативный тест: массовое создание с слишком большим count"""
        with pytest.raises(AssertionError):
            self.client.post("/v1/threads/create_bulk", params={
                "count": 10000,
                "workspaceId": self.workspace_id
            })

    # ========== ТЕСТЫ МАССОВОГО ОБНОВЛЕНИЯ ==========

    def test_use_bulk_threads(self):
        """Позитивный тест: массовое продление потоков"""
        # Создаем несколько потоков
        threads = self.client.post("/v1/threads/create_bulk", params={
            "count": 3,
            "workspaceId": self.workspace_id
        })

        thread_tokens = [t['threadToken'] for t in threads]
        self.created_threads.extend(thread_tokens)

        # Немного ждем
        time.sleep(2)

        # Продлеваем все
        result = self.client.put("/v1/threads/use_bulk",
                                 params={"workspaceId": self.workspace_id},
                                 data=json.dumps(thread_tokens),
                                 is_json=True)

        assert result is True

    def test_use_bulk_single_thread(self):
        """Позитивный тест: массовое продление одного потока"""
        thread = self.client.post("/v1/threads/create", params={
            "workspaceId": self.workspace_id
        })
        thread_token = thread['threadToken']
        self.created_threads.append(thread_token)

        result = self.client.put("/v1/threads/use_bulk",
                                 params={"workspaceId": self.workspace_id},
                                 data=json.dumps([thread_token]),
                                 is_json=True)

        assert result is True

    # ========== НЕГАТИВНЫЕ ТЕСТЫ МАССОВОГО ОБНОВЛЕНИЯ ==========

    def test_use_bulk_empty_list(self):
        """Негативный тест: массовое продление с пустым списком"""
        with pytest.raises(AssertionError):
            self.client.put("/v1/threads/use_bulk",
                            params={"workspaceId": self.workspace_id},
                            data=json.dumps([]),
                            is_json=True)

    def test_use_bulk_nonexistent_tokens(self):
        """Негативный тест: массовое продление несуществующих потоков"""
        fake_tokens = [f"fake_token_{self.test_data.random_string(10)}" for _ in range(2)]

        with pytest.raises(AssertionError):
            self.client.put("/v1/threads/use_bulk",
                            params={"workspaceId": self.workspace_id},
                            data=json.dumps(fake_tokens),
                            is_json=True)

    def test_use_bulk_mixed_valid_invalid(self):
        """Негативный тест: смешанные валидные и невалидные токены"""
        # Создаем валидный поток
        thread = self.client.post("/v1/threads/create", params={
            "workspaceId": self.workspace_id
        })
        valid_token = thread['threadToken']
        self.created_threads.append(valid_token)

        invalid_token = "invalid_token"

        with pytest.raises(AssertionError):
            self.client.put("/v1/threads/use_bulk",
                            params={"workspaceId": self.workspace_id},
                            data=json.dumps([valid_token, invalid_token]),
                            is_json=True)

    # ========== ТЕСТЫ МАССОВОГО УДАЛЕНИЯ ==========

    def test_delete_bulk_threads(self):
        """Позитивный тест: массовое удаление потоков"""
        # Создаем потоки
        threads = self.client.post("/v1/threads/create_bulk", params={
            "count": 3,
            "workspaceId": self.workspace_id
        })

        thread_tokens = [t['threadToken'] for t in threads]

        # Удаляем
        result = self.client.delete("/v1/threads/delete_bulk",
                                    params={"workspaceId": self.workspace_id},
                                    data=json.dumps(thread_tokens),
                                    is_json=True)

        assert result is True

        # Проверяем удаление
        time.sleep(1)
        for token in thread_tokens:
            response = self.client.get("/v1/threads", params={
                "workspaceId": self.workspace_id,
                "thread_token": token
            })
            assert response['totalCount'] == 0, f"Thread {token} should be deleted"

    def test_delete_bulk_empty_list(self):
        """Негативный тест: массовое удаление с пустым списком"""
        result = self.client.delete("/v1/threads/delete_bulk",
                                    params={"workspaceId": self.workspace_id},
                                    data=json.dumps([]),
                                    is_json=True)

        # Должно быть успешно (ничего не удалять)
        assert result is True

    def test_delete_bulk_nonexistent_tokens(self):
        """Негативный тест: массовое удаление несуществующих потоков"""
        fake_tokens = [f"fake_token_{self.test_data.random_string(10)}" for _ in range(2)]

        # Должно быть успешно (несуществующие игнорируются)
        result = self.client.delete("/v1/threads/delete_bulk",
                                    params={"workspaceId": self.workspace_id},
                                    data=json.dumps(fake_tokens),
                                    is_json=True)

        assert result is True

    # ========== ТЕСТЫ КОМБИНАЦИЙ ==========

    def test_create_then_use_then_delete_bulk(self):
        """Интеграционный тест: полный цикл массовых операций"""
        # Создаем
        threads = self.client.post("/v1/threads/create_bulk", params={
            "count": 3,
            "workspaceId": self.workspace_id
        })

        thread_tokens = [t['threadToken'] for t in threads]

        # Продлеваем
        time.sleep(2)
        use_result = self.client.put("/v1/threads/use_bulk",
                                     params={"workspaceId": self.workspace_id},
                                     data=json.dumps(thread_tokens),
                                     is_json=True)

        assert use_result is True

        # Удаляем
        delete_result = self.client.delete("/v1/threads/delete_bulk",
                                           params={"workspaceId": self.workspace_id},
                                           data=json.dumps(thread_tokens),
                                           is_json=True)

        assert delete_result is True

    # ========== ТЕСТЫ ПРОИЗВОДИТЕЛЬНОСТИ ==========

    def test_create_bulk_performance(self):
        """Тест производительности: создание 20 потоков"""
        if not Config.RUN_BULK_TESTS:
            pytest.skip("Bulk tests are disabled")

        count = 20

        start_time = time.time()

        threads = self.client.post("/v1/threads/create_bulk", params={
            "count": count,
            "workspaceId": self.workspace_id
        })

        end_time = time.time()

        assert len(threads) == count
        execution_time = end_time - start_time
        print(f"\n⏱️  Время создания 20 потоков: {execution_time:.2f} секунд")

        for thread in threads:
            self.created_threads.append(thread['threadToken'])

        # Не должно быть слишком медленно
        assert execution_time < 10, f"Too slow: {execution_time} seconds"