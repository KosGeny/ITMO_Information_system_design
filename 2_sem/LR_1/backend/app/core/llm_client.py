"""Клиент для взаимодействия с Ollama LLM."""

import logging
from typing import Generator

import httpx

from .config import settings

logger = logging.getLogger(__name__)

# Настройки по умолчанию
DEFAULT_MODEL = "llama2"
DEFAULT_TEMPERATURE = 0.7
DEFAULT_TIMEOUT = 120.0  # секунды


class OllamaClient:
    """
    Клиент для работы с Ollama API.
    
    Пример использования:
        client = OllamaClient()
        response = client.chat(
            messages=[{"role": "user", "content": "Привет!"}],
            model="llama2"
        )
    """
    
    def __init__(
        self,
        base_url: str | None = None,
        model: str = DEFAULT_MODEL,
        temperature: float = DEFAULT_TEMPERATURE,
        timeout: float = DEFAULT_TIMEOUT,
    ):
        """
        Инициализировать клиента.
        
        Args:
            base_url: URL Ollama сервера (по умолчанию из настроек)
            model: Модель по умолчанию
            temperature: Температура генерации (0.0 - 2.0)
            timeout: Таймаут запроса в секундах
        """
        self.base_url = (base_url or settings.OLLAMA_URL).rstrip("/")
        self.model = model
        self.temperature = temperature
        self.timeout = timeout
        
        # HTTP клиент с повторными попытками
        self._client = httpx.Client(
            timeout=self.timeout,
            transport=httpx.HTTPTransport(retries=3),
        )
    
    def chat(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float | None = None,
        stream: bool = False,
    ) -> dict:
        """
        Отправить запрос к чату Ollama.
        
        Args:
            messages: Список сообщений в формате [{"role": "user", "content": "..."}]
            model: Модель для генерации (переопределяет модель по умолчанию)
            temperature: Температура генерации
            stream: Возвращать ли поток ответов
        
        Returns:
            Ответ от Ollama в формате {"message": {"role": "...", "content": "..."}, ...}
        
        Raises:
            httpx.HTTPError: При ошибке запроса
            httpx.TimeoutException: При превышении таймаута
        """
        url = f"{self.base_url}/api/chat"
        
        payload = {
            "model": model or self.model,
            "messages": messages,
            "stream": stream,
            "options": {
                "temperature": temperature or self.temperature,
            }
        }
        
        logger.debug(f"Запрос к Ollama: {url}, модель: {payload['model']}")
        
        response = self._client.post(url, json=payload)
        response.raise_for_status()
        
        return response.json()
    
    def generate(
        self,
        prompt: str,
        model: str | None = None,
        system: str | None = None,
        temperature: float | None = None,
        stream: bool = False,
    ) -> dict:
        """
        Сгенерировать ответ на промпт (legacy API).
        
        Args:
            prompt: Текст запроса
            model: Модель для генерации
            system: Системный промпт
            temperature: Температура генерации
            stream: Возвращать ли поток ответов
        
        Returns:
            Ответ от Ollama в формате {"response": "...", ...}
        """
        url = f"{self.base_url}/api/generate"
        
        payload = {
            "model": model or self.model,
            "prompt": prompt,
            "stream": stream,
            "options": {
                "temperature": temperature or self.temperature,
            }
        }
        
        if system:
            payload["system"] = system
        
        logger.debug(f"Запрос к Ollama generate: {url}")
        
        response = self._client.post(url, json=payload)
        response.raise_for_status()
        
        return response.json()
    
    def list_models(self) -> list[str]:
        """
        Получить список доступных моделей.
        
        Returns:
            Список названий моделей
        """
        url = f"{self.base_url}/api/tags"
        
        response = self._client.get(url)
        response.raise_for_status()
        
        data = response.json()
        return [model["name"] for model in data.get("models", [])]
    
    def is_available(self) -> bool:
        """
        Проверить доступность Ollama сервера.
        
        Returns:
            True если сервер доступен
        """
        try:
            response = self._client.get(f"{self.base_url}/api/tags", timeout=5.0)
            return response.status_code == 200
        except Exception:
            return False
    
    def close(self) -> None:
        """Закрыть HTTP клиент."""
        self._client.close()
    
    def __enter__(self) -> "OllamaClient":
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()


# Глобальный инстанс для переиспользования
_ollama_client: OllamaClient | None = None


def get_llm_client() -> OllamaClient:
    """
    Получить singleton экземпляр Ollama клиента.
    
    Returns:
        OllamaClient инстанс
    """
    global _ollama_client
    if _ollama_client is None:
        _ollama_client = OllamaClient()
    return _ollama_client


def create_llm_client() -> OllamaClient:
    """
    Создать новый экземпляр клиента (для использования в воркере).
    
    Returns:
        Новый OllamaClient инстанс
    """
    return OllamaClient()
