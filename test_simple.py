import requests

def test_imports():
    """Проверка, что все импортируется"""
    import requests
    import pytest
    from faker import Faker
    print("✅ Все зависимости загружены")
    assert True