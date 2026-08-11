from __future__ import annotations

from fastapi import APIRouter, HTTPException, UploadFile, status

from local_ai_assistant.presentation.api.dependencies import (
    CurrentUserDep,
    DocumentIngestionServiceDep,
    DocumentMaxSizeBytesDep,
)
from local_ai_assistant.presentation.api.schemas import UploadDocumentResponse

router = APIRouter(prefix="/api/documents")

_FILE_TOO_LARGE_MESSAGE = "Файл превышает допустимый размер."


@router.post("/upload", response_model=UploadDocumentResponse, status_code=status.HTTP_201_CREATED)
def upload_document(
    file: UploadFile,
    current_user: CurrentUserDep,
    ingestion_service: DocumentIngestionServiceDep,
    max_size_bytes: DocumentMaxSizeBytesDep,
) -> UploadDocumentResponse:
    """Принимает .txt файл от авторизованного пользователя и добавляет его в общую базу знаний.
    Документ не привязывается к пользователю — авторизация нужна лишь для проверки доступа."""
    # Читаем не более max_size_bytes + 1 байт, чтобы не грузить в память произвольно большой файл
    raw_bytes = file.file.read(max_size_bytes + 1)
    if len(raw_bytes) > max_size_bytes:
        raise HTTPException(status_code=status.HTTP_413_CONTENT_TOO_LARGE, detail=_FILE_TOO_LARGE_MESSAGE)

    document = ingestion_service.ingest(file.filename or "", raw_bytes)
    return UploadDocumentResponse(
        document_id=document.document_id,
        filename=document.title,
        chunks_count=document.chunks_count,
    )
