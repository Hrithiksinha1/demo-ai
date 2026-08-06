import io

from docx import Document
from pypdf import PdfReader

PDF_CONTENT_TYPE = "application/pdf"
DOCX_CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
TEXT_CONTENT_TYPE = "text/plain"

SUPPORTED_CONTENT_TYPES = {PDF_CONTENT_TYPE, DOCX_CONTENT_TYPE, TEXT_CONTENT_TYPE}


class UnsupportedResumeFormat(Exception):
  pass


def parse_resume(content: bytes, content_type: str) -> str:
  if content_type == PDF_CONTENT_TYPE:
    return _parse_pdf(content)
  if content_type == DOCX_CONTENT_TYPE:
    return _parse_docx(content)
  if content_type == TEXT_CONTENT_TYPE:
    return content.decode("utf-8", errors="ignore").strip()
  raise UnsupportedResumeFormat(f"Unsupported resume content type: {content_type}")


def _parse_pdf(content: bytes) -> str:
  reader = PdfReader(io.BytesIO(content))
  return "\n".join(page.extract_text() or "" for page in reader.pages).strip()


def _parse_docx(content: bytes) -> str:
  document = Document(io.BytesIO(content))
  return "\n".join(paragraph.text for paragraph in document.paragraphs).strip()
