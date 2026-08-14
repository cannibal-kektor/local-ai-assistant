from __future__ import annotations


class InvalidDocumentEncodingError(Exception):
    pass


class EmptyDocumentError(Exception):
    pass


def parse_txt(raw_bytes: bytes) -> str:
    """Декодирует содержимое .txt файла как UTF-8 и нормализует переносы строк к \\n.
    Поднимает исключение, если файл нельзя декодировать или он пуст после разбора."""
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise InvalidDocumentEncodingError("файл должен содержать текст в кодировке UTF-8") from exc

    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if not text.strip():
        raise EmptyDocumentError("документ не должен быть пустым")
    return text
