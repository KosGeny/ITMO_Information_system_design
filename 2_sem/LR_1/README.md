# LegalAssist AI

Автоматизированный юридический помощник на базе LLM.

## Архитектура

- **Frontend**: React (порт 3000)
- **Backend**: FastAPI (порт 8000)
- **Worker**: RQ (асинхронная обработка задач)
- **Database**: PostgreSQL 15
- **Cache/Queue**: Redis 7
- **LLM**: Ollama (локальная модель)

## Структура проекта

```
.
├── docker-compose.yml
├── .env.example
├── .gitignore
├── README.md
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── database.py
│   │   ├── worker.py
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── config.py
│   │   │   ├── security.py
│   │   │   ├── redis_client.py
│   │   │   ├── llm_client.py
│   │   │   └── document_parser.py
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   └── endpoints/
│   │   │       ├── __init__.py
│   │   │       ├── auth.py
│   │   │       ├── chats.py
│   │   │       ├── messages.py
│   │   │       ├── documents.py
│   │   │       └── tasks.py
│   │   ├── tasks/
│   │   │   ├── __init__.py
│   │   │   └── llm_tasks.py
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── user.py
│   │   │   ├── chat.py
│   │   │   ├── message.py
│   │   │   ├── document.py
│   │   │   └── task.py
│   │   └── schemas/
│   │       ├── __init__.py
│   │       ├── user.py
│   │       ├── token.py
│   │       ├── chat.py
│   │       ├── message.py
│   │       ├── document.py
│   │       └── task.py
│   └── alembic/
│       ├── env.py
│       ├── script.py.mako
│       └── versions/
│           └── 001_initial.py
└── frontend/
    ├── Dockerfile
    ├── package.json
    ├── server.js
    ├── vite.config.js
    ├── index.html
    └── src/
        ├── index.jsx
        ├── index.css
        ├── App.jsx
        ├── App.css
        ├── api.js
        ├── contexts/
        │   └── AuthContext.jsx
        ├── pages/
        │   ├── Login.jsx
        │   ├── Register.jsx
        │   ├── Chat.jsx
        │   ├── Auth.css
        │   └── Chat.css
        └── components/
            ├── ChatList.jsx
            ├── ChatList.css
            ├── MessageList.jsx
            ├── MessageList.css
            ├── MessageInput.jsx
            ├── MessageInput.css
            ├── DocumentUpload.jsx
            └── DocumentUpload.css
```

## Быстрый старт

1. Скопируйте переменные окружения:
   ```bash
   cp .env.example .env
   ```

2. Запустите все сервисы:
   ```bash
   docker-compose up -d
   ```

3. Примените миграции базы данных:
   ```bash
   docker-compose exec backend alembic upgrade head
   ```

4. Загрузите модель в Ollama (после запуска):
   ```bash
   docker-compose exec ollama ollama pull llama2
   ```

## Сервисы

| Сервис     | Порт  | Описание                    |
|------------|-------|-----------------------------|
| frontend   | 3000  | React приложение            |
| backend    | 8000  | FastAPI API                 |
| postgres   | 5432  | База данных                 |
| redis      | 6379  | Кэш и очередь задач         |
| ollama     | 11434 | LLM сервер                  |

## Режимы запуска

### Базовый (без GPU):
```bash
docker-compose up -d
```

### С GPU поддержкой (для Ollama):
```bash
docker-compose --profile gpu up -d
```

## Остановка

```bash
docker-compose down
```

Для удаления данных (включая volumes):
```bash
docker-compose down -v
```

## База данных и миграции

### Модели

| Таблица    | Описание                          |
|------------|-----------------------------------|
| users      | Пользователи (email, пароль)      |
| chats      | Чаты/сессии диалога               |
| messages   | Сообщения в чатах                 |
| documents  | Документы (извлечённый текст)     |
| tasks      | Асинхронные задачи RQ             |

