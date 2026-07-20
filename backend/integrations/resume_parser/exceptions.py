class ExtractionError(Exception):
    """Raised when text extraction fails."""
    pass

class UnsupportedFormatError(Exception):
    """Raised when the file format is not supported."""
    pass
