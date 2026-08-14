from __future__ import annotations

from pathlib import PurePosixPath

from local_ai_assistant.application.text_chunker import chunk_text
from local_ai_assistant.application.text_document_parser import parse_txt
from local_ai_assistant.domain.document import IngestedDocument, PreparedChunk
from local_ai_assistant.ports.document_repository import DocumentRepository
from local_ai_assistant.ports.embedding import EmbeddingClient

_TXT_EXTENSION = ".txt"
_MAX_TITLE_LENGTH = 256


class UnsupportedDocumentTypeError(Exception):
    pass


class DocumentTitleTooLongError(Exception):
    pass


class DocumentIngestionService:
    def __init__(
        self,
        embedding_client: EmbeddingClient,
        document_repository: DocumentRepository,
        chunk_size: int,
        chunk_overlap: int,
    ) -> None:
        """Сохраняет клиента эмбеддингов, репозиторий документов и параметры чанкинга,
        используемые при загрузке новых документов в базу знаний."""
        self._embedding_client = embedding_client
        self._document_repository = document_repository
        self._chunk_size = chunk_size
        self._chunk_overlap = chunk_overlap

    def ingest(self, filename: str, raw_bytes: bytes) -> IngestedDocument:
        """Разбирает загруженный .txt файл, делит его на фрагменты и получает эмбеддинг для
        каждого из них. Документ и все его фрагменты сохраняются одной атомарной операцией."""
        title = _extract_title(filename)
        text = parse_txt(raw_bytes)
        chunks = chunk_text(text, self._chunk_size, self._chunk_overlap)

        prepared_chunks = tuple(
            PreparedChunk(chunk_index=index, content=content, embedding=self._embedding_client.embed(content))
            for index, content in enumerate(chunks)
        )

        document_id = self._document_repository.save_document(title, text, prepared_chunks)
        return IngestedDocument(document_id=document_id, title=title, chunks_count=len(prepared_chunks))


def _extract_title(filename: str) -> str:
    """Возвращает логическое имя файла без пути и проверяет расширение .txt без учёта регистра
    и ограничение длины документов."""
    basename = PurePosixPath(filename.replace("\\", "/")).name.strip()
    if not basename or not basename.lower().endswith(_TXT_EXTENSION):
        raise UnsupportedDocumentTypeError("поддерживаются только файлы с расширением .txt")
    if len(basename) > _MAX_TITLE_LENGTH:
        raise DocumentTitleTooLongError(f"имя файла превышает допустимую длину {_MAX_TITLE_LENGTH} символов")
    return basename