### Управление миграциями (Alembic)

**Применить все миграции:**
```bash
docker-compose exec backend alembic upgrade head
```

**Создать новую миграцию (autogenerate):**
```bash
docker-compose exec backend alembic revision --autogenerate -m "описание изменений"
```

**Создать пустую миграцию:**
```bash
docker-compose exec backend alembic revision -m "описание изменений"
```

**Откатиться на одну миграцию:**
```bash
docker-compose exec backend alembic downgrade -1
```

**Откатиться к начальному состоянию:**
```bash
docker-compose exec backend alembic downgrade base
```

**Проверить текущую ревизию:**
```bash
docker-compose exec backend alembic current
```

**Показать историю миграций:**
```bash
docker-compose exec backend alembic history
```

### Локальная разработка (без Docker)

1. Установите зависимости:
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

2. Настройте `.env` с локальным DATABASE_URL:
   ```
   DATABASE_URL=postgresql://legalassist:legalassist_secret@localhost:5432/legalassist
   ```

3. Примените миграции:
   ```bash
   alembic upgrade head
   ```

## Аутентификация и авторизация

### JWT Токены

| Токен         | Время жизни | Назначение                    |
|---------------|-------------|-------------------------------|
| access_token  | 15 минут    | Доступ к защищённым ресурсам  |
| refresh_token | 7 дней      | Обновление access токена      |

### API Endpoints

#### Регистрация
```bash
POST /api/auth/register
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "securepassword123"
}

# Ответ:
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer"
}
```

#### Вход
```bash
POST /api/auth/login
Content-Type: application/x-www-form-urlencoded

username=user@example.com&password=securepassword123

# Ответ:
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer"
}
```

#### Обновление токена
```bash
POST /api/auth/refresh
Content-Type: application/json

{
  "refresh_token": "eyJ..."
}

# Ответ:
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer"
}
```

#### Получить текущий профиль (защищённый)
```bash
GET /api/auth/me
Authorization: Bearer <access_token>

# Ответ:
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "user@example.com",
  "created_at": "2026-03-18T12:00:00Z"
}
```

### Использование в коде

```python
import httpx

# Регистрация
response = httpx.post("http://localhost:8000/api/auth/register", json={
    "email": "user@example.com",
    "password": "securepassword123"
})
tokens = response.json()

# Доступ к защищённому эндпоинту
headers = {"Authorization": f"Bearer {tokens['access_token']}"}
response = httpx.get("http://localhost:8000/api/auth/me", headers=headers)
user = response.json()

# Обновление токена
response = httpx.post("http://localhost:8000/api/auth/refresh", json={
    "refresh_token": tokens["refresh_token"]
})
new_tokens = response.json()
```

## Управление чатами

Все эндпоинты чатов требуют аутентификации через `Authorization: Bearer <access_token>`.

### API Endpoints

#### Получить список чатов
```bash
GET /api/chats
Authorization: Bearer <access_token>

# Ответ:
{
  "chats": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "user_id": "550e8400-e29b-41d4-a716-446655440001",
      "title": "Консультация по договору",
      "created_at": "2026-03-18T12:00:00Z"
    }
  ],
  "total": 1
}
```

#### Создать новый чат
```bash
POST /api/chats
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "title": "Новая консультация"
}

# Ответ:
{
  "id": "550e8400-e29b-41d4-a716-446655440002",
  "user_id": "550e8400-e29b-41d4-a716-446655440001",
  "title": "Новая консультация",
  "created_at": "2026-03-18T12:00:00Z"
}
```

#### Получить конкретный чат
```bash
GET /api/chats/{chat_id}
Authorization: Bearer <access_token>

# Ответ: 200 OK с данными чата
# или 404 Not Found если чат не найден
```

#### Удалить чат
```bash
DELETE /api/chats/{chat_id}
Authorization: Bearer <access_token>

# Ответ: 204 No Content
# или 404 Not Found если чат не найден
```

