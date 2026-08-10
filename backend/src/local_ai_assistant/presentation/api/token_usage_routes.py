from __future__ import annotations

from fastapi import APIRouter

from local_ai_assistant.presentation.api.dependencies import CurrentUserDep, TokenQuotaServiceDep
from local_ai_assistant.presentation.api.schemas import TokenUsageOut

router = APIRouter(prefix="/api")


@router.get("/token-usage", response_model=TokenUsageOut)
def get_token_usage(token_quota_service: TokenQuotaServiceDep, current_user: CurrentUserDep) -> TokenUsageOut:
    """Возвращает текущее состояние часовой квоты токенов авторизованного пользователя."""
    status = token_quota_service.get_status(current_user.id)
    return TokenUsageOut(
        limit=status.limit,
        used=status.used,
        remaining=status.remaining,
        remaining_percent=status.remaining_percent,
        reset_at=status.reset_at,
    )
