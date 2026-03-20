"""
Интеграционные тесты для LegalAssist AI API.

Запуск:
    pytest tests/test_api.py -v
    
Тестирование конкретного эндпоинта:
    pytest tests/test_api.py::test_register_user -v
    pytest tests/test_api.py::test_send_message -v
"""

import pytest
import httpx
import uuid

BASE_URL = "http://localhost:8000"

# Тестовые данные
TEST_EMAIL = f"test_{uuid.uuid4().hex[:8]}@test.com"
TEST_PASSWORD = "testpassword123"


class TestAuthEndpoints:
    """Тесты для эндпоинтов аутентификации."""
    
    def test_register_user(self):
        """Тест регистрации пользователя."""
        response = httpx.post(
            f"{BASE_URL}/api/auth/register",
            json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
        )
        assert response.status_code == 201
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        return data["access_token"]
    
    def test_login_user(self):
        """Тест входа пользователя."""
        # Сначала регистрируемся
        httpx.post(
            f"{BASE_URL}/api/auth/register",
            json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
        )
        
        # Теперь логинимся
        response = httpx.post(
            f"{BASE_URL}/api/auth/login",
            data={"username": TEST_EMAIL, "password": TEST_PASSWORD}
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        return data["access_token"]
    
    def test_login_wrong_password(self):
        """Тест входа с неправильным паролем."""
        response = httpx.post(
            f"{BASE_URL}/api/auth/login",
            data={"username": TEST_EMAIL, "password": "wrongpassword"}
        )
        assert response.status_code == 401


class TestChatEndpoints:
    """Тесты для эндпоинтов чатов."""
    
    @pytest.fixture
    def auth_token(self):
        """Фикстура для получения токена."""
        response = httpx.post(
            f"{BASE_URL}/api/auth/register",
            json={"email": f"chat_test_{uuid.uuid4().hex[:8]}@test.com", "password": TEST_PASSWORD}
        )
        return response.json()["access_token"]
    
    @pytest.fixture
    def headers(self, auth_token):
        """Фикстура для заголовков с токеном."""
        return {"Authorization": f"Bearer {auth_token}"}
    
    def test_create_chat(self, headers):
        """Тест создания чата."""
        response = httpx.post(
            f"{BASE_URL}/api/chats",
            headers=headers,
            json={"title": "Test Chat"}
        )
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Test Chat"
        assert "id" in data
        return data["id"]
    
    def test_get_chats(self, headers):
        """Тест получения списка чатов."""
        # Сначала создадим чат
        httpx.post(
            f"{BASE_URL}/api/chats",
            headers=headers,
            json={"title": "Test Chat"}
        )
        
        response = httpx.get(f"{BASE_URL}/api/chats", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "chats" in data
        assert "total" in data
        assert isinstance(data["chats"], list)


class TestMessageEndpoints:
    """Тесты для эндпоинтов сообщений."""
    
    @pytest.fixture
    def chat_setup(self):
        """Фикстура для создания чата."""
        # Регистрируемся
        auth_response = httpx.post(
            f"{BASE_URL}/api/auth/register",
            json={"email": f"msg_test_{uuid.uuid4().hex[:8]}@test.com", "password": TEST_PASSWORD}
        )
        token = auth_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Создаём чат
        chat_response = httpx.post(
            f"{BASE_URL}/api/chats",
            headers=headers,
            json={"title": "Test Chat for Messages"}
        )
        chat_id = chat_response.json()["id"]
        
        return {"headers": headers, "chat_id": chat_id}
    
    def test_send_message(self, chat_setup):
        """Тест отправки сообщения."""
        response = httpx.post(
            f"{BASE_URL}/api/chats/{chat_setup['chat_id']}/messages",
            headers=chat_setup["headers"],
            json={"content": "Test message"}
        )
        print(f"\nResponse status: {response.status_code}")
        print(f"Response data: {response.json()}")
        assert response.status_code == 201
        data = response.json()
        assert data["content"] == "Test message"
        assert data["role"] == "user"
        assert "task_id" in data
    
    def test_get_messages(self, chat_setup):
        """Тест получения списка сообщений."""
        # Сначала отправим сообщение
        httpx.post(
            f"{BASE_URL}/api/chats/{chat_setup['chat_id']}/messages",
            headers=chat_setup["headers"],
            json={"content": "Test message"}
        )
        
        response = httpx.get(
            f"{BASE_URL}/api/chats/{chat_setup['chat_id']}/messages",
            headers=chat_setup["headers"]
        )
        assert response.status_code == 200
        data = response.json()
        assert "messages" in data
        assert "total" in data


class TestDocumentEndpoints:
    """Тесты для эндпоинтов документов."""
    
    @pytest.fixture
    def chat_setup(self):
        """Фикстура для создания чата."""
        auth_response = httpx.post(
            f"{BASE_URL}/api/auth/register",
            json={"email": f"doc_test_{uuid.uuid4().hex[:8]}@test.com", "password": TEST_PASSWORD}
        )
        token = auth_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        chat_response = httpx.post(
            f"{BASE_URL}/api/chats",
            headers=headers,
            json={"title": "Test Chat for Documents"}
        )
        chat_id = chat_response.json()["id"]
        
        return {"headers": headers, "chat_id": chat_id}
    
    def test_upload_document(self, chat_setup):
        """Тест загрузки документа."""
        # Создаём тестовый файл
        test_content = b"Test document content for testing"
        files = {"file": ("test.txt", test_content, "text/plain")}
        
        response = httpx.post(
            f"{BASE_URL}/api/chats/{chat_setup['chat_id']}/documents",
            headers=chat_setup["headers"],
            files=files
        )
        assert response.status_code == 201
        data = response.json()
        assert "id" in data
        assert "file_name" in data
        assert "text_length" in data


def run_tests():
    """Запуск всех тестов."""
    pytest.main([__file__, "-v", "-s"])


if __name__ == "__main__":
    run_tests()
