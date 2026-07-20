import asyncio
import docx
from integrations.resume_parser.base import ResumeParser
from integrations.resume_parser.exceptions import ExtractionError

class DocxParser(ResumeParser):
    async def parse(self, file_path: str) -> str:
        def _parse() -> str:
            try:
                doc = docx.Document(file_path)
                text = [para.text for para in doc.paragraphs if para.text]
                return "\n".join(text)
            except Exception as e:
                raise ExtractionError(f"Failed to extract text from {file_path}: {e}") from e
        
        return await asyncio.to_thread(_parse)
