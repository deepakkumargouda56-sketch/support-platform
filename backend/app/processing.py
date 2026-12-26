from io import BytesIO

from docx import Document as DocxFile
from pypdf import PdfReader


def extract_text(filename: str, data: bytes) -> str:
    if filename.lower().endswith(".pdf"):
        pages = PdfReader(BytesIO(data)).pages
        text = "\n".join(page.extract_text() or "" for page in pages)
    else:
        paragraphs = DocxFile(BytesIO(data)).paragraphs
        text = "\n".join(p.text for p in paragraphs)
    return text.replace("\x00", "").strip()


def chunk_text(text: str, size: int = 800, overlap: int = 100) -> list[str]:
    step = size - overlap
    return [text[i:i + size] for i in range(0, len(text), step)]