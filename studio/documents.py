"""Read the text out of an uploaded file. The file itself is not kept."""
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile
from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from pypdf import PdfReader

FILE_TYPES = ["pdf", "docx", "txt"]
MAX_MEGABYTES = 5


def read_document(file: UploadedFile) -> str:
    if file.size > MAX_MEGABYTES * 1024 * 1024:
        raise ValidationError(f"This file is larger than {MAX_MEGABYTES} MB.")
    try:
        text = extract_text(file)
    except Exception:  # a damaged file can fail in many ways inside the PDF and Word readers
        raise ValidationError("This file could not be read. Try saving it as a PDF.")
    if not text.strip():
        raise ValidationError("No text was found in this file. It may be a scanned image.")
    return text


def extract_text(file: UploadedFile) -> str:
    name = file.name.lower()
    if name.endswith(".pdf"):
        return "\n".join(page.extract_text() for page in PdfReader(file).pages)
    if name.endswith(".docx"):
        document = Document(file)
        # Every paragraph, including those inside tables, which many resumes use for layout.
        paragraphs = document.element.body.iter(qn("w:p"))
        return "\n".join(Paragraph(paragraph, document).text for paragraph in paragraphs)
    return file.read().decode("utf-8-sig")
