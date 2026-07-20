import asyncio
from pypdf import PdfReader
from integrations.resume_parser.base import ResumeParser
from integrations.resume_parser.exceptions import ExtractionError

class PdfParser(ResumeParser):
    async def parse(self, file_path: str) -> str:
        def _parse() -> str:
            try:
                reader = PdfReader(file_path)
                text = []
                for page in reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text.append(page_text)
                return "\n".join(text)
            except Exception as e:
                raise ExtractionError(f"Failed to extract text from {file_path}: {e}") from e
        
        return await asyncio.to_thread(_parse)
