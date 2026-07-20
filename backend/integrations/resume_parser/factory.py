from integrations.resume_parser.base import ResumeParser
from integrations.resume_parser.pdf_parser import PdfParser
from integrations.resume_parser.docx_parser import DocxParser
from integrations.resume_parser.exceptions import UnsupportedFormatError

def get_parser(file_extension: str) -> ResumeParser:
    """Return the appropriate parser for the file extension."""
    ext = file_extension.lower()
    if ext == ".pdf":
        return PdfParser()
    elif ext == ".docx":
        return DocxParser()
    else:
        raise UnsupportedFormatError(f"File format {ext} is not supported")
