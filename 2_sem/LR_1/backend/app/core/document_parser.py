"""Парсер документов: PDF, DOCX, TXT."""

import io
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# Максимальный размер файла (10 МБ)
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

# Разрешённые расширения
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}

# MIME типы
MIME_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".txt": "text/plain",
}


def extract_text_from_file(
    file_bytes: bytes,
    filename: str,
) -> str:
    """
    Извлечь текст из файла.
    
    Args:
        file_bytes: Содержимое файла в байтах
        filename: Имя файла (для определения типа по расширению)
    
    Returns:
        Извлечённый текст
    
    Raises:
        ValueError: Если тип файла не поддерживается
        RuntimeError: Если произошла ошибка при парсинге
    """
    # Получаем расширение
    ext = _get_file_extension(filename).lower()
    
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(
            f"Неподдерживаемый тип файла: {ext}. "
            f"Разрешённые: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    logger.info(f"Извлечение текста из файла {filename} (тип: {ext})")
    
    try:
        if ext == ".pdf":
            return _extract_from_pdf(file_bytes)
        elif ext == ".docx":
            return _extract_from_docx(file_bytes)
        elif ext == ".txt":
            return _extract_from_txt(file_bytes)
        else:
            raise ValueError(f"Неподдерживаемый тип: {ext}")
    except Exception as e:
        logger.error(f"Ошибка при извлечении текста из {filename}: {e}")
        raise RuntimeError(f"Ошибка парсинга файла {filename}: {e}") from e


def _get_file_extension(filename: str) -> str:
    """Получить расширение файла."""
    if "." not in filename:
        return ""
    return "." + filename.rsplit(".", 1)[1]


def _extract_from_pdf(file_bytes: bytes) -> str:
    """
    Извлечь текст из PDF файла.
    
    Args:
        file_bytes: Содержимое PDF файла
    
    Returns:
        Извлечённый текст
    """
    try:
        import pdfplumber
        
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            texts = []
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    texts.append(text)
            
            result = "\n".join(texts)
            logger.info(f"Извлечено {len(result)} символов из PDF")
            return result
            
    except ImportError:
        logger.warning("pdfplumber не установлен, пробуем PyMuPDF")
        return _extract_from_pdf_fitz(file_bytes)


def _extract_from_pdf_fitz(file_bytes: bytes) -> str:
    """
    Извлечь текст из PDF файла используя PyMuPDF (fitz).
    
    Args:
        file_bytes: Содержимое PDF файла
    
    Returns:
        Извлечённый текст
    """
    try:
        import fitz  # PyMuPDF
        
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        texts = []
        
        for page in doc:
            text = page.get_text()
            if text:
                texts.append(text)
        
        doc.close()
        
        result = "\n".join(texts)
        logger.info(f"Извлечено {len(result)} символов из PDF (PyMuPDF)")
        return result
        
    except ImportError:
        raise RuntimeError(
            "Не установлен pdf парсер. "
            "Установите pdfplumber или PyMuPDF (fitz)"
        )


def _extract_from_docx(file_bytes: bytes) -> str:
    """
    Извлечь текст из DOCX файла.
    
    Args:
        file_bytes: Содержимое DOCX файла
    
    Returns:
        Извлечённый текст
    """
    from docx import Document
    
    doc = Document(io.BytesIO(file_bytes))
    
    # Извлекаем текст из параграфов
    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    
    # Извлекаем текст из таблиц
    table_texts = []
    for table in doc.tables:
        for row in table.rows:
            row_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if row_text:
                table_texts.append(" | ".join(row_text))
    
    result = "\n".join(paragraphs + table_texts)
    logger.info(f"Извлечено {len(result)} символов из DOCX")
    return result


def _extract_from_txt(file_bytes: bytes) -> str:
    """
    Извлечь текст из TXT файла.
    
    Args:
        file_bytes: Содержимое TXT файла
    
    Returns:
        Извлечённый текст
    """
    # Пробуем разные кодировки
    encodings = ["utf-8", "cp1251", "latin-1"]
    
    for encoding in encodings:
        try:
            text = file_bytes.decode(encoding)
            logger.info(f"Извлечено {len(text)} символов из TXT (кодировка: {encoding})")
            return text
        except UnicodeDecodeError:
            continue
    
    # Если ни одна кодировка не подошла, используем replacement
    text = file_bytes.decode("utf-8", errors="replace")
    logger.warning(f"Использована замена символов при декодировании TXT")
    return text


def validate_file(file_bytes: bytes, filename: str) -> tuple[bool, str]:
    """
    Проверить файл на соответствие требованиям.
    
    Args:
        file_bytes: Содержимое файла
        filename: Имя файла
    
    Returns:
        (valid, error_message): Кортеж с результатом и сообщением об ошибке
    """
    # Проверка размера
    if len(file_bytes) > MAX_FILE_SIZE:
        return False, f"Файл слишком большой. Максимум {MAX_FILE_SIZE // 1024 // 1024} МБ"
    
    # Проверка расширения
    ext = _get_file_extension(filename).lower()
    if ext not in ALLOWED_EXTENSIONS:
        return False, f"Неподдерживаемый тип файла: {ext}"
    
    # Проверка на пустой файл
    if len(file_bytes) == 0:
        return False, "Пустой файл"
    
    return True, ""


def get_supported_extensions() -> list[str]:
    """Получить список поддерживаемых расширений."""
    return list(ALLOWED_EXTENSIONS)


def get_allowed_mime_types() -> dict[str, str]:
    """Получить словарь разрешённых MIME типов."""
    return MIME_TYPES.copy()