### Пример использования

```python
import httpx

# Получение токена
response = httpx.post("http://localhost:8000/api/auth/login", data={
    "username": "user@example.com",
    "password": "password123"
})
tokens = response.json()
headers = {"Authorization": f"Bearer {tokens['access_token']}"}

# Создание чата
response = httpx.post("http://localhost:8000/api/chats", headers=headers, json={
    "title": "Мой первый чат"
})
chat = response.json()
chat_id = chat["id"]

# Получение списка чатов
response = httpx.get("http://localhost:8000/api/chats", headers=headers)
chats = response.json()

# Получение конкретного чата
response = httpx.get(f"http://localhost:8000/api/chats/{chat_id}", headers=headers)
chat = response.json()

# Удаление чата
response = httpx.delete(f"http://localhost:8000/api/chats/{chat_id}", headers=headers)
```

## Сообщения и работа с LLM

Все эндпоинты сообщений требуют аутентификации через `Authorization: Bearer <access_token>`.

### Архитектура

При отправке сообщения:
1. Сообщение пользователя сохраняется в БД со статусом `sent`
2. Создаётся задача в таблице `tasks` со статусом `queued`
3. Задача ставится в Redis очередь (RQ)
4. Worker обрабатывает задачу:
   - Создаёт новую сессию БД
   - Извлекает сообщение пользователя, чат, документы
   - Формирует промпт с системной инструкцией и контекстом документов
   - Отправляет запрос к Ollama (модель `llama2`)
   - Сохраняет ответ ассистента в БД со статусом `generated`
   - Обновляет статус задачи на `completed`

### Worker (RQ)

Worker — отдельный процесс, который обрабатывает задачи из Redis очереди.

**Особенности:**
- Каждая задача выполняется в отдельной сессии БД
- При ошибке задача автоматически повторяется (до 3 раз)
- После исчерпания попыток создаётся сообщение об ошибке
- Graceful shutdown при получении сигнала остановки

**Запуск worker:**
```bash
# Через docker-compose (рекомендуется)
docker-compose up worker

# Локально
cd backend
python -m app.worker --logging-level INFO

# В режиме burst (обработать и выйти)
python -m app.worker --burst
```

### Retry механизм

| Попытка | Действие |
|---------|----------|
| 1 | Основная попытка выполнения |
| 2 | Первая повторная попытка (через 60 сек) |
| 3 | Вторая повторная попытка (через 60 сек) |
| 4 | Третья повторная попытка (через 60 сек) |
| Fail | Задача помечается как `failed`, создаётся сообщение об ошибке |

### API Endpoints

#### Отправить сообщение
```bash
POST /api/chats/{chat_id}/messages
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "content": "Какой срок исковой давности по гражданским делам?",
  "document_ids": ["550e8400-e29b-41d4-a716-446655440000"]  // опционально
}

# Ответ:
{
  "id": "550e8400-e29b-41d4-a716-446655440001",
  "chat_id": "550e8400-e29b-41d4-a716-446655440002",
  "role": "user",
  "content": "Какой срок исковой давности по гражданским делам?",
  "status": "sent",
  "replied_to_id": null,
  "created_at": "2026-03-18T12:00:00Z",
  "task_id": "550e8400-e29b-41d4-a716-446655440003"
}
```

#### Получить список сообщений чата
```bash
GET /api/chats/{chat_id}/messages?limit=50&offset=0
Authorization: Bearer <access_token>

# Ответ:
{
  "messages": [
    {
      "id": "...",
      "chat_id": "...",
      "role": "user",
      "content": "Вопрос...",
      "status": "sent",
      "replied_to_id": null,
      "created_at": "2026-03-18T12:00:00Z"
    },
    {
      "id": "...",
      "chat_id": "...",
      "role": "assistant",
      "content": "Ответ...",
      "status": "generated",
      "replied_to_id": "...",
      "created_at": "2026-03-18T12:00:01Z"
    }
  ],
  "total": 2
}
```

