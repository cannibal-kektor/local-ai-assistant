from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Response, status

from local_ai_assistant.application.generation_registry import GenerationNotFoundError
from local_ai_assistant.presentation.api.dependencies import CurrentUserDep, GenerationRegistryDep

router = APIRouter(prefix="/api/generations")


@router.post("/{generation_id}/cancel", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
def cancel_generation(
    generation_id: UUID,
    registry: GenerationRegistryDep,
    current_user: CurrentUserDep,
) -> None:
    """Отменяет активную потоковую генерацию текущего пользователя."""
    if not registry.cancel(current_user.id, generation_id):
        raise GenerationNotFoundError(f"генерация {generation_id} не найдена")
