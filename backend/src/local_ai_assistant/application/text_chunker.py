from __future__ import annotations

from langchain_text_splitters import RecursiveCharacterTextSplitter

_SEPARATORS = ["\n\n", "\n", " ", ""]


def chunk_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Делит текст на фрагменты не длиннее chunk_size символов с перекрытием overlap символов
    между соседними фрагментами, предпочитая границы абзаца, строки и слова разрезу посимвольно."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=overlap,
        length_function=len,
        separators=_SEPARATORS,
    )
    return splitter.split_text(text)