#### Получить конкретное сообщение
```bash
GET /api/chats/{chat_id}/messages/{message_id}
Authorization: Bearer <access_token>

# Ответ: 200 OK с данными сообщения
# или 404 Not Found
```

### Пример использования

```python
import httpx
import time

# Получение токена и создание чата
response = httpx.post("http://localhost:8000/api/auth/login", data={
    "username": "user@example.com",
    "password": "password123"
})
tokens = response.json()
headers = {"Authorization": f"Bearer {tokens['access_token']}"}

# Создаём чат
response = httpx.post("http://localhost:8000/api/chats", headers=headers, json={
    "title": "Юридическая консультация"
})
chat_id = response.json()["id"]

# Отправляем сообщение
response = httpx.post(
    f"http://localhost:8000/api/chats/{chat_id}/messages",
    headers=headers,
    json={"content": "Какой срок исковой давности?"}
)
message = response.json()
print(f"Сообщение отправлено, задача: {message['task_id']}")

# Ждём ответа (в реальном приложении лучше использовать WebSocket)
time.sleep(5)

# Получаем историю чата
response = httpx.get(
    f"http://localhost:8000/api/chats/{chat_id}/messages",
    headers=headers
)
messages = response.json()["messages"]
for msg in messages:
    print(f"{msg['role']}: {msg['content']}")
```

### Статусы сообщений

| Статус | Описание |
|--------|----------|
| `pending` | Сообщение создано, но ещё не отправлено |
| `sent` | Сообщение пользователя отправлено |
| `generated` | Ответ ассистента сгенерирован |

### Статусы задач

| Статус | Описание |
|--------|----------|
| `queued` | Задача в очереди ожидания |
| `processing` | Задача обрабатывается worker |
| `completed` | Задача завершена успешно |
| `failed` | Ошибка при выполнении задачи |

## Загрузка документов

Все эндпоинты документов требуют аутентификации через `Authorization: Bearer <access_token>`.

### Поддерживаемые форматы

| Формат | Расширение | Описание |
|--------|------------|----------|
| PDF | `.pdf` | Извлечение текста через pdfplumber или PyMuPDF |
| DOCX | `.docx` | Извлечение текста и таблиц через python-docx |
| TXT | `.txt` | Прямое чтение с автоопределением кодировки |

**Ограничения:**
- Максимальный размер файла: **10 МБ**
- Кодировка для TXT: UTF-8, CP1251, Latin-1 (автоопределение)

### API Endpoints

#### Загрузить документ
```bash
POST /api/chats/{chat_id}/documents
Authorization: Bearer <access_token>
Content-Type: multipart/form-data

# Файл в поле "file"
file=@document.pdf

# Ответ:
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "chat_id": "550e8400-e29b-41d4-a716-446655440001",
  "file_name": "document.pdf",
  "uploaded_at": "2026-03-18T12:00:00Z",
  "text_length": 15420
}
```

#### Получить список документов чата
```bash
GET /api/chats/{chat_id}/documents
Authorization: Bearer <access_token>

# Ответ:
{
  "documents": [
    {
      "id": "...",
      "chat_id": "...",
      "file_name": "document.pdf",
      "uploaded_at": "2026-03-18T12:00:00Z"
    }
  ],
  "total": 1
}
```

#### Получить документ с текстом
```bash
GET /api/chats/{chat_id}/documents/{document_id}
Authorization: Bearer <access_token>

# Ответ:
{
  "id": "...",
  "chat_id": "...",
  "file_name": "document.pdf",
  "extracted_text": "Полный текст документа...",
  "uploaded_at": "2026-03-18T12:00:00Z"
}
```

#### Удалить документ
```bash
DELETE /api/chats/{chat_id}/documents/{document_id}
Authorization: Bearer <access_token>

# Ответ: 204 No Content
```

