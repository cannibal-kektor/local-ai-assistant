from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path, PurePosixPath

from local_ai_assistant.ports.tool import ToolDefinition, ToolResult

_TXT_EXTENSION = ".txt"

_DEFINITION = ToolDefinition(
    name="FileRead",
    description=(
        "Читает содержимое текстового .txt файла из специально выделенного каталога на диске. "
        "Путь указывается относительно этого каталога; выход за его пределы невозможен."
    ),
    parameters={
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Относительный путь к .txt файлу, например notes.txt"},
        },
        "required": ["path"],
    },
)


class FileReadTool:
    def __init__(self, root: str, max_size_bytes: int) -> None:
        self._root = Path(root).resolve()
        self._max_size_bytes = max_size_bytes

    @property
    def definition(self) -> ToolDefinition:
        return _DEFINITION

    def execute(self, arguments: Mapping[str, object]) -> ToolResult:
        """Безопасно читает запрошенный .txt файл в границах корневого каталога, отклоняя
        абсолютные пути, выход за пределы каталога через '..' и переходы по символическим ссылкам
        наружу. Ожидаемые ошибки (файл не найден, недопустимый путь, файл слишком большой,
        некорректная кодировка) возвращаются как ToolResult(ok=False, ...)."""
        raw_path = arguments.get("path")
        if not isinstance(raw_path, str) or not raw_path.strip():
            return _error_result("параметр path должен быть непустой строкой")

        candidate = raw_path.strip()
        if PurePosixPath(candidate).is_absolute():
            return _error_result("путь к файлу должен находиться внутри разрешённого каталога")

        try:
            resolved = (self._root / candidate).resolve()
        except (OSError, ValueError):
            return _error_result("некорректный путь к файлу")

        try:
            resolved.relative_to(self._root)
        except ValueError:
            return _error_result("путь к файлу должен находиться внутри разрешённого каталога")

        if resolved.suffix.lower() != _TXT_EXTENSION:
            return _error_result("поддерживаются только файлы с расширением .txt")
        if not resolved.is_file():
            return _error_result("файл не найден")

        try:
            size = resolved.stat().st_size
        except OSError:
            return _error_result("не удалось получить доступ к файлу")
        if size > self._max_size_bytes:
            return _error_result("файл превышает допустимый максимальный размер")

        try:
            raw_bytes = resolved.read_bytes()
        except OSError:
            return _error_result("не удалось прочитать файл")

        try:
            text = raw_bytes.decode("utf-8")
        except UnicodeDecodeError:
            return _error_result("файл должен содержать текст в кодировке UTF-8")

        return ToolResult(ok=True, content=text)


def _error_result(message: str) -> ToolResult:
    return ToolResult(ok=False, content=json.dumps({"ok": False, "error": message}, ensure_ascii=False))
