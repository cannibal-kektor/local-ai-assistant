from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

# Значения соответствуют ролям сообщений в OpenAI-совместимом API
Role = Literal["system", "user", "assistant"]


@dataclass(frozen=True, slots=True)
class Message:
    role: Role
    content: str