#### Получить поддерживаемые форматы
```bash
GET /api/chats/{chat_id}/documents/info/supported-formats

# Ответ:
{
  "supported_extensions": [".pdf", ".docx", ".txt"],
  "max_file_size_mb": 10
}
```

### Пример использования

```python
import httpx

# Получение токена
response = httpx.post("http://localhost:8000/api/auth/login", data={
    "username": "user@example.com",
    "password": "password123"
})
tokens = response.json()
headers = {"Authorization": f"Bearer {tokens['access_token']}"}

# Загрузка документа
with open("contract.pdf", "rb") as f:
    files = {"file": ("contract.pdf", f, "application/pdf")}
    response = httpx.post(
        "http://localhost:8000/api/chats/{chat_id}/documents",
        headers=headers,
        files=files
    )
    doc = response.json()
    print(f"Документ загружен, текст: {doc['text_length']} символов")

# Использование документа при отправке сообщения
response = httpx.post(
    f"http://localhost:8000/api/chats/{chat_id}/messages",
    headers=headers,
    json={
        "content": "Проанализируй этот договор",
        "document_ids": [doc["id"]]  # Прикрепляем документ
    }
)
```

## Статус задач

Все эндпоинты задач требуют аутентификации через `Authorization: Bearer <access_token>`.

### API Endpoints

#### Получить статус задачи
```bash
GET /api/tasks/{task_id}
Authorization: Bearer <access_token>

# Ответ (задача в процессе):
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "type": "generate_response",
  "status": "processing",
  "message_id": "550e8400-e29b-41d4-a716-446655440001",
  "document_id": null,
  "created_at": "2026-03-18T12:00:00Z",
  "updated_at": "2026-03-18T12:00:05Z",
  "result_message_id": null,
  "error_message": null
}

# Ответ (задача завершена):
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "type": "generate_response",
  "status": "completed",
  "message_id": "550e8400-e29b-41d4-a716-446655440001",
  "document_id": null,
  "created_at": "2026-03-18T12:00:00Z",
  "updated_at": "2026-03-18T12:00:10Z",
  "result_message_id": "550e8400-e29b-41d4-a716-446655440002",
  "error_message": null
}

# Ответ (задача не удалась):
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "type": "generate_response",
  "status": "failed",
  "message_id": "550e8400-e29b-41d4-a716-446655440001",
  "document_id": null,
  "created_at": "2026-03-18T12:00:00Z",
  "updated_at": "2026-03-18T12:05:00Z",
  "result_message_id": null,
  "error_message": "Задача не выполнена. Попробуйте отправить сообщение повторно."
}
```

#### Polling статуса задачи
```bash
GET /api/tasks/{task_id}/poll
Authorization: Bearer <access_token>

# Аналогичен GET /api/tasks/{task_id}
# Может использоваться для polling'а статуса
```

### Пример использования (polling)

```python
import httpx
import time

# Получение токена и отправка сообщения
response = httpx.post("http://localhost:8000/api/auth/login", data={
    "username": "user@example.com",
    "password": "password123"
})
tokens = response.json()
headers = {"Authorization": f"Bearer {tokens['access_token']}"}

# Создаём чат и отправляем сообщение
response = httpx.post("http://localhost:8000/api/chats", headers=headers, json={
    "title": "Консультация"
})
chat_id = response.json()["id"]

response = httpx.post(
    f"http://localhost:8000/api/chats/{chat_id}/messages",
    headers=headers,
    json={"content": "Вопрос..."}
)
task_id = response.json()["task_id"]

# Polling статуса задачи
while True:
    response = httpx.get(
        f"http://localhost:8000/api/tasks/{task_id}",
        headers=headers
    )
    task = response.json()
    
    if task["status"] == "completed":
        print(f"Ответ готов: {task['result_message_id']}")
        break
    elif task["status"] == "failed":
        print(f"Ошибка: {task['error_message']}")
        break
    else:
        print(f"Статус: {task['status']}")
        time.sleep(2)  # Ждём 2 секунды перед следующим запросом
```

