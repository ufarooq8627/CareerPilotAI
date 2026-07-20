from abc import ABC, abstractmethod

class ResumeParser(ABC):
    @abstractmethod
    async def parse(self, file_path: str) -> str:
        """Extract raw text from a resume file."""
        pass
