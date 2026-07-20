class ResumeError(Exception):
    """Base exception for resume upload and extraction operations."""


class ExtractionError(ResumeError):
    """Raised when a resume cannot be parsed into text."""

    def __init__(self, filename: str) -> None:
        super().__init__(f"Failed to extract text from {filename}")


class UnsupportedFormatError(ResumeError):
    """Raised when a file extension is not supported for resumes."""

    def __init__(self, extension: str) -> None:
        super().__init__(f"File format {extension or '[none]'} is not supported")


class ResumeNotFoundError(ResumeError):
    """Raised when no resume metadata exists for an identifier."""

    def __init__(self, resume_id: str) -> None:
        super().__init__(f"Resume {resume_id} not found")


class FileNotFoundOnDiskError(ResumeError):
    """Raised when stored resume metadata points to a missing file."""

    def __init__(self, file_path: str) -> None:
        super().__init__(f"File {file_path} missing from storage")