### Статусы задач

| Статус | Описание |
|--------|----------|
| `queued` | Задача в очереди ожидания |
| `processing` | Задача обрабатывается worker |
| `completed` | Задача завершена успешно, ответ сохранён |
| `failed` | Задача не выполнена после всех попыток |

## Переменные окружения

| Переменная      | Описание                          | По умолчанию                    |
|-----------------|-----------------------------------|---------------------------------|
| SECRET_KEY      | Ключ для JWT/сессий              | your-secret-key-change-in-production |
| ENVIRONMENT     | Режим (development/production)   | development                     |
| DATABASE_URL    | URL подключения к PostgreSQL     | postgresql://legalassist:legalassist_secret@postgres:5432/legalassist |
| REDIS_URL       | URL подключения к Redis          | redis://redis:6379/0            |
| OLLAMA_URL      | URL Ollama сервера               | http://ollama:11434             |

## Документация API

После запуска сервера документация доступна по адресам:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Генерация SECRET_KEY

Для production окружения сгенерируйте безопасный ключ:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Добавьте его в `.env`:
```
SECRET_KEY=your-generated-secret-key
```

## Frontend (React приложение)

### Структура приложения

- **Login/Register** — страницы аутентификации
- **Chat** — главная страница с чатами
- **ChatList** — список чатов слева
- **MessageList** — история сообщений
- **MessageInput** — поле ввода сообщения
- **DocumentUpload** — загрузка документов

### Запуск в режиме разработки

```bash
cd frontend
npm install
npm run dev
```

Приложение будет доступно на http://localhost:3000

### Сборка для production

```bash
cd frontend
npm run build
```

Собранные файлы будут в папке `build/`.

### Функционал

#### Аутентификация
- Регистрация с email и паролем
- Вход с сохранением токенов в localStorage
- Автоматическое обновление токена
- Защита роутов (редирект на /login если не авторизован)

#### Управление чатами
- Создание нового чата
- Переключение между чатами
- Удаление чата
- Отображение списка чатов

#### Отправка сообщений
1. Сообщение сразу отображается в списке (серый фон)
2. Вызывается API отправки
3. Запускается polling статуса задачи (каждые 2 сек)
4. При завершении — подгружается ответ ассистента

#### Загрузка документов
- Выбор файла (PDF, DOCX, TXT)
- Проверка размера (макс. 10 МБ)
- Загрузка через API
- Отображение списка прикреплённых документов

### API клиент

Файл `src/api.js` предоставляет функции для вызовов API:

```javascript
import { authAPI, chatsAPI, messagesAPI, documentsAPI, tasksAPI } from './api';

// Авторизация
await authAPI.login(email, password);
await authAPI.register(email, password);

// Чаты
const chats = await chatsAPI.getList();
const chat = await chatsAPI.create("Новый чат");
await chatsAPI.delete(chatId);

// Сообщения
const messages = await messagesAPI.getList(chatId);
const response = await messagesAPI.send(chatId, "Текст", [docId]);
const taskId = response.data.task_id;

// Задачи (polling)
const task = await tasksAPI.getStatus(taskId);
if (task.data.status === 'completed') {
  // Готово!
}

// Документы
const doc = await documentsAPI.upload(chatId, file);
const docs = await documentsAPI.getList(chatId);
```

### AuthContext

Контекст предоставляет состояние аутентификации:

```javascript
import { useAuth } from './contexts/AuthContext';

function MyComponent() {
  const { user, isAuthenticated, loading, login, register, logout } = useAuth();
  
  return (
    <div>
      {user?.email}
      <button onClick={logout}>Выйти</button>
    </div>
  );
}
```
